from __future__ import annotations

from unittest import mock

from tc_net_cert.fleet import fleet_agent_status as fas


def test_build_fleet_agent_status_operational_when_timer_and_recent_log(tmp_path):
    log = tmp_path / "fleet-poll.log"
    log.write_text("ok\n", encoding="utf-8")
    with mock.patch.object(fas, "POLL_LOG", log):
        with mock.patch.object(fas, "_systemctl_is_active", side_effect=lambda u: u == fas.TIMER_UNIT):
            st = fas.build_fleet_agent_status(stale_minutes=6)
    assert st["fleet_agent_timer_active"] is True
    assert st["fleet_agent_operational"] is True
    assert st["fleet_agent_active"] is True