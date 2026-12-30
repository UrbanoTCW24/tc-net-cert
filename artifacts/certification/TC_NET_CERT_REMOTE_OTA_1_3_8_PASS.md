# Dictamen — `TC_NET_CERT_REMOTE_OTA_1_3_8_PASS`

**Objetivo:** OTA **1.3.7 → 1.3.8** solo desde Fleet Central (LAB-005 piloto).

## Pre-requisitos HQ (antes del OTA remoto)

| Paso | Acción |
|------|--------|
| 1 | `recover-fleet-agent.sh` + `sync-engine-overlay.sh` en LAB-005 **una vez** (recuperar comunicación) |
| 2 | Dashboard → **Cancelar cola** LAB-005 (órdenes obsoletas) |
| 3 | Publicar **GitHub Release v1.3.8** (tag `v1.3.8`, manifiesto piloto actualizado por CI) |
| 4 | Verificar estación **sin certificación activa** |

## Procedimiento OTA (solo Fleet Central, sin SSH durante prueba)

1. Inventario: LAB-005 = **1.3.7**, online.
2. Encolar **una** OTA → LAB-005 únicamente (no masiva).
3. Esperar `fleet_commands.status` = **completed**.
4. Observar **30 min**: heartbeats automáticos, sin comandos manuales en la estación.

## Evidencia a registrar

| Campo | Valor |
|-------|--------|
| `installed_version` antes | 1.3.7 |
| `installed_version` después | 1.3.8 |
| Command OTA id | |
| SHA-256 wheel público | (manifest `release/fleet-manifest.pilot.json`) |
| Web panel HTTP 8080 | OK |
| LAB-ID / TOOL / cert historial | sin cambios indebidos |
| LAN stats heartbeat | `lan_usable` / `port_count` |

```sql
select station_code, installed_version, target_version, last_heartbeat_at, online
from fleet_station_agents where station_code = 'LAB-005';
select id, kind, status, result, error_message, updated_at
from fleet_commands where station_code = 'LAB-005' order by created_at desc limit 5;
```

## Veredicto

| | |
|--|--|
| **`TC_NET_CERT_REMOTE_OTA_1_3_8_PASS`** | **PENDIENTE** — emitir solo tras OTA real 1.3.7→1.3.8 desde Vercel + 30 min observación |