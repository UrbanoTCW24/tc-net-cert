# Piloto LAB-002 — tc-net-cert v1.3.2

Hotfix `lab-database-contract`. **No** actualiza `release/fleet-manifest.json` en `main` hasta cierre del piloto.

## Artefacto (pre-release)

- Wheel: `tc_net_cert-1.3.2-py3-none-any.whl` desde tag **`v1.3.2-rc.1`**
- URL: `https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.2-rc.1/tc_net_cert-1.3.2-py3-none-any.whl`
- SHA256: `075b282981f2e2b4bf8f404ad5b2ee65418b792506ee40b08462010f87c72f62`
- Manifiesto piloto (solo estación): `release/fleet-manifest.pilot-1.3.2.json` — **no** sustituye `fleet-manifest.json` en `main`
- Override en estación: URL del pre-release o manifiesto piloto en rama `hotfix/lab-database-contract`

## Backup antes de instalar (config, mediciones, cola)

```bash
STAMP="$(date +%Y%m%d-%H%M%S)"
BK="/var/backups/tc-net-cert-pilot-${STAMP}"
sudo mkdir -p "${BK}"
sudo cp -a /root/.config/tc-net-cert "${BK}/config"
sudo cp -a /var/lib/tc-net-cert "${BK}/var-lib"
# Corridas locales (ajustar si TC_NET_CERT_RUNS o ruta custom):
sudo cp -a /var/lib/tc-net-cert/runs "${BK}/runs" 2>/dev/null || \
  sudo cp -a "$(grep -r runs_root /root/.config/tc-net-cert/config.yaml 2>/dev/null | awk '{print $2}')" "${BK}/runs" 2>/dev/null || true
# Pendientes de sync (report.json sin cloud_sync.ont_runs):
find /var/lib/tc-net-cert/runs -name report.json 2>/dev/null | while read -r f; do
  jq -e '.cloud_sync.ont_runs == true' "$f" >/dev/null 2>&1 || echo "PENDIENTE: $f"
done | sudo tee "${BK}/pending-sync.txt"
```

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
curl -fsSL -o /tmp/tc_net_cert-1.3.2-py3-none-any.whl \
  "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.2-rc.1/tc_net_cert-1.3.2-py3-none-any.whl"
echo "075b282981f2e2b4bf8f404ad5b2ee65418b792506ee40b08462010f87c72f62  /tmp/tc_net_cert-1.3.2-py3-none-any.whl" | sha256sum -c -
sudo /opt/tc-net-cert/venv/bin/pip install --no-deps /tmp/tc_net_cert-1.3.2-py3-none-any.whl
sudo systemctl start tc-net-cert-web
/opt/tc-net-cert/venv/bin/tc-net-cert version
/opt/tc-net-cert/venv/bin/tc-net-cert selftest
curl -sf http://127.0.0.1:8080/api/tool/identity | jq .
curl -sf -X POST http://127.0.0.1:8080/api/sync | jq .
```

## Prueba de tres corridas físicas (criterio piloto)

1. Corrida 1 — registrar `TC-…` / `LAB-002-…`, veredicto y serial en panel.
2. Corrida 2 — reenvío/sync de la misma orden (idempotencia, sin duplicar `LAB-002-NNNN`).
3. Corrida 3 — orden nueva; confirmar numeración local y `validation_number` en nube.

Tras cada corrida (o al cierre):

```bash
jq '.cloud_sync' /var/lib/tc-net-cert/runs/*/*/TC-*/report.json 2>/dev/null | tail -3
curl -sf -X POST http://127.0.0.1:8080/api/sync | jq .
```

## Validación Supabase (solo lectura)

```sql
-- Últimas corridas piloto LAB-002
select run_id, station, serial, verdict, tool_number, tool_version, recorded_at
from public.ont_runs
where station = 'LAB-002' and run_id ~ '^LAB-002-[0-9]{4}$'
order by recorded_at desc limit 10;

-- Sin duplicados en formato validación
select run_id, count(*) from public.ont_runs
where run_id ~ '^LAB-002-[0-9]{4}$'
group by run_id having count(*) > 1;

-- Legacy paralelo (no mezclar con criterio piloto tc-net-cert)
select run_id, station, tool_number, recorded_at
from public.ont_runs
where station = 'LAB-02' and run_id like 'TC-%'
order by recorded_at desc limit 5;
```

En disco, `report.json` debe incluir `cloud_sync` con `ont_runs: true` y `lab_cert_skipped: true` (tabla ERP homónima sin contrato tc-net-cert). Ver `docs/ERP-ONT-RUNS-CONTRACT.md`.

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