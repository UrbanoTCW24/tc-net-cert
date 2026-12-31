"""Registro central de estación + herramienta (Supabase); caché local fleet_agent.json."""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

from tc_net_cert.config.loader import default_config_path, load_config
from tc_net_cert.config.station_provision import install_fingerprint, provision_station, read_identity_cache
from tc_net_cert.storage.supabase_runs import config_path as default_supabase_path

AGENT_STATE_PATH = Path("/var/lib/tc-net-cert/fleet_agent.json")
DEFAULT_PILOT_MANIFEST = (
    "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/"
    "release/1.3.3/release/fleet-manifest.pilot.json"
)

_LEGACY_MANIFEST_MARKERS = (
    "fleet-manifest.pilot-1.3.2",
    "fleet-manifest.pilot-1.3.3",
    "fleet-manifest.pilot-1.3.4",
    "/f7d91f6/",
    "hotfix/lab-database-contract",
)


def normalize_release_manifest_url(url: str, *, pilot_url: str = DEFAULT_PILOT_MANIFEST) -> tuple[str, bool]:
    """Return (url, changed). Points legacy version-pinned manifests at the permanent pilot path."""
    raw = (url or "").strip()
    if not raw:
        return pilot_url, True
    lowered = raw.lower()
    for marker in _LEGACY_MANIFEST_MARKERS:
        if marker.lower() in lowered:
            return pilot_url, True
    if "fleet-manifest.pilot-" in lowered and not lowered.rstrip("/").endswith("fleet-manifest.pilot.json"):
        return pilot_url, True
    return raw, False


def patch_supabase_env_manifest(
    env_path: Path | None = None,
    *,
    pilot_url: str = DEFAULT_PILOT_MANIFEST,
) -> dict:
    path = env_path or default_supabase_path()
    if not path.is_file():
        return {"ok": False, "error": "supabase.env no encontrado", "changed": False}

    lines = path.read_text(encoding="utf-8").splitlines()
    key = "release_manifest_url"
    found = False
    out: list[str] = []
    changed = False
    new_url = pilot_url

    for line in lines:
        stripped = line.strip()
        if stripped.startswith(f"{key}="):
            found = True
            current = stripped.split("=", 1)[1].strip()
            new_url, need = normalize_release_manifest_url(current, pilot_url=pilot_url)
            if need or current != new_url:
                changed = True
                out.append(f"{key}={new_url}")
            else:
                out.append(line)
            continue
        out.append(line)

    if not found:
        changed = True
        if out and out[-1].strip():
            out.append("")
        out.append(f"{key}={pilot_url}")
        new_url = pilot_url

    if changed:
        path.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
        try:
            path.chmod(0o600)
        except OSError:
            pass

    return {"ok": True, "changed": changed, "release_manifest_url": new_url}


def _agent_token(station_code: str, fingerprint: str) -> str:
    del station_code, fingerprint
    return secrets.token_hex(16)


def write_agent_state(payload: dict) -> None:
    AGENT_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    AGENT_STATE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        AGENT_STATE_PATH.chmod(0o644)
    except OSError:
        pass


def register_fleet_agent(
    *,
    config_path: Path | None = None,
    env_path: Path | None = None,
    pilot_manifest_url: str = DEFAULT_PILOT_MANIFEST,
    expected_lab_id: str = "",
) -> dict:
    """Provision station + tool in Supabase; persist fleet agent state (no passwords)."""
    env_file = env_path or default_supabase_path()
    cfg_path = config_path or default_config_path()

    manifest_result = patch_supabase_env_manifest(env_file, pilot_url=pilot_manifest_url)

    station_result = provision_station(config_path=cfg_path, env_path=env_file)
    if not station_result.get("ok"):
        return {
            "ok": False,
            "error": station_result.get("error") or "provision_station failed",
            "manifest": manifest_result,
        }

    station_code = str(station_result.get("station_code") or "").strip().upper()
    if expected_lab_id:
        expected = expected_lab_id.strip().upper()
        if station_code and station_code != expected:
            return {
                "ok": False,
                "error": f"LAB-ID esperado {expected}, registrado {station_code}",
                "station_code": station_code,
                "manifest": manifest_result,
            }

    fingerprint = install_fingerprint()
    tool_ok = False
    tool_number = ""
    tool_error = ""
    try:
        config, _ = load_config(cfg_path)
        from tc_net_cert.config.remote_sync import get_or_register_tool_identity, resolve_country_code
        from tc_net_cert.network.management import ensure_management_mac_in_config
        from tc_net_cert.version import __version__

        mgmt_mac, _ = ensure_management_mac_in_config(cfg_path)
        if mgmt_mac and not str(config.management_mac or "").strip():
            config, _ = load_config(cfg_path)

        tool_payload = get_or_register_tool_identity(
            station_id=config.station,
            country_code=resolve_country_code(config.station),
            installed_version=__version__,
            mac_host=config.management_mac or mgmt_mac,
            env_path=env_file,
        )
        tool_ok = bool(tool_payload.get("ok"))
        tool_number = str(tool_payload.get("tool_number") or "")
        tool_error = str(tool_payload.get("error") or "")
    except Exception as exc:
        tool_error = str(exc)[:160]

    identity = read_identity_cache()
    token = _agent_token(station_code, fingerprint)
    prior = {}
    if AGENT_STATE_PATH.is_file():
        try:
            prior = json.loads(AGENT_STATE_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            prior = {}
    if isinstance(prior, dict) and prior.get("agent_token"):
        token = str(prior["agent_token"])

    state = {
        "station_code": station_code,
        "tool_number": tool_number,
        "install_fingerprint": fingerprint,
        "agent_token": token,
        "registered_at": identity.get("last_registered_at") or identity.get("registered_at") or "",
        "last_sync_at": datetime.now(timezone.utc).isoformat(),
        "release_manifest_url": manifest_result.get("release_manifest_url") or pilot_manifest_url,
        "central_registry": "supabase",
    }
    write_agent_state(state)

    ota_offer: dict = {}
    try:
        from tc_net_cert.config.release_sync import sync_release_offer

        ota_offer = sync_release_offer(env_path=env_file)
    except Exception:
        pass

    return {
        "ok": bool(station_code),
        "station_code": station_code,
        "installed_version": __version__,
        "tool_number": tool_number,
        "config_updated": station_result.get("config_updated"),
        "manifest": manifest_result,
        "sync_ok": tool_ok,
        "ota_offer_version": str(ota_offer.get("remote_version") or ota_offer.get("version") or ""),
        "ota_ready": bool(manifest_result.get("release_manifest_url", "").endswith("fleet-manifest.pilot.json")),
        "error": tool_error,
        "agent_state_path": str(AGENT_STATE_PATH),
    }


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Registro agente flota TC-NET-CERT")
    parser.add_argument("--expected-lab-id", default="")
    parser.add_argument("--pilot-manifest-url", default=DEFAULT_PILOT_MANIFEST)
    args = parser.parse_args()
    result = register_fleet_agent(
        expected_lab_id=args.expected_lab_id,
        pilot_manifest_url=args.pilot_manifest_url,
    )
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result.get("ok") else 1)


if __name__ == "__main__":
    main()