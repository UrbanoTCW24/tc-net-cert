# OTA v1.3.4 — cierre de distribución

**Commit base:** `ce0a936` (LAN hotfix)  
**Versión paquete:** `1.3.4`  
**Tests automatizados:** 26 passed (local CI pre-publish)

## Artefactos

| Item | Valor |
|------|--------|
| **Release** | https://github.com/UrbanoTCW24/tc-net-cert/releases/tag/v1.3.4 |
| **Wheel URL** | https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.4/tc_net_cert-1.3.4-py3-none-any.whl |
| **SHA-256 (build local pre-upload)** | `6ef0843796d590c799b2b2821fb194f628a8080191675d3b0906d018d9ab0cbb` |
| **Bytes (build local)** | 329508 |
| **Manifiesto piloto** | https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot-1.3.4.json |

SHA verificado público (`curl` releases/download + `gh release download`): **coincide** con build local.

## Estación piloto

```bash
# /root/.config/tc-net-cert/supabase.env
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot-1.3.4.json
```

Panel: **Buscar actualización** → **Actualizar**.

## Fase 2 — evidencia física (pendiente HQ)

| Prueba | LAB-002 | LAB-005 |
|--------|---------|---------|
| Detección OTA | ☐ | ☐ |
| SHA + install | ☐ | ☐ |
| `tc-net-cert version` = 1.3.4 | ☐ | ☐ |
| Remapeo 8 LAN / bancos A+B | ☐ | ☐ |
| Preserva config/ID/historial | ☐ | ☐ |
| Bloqueo con corrida activa | ☐ | ☐ |

**PRODUCTION_READY:** no declarar hasta filas ☐ completas + OTA desde estación existente.

## CI/CD

- `ota-pilot.yml` — tests + build en `release/**`
- `release.yml` — tag `v*.*.*` → wheel + `fleet-manifest.pilot-{ver}.json` (no toca main)
- `promote-production-ota.yml` — manual `PROMOTE` → `fleet-manifest.json`