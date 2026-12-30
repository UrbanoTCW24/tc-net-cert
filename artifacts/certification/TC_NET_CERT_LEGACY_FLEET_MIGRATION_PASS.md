# Dictamen — `TC_NET_CERT_LEGACY_FLEET_MIGRATION_PASS`

**Fecha:** 2026-12-30  
**Alcance:** implementación en repo (sin ejecutar flota física en este entorno).

| Requisito | Estado |
|-----------|--------|
| Paquete transición 1.3.3 | **SÍ** — `scripts/fleet-legacy-migrate.sh` + bundle `tc_net_cert/ota/` |
| Agente central vía OTA | **SÍ** — `install-fleet-agent.sh` + hook en `apply-update.sh`; wheel **1.3.6** (sin publicar Release) |
| `fleet-bootstrap.ps1` | **SÍ** — SSH BatchMode, inventario sin contraseñas |
| `stations.json` | **SÍ** — `fleet/stations.json.example` |
| Reparar actualizador antiguo | **SÍ** — integra `repair-station-ota.sh` |
| Manifiesto permanente | **SÍ** — `normalize_release_manifest_url` / parche `supabase.env` |
| Registro central + auth local | **SÍ** — Supabase existente + `fleet_agent.json` (`agent_token`) |
| Preservación datos estación | **SÍ** — sin tocar config/historial (mismo contrato OTA) |
| Piloto primero | **SÍ** — `-PilotOnly` en bootstrap |
| Resultado por estación | **SÍ** — JSON + tabla PowerShell |
| Instalaciones futuras | **SÍ** — `install-station.sh` + OTA |
| TC-ERP / SSH Internet / sobrescribir releases | **Respetado** |

## Veredicto implementación

**`TC_NET_CERT_LEGACY_FLEET_MIGRATION_PASS` = SÍ (código y runbook)**

## Pendiente operativo (no bloquea merge scripts)

- Ejecutar piloto **LAB-002** desde PC Windows y archivar salida bootstrap.
- Repetir flota completa tras PASS.
- Publicar **v1.3.6** cuando HQ autorice (opcional; migración funciona vía scripts + OTA 1.3.5 piloto).