# Dictamen — `TC_NET_CERT_REMOTE_OTA_1_3_8_PASS`

**Objetivo:** OTA **1.3.7 → 1.3.8** solo desde Fleet Central (LAB-005 piloto).

## Evidencia OTA (HQ + estación)

| Campo | Valor |
|-------|--------|
| Estación | `LAB-005` |
| `installed_version` antes (heartbeat) | **1.3.7** (`2026-12-30T23:04:15Z`, `target_version` **1.3.8**) |
| Comando OTA (Fleet Central) | `65544080-1cbd-4b1c-a5a9-51c4ff493122` |
| Estado comando | **completed** (`2026-12-30T23:04:27Z`) |
| Wheel / SHA-256 público | `tc_net_cert-1.3.8-py3-none-any.whl` / `9c84507bf0de4cf951b440c0a429c2a4bc5d16b8d7358bc131b6e0c36bb16f9f` |
| Resultado `apply-update` | `exit_code: 0`, log: *"Versión instalada: 1.3.8 (antes 1.3.7)"*, SHA verificado, web reiniciado |
| Encolado | Solo LAB-005; manifiesto release asset v1.3.8 (HQ) |
| Cola previa | 11 órdenes obsoletas canceladas |

**Poll remoto:** comando tomado en lease vía Fleet Central poll; ejecución `ota_update` **ok** (estación en 1.3.7, cola HQ).

## Pendiente para cierre completo

| Requisito | Estado |
|-----------|--------|
| Heartbeat con `installed_version` **1.3.8** | Pendiente — timer aún no reportó post-OTA (último HB sigue en 1.3.7 @ 23:04:15Z) |
| 30 min observación automática (sin SSH) | Inicia cuando el timer envíe HB ≥1.3.8 |
| LAN / `management_mac` en telemetría | Pendiente post-1.3.8 + `fleet-post-check` |
| Panel `:8080` | Inferido por `apply-update` (restart web); confirmar en HB |

**Recuperación timer (una vez, post-OTA):** el journal mostró unit legado (`techcorp-lab-root … registration`) antes del OTA; el apply-update re-sincronizó units. Si no hay HB nuevos en ~2 min:

```bash
sudo systemctl daemon-reload
sudo systemctl restart tc-net-cert-fleet-agent.timer
```

No ejecutar más `fleet-central-poll.sh` manual durante la ventana de observación.

## SQL de auditoría

```sql
select station_code, installed_version, target_version, last_heartbeat_at, online, port_count, management_mac
from fleet_station_agents where station_code = 'LAB-005';

select id, kind, status, result->>'version' as result_version, updated_at
from fleet_commands where id = '65544080-1cbd-4b1c-a5a9-51c4ff493122';
```

## Veredicto

| | |
|--|--|
| **`TC_NET_CERT_REMOTE_OTA_1_3_8_PASS`** | **PARCIAL / PENDIENTE** — OTA remoto **1.3.7→1.3.8** desde Fleet Central **demostrado** (comando completed + wheel 1.3.8). Emitir **PASS** definitivo tras HB automáticos con **1.3.8** y **30 min** sin intervención en estación. |