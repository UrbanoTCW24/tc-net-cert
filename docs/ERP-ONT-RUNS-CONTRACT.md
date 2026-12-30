# Contrato real: `ont_runs` vs `lab_certification_runs` (proyecto gpvocfptmsskgfpacadl)

Documentación de integración **sin modificar TC-ERP**. Estado objetivo tc-net-cert **v1.3.3** (ERP PDF desde `ont_runs.report_json`).

## Resumen ejecutivo

| Destino | Rol para tc-net-cert | Escritura v1.3.2 |
|---------|----------------------|------------------|
| **`public.ont_runs`** | **Canónico** para resultados ONT + PDF ERP | **Sí** — upsert `run_id` = `validation_number` (`LAB-002-NNNN`), `report_json` completo, `kind`, `measurement_key=latest` |
| **`public.lab_certification_runs`** | Tabla **homónima ERP** (esquema distinto) | **No** — omitida si no existe columna `validation_number` |
| Integración ERP histórica | Jobs Bull / `lab_synced_at` | **Fuera del wheel**; no confundir con sync del panel |

## `ont_runs` (tc-net-cert)

- **Clave de upsert:** `run_id` con formato `LAB-NNN-NNNN` + índice parcial `ont_runs_run_id_lab_validation_uidx`.
- **SQL:** `ON CONFLICT (run_id) WHERE (run_id ~ '^LAB-[0-9]{3}-[0-9]{4}$')` — debe coincidir con el índice.
- **PK física:** `(run_id, measurement_key)` con default `measurement_key = 'latest'`.
- **Campos relevantes:** `report_json` (fuente PDF TC-ERP), `kind` (`ont`/`emta`), `local_run_id` (`TC-NNNN`), `measurement_key` (`latest`), `station`, `serial`, `verdict`, `tool_number`, `tool_version`, `throughput`, óptica/Wi‑Fi.
- **Anti-stub:** el upsert v1.3.3 no reemplaza un `report_json` con `certificate_sheet` por un payload vacío.
- **Orden local:** `TC-NNNN` en disco; nube usa `LAB-002-NNNN` derivado de `station` + `TC-NNNN`.

## `lab_certification_runs` (ERP)

Esquema ERP observado (sin `validation_number`):

- `site_id`, `service_order`, `input_serial`, `status`, `telemetry_json`, `lab_synced_at`, …
- Última actividad ERP típica: órdenes `TC-GT-*`, no filas `LAB-002-*` del panel actual.

Contrato tc-net-cert **documentado en repo** (`docs/supabase/lab_certification_runs.sql`) **no está desplegado** en la tabla homónima del proyecto compartido. Por diseño v1.3.2:

1. Se consulta `information_schema` por columna `validation_number`.
2. Si no existe → **solo** `ont_runs`; `lab_cert_skipped: true` en `report.json` → `cloud_sync`.
3. UI historial: etiqueta **`ont_runs`**, no **ERP**, cuando el insert unificado se omitió.

## Correlación con TC-ERP (lectura)

| Concepto panel | `ont_runs` | ERP `lab_certification_runs` |
|----------------|------------|-------------------------------|
| Orden local | — | — |
| `run_id` local `TC-NNNN` | En JSON / metadatos | — |
| Identificador global | `run_id` = `LAB-002-NNNN` | — |
| Serial | `serial` | `input_serial` / `extracted_serial` (otro pipeline) |
| Veredicto | `verdict` | `status` (otro pipeline) |
| Correlación | Serial + estación + timestamp | `service_order` / jobs externos |

**Pendiente de integración ERP:** consumidor ERP debe leer **`ont_runs`** (o un bridge aprobado por ownership), no asumir que el panel escribe la tabla ERP homónima.

## Escritor paralelo `LAB-02`

Filas con `station = 'LAB-02'` y `run_id = 'TC-*'` **sin** `TOOL-001` son un **bridge legacy** distinto de tc-net-cert aprovisionado (`LAB-002`, `LAB-002-NNNN`). Diagnóstico: `docs/LEGACY-LAB-02-DIAGNOSTICS.md`.

## Estaciones (`lab_stations`)

- Prod TC-ERP hoy: **`lab_tools`** sí; **`lab_stations`** no hasta ejecutar `docs/supabase/lab_stations.sql` (autorización HQ).
- Panel: `register_lab_station` por fingerprint; caché `/var/lib/tc-net-cert/station_identity.json`.
- **LAB-02** (legacy bridge) ≠ **LAB-002** (tc-net-cert aprovisionado).

## Qué no hace el wheel

- No crea tablas ERP salvo scripts SQL ejecutados manualmente en Supabase.
- No toca migraciones 322–324.
- No activa OTA en `release/fleet-manifest.json` de `main`.