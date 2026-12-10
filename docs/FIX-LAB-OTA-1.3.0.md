# LAB en 1.3.0: el panel no actualiza

## Qué debe pasar hoy

El manifiesto en **main** anuncia **1.3.1** (no 1.3.2 hasta cierre de piloto y `fleet-manifest` en producción).

| Paso en panel | Resultado esperado |
|---------------|-------------------|
| **Buscar actualización** | Alerta o pastilla «Nueva 1.3.1» |
| **Actualizar software** | Tras ~1 min, recargar: header **v1.3.1** |

Si sigue en **1.3.0**, la consulta al manifiesto puede estar bien pero **falló la instalación en segundo plano**.

## Causas frecuentes (1.3.0)

1. **Falta** `/opt/tc-net-cert/scripts/apply-update.sh` (instalación antigua o solo `pip` sin kit).
2. **Proceso colgado**: en 1.3.0 el panel capturaba la salida del script en un pipe y a veces **bloquea** `pip`/`curl` (parche en rama hotfix; en 1.3.0 use reparación manual abajo).
3. **Lock olvidado**: `/run/tc-net-cert/updating` si una actualización anterior abortó.
4. **Prueba activa**: el panel rechaza con *«Finalice las pruebas activas…»*.
5. **Sin Internet** en el momento del clic (el manifiesto no se descarga).
6. **Expectativa 1.3.2**: la flota general aún no ofrece 1.3.2 por OTA; en LAB-002 piloto use manifiesto piloto o wheel rc.1.

## Diagnóstico rápido (SSH en la PC lab)

```bash
/opt/tc-net-cert/venv/bin/tc-net-cert version
curl -sf "http://127.0.0.1:8080/api/system/update/check?force=1" | jq .
test -x /opt/tc-net-cert/scripts/apply-update.sh && echo script_ok || echo script_falta
sudo tail -30 /var/lib/tc-net-cert/last-update.log 2>/dev/null || echo sin_log
ls -la /run/tc-net-cert/updating /var/lib/tc-net-cert/updating 2>/dev/null || true
```

O script unificado (desde repo en main):

```bash
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/main/scripts/repair-station-ota.sh" \
  | sudo bash -s -- --diagnose
```

> Hasta que `repair-station-ota.sh` esté en **main**, copie el archivo del repo o use los comandos manuales de abajo.

## Corregir LAB-002 (y resto de equipos 1.3.0)

### A) Alinear con flota **1.3.1** (recomendado si no es piloto 1.3.2)

Banco libre, sin prueba en curso:

```bash
sudo mkdir -p /opt/tc-net-cert/scripts
sudo curl -fsSL -o /opt/tc-net-cert/scripts/apply-update.sh \
  "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/main/scripts/apply-update.sh"
sudo chmod 755 /opt/tc-net-cert/scripts/apply-update.sh
sudo rm -f /run/tc-net-cert/updating /var/lib/tc-net-cert/updating

sudo curl -fsSL -o /tmp/tc_net_cert-1.3.1-py3-none-any.whl \
  "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.1/tc_net_cert-1.3.1-py3-none-any.whl"
echo "f30c3bc63bdfccbacf7a87f2dea733c4ad4347e7108c827786b34343ab681b3c  /tmp/tc_net_cert-1.3.1-py3-none-any.whl" | sha256sum -c -

sudo /opt/tc-net-cert/scripts/apply-update.sh \
  /tmp/tc_net_cert-1.3.1-py3-none-any.whl \
  f30c3bc63bdfccbacf7a87f2dea733c4ad4347e7108c827786b34343ab681b3c

/opt/tc-net-cert/venv/bin/tc-net-cert version
/opt/tc-net-cert/venv/bin/tc-net-cert selftest
```

Luego recargar el panel en el navegador.

### B) Piloto **1.3.2** solo en LAB-002

Ver [`PILOT-LAB-002-V1.3.2.md`](PILOT-LAB-002-V1.3.2.md): wheel **v1.3.2-rc.1** y SHA256 del piloto. Mismo `apply-update.sh` con URL o archivo local.

### C) Varios PCs

1. Repetir bloque **A** en cada estación (o USB con `.whl` + `provision/actualizar-offline.sh`).
2. No cambiar `supabase.env` ni `config.yaml`.
3. Tras pasar a **1.3.1**, el botón **Actualizar** del panel vuelve a ser fiable; en la siguiente entrega de wheel (1.3.2) incluirá el arreglo del pipe en el servidor web.

## Si el panel mostró éxito pero la versión no cambió

```bash
sudo journalctl -u tc-net-cert-web --since "30 min ago" --no-pager | tail -40
sudo tail -50 /var/lib/tc-net-cert/last-update.log
```

Busque `Falta apply-update`, `SHA256 no coincide`, `curl`, `Permission denied` o proceso `apply-update` detenido.

## Resumen operativo

| Objetivo | Acción |
|----------|--------|
| Flota estable ahora | Manual → **1.3.1** (bloque A) |
| LAB-002 piloto hotfix | Manual → **1.3.2-rc.1** |
| Evitar repetir el fallo en 1.3.0 | No confiar solo en el botón hasta tener script OTA + apply manual una vez |
| OTA 1.3.2 + modal para todos | Tras piloto: release 1.3.2 + `fleet-manifest` en main |