#!/usr/bin/env bash
# Migración flota legada (1.3.3+): manifiesto piloto permanente, reparar OTA, actualizar wheel, agente central.
set -uo pipefail

REPO="${GITHUB_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_RAW_BRANCH:-release/1.3.3}"
RAW="https://raw.githubusercontent.com/${REPO}/${BRANCH}"
PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV="${TC_NET_CERT_VENV:-${PREFIX}/venv}"
SUPABASE_ENV="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"
PILOT_MANIFEST="${TC_NET_CERT_PILOT_MANIFEST_URL:-${RAW}/release/fleet-manifest.pilot.json}"
EXPECTED_LAB="${TC_NET_CERT_EXPECTED_LAB_ID:-}"
SKIP_OTA="${TC_NET_CERT_SKIP_OTA:-0}"

log() { printf '[fleet-migrate] %s\n' "$*" >&2; }

installed_version() {
    [[ -x "${VENV}/bin/python3" ]] || return 0
    "${VENV}/bin/python3" -c "from tc_net_cert.version import __version__; print(__version__)" 2>/dev/null || true
}

patch_manifest_legacy() {
    [[ -f "${SUPABASE_ENV}" ]] || return 1
    local key=release_manifest_url
    if grep -q "^${key}=" "${SUPABASE_ENV}"; then
        if grep -E "^${key}=.*fleet-manifest\.pilot-1\.3\.[234]" "${SUPABASE_ENV}" >/dev/null \
            || grep -E "^${key}=.*hotfix/lab-database-contract" "${SUPABASE_ENV}" >/dev/null \
            || grep -E "^${key}=.*f7d91f6" "${SUPABASE_ENV}" >/dev/null; then
            sed -i "s|^${key}=.*|${key}=${PILOT_MANIFEST}|" "${SUPABASE_ENV}"
            return 0
        fi
        return 1
    fi
    printf '\n%s=%s\n' "${key}" "${PILOT_MANIFEST}" >>"${SUPABASE_ENV}"
    chmod 600 "${SUPABASE_ENV}" 2>/dev/null || true
    return 0
}

PREV_VER="$(installed_version)"
PREV_VER="${PREV_VER:-unknown}"
ERRORS=()
MANIFEST_FIXED=0
OTA_APPLIED=0
AGENT_INSTALLED=0
REGISTER_OK=0
STATION_CODE=""
TOOL_NUMBER=""
NEW_VER="${PREV_VER}"

if patch_manifest_legacy; then MANIFEST_FIXED=1; fi

mkdir -p "${PREFIX}/scripts"
for name in apply-update.sh repair-station-ota.sh install-fleet-agent.sh; do
    if [[ ! -x "${PREFIX}/scripts/${name}" ]]; then
        curl -fsSL "${RAW}/scripts/${name}" -o "${PREFIX}/scripts/${name}" 2>/dev/null && chmod 755 "${PREFIX}/scripts/${name}" || true
    fi
done

if [[ -x "${PREFIX}/scripts/repair-station-ota.sh" ]]; then
    TC_NET_CERT_RAW_BRANCH="${BRANCH}" TC_NET_CERT_PILOT_MANIFEST_URL="${PILOT_MANIFEST}" \
        bash "${PREFIX}/scripts/repair-station-ota.sh" --diagnose || ERRORS+=("diagnose_ota")
fi

if [[ "${SKIP_OTA}" != "1" && -x "${PREFIX}/scripts/apply-update.sh" ]]; then
    tmp="$(mktemp)"
    if curl -fsSL "${PILOT_MANIFEST}" -o "${tmp}"; then
        read -r TARGET_VER TARGET_URL TARGET_SHA < <(
            python3 - <<PY
import json
d=json.load(open("${tmp}", encoding="utf-8"))
print(d.get("version",""), d.get("url",""), d.get("sha256",""))
PY
        )
        rm -f "${tmp}"
        if [[ -n "${TARGET_VER}" && "${PREV_VER}" != "${TARGET_VER}" && -n "${TARGET_URL}" && -n "${TARGET_SHA}" ]]; then
            if bash "${PREFIX}/scripts/apply-update.sh" "${TARGET_URL}" "${TARGET_SHA}"; then
                OTA_APPLIED=1
            else
                ERRORS+=("ota_apply_failed")
            fi
        fi
    else
        ERRORS+=("manifest_fetch_failed")
    fi
fi

NEW_VER="$(installed_version)"
NEW_VER="${NEW_VER:-${PREV_VER}}"

export TC_NET_CERT_SUPABASE="${SUPABASE_ENV}"
if [[ -f "${SUPABASE_ENV}" && -x "${VENV}/bin/python3" ]]; then
    reg_out="$("${VENV}/bin/python3" -m tc_net_cert.fleet.agent_register \
        --expected-lab-id "${EXPECTED_LAB}" \
        --pilot-manifest-url "${PILOT_MANIFEST}" 2>&1)" || reg_out="${reg_out:-fleet module missing}"
    log "${reg_out}"
    last_line="$(echo "${reg_out}" | tail -1)"
    if echo "${last_line}" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get('ok') else 1)" 2>/dev/null; then
        REGISTER_OK=1
        STATION_CODE="$(echo "${last_line}" | python3 -c "import json,sys; print(json.load(sys.stdin).get('station_code',''))")"
        TOOL_NUMBER="$(echo "${last_line}" | python3 -c "import json,sys; print(json.load(sys.stdin).get('tool_number',''))")"
        if echo "${last_line}" | python3 -c "import json,sys; print(json.load(sys.stdin).get('manifest',{}).get('changed'))" | grep -q True; then
            MANIFEST_FIXED=1
        fi
    elif "${VENV}/bin/python3" -c "import tc_net_cert.config.station_provision" 2>/dev/null; then
        if "${VENV}/bin/python3" - <<'PY' 2>/dev/null; then
from tc_net_cert.config.loader import default_config_path
from tc_net_cert.config.station_provision import provision_station
import json
r = provision_station(config_path=default_config_path())
print(json.dumps(r))
PY
            REGISTER_OK=1
            STATION_CODE="$("${VENV}/bin/python3" -c "import json; print(json.load(open('/var/lib/tc-net-cert/station_identity.json')).get('station_code',''))" 2>/dev/null || true)"
        else
            ERRORS+=("registry_failed")
        fi
    else
        ERRORS+=("no_fleet_or_provision_module")
    fi
else
    ERRORS+=("sin_supabase_env")
fi

if [[ -x "${PREFIX}/scripts/install-fleet-agent.sh" ]]; then
    bash "${PREFIX}/scripts/install-fleet-agent.sh" && AGENT_INSTALLED=1 || ERRORS+=("agent_install_failed")
elif [[ -f "${PREFIX}/scripts/install-fleet-agent.sh" ]]; then
    bash "${PREFIX}/scripts/install-fleet-agent.sh" && AGENT_INSTALLED=1 || ERRORS+=("agent_install_failed")
else
    curl -fsSL "${RAW}/scripts/install-fleet-agent.sh" -o "${PREFIX}/scripts/install-fleet-agent.sh" 2>/dev/null && chmod 755 "${PREFIX}/scripts/install-fleet-agent.sh"
    [[ -x "${PREFIX}/scripts/install-fleet-agent.sh" ]] && bash "${PREFIX}/scripts/install-fleet-agent.sh" && AGENT_INSTALLED=1 || ERRORS+=("agent_install_failed")
fi

NEW_VER="$(installed_version)"
NEW_VER="${NEW_VER:-${PREV_VER}}"

POST_CHECK="{}"
if curl -fsSL "${RAW}/scripts/fleet-post-check.sh" -o /tmp/fleet-post-check.sh 2>/dev/null; then
    chmod 755 /tmp/fleet-post-check.sh
    POST_CHECK="$(sudo bash /tmp/fleet-post-check.sh 2>/dev/null || echo '{}')"
fi

STATUS="ok"
[[ ${#ERRORS[@]} -gt 0 ]] && STATUS="error"

export ERRORS_CSV="$( (IFS=$'\036'; echo "${ERRORS[*]:-}") )"
export EXPECTED_LAB PREV_VER NEW_VER STATUS STATION_CODE TOOL_NUMBER
export MANIFEST_FIXED="${MANIFEST_FIXED}" OTA_APPLIED="${OTA_APPLIED}" AGENT_INSTALLED="${AGENT_INSTALLED}" REGISTER_OK="${REGISTER_OK}"
export POST_CHECK_JSON="${POST_CHECK}"
STATUS="${STATUS}"
export STATUS

python3 - <<'PY'
import json, os, socket
errs = [e for e in os.environ.get("ERRORS_CSV", "").split("\x1e") if e]
try:
    post = json.loads(os.environ.get("POST_CHECK_JSON") or "{}")
except json.JSONDecodeError:
    post = {}
body = {
    "lab_id": os.environ.get("EXPECTED_LAB", ""),
    "hostname": socket.gethostname(),
    "previous_version": os.environ.get("PREV_VER", ""),
    "installed_version": os.environ.get("NEW_VER", ""),
    "status": os.environ.get("STATUS", "error"),
    "manifest_fixed": os.environ.get("MANIFEST_FIXED") == "1",
    "ota_applied": os.environ.get("OTA_APPLIED") == "1",
    "agent_installed": os.environ.get("AGENT_INSTALLED") == "1",
    "registry_sync": os.environ.get("REGISTER_OK") == "1",
    "station_code": os.environ.get("STATION_CODE", "") or post.get("station_code", ""),
    "tool_number": os.environ.get("TOOL_NUMBER", "") or post.get("tool_number", ""),
    "bench_layout": post.get("bench_layout", ""),
    "port_count": post.get("port_count", 0),
    "ota_ready": post.get("ota_ready", False),
    "fleet_agent_active": post.get("fleet_agent_active", False),
    "errors": errs,
}
if post:
    body["post_check"] = post
print(json.dumps(body, ensure_ascii=False))
PY