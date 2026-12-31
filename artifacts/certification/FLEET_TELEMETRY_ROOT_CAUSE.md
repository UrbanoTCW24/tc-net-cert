# Fleet telemetry — causa raíz y corrección (sin release semver)

**Fecha:** 2026-12-31  
**LAB-006:** 1.3.9 confirmada en panel (`/api/system/update/check`).

## Síntomas

- Fleet Central mostraba `installed_version` 1.3.8 u vacía tras OTA 1.3.9 exitoso.
- `management_mac` / `tool_number` borrados en heartbeats intermitentes.
- Badge **ONLINE** aunque el reporte venía vacío o incompleto.

## Causas

1. **`heartbeat` / `enroll` en Vercel** hacían `UPDATE` con `String(report.campo || "")` → cadenas vacías **pisaban** inventario válido.
2. **`central_poll._post_check()`** devolvía `{}` si `fleet-post-check.sh` fallaba (exit ≠ 0) o sin línea JSON → heartbeat sin `app_version`.
3. **Fallback tras registro** usaba `ota_offer_version` (manifiesto remoto) en lugar de `__version__` instalado.
4. **`fleet-post-check.sh` + `set -euo pipefail`**: cualquier excepción Python abortaba el script sin JSON (en algunos entornos CRLF en scripts auxiliares generaba error `pipefail` en post-OTA).

## Corrección (rama `release/1.3.3`, sin tag nuevo)

| Capa | Cambio |
|------|--------|
| Agente | `heartbeat_report.build_heartbeat_report()` — baseline desde `__version__` + cachés LAB/TOOL; merge sin vacíos |
| Shell | `fleet-post-check.sh` → `python -m tc_net_cert.fleet.heartbeat_report` |
| Poll | Usa módulo directamente; fallback con `__version__` |
| Fleet Central | `mergeAgentTelemetry` — no sobrescribir con vacío |
| UI | `connection_status`: ONLINE / TELEMETRIA_INCOMPLETA / OFFLINE |

Despliegue estación: `fleet_sync_modules` (raw GitHub), **no** OTA repetido.

## LAB-005 manifiesto

Verificar `release_manifest_url` en `identity_inspect` / `last_report` → debe apuntar a `fleet-manifest.pilot.json` en `release/1.3.3`; coherente con piloto 1.3.8 hasta OTA autorizada.