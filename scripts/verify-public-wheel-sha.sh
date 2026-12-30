#!/usr/bin/env bash
# Verifica que el wheel en GitHub Releases coincide con el SHA del manifiesto.
set -euo pipefail

MANIFEST="${1:-release/fleet-manifest.pilot.json}"
[[ -f "${MANIFEST}" ]] || { echo "Falta ${MANIFEST}" >&2; exit 1; }

read -r VER URL SHA < <(python3 - <<PY "${MANIFEST}"
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print(d["version"], d["url"], d["sha256"])
PY
)

TMP="$(mktemp)"
cleanup() { rm -f "${TMP}"; }
trap cleanup EXIT

echo "Descargando ${URL}…"
curl -fsSL "${URL}" -o "${TMP}"
ACTUAL="$(sha256sum "${TMP}" | awk '{print $1}')"
SIZE="$(wc -c < "${TMP}" | tr -d ' ')"

if [[ "${ACTUAL}" != "${SHA}" ]]; then
  echo "ERROR: SHA manifiesto ${SHA}" >&2
  echo "       SHA descarga  ${ACTUAL}" >&2
  exit 1
fi

python3 -c "
import re, sys, zipfile
whl, expect = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(whl) as zf:
    text = zf.read('tc_net_cert/version.py').decode()
m = re.search(r'__version__\s*=\s*\"([^\"]+)\"', text)
got = m.group(1) if m else ''
if got != expect:
    raise SystemExit(f'version.py en wheel: {got!r} != {expect!r}')
" "${TMP}" "${VER}"

echo "OK ${VER} (${SIZE} bytes) SHA ${ACTUAL}"