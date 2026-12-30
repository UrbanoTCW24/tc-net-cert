"""Tras OTA remoto exitoso, segundo heartbeat con reporte post_check."""

from unittest.mock import MagicMock, patch


def test_heartbeat_after_successful_ota():
    from tc_net_cert.fleet import central_poll as cp

    cmd = {"id": "cmd-1", "kind": "ota_update", "payload": {"version": "9.9.9"}}
    polled = {"ok": True, "commands": [cmd]}

    with patch.object(cp, "register_fleet_agent", return_value={"ok": True, "station_code": "LAB-005"}):
        with patch.object(cp, "_post_check", side_effect=[{"app_version": "1.3.7"}, {"app_version": "1.3.8"}]):
            with patch.object(cp, "central_url", return_value="https://fleet.example"):
                with patch.object(cp, "enroll", return_value={"ok": True}):
                    with patch.object(cp, "heartbeat", return_value={"ok": True}) as mock_hb:
                        with patch.object(cp, "poll_commands", return_value=polled):
                            with patch(
                                "tc_net_cert.fleet.command_executor.execute_command",
                                return_value=(True, {"version": "1.3.8"}, ""),
                            ):
                                with patch.object(cp, "complete_command", return_value={"ok": True}):
                                    with patch(
                                        "tc_net_cert.fleet.idle_guard.station_idle_for_ota",
                                        return_value=(True, ""),
                                    ):
                                        out = cp.run_once()

    assert out.get("ok") is True
    assert mock_hb.call_count == 2
    assert mock_hb.call_args_list[1].args[0].get("app_version") == "1.3.8"