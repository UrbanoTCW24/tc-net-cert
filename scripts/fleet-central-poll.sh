#!/usr/bin/env bash
# Un ciclo agente Fleet Central (timer). Logs + units canónicas antes del poll.
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
PYTHON="${PREFIX}/venv/bin/python3"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
LOG_DIR="/var/log/tc-net-cert"
LOG_FILE="${LOG_DIR}/fleet-poll.log"

mkdir -p "${LOG_DIR}"
export TC_NET_CERT_SUPABASE="${ENV_FILE}"

if [[ -x "${PREFIX}/scripts/ensure-fleet-systemd.sh" ]]; then
  bash "${PREFIX}/scripts/ensure-fleet-systemd.sh" >>"${LOG_FILE}" 2>&1 || true
fi

if [[ ! -x "${PYTHON}" ]] || ! "${PYTHON}" -c "import tc_net_cert.fleet.central_poll" 2>/dev/null; then
  echo "[$(date -Is)] ERROR: sin tc_net_cert.fleet" >>"${LOG_FILE}"
  exit 1
fi

ts="$(date -Is)"
if "${PYTHON}" -m tc_net_cert.fleet.central_poll >>"${LOG_FILE}" 2>&1; then
  echo "[${ts}] poll OK" >>"${LOG_FILE}"
  exit 0
fi
echo "[${ts}] poll FAIL" >>"${LOG_FILE}"
exit 1