#!/usr/bin/env bash
# Enrolamiento TC-LAB Fleet Central (HTTPS saliente). No cambia LAB-ID ni TOOL-ID.
set -euo pipefail

CENTRAL_URL="${1:-}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
PILOT="${TC_NET_CERT_PILOT_MANIFEST_URL:-https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json}"

[[ "${EUID}" -eq 0 ]] || { echo "Ejecutar con sudo."; exit 1; }
[[ -n "${CENTRAL_URL}" ]] || { echo "Uso: sudo bash enroll-fleet-central.sh https://<vercel-app>" >&2; exit 1; }

touch "${ENV_FILE}"
chmod 600 "${ENV_FILE}"
grep -q '^fleet_central_url=' "${ENV_FILE}" && \
  sed -i "s|^fleet_central_url=.*|fleet_central_url=${CENTRAL_URL}|" "${ENV_FILE}" || \
  printf '\nfleet_central_url=%s\n' "${CENTRAL_URL}" >>"${ENV_FILE}"
grep -q '^release_manifest_url=' "${ENV_FILE}" || \
  printf 'release_manifest_url=%s\n' "${PILOT}" >>"${ENV_FILE}"

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
bash "${PREFIX}/scripts/install-fleet-agent.sh" 2>/dev/null || true
systemctl enable --now tc-net-cert-fleet-agent.timer 2>/dev/null || true
/usr/local/sbin/techcorp-lab-root fleet-central-poll || \
  "${PREFIX}/venv/bin/python3" -m tc_net_cert.fleet.central_poll

echo "OK — fleet_central_url configurado; verifique dashboard."