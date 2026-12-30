# Release 1.3.6 — estabilización y administración remota

Versión definitiva de:

- Agente central (`tc-net-cert-fleet-agent`, `techcorp-lab-root fleet-register`)
- Manifiesto piloto permanente (`fleet-manifest.pilot.json`)
- Migración flota legada + `fleet-bootstrap.ps1` (SSH LAN)
- OTA posterior sin intervención física (panel + manifiesto estable)

## Publicación

Tag `v1.3.6` @ `5c0abaa` (manifiestos CI `fbcc30a`).  
Wheel SHA: `406b4e543793c2583920a0c16dcca61b0c42c2effb14041235d57e53d178f8e9`

## Administración remota (PC Windows)

```powershell
Copy-Item fleet\stations.json.example fleet\stations.json
# Editar IPs reales de administración

.\scripts\fleet-bootstrap.ps1 -InventoryPath fleet\stations.json `
  -OnlyLabIds LAB-002,LAB-005 `
  -EvidencePath artifacts\certification\fleet_remote_2026-12-30.json `
  -SupabaseEnvPath C:\ruta\privada\supabase.env
```

Modos: `-Mode Migrate` (default), `-Mode OtaOnly`, `-Mode VerifyOnly`.

## Promoción a `main` (tras PASS)

1. Workflow **Promote OTA Production** con `version=1.3.6` y `confirm=PROMOTE`.
2. Verificar `release/fleet-manifest.json` en `main` (mismo SHA/url que piloto).