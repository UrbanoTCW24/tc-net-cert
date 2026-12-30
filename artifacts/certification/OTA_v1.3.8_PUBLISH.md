# OTA v1.3.8 — publicación piloto

**Tag:** `v1.3.8` (alinear con `package-overlay/tc_net_cert/version.py`)

**Contenido release:**
- Estabilidad agente Fleet (`ensure-fleet-systemd`, timer post-OTA)
- LAN autodetect/remap unificado (`station_remap`, panel + Fleet)
- `management_mac` inferida para registro TOOL
- Telemetría LAN en heartbeat / `fleet-post-check`
- OTA skip si versión ya instalada; sin bloqueo agente post-OTA

| Campo | Valor |
|-------|--------|
| Release | https://github.com/UrbanoTCW24/tc-net-cert/releases/tag/v1.3.8 |
| Tag / `version.py` | `v1.3.8` / `1.3.8` |
| Wheel | `tc_net_cert-1.3.8-py3-none-any.whl` |
| SHA-256 | `9c84507bf0de4cf951b440c0a429c2a4bc5d16b8d7358bc131b6e0c36bb16f9f` |
| Manifiesto piloto | `release/fleet-manifest.pilot.json` (CI verificó descarga pública) |
| Commit release | `2845f67` |