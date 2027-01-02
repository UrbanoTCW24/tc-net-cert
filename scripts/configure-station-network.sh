#!/usr/bin/env bash
# Configura red de una estacion Ubuntu TC-LAB nueva o existente (sin MACs ni claves hardcodeadas):
#   1. Fija la Ethernet de administracion (TC-ADMIN-ETH, metrica 100, ruta default unica).
#   2. Limpia perfiles Ethernet duplicados/antiguos de NetworkManager.
#   3. Autodetecta 4 u 8 Ethernet fisicas de certificacion (agrupadas por tarjeta PCIe/USB),
#      actualiza /etc/tc-net-cert/config.yaml y crea perfiles limpios TC-LAB-LAN1..LAN8
#      (DHCP automatico con never-default=yes y metrica 50000 para no tocar el Internet).
#   4. Libera el radio Wi-Fi para pruebas DUT 2.4/5 GHz (opcional --keep-wifi).
#   5. Valida conectividad local (:8080) y conexion con TC-LAB Fleet Central.
#
# Uso en PC nueva:
#   curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/configure-station-network.sh | sudo bash
#
# Opciones:
#   --admin-mac AA:BB:CC:DD:EE:FF   Forzar MAC de la Ethernet administrativa
#   --layout auto|4lan|8lan         Layout de bancos (defecto: auto)
#   --swap                          Intercambiar Banco A <-> Banco B (en 8 LAN)
#   --keep-wifi                     No desconectar Wi-Fi
#   --skip-fleet-check              Omitir validacion de TC-LAB Fleet Central
#   --dry-run                       Solo mostrar deteccion sin aplicar cambios
set -euo pipefail
export LC_ALL=C

ADMIN_MAC=""
LAYOUT="${TC_NET_CERT_LAYOUT:-auto}"
SWAP=0
KEEP_WIFI=0
SKIP_FLEET=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --admin-mac)
            ADMIN_MAC="${2:-}"
            shift 2
            ;;
        --layout)
            LAYOUT="${2:-auto}"
            shift 2
            ;;
        --swap)
            SWAP=1
            shift
            ;;
        --keep-wifi)
            KEEP_WIFI=1
            shift
            ;;
        --skip-fleet-check)
            SKIP_FLEET=1
            shift
            ;;
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        -h|--help)
            sed -n '2,22p' "$0"
            exit 0
            ;;
        *)
            echo "Opcion desconocida: $1" >&2
            exit 2
            ;;
    esac
done

PREFIX="${TC_NET_CERT_PREFIX:-/opt/tc-net-cert}"
VENV_PY="${PREFIX}/venv/bin/python3"
PY_BIN="${VENV_PY}"
[[ -x "${PY_BIN}" ]] || PY_BIN="python3"
CFG_PATH="${TC_NET_CERT_CONFIG:-/etc/tc-net-cert/config.yaml}"
ENV_FILE="${TC_NET_CERT_SUPABASE:-/root/.config/tc-net-cert/supabase.env}"

log() { printf '[configure-station-net] %s\n' "$*"; }
die() { log "ERROR: $*"; exit 1; }

if [[ "${DRY_RUN}" -eq 0 && "${EUID}" -ne 0 ]]; then
    die "Ejecuta con sudo (o usa --dry-run para solo inspeccionar)."
fi

command -v nmcli >/dev/null 2>&1 || die "Falta nmcli (NetworkManager)."
command -v ip >/dev/null 2>&1 || die "Falta comando ip (iproute2)."

# Paso 1: detectar topologia fisica (admin Ethernet + tarjetas LAN de prueba)
PLAN_JSON="$(mktemp)"
trap 'rm -f "${PLAN_JSON}"' EXIT

"${PY_BIN}" - "${CFG_PATH}" "${ADMIN_MAC}" "${LAYOUT}" "${SWAP}" >"${PLAN_JSON}" <<'PY'
import json
import os
import re
import subprocess
import sys
from pathlib import Path

cfg_path = Path(sys.argv[1])
forced_admin = (sys.argv[2] or "").strip().lower()
layout_arg = (sys.argv[3] or "auto").strip().lower()
swap = sys.argv[4] == "1"

existing_mgmt = ""
if cfg_path.is_file():
    try:
        import yaml
        raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        existing_mgmt = str((raw.get("network") or {}).get("management_mac") or raw.get("management_mac") or "").strip().lower()
    except Exception:
        pass

# Ruta default actual (para identificar la Ethernet administrativa si no se especifico)
default_devs = []
try:
    out = subprocess.check_output(["ip", "-j", "route", "show", "default"], text=True, timeout=5)
    routes = json.loads(out or "[]")
    routes.sort(key=lambda r: int(r.get("metric") or 0))
    default_devs = [str(r.get("dev") or "") for r in routes if r.get("dev")]
except Exception:
    pass

# Descubrir todas las Ethernet fisicas (excluye loopback, wifi, virtuales/bridges/docker)
net_root = Path("/sys/class/net")
nics = []
for entry in sorted(net_root.iterdir()):
    name = entry.name
    if name == "lo" or not entry.is_dir():
        continue
    if (entry / "wireless").exists() or (entry / "phy80211").exists():
        continue
    dev_link = entry / "device"
    if not dev_link.exists():
        continue
    try:
        mac = (entry / "address").read_text(encoding="utf-8").strip().lower()
    except OSError:
        continue
    if not re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", mac) or mac == "00:00:00:00:00:00":
        continue
    try:
        carrier = (entry / "carrier").read_text(encoding="utf-8").strip() == "1"
    except OSError:
        carrier = False
    try:
        oper = (entry / "operstate").read_text(encoding="utf-8").strip().lower()
    except OSError:
        oper = "unknown"
    real_dev = os.path.realpath(dev_link)
    # Agrupar por tarjeta PCIe endpoint (0000:01:00.0 -> 0000:01:00, port 0) o bus USB
    pci_matches = re.findall(r"([0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2})\.([0-9a-f])", real_dev, re.I)
    if pci_matches:
        group_key = f"pci:{pci_matches[-1][0].lower()}"
        port_idx = int(pci_matches[-1][1], 16)
    else:
        group_key = f"bus:{Path(real_dev).parent.name}"
        port_idx = 0
    nics.append({
        "iface": name,
        "mac": mac,
        "carrier": carrier,
        "operstate": oper,
        "group": group_key,
        "port_idx": port_idx,
        "dev": real_dev,
    })

if not nics:
    raise SystemExit("No se detectaron interfaces Ethernet fisicas.")

# Contar puertos por tarjeta fisica (una tarjeta single-port integrada suele ser la de gestion)
group_counts = {}
for n in nics:
    group_counts[n["group"]] = group_counts.get(n["group"], 0) + 1

admin = None
if forced_admin:
    admin = next((n for n in nics if n["mac"] == forced_admin), None)
    if admin is None:
        raise SystemExit(f"No se encontro Ethernet con --admin-mac {forced_admin}")
if admin is None and existing_mgmt:
    admin = next((n for n in nics if n["mac"] == existing_mgmt), None)
if admin is None:
    for d in default_devs:
        cand = next((n for n in nics if n["iface"] == d), None)
        if cand is not None:
            admin = cand
            break
if admin is None:
    # Preferir puerto unico integrado con carrier, luego puerto unico integrado, luego cualquier link activo
    singles_up = [n for n in nics if group_counts[n["group"]] == 1 and n["carrier"]]
    singles = [n for n in nics if group_counts[n["group"]] == 1]
    linked = [n for n in nics if n["carrier"]]
    admin = (singles_up or singles or linked or [nics[0]])[0]

bench_candidates = [n for n in nics if n["mac"] != admin["mac"]]

# Agrupar por tarjeta fisica, manteniendo puertos de la misma tarjeta juntos
groups = {}
for n in bench_candidates:
    groups.setdefault(n["group"], []).append(n)
for g in groups.values():
    g.sort(key=lambda x: (x["port_idx"], x["iface"]))

# Ordenar tarjetas: primero tarjetas multi-puerto (>=4), por nombre de bus
ordered_groups = sorted(
    groups.items(),
    key=lambda kv: (0 if len(kv[1]) >= 4 else 1, kv[0]),
)

ordered_bench = []
if len(ordered_groups) >= 2 and len(ordered_groups[0][1]) == 4 and len(ordered_groups[1][1]) == 4:
    card_a = ordered_groups[0][1]
    card_b = ordered_groups[1][1]
    if swap:
        card_a, card_b = card_b, card_a
    ordered_bench = card_a + card_b
else:
    for _gk, items in ordered_groups:
        ordered_bench.extend(items)
    if swap and len(ordered_bench) >= 8:
        ordered_bench = ordered_bench[4:8] + ordered_bench[0:4]

if layout_arg == "4lan":
    ordered_bench = ordered_bench[:4]
elif layout_arg == "8lan":
    ordered_bench = ordered_bench[:8]
else:
    ordered_bench = ordered_bench[:8] if len(ordered_bench) >= 8 else ordered_bench[:4]

final_layout = "8lan" if len(ordered_bench) >= 8 else f"{len(ordered_bench)}lan"

plan = {
    "admin": admin,
    "layout": final_layout,
    "bench_ports": [
        {"port": f"LAN{i}", "iface": n["iface"], "mac": n["mac"], "carrier": n["carrier"], "group": n["group"]}
        for i, n in enumerate(ordered_bench, start=1)
    ],
}
print(json.dumps(plan, ensure_ascii=False, indent=2))
PY

log "Topologia detectada:"
"${PY_BIN}" - "${PLAN_JSON}" <<'PY'
import json, sys
p = json.load(open(sys.argv[1], encoding="utf-8"))
a = p["admin"]
print(f"  ADMIN  -> {a['iface']} ({a['mac']}) carrier={a['carrier']}")
for item in p["bench_ports"]:
    print(f"  {item['port']:<6} -> {item['iface']} ({item['mac']}) [{item['group']}] carrier={item['carrier']}")
print(f"  Layout -> {p['layout']} ({len(p['bench_ports'])} puertos de prueba)")
PY

if [[ "${DRY_RUN}" -eq 1 ]]; then
    log "Modo --dry-run: no se aplicaron cambios."
    exit 0
fi

ADMIN_IFACE="$("${PY_BIN}" -c "import json; print(json.load(open('${PLAN_JSON}'))['admin']['iface'])")"
ADMIN_MAC_FINAL="$("${PY_BIN}" -c "import json; print(json.load(open('${PLAN_JSON}'))['admin']['mac'])")"
ADMIN_MAC_UPPER="$(echo "${ADMIN_MAC_FINAL}" | tr '[:lower:]' '[:upper:]')"

# Paso 2: limpiar perfiles Ethernet viejos/duplicados (sin tocar perfiles Wi-Fi)
log "[1/5] Limpiando perfiles Ethernet duplicados de NetworkManager..."
mapfile -t ETH_UUIDS < <(nmcli -t -f UUID,TYPE connection show | awk -F: '$2=="802-3-ethernet"{print $1}')
if [[ "${#ETH_UUIDS[@]}" -gt 0 ]]; then
    "${PY_BIN}" - "${ETH_UUIDS[@]}" <<'PY'
from pathlib import Path
import sys
uuids = set(sys.argv[1:])
removed = 0
netplan = Path("/etc/netplan")
if netplan.is_dir():
    for uid in uuids:
        f = netplan / f"90-NM-{uid}.yaml"
        if f.is_file():
            f.unlink()
            removed += 1
for folder in (
    Path("/etc/NetworkManager/system-connections"),
    Path("/run/NetworkManager/system-connections"),
):
    if not folder.is_dir():
        continue
    for f in folder.iterdir():
        if not f.is_file():
            continue
        try:
            txt = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if any(f"uuid={uid}" in txt for uid in uuids):
            f.unlink()
            removed += 1
print(f"      Archivos Ethernet antiguos eliminados: {removed}")
PY
    nmcli connection reload
    mapfile -t REM_UUIDS < <(nmcli -t -f UUID,TYPE connection show | awk -F: '$2=="802-3-ethernet"{print $1}')
    if [[ "${#REM_UUIDS[@]}" -gt 0 ]]; then
        nmcli connection delete "${REM_UUIDS[@]}" >/dev/null 2>&1 || true
    fi
fi

# Paso 3: crear perfil limpio TC-ADMIN-ETH fijado por MAC (metrica 100, default route)
log "[2/5] Configurando Ethernet administrativa TC-ADMIN-ETH -> ${ADMIN_IFACE} (${ADMIN_MAC_UPPER})..."
ip addr flush dev "${ADMIN_IFACE}" 2>/dev/null || true
nmcli connection add \
    type ethernet \
    con-name "TC-ADMIN-ETH" \
    802-3-ethernet.mac-address "${ADMIN_MAC_UPPER}" \
    ipv4.method auto \
    ipv4.never-default no \
    ipv4.route-metric 100 \
    ipv6.method auto \
    connection.autoconnect yes \
    connection.autoconnect-priority 100 >/dev/null
nmcli connection up "TC-ADMIN-ETH" >/dev/null

if [[ "${KEEP_WIFI}" -eq 0 ]]; then
    log "[3/5] Desactivando autoconexion Wi-Fi y liberando radio para pruebas DUT..."
    mapfile -t WIFI_UUIDS < <(nmcli -t -f UUID,TYPE connection show | awk -F: '$2=="802-11-wireless"{print $1}')
    for uid in "${WIFI_UUIDS[@]}"; do
        [[ -n "${uid}" ]] || continue
        nmcli connection modify uuid "${uid}" connection.autoconnect no >/dev/null 2>&1 || true
    done
    mapfile -t WIFI_DEVS < <(nmcli -t -f DEVICE,TYPE,STATE device status | awk -F: '$2=="wifi" && $3=="connected"{print $1}')
    for wdev in "${WIFI_DEVS[@]}"; do
        nmcli device disconnect "${wdev}" >/dev/null 2>&1 || true
    done
else
    log "[3/5] --keep-wifi activo: se conserva el estado actual del Wi-Fi."
fi

# Paso 4: actualizar /etc/tc-net-cert/config.yaml y crear perfiles TC-LAB-LAN1..LAN8
log "[4/5] Actualizando ${CFG_PATH} y creando perfiles TC-LAB-LAN* (never-default, metrica 50000)..."
"${PY_BIN}" - "${CFG_PATH}" "${PLAN_JSON}" <<'PY'
import json, shutil, subprocess, sys
from pathlib import Path
import yaml

cfg_path = Path(sys.argv[1])
plan = json.load(open(sys.argv[2], encoding="utf-8"))
admin_mac = plan["admin"]["mac"].lower()
bench_ports = plan["bench_ports"]

if cfg_path.is_file():
    backup = cfg_path.with_suffix(".yaml.bak")
    shutil.copy2(cfg_path, backup)
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
else:
    data = {"schema_version": "1.0.0", "safe_mode": True}

net = data.setdefault("network", {})
if isinstance(net, dict):
    net["mode"] = net.get("mode") or "dhcp"
    net["management_mac"] = admin_mac
data.pop("management_mac", None)

data["ports"] = {item["port"]: {"mac": item["mac"].lower()} for item in bench_ports}

names = [item["port"] for item in bench_ports]
pairs = []
if {"LAN1", "LAN3"}.issubset(names):
    pairs.append(["LAN1", "LAN3"])
if {"LAN2", "LAN4"}.issubset(names):
    pairs.append(["LAN2", "LAN4"])
if {"LAN5", "LAN7"}.issubset(names):
    pairs.append(["LAN5", "LAN7"])
if {"LAN6", "LAN8"}.issubset(names):
    pairs.append(["LAN6", "LAN8"])
if pairs:
    data["simultaneous_pairs"] = pairs

benches = {}
bank_a = [p for p in ("LAN1", "LAN2", "LAN3", "LAN4") if p in names]
bank_b = [p for p in ("LAN5", "LAN6", "LAN7", "LAN8") if p in names]
if bank_a:
    benches["A"] = {"label": "Banco A", "ports": bank_a}
if bank_b:
    benches["B"] = {"label": "Banco B", "ports": bank_b}
if benches:
    data["benches"] = benches

cfg_path.parent.mkdir(parents=True, exist_ok=True)
cfg_path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")

for item in bench_ports:
    con_name = f"TC-LAB-{item['port']}"
    subprocess.run(
        [
            "nmcli", "connection", "add",
            "type", "ethernet",
            "con-name", con_name,
            "802-3-ethernet.mac-address", item["mac"].upper(),
            "ipv4.method", "auto",
            "ipv4.never-default", "yes",
            "ipv4.route-metric", "50000",
            "ipv6.method", "ignore",
            "connection.autoconnect", "yes",
            "connection.autoconnect-priority", "10",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    if item["carrier"]:
        subprocess.run(["nmcli", "connection", "up", con_name], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"      OK {con_name} -> {item['iface']} ({item['mac']})")
PY

if systemctl list-unit-files tc-net-cert-web.service >/dev/null 2>&1; then
    systemctl restart tc-net-cert-web.service
fi

# Instalar/activar timer de sincronizacion en lote cada 2 horas (si el script existe)
SYNC_TIMER_SCRIPT=""
for cand in "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/install-sync-timer.sh" "${PREFIX}/scripts/install-sync-timer.sh"; do
    if [[ -f "${cand}" ]]; then
        SYNC_TIMER_SCRIPT="${cand}"
        break
    fi
done
if [[ -n "${SYNC_TIMER_SCRIPT}" ]]; then
    log "Activando sincronizacion por lotes cada 2 horas (tc-net-cert-sync.timer)..."
    bash "${SYNC_TIMER_SCRIPT}" || true
fi

# Paso 5: validacion integral (red + panel local + TC-LAB Fleet Central)
log "[5/5] Validando red, panel local y conexion con TC-LAB Fleet Central..."
echo ""
echo "=== RESUMEN DE RED ==="
ip -br addr show "${ADMIN_IFACE}"
echo "--- Ruta por defecto ---"
ip route show default
echo "--- Dispositivos NetworkManager ---"
nmcli device status
echo "--- Conectividad HTTPS (salida por Ethernet admin) ---"
if curl -sS -I --max-time 8 https://github.com | head -n 1; then
    echo "      Internet HTTPS: OK"
else
    echo "      AVISO: sin respuesta HTTPS"
fi

echo ""
echo "=== PANEL LOCAL (127.0.0.1:8080) ==="
if curl -sS -o /dev/null -w "      HTTP %{http_code} en %{time_total}s\n" --max-time 8 http://127.0.0.1:8080/; then
    true
else
    echo "      AVISO: panel local no respondio en :8080"
fi

if [[ "${SKIP_FLEET}" -eq 0 ]]; then
    echo ""
    echo "=== VALIDACION TC-LAB FLEET CENTRAL ==="
    if [[ ! -s "${ENV_FILE}" ]]; then
        echo "      PENDIENTE: falta ${ENV_FILE} (solicitalo a HQ para enrolar Fleet Central)."
    else
        FLEET_URL="$(grep -E '^fleet_central_url=' "${ENV_FILE}" 2>/dev/null | tail -n 1 | cut -d= -f2- | tr -d '[:space:]' || true)"
        echo "      supabase.env: presente"
        echo "      fleet_central_url: ${FLEET_URL:-NO CONFIGURADO}"
        if [[ -z "${FLEET_URL}" && -x "${PREFIX}/scripts/enroll-fleet-central.sh" ]]; then
            log "fleet_central_url ausente; ejecutando enroll-fleet-central.sh..."
            bash "${PREFIX}/scripts/enroll-fleet-central.sh" || true
        fi
        TIMER_STATE="$(systemctl is-active tc-net-cert-fleet-agent.timer 2>/dev/null || echo inactive)"
        echo "      tc-net-cert-fleet-agent.timer: ${TIMER_STATE}"
        if [[ -x "${VENV_PY}" ]]; then
            POLL_OUT="$(TC_NET_CERT_SUPABASE="${ENV_FILE}" "${VENV_PY}" -m tc_net_cert.fleet.central_poll 2>&1 || true)"
            "${VENV_PY}" - "${POLL_OUT}" <<'PY'
import json, sys
raw = sys.argv[1].strip()
try:
    line = [l for l in raw.splitlines() if l.strip().startswith("{")][-1]
    data = json.loads(line)
    print(f"      Fleet Central poll ok={data.get('ok')}")
    for step in data.get("steps") or []:
        if "register" in step:
            r = step["register"]
            print(f"      station_code={r.get('station_code')} tool_number={r.get('tool_number')} version={r.get('installed_version')} sync_ok={r.get('sync_ok')}")
        if "enroll" in step:
            print(f"      enroll ok={step['enroll'].get('ok')}")
        if "heartbeat" in step:
            hb = step["heartbeat"]
            print(f"      heartbeat ok={hb.get('ok')} telemetry_ok={hb.get('telemetry_ok')} target={hb.get('target_version')}")
except Exception:
    print("      Salida poll:", raw[:300])
PY
        fi
    fi
fi

log "Configuracion y validacion finalizadas."
