# TC-LAB Fleet Central — enrolamiento e instalación

> **¿PC nueva?** Use la guía actual: [INSTALAR-UBUNTU.md](INSTALAR-UBUNTU.md). Este documento se conserva como referencia y cita versiones antiguas.

## URL productiva

- **Dashboard:** https://fleet-central-seven.vercel.app  
- **Manifiesto OTA (permanente):**  
  `https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json`

## Credenciales administrativas

Solo en máquina HQ:

`TC-NET-CERT/fleet-central/.secrets/CREDENTIALS-VAULT.local`

Campo `FLEET_ADMIN_API_KEY` → pegar en el dashboard (sesión `sessionStorage`).

Rotación / re-sync Vercel: `python fleet-central/scripts/configure-vercel-production.py` + redeploy.

## Estaciones legacy 1.3.1 – 1.3.6 (un comando)

**Instalador canónico** (lee pins en `release/fleet-central-bootstrap.json`):

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-fleet-station.sh | \
  sudo bash
```

Desde **Cursor / HQ**: `fleet-central/scripts/station-install.ps1` → ver `docs/CURSOR-FLEET-STATION-INSTALL.md`.

Enrolamiento directo (mismo resultado interno):

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/enroll-fleet-central.sh | \
  sudo bash -s -- https://fleet-central-seven.vercel.app
```

URL central opcional (default = producción):

```bash
curl -fsSL …/enroll-fleet-central.sh | sudo bash -s
```

Compruebe que el script descargado incluye `legacy-bootstrap-2026-12-30` en los comentarios. Si `raw.githubusercontent.com` sirve una versión antigua, fije el commit del tip de `release/1.3.3`:

```bash
export TC_NET_CERT_RAW_REF="518000a966161bb2bd33a332ef5c280855bf948a"
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/${TC_NET_CERT_RAW_REF}/scripts/enroll-fleet-central.sh" | \
  sudo bash -s -- https://fleet-central-seven.vercel.app
```

### Qué hace el bootstrap (sin tocar LAB-ID, TOOL-ID, 8 LAN ni historial)

1. Detecta versión en `pip` / `tc_net_cert.version`.
2. Si es **&lt; 1.3.7** o falta `tc_net_cert.fleet`, **OTA a 1.3.7** vía `apply-update.sh` + **SHA-256** del manifiesto piloto.
3. Actualiza `techcorp-lab-root` certificado desde GitHub/overlay.
4. Fija `fleet_central_url` y `release_manifest_url` (manifiesto piloto permanente).
5. Instala units systemd del agente (`RemainAfterExit` quitado → polls recurrentes por timer).
6. `chmod 600` en `fleet_agent.json` (cada ejecución).
7. Ejecuta `central_poll`, verifica **enroll** + **heartbeat**; sale con error si el agente no conecta.

Orden piloto: **LAB-005** → **LAB-002**.

### OTA manual (solo si el bootstrap falla en descarga)

```bash
sudo bash /opt/tc-net-cert/scripts/apply-update.sh \
  "$(curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['url'])")" \
  "$(curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json | python3 -c "import json,sys; print(json.load(sys.stdin)['sha256'])")"
```

Reintente el `curl` de enrolamiento.

## Estaciones nuevas

1. `install-station.sh` / `install-online.sh` con wheel **1.3.7** y `supabase.env`.
2. Mismo comando de enrolamiento anterior.

Recuperación: `docs/STATION-INSTALL-RECOVERY.md`, `repair-station-ota.sh --apply-pilot`.