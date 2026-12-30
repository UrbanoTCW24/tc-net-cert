# TC-LAB Fleet Central — producción (piloto)

## 1. Respaldo Supabase (verificable)

**Antes de FLEET-CENTRAL-001** (evidencia 2026-12-30):

| Tabla | Filas (ref.) |
|-------|----------------|
| `lab_stations` | 1 |
| `lab_tools` | 2 |
| `ont_runs` (365 d) | 6621 |

HQ: confirmar snapshot/PITR en panel Supabase → **Settings → Database → Backups**.

Tras migración: comprobar `fleet_station_agents`, `fleet_commands`, `fleet_admin_audit` existen (sin borrar datos previos).

## 2. SQL aplicado

`FLEET-CENTRAL-001` — migración `fleet_central_001_tc_lab` en proyecto `gpvocfptmsskgfpacadl`.

## 3. Vercel (proyecto independiente)

```bash
cd fleet-central
npm install
vercel link    # proyecto nuevo, ej. tc-lab-fleet-central
vercel env add SUPABASE_URL
vercel env add SUPABASE_SERVICE_ROLE_KEY
vercel env add FLEET_ADMIN_API_KEY
vercel env add FLEET_OPERATOR_API_KEY
vercel env add FLEET_PILOT_MANIFEST_URL
vercel --prod
```

**URL administrativa (despliegue inicial):** https://fleet-central-seven.vercel.app  

Variables Production configuradas vía `fleet-central/scripts/configure-vercel-production.py`.  
Vault local (claves dashboard): `fleet-central/.secrets/CREDENTIALS-VAULT.local` (gitignored).  
Playwright: `cd fleet-central && npm run test:e2e`

## 4. OTA permanente

```
https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json
```

Tras **v1.3.7** publicado, el JSON apunta a wheel 1.3.7 (mismo path, nuevo contenido).

## 5. Enrolamiento estación (una vez, identidad intacta)

En cada Ubuntu (LAB-002, LAB-005):

```bash
# Añadir a /root/.config/tc-net-cert/supabase.env (chmod 600):
fleet_central_url=https://<proyecto>.vercel.app
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json

# Instalar 1.3.7 (panel OTA o apply-update con manifiesto) y agente:
sudo bash /opt/tc-net-cert/scripts/install-fleet-agent.sh
sudo systemctl enable --now tc-net-cert-fleet-agent.timer
sudo techcorp-lab-root fleet-central-poll
```

No editar `station:` en `config.yaml` ni borrar `station_identity.json` / `tool_identity.json`.

## 6. Piloto desde dashboard

1. Inventario → LAB-002 y LAB-005 **online** (heartbeat &lt; 6 min).
2. **Diagnóstico** remoto: encolar `kind=diagnostics` (API o extensión UI).
3. **8 LAN:** `kind=lan_autoconfig`, payload `{"layout":"8lan"}` si aplica.
4. **OTA:** botón OTA (manifiesto piloto verificado en servidor).
5. Verificar `installed_version`, `port_count`, sin duplicados en `lab_stations`.

## 7. Instalador único (estaciones nuevas)

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-online.sh | \
  sudo bash -s -- --fleet-central https://<proyecto>.vercel.app
```

(Tras publicar `install-online.sh` con flag fleet en 1.3.7+; mientras: `install-station.sh` + pasos §5.)

Recuperación: `docs/STATION-INSTALL-RECOVERY.md` + `repair-station-ota.sh --apply-pilot`.

## 8. Evidencia PASS

Completar `artifacts/certification/FLEET_CENTRAL_PILOT_EVIDENCE.md` en sitio.

**Dictamen operativo:** solo con evidencia LAB-002 + LAB-005.