#!/usr/bin/env python3
"""Confirmación central (PC administrativa): inventario Supabase vs evidencia bootstrap."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _load_env(path: Path) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        fields[key.strip()] = value.strip()
    return fields


def _connect(settings_path: Path):
    from tc_net_cert.storage.supabase_runs import _settings, _settings_error
    import psycopg

    err = _settings_error(settings_path)
    if err:
        raise RuntimeError(err)
    targets = _settings(settings_path)
    if not targets:
        raise RuntimeError("Sin destinos de conexión.")
    last = "sin conexión"
    for target in targets:
        try:
            return psycopg.connect(**target, connect_timeout=12)
        except Exception as exc:
            last = str(exc)[:160]
    raise RuntimeError(last)


def query_station(conn, lab_id: str) -> dict:
    out: dict = {"lab_id": lab_id, "lab_stations": {}, "lab_tools": {}, "ont_runs_recent": 0}
    with conn.cursor() as cur:
        cur.execute(
            """
            select station_code, hostname, app_version, bench_layout, last_seen_at
            from public.lab_stations
            where station_code = %s
            """,
            (lab_id,),
        )
        row = cur.fetchone()
        if row:
            out["lab_stations"] = {
                "station_code": row[0],
                "hostname": row[1],
                "app_version": row[2],
                "bench_layout": row[3],
                "last_seen_at": str(row[4] or ""),
            }
        cur.execute(
            """
            select tool_number, station_id, mac_host, installed_version
            from public.lab_tools
            where station_id = %s
            order by tool_number
            limit 5
            """,
            (lab_id,),
        )
        tools = []
        for r in cur.fetchall():
            tools.append(
                {
                    "tool_number": r[0],
                    "station_id": r[1],
                    "mac_host": r[2],
                    "installed_version": r[3],
                }
            )
        out["lab_tools"] = tools
        cur.execute(
            """
            select count(*)::int
            from public.ont_runs
            where station = %s
              and recorded_at > now() - interval '365 days'
            """,
            (lab_id,),
        )
        cnt = cur.fetchone()
        out["ont_runs_recent"] = int(cnt[0] if cnt else 0)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", required=True, help="Ruta a supabase.env (HQ, no commitear)")
    parser.add_argument(
        "--evidence",
        help="JSON generado por fleet-bootstrap.ps1 (opcional)",
    )
    parser.add_argument("--lab-ids", nargs="+", default=["LAB-002", "LAB-005"])
    parser.add_argument("--min-version", default="1.3.6", help="Versión mínima esperada en lab_stations")
    args = parser.parse_args()

    env_path = Path(args.env)
    if not env_path.is_file():
        print(json.dumps({"ok": False, "error": f"No existe {env_path}"}))
        return 1

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "package-overlay"))

    evidence = {}
    if args.evidence:
        evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8"))

    try:
        conn = _connect(env_path)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    report: dict = {"ok": True, "stations": [], "evidence": evidence}
    try:
        with conn:
            for lab in args.lab_ids:
                row = query_station(conn, lab)
                app_ver = str((row.get("lab_stations") or {}).get("app_version") or "")
                row["version_ok"] = app_ver.startswith(args.min_version[:3]) or app_ver >= args.min_version
                if not row.get("lab_stations"):
                    report["ok"] = False
                    row["version_ok"] = False
                report["stations"].append(row)
    finally:
        conn.close()

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())