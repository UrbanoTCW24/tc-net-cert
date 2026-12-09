# Piloto LAB-002 — tc-net-cert v1.3.2

Hotfix `lab-database-contract`. **No** actualiza `release/fleet-manifest.json` en `main` hasta cierre del piloto.

## Artefacto

- Wheel: `tc_net_cert-1.3.2-py3-none-any.whl`
- Manifiesto piloto (solo estación): `release/fleet-manifest.pilot-1.3.2.json`
- Override en estación: `release_manifest_url` apuntando al manifiesto piloto o URL directa del wheel de la release/tag.

## Instalación piloto (Ubuntu LAB-002)

```bash
set -euo pipefail
STAMP="$(date +%Y%m%d-%H%M%S)"
BK="/var/backups/tc-net-cert-pilot-${STAMP}"
sudo mkdir -p "${BK}"
sudo cp -a /root/.config/tc-net-cert "${BK}/config" 2>/dev/null || true
sudo cp -a /var/lib/tc-net-cert "${BK}/var-lib" 2>/dev/null || true
sudo systemctl stop tc-net-cert-web
PREV="$(/opt/tc-net-cert/venv/bin/tc-net-cert version | awk '{print $NF}')"
echo "${PREV}" | sudo tee "${BK}/previous-version.txt"
sudo /opt/tc-net-cert/venv/bin/pip install --no-deps /tmp/tc_net_cert-1.3.2-py3-none-any.whl
sudo systemctl start tc-net-cert-web
/opt/tc-net-cert/venv/bin/tc-net-cert version
/opt/tc-net-cert/venv/bin/tc-net-cert selftest
curl -sf http://127.0.0.1:8080/api/tool/identity | jq .
curl -sf -X POST http://127.0.0.1:8080/api/sync | jq .
```

Tras **tres corridas físicas**, comprobar en Supabase:

```sql
select run_id, station, tool_number, tool_version, verdict, recorded_at
from public.ont_runs
where station = 'LAB-002' and run_id ~ '^LAB-002-[0-9]{4}$'
order by recorded_at desc limit 5;
```

En disco, `report.json` debe incluir bloque `cloud_sync` con `ont_runs: true` y `lab_cert_skipped: true` (proyecto compartido ERP).

## Rollback

```bash
set -euo pipefail
BK="$(ls -dt /var/backups/tc-net-cert-pilot-* | head -1)"
PREV="$(cat "${BK}/previous-version.txt")"
sudo systemctl stop tc-net-cert-web
# Instalar wheel previo desde backup USB o release GitHub v${PREV}
sudo /opt/tc-net-cert/venv/bin/pip install --no-deps "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v${PREV}/tc_net_cert-${PREV}-py3-none-any.whl"
sudo cp -a "${BK}/config/." /root/.config/tc-net-cert/
sudo systemctl start tc-net-cert-web
/opt/tc-net-cert/venv/bin/tc-net-cert version
```

## OTA flota

`OTA_ACTIVATED: NO` hasta promover `fleet-manifest.json` en `main` tras piloto.