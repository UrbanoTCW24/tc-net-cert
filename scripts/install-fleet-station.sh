#!/usr/bin/env bash
# Instalador único en estación: TC-NET-CERT Fleet Central (OTA 1.3.7 si hace falta + enroll).
# Uso en LAB (una vez por estación, idempotente):
#   curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-fleet-station.sh | sudo bash
set -euo pipefail

REPO="${TC_NET_CERT_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_BRANCH:-release/1.3.3}"
BOOTSTRAP_URL="${TC_NET_CERT_BOOTSTRAP_URL:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-central-bootstrap.json}"
CENTRAL_URL_ARG="${1:-}"

log() { printf '[install-fleet-station] %s\n' "$*"; }
fail() { log "ERROR: $*"; exit 1; }

[[ "${EUID}" -eq 0 ]] || fail "Ejecutar con: curl … | sudo bash"

need_cmd() { command -v "$1" >/dev/null 2>&1 || fail "Falta: $1"; }
need_cmd curl
need_cmd python3

TMP="$(mktemp)"
trap 'rm -f "${TMP}" "${TMP}.sh"' EXIT

curl -fsSL "${BOOTSTRAP_URL}" -o "${TMP}"
read -r CENTRAL_URL REF COMMIT REF_FALLBACK < <(
  python3 - <<PY
import json
from pathlib import Path
d = json.loads(Path("${TMP}").read_text(encoding="utf-8"))
central = d.get("fleet_central_url", "").strip()
commit = (d.get("enroll_script_commit") or "").strip()
ref = (d.get("enroll_script_ref") or "${BRANCH}").strip()
print(central, ref, commit, ref)
PY
)

if [[ -n "${CENTRAL_URL_ARG}" ]]; then
  CENTRAL_URL="${CENTRAL_URL_ARG}"
fi
[[ -n "${CENTRAL_URL}" ]] || fail "fleet_central_url vacío en ${BOOTSTRAP_URL}"

GIT_REF="${COMMIT:-${REF}}"
if [[ -z "${GIT_REF}" ]]; then
  GIT_REF="${REF_FALLBACK}"
fi

ENROLL_URL="https://raw.githubusercontent.com/${REPO}/${GIT_REF}/scripts/enroll-fleet-central.sh"
log "Manifiesto bootstrap: ${BOOTSTRAP_URL}"
log "Fleet Central: ${CENTRAL_URL}"
log "Enroll script: ${ENROLL_URL}"

curl -fsSL "${ENROLL_URL}" -o "${TMP}.sh"
chmod 755 "${TMP}.sh"
export TC_NET_CERT_PILOT_MANIFEST_URL="${TC_NET_CERT_PILOT_MANIFEST_URL:-}"
export TC_NET_CERT_RAW_REF="${GIT_REF}"
bash "${TMP}.sh" "${CENTRAL_URL}"