"""Ejecutor acotado de órdenes fleet (sin shell remoto arbitrario)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tc_net_cert.fleet.idle_guard import station_idle_for_ota
from tc_net_cert.fleet.manifest_verify import fetch_manifest, verify_offer

CONFIG_PATH = Path("/etc/tc-net-cert/config.yaml")


def _apply_update(url: str, sha: str) -> dict:
    script = Path("/opt/tc-net-cert/scripts/apply-update.sh")
    if not script.is_file():
        bundled = Path(__file__).resolve().parents[1] / "ota" / "apply-update.sh"
        if bundled.is_file():
            script = bundled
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


def execute_command(kind: str, payload: dict) -> tuple[bool, dict, str]:
    kind = (kind or "").strip().lower()
    payload = payload if isinstance(payload, dict) else {}

    if kind == "diagnostics":
        script = Path("/opt/tc-net-cert/scripts/fleet-post-check.sh")
        if not script.is_file():
            return False, {}, "fleet-post-check.sh ausente"
        proc = subprocess.run(["bash", str(script)], capture_output=True, text=True, timeout=120)
        try:
            line = [ln for ln in proc.stdout.splitlines() if ln.strip().startswith("{")][-1]
            return proc.returncode == 0, json.loads(line), ""
        except Exception as exc:
            return False, {"raw": proc.stdout[-1500:]}, str(exc)

    if kind == "lan_autoconfig":
        idle, reason = station_idle_for_ota()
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