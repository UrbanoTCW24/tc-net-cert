# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/). Versión en `package-overlay/tc_net_cert/version.py`.

## [Unreleased]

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
