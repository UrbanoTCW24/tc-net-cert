# P0-01 — Trazabilidad OTA v1.3.4

**Fecha:** 2026-12-30  
**Hallazgo:** el **tag git** `v1.3.4` apunta a `9dbe3a0` (`version.py` **1.3.2** en ese commit).  
La mejora LAN está en `ce0a936` → `release/1.3.3` (no ancestro del tag antiguo).

## Análisis del artefacto publicado (sin mover tag)

| Comprobación | Resultado |
|--------------|-----------|
| Wheel en Releases `v1.3.4` | `tc_net_cert-1.3.4-py3-none-any.whl`, 329508 bytes |
| `__version__` dentro del wheel | **1.3.4** |
| Código LAN (`resolve_layout_target`, `sort_deterministic`) | **Presente** |
| SHA-256 público | `6ef0843796d590c799b2b2821fb194f628a8080191675d3b0906d018d9ab0cbb` |

**Conclusión:** el **binario** subido el 2026-12-30 es el build LAN correcto, pero **tag ↔ commit ↔ historial git** no son auditables.  
**Acción:** no retaguear `v1.3.4`. Publicar **v1.3.5** desde `release/1.3.3` @ commit con `version.py` alineado y tag nuevo.

## v1.3.5

- Tag `v1.3.5` → commit en `release/1.3.3` con `ce0a936` en ancestros (`merge-base --is-ancestor` OK).
- Manifiesto piloto permanente: `release/fleet-manifest.pilot.json`.
- Copia de auditoría: `release/fleet-manifest.pilot-1.3.5.json`.
- Wheel build local: 329544 bytes, SHA-256 `c1bf32b4b824f392b61c6d81b244547457ba9c9e99e9689bd0b777a58d1657cf`.

**v1.3.4 tag permanece en `9dbe3a0` — no retaguear.**