# Piloto OTA 1.3.1 → 1.3.3

No activa `release/fleet-manifest.json` en `main` hasta `TC_NET_CERT_OTA_UPDATE_PASS`.

## Manifiesto piloto

En `supabase.env` de la estación piloto (modo 600):

```ini
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot-1.3.3.json
```

Tras merge/publicación, sustituir rama `release/1.3.3` por `main` si el manifiesto se promueve allí.

## Controles OTA (matriz §7–8)

| # | Control | Evidencia |
|---|---------|-----------|
| 1 | Panel «Buscar actualización» detecta 1.3.3 | captura + `update_offer.json` |
| 2 | SHA-256 coincide con manifiesto piloto | log `last-update.log` «SHA256 verificado» |
| 3 | `systemctl restart tc-net-cert-web` | log apply-update |
| 4 | `config.yaml` y corridas en `/var/lib` intactos | diff backup |
| 5 | Mismo `station_code` / `tool_number` | API `/api/tool/identity` |
| 6 | `tc-net-cert version` → 1.3.3 | CLI |

## Instalación manual (si OTA falla)

```bash
curl -fsSL -o /tmp/tc_net_cert-1.3.3-py3-none-any.whl \
  "<url del GitHub Release v1.3.3>"
echo "<sha256 del release>  /tmp/tc_net_cert-1.3.3-py3-none-any.whl" | sha256sum -c -
sudo /opt/tc-net-cert/scripts/apply-update.sh /tmp/tc_net_cert-1.3.3-py3-none-any.whl <sha256>
```