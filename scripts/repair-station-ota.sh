#!/usr/bin/env bash
# Diagnóstico y reparación OTA en estaciones Ubuntu (1.2.x–1.3.x).
# Uso en LAB:
#   curl -fsSL …/repair-station-ota.sh | sudo bash -s -- --diagnose
#   curl -fsSL …/repair-station-ota.sh | sudo bash -s -- --apply-fleet
#   curl -fsSL …/repair-station-ota.sh | sudo bash -s -- --apply-pilot-lab002
set -euo pipefail

REPO="${GITHUB_REPO:-UrbanoTCW24/tc-net-cert}"
RAW_BRANCH="${TC_NET_CERT_RAW_BRANCH:-main}"
RAW="https://raw.githubusercontent.com/${REPO}/${RAW_BRANCH}"
PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV="${TC_NET_CERT_VENV:-${PREFIX}/venv}"
MANIFEST_URL="${TC_NET_CERT_RELEASE_MANIFEST_URL:-${RAW}/release/fleet-manifest.json}"
PILOT_MANIFEST="${TC_NET_CERT_PILOT_MANIFEST_URL:-https://raw.githubusercontent.com/${REPO}/release/1.3.3/release/fleet-manifest.pilot.json}"
APPLY="${PREFIX}/scripts/apply-update.sh"
LOG="/var/lib/tc-net-cert/last-update.log"

log() { printf '[repair-ota] %s\n' "$*"; }
die() { log "ERROR: $*"; exit 1; }

[[ "${EUID}" -eq 0 ]] || die "Ejecute con sudo."

installed_version() {
    if [[ -x "${VENV}/bin/tc-net-cert" ]]; then
        "${VENV}/bin/tc-net-cert" version 2>/dev/null | awk '{print $NF}'
        return
    fi
    if [[ -x "${VENV}/bin/python3" ]]; then
        "${VENV}/bin/python3" -c "from tc_net_cert.version import __version__; print(__version__)" 2>/dev/null || true
    fi
}

ensure_apply_script() {
    if [[ -x "${APPLY}" ]]; then
        return 0
    fi
    log "Falta ${APPLY}; descargando desde ${RAW_BRANCH}…"
    mkdir -p "$(dirname "${APPLY}")"
    curl -fsSL "${RAW}/scripts/apply-update.sh" -o "${APPLY}"
    chmod 755 "${APPLY}"
}

diagnose() {
    local cur
    cur="$(installed_version)"
    log "Versión pip/CLI: ${cur:-desconocida}"
    log "Script OTA: $([[ -x ${APPLY} ]] && echo presente || echo FALTA)"
    if [[ -f "${LOG}" ]]; then
        log "--- últimas líneas ${LOG} ---"
        tail -n 25 "${LOG}" || true
    else
        log "Sin log de actualización (${LOG})."
    fi
    if command -v curl >/dev/null 2>&1; then
        log "Manifiesto flota (${MANIFEST_URL}):"
        curl -fsSL "${MANIFEST_URL}" 2>/dev/null | head -c 400 || log "No se pudo leer manifiesto (red)."
        echo ""
        log "Panel /api/system/update/check (si el servicio está activo):"
        curl -sf "http://127.0.0.1:8080/api/system/update/check?force=1" 2>/dev/null | head -c 500 || log "Panel no responde en :8080"
        echo ""
    fi
    for lock in /run/tc-net-cert/updating /var/lib/tc-net-cert/updating; do
        if [[ -f "${lock}" ]]; then
            log "AVISO: lock activo ${lock} — si no hay apply-update en ejecución, elimínelo: rm -f ${lock}"
        fi
    done
    if pgrep -af apply-update >/dev/null 2>&1; then
        log "Proceso apply-update en curso:"
        pgrep -af apply-update || true
    fi
}

fetch_manifest_fields() {
    local url="$1"
    local tmp
    tmp="$(mktemp)"
    curl -fsSL "${url}" -o "${tmp}"
    python3 - <<'PY' "${tmp}"
import json, sys
from pathlib import Path
d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(d.get("version", ""))
print(d.get("url", ""))
print(d.get("sha256", ""))
PY
    rm -f "${tmp}"
}

apply_from_manifest() {
    local url="$1"
    local label="$2"
    mapfile -t M < <(fetch_manifest_fields "${url}")
    local ver="${M[0]:-}" whl="${M[1]:-}" sha="${M[2]:-}"
    [[ -n "${ver}" && -n "${whl}" && -n "${sha}" ]] || die "Manifiesto ${label} incompleto (version, url, sha256)."
    local cur
    cur="$(installed_version)"
    log "Instalado: ${cur:-?} → objetivo ${ver} (${label})"
    ensure_apply_script
    rm -f /run/tc-net-cert/updating /var/lib/tc-net-cert/updating 2>/dev/null || true
    "${APPLY}" "${whl}" "${sha}"
    log "Listo. Versión: $(installed_version)"
}

MODE="--diagnose"
if [[ $# -ge 1 ]]; then
    MODE="$1"
fi

case "${MODE}" in
    --diagnose|-d)
        diagnose
        ;;
    --apply-fleet)
        apply_from_manifest "${MANIFEST_URL}" "flota"
        ;;
    --apply-pilot-lab002)
        TC_NET_CERT_RAW_BRANCH="${TC_NET_CERT_RAW_BRANCH:-hotfix/lab-database-contract}"
        RAW="https://raw.githubusercontent.com/${REPO}/${TC_NET_CERT_RAW_BRANCH}"
        apply_from_manifest "${PILOT_MANIFEST}" "piloto LAB-002 1.3.2"
        ;;
    --apply-pilot-133)
        BRANCH="release/1.3.3"
        RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
        MANIFEST_URL="https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-manifest.pilot-1.3.3.json"
        log "Actualizando apply-update.sh desde ${BRANCH} (transición 1.3.1)…"
        mkdir -p "$(dirname "${APPLY}")"
        curl -fsSL "${RAW}/scripts/apply-update.sh" -o "${APPLY}"
        chmod 755 "${APPLY}"
        apply_from_manifest "${MANIFEST_URL}" "piloto 1.3.3"
        ;;
    --apply-pilot-134)
        BRANCH="release/1.3.3"
        RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
        MANIFEST_URL="${TC_NET_CERT_PILOT_MANIFEST_URL:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-manifest.pilot.json}"
        log "Actualizando apply-update.sh desde ${BRANCH}…"
        mkdir -p "$(dirname "${APPLY}")"
        curl -fsSL "${RAW}/scripts/apply-update.sh" -o "${APPLY}"
        chmod 755 "${APPLY}"
        apply_from_manifest "${MANIFEST_URL}" "piloto (fleet-manifest.pilot.json)"
        ;;
    --apply-pilot)
        BRANCH="${TC_NET_CERT_RAW_BRANCH:-release/1.3.3}"
        RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
        MANIFEST_URL="${TC_NET_CERT_PILOT_MANIFEST_URL:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-manifest.pilot.json}"
        mkdir -p "$(dirname "${APPLY}")"
        curl -fsSL "${RAW}/scripts/apply-update.sh" -o "${APPLY}"
        chmod 755 "${APPLY}"
        apply_from_manifest "${MANIFEST_URL}" "piloto permanente"
        ;;
    *)
        die "Uso: $0 [--diagnose|--apply-fleet|--apply-pilot|--apply-pilot-lab002|--apply-pilot-133|--apply-pilot-134]"
        ;;
esac