# Release 1.3.5 — trazabilidad OTA (FASE 1.1)

## Motivo

P0-01: tag `v1.3.4` → commit `9dbe3a0` (`version.py` 1.3.2). Código LAN + OTA piloto en `release/1.3.3`.

**v1.3.5** = mismo contenido funcional que el wheel 1.3.4 verificado, con **tag git alineado** a `version.py` y ancestros `ce0a936+`.

## Piloto

- Endpoint estable: `release/fleet-manifest.pilot.json`
- Auditoría: `release/fleet-manifest.pilot-1.3.5.json`

## Wheel (GitHub Releases — fuente única)

| Campo | Valor |
|-------|--------|
| SHA-256 | `3591135a9cf0bcc2cb6242d389e075d078749e03bfe8d2adbec748a5ffa22efe` |

Verificación: `bash scripts/verify-public-wheel-sha.sh release/fleet-manifest.pilot.json`

## PRODUCTION_READY

**NO** — pendiente OTA físico LAB-002 / LAB-005 y promoción manual `PROMOTE` en workflow.