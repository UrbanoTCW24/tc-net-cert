# LAB-005 — cierre operativo (TOOL-002)

**Conciliación física:** PC LAB-005 = `TOOL-002`, MAC gestión `48:0f:cf:5f:c6:1c` (termina en `5F:C6:1C`).  
**Nube (ya aplicado con GO):** `LAB-STATIONS-001` + `lab_tools.station_id = LAB-005` para TOOL-002.  
**Histórico:** filas `ont_runs` con `station = LAB-02` no se tocan.

## 3–4. Identidad local (sin borrar historial ni puertos)

En la PC LAB-005 (Ubuntu, usuario del panel):

```bash
# Comprobar MAC de gestión (debe coincidir con lab_tools)
grep -E '^management_mac:|^station:' /etc/tc-net-cert/config.yaml

# Fijar estación histórica LAB-005 (no tocar ports: ni swap 8-LAN)
sudo sed -i 's/^station:.*/station: "LAB-005"/' /etc/tc-net-cert/config.yaml

# NO eliminar:
#   /var/lib/tc-net-cert/runs/
#   station_identity.json / tool_identity.json (se actualizan al registrar)

# Registrar estación + herramienta (1.3.3)
sudo /opt/tc-net-cert/venv/bin/python3 -c "
from pathlib import Path
from tc_net_cert.config.station_provision import provision_station
from tc_net_cert.config.remote_sync import get_or_register_tool_identity, resolve_country_code, sync_profiles
from tc_net_cert.config.loader import load_config, default_config_path
from tc_net_cert.version import __version__

cfg_path = default_config_path()
env = Path('/etc/tc-net-cert/supabase.env')
r = provision_station(config_path=cfg_path, env_path=env)
print('provision_station:', r)
cfg, _ = load_config(cfg_path)
t = get_or_register_tool_identity(
    station_id=cfg.station,
    country_code=resolve_country_code(cfg.station),
    installed_version=__version__,
    mac_host=cfg.management_mac,
    env_path=env,
)
print('tool:', t)
sync_profiles(station=cfg.station, env_path=env)
"

# Validar caché
cat /var/lib/tc-net-cert/station_identity.json | head
cat /var/lib/tc-net-cert/tool_identity.json | head
```

Comprobar en panel: estación **LAB-005**, herramienta **TOOL-002**, layout **8lan** intacto.

## 5. Reinicio (solo certificador / panel web)

```bash
sudo systemctl restart tc-net-cert-web.service
sudo systemctl is-active tc-net-cert-web.service
```

No ejecutar `configure-8lan.py` salvo que los puertos estén rotos.

## 6–7. Certificación ONT y EMTA + ERP

1. Panel: corrida **ONT** y corrida **EMTA** (dispositivo real).
2. Supabase (SQL Editor):

```sql
select run_id, station, tool_number, kind,
       (report_json is not null and report_json::text not like '%"stub"%') as has_report,
       created_at
from public.ont_runs
where station = 'LAB-005'
  and created_at > now() - interval '2 hours'
order by created_at desc
limit 5;
```

Esperado: `station = LAB-005`, `tool_number = TOOL-002`, `run_id` tipo `LAB-005-NNNN`, `report_json` completo.

3. TC-ERP: abrir la validación reciente → PDF generado (sin cambios en código ERP).

## 8. Tras PASS (HQ en repo tc-net-cert)

Solo cuando ONT+EMTA y PDF estén OK:

- Merge `release/1.3.3` → `main`
- Release GitHub **v1.3.3** definitiva (sin prerelease)
- `./scripts/sync-fleet-manifest.sh` → commit `release/fleet-manifest.json`
- Panel general: oferta OTA desde manifiesto producción

Piloto wheel SHA público: `ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9`