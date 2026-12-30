# Release 1.3.5 — trazabilidad OTA (FASE 1.1)

## Motivo

P0-01: tag `v1.3.4` → commit `9dbe3a0` (`version.py` 1.3.2). Código LAN + OTA piloto en `release/1.3.3`.

**v1.3.5** = mismo contenido funcional que el wheel 1.3.4 verificado, con **tag git alineado** a `version.py` y ancestros `ce0a936+`.

## Piloto

- Endpoint estable: `release/fleet-manifest.pilot.json`
- Auditoría: `release/fleet-manifest.pilot-1.3.5.json`

## Wheel local (pre-release)

| Campo | Valor |
|-------|--------|
| Bytes | 329544 |
| SHA-256 | `c1bf32b4b824f392b61c6d81b244547457ba9c9e99e9689bd0b777a58d1657cf` |

Tras publicar: `bash scripts/verify-public-wheel-sha.sh release/fleet-manifest.pilot.json`

## PRODUCTION_READY

**NO** — pendiente OTA físico LAB-002 / LAB-005 y promoción manual `PROMOTE` en workflow.