# TC-LAB — Gobernanza centralizada de estaciones

Canal único: **Fleet Central** + **Fleet Agent** + tabla `fleet_commands`. Sin agente paralelo ni shell remoto arbitrario.

## Fase 1 — Conciliación de identidad (en curso)

### Comando remoto `identity_inspect` (solo lectura)

| Campo | Origen |
|-------|--------|
| `install_fingerprint` | SHA256(`machine-id`) |
| LAB-ID | `station_identity.json`, `config.yaml`, `fleet_agent.json` |
| TOOL-ID | `tool_identity.json` / agent state |
| Hostname | OS |
| DMI UUID / serial | `/sys/class/dmi/id/*` (sin credenciales) |
| MAC gestión | config + detección |
| Versión / LAN | inventario puertos |
| Conflictos locales | `identity_conflicts[]` |

**No** se transmiten: tokens, `supabase.env` completo, contraseñas, claves API.

`diagnostics` incluye el mismo bloque cuando el módulo está instalado en el venv.

### HQ

- Dashboard: botón **ID** por estación, o **Conciliar 005+006** (encola + comparación).
- API: `POST /api/admin/identity/compare` `{ "station_codes": ["LAB-005","LAB-006"], "enqueue": true|false }`.

### Despliegue en estación (sin semver OTA)

Una vez por PC hasta merge a wheel:

```bash
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/fleet-comm-unblock.sh" | sudo bash
```

Sincroniza `identity_inspect.py`, `command_executor.py` y `fleet-post-check.sh` desde la rama piloto.

## Modelo de identidad (G3)

| Identificador | Rol | Mutable por estación |
|---------------|-----|----------------------|
| `station_code` (LAB-NNN) | Clave certificaciones / `ont_runs` | **No** sin HQ |
| `install_fingerprint` | Ancla física (`machine-id`) | Solo conciliación |
| `hostname` | Telemetría | Sí (OS) |
| `agent_token_id` | Agente Fleet (hash) | Rotación enroll |
| `tool_number` | Herramienta certificadora | Registro Supabase |

Nunca crear LAB-ID operativo nuevo si `identity_conflicts` incluye `lab_id_mismatch` (agente 1.3.9 bloquea OTA/LAN).

## Fase 2 — Gobernanza autorizada (planificado)

- Tabla `fleet_identity_reconciliation` (propuesta): propuesta, vista previa, aprobador, estado, rollback.
- Acciones **solo admin**: enlazar fingerprint nuevo → LAB-ID existente, revocar agente obsoleto, reasignar TOOL con auditoría.
- **Prohibido**: borrar o reescribir `ont_runs.station`, auto-reasignar LAB/TOOL sin aprobación.

Plantilla SQL lectura: `docs/supabase/lab_stations_reconcile.sql`.

## Fase 3 — Administración centralizada (planificado)

Comandos versionados adicionales (lista blanca):

| `kind` | Propósito |
|--------|-----------|
| `config_desired_patch` | Objetivo HQ (JSON merge acotado) |
| `profiles_sync` | Reglas Supabase |
| `ota_update` | Ya existente — canal principal |

Modelo: **config aplicada** vs **config objetivo** por estación; aplicación diferida si certificación activa (`idle_guard`) o identidad en conflicto.

## Criterio final

Operación habitual sin SSH: enrolamiento una vez, recuperación `fleet-comm-unblock` excepcional, resto desde Fleet Central.

**Freeze:** sin nuevo tag semver hasta cierre de gobernanza (`LAB_IDENTITY_GOVERNANCE_005_006.md` + estabilidad Fleet PASS).