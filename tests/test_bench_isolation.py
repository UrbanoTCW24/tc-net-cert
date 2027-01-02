"""Aislamiento estricto entre Banco A y Banco B + verificación OTA en server.py."""

from __future__ import annotations

import ast
from pathlib import Path
from unittest.mock import patch

from tc_net_cert.web import discover_benches as db


def test_down_bank_never_returns_static_portal_paths():
    fake_down = [
        {"iface": "ens8f0", "mac": "1a:4b:24:b4:20:da", "carrier": "0", "operstate": "down", "source": ""}
    ]
    with (
        patch.object(db, "portal_cables_for_macs", return_value=[]),
        patch.object(db, "_linked_nics", return_value=fake_down),
        patch.object(db, "_ethtool_linked", return_value=False),
        patch.object(db, "_misplaced_ont_hint", return_value=""),
    ):
        cables, err = db.resolve_bench_cables({"1a:4b:24:b4:20:da"}, "192.168.1.1")
    assert cables == []
    assert "Sin equipo conectado" in err


def test_same_serial_hex_and_ascii_rejected_on_second_bench():
    results = [
        {"ok": True, "bench_id": "A", "serial": "4857544372C542B4", "mac": "94:D2:BC:8D:15:26", "model": "HG8145X6-10"},
        {"ok": True, "bench_id": "B", "serial": "HWTC72C542B4", "mac": "94:D2:BC:8D:15:26", "model": "HG8145X6-10"},
    ]
    with (
        patch.object(db, "load_all_bench_identities", return_value={}),
        patch.object(db, "clear_bench_reading") as mock_clear,
    ):
        db._enforce_unique_bench_devices(results, searched_ids={"A", "B"})
    assert results[0]["ok"] is True
    assert results[1]["ok"] is False
    assert "serial" not in results[1]
    assert "Banco A" in results[1]["error"]
    mock_clear.assert_called_once_with("B")


def test_single_bank_search_colliding_with_other_stored_bench_rejected():
    results = [
        {"ok": True, "bench_id": "B", "serial": "BS10007554006224", "mac": "54:7E:1A:31:2E:D0", "model": "CG-2200"},
    ]
    stored = {"A": {"serial": "BS10007554006224", "mac": "54:7E:1A:31:2E:D0", "model": "CG-2200"}}
    with (
        patch.object(db, "load_all_bench_identities", return_value=stored),
        patch.object(db, "clear_bench_reading") as mock_clear,
    ):
        db._enforce_unique_bench_devices(results, searched_ids={"B"})
    assert results[0]["ok"] is False
    assert "Banco A" in results[0]["error"]
    mock_clear.assert_called_once_with("B")


def test_server_do_post_does_not_shadow_time_module():
    srv_file = Path(__file__).resolve().parents[1] / "package-overlay" / "tc_net_cert" / "web" / "server.py"
    tree = ast.parse(srv_file.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "do_POST":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Import):
                    for alias in sub.names:
                        assert (alias.asname or alias.name) != "time"
