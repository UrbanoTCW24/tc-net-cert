# Instalar Fleet Central en estaciones (desde Cursor / HQ)

> **Canónico en GitHub:** `docs/FLEET-STATION-INSTALL.md` (mismo contenido, sin depender de Cursor).

Un solo flujo para **todas** las LAB: legado **1.3.1–1.3.6** o ya en **1.3.7**. Idempotente; no cambia LAB-ID, TOOL-ID ni historial.

## En Cursor (HQ — Windows)

```powershell
cd C:\Users\Usuario01\TC-NET-CERT\fleet-central
.\scripts\station-install.ps1 -CopyToClipboard
```

Pega el comando en la terminal de la estación (o usa SSH):

```powershell
.\scripts\station-install.ps1 -StationHost lab-002 -SshUser lab-002
```

**Pins** (URL Vercel, commit del enroll, manifiesto piloto):  
`release/fleet-central-bootstrap.json` — actualizar al publicar un enroll nuevo.

## En la estación LAB (comando único)

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-fleet-station.sh | \
  sudo bash
```

(URL central por defecto = producción; opcional: `| sudo bash -s -- https://…`)

Equivale a: leer `fleet-central-bootstrap.json` → descargar `enroll-fleet-central.sh` certificado → OTA a **1.3.7** si hace falta → agente + **PASS** solo si enroll/heartbeat OK.

## PC nueva (sin tc-net-cert)

1. Instalar base con wheel **1.3.7** y `supabase.env` (`scripts/install-online.sh` o kit USB).
2. Mismo `install-fleet-station.sh` de arriba.

## HQ después del PASS

1. Dashboard: https://fleet-central-seven.vercel.app  
2. Clave: `fleet-central/.secrets/CREDENTIALS-VAULT.local` → `FLEET_ADMIN_API_KEY`  
3. Inventario → OTA / Diag / 8 LAN **sin volver a la PC**.

## Orden piloto

1. **LAB-005** — hecho (referencia).  
2. **LAB-002** — `station-install.ps1` o curl arriba.  
3. Evidencia: `artifacts/certification/FLEET_CENTRAL_PILOT_EVIDENCE.md`