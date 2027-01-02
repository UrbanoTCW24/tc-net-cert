# Instalar TECHCORP LAB en una PC con Ubuntu

Guía única para PC nuevas. Instala siempre **la última versión publicada**, crea el panel local y registra la estación en Fleet Central.

> El `release/1.3.3` de los enlaces es el **nombre de la rama** de publicación, no la versión que se instala.

## 1. Antes de empezar

- **Ubuntu 24.04 o posterior.** En 22.04 no funciona: trae Python 3.10 y se necesita 3.12.
- **Instalación limpia de Ubuntu, no un disco clonado.** Dos PC clonadas comparten nombre y a veces identidad, y se confunden en Fleet.
- Internet y un usuario con `sudo`.
- El archivo **`supabase.env`**, que entrega HQ por un medio privado. Contiene credenciales: no lo suba a GitHub ni lo envíe por chat.

Ponga a cada PC un nombre propio (cambie `lab-007` por el que corresponda):

```bash
sudo hostnamectl set-hostname lab-007
```

## 2. Instalar

**Paso 1.** Prepare la PC:

```bash
sudo apt update && sudo apt install -y curl
```

**Paso 2.** Copie `supabase.env` a su sitio. Ajuste la ruta si no está en Descargas:

```bash
sudo install -D -m 600 ~/Descargas/supabase.env /root/.config/tc-net-cert/supabase.env
```

**Paso 3.** Instale. Tarda unos minutos:

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/install-lab-from-github.sh | sudo bash
```

Este único comando realiza de forma automática y limpia:
1. Instala la última versión publicada (`1.3.12` o superior) con verificación SHA-256.
2. Configura la **Ethernet administrativa** (`TC-ADMIN-ETH`, ruta default única y `management_mac` en `config.yaml`), crea perfiles limpios `TC-LAB-LAN1..LAN8` (`never-default=yes`) y deja el radio Wi-Fi libre para pruebas DUT.
3. Activa el timer de sincronización en lote cada 2 horas (`tc-net-cert-sync.timer`).
4. Enrola la estación en **TC-LAB Fleet Central** anclada por su `mac_host` (`LAB-NNN` / `TOOL-NNN`).

Debe terminar con `LISTO: LAB-NNN con versión X.Y.Z, enrolada en TC-LAB Fleet Central`. Después borre la copia de `supabase.env` de Descargas y del USB.

Variables opcionales:
- Forzar 4 u 8 LAN: `curl -fsSL … | sudo TC_NET_CERT_LAYOUT=8lan bash` (o `4lan`)
- Omitir auto-configuración de red: `curl -fsSL … | sudo TC_NET_CERT_SKIP_NET=1 bash`

## 3. Comprobar

En la PC:

```bash
/opt/tc-net-cert/venv/bin/pip show tc-net-cert | grep Version; systemctl is-active tc-net-cert-web.service tc-net-cert-fleet-agent.timer tc-net-cert-sync.timer; curl -s -o /dev/null -w "panel HTTP %{http_code}\n" http://127.0.0.1:8080/
```

Debe mostrar la versión (`1.3.12`), `active` tres veces (`web`, `fleet-agent`, `sync`) y `panel HTTP 200`.

En [Fleet Central](https://fleet-central-seven.vercel.app), en unos 5 minutos:

1. La estación aparece **ONLINE** con la misma versión.
2. Pulse **Diag**: debe quedar `completed` y sin error.

## 4. Configurar la estación

1. Abra `http://127.0.0.1:8080/` en esa PC y compruebe la estación (`LAB-NNN`), la herramienta (`TOOL-NNN`) y los puertos LAN.
2. Ponga el nombre del operador en `operator:`

   ```bash
   sudo nano /etc/tc-net-cert/config.yaml
   ```

3. Si los puertos no coinciden con los bancos, use **8 LAN** en Fleet Central, o en la PC:

   ```bash
   sudo /opt/tc-net-cert/venv/bin/python3 -m tc_net_cert.config.station_ports --config /etc/tc-net-cert/config.yaml --layout 8lan --yes
   ```

4. Las claves de los portales ONT/EMTA van en `/root/.config/tc-net-cert/portals.yaml`. Hay un ejemplo en [profiles/portals.example.yaml](../profiles/portals.example.yaml).
5. Aplique los cambios:

   ```bash
   sudo systemctl restart tc-net-cert-web.service
   ```

## 5. Actualizar después

**Desde Fleet Central, sin tocar la PC:** botón **OTA**, una sola vez, y esperar entre 2 y 5 minutos. No debe haber una certificación en curso.

| Botón | Para qué sirve |
|-------|----------------|
| **OTA** | Instala la última versión |
| **Sync** | Repara el agente de Fleet; no cambia la versión |
| **Diag** | Comprueba el estado de la estación |
| **ID** | Muestra la identidad de la estación (solo lectura) |
| **8 LAN** | Reasigna los puertos |
| **País / Cliente** | Cambia el país (`GUA`/`DOM`/`CR`) y cliente activo (`CLA`/`TIG`/`MOV`) remotamente (`set_station_context`) |
| **Permisos** | Habilita o revoca los permisos de trabajo de la estación remotamente (`set_tool_access`) |

Con varias estaciones, actualice primero una, compruebe que sigue estable y continúe con las demás. LAB-005 está protegida: requiere autorización de HQ.

## 6. Si algo falla

| Síntoma | Qué hacer |
|---------|-----------|
| `Falta …/supabase.env` | Repita el paso 2 de la instalación |
| `Se necesita Python 3.12` | Actualice a Ubuntu 24.04 o posterior |
| Se cortó Internet a mitad | Repita el paso 3: conserva la configuración |
| La estación sale OFFLINE o las órdenes dicen "Sin respuesta del agente" | Use la reparación de abajo |
| Un OTA o Sync sale `failed` | En Fleet, pulse el texto de la columna Error para ver el motivo |
| La versión es **1.3.9** o **1.3.10** | Use la reparación y luego OTA: esas dos versiones tienen fallos conocidos |
| Ubuntu avisa de memoria llena | Compruebe que la versión es 1.3.11 o posterior; si no, repare y actualice |

**Reparación del agente.** Primero pulse **Cancelar cola** en Fleet Central y después, en la PC:

```bash
curl -fsSL https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/scripts/fleet-comm-unblock.sh | sudo bash
```

Debe terminar con `Listo`. No cambia la versión, la identidad ni los resultados guardados.

**Registros para pedir ayuda** (no contienen contraseñas):

```bash
sudo tail -n 30 /var/lib/tc-net-cert/last-update.log; sudo tail -n 5 /var/log/tc-net-cert/fleet-poll.log | cut -c1-500
```

## 7. Para HQ: publicar una versión

1. Los cambios entran en `release/1.3.3`, con los tests en verde y la versión nueva en `version.py` y `CHANGELOG.md`.
2. Se sube el tag `vX.Y.Z` y **GitHub compila y publica**. No suba paquetes compilados a mano: así salió defectuosa la 1.3.9.
3. El mismo proceso actualiza el manifiesto. Desde ese momento, esta guía y el botón OTA usan la versión nueva sin editar nada.
