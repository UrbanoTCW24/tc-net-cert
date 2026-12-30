# Dictamen — `TC_LAB_FLEET_OPERATIONAL_STABLE`

**Fecha:** 2026-12-30  
**Alcance:** Estabilización operativa Fleet Central (sin reconstruir certificador ni TC-ERP).

## Cambios desplegables (scripts + Vercel)

| Área | Entrega |
|------|---------|
| P0 Agente | `ensure-fleet-systemd.sh`, `fleet-central-poll.sh`, `recover-fleet-agent.sh` — units no sobrescritas por wheel/provision legacy |
| P1 Cola | Lease atómico (1 cmd/poll), expiración stale, OTA skip si ya en objetivo, dedup al encolar, **POST /api/admin/commands/cancel** |
| P2 UI | Dashboard: auto-refresh 30s, cola, auditoría, cancelar cola, estilo TechCorp |

## Recuperación LAB-005 (una vez, autorizado cancelar cola)

**HQ — cancelar 8 órdenes pendientes** (dashboard → Cancelar cola, o API admin):

```http
POST /api/admin/commands/cancel
{ "station_codes": ["LAB-005"], "reason": "P0 recuperación agente" }
```

**Estación — restaurar timer** (único acceso físico si agente caído):

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/recover-fleet-agent.sh | sudo bash
```

## Criterios de aceptación

| Criterio | Estado |
|----------|--------|
| Heartbeat automático 30 min LAB-005 | **Pendiente evidencia** post-deploy + recover |
| Diag desde Vercel sin SSH | **Pendiente** tras cola limpia |
| Sin comandos duplicados activos | **Implementado** backend; validar tras cancel |
| Dashboard refleja cola/errores | **Implementado** UI |
| LAB-002 | **Después** de PASS LAB-005 |

## Veredicto

| | |
|--|--|
| **`TC_LAB_FLEET_OPERATIONAL_STABLE`** | **PENDIENTE** — desplegar Vercel + `recover-fleet-agent` LAB-005 + evidencia 30 min heartbeat + 1 diag remoto |