#!/usr/bin/env bash
# Actualiza módulos Python del certificador desde GitHub (sin wheel nuevo).
# Uso: sudo bash sync-engine-overlay.sh
set -euo pipefail

REPO="${TC_NET_CERT_REPO:-UrbanoTCW24/tc-net-cert}"
REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"
PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
PYTHON="${PREFIX}/venv/bin/python3"
RAW="https://raw.githubusercontent.com/${REPO}/${REF}/package-overlay/tc_net_cert"

[[ -x "${PYTHON}" ]] || { echo "Falta venv"; exit 1; }

SITE="$("${PYTHON}" -c "import site; print(site.getsitepackages()[0])")"
DEST="${SITE}/tc_net_cert"

FILES=(
  config/station_ports.py
  network/discovery.py
  web/server.py
  web/station_remap.py
  fleet/command_executor.py
  fleet/central_poll.py
  fleet/central_client.py
  web/templates/dashboard.html
)

mkdir -p "${PREFIX}/web/templates"
for rel in "${FILES[@]}"; do
  curl -fsSL "${RAW}/${rel}" -o "${DEST}/${rel}.new"
  mv "${DEST}/${rel}.new" "${DEST}/${rel}"
  echo "OK ${rel}"
done

install -m 644 "${DEST}/web/templates/dashboard.html" "${PREFIX}/web/templates/dashboard.html" 2>/dev/null || \
  cp -a "${DEST}/web/templates/dashboard.html" "${PREFIX}/web/templates/dashboard.html"

systemctl restart tc-net-cert-web.service 2>/dev/null || true
echo "Motor LAN sincronizado (${REF}). Reinicie el panel si no se reinició solo."