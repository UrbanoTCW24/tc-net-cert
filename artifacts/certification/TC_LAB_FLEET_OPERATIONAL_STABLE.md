# Dictamen — `TC_LAB_FLEET_OPERATIONAL_STABLE`

**Alcance:** Agente Fleet estable (install / run / recover). Sin UIX, LAN ni releases nuevos hasta PASS.

## Arquitectura (2026-12-30)

| Capa | Cuándo | Scripts |
|------|--------|---------|
| **Install/update** | enroll, `apply-update` | `ensure-fleet-systemd` con `TC_FLEET_SYSTEMD_INSTALL=1` |
| **Run** | timer ~2 min | `python3 -m tc_net_cert.fleet.central_poll` — **sin** ensure/curl/timer restart |
| **Recover** | una vez por incidente | `fleet-comm-unblock.sh` |

## Recuperación LAB-005 (única intervención local autorizada)

```bash
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/fleet-comm-unblock.sh" | sudo bash
```

Verificar: `ExecStart=...python3 -m tc_net_cert.fleet.central_poll`, `installed 1.3.8`, timer `active`.

## Pruebas A–H

| ID | Criterio | Evidencia | Estado |
|----|----------|-----------|--------|
| A | `installed_version` **1.3.8** en HB HQ | `GET /api/admin/stations` | Pendiente |
| B | Unit canónico, journal limpio | `systemctl cat`, `journalctl` | Pendiente post-unblock |
| C | Recover sin reinstalar certificador | unblock OK | Pendiente |
| D | 30 min HB automáticos | timestamps HQ | Pendiente |
| E | Reboot autorizado | — | Pendiente |
| F | Reconexión sin SSH post-reboot | HQ ONLINE | Pendiente |
| G | `diagnostics` remoto encolado | Fleet Central | Pendiente |
| H | `diagnostics` **completed** + JSON versión | `fleet_commands` | Pendiente |

**OTA 65544080:** completed — no encolar OTA duplicadas en LAB-005.

## Veredicto

| | |
|--|--|
| **`TC_LAB_FLEET_OPERATIONAL_STABLE`** | **PENDIENTE** — ejecutar unblock LAB-005 + evidencia D, F, H |