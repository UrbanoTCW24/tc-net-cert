from pathlib import Path

from tc_net_cert.config.loader import load_config
from tc_net_cert.config.station_ports import _layout_satisfied, _merge_port_layout, resolve_layout_target
from tc_net_cert.core.models import InterfaceRecord
from tc_net_cert.network.discovery import sort_deterministic

_ROOT = Path(__file__).resolve().parents[1]


def test_resolve_layout_target_auto_8():
    assert resolve_layout_target(visible_count=9) == 8
    assert resolve_layout_target(visible_count=6) == 4


def test_resolve_layout_target_8lan_env(monkeypatch):
    monkeypatch.setenv("TC_NET_CERT_LAYOUT", "8lan")
    assert resolve_layout_target(visible_count=10) == 8
    monkeypatch.setenv("TC_NET_CERT_LAYOUT", "4lan")
    assert resolve_layout_target(visible_count=10) == 4


def test_sort_deterministic_pci_then_mac():
    records = [
        InterfaceRecord(name="eth2", mac="aa:bb:cc:dd:ee:02", pci_address="0000:02:00.0"),
        InterfaceRecord(name="eth1", mac="aa:bb:cc:dd:ee:01", pci_address="0000:01:00.0"),
        InterfaceRecord(name="eth0", mac="aa:bb:cc:dd:ee:00", pci_address="0000:01:00.0"),
    ]
    ordered = sort_deterministic(records)
    assert [r.name for r in ordered] == ["eth0", "eth1", "eth2"]


def test_layout_satisfied_requires_all_lan_slots():
    cfg, _ = load_config(_ROOT / "provision" / "config_4lan.yaml.example")
    by_mac = {
        f"aa:bb:cc:dd:ee:0{i}": InterfaceRecord(name=f"enp{i}", mac=f"aa:bb:cc:dd:ee:0{i}")
        for i in range(1, 5)
    }
    assert not _layout_satisfied(cfg, 8, by_mac)
    assert _layout_satisfied(cfg, 4, by_mac)


def test_merge_port_layout_fills_bank_b():
    cfg, _ = load_config(_ROOT / "provision" / "config_4lan.yaml.example")
    pool = [
        InterfaceRecord(name=f"enp{i}", mac=f"aa:bb:cc:dd:ee:{i:02x}") for i in range(5, 9)
    ]
    document = {"ports": {}, "benches": {}}
    _merge_port_layout(document, config=cfg, pool=list(pool), target=8)
    assert len(document["ports"]) == 8
    assert document["benches"]["B"]["ports"] == ["LAN5", "LAN6", "LAN7", "LAN8"]