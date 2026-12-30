# Dictamen — `TC_NET_CERT_AUTO_LAN_PROVISIONING_PASS`

**Versión:** 1.3.4 (hotfix; no sobrescribe wheel `v1.3.3` en GitHub)  
**Fecha:** 2026-12-30  
**Rama:** `release/1.3.3` @ versión `1.3.4`

## Resultado

| Dictamen | Estado |
|----------|--------|
| `TC_NET_CERT_AUTO_LAN_PROVISIONING_PASS` (código + tests unitarios) | **SÍ** |
| Validación física 4/8 LAN + throughput A+B en banco | **Pendiente** en LAB-005 / LAB-002 tras desplegar 1.3.4 |

## Criterios implementados

1. Detección Ethernet física sin exigir cable (`ip -j link` + MAC sysfs).
2. Protección interfaz administración (sin cambio de política SAFE MODE).
3. Exclusión Wi‑Fi / bridge / virtual (clasificador existente).
4. No conservar solo 4 LAN si layout `8lan`/`auto` y ≥8 NIC disponibles.
5. Conservar MAC válidas; completar LAN faltantes (`_merge_port_layout`).
6. Orden determinista PCI + MAC (`sort_deterministic`).
7. Bancos A/B en YAML al llegar a 8 puertos.
8. Recuperación namespaces previa a remapeo (`bench_recover`).
9. Panel: inventario `/api/ports/inventory` + mensajes de remapeo.
10. `configure-8lan.py --swap` (sin duplicar lógica en panel).
11. Respaldo `config.yaml.bak-*` antes de escribir.
12. Autoconfig solo en `install-station.sh` (no en cada arranque del servicio).

## Tests

`tests/test_auto_lan_layout.py` — layout target, orden PCI, merge 4→8.

## Siguiente paso en sitio

1. Build/publish `v1.3.4` wheel + OTA piloto.
2. LAB-005: `Remapear LAN1–LAN8` → verificar LAN5–8 y cert A+B.
3. Reemitir dictamen físico **SÍ** y anexar evidencia.