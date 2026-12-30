#!/usr/bin/env python3
"""Push Production env vars to Vercel without printing secrets."""
from __future__ import annotations

import os
import secrets
import subprocess
import sys
from pathlib import Path

FLEET_ROOT = Path(__file__).resolve().parents[1]
ERP_ENV = Path.home() / "TC-ERP" / ".env.local"
SECRETS_DIR = FLEET_ROOT / ".secrets"
VAULT = SECRETS_DIR / "CREDENTIALS-VAULT.local"
MANIFEST = (
    "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/"
    "release/1.3.3/release/fleet-manifest.pilot.json"
)


def parse_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        out[key.strip()] = val.strip()
    return out


def vercel_env_add(name: str, value: str) -> None:
    cmd = (
        f'npx vercel env add {name} production --force --yes --sensitive --non-interactive'
    )
    proc = subprocess.run(
        cmd,
        input=value.encode("utf-8"),
        cwd=FLEET_ROOT,
        capture_output=True,
        shell=True,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).decode("utf-8", errors="replace")[:500]
        raise SystemExit(f"vercel env add {name} failed: {err}")


def main() -> None:
    if not ERP_ENV.is_file():
        raise SystemExit(f"Missing {ERP_ENV}")

    erp = parse_env(ERP_ENV)
    url = erp.get("NEXT_PUBLIC_SUPABASE_URL") or ""
    service = erp.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    if not url or not service:
        raise SystemExit("SUPABASE_URL or SERVICE_ROLE missing in TC-ERP .env.local")

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    admin = secrets.token_urlsafe(32)
    operator = secrets.token_urlsafe(32)

    vault_lines = [
        "# TC-LAB Fleet Central — vault local (NO GIT)",
        f"SUPABASE_URL={url}",
        f"SUPABASE_SERVICE_ROLE_KEY={service}",
        f"FLEET_ADMIN_API_KEY={admin}",
        f"FLEET_OPERATOR_API_KEY={operator}",
        f"FLEET_PILOT_MANIFEST_URL={MANIFEST}",
        "",
    ]
    VAULT.write_text("\n".join(vault_lines), encoding="utf-8")

    for key, val in (
        ("SUPABASE_URL", url),
        ("SUPABASE_SERVICE_ROLE_KEY", service),
        ("FLEET_ADMIN_API_KEY", admin),
        ("FLEET_OPERATOR_API_KEY", operator),
        ("FLEET_PILOT_MANIFEST_URL", MANIFEST),
    ):
        vercel_env_add(key, val)

    print("OK: Vercel Production env configured.")
    print(f"OK: vault at {VAULT}")


if __name__ == "__main__":
    main()