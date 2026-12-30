# Dictamen — `TC_NET_CERT_RELEASE_1_3_3_PRODUCTION_READY`

**Proyecto Supabase:** `gpvocfptmsskgfpacadl`  
**Fecha dictamen:** 2026-12-30  
**Congelación:** `docs/FINAL-FREEZE-1.3.3.md`

---

## Resultado global

| Dictamen | Estado |
|----------|--------|
| **`TC_NET_CERT_RELEASE_1_3_3_PRODUCTION_READY`** | **NO** — código y SQL congelados; **promoción flota y release definitiva bloqueadas** hasta matriz física ONT/EMTA + PDF en ambas estaciones piloto. |
| `TC_NET_CERT_CODE_FREEZE_1_3_3` | **SÍ** |
| `TC_NET_CERT_ERP_DATA_CONTRACT_PASS` (implementación) | **SÍ** — tests + upsert anti-stub en código |
| `TC_NET_CERT_STATION_GOVERNANCE_PASS` (SQL + `lab_tools`) | **SÍ** — `lab_stations` + TOOL-002→LAB-005 |
| `TC_NET_CERT_IDEMPOTENCY_PASS` (`run_id` `LAB-NNN-NNNN`) | **SÍ** — 0 duplicados en prod |

---

## Objetivos vs evidencia

### 1. Envío completo ONT/EMTA → `ont_runs` (`report_json`)

| Evidencia | Resultado |
|-----------|-----------|
| Código 1.3.3 (`prepare_report_json_for_erp`, anti-stub) | OK |
| **LAB-002 últimos 7 días** (28 corridas, `TOOL-001`) | `report_json` ≈ vacío (`octet_length` 2); sin `certificate_sheet` — **panel aún en comportamiento pre-contrato** (installed `1.3.0` en `lab_tools` al cierre SQL) |
| **LAB-005 últimos 7 días** con `station = LAB-005` | **0 corridas** en ventana (regularización nube reciente; histórico masivo previo bajo otros `station`/`run_id`) |
| JSON rico reciente (~38 KB) | Existe en `LAB-02` / `run_id` `TC-*` (pre-regularización), no sustituye prueba post-1.3.3 con `LAB-005-NNNN` |

**Criterio matriz §5–7:** **PENDIENTE** corridas reales con wheel **1.3.3** activo en panel.

### 2. LAB-NNN / TOOL-NNN permanente y automático

| Estación | `lab_tools` | Notas |
|----------|-------------|--------|
| LAB-002 | TOOL-001 | Sin cambios |
| LAB-005 | TOOL-002 (`48:0f:cf:5f:c6:1c`) | Regularizado |

`lab_stations`: filas se crean al **primer** `register_lab_station` desde cada PC (esperado). Falta evidencia `last_seen_at` en inventario para ambas PCs tras sync local.

### 3. Preservación en futuras actualizaciones

Diseño documentado (identidad en disco, secuencia ≥5, sin tocar `ont_runs` históricos `LAB-02`). **No probado en matriz §3–4** (reinstall/upgrade) en este dictamen.

### 4. Certificaciones reales LAB-005 y LAB-002 identificadas

| Estación | Identificación nube | Corridas 7d contrato 1.3.3 |
|----------|---------------------|----------------------------|
| LAB-002 | `station` + `TOOL-001` OK | **NO** — sin `report_json` rico |
| LAB-005 | `lab_tools` OK | **NO** — sin corridas nuevas `LAB-005` |

### 5. PDF completos en TC-ERP

**No verificable desde repo** sin corrida con `report_json` rico en `LAB-002` / `LAB-005` post-upgrade. ERP sin cambios (requisito cumplido).

### 6. Sincronización idempotente

- Duplicados `run_id` `^LAB-[0-9]{3}-[0-9]{4}$`: **0**
- Re-sync sin degradar JSON: **código OK**; **falta** reintento físico tras corrida rica.

### 7. Release definitiva + main + manifiesto OTA general

**NO EJECUTADO** (condicionado a PASS objetivos 4–5):

- Merge `release/1.3.3` → `main`
- GitHub `v1.3.3` sin prerelease
- `scripts/sync-fleet-manifest.sh` → `release/fleet-manifest.json`

---

## Acciones mínimas para cambiar dictamen a **SÍ**

1. **LAB-002:** OTA a **1.3.3** (o wheel equivalente); 1× ONT + 1× EMTA; SQL:

```sql
select run_id, station, tool_number, kind,
       (report_json ? 'certificate_sheet') as con_sheet,
       octet_length(report_json::text) as json_bytes
from public.ont_runs
where station = 'LAB-002' and tool_number = 'TOOL-001'
order by recorded_at desc limit 2;
```

2. **LAB-005:** Runbook `docs/LAB-005-OPERATIONAL-RUNBOOK.md`; 1× ONT + 1× EMTA; mismas comprobaciones con `station = 'LAB-005'`, `tool_number = 'TOOL-002'`, `run_id` `LAB-005-NNNN`.

3. **TC-ERP:** PDF de ambas validaciones — captura o referencia interna.

4. **HQ:** Ejecutar promoción §7 (merge, release definitiva, fleet manifest).

---

## SHA-256 wheel público (referencia OTA)

`ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9`  
319031 bytes — `tc_net_cert-1.3.3-py3-none-any.whl`

---

**Firmante lógico:** freeze técnico `release/1.3.3` + auditoría Supabase lectura 2026-12-30.  
**Próximo hito:** dos corridas piloto PASS por estación → reemitir este documento con estado **SÍ** y ejecutar promoción flota.