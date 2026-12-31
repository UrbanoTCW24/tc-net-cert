# TC-NET-CERT — Instalación y recuperación oficial (estaciones)

> **¿PC nueva?** Use la guía actual: [INSTALAR-UBUNTU.md](INSTALAR-UBUNTU.md). Este documento se conserva como referencia y cita versiones antiguas.

Kit oficial en GitHub: `provision/`, `scripts/`, plantillas `provision/config_*lan.yaml.example`.  
Versión **1.3.4** hotfix LAN (no reemplaza `v1.3.3` en GitHub). Rama `release/1.3.3`; **main** conserva manifiesto flota hasta cierre piloto.

Si solo banco A quedó configurado en PC 8 LAN: ver **`docs/RELEASE-1.3.4.md`** y **Remapear LAN1–LAN8** con `TC_NET_CERT_LAYOUT=8lan`.

## Qué se preserva (repair / OTA)

| Elemento | Ubicación |
|----------|-----------|
| Estación `LAB-NNN` | `config.yaml`, `/var/lib/tc-net-cert/station_identity.json` |
| Herramienta `TOOL-NNN` | `/var/lib/tc-net-cert/tool_identity.json`, Supabase `lab_tools` |
| MAC administración | `config.yaml` `management_mac` |
| 4 u 8 LAN + bancos A/B | `config.yaml` `ports` / `benches` |
| Credenciales Supabase | `/root/.config/tc-net-cert/supabase.env` (600) |
| Historial local | `/var/lib/tc-net-cert/runs/` |

`provision/install-station.sh` **no sobrescribe** `/etc/tc-net-cert/config.yaml` si ya existe (salvo `TC_NET_CERT_FORCE_CONFIG=1`).  
`scripts/apply-update.sh` solo cambia el wheel; no borra identidad ni historial.

---

## 1. Instalación online — PC nueva 4 LAN

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-online.sh | \
  sudo env TC_NET_CERT_TAG=v1.3.3 TC_NET_CERT_LAYOUT=4lan bash
```

Editar MACs y operador:

```bash
sudo nano /etc/tc-net-cert/config.yaml
```

Colocar `supabase.env` (HQ):

```bash
sudo install -m 600 supabase.env /root/.config/tc-net-cert/supabase.env
```

Panel: `http://127.0.0.1:8080/`

---

## 2. Instalación online — PC nueva 8 LAN

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-online.sh | \
  sudo env TC_NET_CERT_TAG=v1.3.3 TC_NET_CERT_LAYOUT=8lan bash
```

Asignar puertos detectados (o validar los existentes):

```bash
sudo /opt/tc-net-cert/venv/bin/python3 /opt/tc-net-cert/scripts/configure-8lan.py --yes
```

(`configure-8lan.py` también queda en el tarball del tag; se copia a `/opt/tc-net-cert/scripts/` con el wheel vía `apply-update.sh` post-1.3.3, o manualmente desde el repo.)

---

## 3. Instalación online — detección automática 4/8 LAN

Omite `TC_NET_CERT_LAYOUT` (o usa `auto`):

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-online.sh | \
  sudo env TC_NET_CERT_TAG=v1.3.3 bash
```

Heurística: ≥8 interfaces Ethernet → plantilla **8lan**; si no, **4lan** (`provision/install-station.sh`).

---

## 4. Kit USB / offline (misma lógica)

```bash
bash scripts/build-usb-kit.sh
# En la estación:
sudo TC_NET_CERT_LAYOUT=8lan bash /ruta/kit/provision/install-station.sh
```

Solo actualizar software (conserva `config.yaml`):

```bash
sudo bash /ruta/kit/provision/actualizar-offline.sh
```

---

## 5. Reparación OTA / SHA-256

Diagnóstico:

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/repair-station-ota.sh | \
  sudo env TC_NET_CERT_RAW_BRANCH=release/1.3.3 bash -s -- --diagnose
```

Piloto **1.3.3** (LAB-005 / manifest con SHA `ce4adc…`):

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/repair-station-ota.sh | \
  sudo env TC_NET_CERT_RAW_BRANCH=release/1.3.3 bash -s -- --apply-pilot-133
```

Verificación manual del wheel (misma URL que el panel):

```bash
sudo bash /opt/tc-net-cert/scripts/download-release-wheel.sh \
  "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.3/tc_net_cert-1.3.3-py3-none-any.whl" \
  ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9 \
  /tmp/tc_net_cert-1.3.3-py3-none-any.whl
echo "ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9  /tmp/tc_net_cert-1.3.3-py3-none-any.whl" | sha256sum -c -
```

Aplicar wheel local:

```bash
sudo /opt/tc-net-cert/scripts/apply-update.sh /tmp/tc_net_cert-1.3.3-py3-none-any.whl \
  ce4adc4224cc37193885a82bf25daa21e28086d254a391f065476598f29d97c9
```

---

## 6. Bancos A/B — remapeo e intercambio

Remapear solo banco A (LAN1–4) o B (LAN5–8):

```bash
sudo bash /opt/tc-net-cert/scripts/remap-bench.sh A
# o
sudo bash /opt/tc-net-cert/scripts/remap-bench.sh B
```

Equivalente CLI:

```bash
sudo /opt/tc-net-cert/venv/bin/python3 -m tc_net_cert.config.station_ports \
  --config /etc/tc-net-cert/config.yaml --bench A --yes
```

**Intercambiar bancos A ↔ B** (MAC LAN1–4 ↔ LAN5–8), sin redescubrir NICs:

```bash
sudo /opt/tc-net-cert/venv/bin/python3 /opt/tc-net-cert/scripts/configure-8lan.py --swap
```

Simulación:

```bash
sudo /opt/tc-net-cert/venv/bin/python3 /opt/tc-net-cert/scripts/configure-8lan.py --swap --dry-run
```

Cada operación crea respaldo `config.yaml.bak-YYYYMMDD-HHMMSS` junto al config.

---

## 7. Diagnóstico y recuperación

Informe post-instalación (solo lectura):

```bash
sudo /opt/tc-net-cert/venv/bin/python3 -m tc_net_cert.diagnostics.install_verify
```

Panel lento (1.3.3 — **no** parchear `runs.py` si el chequeo pasa):

```bash
sudo /opt/tc-net-cert/venv/bin/python3 /opt/tc-net-cert/scripts/fix-panel-slow.py
```

Reinicio solo del certificador:

```bash
sudo systemctl restart tc-net-cert-web.service
```

Doctor CLI:

```bash
sudo /opt/tc-net-cert/venv/bin/tc-net-cert doctor
```

Registro de estación/herramienta tras cambio de `station` en config:

```bash
sudo /opt/tc-net-cert/venv/bin/python3 -c "
from pathlib import Path
from tc_net_cert.config.loader import default_config_path, load_config
from tc_net_cert.config.station_provision import provision_station
from tc_net_cert.config.remote_sync import get_or_register_tool_identity, resolve_country_code
from tc_net_cert.version import __version__
env = Path('/root/.config/tc-net-cert/supabase.env')
cfg_path = default_config_path()
print(provision_station(config_path=cfg_path, env_path=env))
cfg, _ = load_config(cfg_path)
print(get_or_register_tool_identity(
    station_id=cfg.station,
    country_code=resolve_country_code(cfg.station),
    installed_version=__version__,
    mac_host=cfg.management_mac,
    env_path=env,
))
"
```

---

## 8. Validación identidad y sincronización

```bash
cat /var/lib/tc-net-cert/station_identity.json
cat /var/lib/tc-net-cert/tool_identity.json
grep -E '^station:|management_mac:' /etc/tc-net-cert/config.yaml
/opt/tc-net-cert/venv/bin/tc-net-cert version
```

En Supabase (SQL Editor), herramienta de la PC:

```sql
select tool_number, station_id, mac_host, installed_version
from public.lab_tools
where mac_host = lower(replace('AA:BB:CC:DD:EE:FF', '-', ':'));
```

Última corrida con contrato ERP:

```sql
select run_id, station, tool_number, kind,
       (report_json ? 'certificate_sheet') as con_sheet,
       octet_length(coalesce(report_json::text,'')) as json_bytes,
       recorded_at
from public.ont_runs
where station = 'LAB-005'
order by recorded_at desc
limit 3;
```

---

## Referencias

| Documento | Contenido |
|-----------|-----------|
| `docs/INSTALL-ONLINE.md` | Variables `install-online.sh` |
| `docs/INSTALAR-UBUNTU.md` | Ubuntu / layouts |
| `docs/STATION-REGISTRY.md` | `LAB-NNN` / Supabase |
| `docs/PILOT-OTA-1.3.3.md` | Piloto y manifiesto |
| `docs/FINAL-FREEZE-1.3.3.md` | Alcance congelado |
| `scripts/repair-station-ota.sh` | Reparación OTA |
| `scripts/validate-fleet-release.sh` | Manifiesto flota (HQ) |

Tras **PASS** piloto: utilidades en **`main`** y promoción de `release/fleet-manifest.json` (no antes).