#!/usr/bin/env bash
# PC LAB nueva (o reinstalación limpia): instala la última versión publicada,
# configura Ethernet administrativa + puertos LAN1..LAN8, instala el timer de
# sincronización cada 2h y enrola la estación en TC-LAB Fleet Central.
#
# La versión se resuelve automáticamente desde release/fleet-manifest.pilot.json.
#
# Requisito previo: copiar supabase.env a /root/.config/tc-net-cert/supabase.env
# (lo entrega HQ; nunca se sube a GitHub).
#
#   curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-lab-from-github.sh | sudo bash
#
# Guía completa: docs/INSTALAR-UBUNTU.md
#
# Variables opcionales:
#   TC_NET_CERT_LAYOUT=4lan|8lan|auto   (auto por defecto)
#   TC_NET_CERT_SKIP_NET=1              omite configuración automática de Ethernet/LAN
#   TC_NET_CERT_SKIP_FLEET=1            instala solo el programa, sin supabase.env ni Fleet Central
set -euo pipefail

REPO="${TC_NET_CERT_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_BRANCH:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
CACHE_BUST="$(date +%s)"
MANIFEST_URL="${TC_NET_CERT_PILOT_MANIFEST_URL:-${RAW}/release/fleet-manifest.pilot.json}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
SKIP_FLEET="${TC_NET_CERT_SKIP_FLEET:-0}"
SKIP_NET="${TC_NET_CERT_SKIP_NET:-0}"
PYTHON=/opt/tc-net-cert/venv/bin/python3

log() { printf '[install-lab-github] %s\n' "$*"; }
fail() { log "ERROR: $*"; exit 1; }

[[ "${EUID}" -eq 0 ]] || fail "Ejecutar con: curl … | sudo bash"

command -v curl >/dev/null 2>&1 || fail "Instale curl: sudo apt install -y curl"
command -v python3 >/dev/null 2>&1 || fail "Instale python3: sudo apt install -y python3"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))' \
  || fail "Se necesita Python 3.12 o superior (Ubuntu 24.04 o posterior)."

if [[ "${SKIP_FLEET}" != "1" ]]; then
  mkdir -p "$(dirname "${ENV_FILE}")"
  chmod 700 "$(dirname "${ENV_FILE}")" 2>/dev/null || true
  [[ -s "${ENV_FILE}" ]] || fail "Falta ${ENV_FILE}. Pídalo a HQ, cópielo ahí (chmod 600) y repita el comando."
  chmod 600 "${ENV_FILE}" 2>/dev/null || true
fi

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

log "Consultando última versión publicada (${MANIFEST_URL})…"
curl -fsSL "${MANIFEST_URL}?t=${CACHE_BUST}" -o "${TMP}/manifest.json"
read -r VERSION SHA256 < <(python3 - "${TMP}/manifest.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print(d["version"], d["sha256"])
PY
)
[[ -n "${VERSION}" && "${#SHA256}" -eq 64 ]] || fail "Manifiesto inválido: ${MANIFEST_URL}"

log "[1/4] Instalando tc-net-cert ${VERSION}…"
curl -fsSL "${RAW}/scripts/install-online.sh?t=${CACHE_BUST}" -o "${TMP}/install-online.sh"

export TC_NET_CERT_REPO="${REPO}"
export TC_NET_CERT_BRANCH="${BRANCH}"
export TC_NET_CERT_TAG="v${VERSION}"
export TC_NET_CERT_WHEEL_SHA256="${SHA256}"
export TC_NET_CERT_AUTO_UPDATE=0
export TC_NET_CERT_SKIP_UPDATE_CHECK=1
export TC_NET_CERT_LAYOUT="${TC_NET_CERT_LAYOUT:-auto}"
export TC_NET_CERT_STATION="${TC_NET_CERT_STATION:-}"

# </dev/null: con "curl | bash", un hijo que lea stdin se comería el resto de este script.
bash "${TMP}/install-online.sh" </dev/null

INSTALLED="$("${PYTHON}" -c 'from tc_net_cert.version import __version__; print(__version__)')"
[[ "${INSTALLED}" == "${VERSION}" ]] || fail "Quedó instalada la ${INSTALLED}; se esperaba la ${VERSION}."

if [[ "${SKIP_NET}" != "1" ]]; then
  log "[2/4] Configurando Ethernet administrativa y puertos LAN de prueba…"
  if curl -fsSL "${RAW}/scripts/configure-station-network.sh?t=${CACHE_BUST}" -o "${TMP}/configure-station-network.sh"; then
    install -m 755 "${TMP}/configure-station-network.sh" /opt/tc-net-cert/scripts/configure-station-network.sh
    bash "${TMP}/configure-station-network.sh" --layout "${TC_NET_CERT_LAYOUT}" --skip-fleet-check </dev/null \
      || log "AVISO: configure-station-network.sh finalizó con advertencias; revise /etc/tc-net-cert/config.yaml."
  else
    log "AVISO: no se pudo descargar configure-station-network.sh; se mantiene la configuración de red actual."
  fi
else
  log "[2/4] Configuración automática de red omitida (TC_NET_CERT_SKIP_NET=1)."
fi

log "[3/4] Instalando timer de sincronización en lote cada 2 horas…"
if curl -fsSL "${RAW}/scripts/install-sync-timer.sh?t=${CACHE_BUST}" -o "${TMP}/install-sync-timer.sh"; then
  install -m 755 "${TMP}/install-sync-timer.sh" /opt/tc-net-cert/scripts/install-sync-timer.sh
  bash "${TMP}/install-sync-timer.sh" </dev/null || log "AVISO: tc-net-cert-sync.timer no pudo activarse."
elif [[ -x /opt/tc-net-cert/scripts/install-sync-timer.sh ]]; then
  bash /opt/tc-net-cert/scripts/install-sync-timer.sh </dev/null || true
fi

if [[ "${SKIP_FLEET}" == "1" ]]; then
  systemctl restart tc-net-cert-web.service || true
  log "LISTO: ${INSTALLED} instalada SIN Fleet Central. Panel: http://127.0.0.1:8080/"
  exit 0
fi

log "[4/4] Enrolando en TC-LAB Fleet Central (control remoto, OTA, país/cliente y permisos)…"
curl -fsSL "${RAW}/scripts/install-fleet-station.sh?t=${CACHE_BUST}" -o "${TMP}/install-fleet-station.sh"
bash "${TMP}/install-fleet-station.sh" </dev/null

systemctl restart tc-net-cert-web.service || true
sleep 2

STATION="$("${PYTHON}" -c "import json; print(json.load(open('/var/lib/tc-net-cert/fleet_agent.json'))['station_code'])" 2>/dev/null || echo '?')"
WEB_ST="$(systemctl is-active tc-net-cert-web.service 2>/dev/null || true)"
FLEET_ST="$(systemctl is-active tc-net-cert-fleet-agent.timer 2>/dev/null || true)"
SYNC_ST="$(systemctl is-active tc-net-cert-sync.timer 2>/dev/null || true)"
HTTP_CODE="$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/ 2>/dev/null || echo '000')"

log "============================================================"
log "LISTO: ${STATION} con versión ${INSTALLED}, enrolada en TC-LAB Fleet Central."
log "Servicios -> web: ${WEB_ST} | fleet-agent: ${FLEET_ST} | sync-2h: ${SYNC_ST} | HTTP: ${HTTP_CODE}"
log "Panel local: http://127.0.0.1:8080/"
log "============================================================"
