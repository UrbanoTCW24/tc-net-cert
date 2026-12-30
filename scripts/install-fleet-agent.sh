#!/usr/bin/env bash
# Agente de administración central: registro periódico + arranque (sin SSH inbound).
set -euo pipefail

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVICE_SRC="${SCRIPT_DIR}/tc-net-cert-fleet-agent.service"
PYTHON_SITE=""
if [[ -x "${PREFIX}/venv/bin/python3" ]]; then
    PYTHON_SITE="$("${PREFIX}/venv/bin/python3" -c "import site; print(site.getsitepackages()[0])" 2>/dev/null || true)"
fi
if [[ ! -f "${SERVICE_SRC}" && -n "${PYTHON_SITE}" ]]; then
    SERVICE_SRC="${PYTHON_SITE}/tc_net_cert/ota/tc-net-cert-fleet-agent.service"
fi

log() { printf '[install-fleet-agent] %s\n' "$*"; }

[[ "${EUID}" -eq 0 ]] || { log "Requiere root."; exit 1; }

if [[ ! -f "${SERVICE_SRC}" ]]; then
    cat > /etc/systemd/system/tc-net-cert-fleet-agent.service <<'UNIT'
[Unit]
Description=TC-NET-CERT fleet central registration
After=network-online.target tc-net-cert-web.service
Wants=network-online.target

[Service]
Type=oneshot
Environment=TC_NET_CERT_SUPABASE=/root/.config/tc-net-cert/supabase.env
ExecStart=/opt/tc-net-cert/venv/bin/python3 -m tc_net_cert.fleet.central_poll

[Install]
WantedBy=multi-user.target
UNIT
else
    install -m 644 "${SERVICE_SRC}" /etc/systemd/system/tc-net-cert-fleet-agent.service
fi

TIMER_SRC="${SCRIPT_DIR}/tc-net-cert-fleet-agent.timer"
if [[ ! -f "${TIMER_SRC}" && -n "${PYTHON_SITE}" ]]; then
    TIMER_SRC="${PYTHON_SITE}/tc_net_cert/ota/tc-net-cert-fleet-agent.timer"
fi
[[ -f "${TIMER_SRC}" ]] && install -m 644 "${TIMER_SRC}" /etc/systemd/system/tc-net-cert-fleet-agent.timer

if [[ -x "${PREFIX}/venv/bin/python3" ]] && \
    "${PREFIX}/venv/bin/python3" -c "import tc_net_cert.fleet.central_poll" 2>/dev/null; then
    systemctl daemon-reload
    systemctl enable tc-net-cert-fleet-agent.timer
    systemctl start tc-net-cert-fleet-agent.timer || true
    systemctl start tc-net-cert-fleet-agent.service || true
    log "Timer fleet central (poll cada 2 min) habilitado."
else
    log "AVISO: wheel sin tc_net_cert.fleet; aplique OTA piloto antes del timer."
fi