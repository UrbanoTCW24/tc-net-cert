# Prueba de aceptación OTA — LAB-002 y LAB-005

Completar en sitio **antes** de `PRODUCTION_READY`. Adjuntar capturas o pegar salidas en `artifacts/certification/LAB_002_OTA_*.md` y `LAB_005_OTA_*.md`.

## Pre-condiciones

- [ ] `release_manifest_url` = `…/release/fleet-manifest.pilot.json` (sin versionar en URL)
- [ ] Versión actual anotada (panel o `pip show tc-net-cert`)
- [ ] Backup mental: `station_id`, `TOOL-*`, último TC en `/var/lib/tc-net-cert/runs/`

## Captura pre-OTA (cada lab)

```bash
sudo tc-net-cert-cli station show 2>/dev/null || true
grep -E 'station_id|release_manifest' /root/.config/tc-net-cert/supabase.env /etc/tc-net-cert/config.yaml 2>/dev/null | head -20
ls -lt /var/lib/tc-net-cert/runs | head -5
/opt/tc-net-cert/venv/bin/pip show tc-net-cert | grep -E '^Version'
```

## Desde panel (sin tocar supabase.env)

1. **Buscar actualización** → debe ofrecer **1.3.5**
2. **Actualizar** → esperar reinicio web
3. Panel carga; misma estación y órdenes visibles

## Post-OTA

```bash
/opt/tc-net-cert/venv/bin/pip show tc-net-cert | grep Version
grep release_manifest_url /root/.config/tc-net-cert/supabase.env
sha256sum /var/lib/tc-net-cert/last-download.whl 2>/dev/null || tail -30 /var/lib/tc-net-cert/last-update.log
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json | python3 -m json.tool
```

| Criterio P1-03 | LAB-002 | LAB-005 |
|----------------|---------|---------|
| Mismo `station_id` | | |
| Historial `runs/` intacto | | |
| Config red (`config.yaml`) sin borrado | | |
| Pendientes sync visibles en panel | | |
| `release_manifest_url` sin cambio | | |

## Evidencias

_Pegar aquí enlaces o rutas a archivos generados en lab._

- LAB-002: _pendiente_
- LAB-005: _pendiente_