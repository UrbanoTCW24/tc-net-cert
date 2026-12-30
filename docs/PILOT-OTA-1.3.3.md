# Piloto OTA 1.3.1 → 1.3.3

No activa `release/fleet-manifest.json` en `main` hasta `TC_NET_CERT_OTA_UPDATE_PASS`.

## 0. Transición desde 1.3.1 (script OTA viejo)

El panel **1.3.1** no incluye validación de wheel ni `tc_net_cert/ota` en el wheel. **Antes** del primer OTA remoto:

```bash
# En la estación Ubuntu (sudo)
export TC_NET_CERT_RAW_BRANCH=release/1.3.3
curl -fsSL "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/repair-station-ota.sh" | sudo bash -s -- --apply-pilot-133
```

Eso: baja `apply-update.sh` 1.3.3, verifica SHA del manifiesto piloto, instala el wheel y **sincroniza scripts OTA** desde el wheel instalado.

Alternativa solo comprobar red (sin instalar):

```bash
bash scripts/verify-pilot-prerelease.sh
```

## Manifiesto piloto (panel ya en ≥1.3.3)

En `supabase.env` de la estación piloto (modo 600):

```ini
release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot-1.3.3.json

Si GitHub raw aún sirve SHA viejo (caché), fijar temporalmente el commit del fix OTA:

`release_manifest_url=https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/f7d91f6/release/fleet-manifest.pilot-1.3.3.json`
```

Usar el **draft/pre-release** de GitHub en `url` del manifiesto cuando el wheel aún no esté en release publicado (solo piloto).

## Controles OTA

| # | Control | Evidencia |
|---|---------|-----------|
| 1 | Prerelease alcanzable | `verify-pilot-prerelease.sh` OK |
| 2 | Panel detecta 1.3.3 | `update_offer.json` |
| 3 | Log «SHA256 verificado (tc_net_cert-1.3.3-…)» | `last-update.log` |
| 4 | Wheel descargado con nombre canónico, no `update.whl` | log apply-update |
| 5 | `apply-update.sh` actualizado en `/opt/.../scripts/` | `diff` vs `tc_net_cert/ota` |
| 6 | Reinicio servicio | systemd |
| 7 | Config / identidad / historial | backup + APIs identity |
| 8 | `tc-net-cert version` → 1.3.3 | CLI |

## Instalación manual (fallback)

```bash
curl -fsSL -o /tmp/tc_net_cert-1.3.3-py3-none-any.whl "<url Release>"
echo "<sha256>  /tmp/tc_net_cert-1.3.3-py3-none-any.whl" | sha256sum -c -
sudo /opt/tc-net-cert/scripts/apply-update.sh /tmp/tc_net_cert-1.3.3-py3-none-any.whl <sha256>
```

## Certificación funcional (post-OTA)

Ver matriz en `docs/RELEASE-1.3.3.md` (ONT/EMTA, `ont_runs.report_json`, PDF TC-ERP, sync idempotente).