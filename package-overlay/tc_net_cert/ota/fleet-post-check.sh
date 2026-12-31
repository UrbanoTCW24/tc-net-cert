#!/usr/bin/env bash
# Evidencia Fleet: una línea JSON (delega en heartbeat_report; no aborta el poll).
PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV="${TC_NET_CERT_VENV:-${PREFIX}/venv}"
export TC_NET_CERT_SUPABASE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"

exec "${VENV}/bin/python3" -m tc_net_cert.fleet.heartbeat_report