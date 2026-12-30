# OTA SHA256 — auditoría artefacto público v1.3.3

**Fecha:** 2026-12-30  
**Causa:** manifiesto piloto con SHA de upload previo (`343e546…`); asset en GitHub desde `2026-12-30T04:54:43Z`.

## Descargas comparadas

| Fuente | Bytes | SHA-256 |
|--------|------:|---------|
| URL pública (`curl -fsSL` releases/download/v1.3.3/…) | 319031 | `ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9` |
| `gh release download v1.3.3` | 319031 | **igual** |

Contenido idéntico (mismo blob en Azure `release-assets`).

## Candidato certificado

| Check | Resultado |
|-------|-----------|
| `version.py` → 1.3.3 | OK |
| `ont_erp_contract.py` + `report_json` en `supabase_runs.py` | OK |
| `ota/apply-update.sh` → nombre wheel + SHA remoto obligatorio | OK |
| Wheel ZIP válido (101 entradas) | OK |

## Panel LAB-005

- Wheel incluye `_catalog_cached` / `_catalog_dedupe` en `server.py` (histórico panel).
- Cambios locales `fix-panel-slow.py` en `runs.py` **no** están en el wheel; tras OTA, si el panel vuelve a sentirse lento, re-aplicar solo ese parche sobre el venv o incorporarlo en una versión posterior (fuera de este hotfix SHA).

## SHA definitivo piloto

`ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9`

**URL:** https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.3/tc_net_cert-1.3.3-py3-none-any.whl

## LAB-005 reintento

```bash
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/repair-station-ota.sh" \
  | sudo bash -s -- --apply-pilot-133
```

O panel con `release_manifest_url` → `fleet-manifest.pilot-1.3.3.json` (rama `release/1.3.3` @ commit post-fix).