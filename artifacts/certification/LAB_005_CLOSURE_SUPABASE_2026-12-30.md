# LAB-005 cierre Supabase — evidencia 2026-12-30

**Proyecto:** `gpvocfptmsskgfpacadl`  
**Operador:** cierre operativo con GO (post-auditoría usuario).

## Conciliación física

| Campo | Valor |
|-------|--------|
| Estación objetivo | `LAB-005` |
| Herramienta | `TOOL-002` |
| MAC gestión | `48:0f:cf:5f:c6:1c` (sufijo `5F:C6:1C`) |

## Cambios aplicados

1. **Migración `lab_stations_001_tc_net_cert`** — script `docs/supabase/lab_stations.sql`.
2. **DML cierre** — `docs/supabase/LAB-005-operational-closure.sql`:
   - `lab_station_number_seq` → `last_value = 5` (reserva histórica LAB-005).
   - `lab_tools`: `TOOL-002.station_id` `LAB-02` → **`LAB-005`** (filtro MAC).

## Sin cambios (requisito)

- `TOOL-001` / `LAB-002` intactos.
- `ont_runs` históricos con `station = LAB-02` no modificados.

## Pendiente en sitio (LAB-005)

- `config.yaml` → `station: "LAB-005"`
- `provision_station` + `get_or_register_tool_identity`
- `systemctl restart tc-net-cert-web`
- Cert ONT + EMTA → validar `report_json` + PDF TC-ERP
- Tras PASS: release definitivo GitHub + fleet manifest producción

Runbook: `docs/LAB-005-OPERATIONAL-RUNBOOK.md`