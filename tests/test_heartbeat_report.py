from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from tc_net_cert.fleet import heartbeat_report as hr


def test_merge_nonempty_keeps_version_when_overlay_empty():
    base = {"app_version": "1.3.9", "tool_number": "TOOL-002"}
    merged = hr._merge_nonempty(base, {"app_version": "", "tool_number": ""})
    assert merged["app_version"] == "1.3.9"
    assert merged["tool_number"] == "TOOL-002"


def test_build_heartbeat_report_uses_version_when_identity_fails():
    with mock.patch.object(hr, "_baseline_report", return_value={"app_version": "1.3.9", "station_code": "LAB-006"}):
        with mock.patch(
            "tc_net_cert.fleet.identity_inspect.build_identity_report",
            side_effect=ImportError("no"),
        ):
            report = hr.build_heartbeat_report()
    assert report["app_version"] == "1.3.9"
    assert report["installed_version"] == "1.3.9"
    assert "identity_inspect" in "".join(report.get("telemetry_errors") or [])


def test_report_never_runs_a_shell_script():
    """fleet-post-check.sh ejecuta este módulo: llamarlo desde aquí agota la memoria."""
    with mock.patch("subprocess.run", side_effect=OSError("bloqueado")) as run:
        hr.build_heartbeat_report()
    assert [c.args[0] for c in run.call_args_list if c.args[0][0] in {"bash", "sh"}] == []


@pytest.mark.skipif(sys.platform == "win32", reason="requiere Bash de Linux")
def test_post_check_script_finishes_with_one_json_line(tmp_path):
    python = tmp_path / "bin" / "python3"
    python.parent.mkdir()
    python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    python.chmod(0o755)
    script = Path(hr.__file__).resolve().parents[1] / "ota" / "fleet-post-check.sh"
    proc = subprocess.run(
        ["bash", str(script)],
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "TC_NET_CERT_VENV": str(tmp_path)},
    )
    assert json.loads(proc.stdout)["app_version"]
