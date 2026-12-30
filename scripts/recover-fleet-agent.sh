#!/usr/bin/env bash
# Recuperación P0 agente Fleet Central (LAB sin SSH posterior si timer OK).
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"

[[ "${EUID}" -eq 0 ]] || { echo "Ejecutar con sudo."; exit 1; }

export TC_NET_CERT_RAW_REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"

curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${TC_NET_CERT_RAW_REF}/scripts/ensure-fleet-systemd.sh" \
  -o "${PREFIX}/scripts/ensure-fleet-systemd.sh"
chmod 755 "${PREFIX}/scripts/ensure-fleet-systemd.sh"

bash "${PREFIX}/scripts/ensure-fleet-systemd.sh"
systemctl reset-failed tc-net-cert-fleet-agent.service 2>/dev/null || true
systemctl restart tc-net-cert-fleet-agent.timer

echo "=== web (no bloquea agente tras fix systemd) ==="
systemctl is-active tc-net-cert-web.service 2>/dev/null || echo "web inactivo o ausente"

echo "=== poll manual (un ciclo) ==="
if bash "${PREFIX}/scripts/fleet-central-poll.sh"; then
  echo "poll manual: OK"
else
  echo "poll manual: FAIL (ver journal y log abajo)"
fi

systemctl start tc-net-cert-fleet-agent.service || true

echo "=== timer ==="
systemctl is-active tc-net-cert-fleet-agent.timer || true
echo "=== último estado servicio ==="
systemctl status tc-net-cert-fleet-agent.service --no-pager -l 2>/dev/null | tail -8 || true
echo "=== últimas líneas poll log ==="
tail -20 /var/log/tc-net-cert/fleet-poll.log 2>/dev/null || echo "(sin log — revisar: journalctl -u tc-net-cert-fleet-agent.service -n 30)"