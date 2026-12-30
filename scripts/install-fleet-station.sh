#!/usr/bin/env bash
# Instalador + enrolamiento Fleet Central (GitHub canónico).
# OTA 1.3.7 si hace falta → fleet_central_url → enroll/heartbeat → timer 2 min.
#
# En cada LAB (una vez, idempotente):
#   curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-fleet-station.sh | sudo bash
set -euo pipefail

REPO="${TC_NET_CERT_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_BRANCH:-release/1.3.3}"
BOOTSTRAP_URL="${TC_NET_CERT_BOOTSTRAP_URL:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-central-bootstrap.json}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
CENTRAL_URL_ARG="${1:-}"

log() { printf '[install-fleet-station] %s\n' "$*"; }
fail() { log "ERROR: $*"; exit 1; }

[[ "${EUID}" -eq 0 ]] || fail "Ejecutar con: curl … | sudo bash"

need_cmd() { command -v "$1" >/dev/null 2>&1 || fail "Falta: $1"; }
need_cmd curl
need_cmd python3

preflight() {
  [[ -x /opt/tc-net-cert/venv/bin/python3 ]] || \
    fail "No hay /opt/tc-net-cert — instale tc-net-cert (install-online.sh o kit) antes de Fleet Central."
  [[ -f "${ENV_FILE}" ]] || \
    fail "Falta ${ENV_FILE}. Copie supabase.env (credenciales Supabase) antes del enroll."
  if ! grep -qE '^(password|supabase_service_role|service_role)=' "${ENV_FILE}" 2>/dev/null && \
     ! grep -qiE '(pooler_host|direct_host)=' "${ENV_FILE}"; then
    fail "${ENV_FILE} incompleto; revise host/user/password según docs Supabase."
  fi
  log "Preflight OK (tc-net-cert + supabase.env)."
}

TMP="$(mktemp)"
trap 'rm -f "${TMP}" "${TMP}.sh"' EXIT

preflight

curl -fsSL "${BOOTSTRAP_URL}" -o "${TMP}"
read -r CENTRAL_URL PILOT REF COMMIT < <(
  python3 - <<PY
import json
from pathlib import Path
d = json.loads(Path("${TMP}").read_text(encoding="utf-8"))
central = d.get("fleet_central_url", "").strip()
pilot = d.get("pilot_manifest_url", "").strip()
ref = (d.get("enroll_script_ref") or d.get("default_branch") or "${BRANCH}").strip()
commit = (d.get("enroll_script_commit") or "").strip()
print(central, pilot, ref, commit)
PY
)

if [[ -n "${CENTRAL_URL_ARG}" ]]; then
  CENTRAL_URL="${CENTRAL_URL_ARG}"
fi
[[ -n "${CENTRAL_URL}" ]] || fail "fleet_central_url vacío en ${BOOTSTRAP_URL}"
[[ -n "${PILOT}" ]] || fail "pilot_manifest_url vacío en bootstrap."

GIT_REF="${COMMIT:-${REF}}"
ENROLL_URL="https://raw.githubusercontent.com/${REPO}/${GIT_REF}/scripts/enroll-fleet-central.sh"

log "Bootstrap: ${BOOTSTRAP_URL}"
log "Fleet Central (dashboard): ${CENTRAL_URL}"
log "Manifiesto OTA piloto: ${PILOT}"
log "Enroll: ${ENROLL_URL}"

curl -fsSL "${ENROLL_URL}" -o "${TMP}.sh"
chmod 755 "${TMP}.sh"

export TC_NET_CERT_SUPABASE="${ENV_FILE}"
export TC_NET_CERT_PILOT_MANIFEST_URL="${PILOT}"
export TC_NET_CERT_RAW_REF="${GIT_REF}"

bash "${TMP}.sh" "${CENTRAL_URL}"

STATION="$(python3 -c "import json; print(json.load(open('/var/lib/tc-net-cert/fleet_agent.json'))['station_code'])" 2>/dev/null || echo '?')"
log "Fleet Central listo — estación ${STATION} enrolada."
log "HQ: ${CENTRAL_URL} → inventario (clave admin en vault, no en la LAB)."