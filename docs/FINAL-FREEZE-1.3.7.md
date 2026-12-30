# TC-NET-CERT / TC-LAB Fleet Central — FINAL FREEZE 1.3.7

**Alcance congelado.** Sin nuevas funcionalidades ni fases tras este release.

## Incluido

- Agente HTTPS saliente (`central_poll`, timer 2 min).
- Cola Supabase: `ota_update`, `lan_autoconfig`, `diagnostics`.
- Dashboard Vercel `fleet-central/`.
- Manifiesto piloto permanente `fleet-manifest.pilot.json`.
- OTA con SHA-256, idle guard, rollback `apply-update.sh`.
- Roles admin / operador (claves distintas en Vercel).

## Excluido

- SSH fleet-bootstrap como requisito operativo.
- Promoción `main` / flota completa (solo piloto LAB-002 + LAB-005).
- Cambios TC-ERP u `ont_runs` históricos.

## Referencia

`docs/TC-LAB-CENTRAL-PRODUCTION.md`