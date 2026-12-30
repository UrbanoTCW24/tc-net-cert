#!/usr/bin/env bash
# Agente Fleet Central — siempre units canónicas (no wheel/provision legacy).
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

log() { printf '[install-fleet-agent] %s\n' "$*"; }

[[ "${EUID}" -eq 0 ]] || { log "Requiere root."; exit 1; }

if [[ -x "${SCRIPT_DIR}/ensure-fleet-systemd.sh" ]]; then
  TC_FLEET_SYSTEMD_INSTALL=1 bash "${SCRIPT_DIR}/ensure-fleet-systemd.sh"
elif [[ -x "${PREFIX}/scripts/ensure-fleet-systemd.sh" ]]; then
  TC_FLEET_SYSTEMD_INSTALL=1 bash "${PREFIX}/scripts/ensure-fleet-systemd.sh"
else
  log "ERROR: falta ensure-fleet-systemd.sh"
  exit 1
fi

if [[ -x "${PREFIX}/venv/bin/python3" ]] && \
    "${PREFIX}/venv/bin/python3" -c "import tc_net_cert.fleet.central_poll" 2>/dev/null; then
  systemctl start tc-net-cert-fleet-agent.timer || true
  if [[ "${TC_NET_CERT_FLEET_OTA_IN_PROGRESS:-}" != "1" ]]; then
    systemctl start tc-net-cert-fleet-agent.service || true
  fi
  log "Timer fleet central (poll ~cada 2 min) habilitado."
else
  log "AVISO: wheel sin tc_net_cert.fleet; aplique OTA piloto antes del timer."
fi