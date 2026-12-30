# Dictamen — `TC_NET_CERT_REMOTE_FLEET_MANAGEMENT_PASS`

**Fecha:** 2026-12-30

## Implementación 1.3.6 (release)

| Ítem | Estado |
|------|--------|
| Agente central + systemd | **SÍ** |
| `fleet-bootstrap.ps1` (Migrate / OtaOnly / VerifyOnly + evidencia JSON) | **SÍ** |
| `fleet-post-check.sh` + confirmación `fleet-central-confirm.py` | **SÍ** |
| Migración legada idempotente | **SÍ** |
| Manifiesto piloto permanente | **SÍ** (actualizado con release **1.3.6**) |
| Tests | **29 passed** |
| TC-ERP | **Sin cambios** |

## Demostración desde PC administrativa

Ejecutado en este entorno con `fleet/stations.json` (IPs de plantilla `10.0.0.x`):

| Estación | Resultado |
|----------|-----------|
| LAB-002 | SSH timeout (red de plantilla no alcanzable) |
| LAB-005 | SSH timeout |

**No se pudo** validar en sitio: conservación LAB/TOOL, LAN 4/8, corridas Supabase ni OTA remoto real.

### Cierre operativo (HQ — misma PC Windows)

1. Editar `fleet/stations.json` con **IP de administración reales** (LAN, no Internet).
2. Ejecutar:
   ```powershell
   .\scripts\fleet-bootstrap.ps1 -InventoryPath fleet\stations.json `
     -OnlyLabIds LAB-002,LAB-005 `
     -EvidencePath artifacts\certification\fleet_remote_PASS.json `
     -SupabaseEnvPath <supabase.env HQ>
   ```
3. Adjuntar salida y JSON; verificar `fleet-central-confirm.py` OK.
4. **Promover:** GitHub Actions → *Promote OTA Production* → `version=1.3.6`, `PROMOTE`.

## Veredicto

| Ámbito | PASS |
|--------|------|
| Código / release **1.3.6** listo para despliegue remoto | **SÍ** |
| **`TC_NET_CERT_REMOTE_FLEET_MANAGEMENT_PASS` operativo** (LAB-002 + LAB-005 evidenciados) | **NO** — pendiente SSH real + confirmación Supabase |

Cuando `fleet_remote_PASS.json` tenga `pass: true` y confirmación central, cambiar operativo a **SÍ** y ejecutar promoción en `main`.