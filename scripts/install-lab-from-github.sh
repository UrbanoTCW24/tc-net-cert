#!/usr/bin/env bash
# PC LAB nueva (o reinstalación): instala la última versión publicada y la enrola en Fleet Central.
# La versión sale de release/fleet-manifest.pilot.json: no hay que editar este script en cada release.
#
# Antes: copiar supabase.env a /root/.config/tc-net-cert/supabase.env (lo entrega HQ; no está en GitHub)
#
#   curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-lab-from-github.sh | sudo bash
#
# Guía: docs/INSTALAR-UBUNTU.md
#
# Variables opcionales:
#   TC_NET_CERT_LAYOUT=4lan|8lan|auto   (auto por defecto)
#   TC_NET_CERT_SKIP_FLEET=1            instala solo el programa, sin supabase.env ni Fleet Central
set -euo pipefail

REPO="${TC_NET_CERT_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_BRANCH:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
MANIFEST_URL="${TC_NET_CERT_PILOT_MANIFEST_URL:-${RAW}/release/fleet-manifest.pilot.json}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
SKIP_FLEET="${TC_NET_CERT_SKIP_FLEET:-0}"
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
  [[ -s "${ENV_FILE}" ]] || fail "Falta ${ENV_FILE}. Pídalo a HQ, cópielo ahí y repita el comando."
fi

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
curl -fsSL "${MANIFEST_URL}" -o "${TMP}/manifest.json"
read -r VERSION SHA256 < <(python3 - "${TMP}/manifest.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print(d["version"], d["sha256"])
PY
)
[[ -n "${VERSION}" && "${#SHA256}" -eq 64 ]] || fail "Manifiesto inválido: ${MANIFEST_URL}"

log "Instalando tc-net-cert ${VERSION}…"
curl -fsSL "${RAW}/scripts/install-online.sh" -o "${TMP}/install-online.sh"

export TC_NET_CERT_REPO="${REPO}"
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

if [[ "${SKIP_FLEET}" == "1" ]]; then
  log "Listo: ${INSTALLED} instalada SIN Fleet Central. Panel: http://127.0.0.1:8080/"
  exit 0
fi

log "Enrolando en Fleet Central…"
curl -fsSL "${RAW}/scripts/install-fleet-station.sh" -o "${TMP}/install-fleet-station.sh"
bash "${TMP}/install-fleet-station.sh" </dev/null

STATION="$("${PYTHON}" -c "import json; print(json.load(open('/var/lib/tc-net-cert/fleet_agent.json'))['station_code'])" 2>/dev/null || echo '?')"
log "LISTO: ${STATION} con la versión ${INSTALLED}, enrolada en Fleet Central."
log "Panel local: http://127.0.0.1:8080/"
