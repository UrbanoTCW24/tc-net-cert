#!/usr/bin/env bash
# Compila el wheel y arma dist_usb/ listo para copiar a USB (TECHCORP-LAB-ubuntu).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${ROOT}/dist_usb"
BUILD_DIR="${ROOT}/dist"

log() { printf '[build-usb-kit] %s\n' "$*"; }

if [[ -d "${OUT}" ]]; then
  if ! rm -rf "${OUT}" 2>/dev/null; then
    log "dist_usb con archivos root/sandbox; limpiando con sudo…"
    sudo rm -rf "${OUT}"
  fi
fi
mkdir -p "${OUT}/provision" "${BUILD_DIR}"

BUILD_VENV="${ROOT}/.build-venv"
if [[ ! -x "${BUILD_VENV}/bin/python3" ]]; then
    log "Creando venv de compilación en .build-venv"
    python3 -m venv "${BUILD_VENV}"
    "${BUILD_VENV}/bin/pip" install -q build
fi

log "Sincronizando kit estación → wheel ota/…"
for kit in configure-8lan.py fix-panel-slow.py repair-station-ota.sh remap-bench.sh configure-station-network.sh install-sync-timer.sh install-lab-from-github.sh; do
  if [[ -f "${ROOT}/scripts/${kit}" ]]; then
    cp -a "${ROOT}/scripts/${kit}" "${ROOT}/package-overlay/tc_net_cert/ota/${kit}"
  fi
done

log "Compilando wheel…"
(cd "${ROOT}" && "${BUILD_VENV}/bin/python" -m build --wheel --outdir "${BUILD_DIR}")

WHL="$(ls -1 "${BUILD_DIR}"/tc_net_cert-*.whl | sort -V | tail -1)"
cp -a "${WHL}" "${OUT}/"
SHA256="$(sha256sum "${WHL}" | awk '{print $1}')"
BASENAME="$(basename "${WHL}")"

VER="$(python3 - <<PY
import zipfile, re
from pathlib import Path
whl = Path("${WHL}")
with zipfile.ZipFile(whl) as zf:
    name = next(n for n in zf.namelist() if n.endswith("version.py"))
    text = zf.read(name).decode()
m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
print(m.group(1) if m else "0.0.0")
PY
)"

mkdir -p "${OUT}/scripts"
for script in apply-update.sh check-release-offer.sh download-release-wheel.sh \
  repair-station-ota.sh install-online.sh remap-bench.sh configure-8lan.py fix-panel-slow.py configure-station-network.sh install-sync-timer.sh install-lab-from-github.sh; do
  if [[ -f "${ROOT}/scripts/${script}" ]]; then
    cp -a "${ROOT}/scripts/${script}" "${OUT}/scripts/${script}"
  fi
done
cp -a "${ROOT}/release/fleet-manifest.json" "${OUT}/release/fleet-manifest.json" 2>/dev/null || true

cp -a "${ROOT}/provision/install-station.sh" "${OUT}/provision/"
cp -a "${ROOT}/provision/actualizar-offline.sh" "${OUT}/provision/"
cp -a "${ROOT}/provision/config_4lan.yaml.example" "${OUT}/provision/"
cp -a "${ROOT}/provision/config_8lan.yaml.example" "${OUT}/provision/"
cp -a "${ROOT}/provision/tc-net-cert-web.service" "${OUT}/provision/"
chmod +x "${OUT}/provision/"*.sh "${OUT}/scripts/"*.sh

if [[ -f "${ROOT}/package-overlay/techcorp-lab-root" ]]; then
    cp -a "${ROOT}/package-overlay/techcorp-lab-root" "${OUT}/provision/techcorp-lab-root"
    chmod 755 "${OUT}/provision/techcorp-lab-root"
fi

mkdir -p "${OUT}/docs" "${OUT}/profiles" "${OUT}/fixtures/runs"
[[ -f "${ROOT}/docs/supabase/dut_profiles.sql" ]] && cp -a "${ROOT}/docs/supabase/dut_profiles.sql" "${OUT}/docs/"
[[ -d "${ROOT}/profiles" ]] && cp -a "${ROOT}/profiles/"* "${OUT}/profiles/" 2>/dev/null || true
[[ -d "${ROOT}/fixtures/runs" ]] && cp -a "${ROOT}/fixtures/runs/"* "${OUT}/fixtures/runs/" 2>/dev/null || true

cat >"${OUT}/version.json" <<EOF
{
  "name": "tc-net-cert",
  "version": "${VER}",
  "wheel": "${BASENAME}",
  "sha256": "${SHA256}",
  "channel": "lab",
  "built_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

cat >"${OUT}/update_offer.json" <<EOF
{
  "version": "${VER}",
  "url": "",
  "mandatory": false,
  "channel": "lab",
  "sha256": "${SHA256}",
  "wheel": "${BASENAME}",
  "note": "Rellene url tras subir el wheel con scripts/upload_release.py"
}
EOF

cat >"${OUT}/LEEME-USB.txt" <<'EOF'
TECHCORP LAB — Kit USB (Ubuntu)

PC NUEVA (con Internet opcional):
  sudo bash provision/install-station.sh

PC YA INSTALADA (solo software):
  sudo bash provision/actualizar-offline.sh

Después de instalar:
  1. Editar /etc/tc-net-cert/config.yaml (MACs, station, operator).
  2. cp profiles/portals.example.yaml → ~/.config/tc-net-cert/portals.yaml (contraseñas del módem).
  3. Copiar supabase.env a /root/.config/tc-net-cert/supabase.env (chmod 0600).
  4. Abrir http://127.0.0.1:8080/ y usar «Sincronizar reglas».

Forzar plantilla 4 u 8 LAN:
  TC_NET_CERT_LAYOUT=4lan|8lan sudo bash provision/install-station.sh

SAFE MODE: mantener safe_mode: true — no mover la interfaz de gestión a namespaces.
EOF

INSTALL_TAR="${BUILD_DIR}/tc-net-cert-install-${VER}.tar.gz"
tar -czf "${INSTALL_TAR}" -C "${OUT}" .
cp -a "${INSTALL_TAR}" "${OUT}/"
INSTALL_URL="https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v${VER}/$(basename "${INSTALL_TAR}")"

cat >>"${OUT}/LEEME-USB.txt" <<EOF

Instalación en otra PC con Internet (sin USB):
  curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/main/scripts/install-online.sh | sudo bash

O descargar kit ${VER} y ejecutar:
  curl -fsSL -o kit.tar.gz "${INSTALL_URL}"
  sudo mkdir -p /tmp/tc-kit && sudo tar -xzf kit.tar.gz -C /tmp/tc-kit
  sudo bash /tmp/tc-kit/provision/install-station.sh
EOF

cat >"${OUT}/INSTALAR-OTRA-PC.txt" <<EOF
TECHCORP LAB — instalar en otra máquina (Ubuntu 64 bits)
========================================================
Versión del kit: ${VER}
Wheel: ${BASENAME}
SHA256: ${SHA256}

Esta carpeta (kit en la USB) suele ser:
  .../TECHCORP-LAB-ubuntu/kit-${VER}/
(o el mismo contenido si extrajiste tc-net-cert-install-${VER}.tar.gz)

--- PC nueva (8 LAN de prueba) ---

  cd /media/\$USER/.../TECHCORP-LAB-ubuntu/kit-${VER}
  sudo TC_NET_CERT_LAYOUT=8lan bash provision/install-station.sh

PC nueva (solo 4 LAN): use TC_NET_CERT_LAYOUT=4lan en lugar de 8lan.

--- Ya tiene TECHCORP (solo actualizar software, no toca config.yaml) ---

  cd .../kit-${VER}
  sudo bash provision/actualizar-offline.sh

--- Instalador clásico de la USB (wheels + código fuente) ---

  cd .../TECHCORP-LAB-ubuntu
  sudo bash instalar.sh

--- Después de instalar (cualquier opción) ---

  1. Editar /etc/tc-net-cert/config.yaml (MACs, station, operador).
  2. Opcional: copiar privado/supabase.env y privado/portals.yaml de la USB
     a /root/.config/tc-net-cert/ (chmod 0600 en supabase.env).
  3. Abrir el panel: http://127.0.0.1:8080/

--- Volver a compilar el kit (estación LAB-002) ---

  cd ~/tc-net-cert-dev
  bash scripts/build-usb-kit.sh
  Copiar dist_usb/ a la USB, por ejemplo:
    rsync -a dist_usb/ /media/\$USER/.../TECHCORP-LAB-ubuntu/kit-${VER}/

--- Instalación por Internet (si existe release en GitHub) ---

  curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/main/scripts/install-online.sh | sudo bash

  O descargar el tar ${VER}:
    curl -fsSL -o kit.tar.gz "${INSTALL_URL}"
    sudo mkdir -p /tmp/tc-kit && sudo tar -xzf kit.tar.gz -C /tmp/tc-kit
    sudo bash /tmp/tc-kit/provision/install-station.sh
EOF

log "Kit listo: ${OUT}"
log "Wheel: ${BASENAME} (${VER})"
log "Instalador tar: ${INSTALL_TAR}"
log "Copie dist_usb/ a la USB (ej. /media/usb/TECHCORP-LAB-ubuntu/)"
