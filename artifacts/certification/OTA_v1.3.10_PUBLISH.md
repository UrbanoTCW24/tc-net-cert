# OTA v1.3.10 — corrección del agente Fleet

**Estado:** preparada en local, sin publicar.
**SHA-256:** `e1a6363693db75fe50f01005ff1bcaa1bff305f02e6fcb18265b30703779458a`

## Corrige (defectos de 1.3.9)

- `ota_update` remoto fallaba siempre (`UnboundLocalError`).
- Las excepciones del agente dejaban la orden en `leased`, sin error en HQ.
- El wheel llevaba los scripts con CRLF; Bash en Ubuntu los rechaza.

## Publicación (orden obligatorio)

1. Commit de la versión, sin subir todavía `release/fleet-manifest.pilot.json`.
2. Tag `v1.3.10` y release en GitHub con el wheel de `dist/`.
3. Descargar el wheel público y comprobar el SHA-256.
4. Subir el manifiesto a `release/1.3.3`: desde ese momento todo OTA de Fleet va a 1.3.10.
5. `fleet_sync_modules` en LAB-006: su `apply-update.sh` tiene CRLF y el agente nuevo lo limpia. Si falla con el agente 1.3.9 original (su script de sync también tiene CRLF), hay que reparar en la estación con `fleet-comm-unblock.sh` descargado de GitHub.
6. OTA en LAB-006 y comprobar 1.3.10 en el heartbeat.
7. OTA en LAB-005 solo con autorización HQ (estación protegida).
