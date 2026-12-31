#!/usr/bin/env bash
# Un solo bloque HQ→estación: unit Fleet canónica, timer, un poll a Vercel.
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
RAW_REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${RAW_REF}"

[[ "${EUID}" -eq 0 ]] || { echo "Ejecutar: sudo bash fleet-comm-unblock.sh"; exit 1; }

if [[ "${TC_FLEET_SYNC_ONLY:-}" != "1" ]]; then
  echo "=== [1/4] Sincronizar scripts y units desde GitHub (${RAW_REF}) ==="
  curl -fsSL "${RAW}/scripts/ensure-fleet-systemd.sh" -o "${PREFIX}/scripts/ensure-fleet-systemd.sh"
  chmod 755 "${PREFIX}/scripts/ensure-fleet-systemd.sh"
  TC_FLEET_SYSTEMD_INSTALL=1 bash "${PREFIX}/scripts/ensure-fleet-systemd.sh"
else
  echo "=== [1/4] Omitido ensure systemd (TC_FLEET_SYNC_ONLY=1) ==="
fi

echo "=== [1b/4] Motor fleet Python (sin wheel nuevo) ==="
SITE="$("${PREFIX}/venv/bin/python3" -c "import site; print(site.getsitepackages()[0])")"
DEST="${SITE}/tc_net_cert"
curl -fsSL "${RAW}/scripts/fleet-post-check.sh" -o "${PREFIX}/scripts/fleet-post-check.sh"
chmod 755 "${PREFIX}/scripts/fleet-post-check.sh"
for rel in fleet/central_poll.py fleet/central_client.py fleet/command_executor.py fleet/identity_inspect.py fleet/fleet_agent_status.py fleet/idle_guard.py fleet/heartbeat_report.py fleet/agent_register.py; do
  curl -fsSL "${RAW}/package-overlay/tc_net_cert/${rel}" -o "${DEST}/${rel}.new"
  mv "${DEST}/${rel}.new" "${DEST}/${rel}"
  echo "OK ${rel}"
done

echo "=== [2/4] Verificar unit (venv python -m tc_net_cert.fleet.central_poll; NO techcorp-lab-root) ==="
grep -E '^(Description|ExecStart)=' /etc/systemd/system/tc-net-cert-fleet-agent.service || true

if [[ "${TC_FLEET_SYNC_ONLY:-}" != "1" ]]; then
  echo "=== [3/4] Un ciclo poll → Fleet Central ==="
  bash "${PREFIX}/scripts/fleet-central-poll.sh"
else
  echo "=== [3/4] Omitido (TC_FLEET_SYNC_ONLY=1) ==="
fi

echo "=== [4/4] Versión wheel + timer ==="
"${PREFIX}/venv/bin/python3" -c "from tc_net_cert.version import __version__; print('installed', __version__)"
systemctl is-active tc-net-cert-fleet-agent.timer || true
echo "Listo. En HQ: LAB-005 debe pasar ONLINE en <6 min con heartbeats cada ~2 min."