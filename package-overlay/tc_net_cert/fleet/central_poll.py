"""Ciclo agente: enrolar, heartbeat, ejecutar cola central."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tc_net_cert.fleet.agent_register import register_fleet_agent
from tc_net_cert.fleet.central_client import central_url, complete_command, enroll, heartbeat, poll_commands


def _post_check() -> dict:
    try:
        from tc_net_cert.fleet.heartbeat_report import build_heartbeat_report

        return build_heartbeat_report()
    except ImportError:
        pass
    script = Path("/opt/tc-net-cert/scripts/fleet-post-check.sh")
    if not script.is_file():
        return {}
    proc = subprocess.run(["bash", str(script)], capture_output=True, text=True, timeout=120)
    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return {}


def _refresh_management_mac() -> None:
    try:
        from tc_net_cert.config.loader import default_config_path
        from tc_net_cert.network.management import ensure_management_mac_in_config

        ensure_management_mac_in_config(default_config_path())
    except Exception:
        pass


def _run_command(kind: str, payload: dict) -> tuple[bool, dict, str]:
    """Aplica las guardas de estación y ejecuta; puede lanzar (lo captura run_once)."""
    if kind in {"ota_update", "fleet_sync_modules"}:
        from tc_net_cert.fleet.idle_guard import station_idle_for_ota

        idle, reason = station_idle_for_ota()
        if not idle:
            return False, {"deferred": True}, reason
    if kind == "lan_autoconfig":
        from tc_net_cert.fleet.idle_guard import station_operational_for_network_change

        idle, reason = station_operational_for_network_change()
        if not idle:
            return False, {"deferred": True}, reason
    from tc_net_cert.fleet.command_executor import execute_command

    return execute_command(kind, payload)


def run_once() -> dict:
    summary: dict = {"ok": True, "steps": []}
    reg = register_fleet_agent()
    summary["steps"].append({"register": reg})
    if not reg.get("ok"):
        summary["ok"] = False

    _refresh_management_mac()
    try:
        from tc_net_cert.config.access_control import sync_access_state_from_supabase
        from tc_net_cert.config.loader import default_config_path, load_config

        _cfg_sc = str(reg.get("station_code") or "")
        _cfg_mac = ""
        try:
            _c, _ = load_config(default_config_path())
            _cfg_sc = _cfg_sc or str(_c.station or "")
            _cfg_mac = str(getattr(_c, "management_mac", "") or "")
        except Exception:
            pass
        acc = sync_access_state_from_supabase(
            station_code=_cfg_sc,
            tool_number=str(reg.get("tool_number") or ""),
            mac_host=_cfg_mac,
        )
        summary["steps"].append({"access": {"enabled": acc.get("enabled", True), "synced": acc.get("synced", False)}})
    except Exception:
        pass
    report = _post_check()
    if not report and reg.get("ok"):
        try:
            from tc_net_cert.version import __version__

            ver = __version__
        except Exception:
            ver = ""
        report = {
            "station_code": reg.get("station_code"),
            "app_version": ver,
            "installed_version": ver,
            "tool_number": reg.get("tool_number") or "",
            "telemetry_ok": False,
        }

    if central_url():
        en = enroll(report)
        summary["steps"].append({"enroll": en})
        hb = heartbeat(report)
        summary["steps"].append({"heartbeat": hb})
        if isinstance(hb, dict) and ("tool_enabled" in hb or "station_enabled" in hb):
            try:
                from tc_net_cert.config.access_control import set_access_state

                hb_en = bool(hb.get("tool_enabled", True)) and bool(hb.get("station_enabled", True))
                set_access_state(
                    enabled=hb_en,
                    reason=str(hb.get("disabled_reason") or ""),
                    source="fleet_heartbeat",
                    sync_cloud=False,
                )
            except Exception:
                pass
        polled = poll_commands()
        summary["steps"].append({"poll": polled})
        commands = polled.get("commands") or []
        for cmd in commands:
            cmd_id = str(cmd.get("id") or "")
            kind = str(cmd.get("kind") or "")
            payload = cmd.get("payload") or {}
            try:
                ok, result, err = _run_command(kind, payload)
            except Exception as exc:
                # Sin este complete, el comando queda en "leased" y HQ nunca ve el error.
                ok = False
                result = {"exception": type(exc).__name__}
                err = f"{type(exc).__name__}: {exc}"
            complete_command(cmd_id, ok=ok, result=result, error=err)
            summary["steps"].append({"executed": cmd_id, "kind": kind, "ok": ok})
            if ok and isinstance(result, dict) and str(result.get("app_version") or "").strip():
                summary["steps"].append({"heartbeat_post_cmd": heartbeat(result)})
            elif kind == "ota_update" and ok:
                post = _post_check()
                if post:
                    summary["steps"].append({"heartbeat_post_ota": heartbeat(post)})
    else:
        summary["steps"].append({"central": "omitido (sin fleet_central_url)"})

    return summary


def main() -> None:
    out = run_once()
    print(json.dumps(out, ensure_ascii=False))
    raise SystemExit(0 if out.get("ok") else 1)


if __name__ == "__main__":
    main()