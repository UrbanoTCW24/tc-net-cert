from __future__ import annotations

from unittest import mock

from tc_net_cert.fleet import heartbeat_report as hr


def test_merge_nonempty_keeps_version_when_overlay_empty():
    base = {"app_version": "1.3.9", "tool_number": "TOOL-002"}
    merged = hr._merge_nonempty(base, {"app_version": "", "tool_number": ""})
    assert merged["app_version"] == "1.3.9"
    assert merged["tool_number"] == "TOOL-002"


def test_build_heartbeat_report_uses_version_when_post_check_fails():
    with mock.patch.object(hr, "_baseline_report", return_value={"app_version": "1.3.9", "station_code": "LAB-006"}):
        with mock.patch.object(hr, "_run_post_check_script", return_value=({}, "boom")):
            with mock.patch(
                "tc_net_cert.fleet.identity_inspect.build_identity_report",
                side_effect=ImportError("no"),
            ):
                report = hr.build_heartbeat_report()
    assert report["app_version"] == "1.3.9"
    assert report["installed_version"] == "1.3.9"
    assert "post_check" in "".join(report.get("telemetry_errors") or [])