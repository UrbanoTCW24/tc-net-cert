# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/). Versión en `package-overlay/tc_net_cert/version.py`.

## [Unreleased]

## [1.3.11] - 2026-12-31

### Fixed
- **Memoria agotada en estaciones:** `heartbeat_report` y `fleet-post-check.sh` se llamaban entre sí sin fin en cada poll. Afecta a la 1.3.10 y a las estaciones sincronizadas con `fleet-comm-unblock.sh` antes de esta versión.

[1.3.11]: https://github.com/UrbanoTCW24/tc-net-cert/compare/v1.3.10...v1.3.11

## [1.3.10] - 2026-12-30

### Fixed
- **OTA remoto:** `ota_update` fallaba siempre con `UnboundLocalError` en el agente 1.3.9.
- **Cola Fleet:** una excepción en el agente cierra la orden como `failed` con su error, en vez de dejarla en `leased`.
- **Scripts con CRLF:** el wheel 1.3.9 llevaba los `.sh` y las units con finales de línea de Windows. `.gitattributes` lo impide al compilar y el agente limpia `apply-update.sh` antes de ejecutarlo.

[1.3.10]: https://github.com/UrbanoTCW24/tc-net-cert/compare/v1.3.9...v1.3.10

## [1.3.3] - 2026-12-29

### Fixed
- **ERP contrato `ont_runs`:** persiste `report_json` completo (incl. `certificate_sheet`, `dut`, `flows`) para PDF en TC-ERP.
- **`kind`:** envía `ont` / `emta` real en `ont_runs.kind` (inferido desde DUT).
- **Anti-regresión sync:** el upsert no reemplaza un `report_json` rico por un stub (portal / re-sync parcial).
- **Portal identify:** deja de escribir en Supabase sin `run_id` de corrida terminada.

### Added
- Módulo `tc_net_cert.storage.ont_erp_contract` y pruebas de regresión ERP.
- `docs/supabase/lab_stations.sql` endurecido (formato `LAB-NNN`, secuencia conciliada, RLS, grants, RPC restringido a `authenticated`/`service_role`).
- `docs/RELEASE-1.3.3.md` y manifiesto piloto `release/fleet-manifest.pilot-1.3.3.json` (OTA en `fleet-manifest.json` de `main` sigue en 1.3.1 hasta PASS piloto).
- Panel: píldoras **Estación** + **Herramienta** en cabecera.

[1.3.3]: https://github.com/UrbanoTCW24/tc-net-cert/compare/v1.3.2...v1.3.3

## [1.3.2] - 2026-12-09

### Fixed
- **42703:** No insertar en `lab_certification_runs` ERP-homónima sin columna `validation_number`; contrato tc-net-cert vía `information_schema`.
- **42P01:** OTA prioriza `fleet-manifest.json`; caché persistente si `lab_releases` no existe (sin consultas repetidas).
- **42P10:** Upsert `ont_runs` alineado al índice parcial `LAB-NNN-NNNN` (`ONT_UPSERT_RUN_ID_PATTERN`).
- **57014:** `listed_run_ids` acotado por estación / patrones (evita full scan).
- Historial distingue **local**, **ont_runs**, **ERP pendiente** (`cloud_sync` en `report.json`; no marcar ERP si el insert se omitió).

### Added
- Tests de regresión `tests/test_lab_database_contract.py`.
- `docs/PILOT-LAB-002-V1.3.2.md`, `docs/LEGACY-LAB-02-DIAGNOSTICS.md`.
- Manifiesto piloto `release/fleet-manifest.pilot-1.3.2.json` (no activa flota en `main`).

[1.3.2]: https://github.com/UrbanoTCW24/tc-net-cert/compare/v1.3.1...v1.3.2

### Added (histórico unreleased)
- Instaladores consultan manifiesto OTA al inicio (`check-release-offer.sh`); descarga automática si hay versión mayor.
- `profiles/`: `portals.example.yaml`, `run-profiles.yaml`, `acceptance-reference.yaml`.
- `fixtures/runs/TC-0002-emta-bancoA.sample.json` (contrato de informe).
- `docs/SCRAPER-AND-PROFILES.md`; perfiles incluidos en kit USB.

## [1.2.0] - 2026-11-08

### Added
- Pack DUT **CG-2200** (`dut-packs/cg-2200/`).
- Manifiesto de flota `release/fleet-manifest.json`.
- Docs: `FLEET-ROLLOUT.md`, ampliación GitHub CI/Release.
- SAFE MODE: rutas default por métrica; limpieza de default en NICs de lab antes del preflight.
- UI: mensajes claros si preflight aborta al instante.

### Fixed
- Certificación banco A bloqueada por `management-protection` en LAN1 cuando el CPE instalaba default route en puertos de prueba.

## [1.1.0] - anterior

- Dual banco A/B, sync perfiles, OTA Supabase, kit USB.

[1.2.0]: https://github.com/UrbanoTCW24/tc-net-cert/releases/tag/v1.2.0
