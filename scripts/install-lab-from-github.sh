#!/usr/bin/env bash
# PC LAB nueva (o reinstalación): tc-net-cert desde GitHub + enroll en TC-LAB Fleet Central.
#
# Antes del curl: copiar supabase.env a /root/.config/tc-net-cert/supabase.env
#
#   curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-lab-from-github.sh | sudo bash
#
# Estación ya con /opt/tc-net-cert: use solo install-fleet-station.sh
set -euo pipefail

REPO="${TC_NET_CERT_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_BRANCH:-release/1.3.3}"
BOOTSTRAP_URL="${TC_NET_CERT_BOOTSTRAP_URL:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-central-bootstrap.json}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"

log() { printf '[install-lab-github] %s\n' "$*"; }
fail() { log "ERROR: $*"; exit 1; }

[[ "${EUID}" -eq 0 ]] || fail "Ejecutar con: curl … | sudo bash"

command -v curl >/dev/null 2>&1 || fail "Instale curl."
command -v python3 >/dev/null 2>&1 || fail "Instale python3."

mkdir -p "$(dirname "${ENV_FILE}")"
if [[ ! -f "${ENV_FILE}" ]]; then
  fail "Cree ${ENV_FILE} antes de este script (credenciales Supabase desde HQ/USB). Luego repita el curl."
fi

TMP="$(mktemp)"
trap 'rm -f "${TMP}" "${TMP}.sh"' EXIT
curl -fsSL "${BOOTSTRAP_URL}" -o "${TMP}"

read -r TAG WHEEL_VER INSTALL_FLEET_URL < <(
  python3 - <<PY
import json
from pathlib import Path
d = json.loads(Path("${TMP}").read_text(encoding="utf-8"))
ns = d.get("new_station") or {}
tag = str(ns.get("wheel_tag") or "v1.3.7").strip()
ver = str(ns.get("wheel_version") or tag.lstrip("v")).strip()
install_url = str(d.get("install_script_url") or "").strip()
print(tag, ver, install_url)
PY
)

log "Bootstrap: ${BOOTSTRAP_URL}"
log "Instalando tc-net-cert ${WHEEL_VER} (${TAG})…"

ONLINE_URL="https://raw.githubusercontent.com/${REPO}/${BRANCH}/scripts/install-online.sh"
curl -fsSL "${ONLINE_URL}" -o "${TMP}.sh"
chmod 755 "${TMP}.sh"

export TC_NET_CERT_REPO="${REPO}"
export TC_NET_CERT_TAG="${TAG}"
export TC_NET_CERT_AUTO_UPDATE="${TC_NET_CERT_AUTO_UPDATE:-0}"
export TC_NET_CERT_SKIP_UPDATE_CHECK="${TC_NET_CERT_SKIP_UPDATE_CHECK:-1}"
export TC_NET_CERT_LAYOUT="${TC_NET_CERT_LAYOUT:-auto}"
export TC_NET_CERT_STATION="${TC_NET_CERT_STATION:-}"

bash "${TMP}.sh"

log "Base instalada. Enrolando en Fleet Central…"

FLEET_URL="${INSTALL_FLEET_URL:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/scripts/install-fleet-station.sh}"
curl -fsSL "${FLEET_URL}" -o "${TMP}.sh"
chmod 755 "${TMP}.sh"
bash "${TMP}.sh"

log "Listo: panel local http://127.0.0.1:8080/ y estación en Fleet Central (HQ → inventario)."