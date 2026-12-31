"""Los scripts OTA se ejecutan en Ubuntu: no pueden llevar CRLF."""

from pathlib import Path

from tc_net_cert.fleet.command_executor import _ensure_lf

OTA = Path(__file__).resolve().parents[1] / "package-overlay" / "tc_net_cert" / "ota"


def test_bundled_ota_files_use_lf():
    files = [p for p in OTA.iterdir() if p.suffix in {".sh", ".py", ".service", ".timer"}]
    assert files
    assert [p.name for p in files if b"\r\n" in p.read_bytes()] == []


def test_ensure_lf_repairs_installed_script(tmp_path):
    script = tmp_path / "apply-update.sh"
    script.write_bytes(b"#!/usr/bin/env bash\r\nset -euo pipefail\r\n")
    _ensure_lf(script)
    assert script.read_bytes() == b"#!/usr/bin/env bash\nset -euo pipefail\n"
