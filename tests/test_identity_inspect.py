"""Tests for fleet identity_inspect (read-only report)."""

from __future__ import annotations

import json
from unittest import mock

from tc_net_cert.fleet import identity_inspect as ii


def test_build_identity_report_excludes_secrets():
    with mock.patch.object(ii, "install_fingerprint", return_value="abc" * 21 + "a"):
        with mock.patch.object(ii, "read_identity_cache", return_value={"station_code": "LAB-005"}):
            with mock.patch.object(ii, "_fleet_agent_safe", return_value={"fleet_agent_state_present": False, "fleet_station_code": "", "fleet_fingerprint": "", "fleet_token_present": False, "release_manifest_url": ""}):
                with mock.patch.object(ii, "_config_station_and_mac", return_value=("LAB-005", "aa:bb:cc:dd:ee:ff")):
                    with mock.patch.object(ii, "_lan_snapshot", return_value={"port_count": 8, "bench_layout": "8lan"}):
                        report = ii.build_identity_report()
    assert report["install_fingerprint"].startswith("abc")
    assert "agent_token" not in report
    assert report.get("fleet_token_present") is False
    assert report["station_code"] == "LAB-005"
    assert report["inspect_kind"] == "identity_inspect"


def test_identity_conflicts_detects_lab_mismatch():
    issues = ii._identity_conflicts(
        fingerprint="fp1",
        cached_code="LAB-005",
        config_station="LAB-006",
        fleet_code="",
        fleet_fp="",
    )
    assert any("lab_id_mismatch" in x for x in issues)


def test_command_executor_identity_inspect_kind():
    from tc_net_cert.fleet import command_executor as ce

    payload = {"ok": True, "install_fingerprint": "x", "station_code": "LAB-005"}
    with mock.patch.object(ce, "_run_json_module", return_value=(True, payload, "")):
        ok, data, err = ce.execute_command("identity_inspect", {})
    assert ok and data["station_code"] == "LAB-005" and not err


def test_main_prints_json(capsys):
    with mock.patch.object(ii, "build_identity_report", return_value={"ok": True}):
        ii.main()
    out = capsys.readouterr().out.strip()
    assert json.loads(out)["ok"] is True


def test_unreadable_supabase_env_is_treated_as_missing():
    with mock.patch.object(ii.Path, "read_text", side_effect=PermissionError(13, "Permission denied")):
        assert ii._release_manifest_from_env() == ""
        assert ii._fleet_central_configured() is False
