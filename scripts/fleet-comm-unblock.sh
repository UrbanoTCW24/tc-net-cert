#!/usr/bin/env bash
# Un solo bloque HQ→estación: unit Fleet canónica, timer, un poll a Vercel.
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
RAW_REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${RAW_REF}"

[[ "${EUID}" -eq 0 ]] || { echo "Ejecutar: sudo bash fleet-comm-unblock.sh"; exit 1; }

echo "=== [1/4] Sincronizar scripts y units desde GitHub (${RAW_REF}) ==="
curl -fsSL "${RAW}/scripts/ensure-fleet-systemd.sh" -o "${PREFIX}/scripts/ensure-fleet-systemd.sh"
chmod 755 "${PREFIX}/scripts/ensure-fleet-systemd.sh"
TC_FLEET_SYSTEMD_INSTALL=1 bash "${PREFIX}/scripts/ensure-fleet-systemd.sh"

echo "=== [2/4] Verificar unit (venv python -m tc_net_cert.fleet.central_poll; NO techcorp-lab-root) ==="
grep -E '^(Description|ExecStart)=' /etc/systemd/system/tc-net-cert-fleet-agent.service || true

echo "=== [3/4] Un ciclo poll → Fleet Central ==="
bash "${PREFIX}/scripts/fleet-central-poll.sh"

echo "=== [4/4] Versión wheel + timer ==="
"${PREFIX}/venv/bin/python3" -c "from tc_net_cert.version import __version__; print('installed', __version__)"
systemctl is-active tc-net-cert-fleet-agent.timer
echo "Listo. En HQ: LAB-005 debe pasar ONLINE en <6 min con heartbeats cada ~2 min."