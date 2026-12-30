# OTA — qué preserva `apply-update.sh`

Actualización desde el panel (**Buscar actualización → Actualizar**) ejecuta  
`/opt/tc-net-cert/scripts/apply-update.sh` (wheel vía pip).

## Se conserva (no los modifica el script)

| Recurso | Ubicación |
|---------|-----------|
| Estación `LAB-NNN` | `/etc/tc-net-cert/config.yaml`, `station_identity.json` |
| Herramienta `TOOL-NNN` | `tool_identity.json`, Supabase `lab_tools` |
| MAC administración | `config.yaml` `management_mac` |
| Puertos / bancos A-B | `config.yaml` `ports`, `benches` |
| Credenciales | `/root/.config/tc-net-cert/supabase.env` |
| URL OTA piloto | `release_manifest_url` en `supabase.env` (**no se borra**) |
| Historial local | `/var/lib/tc-net-cert/runs/` |
| Certificaciones no enviadas | Carpetas `TC-*` locales |

## Cambia

- Wheel en `/opt/tc-net-cert/venv`
- Scripts en `/opt/tc-net-cert/scripts/` (sincronizados desde el wheel)
- Reinicio de `tc-net-cert-web.service`

## Prueba de aceptación (estación existente)

1. Anotar `config.yaml`, `station_identity.json`, último `TC-NNNN`.
2. **Buscar actualización** → **Actualizar** (sin cambiar `supabase.env`).
3. Comprobar mismos IDs y `runs/` intactos; versión nueva en panel.