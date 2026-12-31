# Propuesta de conciliación LAB-005 / LAB-006 (sin DML)

**Estado:** PROPUESTA — evidencia de campo **2026-12-30** confirma **dos PCs**; recomendación **Opción B**.  
**Preservación:** 1363 filas `ont_runs` con `station = LAB-005` — **intocables**.

## Evidencia de campo (G2 — cerrada)

| Señal | PC → **LAB-005** | PC → **LAB-006** |
|--------|------------------|------------------|
| `machine-id` | `ff0dcd51…f68d8` | `15067ee6…ef1e` |
| Huella (validada SHA256) | `86eee551…bd9f` ✓ | `938c363e…3b7b` ✓ |
| HP SKU | **P4K10UT#ABA** | **V8W00UP#ABA** |
| Kernel | 7.0.0-**56** | 7.0.0-**48** |
| Hostname (clon) | `lab-005-HP-EliteDesk-800-G2-SFF` | **igual** |
| `station_identity` | LAB-005 | LAB-006 |
| TOOL | — | TOOL-002 |
| Fleet agent | coherente con LAB-005 / huella 86ee… | coherente con LAB-006 / huella 938c… |

**Dictamen G2:** **no** es la misma PC con doble LAB-ID. Son **dos EliteDesk 800 G2 SFF** con imagen/hostname clonado. Opciones A y C (zombie / fusión a una PC) **descartadas** salvo error de inventario físico.

**Nota seguridad:** si `agent_token` se compartió por canal informal, valorar rotación (`revoked_at` + re-enroll) en ventana HQ; no repetir tokens en tickets.

## Clasificación del conflicto

| Código | Severidad | Evidencia |
|--------|-----------|-----------|
| `hostname_clone_different_fingerprint` | **Crítico** | Mismo hostname `lab-005-HP-EliteDesk-800-G2-SFF`; fingerprints `86eee551…` vs `938c363e…` |
| `split_station_tool_history` | **Operativo** | LAB-005 = banca con historia (1363 runs); LAB-006 = segunda banca con TOOL-002 (correcto por PC) |
| `dual_fleet_agent_online` | **Esperado** | Dos PCs legítimas → dos agentes (ya no es “zombie”) |
| `management_mac_telemetry_gap` | Medio | MAC vacía en Fleet; existe `48:0f:cf:5f:c6:1c` en `lab_tools` para TOOL-002 |
| `fleet_agent_active_false_positive` | Medio | Diag previo miraba `service` oneshot, no timer (corregido en 1.3.9) |

**Causa raíz:** segunda PC con hostname clonado; Supabase asignó LAB-006 correctamente por `machine-id` distinto.

## Canon recomendado (G3)

| Entidad | LAB-005 (SKU P4K10UT) | LAB-006 (SKU V8W00UP) |
|---------|------------------------|------------------------|
| `station_code` | LAB-005 | LAB-006 |
| Historia cert | 1363 `ont_runs` | corridas nuevas en 006 |
| TOOL | registrar si aplica en esta PC | **TOOL-002** |
| OTA 1.3.9 | protegida (estabilidad) | piloto primero |

## Recomendación HQ — **Opción B** (sin DML obligatorio)

1. Renombrar hostname en **PC LAB-006** → `lab-006-HP-EliteDesk-800-G2-SFF`.  
2. **No** fusionar LAB-ID ni mover TOOL-002 a LAB-005.  
3. Mantener ambos agentes Fleet; opcional rotar token si hubo exposición.  
4. LAB-006: OTA 1.3.9 remoto; LAB-005: estabilidad antes de OTA.

**Descartado:** Opción A (una PC). Opción C (revocar 006).

## Evidencia remota complementaria (post-1.3.9)

DMI UUID y `management_mac` vía `identity_inspect` en Fleet (G4).

## Auditoría post-conciliación

- Insert en `fleet_admin_audit` por cada acción.  
- Dictamen `LAB_IDENTITY_GOVERNANCE_005_006.md` → cerrado con firmante HQ.