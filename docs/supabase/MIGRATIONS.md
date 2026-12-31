# Historial de cambios SQL (tc-net-cert ↔ Supabase TC-ERP)

Los scripts en `docs/supabase/` no se aplican solos al publicar el wheel. Cada entrada requiere **GO HQ**, respaldo y ventana acordada.

| ID | Script | Estado | Notas |
|----|--------|--------|-------|
| LAB-TOOLS-001 | `lab_tools.sql` | **Aplicado (prod)** | `lab_tools`, `register_or_update_tool` |
| ONT-RUNS-UPSERT-001 | `ont_runs_run_id_unique.sql` | Verificar prod | Índice parcial `LAB-NNN-NNNN` para upsert panel |
| LAB-STATIONS-001 | `lab_stations.sql` | **Aplicado (prod 2026-12-30)** | Release **1.3.3** — `lab_stations`, `register_lab_station`, RLS |
| LAB-005-CLOSURE | `LAB-005-operational-closure.sql` | **Aplicado (prod 2026-12-30)** | Secuencia ≥5; `TOOL-002` → `LAB-005` (MAC `…5f:c6:1c`) |
| LAB-STATIONS-RECONCILE | `lab_stations_reconcile.sql` | Solo lectura pre-GO | Cruce `lab_tools` / `ont_runs`; **no** reservar códigos sin fingerprint real |
| LAB-CERT-RUNS-DOC | `lab_certification_runs.sql` | Solo proyectos con contrato tc-net-cert | No usar en tabla homónima ERP |
| FLEET-CENTRAL-001 | `fleet_central.sql` | **Aplicado (prod 2026-12-30)** | Migración `fleet_central_001_tc_lab`; ver `FLEET_CENTRAL_001_BACKUP_2026-12-30.md` |
| FLEET-COMMANDS-KINDS-1.3.9 | `fleet_commands_kinds_1_3_9.sql` | **Aplicado (prod 2026-12-31)** | `identity_inspect`, `fleet_sync_modules` en cola |

## LAB-STATIONS-001 (1.3.3) — procedimiento gobernado

**Precondiciones**

- Respaldo Supabase confirmado (snapshot / PITR).
- Rol con DDL en proyecto compartido TC-ERP.
- Wheel **1.3.3** en piloto con `TC_NET_CERT_STATION_GOVERNANCE_PASS` pendiente de este SQL.

**Aplicación**

1. SQL Editor → ejecutar **íntegro** `docs/supabase/lab_stations.sql`.
2. Verificar:

```sql
select routine_name, routine_schema
from information_schema.routines
where routine_name = 'register_lab_station';

select relname, relrowsecurity from pg_class where relname = 'lab_stations';
```

3. Prueba idempotente (estación piloto ya registrada vía fallback): segundo arranque panel debe devolver el mismo `station_code`.

**Rollback**

- No eliminar filas de estaciones en uso.
- Revocar `execute` / deshabilitar RPC solo con plan de contingencia documentado.
- El panel conserva `station_identity.json` local si la nube no está disponible.

**Registro post-apply**

- Actualizar esta tabla: estado → **Aplicado (prod)** + fecha + operador.
- Adjuntar evidencia en `artifacts/certification/`.