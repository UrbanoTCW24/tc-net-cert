# TC-NET-CERT — FINAL FREEZE 1.3.3

**Fecha de congelación:** 2026-12-30  
**Rama congelada:** `release/1.3.3`  
**Versión wheel:** `1.3.3` (`package-overlay/tc_net_cert/version.py`)

## Alcance exclusivo (entra en 1.3.3)

1. **Contrato ERP / `ont_runs`** — Persistir `report_json` completo, `kind`, `local_run_id`, `measurement_key=latest`; upsert anti-stub en `supabase_runs.py`.
2. **Identidad estación/herramienta** — `register_lab_station` + `register_or_update_tool`; cachés `station_identity.json` / `tool_identity.json`; reaplicación idempotente tras OTA.
3. **Preservación en actualizaciones** — Sin reset de IDs locales `TC-NNNN`; sin borrado de historial local; scripts OTA post-install sincronizados desde wheel; SHA256 obligatorio en URL remota.
4. **SQL gobernado** — `lab_stations` (aplicado prod), cierre `LAB-005` en `lab_tools` (TOOL-002).

## Fuera de alcance (prohibido en esta línea)

- Perfiles multicliente nuevos.
- Centralización de reglas técnicas adicionales.
- Cambios en **TC-ERP**.
- Reescritura de módulos existentes fuera de los archivos ya tocados en `release/1.3.3`.
- Nuevas fases de planificación / features posteriores a este freeze.

## Artefactos y publicación

| Artefacto | Estado freeze |
|-----------|----------------|
| Wheel GitHub `v1.3.3` (prerelease) | Publicado |
| `release/fleet-manifest.pilot-1.3.3.json` | Piloto LAB-005 |
| `release/fleet-manifest.json` (**main**) | **1.3.1** — no promover hasta dictamen producción |
| Tests unitarios (`tests/`) | 21 passed |

## Criterios de cierre producción (objetivos 4–7)

Ver dictamen formal:  
`artifacts/certification/TC_NET_CERT_RELEASE_1_3_3_PRODUCTION_READY.md`

## Kit instalación / recuperación

Documentación oficial: **`docs/STATION-INSTALL-RECOVERY.md`**  
Scripts versionados: `install-online.sh`, `repair-station-ota.sh`, `configure-8lan.py` (`--swap`), `fix-panel-slow.py` (verificación, sin parche duplicado en 1.3.3).

## Referencias

- `docs/RELEASE-1.3.3.md` — matriz de certificación.
- `docs/LAB-005-OPERATIONAL-RUNBOOK.md` — banco LAB-005 post-SQL.
- `docs/supabase/MIGRATIONS.md` — LAB-STATIONS-001 + LAB-005-CLOSURE aplicados.