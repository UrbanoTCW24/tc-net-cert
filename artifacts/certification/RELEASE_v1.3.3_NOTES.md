# tc-net-cert v1.3.3

## Resumen

- **ERP:** `ont_runs.report_json` completo + `kind` + anti-stub en upsert.
- **Estaciones:** SQL `lab_stations.sql` (pendiente GO prod) + registro panel.
- **OTA:** validación de nombre de wheel `tc_net_cert-{version}-py3-none-any.whl`.

## Artefacto

- Wheel: `tc_net_cert-1.3.3-py3-none-any.whl`
- URL: https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.3/tc_net_cert-1.3.3-py3-none-any.whl
- SHA-256: `ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9` (asset público 319031 bytes)
- Prerelease: https://github.com/UrbanoTCW24/tc-net-cert/releases/tag/v1.3.3

## Piloto

- Manifiesto: `release/fleet-manifest.pilot-1.3.3.json`
- Guía: `docs/PILOT-OTA-1.3.3.md`, `docs/RELEASE-1.3.3.md`
- SQL: `docs/supabase/MIGRATIONS.md` → LAB-STATIONS-001

## Dictámenes

| Dictamen | Estado |
|----------|--------|
| `TC_NET_CERT_ERP_DATA_CONTRACT_PASS` | Pendiente piloto físico |
| `TC_NET_CERT_STATION_GOVERNANCE_PASS` | Pendiente SQL GO + piloto |
| `TC_NET_CERT_OTA_UPDATE_PASS` | Pendiente piloto 1.3.1→1.3.3 |
| `TC_NET_CERT_RELEASE_1_3_3_PRODUCTION_READY` | Pendiente matriz completa |

## Promoción a flota (tras PASS)

1. Merge `release/1.3.3` → `main`
2. Publicar release (quitar draft)
3. `bash scripts/sync-fleet-manifest.sh`
4. Commit `fleet-manifest.json` en `main`