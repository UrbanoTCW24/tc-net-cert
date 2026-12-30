# Piloto OTA 1.3.4

## Estaciones piloto (`supabase.env`)

```bash
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot-1.3.4.json
```

Tras commit del manifiesto en GitHub, **Buscar actualización** debe ofrecer **1.3.4**.

## Reparación rápida (Ubuntu)

```bash
export TC_NET_CERT_PILOT_MANIFEST_URL=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot-1.3.4.json
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/repair-station-ota.sh | \
  sudo env TC_NET_CERT_RAW_BRANCH=release/1.3.3 bash -s -- --apply-pilot-134
```

## Verificación pública (sin auth)

```bash
curl -fsSL -o /tmp/tc.wheel \
  "https://github.com/UrbanoTCW24/tc-net-cert/releases/download/v1.3.4/tc_net_cert-1.3.4-py3-none-any.whl"
echo "6ef0843796d590c799b2b2821fb194f628a8080191675d3b0906d018d9ab0cbb  /tmp/tc.wheel" | sha256sum -c -
```

## Post-OTA en 8 LAN

Panel → **Remapear LAN1–LAN8** o:

```bash
sudo TC_NET_CERT_LAYOUT=8lan /opt/tc-net-cert/venv/bin/python3 -m tc_net_cert.config.station_ports \
  --config /etc/tc-net-cert/config.yaml --yes --layout 8lan
```