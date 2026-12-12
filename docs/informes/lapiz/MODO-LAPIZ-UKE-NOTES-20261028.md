# Modo lápiz en uke-notes y lápiz sin cursor — 28-oct-2026

Sesión `modo-lapiz` (lanzada por la sesión «Revisión proyecto Omarchy»). Pedido del dueño: en uke-notes, un **modo lápiz** (solo
escribe el lápiz; el dedo desplaza con uno y desplaza y amplía con dos), un botón visible que lo encienda y apague y se recuerde entre
arranques; sin el modo, todo como antes. Y arreglar lo que contó: al acercar el lápiz aparece un cursor y, al tocar, no actúa en el
sitio como el dedo.

Código: `~/proyectos/otro-proyecto` (commits `3796b9b` y `0c82103`, pkgrel 18). Paquete compilado **en el PC** (regla 6) con
`deploy/uke-notes-cross/` e instalado en la tablet a las 21:21.

## 1. Qué se cambió

| Pieza | Cambio |
|---|---|
| `uke-app/src/pagecanvas.{h,cpp}` | Propiedad `penMode`. Encendida, el dedo **nunca** dibuja (`touchEvent`: `drawable` exige `!m_penMode`), haya visto el lienzo el lápiz o no; el toque sigue al `Flickable` (un dedo desplaza) y el pellizco de la ventana (`handlePinch`, dos dedos) amplía y desplaza como siempre. El doble toque de dos dedos sigue deshaciendo y el toque corto del dedo sobre un enlace tutor:// sigue abriéndolo (`trackWindowTap`). Apagada: igual que antes (`penSeen` manda). |
| `uke-app/qml/ToolBar.qml`, `EditorPage.qml`, `icons/pen-mode.svg`, `ExtraIcons.js` | Botón «Modo lápiz» justo después de las herramientas (icono lápiz con círculo tachado; resaltado cuando está encendido) y aviso en el toast al cambiarlo. Ajuste `uke-notes/penMode` en un `Settings` **propio** (ver §3). |
| `uke-app/src/pencursor.h` + `main.cpp` | Filtro de la app: en cuanto llega el lápiz o la goma, cursor **vacío** (`QGuiApplication::setOverrideCursor(Qt::BlankCursor)`). Vuelve solo con un ratón o touchpad real, más de 1 s después del último evento de lápiz. `UKE_PEN_LOG=1` traza en stderr los eventos de lápiz, ratón y táctil que llegan a la ventana. |
| `uke-app/tests/test-editor.cpp` | `testPenMode`: 6 comprobaciones nuevas (el dedo no dibuja sin lápiz visto, el lápiz sí, doble toque de 2 dedos = deshacer, apagado = como antes). |

**Por qué el cursor vacío funciona** (Qt 6.12.0, `src/plugins/platforms/wayland/qwaylandtabletv2.cpp`, leído el 28-oct en
https://raw.githubusercontent.com/qt/qtbase/v6.12.0/src/plugins/platforms/wayland/qwaylandtabletv2.cpp): `QWaylandTabletToolV2::updateCursor`
usa la forma del cursor del asiento y, con `Qt::BlankCursor`, hace `set_cursor(serial, nullptr, 0, 0)`; `QWaylandInputDevice::setCursor`
(qwaylandinputdevice.cpp) actualiza el puntero y las herramientas de tableta. No hace falta tocar Hyprland (`cursor:hide_on_tablet` sigue en false
y no afecta a rnote, krita ni xournalpp).

**Por qué no se restaura al apartar el lápiz:** Hyprland 0.56.2 mueve el puntero a la punta (`onTabletTip` → `warpAbsolute`,
https://raw.githubusercontent.com/hyprwm/Hyprland/v0.56.2/src/managers/input/Tablets.cpp, leído el 28-oct). La primera versión
devolvía la flecha 400 ms después de salir de proximidad y la flecha quedaba pintada donde estuvo el lápiz (captura
`modo-lapiz-20261028/1-lapiz-cerca.jpg`). Con la segunda versión ya no se ve (`prueba-2/1b-lapiz-fuera.jpg`, `2-lapiz-trazo.jpg`).

## 2. «Al tocar no actúa en el sitio»: lo que se midió

Durante la primera prueba el dueño usó **el lápiz real** sobre la instancia de prueba (log `modo-lapiz-20261028/app-prueba-1.log`,
sin las líneas `*-move`): 16 toques, y en todos llega `tablet-press` en el punto de contacto, con presión 0,04–0,35, y Qt sintetiza
el clic del ratón 0–2 ms después en ese mismo punto (botones de la barra, p. ej. 122337 ms y 122338 ms en (506,126)). Los trazos del lienzo
salen desde el primer punto (`prueba-2/2-lapiz-trazo.jpg`: la recta sintética empieza en el punto exacto de contacto, (800,560) lógicos).
Así que en la app el toque **sí** llega en el sitio. Lo que el dueño veía es, **hipótesis**, el cursor: la flecha quedaba donde estuvo el
puntero y el lápiz parecía «apuntar» en vez de tocar. Lo confirma o lo desmiente la prueba del dueño (§5).

Dato colateral: a veces el lápiz entra en proximidad y toca en el mismo milisegundo (sin fase de hover; 122337, 128151 ms), y Hyprland lo
saca y lo mete de proximidad al levantar la punta (`tablet-leave` + `tablet-enter` en el mismo ms, 122555): es el `refocusTablet` ya descrito
en `LAPIZ-DEDO-BOTONES-20261027.md` §4.

## 3. Fallo encontrado y arreglado: `penMode` se perdía

Con un `Settings` de QML compartido (`editorSettings`, junto a `continuousScroll`), si al fichero le faltaba **otra** clave de ese objeto, al
cargar se escribían todas sus propiedades con el valor anterior a la lectura y `penMode=true` volvía a `false`. Reproducido en el PC
(offscreen: conf con `penMode=true` sin `continuousScroll` → `penMode=false` nada más abrir la lección; con `continuousScroll` presente se
conserva) y en la tablet (conf reescrita a `false` a las 21:11:40). Arreglo: `penMode` en su propio `Settings` (`penSettings`); después, dos
arranques seguidos conservan `true`. La config real del dueño ya tenía `continuousScroll`, así que allí no se habría notado.

## 4. Pruebas

**PC:** `ctest` 15/15 (incluidas las capturas de UI); `test-editor` 286 comprobaciones, 0 fallos (280 de antes + 6).

**Tablet (21:06–21:21, turno `pantalla`; instancia APARTE con `XDG_*` en `~omarchy/.cache/uke-notes-prueba`, sync apagado, lección
`prueba-lapiz` con un PDF de una página; la ventana activa se comprobó con `hyprctl activewindow` antes de cada toque):**

| Caso | Resultado | Evidencia |
|---|---|---|
| Botón visible y resaltado con el modo encendido | sí | `prueba-2/*.jpg`, `prueba-4/dedo-true-*.jpg` |
| Lápiz: trazo desde el primer punto | sí | `prueba-2/2-lapiz-trazo.jpg`, `app.log` (press en (800,560)) |
| Sin cursor tras usar el lápiz | sí (antes: flecha) | `1-lapiz-cerca.jpg` frente a `prueba-2/1b-lapiz-fuera.jpg` |
| Modo lápiz, **un dedo antes de ningún lápiz** | desplaza, sin tinta | `prueba-4/dedo-true-antes/despues.jpg` |
| Modo apagado, un dedo antes de ningún lápiz | dibuja (como antes) | `prueba-4/dedo-false-antes/despues.jpg` (zigzag) |
| Dos dedos (pellizco y arrastre) | amplía ~2,6× y desplaza, sin tinta | `prueba-3/6-*.jpg`, `7-*.jpg` |
| Se recuerda entre arranques | sí, tras el arreglo de §3 | conf de prueba `penMode=true` tras 2 arranques |

Ojo con `mt-inject.py pinch_in/pinch_out`: son de **3 dedos** (`ring(..., n=3)`), o sea, el gesto del escritorio; para dos dedos está
`deploy/uke-notes-cross/pinch2.py`. Y `pen-inject.py hover` sin movimiento pierde la proximidad a los ~45–90 ms (libinput); el lápiz real
manda posiciones seguidas.

## 5. Instalación y marcha atrás

`pacman -U uke-notes-0.2.1-18-aarch64.pkg.tar.zst` (sha256 `35d9225c…98bd`, turno `sistema`, 21:21): `pacman -Qkk` 0 alterados;
`/usr/bin/uke-notes` sha256 `bd3748b9…27bb` = el binario probado. Marcha atrás: `pacman -U
/home/omarchy/Projects/uke-notes/pkg/uke-notes-0.2.1-17-aarch64.pkg.tar.xz` (`765e27c6…9b9d`).

**El dueño (21:15): «ya funciona»**, sobre la instancia de prueba que usó con el lápiz real a las 21:06–21:13 (el paquete se instaló a las 21:20:36 y aún no lo había abierto). **Falta que lo vea en el uke-notes instalado** — botón (encender/apagar y que siga así al reabrir), en modo lápiz el dedo
no escribe y desplaza/amplía, el lápiz escribe al tocar, y que no se vea cursor al acercar el lápiz. Si molesta algo en el hover, se puede
añadir un punto de vista previa del trazo (no se hizo: el dueño aceptó «nada»).

La instancia de prueba dejó `~omarchy/.cache/uke-notes-prueba` (≈3 MB, de omarchy; contiene los garabatos del dueño de la primera prueba).
Se puede borrar.
