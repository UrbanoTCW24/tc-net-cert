"""Poll periódico: sin ensure-fleet-systemd ni restart de timer."""

from pathlib import Path


def test_fleet_central_poll_script_is_thin():
    root = Path(__file__).resolve().parents[1]
    script = root / "scripts" / "fleet-central-poll.sh"
    text = script.read_text(encoding="utf-8")
    assert "ensure-fleet-systemd" not in text
    assert "systemctl restart" not in text
    assert "curl " not in text
    assert "central_poll" in text