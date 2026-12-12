# Koi: por qué cada fotograma cuesta toda la pantalla y cómo evitarlo (6-dic-2026)

Investigación (sin tocar el widget ni la tablet: en la uke solo lectura). Contexto: `KOI-MEDIDAS-20261206.md` y
`KOI-G1-20261206.md` (un shader trivial a 12 fps ya cuesta ~11 % de quickshell + ~10 % de Hyprland, casi lineal con los fps).
Fuentes leídas en clones del 6-dic: qtbase 6.12 (`6231ec21`), qtdeclarative 6.12 (`1c9335a2`), Hyprland v0.57.2
(`11cbc6c5`, el mismo commit que corre en la tablet), Mesa 26.3.1 `src/egl/drivers/dri2/platform_wayland.c`.
Prototipo y medidas del PC: `/tmp/claude-1000/s/227430561544/scratchpad/koi/repinte/` (`shell.qml`, `medir.sh`, `resultados-12fps.txt`, `wd-*.txt`).

## Conclusión

1. **Qt Quick 6 (RHI/OpenGL) repinta la ventana entera y la entrega con daño completo.** No hay modo de «partial update» salvo en el
   backend *software*, que no dibuja `ShaderEffect`. Cada tic del koi = render de toda la superficie `omamobile-home` (1600×1024 lp =
   3200×2048 px físicos) + `wl_surface.damage_buffer(0,0,INT32_MAX,INT32_MAX)`.
2. **Hyprland sí recorta por daño** (`debug:damage_tracking = 2`, «full», en la tablet), pero como el daño que recibe es la superficie
   entera, recompone casi toda la pantalla: fondo + inicio + `omamobile-launcher` (capa *top* transparente a pantalla completa, siempre
   mapeada) + notificaciones + tiras de «atrás».
3. **Hay un coste extra propio de la tablet**: con `decoration:rounding = 12`, `Style.cornerRadius = 12` y Home.qml mete cada widget en
   `layer.enabled` + `MultiEffect` (máscara de esquinas) → dos pasadas fuera de pantalla más por fotograma. En el PC esa envoltura
   duplica o triplica el CPU de Qt (tabla abajo).
4. **La vía buena es una subsuperficie**: `WindowContainer { window: Window { … } }` (QtQuick ≥ 6.7, API pública) dentro de la casilla
   crea un `wl_subsurface` *desync* hijo del inicio. Comprobado en el PC con `WAYLAND_DEBUG`: la superficie grande deja de hacer commit
   (4 commits en 5 s frente a 57) y solo la pequeña se repinta y se daña. Hyprland solo recompone su caja (≈ 2120×800 px, ~¼ de la
   pantalla) y Qt no vuelve a renderizar la escena del inicio. Sigue a la página al deslizar (la posición de una subsuperficie se
   aplica con el commit del padre) y, con `Qt.WindowTransparentForInput`, los toques siguen yendo al inicio (y al `MouseArea` del widget).

## 1. Qt Quick 6.12: ¿qué se repinta y qué daño se envía?

- **Render**: el render loop *threaded* (el que usa quickshell: 8 hilos `QSGRenderThread` en el pid 719417 de la tablet) llama a
  `renderSceneGraph()` sobre la ventana entera cuando cualquier item se ensucia. QRhi no tiene ningún concepto de daño ni de
  actualización parcial: `grep -i 'damage\|partial'` en `qtbase/src/gui/rhi/qrhi.h` y `qrhigles2.cpp` no encuentra nada.
- **La única actualización parcial de Qt Quick es la del backend software**: `qtdeclarative/src/quick/scenegraph/adaptations/software/qsgsoftwarerenderer.cpp`
  (`QSG_SOFTWARE_RENDERER_FORCE_PARTIAL_UPDATES`, `flushRegion()`), y ese backend ignora `ShaderEffect`. Pasar todo el shell a
  `QT_QUICK_BACKEND=software` no es una opción. La doc de `QSGRenderNode::BoundedRectRendering` lo dice igual: «the software backend can
  continue to use the more optimal partial update path» (`coreapi/qsgrendernode.cpp:241-246`).
- **Daño en Wayland**: `QWaylandGLContext::swapBuffers` (`qtbase/src/plugins/platforms/wayland/plugins/hardwareintegration/wayland-egl/qwaylandglcontext.cpp:470-510`)
  llama a `eglSwapBuffers` a secas, sin `eglSwapBuffersWithDamageKHR`. En Mesa, `dri2_wl_swap_buffers` con `n_rects == 0` hace
  `wl_surface_damage_buffer(0, 0, INT32_MAX, INT32_MAX)` (`platform_wayland.c:1774-1797` y `1901-1906`).
  **Medido** (PC, `WAYLAND_DEBUG=client`, variante `big`): 56 de 57 commits llevan `wl_surface.damage_buffer(0, 0, 2147483647, 2147483647)`.
- Variables `QSG_*` en el código (lista completa sacada con grep): ninguna activa daño parcial con RHI. `QSG_RENDER_LOOP=basic` solo cambia
  el hilo que renderiza, no la cantidad. El entorno de quickshell en la tablet no tiene ninguna `QSG_*` puesta (`/proc/719417/environ`).

## 2. Hyprland 0.57.2: ¿toda la pantalla o solo el daño?

- Tablet (`hyprctl getoption`, solo consulta, 6-dic 03:0x): `debug:damage_tracking = 2` (full, por defecto), `debug:vfr = true`,
  `render:direct_scanout = 0`, `misc:vrr = 0`, `render:cm_enabled = true`, blur activo a nivel global (`decoration:blur:enabled = true`, 2 pasadas)
  pero **ninguna** `layer_rule` con blur para las capas del shell (`/usr/share/omarchy/default/hypr/apps/omarchy-shell.lua` solo pone `no_anim`;
  `tablet.lua` tampoco). Monitor DSI-1 3200×2136 a 120 Hz, escala 2, `directScanoutBlockedBy: user settings,missing candidate`.
- Código: `Renderer.cpp:2390-2400` solo invalida el monitor entero si `damage_tracking` es 0 o 1 (o forzado); con 2 usa el daño acumulado.
  El daño de una capa sale de `CLayerSurface::onCommit` → `damageSurface()` (`LayerSurface.cpp:442`, `Renderer.cpp:2987`), que usa el daño del
  búfer que manda el cliente (`WLSurface.cpp: computeDamage`). `CRenderPass::simplify` (`pass/Pass.cpp:41-…`) descarta los elementos fuera
  del daño y los tapados por regiones opacas. Qt no declara región opaca y el inicio es `color: "transparent"`, así que no se tapa nada.
- Con `debug:vfr = true` Hyprland solo pinta cuando hay daño: a 12 fps del koi son 12 composiciones por segundo, no 120.
- Capas mapeadas en la tablet (`hyprctl layers`): `omarchy-background` (fondo, pantalla completa), `omamobile-home` (bottom, 1600×1024),
  `omarchy-bar` (bottom, 1600×44), `omamobile-home-strip` (top, 1600×20), **`omamobile-launcher` (top, 1600×1024, `visible: true` siempre,
  transparente si está cerrado; `Launcher.qml:788-800`)**, `omarchy-notifications` (overlay, 768×1068) y dos `omamobile-back` (77×1024).
  Con daño = superficie del inicio, cada fotograma del koi recompone 4-6 texturas a casi 3200×2048.

## 3. ¿Ganaría el estanque con su propia superficie?

Sí, en las dos mitades del coste: Qt deja de rerenderizar la escena del inicio y Hyprland solo recompone la caja del estanque.

| Vía | Qué hace | Problemas | ¿La puede crear un widget de usuario? |
|---|---|---|---|
| **Subsuperficie** `WindowContainer { window: Window {…} }` | `wl_subsurface` desync hijo de `omamobile-home` (Qt: `qwaylandsubsurface.cpp:21` llama a `setDeSync()`); posición relativa a la casilla | Queda **encima de todo lo que pinte el propio inicio sobre la casilla**: modo edición, hojas (`HomeSheets`), avisos (`flash`), arrastre. Hay que esconderla con `editing`, con `!shown` y mientras haya una hoja abierta (esto último no está en el contrato). Esquinas: no pasa por la máscara de Home, así que el shader debe dejar alfa 0 fuera del rectángulo redondeado (12 lp). +1 hilo de render, +1 contexto, ~20 MB de búferes (2120×800×4 B ×2-3). | **Sí**: el lint (`bin/omamobile-widget`, `FORBIDDEN` y `SLOW`) no prohíbe `Window`, `WindowContainer` ni `import QtQuick`. No pide capacidades. |
| `PanelWindow`/`WlrLayershell` aparte del tamaño de la casilla | Otra capa *bottom* | Hay que posicionarla con márgenes calculados (`mapToItem(null)`) y moverla en cada fotograma del deslizamiento → desfase entre dos superficies; en la misma capa el orden depende de quién se mapeó último (`Home.qml:1183-1189` ya sufrió eso con el dock); en *top* quedaría por encima de las apps. | Técnicamente sí (`import Quickshell.Wayland` no está prohibido), pero frágil. Descartada. |
| `Window` suelto / `FloatingWindow` | xdg-toplevel | Lo gestiona el tiling de Hyprland, encima del inicio como una app. | No tiene sentido. |

Entrada táctil con la subsuperficie: `Qt.WindowTransparentForInput` → `QWaylandWindow::updateInputRegion` pone región de entrada vacía
(`qwaylandwindow.cpp:546-560`); el toque cae en `omamobile-home` y lo recibe el `MouseArea` del widget (que se queda en la escena del
inicio) y el deslizamiento de páginas. Al deslizar: `QQuickWindowContainer` mueve la ventana hija y `set_position` (`qwaylandwindow.cpp:481`) se
aplica con el commit del padre (protocolo `wl_subsurface`), así que se mueve en el mismo fotograma que la página. Cajón, apps y lanzador
están en capas por encima de *bottom* y la tapan como al resto del inicio. En Hyprland el commit de una subsuperficie daña solo su caja
(`Subsurface.cpp:213-227`).

## 4. Coste por fotograma en Hyprland y ajustes

- Lo que escala con el área: fondo + inicio + lanzador transparente + notificaciones/atrás que crucen el daño, cada uno un cuadro texturizado
  con mezcla a resolución física, con el shader de gestión de color (`cm_enabled = true`). Lo fijo: construir la escena, `simplify`, el
  commit atómico DRM y las *fences*.
- Ajustes que **no** ayudan: `debug:damage_tracking` ya está en el mejor modo; `debug:vfr` ya está activo; `render:direct_scanout` solo vale
  para una ventana a pantalla completa opaca; `layer_rule` no tiene nada para «limitar daño» (`no_anim`, `blur`, `ignore_alpha`, `xray`
  no cambian el área) y las capas del shell no tienen blur. Escalar un búfer pequeño (212×80) con `wp_viewporter` no serviría: Hyprland
  filtra lineal salvo en casos internos (`ElementRenderer.cpp:304-309`, `OpenGL.cpp:1660`) y saldría borroso; además Qt no lo expone.
- Ajustes que **podrían** ayudar algo (hipótesis, sin medir): `render:cm_enabled = false` (quita el shader de color por superficie) y
  que el lanzador cerrado no tenga búfer mapeado (`visible: false` en vez de máscara vacía) para que no se recomponga en cada fotograma
  del inicio. Ambos afectan a todo el shell: pedir decisión del dueño.

## 5. Medida en el PC (6-dic, 03:15-03:22)

PC: Hyprland 0.57.2, quickshell 0.3.2 (instancia aparte con `quickshell -p shell.qml`), Qt 6.12.1, Intel Iris Xe, 1920×1080@144 a escala 1.
Superficie *overlay* a pantalla completa, transparente y sin entrada, con 40 «iconos» + reloj; estanque 1060×400 con el `pond.frag.qsb` de la
prueba G0 movido por un `Timer` de 83 ms (12 fps). CPU de `/proc/<pid>/stat` en 30 s, dos pasadas intercaladas; % de un núcleo. Había otras
sesiones usando el PC (ruido de ±1,5 puntos en Hyprland; el reposo ya da ~5 %).

| Variante | quickshell (pasada 1 / 2) | Hyprland (1 / 2) |
|---|---|---|
| `idle` (nada animado) | 0,03 / 0,00 | 5,0 / 4,8 |
| `big` (estanque dentro de la superficie grande, sin esquinas) | 1,5 / 2,7 | 5,5 / 7,2 |
| `bigr` (igual + `layer` + `MultiEffect` de esquinas, **como la tablet hoy**) | **4,2 / 4,5** | **9,0 / 8,7** |
| `sep` (`PanelWindow` aparte de 1060×400) | 2,6 / 2,6 | 7,2 / 7,0 |
| `sub` (subsuperficie con `WindowContainer`) | **2,5 / 2,6** | **6,5 / 6,7** |

Lectura: en el PC el repintado de la ventana entera es barato (CPU rápida, 2 Mpx a escala 1), así que `sub` no gana a `big`, pero sí
gana a `bigr`, que es lo que hay en la tablet: −40 % en Qt y ~−2 puntos en Hyprland. La envoltura de esquinas es el mayor coste de Qt que
se ve aquí. No explico por qué `bigr` sube también Hyprland. **La magnitud en la tablet (3,4× más píxeles, GPU y CPU más lentas) no se
puede sacar de aquí: hay que medirla allí.** Comprobado también con `WAYLAND_DEBUG` (5 s): `big` = 57 commits de la superficie grande;
`sep`/`sub` = 4 commits de la grande y 55-58 de la pequeña.

## Ranking de vías

| # | Vía | Ganancia esperada | Riesgo | Esfuerzo |
|---|---|---|---|---|
| 1 | **Subsuperficie** (`WindowContainer`) para el estanque, con esquinas en el shader y oculta en edición, en hojas y fuera de vista | Alta: quita el render de la escena del inicio y la envoltura de esquinas, y reduce la composición a ~¼ del área | Medio: comportamiento nuevo en el shell (el inicio con una ventana hija; tapa hojas del inicio si no se esconde) | Medio (solo el widget; mejor con un `host.overlayFree`/`sheetOpen` en el contrato) |
| 2 | Quitar la máscara `MultiEffect` para este widget (opción del host «el widget redondea solo», o `cornerRadius` 0 para él) | Media (en el PC, ~−40 % de Qt) | Bajo | Bajo, pero toca Home.qml (`Home.qml:1537-1560`) |
| 3 | Bajar fps / pausar cuando no pasa nada (4-6 fps, 0 fps con los peces quietos) | Lineal (ya medido: 4 fps = 5,9 % + 4,7 %) | Ninguno | Bajo |
| 4 | Lanzador cerrado sin búfer mapeado; `render:cm_enabled = false` | Baja-media, para todo el shell | Medio (otras piezas) | Bajo, pero decisión del dueño |
| 5 | `PanelWindow` aparte | Como la 1 | Alto (orden de capas, desfase al deslizar) | Medio |
| — | Backend software / partial update / variables `QSG_*` / ajustes de Hyprland | Nada o rompe el shader | — | — |

## Experimentos para la tablet (turno `pantalla`, medir con las filas de `uke-fps`, 60 s quieto en la página 2, a 8 y a 12 fps)

1. **E1, línea base repetida**: `uke.koi` actual a 8 y 12 fps (para comparar el mismo día).
2. **E2, sin máscara de esquinas**: copia de prueba de Home.qml con `roundClip` a `false` solo para la casilla del koi (o, más rápido y
   global, `hyprctl keyword decoration:rounding 0` durante la prueba y volver a 12). Medir quickshell, Hyprland y GPU MHz. Separa el coste
   de la envoltura.
3. **E3, subsuperficie**: widget de prueba `uke.koi-sub` (copia de `uke.koi-prueba` variante a) con
   `WindowContainer { anchors.fill: parent; window: Window { color: "transparent"; flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput; … } }`
   y `visible: shown && !editing`. Medir igual que E1. Comprobar a mano: (a) desliza con la página sin desfase, (b) los toques de comida
   llegan, (c) el cajón, el lanzador y una app la tapan, (d) en edición desaparece, (e) con una hoja del inicio abierta (Ajustes del
   widget) **la tapa**: anotarlo, (f) esquinas (pintar alfa 0 fuera de radio 12 lp).
   Opcional: `WAYLAND_DEBUG=client` no es práctico en el shell vivo; en su lugar `hyprctl keyword debug:damage_blink 1` unos segundos para
   ver el área dañada (y volver a 0).
4. **E4, capas transparentes encima**: con E1 (koi actual), medir Hyprland con el lanzador cerrado tal cual (mapeado y transparente) y con
   una copia de prueba de `Launcher.qml` que ponga `visible: false` a esa ventana cuando está cerrado. Dice cuánto pesa recomponer capas
   transparentes que cruzan el daño. (En la tablet `hyprctl dispatch` está roto; si `hyprctl keyword` también falla, usar `hyprctl eval`.)
5. **E5, fps**: E3 a 4, 6, 8 y 12 fps para ver si la pendiente (puntos por fps) baja respecto a G1 (~1,4 puntos de quickshell por fps).
6. **E6 (solo con decisión del dueño)**: `render:cm_enabled = false` con E1 o E3.

Criterio para elegir la 1: si E3 deja quickshell + Hyprland por debajo de la mitad de E1 al mismo fps, compensa la complejidad.
Hipótesis no verificadas aquí: la magnitud en la uke; el coste de memoria de la ventana hija; que Hyprland 0.57 mueva la subsuperficie sin
parpadeo al deslizar.
