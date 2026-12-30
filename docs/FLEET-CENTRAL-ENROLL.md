# TC-LAB Fleet Central — enrolamiento e instalación

## URL productiva

- **Dashboard:** https://fleet-central-seven.vercel.app  
- **Manifiesto OTA (permanente):**  
  `https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json`

## Credenciales administrativas

Solo en máquina HQ:

`TC-NET-CERT/fleet-central/.secrets/CREDENTIALS-VAULT.local`

Campo `FLEET_ADMIN_API_KEY` → pegar en el dashboard (sesión `sessionStorage`).

Rotación / re-sync Vercel: `python fleet-central/scripts/configure-vercel-production.py` + redeploy.

## Estaciones existentes (un comando)

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/enroll-fleet-central.sh | \
  sudo bash -s -- https://fleet-central-seven.vercel.app
```

No cambia `LAB-NNN` ni `TOOL-NNN`. Activa timer ~2 min y enrola agente HTTPS.

## Estaciones nuevas

1. `install-station.sh` / `install-online.sh` con wheel **1.3.7** y `supabase.env`.
2. Mismo comando de enrolamiento anterior.
3. OTA solo **piloto** (una estación) antes de masiva.

Recuperación: `docs/STATION-INSTALL-RECOVERY.md`, `repair-station-ota.sh --apply-pilot`.