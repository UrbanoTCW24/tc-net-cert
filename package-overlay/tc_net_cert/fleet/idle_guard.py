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


def station_idle_for_ota() -> tuple[bool, str]:
    if update_lock_active():
        return False, "actualización en curso"
    if certification_running():
        return False, "certificación activa"
    return True, ""