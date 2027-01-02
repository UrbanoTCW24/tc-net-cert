#!/usr/bin/env bash
# Instala un .whl de tc-net-cert sin tocar config local ni credenciales Supabase.
set -euo pipefail

WHL_SOURCE="${1:-}"
EXPECTED_SHA="${2:-}"
VENV="${TC_NET_CERT_VENV:-/opt/tc-net-cert/venv}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TEMPLATE_DEST="${INSTALL_ROOT}/web/templates"
TMP_DIR="$(mktemp -d)"
LOG_FILE="${TC_NET_CERT_UPDATE_LOG:-/var/lib/tc-net-cert/last-update.log}"
BACKUP_DIR="/var/lib/tc-net-cert/backup"
GITHUB_REPO="${GITHUB_REPO:-UrbanoTCW24/tc-net-cert}"
LOCK_RUN="/run/tc-net-cert/updating"
LOCK_LIB="/var/lib/tc-net-cert/updating"
trap 'rm -rf "${TMP_DIR}"; rm -f "${LOCK_RUN}" "${LOCK_LIB}"' EXIT

log() { printf '[apply-update] %s\n' "$*" | tee -a "${LOG_FILE}"; }

die() { log "ERROR: $*"; exit 1; }

wheel_basename() {
    local src="$1"
    local path="${src%%\?*}"
    basename "${path}"
}

valid_wheel_name() {
    local name="$1"
    [[ "${name}" =~ ^tc_net_cert-.+-py3-none-any\.whl$ ]]
}

if [[ "${EUID}" -ne 0 ]] && [[ "${TC_NET_CERT_VENV:-/opt/tc-net-cert/venv}" == /opt/* ]]; then
    exec sudo -E bash "$0" "$@"
fi

mkdir -p "${BACKUP_DIR}" "$(dirname "${LOG_FILE}")"
mkdir -p "$(dirname "${LOCK_RUN}")" "$(dirname "${LOCK_LIB}")"
touch "${LOCK_RUN}" "${LOCK_LIB}"

[[ -n "${WHL_SOURCE}" ]] || die "Uso: apply-update.sh <ruta-local.whl|https-url> <sha256>"

PYTHON="${VENV}/bin/python3"
PIP="${VENV}/bin/pip"
[[ -x "${PIP}" ]] || die "No existe pip en ${VENV}"

PREV_VER="$("${PIP}" show tc-net-cert 2>/dev/null | awk '/^Version:/{print $2}')"
PREV_VER="${PREV_VER:-unknown}"
echo "${PREV_VER}" > "${BACKUP_DIR}/last-good-version.txt"

sync_ota_scripts_from_wheel() {
    local site_pkg
    site_pkg="$("${PYTHON}" -c "import site; print(site.getsitepackages()[0])" 2>/dev/null || true)"
    [[ -n "${site_pkg}" ]] || return 0
    local pkg_ota="${site_pkg}/tc_net_cert/ota"
    if [[ ! -d "${pkg_ota}" ]]; then
        log "Sin bundle OTA en el wheel; se conserva apply-update.sh actual."
        return 0
    fi
    mkdir -p "${INSTALL_ROOT}/scripts"
    local f base
    for f in "${pkg_ota}"/*.sh "${pkg_ota}"/*.py; do
        [[ -f "${f}" ]] || continue
        base="$(basename "${f}")"
        install -m 755 "${f}" "${INSTALL_ROOT}/scripts/${base}"
        log "Kit estación actualizado: ${base}"
    done
}

rollback() {
    local prev="$1"
    if [[ -z "${prev}" || "${prev}" == "unknown" ]]; then
        log "No hay versión anterior registrada para rollback automático."
        return 1
    fi
    local url="https://github.com/${GITHUB_REPO}/releases/download/v${prev}/tc_net_cert-${prev}-py3-none-any.whl"
    log "Intentando rollback a ${prev}…"
    if "${PIP}" install --no-deps --upgrade "${url}"; then
        sync_ota_scripts_from_wheel || true
        if systemctl is-active --quiet tc-net-cert-web.service 2>/dev/null; then
            systemctl restart tc-net-cert-web.service
        fi
        log "Rollback a ${prev} completado."
        return 0
    fi
    log "Rollback automático falló."
    return 1
}

on_fail() {
    log "La actualización falló; restaurando versión ${PREV_VER} si es posible…"
    rollback "${PREV_VER}" || true
}
trap on_fail ERR
trap 'rm -rf "${TMP_DIR}"; rm -f "${LOCK_RUN}" "${LOCK_LIB}"' EXIT

REMOTE=0
WHL_FILE=""
if [[ -f "${WHL_SOURCE}" ]]; then
    WHL_FILE="${WHL_SOURCE}"
    WHL_NAME="$(basename "${WHL_FILE}")"
    valid_wheel_name "${WHL_NAME}" || die "Nombre de wheel local inválido: ${WHL_NAME}"
    log "Instalando wheel local: ${WHL_NAME}"
else
    case "${WHL_SOURCE}" in
      https://*.supabase.co/*|https://github.com/*|https://objects.githubusercontent.com/*|https://raw.githubusercontent.com/*) ;;
      *) die "URL no permitida (solo HTTPS Supabase Storage o GitHub Releases)." ;;
    esac
    REMOTE=1
    WHL_NAME="$(wheel_basename "${WHL_SOURCE}")"
    valid_wheel_name "${WHL_NAME}" || die "Nombre de wheel en URL inválido: ${WHL_NAME}"
    [[ -n "${EXPECTED_SHA}" ]] || die "SHA256 obligatorio para descargas remotas."
    WHL_FILE="${TMP_DIR}/${WHL_NAME}"
    log "Descargando ${WHL_NAME}…"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL -o "${WHL_FILE}" "${WHL_SOURCE}"
    elif command -v wget >/dev/null 2>&1; then
        wget -q -O "${WHL_FILE}" "${WHL_SOURCE}"
    else
        die "Instala curl o wget."
    fi
fi

if [[ -z "${EXPECTED_SHA}" ]]; then
    if [[ "${REMOTE}" -eq 1 ]]; then
        die "SHA256 obligatorio para descargas remotas."
    fi
    log "AVISO: instalación local sin verificar SHA256."
else
    if command -v sha256sum >/dev/null 2>&1; then
        ACTUAL="$(sha256sum "${WHL_FILE}" | awk '{print $1}')"
    else
        ACTUAL="$("${PYTHON}" -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "${WHL_FILE}")"
    fi
    [[ "${ACTUAL}" == "${EXPECTED_SHA}" ]] || die "SHA256 no coincide (esperado ${EXPECTED_SHA}, obtuvo ${ACTUAL})"
    log "SHA256 verificado (${WHL_NAME})."
fi

if [[ -f "${WHL_SOURCE}" ]]; then
    log "Instalando wheel local (con dependencias nuevas si las hay)…"
    "${PIP}" install --upgrade "${WHL_FILE}"
else
    log "Instalando wheel remoto (sin resolver dependencias)…"
    "${PIP}" install --no-deps --upgrade "${WHL_FILE}"
fi

SITE_PACKAGES="$("${PYTHON}" -c "import site; print(site.getsitepackages()[0])")"
PKG_TEMPLATES="${SITE_PACKAGES}/tc_net_cert/web/templates"
if [[ -d "${PKG_TEMPLATES}" ]]; then
    mkdir -p "${TEMPLATE_DEST}"
    log "Actualizando plantillas HTML en ${TEMPLATE_DEST}"
    rsync -a --delete "${PKG_TEMPLATES}/" "${TEMPLATE_DEST}/"
fi

sync_ota_scripts_from_wheel

if [[ -x "${INSTALL_ROOT}/scripts/install-sync-timer.sh" ]]; then
    bash "${INSTALL_ROOT}/scripts/install-sync-timer.sh" \
        || log "AVISO: timer sync 2h no pudo activarse."
fi

if [[ -x "${INSTALL_ROOT}/scripts/ensure-fleet-systemd.sh" ]]; then
    TC_FLEET_SYSTEMD_INSTALL=1 bash "${INSTALL_ROOT}/scripts/ensure-fleet-systemd.sh" \
        || log "AVISO: ensure-fleet-systemd falló."
elif [[ -x "${INSTALL_ROOT}/scripts/install-fleet-agent.sh" ]]; then
    TC_FLEET_SYSTEMD_INSTALL=1 bash "${INSTALL_ROOT}/scripts/install-fleet-agent.sh" \
        || log "AVISO: agente central no instalado."
fi

trap - ERR
NEW_VER="$("${PIP}" show tc-net-cert 2>/dev/null | awk '/^Version:/{print $2}')"
log "Versión instalada: ${NEW_VER:-desconocida} (antes ${PREV_VER})"

if systemctl is-active --quiet tc-net-cert-web.service 2>/dev/null; then
    log "Reiniciando tc-net-cert-web.service"
    systemctl restart tc-net-cert-web.service
else
    log "Servicio tc-net-cert-web no activo; reinicie el panel manualmente."
fi

if [[ "${TC_NET_CERT_FLEET_OTA_IN_PROGRESS:-}" == "1" ]]; then
    log "OTA desde agente Fleet: sin restart timer ni start anidado; heartbeat en el mismo ciclo poll."
elif systemctl list-unit-files tc-net-cert-fleet-agent.timer 2>/dev/null | grep -q enabled; then
    systemctl reset-failed tc-net-cert-fleet-agent.service 2>/dev/null || true
    systemctl restart tc-net-cert-fleet-agent.timer 2>/dev/null || true
    log "Timer Fleet Central reiniciado tras OTA (panel/apply local)."
fi

log "Actualización aplicada."