"""Comprueba si la estación puede aplicar OTA (sin prueba activa ni update en curso)."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path


def update_lock_active() -> bool:
    return Path("/run/tc-net-cert/updating").is_file() or Path(
        "/var/lib/tc-net-cert/updating"
    ).is_file()


def certification_running(*, panel_url: str = "http://127.0.0.1:8080/api/status") -> bool:
    try:
        req = urllib.request.Request(panel_url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode())
        if data.get("update_in_progress"):
            return True
        return bool(data.get("running"))
    except Exception:
        return False


def _identity_blocks_fleet_commands() -> tuple[bool, str]:
    try:
        from tc_net_cert.fleet.identity_inspect import build_identity_report

        report = build_identity_report()
    except Exception:
        return True, "estado de identidad desconocido"
    code = str(report.get("station_code") or "").strip().upper()
    if not code or code in ("LAB-XX", "LAB-UNKNOWN"):
        return True, "estado de identidad desconocido"
    conflicts = report.get("identity_conflicts") or []
    for item in conflicts:
        text = str(item)
        if text.startswith("lab_id_mismatch") or text == "fingerprint_missing":
            return True, f"conflicto de identidad: {text}"
    return False, ""


def station_idle_for_ota() -> tuple[bool, str]:
    if update_lock_active():
        return False, "actualización en curso"
    if certification_running():
        return False, "certificación activa"
    blocked, reason = _identity_blocks_fleet_commands()
    if blocked:
        return False, reason
    return True, ""


def station_operational_for_network_change() -> tuple[bool, str]:
    """LAN autoconfig y cambios destructivos de red."""
    idle, reason = station_idle_for_ota()
    if not idle:
        return idle, reason
    return True, ""