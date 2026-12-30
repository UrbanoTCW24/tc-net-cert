#!/usr/bin/env python3
"""Panel performance — verification for tc-net-cert 1.3.3+ (no duplicate patches).

Historically some stations patched ``storage/runs.py`` locally. The certified wheel
includes catalog caching in ``web/server.py`` and bounded ``listed_run_ids`` in
``storage/supabase_runs.py``. This script checks the installed venv and reports
whether a manual patch is still needed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _venv_root() -> Path:
    import os

    return Path(os.environ.get("PREFIX", "/opt/tc-net-cert"))


def _site_packages() -> Path | None:
    root = _venv_root() / "venv" / "lib"
    if not root.is_dir():
        return None
    for child in sorted(root.glob("python*/site-packages")):
        pkg = child / "tc_net_cert"
        if pkg.is_dir():
            return child
    return None


def _read(rel: str) -> str:
    site = _site_packages()
    if site is None:
        return ""
    path = site / rel
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def run_checks() -> int:
    site = _site_packages()
    if site is None:
        print("FAIL: no se encontró venv en /opt/tc-net-cert")
        return 1

    server = _read("tc_net_cert/web/server.py")
    supa = _read("tc_net_cert/storage/supabase_runs.py")
    runs = _read("tc_net_cert/storage/runs.py")

    ok_catalog = "_catalog_cached" in server and "_catalog_dedupe" in server
    ok_listed = "listed_run_ids" in supa and "forget_listed_run_ids" in supa

    try:
        from tc_net_cert.version import __version__
    except ImportError:
        __version__ = "?"

    print(f"tc-net-cert {__version__} @ {site}")
    print(f"  server catalog cache: {'OK' if ok_catalog else 'FALTA'}")
    print(f"  listed_run_ids cache: {'OK' if ok_listed else 'FALTA'}")

    # Legacy local patch marker (old hotfix touched list_runs / rglob)
    legacy_patch = "fix-panel-slow" in runs or "# panel-perf" in runs
    if legacy_patch:
        print("  AVISO: runs.py parece parcheado a mano — considere reinstalar wheel limpio.")
    else:
        print("  runs.py: sin marcador de parche legacy")

    if ok_catalog and ok_listed:
        print("\nPASS: no aplicar fix-panel-slow; reinicie solo el servicio si el panel quedó viejo en memoria:")
        print("  sudo systemctl restart tc-net-cert-web.service")
        return 0

    print("\nFAIL: wheel antiguo — actualice con apply-update.sh o repair-station-ota.sh")
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Verificar optimizaciones del panel (1.3.3+).")
    parser.parse_args()
    return run_checks()


if __name__ == "__main__":
    raise SystemExit(main())