"""Read-only station identity snapshot for Fleet Central (no secrets)."""

from __future__ import annotations

import hashlib
import json
import socket
from pathlib import Path
from typing import Any

from tc_net_cert.config.station_provision import install_fingerprint, read_identity_cache
from tc_net_cert.fleet.fleet_agent_status import build_fleet_agent_status
from tc_net_cert.version import __version__

AGENT_STATE_PATH = Path("/var/lib/tc-net-cert/fleet_agent.json")
TOOL_IDENTITY_PATH = Path("/var/lib/tc-net-cert/tool_identity.json")
CONFIG_CANDIDATES = (
    Path("/etc/tc-net-cert/config.yaml"),
    Path("/root/.config/tc-net-cert/config.yaml"),
)


def _read_sysfs_dmi(name: str) -> str:
    path = Path(f"/sys/class/dmi/id/{name}")
    try:
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace").strip()
            if text and text.lower() not in {"none", "not specified", "to be filled by o.e.m."}:
                return text[:120]
    except OSError:
        pass
    return ""


def _machine_id_meta() -> dict[str, Any]:
    for candidate in (Path("/etc/machine-id"), Path("/var/lib/dbus/machine-id")):
        try:
            if candidate.is_file():
                token = candidate.read_text(encoding="utf-8").strip()
                return {
                    "machine_id_path": str(candidate),
                    "machine_id_present": bool(token),
                    "machine_id_uninitialized": token.lower() == "uninitialized" if token else True,
                }
        except OSError:
            continue
    return {"machine_id_path": "", "machine_id_present": False, "machine_id_uninitialized": True}


def _config_station_and_mac() -> tuple[str, str]:
    station = ""
    mac = ""
    for path in CONFIG_CANDIDATES:
        if not path.is_file():
            continue
        try:
            import yaml

            doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            if isinstance(doc, dict):
                station = str(doc.get("station") or "").strip().upper()
                mac = str(doc.get("management_mac") or "").strip()
                if station or mac:
                    return station, mac
        except Exception:
            continue
    return station, mac


def _fleet_agent_safe() -> dict[str, Any]:
    if not AGENT_STATE_PATH.is_file():
        return {
            "fleet_agent_state_present": False,
            "fleet_station_code": "",
            "fleet_fingerprint": "",
            "fleet_token_present": False,
            "agent_token_id": "",
            "release_manifest_url": "",
        }
    try:
        data = json.loads(AGENT_STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    token = str(data.get("agent_token") or "").strip()
    agent_token_id = hashlib.sha256(token.encode()).hexdigest()[:16] if token else ""
    return {
        "fleet_agent_state_present": True,
        "fleet_station_code": str(data.get("station_code") or "").strip().upper(),
        "fleet_fingerprint": str(data.get("install_fingerprint") or "").strip(),
        "fleet_token_present": bool(token),
        "agent_token_id": agent_token_id,
        "release_manifest_url": str(data.get("release_manifest_url") or "").strip(),
    }


def _supabase_env_lines() -> list[str]:
    """Vacío si falta o no se puede leer (solo root tiene acceso)."""
    try:
        text = Path("/root/.config/tc-net-cert/supabase.env").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return text.splitlines()


def _release_manifest_from_env() -> str:
    for line in _supabase_env_lines():
        stripped = line.strip()
        if stripped.startswith("release_manifest_url="):
            return stripped.split("=", 1)[1].strip()
    return ""


def _fleet_central_configured() -> bool:
    for line in _supabase_env_lines():
        if line.strip().startswith("fleet_central_url="):
            return bool(line.split("=", 1)[1].strip())
    return False


def _lan_snapshot() -> dict[str, Any]:
    out: dict[str, Any] = {
        "port_count": 0,
        "bench_layout": "",
        "lan_detected_total": 0,
        "lan_usable": 0,
        "lan_excluded": 0,
        "lan_missing": 0,
    }
    cfg_path = next((p for p in CONFIG_CANDIDATES if p.is_file()), None)
    if cfg_path is None:
        return out
    try:
        from tc_net_cert.config.loader import load_config
        from tc_net_cert.config.station_ports import build_port_inventory
        from tc_net_cert.core.executor import SystemExecutor

        config, _ = load_config(cfg_path)
        inv = build_port_inventory(SystemExecutor(), config)
        st = inv.get("stats") or {}
        out["port_count"] = int(st.get("assigned_logical") or 0)
        out["lan_detected_total"] = int(st.get("detected_total") or 0)
        out["lan_usable"] = int(st.get("usable") or 0)
        out["lan_excluded"] = int(st.get("excluded") or 0)
        out["lan_missing"] = len(inv.get("missing_logical_ports") or [])
        target = int(inv.get("layout_target") or 0)
        if target >= 8 or out["port_count"] >= 8:
            out["bench_layout"] = "8lan"
        elif target >= 4 or out["port_count"] >= 4:
            out["bench_layout"] = "4lan"
    except Exception:
        pass
    return out


def _identity_conflicts(
    *,
    fingerprint: str,
    cached_code: str,
    config_station: str,
    fleet_code: str,
    fleet_fp: str,
) -> list[str]:
    issues: list[str] = []
    codes = {c for c in (cached_code, config_station, fleet_code) if c and c not in ("LAB-XX", "LAB-UNKNOWN")}
    if len(codes) > 1:
        issues.append(f"lab_id_mismatch:{','.join(sorted(codes))}")
    if fleet_fp and fingerprint and fleet_fp != fingerprint:
        issues.append("fleet_state_fingerprint_stale")
    if not fingerprint:
        issues.append("fingerprint_missing")
    meta = _machine_id_meta()
    if meta.get("machine_id_uninitialized"):
        issues.append("machine_id_uninitialized")
    return issues


def build_identity_report() -> dict[str, Any]:
    """Return JSON-serializable identity + LAN snapshot (no credentials)."""
    identity = read_identity_cache()
    cached_code = str(identity.get("station_code") or "").strip().upper()
    fingerprint = install_fingerprint()
    config_station, mgmt_mac_cfg = _config_station_and_mac()
    agent = _fleet_agent_safe()
    tool_number = ""
    if TOOL_IDENTITY_PATH.is_file():
        try:
            td = json.loads(TOOL_IDENTITY_PATH.read_text(encoding="utf-8"))
            tool_number = str(td.get("tool_number") or "")
        except (OSError, json.JSONDecodeError):
            pass

    mgmt_detected = ""
    try:
        from tc_net_cert.config.loader import default_config_path, load_config
        from tc_net_cert.network.management import ensure_management_mac_in_config

        mac, _ = ensure_management_mac_in_config(default_config_path())
        mgmt_detected = str(mac or "").strip()
    except Exception:
        pass

    manifest = agent.get("release_manifest_url") or _release_manifest_from_env()
    lan = _lan_snapshot()
    conflicts = _identity_conflicts(
        fingerprint=fingerprint,
        cached_code=cached_code,
        config_station=config_station,
        fleet_code=str(agent.get("fleet_station_code") or ""),
        fleet_fp=str(agent.get("fleet_fingerprint") or ""),
    )

    station_code = cached_code or config_station or str(agent.get("fleet_station_code") or "")
    report = {
        "ok": bool(station_code and fingerprint),
        "inspect_kind": "identity_inspect",
        "hostname": socket.gethostname(),
        "app_version": __version__,
        "station_code": station_code,
        "config_station": config_station,
        "cached_station_code": cached_code,
        "fleet_station_code": agent.get("fleet_station_code") or "",
        "tool_number": tool_number,
        "install_fingerprint": fingerprint,
        "management_mac": mgmt_mac_cfg or mgmt_detected,
        "management_mac_configured": mgmt_mac_cfg,
        "management_mac_detected": mgmt_detected,
        "release_manifest_url": manifest,
        "fleet_central_configured": _fleet_central_configured(),
        "fleet_agent_state_present": agent.get("fleet_agent_state_present"),
        "fleet_token_present": agent.get("fleet_token_present"),
        "agent_token_id": agent.get("agent_token_id") or "",
        "registry_station_id": station_code,
        **build_fleet_agent_status(),
        "ota_ready": manifest.endswith("fleet-manifest.pilot.json"),
        "hardware_product_uuid": _read_sysfs_dmi("product_uuid"),
        "hardware_product_serial": _read_sysfs_dmi("product_serial"),
        "hardware_board_serial": _read_sysfs_dmi("board_serial"),
        "identity_conflicts": conflicts,
        **lan,
        **_machine_id_meta(),
    }
    return report


def main() -> None:
    print(json.dumps(build_identity_report(), ensure_ascii=False))


if __name__ == "__main__":
    main()