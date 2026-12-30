# Release 1.3.4 — Auto LAN provisioning hotfix

**No reemplaza** el artefacto GitHub `v1.3.3`; publicar como **`v1.3.4`** separado.

## Problema

Estaciones 8 LAN quedaban con solo banco A (4 puertos) tras install/Remapear: se conservaba plantilla 4 LAN aunque hubiera 8 NIC físicas.

## Cambios

- `network/discovery.py` — `ip -j link` + sysfs; PCI; orden determinista.
- `config/station_ports.py` — expansión 4→8, merge de puertos, inventario, recuperación namespaces.
- Panel — `/api/ports/inventory`, remapeo con detalle.
- `install-station.sh` — autoconfig LAN post-plantilla (sin re-ejecutar en cada reinicio).

## Estación 8 LAN (tras OTA 1.3.4)

```bash
sudo TC_NET_CERT_LAYOUT=8lan /opt/tc-net-cert/venv/bin/python3 -m tc_net_cert.config.station_ports \
  --config /etc/tc-net-cert/config.yaml --yes --layout 8lan
```

O en panel: **Remapear LAN1–LAN8**.

Dictamen: `artifacts/certification/TC_NET_CERT_AUTO_LAN_PROVISIONING_PASS.md`