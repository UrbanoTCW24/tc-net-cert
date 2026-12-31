from __future__ import annotations

from unittest import mock

from tc_net_cert.fleet import idle_guard as ig


def test_station_idle_blocked_on_lab_id_mismatch():
    report = {
        "station_code": "LAB-005",
        "identity_conflicts": ["lab_id_mismatch:LAB-005,LAB-006"],
    }
    with mock.patch.object(ig, "update_lock_active", return_value=False):
        with mock.patch.object(ig, "certification_running", return_value=False):
            with mock.patch(
                "tc_net_cert.fleet.identity_inspect.build_identity_report",
                return_value=report,
            ):
                idle, reason = ig.station_idle_for_ota()
    assert idle is False
    assert "conflicto" in reason