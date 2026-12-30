# Release 1.3.3 — ERP data contract & station governance

**Repo:** [UrbanoTCW24/tc-net-cert](https://github.com/UrbanoTCW24/tc-net-cert)  
**Base:** `main` @ 1.3.2  
**Dictámenes objetivo:** `TC_NET_CERT_ERP_DATA_CONTRACT_PASS`, `TC_NET_CERT_STATION_GOVERNANCE_PASS`, `TC_NET_CERT_RELEASE_1_3_3_PRODUCTION_READY`  
**Freeze:** `docs/FINAL-FREEZE-1.3.3.md` — alcance cerrado; sin features fuera de lista.

## Cambios funcionales

| Área | Comportamiento |
|------|----------------|
| `ont_runs` | `report_json` completo, `kind`, `local_run_id`, `measurement_key=latest` |
| Idempotencia | Upsert parcial `LAB-NNN-NNNN`; no pisa JSON rico con stub |
| Estaciones | `register_lab_station` + caché `station_identity.json` (sin cambiar numeración local TC-NNNN) |
| OTA flota | `release/fleet-manifest.json` en **main** permanece en **1.3.1** hasta cierre piloto |

## SQL productivo (requiere autorización HQ)

Ejecutar en Supabase compartido TC-ERP **solo tras aprobación**:

1. `docs/supabase/lab_stations.sql` (tabla + RPC + grants + RLS)
2. Índice existente `ont_runs_run_id_lab_validation_uidx` (`docs/supabase/ont_runs_run_id_unique.sql`) si aún falta

**Ya en prod:** `lab_tools`, `register_or_update_tool`.

## Matriz de certificación (10)

| # | Prueba | Criterio |
|---|--------|----------|
| 1 | PC nueva + install | Arranque panel OK |
| 2 | LAB + TOOL únicos | Códigos distintos en Supabase |
| 3 | Reinstall misma PC | Mismo `station_code` y `tool_number` |
| 4 | Upgrade 1.3.0 → 1.3.3 / 1.3.1 → 1.3.3 | Mismos IDs; corridas locales intactas |
| 5 | Corrida ONT | PASS/FAIL + sync |
| 6 | Corrida EMTA | `kind=emta` + sheet DOCSIS en JSON |
| 7 | Supabase | `report_json ? 'certificate_sheet'`, `octet_length` >> 400 |
| 8 | TC-ERP PDF | Informe completo desde `ont_runs` |
| 9 | Re-sync | Un solo `run_id` LAB-NNN-NNNN; sin duplicado peor |
| 10 | Red caída | Local OK; «Enviar no enviadas» recupera sin duplicar |

SQL lectura post-corrida:

```sql
select run_id, kind, serial, tool_number,
       (report_json ? 'certificate_sheet') as con_sheet,
       octet_length(report_json::text) as json_bytes
from public.ont_runs
where run_id = 'LAB-002-NNNN'
limit 1;
```

## Rollback

1. Reinstalar wheel **1.3.2** desde GitHub Releases.
2. No borrar `station_identity.json` ni `tool_identity.json`.
3. SQL `lab_stations` no tiene rollback automático — conservar backup pre-DDL.

## Publicación GitHub

Tras PASS piloto en una estación:

1. Tag `v1.3.3`, release con wheel + SHA-256 en notas.
2. Actualizar `release/fleet-manifest.json` (no antes).
3. Promover resto de estaciones.