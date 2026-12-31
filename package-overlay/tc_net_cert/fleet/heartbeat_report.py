"""Telemetría Fleet para heartbeat/enroll — versión instalada y merge sin vaciar campos."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from tc_net_cert.fleet.agent_register import AGENT_STATE_PATH
from tc_net_cert.version import __version__

IDENTITY_PATH = Path("/var/lib/tc-net-cert/station_identity.json")
TOOL_IDENTITY_PATH = Path("/var/lib/tc-net-cert/tool_identity.json")


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _non_empty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (int, float)):
        return value > 0
    return bool(value)


def _merge_nonempty(base: dict, overlay: dict) -> dict:
    out = dict(base)
    for key, val in overlay.items():
        if key in {"identity_conflicts", "telemetry_errors"}:
            continue
        if _non_empty(val):
            out[key] = val
    return out


def _run_post_check_script() -> tuple[dict, str]:
    """Ejecuta fleet-post-check; devuelve (json, error). Nunca lanza."""
    script = Path("/opt/tc-net-cert/scripts/fleet-post-check.sh")
    if not script.is_file():
        bundled = Path(__file__).resolve().parents[1] / "ota" / "fleet-post-check.sh"
        script = bundled if bundled.is_file() else script
    if not script.is_file():
        return {}, "fleet-post-check.sh ausente"
    try:
        proc = subprocess.run(
            ["bash", str(script)],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except Exception as exc:
        return {}, str(exc)[:120]
    err = ""
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}")[-200:]
    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                data = json.loads(line)
                if isinstance(data, dict):
                    return data, err
            except json.JSONDecodeError:
                continue
    return {}, err or "sin JSON en stdout"


def _baseline_report() -> dict[str, Any]:
    ident = _read_json(IDENTITY_PATH)
    agent = _read_json(AGENT_STATE_PATH)
    tool = _read_json(TOOL_IDENTITY_PATH)
    station = str(ident.get("station_code") or agent.get("station_code") or "").strip().upper()
    tool_number = str(agent.get("tool_number") or tool.get("tool_number") or "").strip()
    return {
        "app_version": __version__,
        "installed_version": __version__,
        "station_code": station,
        "fleet_station_code": str(agent.get("station_code") or station).strip().upper(),
        "tool_number": tool_number,
        "install_fingerprint": str(agent.get("install_fingerprint") or ident.get("install_fingerprint") or ""),
        "release_manifest_url": str(agent.get("release_manifest_url") or ""),
    }


def _telemetry_complete(report: dict) -> bool:
    if not _non_empty(report.get("app_version")):
        return False
    if not _non_empty(report.get("station_code")):
        return False
    code = str(report.get("station_code") or "").upper()
    fleet = str(report.get("fleet_station_code") or code).upper()
    if code and fleet and code != fleet:
        return False
    has_lan = _non_empty(report.get("bench_layout")) or int(report.get("port_count") or 0) > 0
    return bool(has_lan or report.get("fleet_agent_operational"))


def build_heartbeat_report() -> dict[str, Any]:
    report = _baseline_report()
    errors: list[str] = []

    try:
        from tc_net_cert.fleet.identity_inspect import build_identity_report

        report = _merge_nonempty(report, build_identity_report())
    except Exception as exc:
        errors.append(f"identity_inspect:{exc!s}"[:80])

    script_data, script_err = _run_post_check_script()
    if script_err and not script_data:
        errors.append(f"post_check:{script_err}"[:120])
    report = _merge_nonempty(report, script_data)

    report["app_version"] = str(report.get("app_version") or __version__)
    report["installed_version"] = report["app_version"]

    station = str(report.get("station_code") or "").upper()
    fleet = str(report.get("fleet_station_code") or station).upper()
    conflicts = list(report.get("identity_conflicts") or [])
    if station and fleet and station != fleet:
        conflicts.append(f"lab_id_mismatch:{station},{fleet}")
    report["identity_conflicts"] = conflicts

    report["telemetry_ok"] = _telemetry_complete(report) and not conflicts
    if errors:
        report["telemetry_errors"] = errors
    report.setdefault("ok", report["telemetry_ok"])
    return report


def main() -> None:
    print(json.dumps(build_heartbeat_report(), ensure_ascii=False))


if __name__ == "__main__":
    main()