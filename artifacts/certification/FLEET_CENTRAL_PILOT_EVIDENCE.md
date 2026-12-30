# Evidencia piloto TC-LAB Fleet Central

Completar en campo. Sin este archivo firmado → **NO** emitir `TC_NET_CERT_CENTRAL_FLEET_MANAGEMENT_PASS`.

## Entregables

| Campo | Valor |
|-------|--------|
| URL dashboard Vercel | https://fleet-central-seven.vercel.app |
| Release GitHub | https://github.com/UrbanoTCW24/tc-net-cert/releases/tag/v1.3.7 |
| SHA-256 wheel público | `149311575e813a9f6af86e6085cea2811bb82e865c4f0becf9df9bb7320de0e4` |
| Manifiesto piloto URL | `…/release/1.3.3/release/fleet-manifest.pilot.json` |

## LAB-002

| Check | OK | Notas |
|-------|----|-------|
| Enrolado sin cambiar LAB-ID | | |
| TOOL-ID conservado | | |
| Heartbeat ≤ 2 min (3 muestras) | | |
| diagnostics remoto | | |
| lan_autoconfig 8 LAN (si 8 NICs) | | |
| OTA dashboard → versión objetivo | | |
| `ont_runs` sin duplicados / histórico intacto | | |
| Rollback o OTA fallida recuperada | | |

## LAB-005

(misma tabla)

## Comandos de verificación

```sql
select station_code, app_version, last_seen_at from lab_stations where station_code in ('LAB-002','LAB-005');
select station_code, installed_version, last_heartbeat_at, online from fleet_station_agents;
select station_code, kind, status, created_at from fleet_commands order by created_at desc limit 20;
```

```bash
# En estación
systemctl list-timers tc-net-cert-fleet-agent.timer
cat /var/lib/tc-net-cert/fleet_agent.json | head -8
```