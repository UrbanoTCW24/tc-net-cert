# OTA v1.3.9 — mantenimiento gobernanza / estabilización

**Tipo:** release de mantenimiento (sin promoción producción masiva hasta `TC_LAB_FLEET_OPERATIONAL_STABLE` PASS).

## Contenido

| Área | Cambio |
|------|--------|
| G1 | `identity_inspect`, `fleet_sync_modules`, Fleet Central ID / Conciliar |
| G4 | MAC gestión en poll; `fleet_agent_status` (timer + log) |
| G5 | Bloqueo OTA/LAN si certificación, update lock o conflicto identidad |
| G6 | Sin DML Supabase en el wheel |

## Artefactos

| Campo | Valor |
|-------|--------|
| `version.py` | `1.3.9` |
| Wheel local | `dist/tc_net_cert-1.3.9-py3-none-any.whl` |
| SHA-256 | `900530e991e5e7b68e1a2110307c8eaed432cf2580ee82ace482b8ead6068b39` |
| Manifiesto | `release/fleet-manifest.pilot.json` |

## Publicación GitHub (orden)

1. Commit rama `release/1.3.3` (o rama release acordada).  
2. Tag **`v1.3.9`** + adjuntar wheel desde `dist/`.  
3. Verificar descarga pública de la URL del manifiesto.  
4. **`vercel deploy`** Fleet Central (ID, Conciliar, protección LAB-005).  
5. Fleet Central → **OTA solo LAB-006** (LAB-005 protegida por `FLEET_OTA_PROTECTED_STATIONS`).  
6. Banco libre (sin corrida activa) antes de aplicar.  
7. Tras OTA: **identity_inspect** + **Conciliar 005+006** → evidencias G2/G7.

## Comandos Fleet (lista blanca)

`ota_update`, `diagnostics`, `identity_inspect`, `lan_autoconfig`, `fleet_sync_modules`