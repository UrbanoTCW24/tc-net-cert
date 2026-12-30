#!/usr/bin/env bash
# Enrolamiento TC-LAB Fleet Central. Estaciones 1.3.3–1.3.6: OTA a 1.3.7 antes del agente.
set -euo pipefail

CENTRAL_URL="${1:-}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
PILOT="${TC_NET_CERT_PILOT_MANIFEST_URL:-https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json}"
RAW="https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3"
PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV="${PREFIX}/venv"
APPLY="${PREFIX}/scripts/apply-update.sh"
PYTHON="${VENV}/bin/python3"

log() { printf '[enroll-fleet] %s\n' "$*"; }

[[ "${EUID}" -eq 0 ]] || { echo "Ejecutar con sudo."; exit 1; }
[[ -n "${CENTRAL_URL}" ]] || { echo "Uso: sudo bash enroll-fleet-central.sh https://<vercel-app>" >&2; exit 1; }

export TC_NET_CERT_SUPABASE="${ENV_FILE}"

touch "${ENV_FILE}"
chmod 600 "${ENV_FILE}"
if grep -q '^fleet_central_url=' "${ENV_FILE}"; then
  sed -i "s|^fleet_central_url=.*|fleet_central_url=${CENTRAL_URL}|" "${ENV_FILE}"
else
  printf '\nfleet_central_url=%s\n' "${CENTRAL_URL}" >>"${ENV_FILE}"
fi
if grep -q '^release_manifest_url=' "${ENV_FILE}"; then
  if grep -E '^release_manifest_url=.*fleet-manifest\.pilot-1\.3\.[234]' "${ENV_FILE}" >/dev/null; then
    sed -i "s|^release_manifest_url=.*|release_manifest_url=${PILOT}|" "${ENV_FILE}"
  fi
else
  printf 'release_manifest_url=%s\n' "${PILOT}" >>"${ENV_FILE}"
fi

has_fleet_module() {
  [[ -x "${PYTHON}" ]] && "${PYTHON}" -c "import tc_net_cert.fleet.central_poll" 2>/dev/null
}

ensure_apply_script() {
  mkdir -p "${PREFIX}/scripts"
  if [[ ! -x "${APPLY}" ]]; then
    curl -fsSL "${RAW}/scripts/apply-update.sh" -o "${APPLY}"
    chmod 755 "${APPLY}"
  fi
}

ota_to_pilot_if_needed() {
  has_fleet_module && return 0
  log "Wheel sin módulo fleet; aplicando OTA piloto (1.3.7)…"
  ensure_apply_script
  tmp="$(mktemp)"
  curl -fsSL "${PILOT}" -o "${tmp}"
  read -r TARGET_VER TARGET_URL TARGET_SHA < <(
    "${PYTHON}" - <<PY
import json
d=json.load(open("${tmp}", encoding="utf-8"))
print(d.get("version",""), d.get("url",""), d.get("sha256",""))
PY
  )
  rm -f "${tmp}"
  [[ -n "${TARGET_URL}" && -n "${TARGET_SHA}" ]] || { log "Manifiesto piloto inválido"; return 1; }
  CUR="$("${PYTHON}" -c "from tc_net_cert.version import __version__; print(__version__)" 2>/dev/null || echo unknown)"
  if [[ "${CUR}" == "${TARGET_VER}" ]] && has_fleet_module; then
    log "Ya en ${TARGET_VER} con fleet."
    return 0
  fi
  bash "${APPLY}" "${TARGET_URL}" "${TARGET_SHA}"
}

sync_root_helper() {
  local dest=/usr/local/sbin/techcorp-lab-root
  if [[ -x "${dest}" ]] && grep -q 'fleet-central-poll' "${dest}" 2>/dev/null; then
    return 0
  fi
  if [[ -f "${PREFIX}/package-overlay/techcorp-lab-root" ]]; then
    install -m 755 "${PREFIX}/package-overlay/techcorp-lab-root" "${dest}"
    return 0
  fi
  curl -fsSL "${RAW}/package-overlay/techcorp-lab-root" -o "${dest}.new" && \
    chmod 755 "${dest}.new" && mv "${dest}.new" "${dest}"
}

sync_fleet_scripts() {
  mkdir -p "${PREFIX}/scripts"
  for f in install-fleet-agent.sh fleet-post-check.sh; do
  if [[ ! -f "${PREFIX}/scripts/${f}" ]]; then
     curl -fsSL "${RAW}/scripts/${f}" -o "${PREFIX}/scripts/${f}" && chmod 755 "${PREFIX}/scripts/${f}" || true
  fi
  done
  for f in tc-net-cert-fleet-agent.service tc-net-cert-fleet-agent.timer; do
    curl -fsSL "${RAW}/scripts/${f}" -o "/tmp/${f}" 2>/dev/null && \
      install -m 644 "/tmp/${f}" "/etc/systemd/system/${f}" || true
  done
}

run_poll() {
  export TC_NET_CERT_SUPABASE="${ENV_FILE}"
  if has_fleet_module; then
    "${PYTHON}" -m tc_net_cert.fleet.central_poll
    return
  fi
  log "ERROR: tras OTA sigue sin tc_net_cert.fleet; revise pip show tc-net-cert"
  exit 1
}

ota_to_pilot_if_needed || true
sync_root_helper || log "AVISO: techcorp-lab-root no actualizado (poll vía python directo)."
sync_fleet_scripts
if [[ -x "${PREFIX}/scripts/install-fleet-agent.sh" ]]; then
  bash "${PREFIX}/scripts/install-fleet-agent.sh" || true
fi
systemctl daemon-reload 2>/dev/null || true
systemctl enable tc-net-cert-fleet-agent.timer 2>/dev/null || true
systemctl start tc-net-cert-fleet-agent.timer 2>/dev/null || true
run_poll
log "OK — enrolamiento enviado; revise dashboard Fleet Central."