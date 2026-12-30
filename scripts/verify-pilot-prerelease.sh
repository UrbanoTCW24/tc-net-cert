#!/usr/bin/env bash
# Comprueba desde la estación que el manifiesto piloto 1.3.3 y el wheel son alcanzables.
set -euo pipefail

REPO="${GITHUB_REPO:-UrbanoTCW24/tc-net-cert}"
BRANCH="${TC_NET_CERT_RAW_BRANCH:-release/1.3.3}"
MANIFEST_URL="${1:-https://raw.githubusercontent.com/${REPO}/${BRANCH}/release/fleet-manifest.pilot-1.3.3.json}"

log() { printf '[verify-pilot] %s\n' "$*"; }
die() { log "ERROR: $*"; exit 1; }

command -v curl >/dev/null 2>&1 || die "curl requerido"

tmp="$(mktemp)"
trap 'rm -f "${tmp}" "${tmp}.whl"' EXIT
curl -fsSL "${MANIFEST_URL}" -o "${tmp}"
python3 - <<'PY' "${tmp}"
import json, sys
from pathlib import Path
d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
ver = str(d.get("version") or "")
url = str(d.get("url") or "")
sha = str(d.get("sha256") or "")
if not ver or not url or not sha:
    raise SystemExit("manifest incompleto")
base = url.rsplit("/", 1)[-1]
expect = f"tc_net_cert-{ver}-py3-none-any.whl"
if base != expect:
    raise SystemExit(f"wheel name mismatch: {base} != {expect}")
print(ver)
print(url)
print(sha)
PY

mapfile -t F < <(python3 - <<'PY' "${tmp}"
import json, sys
from pathlib import Path
d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(d["url"])
print(d["sha256"])
PY
)
whl_url="${F[0]}"
sha="${F[1]}"
log "HEAD wheel ${whl_url}"
curl -fsSI "${whl_url}" | head -n 1
whl_tmp="${tmp}.whl"
curl -fsSL -o "${whl_tmp}" "${whl_url}"
actual="$(sha256sum "${whl_tmp}" | awk '{print $1}')"
[[ "${actual}" == "${sha}" ]] || die "SHA256 distinto (remoto ${sha}, obtuvo ${actual})"
log "OK manifiesto + wheel + SHA256 (${BRANCH})"