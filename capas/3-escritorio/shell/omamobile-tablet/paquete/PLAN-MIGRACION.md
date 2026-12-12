# Plan de migración: escritorio Omarchy → UX móvil Omamobile (Xiaomi Pad 8 Pro)

Estado: **aprobado**. Fases 0 a 5 aplicadas y probadas con gestos simulados (5-dic-2026). Pendiente: fusión de gestos con uke-gestures y lo de la fase 6.
Sistema: Omarchy 4.5.0-3, Hyprland 0.56.2, Quickshell 0.3.2, pantalla DSI-1 3200×2136, escala 2 (1600×1068 lógicos), horizontal.

## Decisiones tomadas (tuyas)

| Tema | Decisión |
|---|---|
| Barra | `USUARIO.serpbar` → `omamobile.bar` |
| Ventanas | Maximizar todo, **conservando** la pantalla dividida (`uke_dividir`) adaptada |
| Gestos | Prioridad a Omamobile ahora; fusión con `uke-gestures` en una fase posterior |
| Teclas físicas | Se quedan las tuyas (`uke-power-button`, `uke-vol-key`): sin bloqueo con PIN |
| Animaciones | Las de Omamobile: fundido de 200 ms al cambiar de app (sustituye tu "slide") |
| Notificaciones | Se reactiva `omarchy.notifications` |
| Navidrome | Fuera: no se rehace |

## Decisiones que tomo yo por defecto (dime si alguna no te vale)

- **Nada de paquetes `omamobile-*` ni de `omamobile-omarchy`.** Traerían sus forks de Hyprland/Mesa, cambian `omarchy update` y sus parches se niegan a aplicarse en cuanto Omarchy pase de 4.5.0. Solo se copian plugins QML y dos scripts (`omamobile-launch`, `omamobile-home`), como hizo Omdroid.
- **No se ejecuta `omamobile-setup-user`.** Cambia la escala del monitor a 3, oculta el cursor, mete squeekboard, anula fcitx5, pone el navegador en modo móvil y no tiene vuelta atrás.
- **Teclado en pantalla: el tuyo (`omarkyy.tablet`).** Se conecta a Omamobile con un plugin puente pequeño, sin squeekboard.
- **Cursor visible** con ratón (no se copia `cursor.invisible=true`).
- **Dock de Omarchy y `uke.launcher` fuera de la vista.** Los sustituyen la píldora y el cajón de Omamobile. `uke.launcher` sigue instalado.
- **Todo reversible con un interruptor** `omamobile-tablet on|off`, inspirado en `omdroid-ui.sh`: bloques marcados, cambios por clave en `shell.json`, valores previos guardados, y no se toca nada que hayas editado tú.

## Fase 0 · Preparación (sin cambios visibles)

1. Copia de seguridad completa en un `.tar` con fecha: `~/.config/{hypr,omarchy,omamobile}`, `~/.config/uke-gestures.conf`, `~/.local/state/omarchy`, `~/.local/bin/omamobile-*`.
2. Mover el paquete de esta sesión a una carpeta permanente, `~/.local/share/omamobile-tablet/`. La actual se borra con la sesión.
3. Escribir el interruptor `omamobile-tablet on|off|status` con:
   - estado previo en `~/.local/state/omamobile-tablet/prior.*`;
   - un bloque marcado al **final** de `hyprland.lua`, después de `tablet.lua`, para que gane: `-- >>> omamobile-tablet >>>` … `require("hypr.omamobile")` … `-- <<< omamobile-tablet <<<`.
4. Cerrar la prueba actual (`try.sh`/`revert.sh`) para que el interruptor sea el único dueño de los cambios.

## Fase 1 · Shell: barra, ajustes rápidos y plugins

1. En `shell.json`, solo estas claves:
   - `bar.id = "omamobile.bar"`;
   - `bar.quickSettings = "omamobile.quicksettings"`;
   - `bar.clockFormat = "HH:mm"`;
   - añadir `omamobile.bar` a `plugins`.
   - `bar.layout` y las claves `powerbar*` **se quedan intactas**, para poder volver a serpbar sin perder nada.
2. Desactivar `omarchy.dock` (`disabledPlugins`).
3. Reactivar `omarchy.notifications` (decidido): la barra (contador) y la hoja de ajustes rápidos (historial) lo usan.
4. Aplicar los ajustes de tableta que Omdroid ya resolvió en una pantalla de 1600 px:
   - ajustes rápidos a 3 columnas, con puntos de página de 44 px;
   - barra en la capa Bottom, para que un vídeo a pantalla completa quede encima;
   - franja de gesto "inicio" también en pantalla completa;
   - pulsación larga de la píldora desactivada mientras no haya plugin de voz.
5. Fondo de pantalla: sin serpbar lo pinta `omarchy.background` (SUPER+W). Hay que comprobar que se ve bien detrás del inicio.

## Fase 2 · Hyprland: `~/.config/hypr/omamobile.lua`

**Se copia de `phone.lua`, líneas 9-90 adaptadas:**
- maximizar todas las ventanas y quitar la etiqueta `floating-window`;
- huecos y bordes a 0, y opacidad 1;
- `exit_window_retains_fullscreen = true`;
- los diálogos modales flotan centrados;
- Nautilus, los terminales de Omarchy y Tensaku se maximizan;
- picture-in-picture pequeño en una esquina.

**Se deja fuera de `phone.lua`:**
- las teclas de encendido y volumen;
- el bloqueo al arrancar;
- `key/mouse_move_enables_dpms`;
- las reglas de squeekboard;
- el reenvío de Alt+Tab y Ctrl+Alt+Supr;
- el onboarding;

**Choques con tu `tablet.lua`:**
- La regla `workspace="empty"` y `omamobile-launch` hacen lo mismo. Se mantiene la tuya y se comprueba en pruebas que no hay doble salto de workspace.
- `uke_dividir()`: antes de juntar dos apps, les quita el estado maximizado, igual que hace `omamobile-launch show-with` (el selector de recientes, al mantener una tarjeta). Al separarlas, vuelven a maximizarse.
- Con dos ventanas se quedan tus huecos 3/6/3. Con una, 0.

## Fase 3 · Teclado

1. Plugin puente `omamobile.keyboard`, unas 60 líneas de QML. Sus llamadas `showKeyboard`, `hideKeyboard` y `toggleKeyboard` llaman a `omarkyy.tablet show|hide|keyboard`. Con eso el doble toque en la píldora abre y cierra tu teclado.
2. Sustituir el script vacío `omamobile-osk-watch` por uno que lea `omarkyy.tablet status` cada ~0,5 s. Así la píldora sabe si el teclado está abierto, y "atrás" lo cierra antes de hacer otra cosa.
3. Riesgo: tu teclado flota y no reserva espacio. La franja de la píldora puede quedar debajo. Se prueba, y si molesta se usa `reserveToggle`.

## Fase 4 · Gestos (prioridad Omamobile)

**En `~/.config/uke-gestures.conf`** (copia previa y recarga con `HUP`) se desactivan los que pisan a Omamobile:

| Gesto `uke-gestures` | Lo hace ahora Omamobile |
|---|---|
| `edge_left`, `edge_right` (atrás) | `omamobile.back` |
| `edge_bottom` (teclado) | píldora: deslizar = inicio/cajón, doble toque = teclado |
| `three_up` (`uke.launcher`) | cajón de Omamobile |

**Se quedan**, porque no chocan:
- `three_down`: cerrar;
- pellizcos: dividir y pantalla completa;
- 4 dedos: mover ventana;
- `tap2`: clic derecho;
- `two_edge_*`: rotar y volumen;
- 3 dedos laterales: cambiar de app. Con el fundido de Omamobile ya no sigue al dedo; se revisa en la fusión.

La fusión fina se hace después, cuando todo funcione.

## Fase 5 · Pantalla de inicio en horizontal

- Hoy el plugin guarda un diseño **vertical** y lo gira al vuelo. En una tableta siempre horizontal eso deforma los widgets, y además **bloquea la edición** ("Turn the phone upright to edit").
- Propuesta: un parche pequeño en `Home.qml`/`HomeModel.js`. Si la pantalla es horizontal de forma nativa, usar el diseño del fichero tal cual, sin girarlo, y permitir editar. Cuadrícula inicial de 6×4 o 8×5.
- Mientras no exista el parche, se deja el `home.json` actual.

## Fase 6 · Lo que se pierde de serpbar (se recupera después)

| Pérdida | Plan |
|---|---|
| Candado de caffeine (lo consulta `uke-suspender`) | **Revisar antes de activar**: ver qué fichero lee `uke-suspender --sin-cafeina` y apuntarlo al conmutador de inactividad de Omarchy (tile de ajustes rápidos `omarchy-toggle-idle`). |
| `uke.navidrome` | Deja de sonar. Decidido: no se rehace. |
| `omascale`, `uke.bateria`, `uke.elsewhen`, `omaplug` | Sin interfaz. Más tarde, como tiles de ajustes rápidos o widgets de inicio. |
| Candado de `USUARIO.bitwarden` | El overlay sigue funcionando. Se le asigna un atajo o gesto. |
| Motor de fondos, widgets de escritorio, panel lateral, SUPER+C | Se pierden en modo tableta. Vuelven con `omamobile-tablet off`. |

## Fase 7 · Verificación (con capturas)

1. Arranque en frío y reinicio del shell: la barra, la píldora y el inicio aparecen.
2. Gestos: inicio, cajón, recientes, atrás desde cada borde, bajar ajustes rápidos.
3. Abrir apps desde el cajón, desde un terminal y con SUPER+Return: comprobar que no hay doble salto de workspace.
4. Pantalla dividida con pellizco y vuelta a maximizada.
5. Teclado: abrir y cerrar con doble toque, y que "atrás" lo cierre.
6. Rotar (`uke-rotate`, Vol+ y Vol-): las capas se recolocan. Ojo: `config.reloaded` reaplica la rotación a 1 s.
7. Encendido: suspende como hoy. Volumen y pantalla completa funcionan.
8. Suspender por inactividad con y sin caffeine.
9. Teclado físico LERK04 y ratón: el cursor se ve y los atajos SUPER funcionan.
10. `omamobile-tablet off` deja todo como antes de la fase 1.

## Fuera de alcance (por ahora)

- Voz, huella, llamadas, datos móviles.
- Bloqueo con PIN.
- Parches de Omarchy y paquetes `omamobile-*`.
- Modo escritorio automático al conectar teclado (el interruptor es manual).
- Edición de widgets OWL de la tienda.

## Preguntas abiertas

Ninguna por ahora: animaciones, notificaciones y Navidrome ya están decididos.

## Registro

- **Fase 0 (hecha):** copia en `~/omamobile-backups/`, paquete en `~/.local/share/omamobile-tablet/`, interruptor `omamobile-tablet`, prueba anterior adoptada.
- **Fase 1 (hecha):** `omamobile-tablet on`. Barra `omamobile.bar`, notificaciones activas, dock fuera. Ajustes de Omdroid portados (3 columnas, puntos de 44 px, barra en capa Bottom, franja de inicio en pantalla completa; la pulsación larga de voz no se ha tocado). Caffeine: servicio `omamobile-cafeina` que convierte el tile "Stay awake" en el inhibidor `serpbar-cafeina` que lee `uke-suspender`. Tiles de ajustes rápidos en `~/.config/omamobile/quicksettings.json` (sin linterna, datos móviles ni rotación).
- **Fase 2 (hecha):** `hypr/omamobile.lua` cargado al final de `hyprland.lua` (bloque marcado). Ventanas maximizadas, opacas, fundido al cambiar de app, `uke_dividir` adaptado (divide lado a lado y al unir vuelve a maximizar).
- **Fase 3 (hecha):** puente `omamobile.keyboard` → `omarkyy.tablet`; `omamobile-osk-watch` consulta su estado cada 0,5 s. Doble toque en la píldora abre el teclado; Atrás lo cierra primero.
- **Fase 4 (hecha):** vaciadas en `uke-gestures.conf` `edge_left`, `edge_right`, `edge_bottom`, `three_up` (copia en `~/.local/state/omamobile-tablet/gestures.prior`).
- **Fase 5 (hecha):** `Home.qml` no gira el diseño (horizontal nativo) y permite editar; `home.json` en 6×4 (copia previa en el estado).
- **Arreglos encontrados al probar:** el botón "Home" de recientes no llevaba al inicio (Hyprland devolvía el foco al cerrar la capa: ahora se cierra primero y salta 150 ms después); cajón, ajustes rápidos y recientes se registran en Atrás (el Escape no les llegaba con el método de entrada de `omarkyy.tablet`).
- **Pruebas con táctil virtual (uinput):** recientes (deslizar >120 px), Home de recientes, inicio desde app (deslizar corto), cajón (tocar buscador y deslizar sobre el fondo), Atrás desde ambos bordes sobre cajón y ajustes, bajar ajustes desde la barra, cambiar de página, modo edición con pulsación larga y Atrás para salir, abrir Foot desde el cajón (maximizado en escritorio nuevo), teclado con doble toque, Atrás en terminal → inicio, franja de pantalla completa, rotación a 90° y vuelta. Todas correctas.
- **No probado:** los gestos de `uke-gestures` que quedan (solo leen el táctil real), dedos reales.
- **Ajuste de tamaños (5-dic, tras revisar capturas):** franja de la píldora 59 → 32 px, buscador del inicio 96 → 64 px (`Launcher.qml`), cuadrícula del inicio 6×4 → 6×5 (copia previa `home.json.antes-6x5`).
- **Zona invisible (5-dic):** sin franja ni buscador abajo. Zona de gesto invisible de 20 px (capa Top, sin reservar espacio) en apps y en el inicio; las apps llegan al borde. El cajón solo se abre deslizando desde el borde inferior (DrawerSwipe del fondo desactivado). Probado: inicio, recientes, cajón y Atrás.
- **Teclado desde la esquina (5-dic):** deslizar hacia arriba desde la esquina inferior izquierda (x 14-160 px) abre el teclado (`HomeSwipe.corner` en `Launcher.qml`). Con el teclado abierto la esquina queda tapada por él: se cierra con su ✕ o con Atrás.
- **Selector de fondos (5-dic):** fallaba en silencio (capa invisible a pantalla completa) porque faltan `vipsthumbnail` (libvips) y `ffmpegthumbnailer`; `pacman -S` da 404 por base de paquetes desactualizada. Sustitutos con ImageMagick/ffmpeg en `~/.local/bin/{vipsthumbnail,ffmpegthumbnailer}` (fuera del interruptor). Selector verificado con captura.
