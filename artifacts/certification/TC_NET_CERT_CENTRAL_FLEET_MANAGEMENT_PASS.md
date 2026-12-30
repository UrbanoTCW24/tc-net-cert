# Dictamen — `TC_NET_CERT_CENTRAL_FLEET_MANAGEMENT_PASS`

**Fecha:** 2026-12-30

## Implementación

| Requisito | Estado |
|-----------|--------|
| Dashboard Vercel | **SÍ** — `fleet-central/` |
| Supabase (cola, agentes, auditoría) | **SQL listo** — `docs/supabase/fleet_central.sql` (**pendiente GO prod**) |
| GitHub Releases / manifiesto SHA | **SÍ** — `manifest_verify.py` + `lib/manifest.ts` |
| Agente ampliado | **SÍ** — `central_poll.py`, timer 2 min, wheel **1.3.7** |
| HTTPS saliente | **SÍ** — sin puertos entrantes |
| Auth revocable por estación | **SÍ** — `token_hash` + `revoked_at` |
| Cola idempotente | **SÍ** — `(station_code, idempotency_key)` |
| OTA masiva/individual | **SÍ** — API admin + dashboard |
| LAN 4/8 autoconfig | **SÍ** — kind `lan_autoconfig` |
| Sin OTA con prueba activa | **SÍ** — `idle_guard.py` |
| Rollback OTA | **SÍ** — `apply-update.sh` |
| Historial admin | **SÍ** — `fleet_admin_audit` |
| TC-ERP / histórico ont_runs | **Sin cambios** |

## Aceptación operativa

| Criterio | Estado |
|----------|--------|
| 2 estaciones físicas actualizadas solo desde dashboard | **Pendiente** (SQL + Vercel + `fleet_central_url` en sitio) |
| Sin SSH post-enrolamiento | **Pendiente** evidencia |

## Veredicto

| | |
|--|--|
| **Plataforma lista para despliegue** | **SÍ** |
| **`TC_NET_CERT_CENTRAL_FLEET_MANAGEMENT_PASS` (operativo)** | **NO** hasta GO `FLEET-CENTRAL-001`, deploy Vercel y PASS LAB-002 + LAB-005 |

**Reemplazo de `fleet-bootstrap.ps1`:** opcional; el camino canónico pasa a ser dashboard + agente timer.