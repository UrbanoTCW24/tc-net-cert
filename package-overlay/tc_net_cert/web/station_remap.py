"""Remapeo LAN compartido: panel local y Fleet Central (mismo motor station_ports)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from tc_net_cert.fleet.idle_guard import station_idle_for_ota

DEFAULT_CONFIG = Path("/etc/tc-net-cert/config.yaml")
VENV_PYTHON = Path("/opt/tc-net-cert/venv/bin/python3")


def _python() -> str:
    if VENV_PYTHON.is_file():
        return str(VENV_PYTHON)
    return sys.executable


def execute_port_remap(
    config_path: Path,
    *,
    bench: str = "",
    layout: str = "",
    swap: bool = False,
    restore_backup: str = "",
    auto_confirm: bool = True,
) -> dict:
    """Idle guard, backup, inventory. Sin shell arbitrario."""
    idle, reason = station_idle_for_ota()
    if not idle:
        return {"ok": False, "error": reason, "messages": [], "inventory": {}}

    config_path = Path(config_path)
    if restore_backup:
        if restore_backup.lower() == "latest":
            candidates = sorted(
                (p for p in config_path.parent.glob(f"{config_path.name}.bak*") if p.is_file()),
                key=lambda p: p.stat().st_mtime_ns,
                reverse=True,
            )
            if not candidates:
                return {
                    "ok": False,
                    "error": f"No hay archivos de respaldo ({config_path.name}.bak-*) en {config_path.parent}.",
                    "messages": [],
                    "inventory": {},
                }
            src = candidates[0]
        else:
            src = Path(restore_backup)
            if not src.is_file():
                return {"ok": False, "error": "Respaldo no encontrado", "messages": [], "inventory": {}}
        from shutil import copy2

        from tc_net_cert.config.station_ports import backup_config, build_port_inventory
        from tc_net_cert.config.loader import load_config
        from tc_net_cert.core.executor import SystemExecutor

        backup_config(config_path)
        copy2(src, config_path)
        config, _ = load_config(config_path)
        inv = build_port_inventory(SystemExecutor(), config)
        return {
            "ok": True,
            "messages": [f"Configuración restaurada desde {src.name}"],
            "inventory": inv,
            "backup": "",
        }

    prev_layout = os.environ.get("TC_NET_CERT_LAYOUT")
    if layout in {"auto", "4lan", "8lan"}:
        os.environ["TC_NET_CERT_LAYOUT"] = layout

    try:
        if swap:
            swap_script = Path("/opt/tc-net-cert/scripts/configure-8lan.py")
            if not swap_script.is_file():
                return {"ok": False, "error": "Falta configure-8lan.py", "messages": [], "inventory": {}}
            proc = subprocess.run(
                [_python(), str(swap_script), "--config", str(config_path), "--swap"],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            code = proc.returncode
            from tc_net_cert.config.loader import load_config
            from tc_net_cert.config.station_ports import build_port_inventory
            from tc_net_cert.core.executor import SystemExecutor

            config, _ = load_config(config_path)
            inv = build_port_inventory(SystemExecutor(), config)
            return {
                "ok": code == 0,
                "messages": ["Intercambio bancos A↔B completado" if code == 0 else "swap falló"],
                "inventory": inv,
                "error": "" if code == 0 else "No se pudo intercambiar bancos",
            }

        bench = bench.strip().upper()
        if bench in {"A", "B"}:
            from tc_net_cert.config.station_ports import plan_and_apply_bench_ports

            outcome = plan_and_apply_bench_ports(
                config_path,
                bench,
                auto_confirm=auto_confirm,
            )
        else:
            from tc_net_cert.config.station_ports import plan_and_apply_ports

            outcome = plan_and_apply_ports(
                config_path,
                auto_confirm=auto_confirm,
            )
        ok = outcome.exit_code == 0
        return {
            "ok": ok,
            "messages": outcome.messages,
            "inventory": outcome.inventory,
            "backup": str(outcome.backup) if outcome.backup else "",
            "error": "" if ok else (outcome.messages[-1] if outcome.messages else "Remapeo falló"),
        }
    finally:
        if prev_layout is None:
            os.environ.pop("TC_NET_CERT_LAYOUT", None)
        else:
            os.environ["TC_NET_CERT_LAYOUT"] = prev_layout


def run_via_subprocess(
    config_path: Path,
    *,
    bench: str = "",
    layout: str = "",
    swap: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Fallback si el panel no corre como root (mismo módulo CLI)."""
    args = [_python(), "-m", "tc_net_cert.config.station_ports", "--config", str(config_path), "--yes"]
    if layout in {"4lan", "8lan", "auto"}:
        args.extend(["--layout", layout])
    if bench in {"A", "B"}:
        args.extend(["--bench", bench])
    if swap:
        args = [
            _python(),
            str(Path("/opt/tc-net-cert/scripts/configure-8lan.py")),
            "--config",
            str(config_path),
            "--swap",
        ]
    return subprocess.run(args, capture_output=True, text=True, timeout=300, check=False)