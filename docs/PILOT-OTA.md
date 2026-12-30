# OTA piloto — endpoint permanente

## URL del manifiesto (no versionada en estaciones)

```bash
# supabase.env — una sola vez; no cambiar en cada release
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json
```

HQ actualiza **`release/fleet-manifest.pilot.json`** en cada release (mismo path, nuevo contenido).

## Auditoría (solo HQ)

Copias congeladas: `release/fleet-manifest.pilot-1.3.5.json`, etc.

## P0-01

No usar tag git `v1.3.4` como referencia de código. Usar **v1.3.5+** con tag en `release/1.3.3`.  
Ver `artifacts/certification/OTA_TRACEABILITY_P0-01.md`.

## Reparación

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/repair-station-ota.sh | \
  sudo env TC_NET_CERT_RAW_BRANCH=release/1.3.3 bash -s -- --apply-pilot
```