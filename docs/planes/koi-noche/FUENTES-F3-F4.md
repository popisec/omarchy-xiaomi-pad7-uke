# Fuentes de F3 y F4 del koi (receta con fichero:línea) — 10-dic-2026

Investigación hecha **en el PC, solo lectura**, para `docs/planes/PLAN-KOI-NOCHE-20261210.md` (F3, F4, D1, D4). No se
tocó la tablet ni el widget. Rutas relativas a `capas/3-escritorio/shell/`; `P` = `omamobile-tablet/paquete`,
`K` = `omamobile-tablet/widgets/uke.koi`. Lo marcado **[HIPÓTESIS]** no se ha comprobado.

## 1. F3 — `omamobile-weather` con CIUDAD-EJEMPLO fijo y viento

### Qué lee y cómo decide el sitio
- Config: `~/.config/omamobile/weather.json` (`P/bin/omamobile-weather:70`). Con `"location": "fixed"` gana la config y
  **no se pregunta a GeoClue** (`resolve`, `:331-332`; `setting_place` `:190-203` acepta `latitude`/`longitude` numéricos).
  Fichero para la tablet (CIUDAD-EJEMPLO ≈ 40,42 N, −3,70 E; el script redondea a 0,01 en `forecast_url` `:381-382`):
  ```json
  {"latitude": 40.42, "longitude": -3.70, "unit": "C", "location": "fixed"}
  ```
  (No usar `omamobile-weather set CIUDAD-EJEMPLO`: escribe `{"city": ...}` sin `fixed` y entonces mandaría GeoClue si estuviera.)
- Salida: `~/.local/state/omamobile/weather.json` (`:73`), escrito atómico (tmp + `os.replace`, `:150-164`); hoy
  `{"at": ms, "temperature": int, "unit": "°C", "text": "Rain", "source": "setting"}` (`reading` `:387-394` + `:469`).
  Sin red: reintenta hasta 75 s y sale 0 dejando la lectura vieja (`:459-465`).
- `omamobile-weather show` (`:490-494`) imprime el sitio resuelto y la lectura: sirve para comprobar en la tablet.

### Timer: NO existe en el repo
- El docstring dice «Run by omamobile-weather.timer (at login and every 30 minutes)» y «the unit allows 150 s» (`:14`, `:84`),
  pero `P/systemd/` solo tiene `omamobile-cafeina.service` y la copia de upstream no trae el timer. KOI-T1 (`docs/informes/
  apps-escritorio/KOI-T1-ESTACIONES-20261206.md:31`) ya lo anotó: instalado sin temporizador ni lugar.
- Instalación de unidades: `P/omamobile-tablet:100-106` (`on`) instala y hace `enable --now` de **solo `*.service`**;
  `:146-150` (`off`) quita los `omamobile-*.service` cuya 1.ª línea sea `# omamobile-tablet`. `omamobile-tablet/deploy.sh:26`
  (`mapa`) y `:62` (`instalar`) también miran solo `*.service`. Un `.timer` en `P/systemd/` **no se instalaría**.
- Receta (unidades nuevas, 1.ª línea `# omamobile-tablet`):
  ```ini
  # omamobile-weather.service
  # omamobile-tablet
  [Unit]
  Description=El tiempo de omamobile (weather.json) para el koi y el bloqueo
  [Service]
  Type=oneshot
  ExecStart=%h/.local/bin/omamobile-weather
  TimeoutStartSec=150
  ```
  ```ini
  # omamobile-weather.timer
  # omamobile-tablet
  [Unit]
  Description=El tiempo de omamobile cada 30 min de reloj
  [Timer]
  OnCalendar=*:00/30
  Persistent=true
  RandomizedDelaySec=60
  [Install]
  WantedBy=timers.target
  ```
  `OnCalendar` y no `OnUnitActiveSec`: lección del commit `2c68f20c` (con OnUnitActiveSec la suspensión no cuenta).
- Cambio mínimo al instalador: en `P/omamobile-tablet:100` iterar `*.service *.timer` y hacer `enable --now` solo de los que
  tengan `[Install]` (el `.service` oneshot no lo tiene); en `:146` añadir `omamobile-*.timer`; en `deploy.sh:26` y `:62`
  añadir `systemd/*.timer`. Alternativa para esta noche sin tocar el instalador **[HIPÓTESIS de que basta]**: copiar las dos
  unidades a `~/.config/systemd/user/` como `USUARIO-uke` (con `setpriv`, regla 3) y `systemctl --user enable --now
  omamobile-weather.timer`; turno `sistema` según el plan. Ojo: `omamobile-tablet off` no las quitaría.

### Viento (y lluvia/tormenta)
- Cambio en `forecast_url` (`P/bin/omamobile-weather:383`): `current=temperature_2m,weather_code,wind_speed_10m,
  wind_direction_10m,wind_gusts_10m,precipitation`. **Verificado hoy** (curl a Open-Meteo, 10-dic 02:51, coordenadas de
  ejemplo de su documentación): `current_units` = km/h, °, km/h, mm; `wind_speed_10m: 14.8, wind_direction_10m: 283`.
- En `reading` (`:387-394`) añadir, solo si son números (`number()` `:186`):
  `"wind": round(km/h,1), "windDir": int(grados), "gust": ..., "precip": mm, "code": int(weather_code)`.
  Tormenta = `code` 95–99 (`weather_text` `:115`). Con `°F` Open-Meteo sigue dando km/h salvo `wind_speed_unit` (no se pide).
- **No rompe** el widget del tiempo ni `P/plugins/omamobile.home/HomeModel.js:826`: ese es el `forecastUrl` **propio** del
  widget del inicio (otra petición, otro parser `parseForecast` `:838-849`); el script no lo usa. El bloqueo de Omarchy
  (parche 0023 citado en `:8`) no está en este repo: que ignore claves extra es **[HIPÓTESIS]** (lee `temperature/unit/text`).

### Lo que llega al koi
- `host.weather()` (`P/plugins/omamobile.home/WidgetHost.qml:51-73`): FileView sobre `weather.json` (`:41-50`, `watchChanges`,
  creado en la 1.ª llamada), gana la lectura más reciente entre la caché del widget del tiempo (`:54-64`) y el fichero.
  **Del fichero solo pasa** `{temperature, unit, text, at, source:"file"}` (`:69`): ni viento ni código. Cambio mínimo en `:69`:
  añadir `code: f.code, wind: f.wind, windDir: f.windDir, gust: f.gust, precip: f.precip` (si `code` viene, `clima.js`
  lo prefiere al texto, `K/clima.js:74-76`).
- `K/clima.js:148-153` (`lectura`) ya espera `w.wind` y `w.windDir` (de dónde viene, como Open-Meteo, `:104-111`), descarta
  lecturas de más de 3 h (`:151`) y convierte °F. `K/Widget.qml:167` la llama cada 20 s; `:172` usa `real.kmh` si no hay
  forzado. Para lluvia/tormenta, `cielo()` ya da `lluvia` con 51–67, 80–82 y ≥95 (`clima.js:84,86`); distinguir tormenta
  (relámpago de F2) pide un campo nuevo, p. ej. `tormenta: c >= 95`.

## 2. F4 — notificación nueva desde `live.json`

- Quién escribe: en la tablet está activo **`uke.avisos`** (ESTADO-VIVO:24), clon de `omarchy.notifications` que escribe los
  mismos ficheros con el `Store.js` de Omarchy 4.6.0 (`uke-avisos/README.md`). Ruta `~/.local/state/omarchy/notifications/
  live.json` (`uke-avisos/plugin/Service.qml:467,551`).
- Formato: **array JSON**, más antiguo primero, máx. 100 filas (`plugin/omarchy/Store.js:164,170,243-251`), `JSON.stringify
  + "\n"` (`:298`), escrito atómico (`Service.qml:552`) con un retardo de 250 ms que agrupa cambios (`:509-520`). Campos por fila
  (`Store.js:182-183`): `key, originalId, senderPid, execArgv, execActions, glyph, sticky, app, appIcon, summary, body,
  rawBody, source, groupKey, urgency, expireTimeout, duration, ts`. `key` = `"u" + Date.now() base36 + contador`
  (`Service.qml:65-68`), único por aviso; `ts` en **segundos** (`Store.js:66`).
- Ciclo de vida: entra al mostrarse (`storePut`, `Service.qml:476-480,196`), se **reemplaza en sitio con la misma `key`** en
  actualizaciones (progreso, `replaces_id`, «unaFila»: `:152-158`, `Store.js:243-251`) y sale al cerrarse (`storeClose`/`
  storeDrop` `:481-491`, pasa a `history.json`). **No entran**: avisos `transient`, los callados (No molestar, silenciados,
  regla `emergente:false`, «callar») ni apps con `historial:false` (`:179-198`). Al arrancar la shell, `loadLive` pasa lo que
  hubiera a historial y reescribe `live.json` solo con lo vivo (`:525-534`).
- Detección sin falsos positivos (receta): `FileView { path; watchChanges: true; printErrors: false; onFileChanged: reload() }`
  como en `WidgetHost.qml:41-50`. En `onLoaded`: parsear, sacar el conjunto de `key`. **Primera carga = cebar** (guardar las
  claves, no disparar). Después: gota si hay alguna `key` que no estaba **y** su `ts*1000 > Date.now() - 10000`. Recordar
  claves vistas (las que se cierran no deben volver a disparar). Así no dispara al arrancar, al reconstruirse la página
  (cada edición del inicio recrea el widget, `WidgetHost.qml:88-90`) ni con actualizaciones de progreso. Que `watchChanges`
  siga tras un reemplazo atómico es **[HIPÓTESIS]** (el FileView del tiempo depende de lo mismo y no está medido); red de
  seguridad: `reload()` desde el bloque lento de 20 s (`K/Widget.qml:162`). Leer solo `key`/`ts` (el fichero trae textos de
  mensajes).
- Prueba sin `notify-send`: (a) ajuste `settings.pruebaAviso` (número): cuando cambia, una gota; (b) mejor, ajuste
  `settings.avisosRuta` para apuntar el FileView a un fichero propio (p. ej. `~/.local/state/uke-koi/live-prueba.json`) y
  escribir en él `[{"key":"uprueba1","ts":<epoch s>}]`: ejercita el mismo parser y el cebado. Nunca escribir en el `live.json`
  real (lo posee `uke.avisos`).

## 3. F4 — carga (UPower) y música (MPRIS)

- `P/plugins/omamobile.home/BatteryWidget.qml:4` `import Quickshell.Services.UPower`; `:16-21`:
  `UPower.displayDevice`, `present = !!battery && battery.isPresent === true`, `charging = present && battery.state ===
  UPowerDeviceState.Charging`, `full = ... FullyCharged`. «Enchufado» sin cargar (lleno): `!UPower.onBattery` (propiedad del
  singleton; **verificado** en `quickshell-upower` 0.3.2 del PC, misma versión que la tablet; no la usa BatteryWidget).
- `MediaWidget.qml:4` `import Quickshell.Services.Mpris`; `:17-25`: `players = Mpris.players ? Mpris.players.values : []`,
  elige el primero con `isPlaying`. Para el koi basta `players.some(p => p && p.isPlaying)` (también existe
  `playbackState`, verificado en los qmltypes).
- Escáner `P/bin/omamobile-widget`: **no hay lista de imports permitidos**. Solo prohíbe imports por ruta fuera de la carpeta
  (`:266`), `Qt.createQmlObject`, componentes/QML de fuera (`:267-271`) y root (`:265`); detecta `commands`/`network` por
  patrones (`:257-261`); avisa de lo caro (`:276-281`). `import Quickshell.Services.UPower`/`Mpris`/`Quickshell.Io` son
  válidos sin capacidad nueva (`uke.tailscale` ya importa `Quickshell`); qmllint los resuelve con los módulos del sistema
  (`:342-350`). El cargador del inicio no filtra imports (`UserWidgetCell.qml:63`, `Qt.createComponent`).

## 4. Lápiz cerca: no disponible

Nada en la shell expone proximidad/hover a QML: ningún `TabletTool`, `HoverHandler` ni `PointerDevice.Stylus` en `capas/`
(grep). El hover existe más abajo (uinput `uke Focus Pen`, `2-sistema/entrada/lapiz/uke_pen.py`; una ventana GTK recibió
`proximity-in`, `desktop/prueba-dedo/resultado-20261027.json`), pero `/run/uke-lapiz.sock` es de entrada (BLE → demonio), no
publica estado. Que un `HoverHandler` en la superficie del inicio recibiera eventos tablet-v2 es **[HIPÓTESIS sin probar]**;
se mantiene «no disponible».

## 5. Fechas (D4)

`K/reloj.js` es el planificador de fps, **no** da fecha. La fecha local ya se calcula en el bloque lento de 20 s
(`K/Widget.qml:162-163`, `const d = new Date(ahora)`; ahí y no por fotograma, por KOI-OPTIMIZACION2 `:151-152`). Añadir ahí:
```js
var FECHAS_FAROLILLOS = ["16-10", "31-12", "22-04", "23-01"]   // dd-mm
const dm = ("0" + d.getDate()).slice(-2) + "-" + ("0" + (d.getMonth() + 1)).slice(-2)
L.farolillos = FECHAS_FAROLILLOS.indexOf(dm) >= 0
L.fuegos = d.getMonth() === 0 && d.getDate() === 1 && d.getHours() === 0 && d.getMinutes() < 10
```
con forzado por ajuste (p. ej. `settings.fecha = "31-12"` y `settings.fuegos`), y meterlo en `claveClima` (`:155`) para que
el bloque se recalcule al cambiar el ajuste. Los fuegos pueden empezar hasta 20 s tarde (cadencia del bloque).
