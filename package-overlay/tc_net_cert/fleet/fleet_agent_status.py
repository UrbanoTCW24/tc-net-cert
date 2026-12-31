"""Fleet agent timer / poll telemetry (no secrets)."""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

POLL_LOG = Path("/var/log/tc-net-cert/fleet-poll.log")
TIMER_UNIT = "tc-net-cert-fleet-agent.timer"
SERVICE_UNIT = "tc-net-cert-fleet-agent.service"


def _systemctl_is_active(unit: str) -> bool:
    try:
        proc = subprocess.run(
            ["systemctl", "is-active", unit],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return proc.stdout.strip() == "active"
    except Exception:
        return False


def _poll_log_last_activity_iso() -> str:
    if not POLL_LOG.is_file():
        return ""
    try:
        mtime = POLL_LOG.stat().st_mtime
        return datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()
    except OSError:
        return ""


def build_fleet_agent_status(*, stale_minutes: int = 6) -> dict:
    """Operational view: timer drives periodic polls (service is oneshot)."""
    timer_active = _systemctl_is_active(TIMER_UNIT)
    service_active = _systemctl_is_active(SERVICE_UNIT)
    last_log_at = _poll_log_last_activity_iso()
    recent_poll = False
    if POLL_LOG.is_file():
        try:
            age_s = datetime.now(timezone.utc).timestamp() - POLL_LOG.stat().st_mtime
            recent_poll = age_s <= stale_minutes * 60
        except OSError:
            pass
    operational = bool(timer_active and recent_poll)
    return {
        "fleet_agent_timer_active": timer_active,
        "fleet_agent_service_active": service_active,
        "fleet_agent_active": operational,
        "fleet_poll_log_last_at": last_log_at,
        "fleet_agent_operational": operational,
    }