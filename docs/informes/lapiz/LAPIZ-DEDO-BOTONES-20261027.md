# Lápiz como dedo fuera de las apps de dibujo y botones configurables — 27-oct-2026

Sesión `lapiz-dedo` (lanzada por la gestora). Pedido del dueño: «haz que el lápiz funcione como el tacto al usarlo fuera de la
app de notas, que cuando toque algo reaccione y que no vea el cursor; aparte asegúrate de que los botones del lápiz sean modulares».

## 1. Cómo llegaba el lápiz (medido el 27-oct, antes del cambio)

- Demonio `uke-touchd-pen.py --pen` (= `tactil/uke-touchd.py` + `uke-touchd-pen.patch` + `desktop/uke-touchd-palm.patch`; sha256
  `4c0d6533…` en la tablet = lo que da el repo) con `uke_pen.py` (`617db3fa…`, igual al repo). Un único nodo uinput de **tableta**
  `uke Focus Pen` (`BTN_TOOL_PEN`, `BTN_TOUCH`, `ABS_PRESSURE`, `INPUT_PROP_DIRECT`) y un teclado `uke Focus Pen Buttons`.
  `hyprctl devices`: `Tablets: uke-focus-pen`.
- **Hyprland 0.56.2 no convierte la punta en clic.** En `src/managers/input/Tablets.cpp` (v0.56.2, leído el 27-oct en
  https://raw.githubusercontent.com/hyprwm/Hyprland/v0.56.2/src/managers/input/Tablets.cpp) `onTabletTip` hace `warpAbsolute` del
  puntero y `PROTO::tablet->down(tool)`: solo tablet-v2. `onTabletAxis` mueve el cursor y llama a `simulateMouseMovement()` si la
  punta no está apoyada. Por eso, fuera de una app que hable tablet-v2, tocar no hace nada y el cursor aparece y sigue al lápiz.
- `cursor:hide_on_touch` = true (el dedo no enseña cursor); `cursor:hide_on_tablet` existe y vale false; `input:tablet:output` = DSI-1.
- Botones (`uke_pen.py`): el pequeño = `BTN_STYLUS` con el lápiz en rango y `F19` fuera; los grandes, siempre `PageUp`/`PageDown`
  por el teclado. Fijos en el código: no había forma de cambiarlos sin editar Python.
- uke-notes (`notas-nueva/uke-app/src/pagecanvas.cpp:3240-3281`) lee tablet-v2 por `QTabletEvent`: puntero `Eraser` = goma, y el
  botón lateral (`RightButton|MiddleButton`) = goma temporal si `uke-notes/barrelErases` (por defecto true).

## 2. Elección

Que el **demonio** emita la punta por un **nodo táctil propio** (`uke Focus Pen Touch`, un solo contacto MT) cuando no está sobre una
app de dibujo, y por el nodo de tableta de siempre cuando sí. Motivos:

- Es exactamente «como el tacto»: el toque llega como `wl_touch` (clic/toque inmediato en GTK, Qt, Firefox y quickshell), el arrastre
  desplaza y Hyprland no enseña cursor (`hide_on_touch`). Ocultar el cursor de la tableta (`hide_on_tablet`) no basta: el toque
  seguiría sin hacer nada fuera de las apps tablet-v2.
- No toca el camino ya afinado del lápiz en uke-notes (latencia del 25-oct, palma y peines del 26-oct): dentro de la zona de lápiz
  los eventos son los mismos (pruebas antiguas 83/83 intactas y casos nuevos que lo comparan).
- Es un nodo aparte: `uke-gestures` busca el táctil por nombre y no lo lee (el lápiz no dispara gestos de 3 dedos), el rechazo de
  palma del demonio sigue igual (los dedos se ignoran con el lápiz cerca) y la rotación la hace la misma `input:touchdevice:transform`.
- La decisión es por **zona**, no por ventana activa: el ayudante manda los rectángulos (en píxeles del panel) de las ventanas
  visibles de las apps de tableta; fuera de ellos —barra, otra ventana, OSK fuera de la hoja— el lápiz es un dedo. Se decide con el
  lápiz flotando y queda fija mientras la punta está apoyada.
- Sin el ayudante (o si muere) el demonio vuelve solo a los 15 s al comportamiento anterior: todo tableta y botones de fábrica.

## 3. Piezas

Ver `deploy/lapiz/desktop/README.md` §5 (tabla de ficheros y dónde van).

- `uke_pen_route.py` (en el demonio): `Route` reparte la salida entre tableta y táctil y ejecuta acciones: `keys` (combinación por
  el teclado del lápiz, que ahora anuncia las teclas 1–255), `click` (botón en `uke Focus Pen Pointer`, un puntero absoluto
  0..65535 sobre la caja de los monitores, como `CPointerManager::warpAbsolute` de Hyprland), `stylus` (`BTN_STYLUS`, solo en zona
  de lápiz), `eraser` (`BTN_TOOL_RUBBER` mientras se pulsa; cambia la herramienta con la punta levantada) y `helper` (comando o
  dispatch, lo ejecuta el ayudante como omarchy). Acordes `a+b`; un botón con acorde hace su acción sola al soltarlo.
- `uke-pen-mapper` (usuario): `~/.config/uke-pen.conf`, eventos de Hyprland por socket2 (más relecturas a 0,3 y 1 s por las
  animaciones), latido de 5 s, ctl con TTL de 15 s. La geometría usa las matrices de calibración de Hyprland
  (`src/managers/input/InputManager.hpp:67`, `MATRICES[8][6]`, v0.56.2) con `input:touchdevice:transform`.
- El socket `/run/uke-lapiz.sock` pasa a `root:input` 0660 (omarchy está en `input`; `/dev/uinput` ya era `root:input` 0660, así
  que no se abre nada que el grupo no pudiera hacer ya). Los ctl se validan enteros (`valid_ctl`) y lo raro se descarta.

## 4. Pruebas

**Offline (PC):** `cd deploy/lapiz && PYTHONPATH=. python3 -m unittest test_route test_uke_pen test_fallos test_lapiz test_touchd_pen_smoke test_thp_tilt`
→ 104 OK (las 83 de antes intactas + 21 nuevas en `test_route.py`: zonas, bloqueo con la punta apoyada, caducidad, ctl inválidos,
teclas, `@far`, clic, `boton-lapiz` solo en zona de lápiz, goma con la punta levantada, acordes, liberación tras 15 s, toma del
ayudante con botones de fábrica pulsados, `tactil = no`, configuración por defecto, geometría con transform 0 y 1, reintento del
«desactivar»). `cd deploy/tactil && python3 -m unittest test_reposo test_palma` → 5 OK.

**En la tablet (27-oct, 23:07–23:10, turno `pantalla`, ventana `uke.penprueba` activa comprobada antes de cada caso).**
Instalado con `deploy/lapiz/desktop/install-pen-mapper.sh` (backup `/root/pen-mapper-bak-20261027-224953`; el primero, de 22:45,
en `/root/pen-mapper-bak-20261027-224500`). `hyprctl devices` ve `uke-focus-pen-touch` como *Touch Device*, `uke-focus-pen-pointer`
como *Mouse* y `uke-focus-pen` como *Tablet*; udev: `ID_INPUT_TOUCHSCREEN`, `ID_INPUT_MOUSE`, `ID_INPUT_TABLET`.

1. `prueba-dedo.py` (uinput real + `uke_pen_route`, geometría de `uke-pen-mapper`; resultado en
   `deploy/lapiz/desktop/prueba-dedo/resultado-20261027.json`): **PASA 5/5**.
   - A, toque fuera de las apps de dibujo: `touch-begin`/`touch-end` con fuente `touchscreen` en (800, 510) = centro exacto de la
     ventana; ningún evento de lápiz; `hyprctl cursorpos` igual antes y después (el cursor ni se mueve ni aparece).
   - B, arrastre: `touch-begin` + 20 `touch-update` (360→660 en y); cursor quieto.
   - C, botón pequeño = clic derecho: `button-press 3` en (800, 510) (el puntero absoluto cae en el sitio del lápiz).
   - D, botón grande = `ctrl+z`: `Control_L`, `z` con ctrl.
   - E, ventana como app de dibujo: eventos de tableta (`tool: pen`, `button-press 1`), **ningún toque**, el cursor se mueve; al pulsar
     la goma, `proximity-out pen` → `proximity-in eraser` y al soltar, vuelta a `pen`. (GTK 4 da al lápiz la fuente `mouse`; lo
     distingue la herramienta. La salida y entrada de proximidad al apoyar la punta la hace Hyprland con su `refocus`.)
2. **De punta a punta por el demonio real** (datagramas `{"btn": …}` al socket, como el cliente BLE): grande-arriba → `Page_Up`,
   grande-abajo → `Page_Down`, pequeño con el lápiz lejos → `F19`.
3. **Recarga y mapa por app:** sección `[app uke.penprueba]` añadida a `~/.config/uke-pen.conf` → el ayudante la cargó solo en ~1 s;
   `grande-arriba = tecla ctrl+z` llegó como `ctrl+z`; `grande-abajo = comando touch /tmp/pen-cmd-ok` y el acorde
   `pequeno+grande-arriba = hypr hl.dsp.exec_cmd("touch /tmp/pen-hypr-ok")` crearon sus ficheros. Fichero restaurado después
   (sha256 `9ec5b776…` = el de serie).
4. **Sin ayudante:** `systemctl --user stop uke-pen-mapper` → a los 16 s `el ayudante … no responde: comportamiento de siempre`; al
   arrancarlo, `ayudante … activo` en 1 s.

**Falta (pedido al dueño): la prueba con el lápiz real**, sobre todo: tocar botones de la barra, enlaces de Firefox y menús con la
punta (debe reaccionar al primer toque y sin cursor), desplazar arrastrando, y que en uke-notes siga escribiendo igual que antes
(presión, palma, goma con el botón pequeño).

## 5. Incidente de las 22:35 (táctil mudo tras reanudar), revisado a petición de la gestora

Log (`journalctl -u uke-touch`, 22:30–22:40): a las 22:35:38 el «desactivar» sale `SIN ACK`, pero es **la propia suspensión**: el mismo
segundo cambia el panel (`gen 2->3`), el chip se recarga (22:35:39, `rc=0`) y `resync()` da el modo lápiz por perdido. A las 22:35:57 se
activa bien. **Los dedos siguieron llegando** después: 160 tramas no de reposo en 22:36:04, 52 en 22:36:34 y 52 en 22:37:04. De 22:37:34 a
22:39:04, 1800/1800 «reposo rápido». Así que el `SIN ACK` no parece la causa directa.

**Fallo real encontrado en el prefiltro de reposo** (`deploy/tactil/thp_algo.py`, `quick_idle_raw` y `quick_idle`): comparaban cada
trama con `max(base) + thr_peak`. Si una zona de la base sube (lápiz o palma apoyados, deriva), un dedo en otra zona, que supera **su**
base en +1100, queda por debajo de `max(base) + 600` y la trama se da por reposo; como en reposo la base solo se adapta hacia abajo
deprisa, el táctil queda mudo hasta reiniciar el demonio (que crea una base nueva): exactamente lo visto. `test_reposo.py` lo reproduce
(zona de +900 en una esquina y dedo de +1100 lejos: antes «reposo»; ahora dedo). Arreglo: el corte rápido usa `min(base)` (seguro), y en
la franja entre `min` y `max` se mira nodo a nodo. Con la base plana (`9921..10070`, medido tras el despliegue) el coste es el mismo.
**Que esto fuese lo de las 22:37 es hipótesis**: el log de 30 s ahora imprime `base min..max`, y una base muy abierta la confirmaría.

También se arregló lo que la gestora señaló: un «desactivar» `SIN ACK` dejaba `chip.enabled` en verdadero **sin reintentar nunca**
(si el panel no se reinicia, nada lo limpiaba). Ahora `tick()` lo reintenta cada `RETRY_S` hasta `MAX_TRIES` y avisa al acertar o
rendirse; `resync()` lo anula tras recargar el firmware.

Desplegado 22:49–22:51 (turno `sistema`): `thp_algo.py` `a52efccc…`, `uke-touchd.py` `d10cdafa…`, `uke-touchd-pen.py` reconstruido
(`3a9825a5…`), `uke_pen.py` `fe163952…`, `uke_pen_route.py` `58ba7744…`, `uke-pen-mapper` `898e5516…`.

## 6. Marcha atrás

`deploy/lapiz/desktop/install-pen-mapper.sh --uninstall /root/pen-mapper-bak-20261027-224500` (restaura `uke_pen.py` y el táctil
de antes y quita el ayudante). Sin desinstalar: `systemctl --user stop uke-pen-mapper` o `tactil = no` en `[general]`.

## 7. Pendiente

- Prueba del dueño con el lápiz real (§4).
- Si vuelve el táctil mudo: mirar `base min..max` en `journalctl -u uke-touch` antes de reiniciar.
- `hide_on_tablet` no se ha cambiado: dentro de uke-notes el cursor sigue al lápiz flotando, como antes. Si el dueño no lo quiere ahí
  tampoco, es una línea en la configuración de Hyprland.
- El OSK encima de uke-notes cuenta como zona de lápiz (el ayudante no resta capas: `qs-floating-overlay` y `qs-master` ocupan toda la
  pantalla y restarlas rompería el dibujo). Sin probar con el lápiz real.
