# Dictamen — `TC_LAB_FLEET_OPERATIONAL_STABLE`

**Alcance:** Agente Fleet estable (install / run / recover). Freeze: [docs/FLEET-AGENT-STABILITY-FREEZE.md](../../docs/FLEET-AGENT-STABILITY-FREEZE.md).

**Código:** `release/1.3.3` @ `869542a`.

## Evidencia HQ (2026-12-30 tarde)

### Inventario / heartbeat

| Campo | Valor |
|-------|--------|
| Estación | LAB-005 |
| `installed_version` | **1.3.8** |
| `target_version` | **1.3.8** |
| `bench_layout` / `port_count` | **8lan** / **8** |
| HB dashboard (pico) | 30/12/2026 **5:54:56 p.m.** — UI **ONLINE** @ 5:57 p.m. |
| HB API (post-muestreo) | `2026-12-30T23:54:56Z` sin avance 17:58–18:03 CST → **OFFLINE** |

### Diagnóstico remoto (G/H)

| Campo | Valor |
|-------|--------|
| Comando | `diagnostics` **completed** @ 5:25:30 p.m. |
| `app_version` | **1.3.8** |
| `fleet_agent_active` | **true** |
| `lan_usable` / `port_count` | **8** / **8** |
| `station_code` | LAB-005 |

### OTA piloto

`65544080…` **completed** (1.3.7→1.3.8). Cola **0**; órdenes dashboard posteriores **cancelled**.

## Pruebas A–H

| ID | Estado | Notas |
|----|--------|--------|
| A | **PASS** | HB HQ con **1.3.8** y LAN 8/8 |
| B | Parcial | Unit estable en git; captura `systemctl cat` opcional archivo |
| C | **PASS** | Unblock/recover sin reinstall certificador |
| D | **PENDIENTE** | Pico ONLINE; **no** 30 min continuos (HB congelado tras ~5:54 p.m.) |
| E | Pendiente | Reboot autorizado tras D PASS |
| F | Pendiente | Post-reboot sin SSH |
| G | **PASS** | `diagnostics` encolado desde dashboard |
| H | **PASS** | `completed` + JSON `app_version` **1.3.8** |

**HQ muestreo 18:00–18:03 CST:** `online=false`, HB sin cambios.

## Veredicto

| | |
|--|--|
| **`TC_LAB_FLEET_OPERATIONAL_STABLE`** | **PENDIENTE** — A, C, G, H cumplidos; falta **D** (30 min HB automáticos) y **E/F** (reboot). No usar botones Diag/OTA/8 LAN en dashboard salvo prueba acotada. |

**Siguiente paso:** confirmar timer estable (`fleet-comm-unblock.sh` si HB >6 min sin actualizar), observar **30 min** solo HQ, luego ventana reboot E–F.