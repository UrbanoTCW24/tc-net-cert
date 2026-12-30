#!/usr/bin/env python3
"""Configure eight certification LAN ports and dual benches (official kit).

Wraps ``tc_net_cert.config.station_ports`` — same logic as the certifier wheel.
Preserves station, management MAC, and benches metadata except when remapping.

Usage:
  sudo /opt/tc-net-cert/venv/bin/python3 scripts/configure-8lan.py --yes
  sudo .../configure-8lan.py --swap
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _default_config() -> Path:
    return Path("/etc/tc-net-cert/config.yaml")


def swap_banks(config_path: Path, *, dry_run: bool = False) -> int:
    from tc_net_cert.config.loader import config_to_document, load_config, normalize_mac, parse_config, save_config
    from tc_net_cert.config.station_ports import backup_config

    config, _ = load_config(config_path)
    names = sorted(config.ports.keys(), key=lambda n: int("".join(c for c in n if c.isdigit()) or "0"))
    bank_a = [n for n in names if n.startswith("LAN") and int("".join(c for c in n if c.isdigit()) or "0") <= 4]
    bank_b = [n for n in names if n.startswith("LAN") and int("".join(c for c in n if c.isdigit()) or "0") >= 5]
    if len(bank_a) < 4 or len(bank_b) < 4:
        print("Se requieren LAN1–LAN8 configurados para --swap.", file=sys.stderr)
        return 1

    document = config_to_document(config)
    ports = document.setdefault("ports", {})
    if not isinstance(ports, dict):
        print("config.yaml: ports inválido.", file=sys.stderr)
        return 1

    pairs = list(zip(bank_a[:4], bank_b[:4], strict=True))
    for left, right in pairs:
        if left not in ports or right not in ports:
            print(f"Falta {left} o {right} en ports.", file=sys.stderr)
            return 1
        lm = normalize_mac(str(ports[left].get("mac", "")))
        rm = normalize_mac(str(ports[right].get("mac", "")))
        ports[left]["mac"] = rm
        ports[right]["mac"] = lm

    benches = document.setdefault("benches", {})
    if isinstance(benches, dict):
        benches["A"] = {"label": "Banco A", "ports": list(bank_a[:4])}
        benches["B"] = {"label": "Banco B", "ports": list(bank_b[:4])}

    print("Intercambio A↔B (MAC LAN1–4 ↔ LAN5–8):")
    for left, right in pairs:
        print(f"  {left} ↔ {right}")

    if dry_run:
        print("(dry-run: no se escribió config)")
        return 0

    backup = backup_config(config_path)
    if backup:
        print(f"Respaldo: {backup}")
    save_config(parse_config(document), config_path)
    print(f"Actualizado {config_path}")
    return 0


def configure_eight(config_path: Path, *, auto_yes: bool) -> int:
    import os

    os.environ.setdefault("TC_NET_CERT_LAYOUT", "8lan")
    from tc_net_cert.config.station_ports import plan_and_apply_ports

    outcome = plan_and_apply_ports(config_path, auto_confirm=auto_yes)
    for line in outcome.messages:
        print(line)
    if outcome.changed and len(outcome.messages) == 0:
        print("Puertos actualizados.")
    return outcome.exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Configuración oficial 8 LAN + bancos A/B.")
    parser.add_argument("--config", type=Path, default=_default_config())
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirmar asignación o remapeo sin prompt.",
    )
    parser.add_argument(
        "--swap",
        action="store_true",
        help="Intercambiar MAC de banco A (LAN1–4) y banco B (LAN5–8); no redescubre NICs.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Con --swap, solo muestra cambios.")
    parser.add_argument(
        "--bench",
        choices=("A", "B"),
        default="",
        help="Remapear solo un banco (delega a station_ports).",
    )
    args = parser.parse_args(argv)

    if not args.config.is_file():
        print(f"No existe {args.config}", file=sys.stderr)
        return 1

    if args.swap:
        return swap_banks(args.config, dry_run=args.dry_run)

    if args.bench:
        from tc_net_cert.config.station_ports import plan_and_apply_bench_ports

        outcome = plan_and_apply_bench_ports(
            args.config,
            args.bench,
            auto_confirm=args.yes,
        )
        for line in outcome.messages:
            print(line)
        return outcome.exit_code

    return configure_eight(args.config, auto_yes=args.yes)


if __name__ == "__main__":
    raise SystemExit(main())