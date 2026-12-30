# Migración flota legada (1.3.3 → administración central)

Sin reinstalar Ubuntu ni el certificador desde cero. SSH solo en la **red de administración** (no exponer a Internet).

## Inventario (`fleet/stations.json`)

Copie `fleet/stations.json.example` → `fleet/stations.json` (no commitear IPs reales si aplica).

| Campo | Uso |
|-------|-----|
| `lab_id` | LAB-NNN esperado |
| `hostname` | Referencia humana |
| `management_ip` | IP SSH LAN |
| `defaults.ssh_identity_file` | Clave pública ya autorizada en la estación |

## Piloto (obligatorio)

Desde la PC Windows central:

```powershell
cd C:\Users\Usuario01\TC-NET-CERT
Copy-Item fleet\stations.json.example fleet\stations.json
# Editar IPs y lab_id
.\scripts\fleet-bootstrap.ps1 -InventoryPath fleet\stations.json -PilotOnly -PilotLabId LAB-002
```

Compruebe en Supabase `lab_stations` / `lab_tools` y en la estación:

- `release_manifest_url` → `…/fleet-manifest.pilot.json` (sin sufijo de versión)
- `systemctl status tc-net-cert-fleet-agent`
- `/var/lib/tc-net-cert/fleet_agent.json` con `station_code` y `tool_number`

## Resto de la flota

Tras PASS piloto:

```powershell
.\scripts\fleet-bootstrap.ps1 -InventoryPath fleet\stations.json
```

Salida: tabla por estación (versión anterior/instalada, estado, errores, `registry_sync`).

## Qué hace `fleet-legacy-migrate.sh` (remoto)

1. Corrige manifiesto piloto permanente en `supabase.env`.
2. Repara `apply-update.sh` / diagnóstico OTA.
3. Aplica OTA según `fleet-manifest.pilot.json` (mismo artefacto publicado; no retaguear releases).
4. Registra estación + herramienta (`register_lab_station`, `lab_tools`).
5. Instala agente systemd `tc-net-cert-fleet-agent` (`techcorp-lab-root fleet-register`).

## Preservación

Ver `docs/OTA-PRESERVATION.md` — no toca historial `runs/`, consecutivos TC, MAC, bancos LAN ni credenciales Supabase.

## Wheel 1.3.6+

El módulo `tc_net_cert.fleet` y el hook en `apply-update.sh` / `install-station.sh` incluyen el agente en **futuras** OTA e instalaciones. La migración de legado puede ejecutarse **solo con scripts** en `release/1.3.3` antes de publicar 1.3.6.