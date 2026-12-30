# OTA v1.3.8 — publicación piloto

**Tag:** `v1.3.8` (alinear con `package-overlay/tc_net_cert/version.py`)

**Contenido release:**
- Estabilidad agente Fleet (`ensure-fleet-systemd`, timer post-OTA)
- LAN autodetect/remap unificado (`station_remap`, panel + Fleet)
- `management_mac` inferida para registro TOOL
- Telemetría LAN en heartbeat / `fleet-post-check`
- OTA skip si versión ya instalada; sin bloqueo agente post-OTA

**Tras CI Release:** completar SHA-256 y URL del wheel desde `release/fleet-manifest.pilot.json`.