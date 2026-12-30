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

El script (2026-12-30+):

1. Escribe `fleet_central_url` y manifiesto piloto permanente.
2. Si falta `tc_net_cert.fleet` (p. ej. **1.3.3**), ejecuta **OTA a 1.3.7** con `apply-update.sh`.
3. Actualiza `techcorp-lab-root` desde GitHub si hace falta.
4. Ejecuta `python3 -m tc_net_cert.fleet.central_poll` **como root** (no requiere `sudo techcorp-lab-root`).

No cambia `LAB-NNN` ni `TOOL-NNN`. Activa timer ~2 min.

### Si falló antes (solo 1.3.3 en disco)

```bash
sudo bash /opt/tc-net-cert/scripts/apply-update.sh \
  "$(curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['url'])")" \
  "$(curl -fsSL …/fleet-manifest.pilot.json | python3 -c "import json,sys; print(json.load(sys.stdin)['sha256'])")"
# Reintentar curl enroll arriba
```

## Estaciones nuevas

1. `install-station.sh` / `install-online.sh` con wheel **1.3.7** y `supabase.env`.
2. Mismo comando de enrolamiento anterior.
3. OTA solo **piloto** (una estación) antes de masiva.

Recuperación: `docs/STATION-INSTALL-RECOVERY.md`, `repair-station-ota.sh --apply-pilot`.