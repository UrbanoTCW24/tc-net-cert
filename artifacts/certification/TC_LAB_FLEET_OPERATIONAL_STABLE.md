# Dictamen — `TC_LAB_FLEET_OPERATIONAL_STABLE`

**Alcance:** Agente Fleet estable (install / run / recover). Freeze: [docs/FLEET-AGENT-STABILITY-FREEZE.md](../../docs/FLEET-AGENT-STABILITY-FREEZE.md).

**Código estabilidad:** `release/1.3.3` @ `2590649` (poll thin, `TC_FLEET_SYSTEMD_INSTALL`, post-OTA HB, retries red).

## Recuperación LAB-005 (una vez)

```bash
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/fleet-comm-unblock.sh" | sudo bash
```

## Pruebas A–H

| ID | Criterio | Evidencia (2026-12-30) | Estado |
|----|----------|------------------------|--------|
| A | `installed_version` **1.3.8** en HB HQ | API: `1.3.8`, `target_version` `1.3.8`, `bench_layout` `8lan`, `port_count` `3` | **PASS** |
| B | Unit canónico `central_poll` | Requiere salida `systemctl cat` post-unblock `2590649` | Pendiente captura estación |
| C | Recover sin reinstall certificador | Unblock + poll manual previo actualizó HB a 23:24:31Z | **PASS** (parcial) |
| D | 30 min HB automáticos | HQ muestreo 10 min (17:33–17:43 CST): HB **sin cambios** en `23:24:31Z`, `online` false | **FAIL** — timer no periódico |
| E | Reboot autorizado | — | Pendiente tras D PASS |
| F | Reconexión post-reboot sin SSH | — | Pendiente |
| G | `diagnostics` remoto | No encolado hasta D estable | Pendiente |
| H | `diagnostics` completed + `app_version` 1.3.8 | — | Pendiente |

### Observación HQ (muestreo 2 min × 6)

```
online=False hb=2026-12-30T23:24:31.197+00:00  (repetido 17:33–17:43 CST)
```

**Acción requerida:** ejecutar **una vez** `fleet-comm-unblock.sh` @ `2590649` (incluye sync Python fleet + unit venv). Luego repetir ventana D (30 min) y G/H sin SSH.

**OTA:** `65544080` completed — no encolar OTA duplicadas.

## Veredicto

| | |
|--|--|
| **`TC_LAB_FLEET_OPERATIONAL_STABLE`** | **PENDIENTE** — implementación estable en git; falta D+F+H tras unblock único en LAB-005 |