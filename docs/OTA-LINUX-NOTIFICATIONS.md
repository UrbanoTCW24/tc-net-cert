# Notificaciones OTA en estaciones Linux (tc-net-cert)

Mecanismo único: **`fleet-manifest.json`** en GitHub + panel local (`release_sync` + `apply-update.sh`). Sin sistema paralelo.

## Cuándo se consulta el manifiesto

| Evento | Implementación |
|--------|----------------|
| Inicio de `tc-net-cert-web` | `check_release_background()` en `serve()` |
| Abrir / recargar panel | `checkSoftwareUpdateOnLoad()` |
| Volver al foco del navegador | `visibilitychange` → consulta (con debounce servidor 45 s) |
| Cada 5 minutos | `setInterval` en el panel |
| Botón «Buscar actualización» | `?force=1` (omite debounce) |

Sin Internet: fallo silencioso; certificaciones locales continúan. Caché en `/var/lib/tc-net-cert/update_offer.json`.

## UI operador (v1.3.2+)

- Pastilla **«Nueva X.Y.Z»** mientras haya actualización pendiente.
- Banner amarillo persistente.
- Diálogo **NUEVA ACTUALIZACIÓN DISPONIBLE** con versión instalada, nueva versión y texto del manifiesto (`note`).
- **Actualizar ahora** / **Recordar más tarde** (4 h, `sessionStorage`).
- Prueba activa: mensaje *«Finalice las pruebas activas antes de actualizar.»*

## Instalación desde el panel

1. Comprueba banco libre (`/api/status`, `running`).
2. Bloquea nuevas corridas (`/run/tc-net-cert/updating` durante `apply-update.sh`).
3. Descarga wheel, **valida SHA256** si viene en el manifiesto.
4. `apply-update.sh` → `pip install` → reinicia `tc-net-cert-web`.
5. Recarga panel (~12 s).

Fallo: rollback automático al wheel de la versión anterior en GitHub Releases (si existía `tc-net-cert` instalado). Config y mediciones no se tocan.

## Compatibilidad hacia atrás

| Versión instalada | Detecta manifiesto más nuevo | Instala desde UI |
|-------------------|------------------------------|------------------|
| **1.2.0** | Sí (manifest + botón básico) | Sí, si existe `apply-update.sh` |
| **1.3.0 / 1.3.1** | Sí; carga inicial y botón | Sí; puede faltar modal / 5 min / SHA256 |
| **1.3.2** | Completo (este documento) | Completo |

Todas pueden recibir **1.3.2** cuando `fleet-manifest.json` en `main` anuncie `1.3.2` y exista Release con wheel.

## Publicación HQ (sin activar antes del piloto)

1. Piloto LAB-002 con **v1.3.2-rc.1**.
2. Merge PR → Release **v1.3.2** + wheel + SHA256.
3. **Después** actualizar `release/fleet-manifest.json` en `main`.
4. Estaciones con banco libre: aviso en panel → **Actualizar ahora**.

No modifica TC-ERP ni tablas Supabase ERP.