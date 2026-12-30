# Dictamen — `TC_NET_CERT_LAN_AUTOCONFIG_PASS`

**Fecha:** 2026-12-30  
**Alcance:** Detección/remapeo LAN integrado en certificador + Fleet Central (sin configurador paralelo).

## Entregables código

| Componente | Cambio |
|------------|--------|
| `station_ports.py` | Inventario enriquecido, redetección tras recover namespaces, stats |
| `web/station_remap.py` | Motor único panel + Fleet (`lan_autoconfig`) |
| `web/server.py` | `/api/ports/remap` y `/api/ports/autodetect` vía `station_remap` (sin `techcorp-lab-root`) |
| `dashboard.html` | «Detectar LAN1–LAN8», inventario, Reconfigurar LAN A/B ejecuta remapeo |
| `command_executor.py` | `lan_autoconfig` → mismo `execute_port_remap` |
| `scripts/sync-engine-overlay.sh` | Despliegue motor desde GitHub **sin** retag wheel 1.3.7 |

## Despliegue en estación (sin wheel nuevo)

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/sync-engine-overlay.sh | sudo bash
```

Luego: panel local → **Detectar y configurar LAN1–LAN8** o Fleet Central → **8 LAN**.

## Criterios de aceptación

| Prueba | Estado |
|--------|--------|
| PC física 8 NIC, 8 LAN asignadas visibles en panel | **Pendiente campo** |
| Remapear A/B desde UI con confirmación | **Pendiente campo** |
| Comando remoto `lan_autoconfig` mismo resultado | **Pendiente campo** |
| NIC sin cable cuentan en inventario | Implementado (`ip -j link` + carrier) |
| `management_mac` intacta | Implementado (`protected` / `pin_management_mac`) |
| Sin certificación activa durante remapeo | `idle_guard` |

## Veredicto

| | |
|--|--|
| **`TC_NET_CERT_LAN_AUTOCONFIG_PASS`** | **NO** — requiere validación en **una PC 8 LAN física** (LAB-005 recomendada) |