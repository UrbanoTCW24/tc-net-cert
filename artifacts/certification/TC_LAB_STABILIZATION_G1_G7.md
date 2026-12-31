# TC-LAB — Estabilización y gobernanza G1–G7

**Dictamen operativo:** ABIERTO — no producción masiva hasta `TC_LAB_FLEET_OPERATIONAL_STABLE` **PASS**.

## G1 — Distribución remota

| Ítem | Estado |
|------|--------|
| Release mantenimiento **1.3.9** preparado | Wheel + manifiesto en repo (`OTA_v1.3.9_PUBLISH.md`) |
| `identity_inspect` en wheel | Sí |
| Fleet Central ID / Conciliar | Código listo; pendiente **deploy Vercel** |
| OTA piloto **LAB-006** primero | Pendiente tag GitHub + encolar OTA |
| LAB-005 protegida | `FLEET_OTA_PROTECTED_STATIONS=LAB-005` (force solo admin explícito) |
| Sin OTA en corrida activa | `idle_guard` + defer en cola |

## G2 — Identidad

| Ítem | Estado |
|------|--------|
| Evidencia remota 005+006 con DMI/huella | **Campo OK** — dos PCs; huellas ✓ (`LAB_IDENTITY_RECONCILIATION_PROPOSAL.md`) |
| Propuesta conciliación **sin DML** | `LAB_IDENTITY_RECONCILIATION_PROPOSAL.md` |
| API compare | `POST /api/admin/identity/compare` |

## G3 — Gobernanza

| Concepto | Implementación actual |
|----------|------------------------|
| `registry_station_id` / LAB-ID cert | `ont_runs.station` inmutable |
| Huella / hostname / agent | `identity_inspect` + `lab_stations.install_fingerprint` |
| `agent_token_id` | SHA256 truncado (no token) |
| Recuperación remota | `fleet_sync_modules` (raw sync, sin poll) |
| Sin auto LAB-ID nuevo en conflicto | RPC existente + bloqueo si `lab_id_mismatch` |

Fase 2 SQL preview/aprobación: ver `docs/CENTRALIZED-STATION-GOVERNANCE.md`.

## G4 — Telemetría

| Ítem | 1.3.9 |
|------|-------|
| MAC administración | `ensure_management_mac` antes de heartbeat |
| Agente operativo | Timer + `fleet-poll.log` mtime |
| Campos HB | `fleet_agent_operational`, `fleet_poll_log_last_at` |

## G5 — Seguridad

- OTA / `fleet_sync_modules` / LAN: idle + identidad conocida.  
- Idempotencia cola: existente (`idempotency_key`).  
- Auditoría: `fleet_admin_audit`.  
- Sin tokens en `result` JSON.

## G6 — Preservación

- **1363** certificaciones LAB-005 — sin DML propuesto en wheel ni API.  
- Conciliación solo tras aprobación en `LAB_IDENTITY_RECONCILIATION_PROPOSAL.md`.

## G7 — Aceptación (pendiente evidencia)

| Prueba | Criterio |
|--------|----------|
| OTA remoto sin consola | LAB-006 → 1.3.9 completed |
| Identity remoto | `identity_inspect` completed ×2 + compare sin críticos falsos |
| LAN 4/8 | diag `lan_usable` ≥ 4 u 8 según banco |
| Estabilidad Fleet | `TC_LAB_FLEET_OPERATIONAL_STABLE.md` PASS |

## Siguiente acción HQ

1. Publicar **v1.3.9** en GitHub.  
2. Deploy Fleet Central.  
3. OTA **LAB-006** → identity compare → elegir opción A/B/C en propuesta.  
4. LAB-005: estabilidad D/E/F sin OTA 1.3.9 hasta autorización.