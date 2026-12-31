# OTA v1.3.10 — corrección del agente Fleet

**SHA-256:** el de `release/fleet-manifest.pilot.json`, que escribe el workflow Release.

## Corrige (defectos de 1.3.9)

- `ota_update` remoto fallaba siempre (`UnboundLocalError`).
- Las excepciones del agente dejaban la orden en `leased`, sin error en HQ.
- El wheel llevaba los scripts con CRLF; Bash en Ubuntu los rechaza.

## Publicación (orden obligatorio)

1. Push a `release/1.3.3` y tests en verde en Ubuntu.
2. Push del tag `v1.3.10`: el workflow Release compila el wheel en Linux, crea el release y comprueba el SHA-256 público.
3. El mismo workflow sube el manifiesto a `release/1.3.3`: desde ese momento todo OTA de Fleet va a 1.3.10.
4. No publicar a mano un wheel compilado en Windows (así salió el defecto de 1.3.9).
5. `fleet_sync_modules` en LAB-006: su `apply-update.sh` tiene CRLF y el agente nuevo lo limpia. Si falla con el agente 1.3.9 original (su script de sync también tiene CRLF), hay que reparar en la estación con `fleet-comm-unblock.sh` descargado de GitHub.
6. OTA en LAB-006 y comprobar 1.3.10 en el heartbeat.
7. OTA en LAB-005 solo con autorización HQ (estación protegida).
