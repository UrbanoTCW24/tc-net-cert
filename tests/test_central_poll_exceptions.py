"""Toda orden tomada en lease debe cerrarse con complete, aunque falle con excepción."""

import subprocess
from unittest.mock import patch

import pytest

from tc_net_cert.fleet import central_poll as cp
from tc_net_cert.fleet import idle_guard

EXECUTE = "tc_net_cert.fleet.command_executor.execute_command"


def _run(*kinds, idle=(True, ""), **execute):
    commands = [{"id": f"cmd-{i}", "kind": k, "payload": {}} for i, k in enumerate(kinds)]
    with patch.multiple(
        cp,
        register_fleet_agent=lambda: {"ok": True, "station_code": "LAB-005"},
        _refresh_management_mac=lambda: None,
        _post_check=lambda: {"app_version": "1.3.8"},
        central_url=lambda: "https://fleet.example",
        enroll=lambda report: {"ok": True},
        heartbeat=lambda report: {"ok": True},
        poll_commands=lambda: {"ok": True, "commands": commands},
    ), patch.object(idle_guard, "station_idle_for_ota", return_value=idle), patch(
        EXECUTE, **execute
    ), patch.object(cp, "complete_command", return_value={"ok": True}) as complete:
        cp.run_once()
    return complete


@pytest.mark.parametrize(
    "exc",
    [OSError("sin red"), ValueError("manifiesto incompleto"), subprocess.TimeoutExpired("bash", 600)],
)
def test_exception_is_reported_as_failed(exc):
    complete = _run("ota_update", side_effect=exc)

    complete.assert_called_once()
    kwargs = complete.call_args.kwargs
    assert kwargs["ok"] is False
    assert "deferred" not in kwargs["result"]
    assert kwargs["error"].startswith(type(exc).__name__)


def test_exception_does_not_block_next_command():
    complete = _run("ota_update", "diagnostics", side_effect=[OSError("sin red"), (True, {}, "")])

    assert [c.kwargs["ok"] for c in complete.call_args_list] == [False, True]


def test_busy_station_is_still_deferred():
    complete = _run("ota_update", idle=(False, "certificación activa"), return_value=(True, {}, ""))

    complete.assert_called_once_with(
        "cmd-0", ok=False, result={"deferred": True}, error="certificación activa"
    )


def test_old_idle_guard_only_affects_lan_autoconfig(monkeypatch):
    """Módulos mezclados: un idle_guard 1.3.8 no debe impedir OTA ni diagnostics."""
    monkeypatch.delattr(idle_guard, "station_operational_for_network_change")
    complete = _run("ota_update", "diagnostics", "lan_autoconfig", return_value=(True, {}, ""))

    assert [c.kwargs["ok"] for c in complete.call_args_list] == [True, True, False]
    assert complete.call_args.kwargs["error"].startswith("ImportError")
