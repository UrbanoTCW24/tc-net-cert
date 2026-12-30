#!/usr/bin/env bash
# TC-LAB Fleet Central — instalador de transición legacy (idempotente).
# Estaciones 1.3.1–1.3.6: OTA certificado a 1.3.7 + agente central. No toca LAB/TOOL ni certificados.
# Rev: legacy-bootstrap-2026-12-30
set -euo pipefail

CENTRAL_DEFAULT="https://fleet-central-seven.vercel.app"
CENTRAL_URL="${1:-${CENTRAL_DEFAULT}}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
PILOT="${TC_NET_CERT_PILOT_MANIFEST_URL:-https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json}"
RAW_REF="${TC_NET_CERT_RAW_REF:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${RAW_REF}"
PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV="${PREFIX}/venv"
APPLY="${PREFIX}/scripts/apply-update.sh"
PYTHON="${VENV}/bin/python3"
AGENT_JSON="/var/lib/tc-net-cert/fleet_agent.json"
MIN_TARGET="${TC_NET_CERT_MIN_AGENT_VERSION:-1.3.7}"

log() { printf '[enroll-fleet] %s\n' "$*"; }
fail() { log "ERROR: $*"; exit 1; }

[[ "${EUID}" -eq 0 ]] || fail "Ejecutar con sudo."

export TC_NET_CERT_SUPABASE="${ENV_FILE}"

[[ -x "${PYTHON}" ]] || fail "No hay Python en ${PYTHON}; instale tc-net-cert en ${PREFIX} primero."

secure_agent_json() {
  [[ -f "${AGENT_JSON}" ]] || return 0
  chmod 600 "${AGENT_JSON}" 2>/dev/null || true
  chown root:root "${AGENT_JSON}" 2>/dev/null || true
}

configure_env() {
  touch "${ENV_FILE}"
  chmod 600 "${ENV_FILE}"
  if grep -q '^fleet_central_url=' "${ENV_FILE}"; then
    sed -i "s|^fleet_central_url=.*|fleet_central_url=${CENTRAL_URL}|" "${ENV_FILE}"
  else
    printf '\nfleet_central_url=%s\n' "${CENTRAL_URL}" >>"${ENV_FILE}"
  fi
  # Manifiesto piloto permanente (normaliza URLs legacy version-pinned).
  if grep -q '^release_manifest_url=' "${ENV_FILE}"; then
    sed -i "s|^release_manifest_url=.*|release_manifest_url=${PILOT}|" "${ENV_FILE}"
  else
    printf 'release_manifest_url=%s\n' "${PILOT}" >>"${ENV_FILE}"
  fi
}

installed_version() {
  "${PYTHON}" -c "from tc_net_cert.version import __version__; print(__version__)" 2>/dev/null || echo "0.0.0"
}

needs_ota_bootstrap() {
  "${PYTHON}" - <<PY
import sys
try:
    from tc_net_cert.version import __version__ as v
except Exception:
    v = "0.0.0"
try:
    import tc_net_cert.fleet.central_poll  # noqa: F401
    has_fleet = True
except Exception:
    has_fleet = False

def parse(s):
    parts = []
    for x in str(s).strip().split(".")[:3]:
        x = x.split("-")[0].split("+")[0]
        try:
            parts.append(int(x))
        except ValueError:
            parts.append(0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)

cur = parse(v)
need = parse("${MIN_TARGET}")
if cur < need or not has_fleet:
    sys.exit(0)
sys.exit(1)
PY
}

has_fleet_module() {
  "${PYTHON}" -c "import tc_net_cert.fleet.central_poll" 2>/dev/null
}

ensure_apply_script() {
  mkdir -p "${PREFIX}/scripts"
  curl -fsSL "${RAW}/scripts/apply-update.sh" -o "${APPLY}.new"
  chmod 755 "${APPLY}.new"
  mv "${APPLY}.new" "${APPLY}"
}

fetch_pilot_wheel() {
  local tmp manifest
  tmp="$(mktemp)"
  manifest="$(mktemp)"
  curl -fsSL "${PILOT}" -o "${manifest}"
  "${PYTHON}" - <<PY >"${tmp}"
import json, sys
d = json.load(open("${manifest}", encoding="utf-8"))
ver = str(d.get("version") or "").strip()
url = str(d.get("url") or "").strip()
sha = str(d.get("sha256") or "").strip()
if not ver or not url or not sha:
    sys.exit(2)
print(ver, url, sha)
PY
  rm -f "${manifest}"
  read -r TARGET_VER TARGET_URL TARGET_SHA <"${tmp}" || true
  rm -f "${tmp}"
  [[ -n "${TARGET_URL:-}" && -n "${TARGET_SHA:-}" ]] || fail "Manifiesto piloto inválido (${PILOT})."
  printf '%s\n%s\n%s\n' "${TARGET_VER}" "${TARGET_URL}" "${TARGET_SHA}"
}

run_ota_to_pilot() {
  local TARGET_VER TARGET_URL TARGET_SHA cur
  log "Versión instalada: $(installed_version); objetivo mínimo ${MIN_TARGET}."
  mapfile -t _wheel < <(fetch_pilot_wheel)
  TARGET_VER="${_wheel[0]}"
  TARGET_URL="${_wheel[1]}"
  TARGET_SHA="${_wheel[2]}"
  cur="$(installed_version)"
  if [[ "${cur}" == "${TARGET_VER}" ]] && has_fleet_module; then
    log "Ya en ${TARGET_VER} con módulo fleet."
    return 0
  fi
  log "Aplicando OTA piloto → ${TARGET_VER} (SHA-256 verificado)…"
  ensure_apply_script
  bash "${APPLY}" "${TARGET_URL}" "${TARGET_SHA}"
  cur="$(installed_version)"
  [[ "${cur}" == "${TARGET_VER}" ]] || fail "Tras OTA la versión es ${cur}, se esperaba ${TARGET_VER}. Vea ${TC_NET_CERT_UPDATE_LOG:-/var/lib/tc-net-cert/last-update.log}"
  has_fleet_module || fail "Tras OTA ${TARGET_VER} sigue sin tc_net_cert.fleet."
  log "OTA completado: ${cur}."
}

sync_root_helper() {
  local dest=/usr/local/sbin/techcorp-lab-root
  if [[ -x "${dest}" ]] && grep -q 'fleet-central-poll' "${dest}" 2>/dev/null; then
    log "techcorp-lab-root ya incluye fleet-central-poll."
    return 0
  fi
  if [[ -f "${PREFIX}/package-overlay/techcorp-lab-root" ]]; then
    install -m 755 "${PREFIX}/package-overlay/techcorp-lab-root" "${dest}"
    log "techcorp-lab-root actualizado desde package-overlay."
    return 0
  fi
  curl -fsSL "${RAW}/package-overlay/techcorp-lab-root" -o "${dest}.new"
  chmod 755 "${dest}.new"
  mv "${dest}.new" "${dest}"
  log "techcorp-lab-root actualizado desde GitHub (${RAW_REF})."
}

sync_fleet_units() {
  mkdir -p "${PREFIX}/scripts"
  local f
  for f in install-fleet-agent.sh fleet-post-check.sh enroll-fleet-central.sh install-fleet-station.sh \
    ensure-fleet-systemd.sh fleet-central-poll.sh recover-fleet-agent.sh sync-engine-overlay.sh; do
    curl -fsSL "${RAW}/scripts/${f}" -o "${PREFIX}/scripts/${f}"
    chmod 755 "${PREFIX}/scripts/${f}"
  done
  for f in tc-net-cert-fleet-agent.service tc-net-cert-fleet-agent.timer; do
    curl -fsSL "${RAW}/scripts/${f}" -o "/tmp/${f}"
    install -m 644 "/tmp/${f}" "/etc/systemd/system/${f}"
  done
}

enable_fleet_timer() {
  systemctl daemon-reload
  systemctl reset-failed tc-net-cert-fleet-agent.service 2>/dev/null || true
  systemctl enable tc-net-cert-fleet-agent.timer
  systemctl restart tc-net-cert-fleet-agent.timer
  log "Timer fleet habilitado (poll ~cada 2 min)."
}

verify_poll_output() {
  local outfile="$1"
  "${PYTHON}" - <<PY
import json, sys
from pathlib import Path

raw = Path("${outfile}").read_text(encoding="utf-8")
try:
    summary = json.loads(raw.strip().splitlines()[-1])
except Exception as exc:
    print(f"salida poll inválida: {exc}", file=sys.stderr)
    sys.exit(1)

if not summary.get("ok"):
    print(json.dumps(summary, ensure_ascii=False), file=sys.stderr)
    sys.exit(1)

steps = summary.get("steps") or []
enroll = hb = None
for step in steps:
    if isinstance(step, dict):
        if "enroll" in step:
            enroll = step["enroll"]
        if "heartbeat" in step:
            hb = step["heartbeat"]

if enroll is None or not enroll.get("ok"):
    print("enroll falló:", enroll, file=sys.stderr)
    sys.exit(1)
if hb is None or not hb.get("ok"):
    print("heartbeat falló:", hb, file=sys.stderr)
    sys.exit(1)

print(json.dumps({"ok": True, "station": enroll.get("station_code"), "enroll": True, "heartbeat": True}))
PY
}

run_poll_and_verify() {
  local out tmp rc
  tmp="$(mktemp)"
  secure_agent_json
  set +e
  "${PYTHON}" -m tc_net_cert.fleet.central_poll >"${tmp}" 2>&1
  rc=$?
  set -e
  cat "${tmp}"
  [[ "${rc}" -eq 0 ]] || fail "central_poll terminó con código ${rc}."
  verify_poll_output "${tmp}"
  rm -f "${tmp}"
  secure_agent_json
}

timer_active() {
  systemctl is-active --quiet tc-net-cert-fleet-agent.timer
}

log "TC-LAB Fleet Central — bootstrap legacy (raw=${RAW_REF})"
log "Central: ${CENTRAL_URL}"

configure_env
secure_agent_json

if needs_ota_bootstrap; then
  run_ota_to_pilot
else
  log "Versión $(installed_version) ≥ ${MIN_TARGET} y módulo fleet presente; OTA omitido."
  has_fleet_module || fail "Falta tc_net_cert.fleet sin criterio de OTA."
fi

sync_root_helper
sync_fleet_units
bash "${PREFIX}/scripts/install-fleet-agent.sh"
enable_fleet_timer
timer_active || fail "tc-net-cert-fleet-agent.timer no está activo."

log "Ejecutando enrolamiento + heartbeat…"
run_poll_and_verify

log "PASS — agente Fleet Central conectado; LAB-ID/TOOL-ID y datos locales conservados."
log "Siguiente: dashboard ${CENTRAL_URL} → inventario / heartbeat."