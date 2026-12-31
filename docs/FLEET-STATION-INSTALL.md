# Fleet Central — instalador en estación (GitHub)

> **¿PC nueva?** Use la guía actual: [INSTALAR-UBUNTU.md](INSTALAR-UBUNTU.md). Este documento se conserva como referencia y cita versiones antiguas.

Todo vive en **GitHub**; en la LAB solo hace falta **un `curl`**. El script **enrola** la estación en Fleet Central (OTA 1.3.7 si hace falta, agente, heartbeat verificado).

## Comando único (cada LAB, una vez)

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-fleet-station.sh | \
  sudo bash
```

Pins (URL Vercel, manifiesto, rama):  
https://github.com/UrbanoTCW24/tc-net-cert/blob/release/1.3.3/release/fleet-central-bootstrap.json

### Requisitos en la estación

1. **tc-net-cert** instalado en `/opt/tc-net-cert` (cualquier 1.3.x; el script sube a **1.3.7** si falta `fleet`).
2. **`/root/.config/tc-net-cert/supabase.env`** con credenciales Supabase (misma BD que HQ).

### Qué hace (enrolamiento Fleet Central)

| Paso | Acción |
|------|--------|
| 1 | Lee `fleet-central-bootstrap.json` desde GitHub |
| 2 | OTA a **1.3.7** + SHA del manifiesto piloto (si versión &lt; 1.3.7 o sin módulo `fleet`) |
| 3 | Escribe `fleet_central_url` y `release_manifest_url` en `supabase.env` |
| 4 | Instala timer systemd (~2 min) y `fleet_agent.json` (0600) |
| 5 | **Enroll + heartbeat** contra Vercel; **falla** si el dashboard no acepta el agente |
| 6 | **PASS** → la estación aparece en Fleet Central (HQ usa clave admin, no la LAB) |

Idempotente: se puede repetir; no cambia LAB-ID ni historial de certificaciones.

## PC nueva (sistema + enroll en un solo curl desde GitHub)

**Antes:** copiar `supabase.env` a `/root/.config/tc-net-cert/supabase.env` (desde HQ/USB; no está en GitHub).

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-lab-from-github.sh | \
  sudo bash
```

Instala **tc-net-cert 1.3.7**, luego ejecuta **`install-fleet-station.sh`** (enroll + heartbeat). Al terminar en **PASS**, la LAB aparece en Fleet Central.

### PC nueva (dos pasos)

1. `install-online.sh` con tag **v1.3.7** + `supabase.env`.
2. `install-fleet-station.sh` (curl de arriba).

## HQ (después del PASS)

- Dashboard: https://fleet-central-seven.vercel.app  
- Inventario, **OTA**, **Diag**, **8 LAN** sin volver a la PC.

Ver también: `docs/FLEET-CENTRAL-ENROLL.md`.