#!/usr/bin/env bash
# Unidades Fleet Central canónicas (GitHub /opt). Nunca units antiguas del wheel/provision.
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
SCRIPT_DIR="${PREFIX}/scripts"
RAW_REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${RAW_REF}"

log() { printf '[ensure-fleet-systemd] %s\n' "$*"; }

[[ "${EUID}" -eq 0 ]] || { log "Requiere root."; exit 1; }

mkdir -p "${SCRIPT_DIR}"

for f in fleet-central-poll.sh ensure-fleet-systemd.sh install-fleet-agent.sh recover-fleet-agent.sh \
  tc-net-cert-fleet-agent.service tc-net-cert-fleet-agent.timer; do
  curl -fsSL "${RAW}/scripts/${f}" -o "${SCRIPT_DIR}/${f}.new" && mv "${SCRIPT_DIR}/${f}.new" "${SCRIPT_DIR}/${f}"
  case "${f}" in
    *.sh) chmod 755 "${SCRIPT_DIR}/${f}" ;;
  esac
done

install -m 644 "${SCRIPT_DIR}/tc-net-cert-fleet-agent.service" /etc/systemd/system/tc-net-cert-fleet-agent.service
install -m 644 "${SCRIPT_DIR}/tc-net-cert-fleet-agent.timer" /etc/systemd/system/tc-net-cert-fleet-agent.timer

systemctl daemon-reload
systemctl enable tc-net-cert-fleet-agent.timer
log "Units fleet sincronizadas (${RAW_REF})."