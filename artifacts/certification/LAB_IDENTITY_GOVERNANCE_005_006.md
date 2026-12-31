# Gobernanza de identidad — LAB-005 vs LAB-006

**Estado:** ABIERTO — conciliación en campo requerida antes de otro release.  
**Fecha evidencia HQ:** 2026-12-30 (Supabase prod + Fleet Central).  
**Restricción:** No DML destructivo, no cambio de `station_code` en corridas históricas, sin autorización explícita Antonio/HQ.

---

## 1. ¿Misma PC física?

| Señal | LAB-005 | LAB-006 | Interpretación |
|--------|---------|---------|----------------|
| `install_fingerprint` (prod) | `86eee551…bd9f` | `938c363e…3b7b` | **Distintos** → dos huellas de máquina distintas bajo el modelo actual (`machine-id` → SHA256). |
| `hostname` (`lab_stations` + `last_report`) | `lab-005-HP-EliteDesk-800-G2-SFF` | **igual** | Imagen/clon de hostname; **no** prueba de misma PC. |
| Fleet HB simultáneo | ONLINE ~01:07:36Z | ONLINE ~01:07:40Z | **Dos agentes activos** en ventana de segundos → no puede ser un solo `install_fingerprint()` en un solo OS. |
| `ont_runs` (certificaciones) | **1363** corridas | **0** | Historial productivo ligado a **LAB-005**. |
| `lab_tools` | sin fila | **TOOL-002** (`mac_host` 48:0f:cf:5f:c6:1c) | Herramienta registrada solo en **LAB-006**. |
| `registered_at` (`lab_stations`) | 2026-12-30 18:12Z | 2026-12-31 00:29Z | LAB-006 creado **después** (secuencia o re-provisión). |

**Dictamen provisional:** En este momento prod refleja **dos identidades de estación distintas**, no una sola PC con un solo LAB-ID.  
**Hipótesis a confirmar en banco:**

1. **Dos PCs** con hostname clonado (una debería renombrarse).
2. **Una PC** que perdió `machine-id` estable (reinstalación/disco) → RPC asignó **LAB-006** mientras **LAB-005** quedó huérfano pero **sigue reportando** (segundo equipo o estado dual — verificar en sitio).
3. Error operativo (segunda enrolada sin `--expected-lab-id` / `config.yaml` incoherente).

**Prueba decisiva en la PC del piloto (sin tocar prod):**

```bash
sudo cat /etc/machine-id
sha256sum <<< "machine-id:$(sudo cat /etc/machine-id)"   # comparar con hashes en tabla abajo
hostnamectl
sudo cat /var/lib/tc-net-cert/station_identity.json
sudo cat /var/lib/tc-net-cert/fleet_agent.json
grep -E '^station:' /root/.config/tc-net-cert/config.yaml 2>/dev/null || grep -E '^station:' /etc/tc-net-cert/config.yaml
```

| Huella esperada | `station_code` prod |
|-----------------|---------------------|
| SHA256(`machine-id:` + contenido `/etc/machine-id`) = `86eee551…` | Debe operar solo como **LAB-005** |
| SHA256 = `938c363e…` | Debe operar solo como **LAB-006** (o conciliar a 005 si es la misma banca histórica) |

---

## 2. Conciliación hostname / MAC / fingerprint / LAB-ID / TOOL-ID

| Campo | LAB-005 | LAB-006 |
|-------|---------|---------|
| LAB-ID | LAB-005 | LAB-006 |
| TOOL-ID (Fleet) | — | TOOL-002 |
| TOOL (Supabase `lab_tools`) | — | TOOL-002 @ 48:0f:cf:5f:c6:1c |
| `management_mac` (Fleet telemetría) | vacío | vacío |
| Versión instalada | 1.3.8 | 1.3.8 |
| `target_version` Fleet | 1.3.8 | — |

**Inconsistencias operativas**

- Mismo hostname en inventario para dos LAB-ID.
- Certificaciones en **LAB-005**; flota “viva” con TOOL en **LAB-006**.
- MAC de gestión no persiste en HB/diag (degradación de inventario, no duplicidad de ID).

**Regla de conciliación (sin borrar historia)**

- `ont_runs.station = LAB-005` → **inmutables** (1363 filas).
- Cualquier PC que sea **la** banca histórica del piloto debe **reclamar LAB-005** vía fingerprint en `lab_stations`, y TOOL-002 debe asociarse al **mismo** `station_id` en `lab_tools` + `fleet_station_agents`.
- LAB-006 solo se mantiene como ID productivo si **otra PC física** queda demostrada; si no, LAB-006 pasa a estado *alias/zombie* (revocar agente, no reutilizar código hasta decisión HQ).

---

## 3. Identidad persistente (diseño actual)

| Capa | Mecanismo | Persiste tras reboot |
|------|-----------|----------------------|
| Huella | `install_fingerprint()` → `/etc/machine-id` (fallback hostname+MAC) | Sí, si no se regenera `machine-id` |
| LAB-ID nube | `register_lab_station` idempotente **por fingerprint** | Misma PC → mismo `station_code` |
| Caché local | `/var/lib/tc-net-cert/station_identity.json` | Sí |
| Agente Fleet | `/var/lib/tc-net-cert/fleet_agent.json` (`agent_token` reutilizado) | Sí |
| Config | `config.yaml` `station:` | Sí |

**Brecha que genera LAB-006 duplicado:** Si `p_requested_code` (p. ej. LAB-005) **ya existe** con **otro** fingerprint, la función **no** enlaza la PC actual a LAB-005; asigna el siguiente **LAB-NNN** (véase `docs/supabase/lab_stations.sql` líneas 73–110). Eso es correcto para evitar secuestro de código, pero exige **conciliación HQ** cuando cambia `machine-id` o hay clon de imagen.

---

## 4. Evitar nuevo LAB-ID tras reinicio / OTA / reinstalación

**Operación segura (sin cambio de versión hasta cierre de gobernanza)**

1. Antes de reimagen: exportar `machine-id`, `station_identity.json`, `fleet_agent.json`, y `station` en config.
2. Tras OTA wheel: no borrar `/var/lib/tc-net-cert/`; `register_fleet_agent` conserva token si existe.
3. Enrolar con intención explícita: `techcorp-lab-root register-fleet-agent --expected-lab-id LAB-005` cuando la banca deba seguir siendo 005.
4. Si fingerprint nuevo ≠ fila LAB-005: **detener** y abrir conciliación — no seguir enrolando en Fleet como LAB-006.

**Mejora futura (bloqueada hasta post-gobernanza):** RPC opcional `rebind_fingerprint` solo service-role + auditoría; o fallar con error claro en lugar de `nextval` cuando `requested` está ocupado.

---

## 5. Certificaciones históricas

- Conservar todas las filas `ont_runs` con `station = LAB-005`.
- No `DELETE`/`UPDATE` masivo de `station` en corridas.
- Si la PC viva debe seguir como LAB-005: alinear `lab_stations`, `fleet_station_agents`, `lab_tools`, y `config.yaml` a **un** fingerprint — **sin** migrar runs de 005 a 006.

---

## 6. Acciones DML / prod (solo con autorización)

| Acción | Riesgo | Cuándo |
|--------|--------|--------|
| Revocar agente LAB-006 (`revoked_at`) | Bajo | PC única confirmada como LAB-005 |
| Actualizar `lab_stations.install_fingerprint` para LAB-005 | Alto | Solo si disco/machine-id cambió y HQ documenta enlace viejo→nuevo |
| Mover TOOL-002 de LAB-006 → LAB-005 en `lab_tools` | Medio | Tras confirmar una sola PC |
| Eliminar fila LAB-006 | **Prohibido** hasta auditoría; preferir revocar agente y marcar nota interna |
| Renombrar hostname en PC física | Operativo | Siempre si hay clon `lab-005-HP-…` en segunda máquina |

Plantillas SQL solo lectura: `docs/supabase/lab_stations_reconcile.sql`.

---

## 7. Fleet Central = OTA principal

- Sin nuevo release: mantener manifiesto piloto actual.
- OTA solo desde cola Fleet; congelar OTA en LAB-005 hasta `TC_LAB_FLEET_OPERATIONAL_STABLE` PASS salvo órdenes HQ documentadas.
- Tras conciliación: **una** tarjeta ONLINE por PC física; `target_version` definido solo desde Fleet.

---

## 8. Panel local = alternativa subordinada

- `release_sync` lee manifiesto GitHub (`release_manifest_url`); no lee `target_version` Fleet hoy.
- **Política hasta integración explícita:** si Fleet fijó `target_version` superior al wheel local, operador no debe usar “Actualizar” por panel por encima de la versión autorizada en HQ (procedimiento humano).
- “Buscar actualización” no valida identidad LAB-ID; no sustituye conciliación Fleet/enroll.

---

## 9. Criterios de cierre (antes de promover otro release)

| # | Criterio | Estado |
|---|----------|--------|
| G1 | Una PC física piloto mapeada 1:1 a **un** LAB-ID canónico | Pendiente campo |
| G2 | `lab_stations` fingerprint = `fleet_station_agents` = `station_identity.json` | Pendiente |
| G3 | TOOL-ID único coherente con `lab_tools` + Fleet | Pendiente (TOOL en 006, runs en 005) |
| G4 | `management_mac` persistida en config + telemetría | Pendiente |
| G5 | `TC_LAB_FLEET_OPERATIONAL_STABLE` PASS (D/E/F + remoto) | Pendiente |
| G6 | Dictamen firmado HQ: LAB-006 conservar / revocar / segunda PC | Pendiente |
| G7 | Sin segundo LAB-ID activo para la misma banca sin documentar | **FALLA** hoy |

---

## 10. Siguiente paso recomendado (Antonio)

1. En **cada** máquina física del área LAB (¿una o dos?): ejecutar bloque de comandos §1 y pegar salidas (sin tokens completos; fingerprint y station_code sí).
2. Decidir canónico: **LAB-005** para piloto OTA/cert (alineado a 1363 runs).
3. Con esa decisión, HQ autoriza plan DML mínimo (revocación 006 y/o merge TOOL) — implementación en ventana acordada.
4. Completar estabilidad Fleet en el LAB-ID canónico antes de tag/release nuevo.

**Congelado hasta G1–G7:** nuevas versiones semver, OTA masivo, y desarrollo UX/identidad fuera de scripts de conciliación acordados.

---

## Fase 1 — Herramientas HQ (rama `release/1.3.3`)

| Pieza | Uso |
|-------|-----|
| `identity_inspect` | Comando Fleet cola; solo lectura (`tc_net_cert.fleet.identity_inspect`) |
| Botón **ID** / **Conciliar 005+006** | Fleet Central dashboard |
| `POST /api/admin/identity/compare` | Análisis duplicados / clon / TOOL |
| `fleet-comm-unblock.sh` | Sincroniza módulo identity en venv **sin** semver OTA |

`diagnostics` incorpora identity cuando el módulo está en la estación.

Doc: `docs/CENTRALIZED-STATION-GOVERNANCE.md`.