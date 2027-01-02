#!/usr/bin/env bash
# Instala el timer systemd de sincronizacion por lotes cada 2 horas hacia Supabase (ont_runs).
# Evita enviar cada corrida individual al terminar y reduce carga/balanceo en base de datos.
# Uso: sudo bash install-sync-timer.sh
set -euo pipefail

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo "Ejecuta con sudo: sudo bash $0" >&2
  exit 1
fi

LOG_DIR="/var/log/tc-net-cert"
SCRIPT_DIR="/opt/tc-net-cert/scripts"
SYNC_SCRIPT="${SCRIPT_DIR}/sync-unsent-runs.sh"
SERVICE_FILE="/etc/systemd/system/tc-net-cert-sync.service"
TIMER_FILE="/etc/systemd/system/tc-net-cert-sync.timer"

mkdir -p "${LOG_DIR}" "${SCRIPT_DIR}"
touch "${LOG_DIR}/sync-runs.log"

cat > "${SYNC_SCRIPT}" << 'EOF'
#!/usr/bin/env bash
set -euo pipefail
STAMP="$(date -Is)"
echo "[${STAMP}] Iniciando sync en lote hacia Supabase (ont_runs)..."
/opt/tc-net-cert/venv/bin/tc-net-cert --config /etc/tc-net-cert/config.yaml sync
echo "[$(date -Is)] Sync finalizado."
EOF
chmod 755 "${SYNC_SCRIPT}"

cat > "${SERVICE_FILE}" << 'EOF'
[Unit]
Description=TC-NET-CERT periodic batch sync to Supabase (every 2 hours)
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=root
Environment=HOME=/root
Environment=TC_NET_CERT_SUPABASE=/root/.config/tc-net-cert/supabase.env
ExecStart=/opt/tc-net-cert/scripts/sync-unsent-runs.sh
StandardOutput=append:/var/log/tc-net-cert/sync-runs.log
StandardError=append:/var/log/tc-net-cert/sync-runs.log
EOF

cat > "${TIMER_FILE}" << 'EOF'
[Unit]
Description=Run TC-NET-CERT batch sync to Supabase every 2 hours

[Timer]
OnBootSec=10min
OnUnitActiveSec=2h
RandomizedDelaySec=5min
Persistent=true

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl enable --now tc-net-cert-sync.timer

echo "=== Timer instalado ==="
systemctl is-active tc-net-cert-sync.timer
systemctl list-timers --all | grep tc-net-cert-sync || true
echo "Log de sincronizacion: ${LOG_DIR}/sync-runs.log"
