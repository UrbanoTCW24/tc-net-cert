# TC-LAB Fleet Central (Vercel + agente saliente)

Administración sin Windows, sin SSH entrante ni IP estática en HQ.

## Componentes

| Pieza | Ubicación |
|-------|-----------|
| Dashboard + API | `fleet-central/` → Vercel |
| SQL (pendiente GO) | `docs/supabase/fleet_central.sql` |
| Agente estación | `tc_net_cert.fleet.central_poll` (timer 2 min) |
| Cola / OTA / LAN / diagnóstico | `command_executor.py` (lista blanca) |
| Manifiesto GitHub | SHA-256 verificado en agente y en API admin |

## Enrolamiento (una vez por estación)

En `/root/.config/tc-net-cert/supabase.env`:

```bash
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json
fleet_central_url=https://<tu-proyecto>.vercel.app
```

Tras wheel **≥ 1.3.7** y timer activo:

```bash
sudo systemctl enable --now tc-net-cert-fleet-agent.timer
sudo techcorp-lab-root fleet-central-poll
```

El token vive en `/var/lib/tc-net-cert/fleet_agent.json` (revocable en `fleet_station_agents.revoked_at`).

## Vercel

```bash
cd fleet-central
cp .env.example .env.local  # solo local
# En Vercel: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, FLEET_ADMIN_API_KEY
vercel deploy
```

Dashboard: clave `FLEET_ADMIN_API_KEY` en sesión del navegador → inventario → **OTA** / **OTA masiva**.

## Seguridad

- Service role **solo** en Vercel (nunca en estaciones).
- Estaciones: `Authorization: Bearer <agent_token>`.
- Sin ejecución de shell arbitrario; `kind` ∈ `ota_update`, `lan_autoconfig`, `diagnostics`, `identity_inspect`, `fleet_sync_modules`.
- OTA en estaciones listadas en `FLEET_OTA_PROTECTED_STATIONS` (default `LAB-005`) requiere `allow_protected_ota: true` (admin).
- Identidad (solo lectura): botón **ID** o `POST /api/admin/identity/compare` — véase `docs/CENTRALIZED-STATION-GOVERNANCE.md`.
- OTA solo si no hay certificación activa (`/api/status`) ni lock de actualización.
- Rollback: `apply-update.sh` existente ante fallo pip.

## Aceptación (2 estaciones físicas)

1. Aplicar `fleet_central.sql` con GO.
2. Desplegar Vercel + `fleet_central_url` en LAB-002 y LAB-005.
3. Dashboard → OTA masiva → verificar versión, 8 LAN, LAB/TOOL y corridas en Supabase.
4. Sin SSH tras enrolamiento.

Dictamen: `artifacts/certification/TC_NET_CERT_CENTRAL_FLEET_MANAGEMENT_PASS.md`