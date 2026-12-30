# FLEET-CENTRAL-001 — respaldo previo

**Proyecto:** `gpvocfptmsskgfpacadl` (TC-ERP compartido)  
**Fecha:** 2026-12-30

## Conteos pre-migración

| Tabla | Filas |
|-------|------:|
| `lab_stations` | 1 |
| `lab_tools` | 2 |
| `ont_runs` (últimos 365 días) | 6621 |

## Acción HQ requerida

Confirmar en Supabase Dashboard que existe backup/snapshot **posterior** a esta fecha antes de operaciones masivas OTA.

## Migración aplicada

- Nombre: `fleet_central_001_tc_lab`
- Tablas: `fleet_station_agents`, `fleet_commands`, `fleet_admin_audit`
- **Sin** DROP ni cambios a `ont_runs` / `lab_tools` históricos.