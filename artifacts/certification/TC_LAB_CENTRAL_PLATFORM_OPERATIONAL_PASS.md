# Dictamen — `TC_LAB_CENTRAL_PLATFORM_OPERATIONAL_PASS`

**Fecha:** 2026-12-30  
**URL:** https://fleet-central-seven.vercel.app  
**Vercel:** synergycores/fleet-central (Production env **5 variables**)

## Autenticación / plataforma

| Prueba | Resultado |
|--------|-----------|
| Playwright — dashboard carga | **PASS** |
| API sin clave → 401 | **PASS** |
| API con `FLEET_ADMIN_API_KEY` (vault local) → inventario 200 | **PASS** |
| Dashboard “Actualizar inventario” con clave | **PASS** |

**Claves:** almacenadas solo en `fleet-central/.secrets/CREDENTIALS-VAULT.local` (excluido de Git). **No** reproducir en chat ni GitHub.

## Inventario Supabase (lectura)

| Fuente | Estado |
|--------|--------|
| `lab_tools` | TOOL-001 → LAB-002 (1.3.0); TOOL-002 → LAB-005 (1.3.3) |
| `lab_stations` | Ver consulta HQ (registro nube) |
| `fleet_station_agents` | **0** (pendiente enrolamiento en estaciones) |
| `fleet_commands` | **0** |
| `fleet_admin_audit` | **0** |

## Comunicación estaciones

| Estación | Agente central | Heartbeat |
|----------|----------------|-----------|
| LAB-002 | No enrolado | — |
| LAB-005 | No enrolado | — |

## Veredicto

| Dictamen | Estado |
|----------|--------|
| **`TC_LAB_CENTRAL_PLATFORM_OPERATIONAL_PASS`** | **SÍ** (plataforma web + API + Vercel env) |
| **`TC_NET_CERT_CENTRAL_FLEET_MANAGEMENT_PASS`** | **Reservado** — requiere OTA/diag remoto en 2 estaciones físicas |

## Enrolamiento único (existentes)

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/enroll-fleet-central.sh | \
  sudo bash -s -- https://fleet-central-seven.vercel.app
```