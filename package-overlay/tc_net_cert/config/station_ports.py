"""Assign or validate LAN ports during USB install (no destructive network changes)."""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from tc_net_cert.config.benches import DEFAULT_BENCHES
from tc_net_cert.config.loader import (
    config_to_document,
    default_simultaneous_pairs,
    load_config,
    normalize_mac,
    parse_config,
    save_config,
)
from tc_net_cert.core.executor import SystemExecutor
from tc_net_cert.core.models import AppConfig, InterfaceRecord
from tc_net_cert.network.discovery import (
    candidates,
    discover_interfaces,
    index_by_mac,
    sort_deterministic,
)
from tc_net_cert.network.management import detect_management, mark_protected, pin_management_mac


@dataclass
class PortLayoutResult:
    changed: bool
    kept: bool
    backup: Path | None = None
    messages: list[str] = field(default_factory=list)
    exit_code: int = 0
    inventory: dict = field(default_factory=dict)


def backup_config(path: Path) -> Path | None:
    if not path.is_file():
        return None
    stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"config.yaml.bak-{stamp}")
    shutil.copy2(path, dest)
    return dest


def _mark_lab_interfaces(
    executor: SystemExecutor,
    interfaces: list[InterfaceRecord],
    *,
    management_mac: str = "",
) -> list[InterfaceRecord]:
    plane = detect_management(executor, interfaces)
    marked = mark_protected(interfaces, plane)
    return pin_management_mac(marked, management_mac)


def resolve_layout_target(*, visible_count: int, configured_count: int = 0) -> int:
    layout = os.environ.get("TC_NET_CERT_LAYOUT", "auto").strip().lower()
    if layout == "8lan":
        if visible_count >= 8:
            return 8
        if visible_count >= 4:
            return 4
        return max(visible_count, 0)
    if layout == "4lan":
        return min(4, visible_count) if visible_count else 4
    if visible_count >= 8:
        return 8
    if visible_count >= 4:
        return 4
    return visible_count


def _layout_satisfied(config: AppConfig, target: int, by_mac: dict[str, InterfaceRecord]) -> bool:
    if target <= 0:
        return False
    for index in range(1, target + 1):
        name = f"LAN{index}"
        port = config.ports.get(name)
        if port is None:
            return False
        try:
            mac = normalize_mac(port.mac)
        except Exception:
            return False
        record = by_mac.get(mac)
        if record is None or record.excluded or record.protected:
            return False
    return True


def _recover_lab_namespaces(executor: SystemExecutor, config_path: Path) -> list[str]:
    from tc_net_cert.orchestration.bench_recover import recover_bench

    lines: list[str] = []
    for bench_id in ("A", "B"):
        lines.extend(recover_bench(executor, bench_id, config_path=config_path))
    return lines


def build_port_inventory(
    executor: SystemExecutor,
    config: AppConfig,
    *,
    marked: list[InterfaceRecord] | None = None,
    by_mac: dict[str, InterfaceRecord] | None = None,
) -> dict:
    if marked is None:
        marked = _mark_lab_interfaces(
            executor,
            discover_interfaces(executor),
            management_mac=config.management_mac,
        )
    if by_mac is None:
        try:
            by_mac = index_by_mac(marked)
        except RuntimeError:
            by_mac = {}
    usable = sort_deterministic(candidates(marked))
    target = resolve_layout_target(visible_count=len(usable), configured_count=len(config.ports))

    mac_to_lan: dict[str, str] = {}
    for name, port in config.ports.items():
        try:
            mac_to_lan[normalize_mac(port.mac)] = name
        except Exception:
            continue

    def _carrier(name: str) -> str:
        try:
            raw = (Path("/sys/class/net") / name / "carrier").read_text(encoding="utf-8").strip()
            return "up" if raw == "1" else "down"
        except OSError:
            return "unknown"

    def _iface_row(record: InterfaceRecord) -> dict:
        driver = record.driver or ""
        if record.vendor:
            driver = f"{driver} ({record.vendor})".strip()
        return {
            "kernel": record.name,
            "mac": record.mac,
            "pci": record.pci_address,
            "driver": driver,
            "operstate": record.operstate,
            "carrier": _carrier(record.name) if record.name else "unknown",
            "excluded": record.excluded,
            "exclusion_reason": record.exclusion_reason or "",
            "protected": record.protected,
            "protection_reasons": list(record.protection_reasons),
            "assigned_lan": mac_to_lan.get(record.mac.lower(), ""),
        }

    assigned: dict[str, dict] = {}
    for name, port in config.ports.items():
        kernel = ""
        try:
            rec = by_mac.get(normalize_mac(port.mac))
            kernel = rec.name if rec else ""
        except Exception:
            kernel = ""
        assigned[name] = {"mac": port.mac, "kernel": kernel}

    missing = [f"LAN{i}" for i in range(1, target + 1) if f"LAN{i}" not in config.ports]
    excluded_count = sum(1 for r in marked if r.excluded)
    protected_count = sum(1 for r in marked if r.protected)
    return {
        "layout": os.environ.get("TC_NET_CERT_LAYOUT", "auto"),
        "layout_target": target,
        "usable_count": len(usable),
        "configured_ports": len(config.ports),
        "missing_logical_ports": missing,
        "detected": [_iface_row(r) for r in marked],
        "usable": [_iface_row(r) for r in usable],
        "assigned": assigned,
        "management_mac": config.management_mac or "",
        "stats": {
            "detected_total": len(marked),
            "usable": len(usable),
            "excluded": excluded_count,
            "protected": protected_count,
            "assigned_logical": len(config.ports),
            "missing_logical": len(missing),
        },
    }


def _certification_candidates(
    executor: SystemExecutor,
    *,
    limit: int = 8,
    management_mac: str = "",
    marked: list[InterfaceRecord] | None = None,
) -> list[InterfaceRecord]:
    if marked is None:
        found = discover_interfaces(executor)
        marked = _mark_lab_interfaces(executor, found, management_mac=management_mac)
    usable = sort_deterministic(candidates(marked))
    return usable[:limit]


def _interface_table(records: list[InterfaceRecord]) -> str:
    lines = ["Interfaces detectadas (Ethernet de prueba, sin gestión/Wi‑Fi):"]
    if not records:
        lines.append("  (ninguna apta para certificación)")
        return "\n".join(lines)
    for record in records:
        flags = []
        if record.protected:
            flags.append("gestión")
        if record.excluded:
            flags.append(record.exclusion_reason or "excluida")
        if record.is_wireless:
            flags.append("inalámbrica")
        note = f" [{', '.join(flags)}]" if flags else ""
        lines.append(f"  {record.name}  {record.mac}{note}")
    return "\n".join(lines)


def _configured_port_issues(config: AppConfig, by_mac: dict[str, InterfaceRecord]) -> list[str]:
    issues: list[str] = []
    for logical, port in config.ports.items():
        try:
            mac = normalize_mac(port.mac)
        except Exception:
            issues.append(f"{logical}: MAC inválida")
            continue
        record = by_mac.get(mac)
        if record is None:
            issues.append(f"{logical}: MAC {mac} no está en esta PC")
            continue
        try:
            cfg_mac = normalize_mac(getattr(config, "management_mac", "") or "")
            if cfg_mac and mac == cfg_mac:
                issues.append(
                    f"{logical}: {mac} ({record.name}) es LAN de administración; no debe estar en ports"
                )
                continue
        except Exception:
            pass
        if record.is_wireless:
            issues.append(f"{logical}: {mac} ({record.name}) es inalámbrica")
        elif record.excluded:
            issues.append(f"{logical}: {mac} ({record.name}) excluida ({record.exclusion_reason})")
        elif record.protected:
            why = ", ".join(record.protection_reasons) or "gestión"
            issues.append(f"{logical}: {mac} ({record.name}) es de gestión ({why})")
    return issues


def _apply_port_layout(
    document: dict,
    visible: list[InterfaceRecord],
    *,
    operator: str,
    station: str,
) -> None:
    port_names = [f"LAN{index}" for index in range(1, len(visible) + 1)]
    document["ports"] = {name: {"mac": record.mac} for name, record in zip(port_names, visible, strict=True)}
    document["simultaneous_pairs"] = [list(pair) for pair in default_simultaneous_pairs(port_names)]
    document["require_profile_port_count"] = len(port_names) >= 4 and len(port_names) < 8
    if len(port_names) >= 8:
        document.setdefault("benches", {})
        if isinstance(document["benches"], dict):
            document["benches"]["A"] = {"label": "Banco A", "ports": port_names[:4]}
            document["benches"]["B"] = {"label": "Banco B", "ports": port_names[4:8]}
    document.setdefault("network", {})
    if isinstance(document["network"], dict):
        document["network"]["mode"] = document["network"].get("mode") or "dhcp"
    document["safe_mode"] = True
    document.setdefault("dhcp", {})
    if isinstance(document["dhcp"], dict):
        document["dhcp"]["backend"] = document["dhcp"].get("backend") or "dhcpcd"
    if not document.get("operator"):
        document["operator"] = operator or "operador"
    if not document.get("station"):
        document["station"] = (station or socket.gethostname() or "LAB")[:32]


def _merge_port_layout(
    document: dict,
    *,
    config: AppConfig,
    pool: list[InterfaceRecord],
    target: int,
) -> None:
    """Keep valid LAN assignments; fill LAN1..LAN{target} from pool in order."""
    port_names = [f"LAN{index}" for index in range(1, target + 1)]
    used: set[str] = set()
    ports_doc: dict[str, dict[str, str]] = {}
    for name in port_names:
        port = config.ports.get(name)
        if port is None:
            continue
        try:
            mac = normalize_mac(port.mac)
        except Exception:
            continue
        if mac and mac not in used:
            ports_doc[name] = {"mac": mac}
            used.add(mac)
    for name in port_names:
        if name in ports_doc:
            continue
        while pool:
            record = pool.pop(0)
            try:
                mac = normalize_mac(record.mac)
            except Exception:
                continue
            if not mac or mac in used:
                continue
            ports_doc[name] = {"mac": mac}
            used.add(mac)
            break
    ordered = [name for name in port_names if name in ports_doc]
    document["ports"] = {name: ports_doc[name] for name in ordered}
    document["simultaneous_pairs"] = [list(pair) for pair in default_simultaneous_pairs(ordered)]
    document["require_profile_port_count"] = len(ordered) >= 4 and len(ordered) < 8
    if len(ordered) >= 8:
        document.setdefault("benches", {})
        if isinstance(document["benches"], dict):
            document["benches"]["A"] = {"label": "Banco A", "ports": ordered[:4]}
            document["benches"]["B"] = {"label": "Banco B", "ports": ordered[4:8]}


def plan_and_apply_ports(
    config_path: Path,
    *,
    operator: str = "",
    station: str = "",
    auto_confirm: bool = False,
) -> PortLayoutResult:
    result = PortLayoutResult(changed=False, kept=False)
    config, _loaded = load_config(config_path)
    executor = SystemExecutor()
    found = discover_interfaces(executor)
    marked = _mark_lab_interfaces(executor, found, management_mac=config.management_mac)
    try:
        by_mac = index_by_mac(marked)
    except RuntimeError as exc:
        result.messages.append(f"Ambigüedad de red: {exc}")
        result.messages.append(_interface_table(candidates(marked)))
        result.messages.append(
            "Desconecta interfaces duplicadas o confirma con --yes tras revisar la tabla."
        )
        result.exit_code = 2 if not auto_confirm else 3
        return result

    visible = _certification_candidates(executor, management_mac=config.management_mac, marked=marked)
    first_time = not config.ports
    issues = _configured_port_issues(config, by_mac) if config.ports else []
    target = resolve_layout_target(visible_count=len(visible), configured_count=len(config.ports))
    result.inventory = build_port_inventory(executor, config, marked=marked, by_mac=by_mac)
    result.messages.append(
        f"Layout objetivo: {target} LAN "
        f"(TC_NET_CERT_LAYOUT={os.environ.get('TC_NET_CERT_LAYOUT', 'auto')}; "
        f"detectadas {len(visible)} NIC de prueba)."
    )

    satisfied = config.ports and not issues and _layout_satisfied(config, target, by_mac)
    if satisfied:
        document = config_to_document(config)
        document["simultaneous_pairs"] = [list(pair) for pair in default_simultaneous_pairs(list(config.ports.keys()))]
        if len(config.ports) < 4:
            document["require_profile_port_count"] = False
        save_config(parse_config(document), config_path)
        result.kept = True
        result.messages.append("Puertos conservados: asignación completa para el layout objetivo.")
        for logical, port in config.ports.items():
            record = by_mac[normalize_mac(port.mac)]
            result.messages.append(f"  {logical}  {port.mac}  {record.name}")
        result.messages.append(f"Pares simultáneos: {document['simultaneous_pairs']}")
        if len(config.ports) < 4:
            result.messages.append(
                f"Advertencia: solo {len(config.ports)} LAN. "
                "La certificación completa de 4 puertos no aplica hasta conectar más Ethernet."
            )
        return result

    recover_lines = _recover_lab_namespaces(executor, config_path)
    if recover_lines:
        result.messages.append("Namespaces de laboratorio:")
        result.messages.extend(f"  {line}" for line in recover_lines)
        found = discover_interfaces(executor)
        marked = _mark_lab_interfaces(executor, found, management_mac=config.management_mac)
        by_mac = index_by_mac(marked)
        visible = _certification_candidates(executor, management_mac=config.management_mac, marked=marked)

    if not visible:
        result.messages.append("No hay Ethernet apta para certificación (gestión/Wi‑Fi/virtual excluidas).")
        result.messages.append(_interface_table(marked))
        result.exit_code = 1
        return result

    if first_time:
        result.messages.append("Primera asignación de puertos en esta PC.")
    else:
        if target >= 8 and len(config.ports) < 8:
            result.messages.append(
                f"Ampliación a 8 LAN: faltan {target - len(config.ports)} puerto(s) lógico(s)."
            )
        else:
            result.messages.append("Se reasignarán o completarán los puertos de prueba en esta PC.")
        if issues:
            result.messages.append("Motivo:")
            result.messages.extend(f"  - {item}" for item in issues)
        elif target > len(config.ports):
            result.messages.append(
                f"Motivo: layout {target} LAN con solo {len(config.ports)} puerto(s) configurado(s)."
            )
    result.messages.append(_interface_table(visible))
    if len(visible) < 4:
        result.messages.append(
            f"Advertencia: {len(visible)} interfaz(es) de prueba. "
            "require_profile_port_count=false; no se declara certificación 4-LAN completa."
        )

    if not first_time and not auto_confirm:
        result.messages.append(
            "Confirma la asignación ejecutando de nuevo: sudo bash instalar.sh --yes"
        )
        result.exit_code = 2
        return result

    backup = backup_config(config_path)
    result.backup = backup
    if backup:
        result.messages.append(f"Respaldo: {backup}")

    document = config_to_document(config)
    sorted_visible = sort_deterministic(visible)
    if config.ports and not issues and target > len(config.ports):
        kept_macs = {
            normalize_mac(port.mac)
            for port in config.ports.values()
            if str(port.mac or "").strip()
        }
        pool = [r for r in sorted_visible if normalize_mac(r.mac) not in kept_macs]
        _merge_port_layout(document, config=config, pool=pool, target=target)
    elif config.ports and issues:
        pool = list(sorted_visible)
        _merge_port_layout(document, config=config, pool=pool, target=min(target, len(sorted_visible)))
    else:
        _apply_port_layout(document, sorted_visible[:target], operator=operator, station=station)
    if target >= 8 and len(document.get("ports") or {}) < 8:
        result.messages.append(
            f"AVISO: solo se asignaron {len(document.get('ports') or {})} de 8 LAN. "
            "Conecta o detecta más Ethernet de prueba y vuelve a remapear."
        )
        result.exit_code = 1 if len(document.get("ports") or {}) < 4 else result.exit_code
    save_config(parse_config(document), config_path)
    result.changed = True
    result.messages.append("Tarjetas asignadas:")
    for name, payload in document["ports"].items():
        mac = str(payload.get("mac") or "")
        record = by_mac.get(normalize_mac(mac))
        kernel = record.name if record else "?"
        result.messages.append(f"  {name}  {mac}  {kernel}")
    result.messages.append(f"Pares simultáneos: {document['simultaneous_pairs']}")
    if result.changed:
        ports = document.get("ports") or {}
        if len(ports) >= 8:
            for bid in ("A", "B"):
                result.messages.extend(
                    reconfigure_bench_lan(
                        executor,
                        bid,
                        config_path=config_path,
                        by_mac=by_mac,
                    )
                )
        elif len(ports) >= 4:
            result.messages.extend(
                reconfigure_bench_lan(
                    executor,
                    "A",
                    config_path=config_path,
                    by_mac=by_mac,
                )
            )
    result.inventory = build_port_inventory(executor, parse_config(document), marked=marked, by_mac=by_mac)
    return result


def _lan_order(name: str) -> int:
    digits = "".join(ch for ch in name if ch.isdigit())
    return int(digits or "0")


def plan_and_apply_bench_ports(
    config_path: Path,
    bench_id: str,
    *,
    operator: str = "",
    station: str = "",
    auto_confirm: bool = True,
) -> PortLayoutResult:
    """Assign LAN1–4 or LAN5–8 without disturbing the other bank when possible."""
    bench_id = bench_id.upper()
    if bench_id not in DEFAULT_BENCHES:
        return PortLayoutResult(
            changed=False,
            kept=False,
            messages=[f"Banco no reconocido: {bench_id}"],
            exit_code=1,
        )
    target_names = list(DEFAULT_BENCHES[bench_id].ports)
    other_id = "B" if bench_id == "A" else "A"
    other_names = list(DEFAULT_BENCHES[other_id].ports)
    result = PortLayoutResult(changed=False, kept=False)
    config, _loaded = load_config(config_path)
    executor = SystemExecutor()
    found = discover_interfaces(executor)
    marked = _mark_lab_interfaces(executor, found, management_mac=config.management_mac)
    try:
        by_mac = index_by_mac(marked)
    except RuntimeError as exc:
        result.messages.append(f"Ambigüedad de red: {exc}")
        result.exit_code = 2
        return result
    result.inventory = build_port_inventory(executor, config, marked=marked, by_mac=by_mac)
    recover_lines = _recover_lab_namespaces(executor, config_path)
    if recover_lines:
        result.messages.append("Namespaces de laboratorio:")
        result.messages.extend(f"  {line}" for line in recover_lines)
        found = discover_interfaces(executor)
        marked = _mark_lab_interfaces(executor, found, management_mac=config.management_mac)
        by_mac = index_by_mac(marked)
    visible = _certification_candidates(executor, management_mac=config.management_mac, marked=marked)
    visible_macs = {normalize_mac(record.mac) for record in visible}
    if bench_id == "B" and len(visible) < 8:
        result.messages.append(
            f"AVISO: {len(visible)} NIC de prueba (se necesitan 8 para LAN5–LAN8). "
            "Pulse «Remapear LAN1–LAN8» o configure-8lan.py --yes."
        )

    def mac_ok(mac: str) -> bool:
        try:
            normalized = normalize_mac(mac)
        except Exception:
            return False
        return normalized in visible_macs

    ports_doc: dict[str, dict[str, str]] = {}
    used: set[str] = set()

    for name in other_names:
        port = config.ports.get(name)
        if port and mac_ok(port.mac):
            normalized = normalize_mac(port.mac)
            if normalized not in used:
                ports_doc[name] = {"mac": normalized}
                used.add(normalized)

    for name in target_names:
        port = config.ports.get(name)
        if port and mac_ok(port.mac):
            normalized = normalize_mac(port.mac)
            if normalized not in used:
                ports_doc[name] = {"mac": normalized}
                used.add(normalized)

    try:
        blocked_mgmt = normalize_mac(config.management_mac or "")
    except Exception:
        blocked_mgmt = ""

    def usable(record: InterfaceRecord) -> bool:
        mac = normalize_mac(record.mac)
        if mac in used:
            return False
        if blocked_mgmt and mac == blocked_mgmt:
            return False
        return True

    pool = sort_deterministic([record for record in visible if usable(record)])
    for name in target_names:
        if name in ports_doc:
            continue
        assigned = False
        while pool:
            record = pool.pop(0)
            normalized = normalize_mac(record.mac)
            if normalized in used:
                continue
            ports_doc[name] = {"mac": normalized}
            used.add(normalized)
            assigned = True
            break
        if not assigned:
            result.messages.append(
                f"Banco {bench_id}: faltan adaptadores Ethernet ({name} sin NIC en el pool)."
            )
            result.messages.append(_interface_table(visible))
            result.exit_code = 1
            return result

    if not auto_confirm and config.ports:
        result.messages.append(f"Confirma con --yes para remapear banco {bench_id}.")
        result.exit_code = 2
        return result

    backup = backup_config(config_path)
    result.backup = backup
    if backup:
        result.messages.append(f"Respaldo: {backup}")

    document = config_to_document(config)
    merged: dict[str, dict[str, str]] = {
        name: {"mac": normalize_mac(port.mac)} for name, port in config.ports.items()
    }
    for name, entry in ports_doc.items():
        merged[name] = {"mac": entry["mac"]}
    ordered = sorted(merged.keys(), key=_lan_order)
    document["ports"] = {name: merged[name] for name in ordered}
    document["simultaneous_pairs"] = [list(pair) for pair in default_simultaneous_pairs(ordered)]
    document["require_profile_port_count"] = len(ordered) >= 4 and len(ordered) < 8
    document.setdefault("benches", {})
    if isinstance(document["benches"], dict):
        bank_a = [name for name in ordered if _lan_order(name) <= 4]
        bank_b = [name for name in ordered if _lan_order(name) >= 5]
        if bank_a:
            document["benches"]["A"] = {"label": "Banco A", "ports": bank_a}
        if bank_b:
            document["benches"]["B"] = {"label": "Banco B", "ports": bank_b}
    save_config(parse_config(document), config_path)
    result.changed = True
    result.messages.append(f"Banco {bench_id} remapeado:")
    for name in target_names:
        mac = ports_doc[name]["mac"]
        record = by_mac.get(mac)
        kernel = record.name if record else "?"
        result.messages.append(f"  {name}  {mac}  {kernel}")
    result.messages.append(f"Pares simultáneos: {document['simultaneous_pairs']}")
    result.messages.extend(
        reconfigure_bench_lan(
            executor,
            bench_id,
            config_path=config_path,
            by_mac=by_mac,
        )
    )
    config, _loaded = load_config(config_path)
    result.inventory = build_port_inventory(executor, config, marked=marked, by_mac=by_mac)
    return result


def reconfigure_bench_lan(
    executor: SystemExecutor,
    bench_id: str,
    *,
    config_path: Path,
    by_mac: dict | None = None,
) -> list[str]:
    """After remap: drop stale namespaces, link up, renew DHCP on that bench only."""
    from tc_net_cert.config.benches import DEFAULT_BENCHES
    from tc_net_cert.network.management import refresh_portal_links
    from tc_net_cert.orchestration.bench_recover import recover_bench

    bench_id = bench_id.upper()
    lines: list[str] = [f"Reconfigurando LAN del banco {bench_id}…"]
    lines.extend(recover_bench(executor, bench_id, config_path=config_path))
    config, _loaded = load_config(config_path)
    target_names = list(DEFAULT_BENCHES.get(bench_id, DEFAULT_BENCHES["A"]).ports)
    if by_mac is None:
        found = discover_interfaces(executor)
        by_mac = index_by_mac(
            _mark_lab_interfaces(executor, found, management_mac=config.management_mac)
        )
    port_macs: dict[str, str] = {}
    for logical in target_names:
        port = config.ports.get(logical)
        if port is None:
            continue
        port_macs[logical] = port.mac
        record = by_mac.get(normalize_mac(port.mac))
        iface = record.name if record else ""
        if not iface:
            lines.append(f"{logical}: sin interfaz en el kernel")
            continue
        up = executor.run(["ip", "link", "set", iface, "up"], timeout=10)
        if up.ok:
            lines.append(f"{logical}: {iface} enlace UP")
    try:
        lines.extend(refresh_portal_links(executor, port_macs))
    except Exception as exc:
        lines.append(f"DHCP: {exc}")
    lines.append(f"Banco {bench_id}: reconfiguración LAN terminada.")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate or assign certification LAN ports.")
    parser.add_argument("--config", type=Path, default=Path("/etc/tc-net-cert/config.yaml"))
    parser.add_argument("--operator", default="")
    parser.add_argument("--station", default="")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm port reassignment when MAC from another PC are missing.",
    )
    parser.add_argument(
        "--bench",
        choices=("A", "B"),
        default="",
        help="Remap only LAN1–4 (A) or LAN5–8 (B), keeping the other bank when possible.",
    )
    parser.add_argument(
        "--layout",
        choices=("auto", "4lan", "8lan"),
        default="",
        help="Objetivo de puertos (también env TC_NET_CERT_LAYOUT).",
    )
    args = parser.parse_args(argv)
    if args.layout:
        os.environ["TC_NET_CERT_LAYOUT"] = args.layout
    if args.bench:
        outcome = plan_and_apply_bench_ports(
            args.config,
            args.bench,
            operator=args.operator,
            station=args.station,
            auto_confirm=args.yes,
        )
    else:
        outcome = plan_and_apply_ports(
            args.config,
            operator=args.operator,
            station=args.station,
            auto_confirm=args.yes,
        )
    for line in outcome.messages:
        print(line)
    return outcome.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
