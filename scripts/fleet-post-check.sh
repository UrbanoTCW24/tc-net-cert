#!/usr/bin/env bash
# Evidencia post-OTA/migración: IDs, LAN, manifiesto, agente (una línea JSON stdout).
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV="${TC_NET_CERT_VENV:-${PREFIX}/venv}"
CONFIG="${TC_NET_CERT_CONFIG:-/etc/tc-net-cert/config.yaml}"
SUPABASE_ENV="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"

export TC_NET_CERT_SUPABASE="${SUPABASE_ENV}"

"${VENV}/bin/python3" - <<'PY'
import json
import socket
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

out = {
    "hostname": socket.gethostname(),
    "app_version": "",
    "station_code": "",
    "tool_number": "",
    "management_mac": "",
    "port_count": 0,
    "bench_layout": "",
    "release_manifest_url": "",
    "fleet_agent_active": False,
    "ota_ready": False,
    "pending_runs_local": 0,
    "ok": False,
}

venv = Path("/opt/tc-net-cert/venv/bin/python3")
try:
    from tc_net_cert.version import __version__
    out["app_version"] = __version__
except Exception:
    pass

ident = Path("/var/lib/tc-net-cert/station_identity.json")
if ident.is_file():
    d = json.loads(ident.read_text(encoding="utf-8"))
    out["station_code"] = str(d.get("station_code") or "")

agent = Path("/var/lib/tc-net-cert/fleet_agent.json")
if agent.is_file():
    d = json.loads(agent.read_text(encoding="utf-8"))
    out["tool_number"] = str(d.get("tool_number") or "")
    out["release_manifest_url"] = str(d.get("release_manifest_url") or "")

tool_id = Path("/var/lib/tc-net-cert/tool_identity.json")
if tool_id.is_file() and not out["tool_number"]:
    d = json.loads(tool_id.read_text(encoding="utf-8"))
    out["tool_number"] = str(d.get("tool_number") or "")

cfg_path = Path("/etc/tc-net-cert/config.yaml")
if cfg_path.is_file() and yaml:
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    out["management_mac"] = str(cfg.get("management_mac") or "")
    ports = cfg.get("ports") or []
    out["port_count"] = len(ports) if isinstance(ports, list) else 0
    if out["port_count"] >= 8:
        out["bench_layout"] = "8lan"
    elif out["port_count"] >= 4:
        out["bench_layout"] = "4lan"

env_path = Path("/root/.config/tc-net-cert/supabase.env")
if env_path.is_file():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("release_manifest_url="):
            url = line.split("=", 1)[1].strip()
            if url:
                out["release_manifest_url"] = url
            if url.endswith("fleet-manifest.pilot.json"):
                out["ota_ready"] = True

runs = Path("/var/lib/tc-net-cert/runs")
if runs.is_dir():
    out["pending_runs_local"] = sum(1 for p in runs.iterdir() if p.is_dir())

import subprocess
r = subprocess.run(
    ["systemctl", "is-active", "tc-net-cert-fleet-agent.service"],
    capture_output=True,
    text=True,
)
out["fleet_agent_active"] = r.stdout.strip() == "active" or r.returncode == 0

out["ok"] = bool(out["station_code"] and out["app_version"] and out["ota_ready"])
print(json.dumps(out, ensure_ascii=False))
PY