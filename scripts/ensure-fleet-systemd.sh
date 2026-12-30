#!/usr/bin/env bash
# Instala/mantiene units Fleet Central (solo install/recover/apply-update). Nunca desde poll.
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
SCRIPT_DIR="${PREFIX}/scripts"
RAW_REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${RAW_REF}"
INSTALL_MODE="${TC_FLEET_SYSTEMD_INSTALL:-0}"

log() { printf '[ensure-fleet-systemd] %s\n' "$*"; }

[[ "${EUID}" -eq 0 ]] || { log "Requiere root."; exit 1; }

unit_ok() {
  local f=/etc/systemd/system/tc-net-cert-fleet-agent.service
  [[ -f "${f}" ]] || return 1
  grep -qE 'tc_net_cert\.fleet\.central_poll|fleet-central-poll\.sh' "${f}"
}

if [[ "${INSTALL_MODE}" != "1" ]]; then
  if unit_ok; then
    log "Unit canónica presente (modo verificación, sin cambios)."
    exit 0
  fi
  log "Unit ausente o legada. Ejecute con TC_FLEET_SYSTEMD_INSTALL=1 (install-fleet-agent / apply-update / recover)."
  exit 1
fi

mkdir -p "${SCRIPT_DIR}"

for f in fleet-central-poll.sh ensure-fleet-systemd.sh install-fleet-agent.sh recover-fleet-agent.sh \
  tc-net-cert-fleet-agent.service tc-net-cert-fleet-agent.timer; do
  curl -fsSL "${RAW}/scripts/${f}" -o "${SCRIPT_DIR}/${f}.new" && mv "${SCRIPT_DIR}/${f}.new" "${SCRIPT_DIR}/${f}"
  case "${f}" in
    *.sh) chmod 755 "${SCRIPT_DIR}/${f}" ;;
  esac
done

rm -rf /etc/systemd/system/tc-net-cert-fleet-agent.service.d 2>/dev/null || true
install -m 644 "${SCRIPT_DIR}/tc-net-cert-fleet-agent.service" /etc/systemd/system/tc-net-cert-fleet-agent.service
install -m 644 "${SCRIPT_DIR}/tc-net-cert-fleet-agent.timer" /etc/systemd/system/tc-net-cert-fleet-agent.timer

systemctl daemon-reload
systemctl enable tc-net-cert-fleet-agent.timer
systemctl reset-failed tc-net-cert-fleet-agent.service 2>/dev/null || true

if ! unit_ok; then
  log "ERROR: unit sin central_poll — revise /etc/systemd/system/tc-net-cert-fleet-agent.service"
  exit 1
fi

if [[ "${TC_FLEET_RESTART_TIMER:-1}" == "1" ]]; then
  systemctl restart tc-net-cert-fleet-agent.timer
fi
log "Units fleet instaladas (${RAW_REF}); ExecStart=$(grep ^ExecStart= /etc/systemd/system/tc-net-cert-fleet-agent.service | head -1)."