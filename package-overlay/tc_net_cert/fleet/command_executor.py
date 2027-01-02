"""Ejecutor acotado de órdenes fleet (sin shell remoto arbitrario)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tc_net_cert.fleet.idle_guard import station_idle_for_ota
from tc_net_cert.fleet.manifest_verify import fetch_manifest, verify_offer

CONFIG_PATH = Path("/etc/tc-net-cert/config.yaml")
_RAW_REF = "release/1.3.3"
_RAW_BASE = f"https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/{_RAW_REF}"


def _fleet_sync_modules_inline() -> dict:
    """Pull fleet telemetry modules from GitHub raw (no bash unblock)."""
    import os
    import site
    import urllib.request

    prefix = Path(os.environ.get("TC_NET_CERT_PREFIX", "/opt/tc-net-cert"))
    ref = os.environ.get("TC_NET_CERT_RAW_REF", _RAW_REF).strip() or _RAW_REF
    base = f"https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/{ref}"
    dest = Path(site.getsitepackages()[0]) / "tc_net_cert"
    py_files = (
        "fleet/central_poll.py",
        "fleet/central_client.py",
        "fleet/command_executor.py",
        "fleet/identity_inspect.py",
        "fleet/fleet_agent_status.py",
        "fleet/idle_guard.py",
        "fleet/heartbeat_report.py",
        "fleet/agent_register.py",
    )
    synced: list[str] = []
    errors: list[str] = []
    for rel in py_files:
        url = f"{base}/package-overlay/tc_net_cert/{rel}"
        target = dest / rel
        try:
            with urllib.request.urlopen(url, timeout=45) as resp:
                data = resp.read()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            synced.append(rel)
        except Exception as exc:
            errors.append(f"{rel}:{exc!s}"[:80])
    scripts = prefix / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    for name in ("fleet-post-check.sh", "fleet-comm-unblock.sh"):
        try:
            url = f"{base}/scripts/{name}"
            with urllib.request.urlopen(url, timeout=45) as resp:
                (scripts / name).write_bytes(resp.read())
            (scripts / name).chmod(0o755)
            synced.append(f"scripts/{name}")
        except Exception as exc:
            errors.append(f"{name}:{exc!s}"[:80])
    ok = bool(synced) and not errors
    return {"sync_only": True, "synced": synced, "errors": errors, "ok": ok}


def _ensure_lf(script: Path) -> None:
    """El wheel 1.3.9 instaló los scripts con CRLF y Bash los rechaza."""
    data = script.read_bytes()
    if b"\r\n" in data:
        script.write_bytes(data.replace(b"\r\n", b"\n"))


def _apply_update(url: str, sha: str) -> dict:
    script = Path("/opt/tc-net-cert/scripts/apply-update.sh")
    if not script.is_file():
        bundled = Path(__file__).resolve().parents[1] / "ota" / "apply-update.sh"
        if bundled.is_file():
            script = bundled
    _ensure_lf(script)
    import os

    env = {**os.environ, "TC_NET_CERT_FLEET_OTA_IN_PROGRESS": "1"}
    proc = subprocess.run(
        ["bash", str(script), url, sha],
        capture_output=True,
        text=True,
        timeout=600,
        env=env,
    )
    return {
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout[-2000:],
        "stderr_tail": proc.stderr[-2000:],
    }


def _run_json_module(module: str, *, timeout: int = 120) -> tuple[bool, dict, str]:
    import sys

    proc = subprocess.run(
        [sys.executable, "-m", module],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    try:
        line = [ln for ln in proc.stdout.splitlines() if ln.strip().startswith("{")][-1]
        data = json.loads(line)
        return proc.returncode == 0, data if isinstance(data, dict) else {}, ""
    except Exception as exc:
        return False, {"raw": proc.stdout[-1500:]}, str(exc)


def _run_fleet_post_check() -> tuple[bool, dict, str]:
    script = Path("/opt/tc-net-cert/scripts/fleet-post-check.sh")
    if not script.is_file():
        bundled = Path(__file__).resolve().parents[1] / "ota" / "fleet-post-check.sh"
        if bundled.is_file():
            script = bundled
        else:
            return False, {}, "fleet-post-check.sh ausente"
    proc = subprocess.run(["bash", str(script)], capture_output=True, text=True, timeout=120)
    try:
        line = [ln for ln in proc.stdout.splitlines() if ln.strip().startswith("{")][-1]
        return proc.returncode == 0, json.loads(line), ""
    except Exception as exc:
        return False, {"raw": proc.stdout[-1500:]}, str(exc)


def _merge_reports(*parts: dict) -> dict:
    merged: dict = {}
    for part in parts:
        if isinstance(part, dict):
            merged.update(part)
    return merged


def execute_command(kind: str, payload: dict) -> tuple[bool, dict, str]:
    kind = (kind or "").strip().lower()
    payload = payload if isinstance(payload, dict) else {}

    if kind == "identity_inspect":
        ok, data, err = _run_json_module("tc_net_cert.fleet.identity_inspect")
        return ok, data, err

    if kind == "diagnostics":
        id_ok, id_data, id_err = _run_json_module("tc_net_cert.fleet.identity_inspect")
        post_ok, post_data, post_err = _run_fleet_post_check()
        merged = _merge_reports(post_data, id_data)
        if id_ok:
            merged["identity_inspect_embedded"] = True
        ok = bool(merged.get("ok")) or post_ok or id_ok
        err = post_err or id_err
        return ok, merged, err

    if kind == "fleet_sync_modules":
        idle, reason = station_idle_for_ota()
        if not idle:
            return False, {"deferred": True}, reason
        outcome = _fleet_sync_modules_inline()
        ok = bool(outcome.get("ok"))
        return ok, outcome, "" if ok else "fleet_sync_modules falló"

    if kind == "lan_autoconfig":
        from tc_net_cert.fleet.idle_guard import station_operational_for_network_change

        idle, reason = station_operational_for_network_change()
        if not idle:
            return False, {"deferred": True}, reason

        from tc_net_cert.web.station_remap import execute_port_remap

        bench = str(payload.get("bench") or payload.get("bench_id") or "").strip().upper()
        layout = str(payload.get("layout") or "auto").strip().lower()
        swap = bool(payload.get("swap"))
        outcome = execute_port_remap(
            CONFIG_PATH,
            bench=bench,
            layout=layout,
            swap=swap,
            auto_confirm=True,
        )
        ok = bool(outcome.get("ok"))
        result = {
            "messages": outcome.get("messages") or [],
            "inventory": outcome.get("inventory") or {},
            "backup": outcome.get("backup") or "",
        }
        err = str(outcome.get("error") or "")
        return ok, result, "" if ok else (err or "lan_autoconfig falló")

    if kind == "set_station_context":
        from tc_net_cert.config.loader import load_config
        from tc_net_cert.config.station_context import set_station_context, sync_catalog_from_supabase
        from tc_net_cert.storage.supabase_runs import config_path as supabase_env_path

        station_code = ""
        try:
            cfg, _ = load_config(CONFIG_PATH)
            station_code = cfg.station
        except Exception:
            station_code = ""
        env_p = supabase_env_path()
        sync_catalog_from_supabase(env_path=env_p, station_code=station_code)
        cc = str(payload.get("country_code") or "").strip().upper()
        cl = str(payload.get("client_code") or "").strip().upper()
        updated = set_station_context(
            country_code=cc,
            client_code=cl,
            source="fleet",
            sync_cloud=True,
            station_code=station_code,
            env_path=env_p,
        )
        return True, {
            "country_code": updated.get("country_code"),
            "client_code": updated.get("client_code"),
            "cloud_updated": updated.get("cloud_updated"),
        }, ""

    if kind == "set_tool_access":
        from tc_net_cert.config.access_control import set_access_state
        from tc_net_cert.config.loader import load_config
        from tc_net_cert.config.tool_registry import tool_identity_status
        from tc_net_cert.storage.supabase_runs import config_path as supabase_env_path

        sc = ""
        mac = ""
        try:
            cfg, _ = load_config(CONFIG_PATH)
            sc = str(cfg.station or "")
            mac = str(getattr(cfg, "management_mac", "") or "")
        except Exception:
            pass
        tn = str((tool_identity_status() or {}).get("tool_number") or "")
        raw_en = payload.get("enabled")
        if raw_en is None:
            raw_en = payload.get("is_enabled")
        if isinstance(raw_en, str):
            enabled = raw_en.strip().lower() in {"1", "true", "yes", "on", "enabled"}
        else:
            enabled = bool(raw_en)
        reason = str(payload.get("reason") or payload.get("disabled_reason") or "").strip()
        state = set_access_state(
            enabled=enabled,
            reason=reason,
            source="fleet",
            sync_cloud=True,
            station_code=sc,
            tool_number=tn,
            mac_host=mac,
            env_path=supabase_env_path(),
        )
        return True, state, ""

    if kind == "ota_update":
        idle, reason = station_idle_for_ota()
        if not idle:
            return False, {"deferred": True}, reason

        manifest_url = str(payload.get("manifest_url") or "").strip()
        if manifest_url:
            offer = fetch_manifest(manifest_url)
        else:
            offer = payload
        ver, url, sha = verify_offer(offer)
        cur = ""
        try:
            from tc_net_cert.version import __version__

            cur = __version__
        except Exception:
            pass
        if cur and ver and cur == ver:
            return True, {"skipped": True, "version": ver, "reason": "ya_en_version_objetivo"}, ""

        outcome = _apply_update(url, sha)
        ok = outcome.get("exit_code") == 0
        return ok, {"version": ver, **outcome}, "" if ok else "ota_update falló"

    return False, {}, f"kind no permitido: {kind}"