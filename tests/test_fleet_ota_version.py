"""OTA remoto: omitir apply-update si ya está en versión objetivo."""

from unittest.mock import patch


def test_skip_ota_when_versions_match():
    from tc_net_cert.fleet import command_executor as ce

    payload = {
        "version": "1.3.8",
        "url": "https://github.com/example/tc_net_cert-1.3.8-py3-none-any.whl",
        "sha256": "a" * 64,
    }
    with patch.object(ce, "_apply_update") as mock_apply:
        with patch.object(ce, "station_idle_for_ota", return_value=(True, "")):
            with patch("tc_net_cert.version.__version__", "1.3.8"):
                ok, result, err = ce.execute_command("ota_update", payload)
    mock_apply.assert_not_called()
    assert ok is True
    assert result.get("skipped") is True
    assert err == ""