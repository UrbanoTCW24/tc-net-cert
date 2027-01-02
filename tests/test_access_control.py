"""Unit tests for remote tool access control (revoke & re-enable from Fleet Central)."""

from __future__ import annotations

from tc_net_cert.config.access_control import (
    get_access_state,
    require_access_allowed,
    set_access_state,
)


def test_default_enabled_without_internet(tmp_path, monkeypatch):
    monkeypatch.setenv("TC_NET_CERT_ACCESS_PATH", str(tmp_path / "access_state.json"))
    st = get_access_state()
    assert st["enabled"] is True
    ok, msg = require_access_allowed()
    assert ok is True
    assert msg == ""


def test_revoke_and_reenable_persists(tmp_path, monkeypatch):
    monkeypatch.setenv("TC_NET_CERT_ACCESS_PATH", str(tmp_path / "access_state.json"))

    revoked = set_access_state(
        enabled=False,
        reason="Suspendida por HQ por auditoría",
        source="fleet",
        sync_cloud=False,
    )
    assert revoked["enabled"] is False
    ok, msg = require_access_allowed()
    assert ok is False
    assert "Suspendida por HQ por auditoría" in msg

    restored = set_access_state(
        enabled=True,
        reason="",
        source="fleet",
        sync_cloud=False,
    )
    assert restored["enabled"] is True
    ok2, msg2 = require_access_allowed()
    assert ok2 is True
    assert msg2 == ""
