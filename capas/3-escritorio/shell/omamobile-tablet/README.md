# omamobile-tablet: la UX móvil Omamobile en la uke

**Qué es.** Desde el 5-dic-2026 (21:36–23:04) la tablet usa la interfaz de teléfono de
[derekross/omamobile](https://github.com/derekross/omamobile) (MIT, commit `c6d21721179e…`, en
`paquete/UPSTREAM-COMMIT.txt`) en lugar de la barra serpbar: barra de estado de 44 px, píldora inferior
(inicio, cajón, recientes), pantalla de inicio con widgets, ajustes rápidos que bajan, atrás desde el borde y
el teclado flotante de la uke (`omarkyy.tablet`) a través de un puente. Lo instalaron **sesiones de Claude Code
en la propia tablet** (transcripciones en `~/.claude/projects/-home-omarchy--local-share-omamobile-tablet/`
y `…scratch-2026-12-05-e8f0f4/`), y no estaba en el repo hasta el 6-dic. Es trabajo del dueño: **no se quita**.

Ojo con `paquete/README.md`: dice «Omarchy 4.5» y «copiados sin modificar», pero la tablet ya va con
**Omarchy 4.6.0** y home/launcher/quicksettings/switcher se editaron el mismo 5-dic (21:48–22:22); el
`omamobile.keyboard` es propio (`0.1.0-tablet`, puente a `omarkyy.tablet`, no squeekboard).

## Qué hay aquí

| Ruta | En la tablet | Qué es |
|---|---|---|
| `paquete/` | `~/.local/share/omamobile-tablet/` | La fuente que instala el interruptor: `plugins/`, `bin/`, `hypr/omamobile.lua`, `systemd/`, `vendor/` (copias de upstream y de Omdroid), `PLAN-MIGRACION.md` |
| `paquete/omamobile-tablet` | enlazado en `~/.local/bin/omamobile-tablet` | El interruptor `status | on | off [--dry-run]` |
| `hooks/50-omamobile-check.hook` | `~/.config/omarchy/hooks/post-update.d/` | Tras `omarchy update` avisa si algún plugin omamobile deja de cargar (no cambia nada) |
| `estado/` | `~/.local/state/omamobile-tablet/` | Foto del 6-dic de `prior.json` (lo que `off` restaura en `shell.json`) y `gestures.prior` (gestos de `uke-gestures.conf` vaciados por `on`) |
| `deploy.sh` | — | `estado` y `comprobar` (solo lectura) e `instalar` (turno `pantalla`) |

Lo que `on` pone en la tablet (y `off` deshace, respetando lo editado a mano después):
plugins en `~/.config/omarchy/plugins/omamobile.*` (con la marca `.omamobile-port`), binarios en `~/.local/bin`
(línea `# omamobile-port` al final), `~/.config/hypr/omamobile.lua` + bloque marcado en `hyprland.lua`,
`omamobile-cafeina.service` (usuario), claves de `shell.json` (barra `omamobile.bar`, ajustes rápidos,
`omarchy.notifications` activo, `omarchy.dock` desactivado) y los gestos de borde y de 3 dedos de
`uke-gestures.conf` (los vacía: atrás lo hace `omamobile.back`, el cajón la píldora).
Configuración del usuario, fuera del paquete: `~/.config/omamobile/` (`home.json` = rejilla del inicio,
`quicksettings.json`, `widgets/`). Copia previa a todo: `~/omamobile-backups/antes-omamobile-20261205-212407.tar.gz`.

## Activar, desactivar, comprobar

```bash
# en la tablet, como USUARIO-uke
omamobile-tablet status
omamobile-tablet off --dry-run     # enseña qué deshará
omamobile-tablet off               # vuelve a serpbar (luego, desde el PC: capas/3-escritorio/shell/serpbar-tablet/deploy.sh comprobar)
omamobile-tablet on
```

Desde el PC: `capas/3-escritorio/shell/omamobile-tablet/deploy.sh estado` y `deploy.sh comprobar` (compara `paquete/` con el paquete
de la tablet, con las copias instaladas y con el hook; sale con 1 si difieren). Un cambio se hace aquí y se lleva con
`deploy.sh instalar` (turno `pantalla`: el shell recarga los plugins en caliente y Hyprland relee `omamobile.lua`).

⚠️ **No redesplegar `capas/3-escritorio/shell/serpbar-tablet` con Omamobile activo** (K9): `merge-shell.py` vuelve a poner serpbar y apaga
`omarchy.background`/`omarchy.notifications`. Su `deploy.sh apply|revert` lo comprueba y aborta desde el 6-dic.

## Lo que cambió el 6-dic-2026 (sesión omamobile-sano)

Pruebas K1–K9 de `docs/planes/PRUEBAS-20261205.md`; detalle y evidencias en `docs/notas/NOTAS-2026-12.md` (6-dic).

- **K5 voz.** Upstream usa `omamobile.voice` con Voxtype, que no está en la uke. Nuevo `bin/omamobile-voice`
  (`start|done|toggle|cancel|settings|status`) sobre **Hex**, el dictado de la uke (`capas/3-escritorio/teclado-y-gestos/dictado/hex/`): arranca
  `hex.service` si está parado (se para solo tras 5 min, `hex-idle.timer`), como `uke-hex-toggle` del lápiz.
  `omamobile.launcher` ya no carga `../omamobile.voice/VoiceLinkClient.qml` (solo dejaba un error) y mantener la
  píldora llama a `omamobile-voice start`; el chevron del tile de micro abre la ventana de Hex; `tile-state.sh` lee
  `hex status --json` (`.capture.state`) en vez de Voxtype. `tile-action.sh` no cambia (ya llamaba a `omamobile-voice`).
- **K6 teclado.** `bin/omamobile-osk-watch` lo lanzaban dos plugins (launcher y keyboard) y cada copia preguntaba a
  `omarkyy.tablet` cada 0,5 s. Ahora sondea solo la copia que coge `flock` en `$XDG_RUNTIME_DIR/omamobile-osk/lock`
  y escribe `visible`; las demás lo siguen con `inotifywait` (sin IPC). Cada vigía sale si muere el quickshell que lo lanzó (antes quedaban huérfanos tras reiniciar el shell). Quitar el sondeo del todo exigiría que
  `omarkyy.tablet` (`capas/3-escritorio/teclado-y-gestos/touch-mode/fork/`) escribiera su estado al cambiar: pendiente.
- **Nautilus → folio** (4.6.0 quitó Nautilus): regla de ventana `omamobile-archivos` (`folio`, `folio-chooser`) en
  `hypr/omamobile.lua`, `DEFAULT_APPS` de `omamobile.home/HomeModel.js` y el icono de la página 1 de
  `~/.config/omamobile/home.json` (`a3`). El widget media repetido de la página 2 (`w8`) ya lo había cambiado la sesión
  de Navidrome por `user:uke.navidrome-home`.
- **Hook post-update**: exporta `OMARCHY_PATH` (sin él `omarchy-shell shell listPlugins` falla y salía un falso «el
  shell no responde»).
- **K2 cafeína: sin cambios.** `omamobile-cafeina` solo refleja el indicador `stay-awake` de Omarchy en el inhibidor
  `serpbar-cafeina` que lee `uke-suspender`. La cafeína ya estaba activa con serpbar desde al menos el 4-nov (primer
  registro del journal) en todos los arranques: no la puso la migración. Se apaga con el tile «Stay awake» o
  `omarchy-toggle-idle allow-idle`; decide el dueño.
- **K1 audio**: no era de omamobile (ver NOTAS 6-dic); la salida por defecto vuelve a `uke-speakers`.

## Widgets OWL (6-dic, `owl-widgets/`)

Los widgets «integrados» de `omamobile.home` (koi-pond, earthquakes, forecast…) y la pestaña Store leen
`/usr/share/omamobile/owl-widgets`, que en upstream da el paquete `omamobile-owl-widgets` (`arch=any`, solo datos). No estaba en la tablet,
así que el koi de la página 2 decía «The widget store package … doesn't have simonschubert/koi-pond». `owl-widgets/instalar.sh` (turno `sistema`)
lo reproduce **sin ejecutar nada de lo bajado**: baja los `widget.owl` del store al commit fijado (`b63886b`), comprueba cada uno contra el sha256
del `index.json` de upstream (`stage-owl.py`) y contra `MANIFEST.sha256`, y los copia como root. `--quitar` los borra. Tras instalar hay que
reiniciar el shell (turno `pantalla`), y cada widget pide su aprobación OWL la primera vez («Tap to review» → «Allow»).
Ojo: el koi gasta ~70 % de un núcleo mientras está a la vista (medido el 6-dic).

## Ajustes rápidos: bajada y selector de modo (6-dic 02:45)

- `omamobile.quicksettings/QuickSettings.qml`: la capa se muestra antes de animar (`windowReady`, 34 ms) para que el primer fotograma no
  llegue con la hoja a medio camino; animación `Style.duration(300)` + `Style.easeOut`; de lado, los avisos aparecen con un fundido al final
  (`shade.lateReveal`) en vez de bajar a la vez. Cada animación deja una línea DEBUG con su duración real y sus fotogramas.
- Selector **Ahorro / Equilibrado / Rendimiento** debajo del brillo: `setPowerMode()` → `tile-action.sh powerprofile <id>` → `uke-perfil set`
  (sudoers `uke-perfil root-set`); el actual sale de `tile-state.sh` (`powerprofilesctl get`, sustituto de la uke).
- 2.ª vuelta (6-dic 03:15): arrastre para cerrar en coordenadas de ventana (`dragBegin/dragMove/dragEnd`, compartido por la hoja y los
  avisos), decisión por posición/velocidad y cierre sin salto; avisos deslizándose con la hoja. Medida reproducible:
  `pruebas/arrastre.py` (casos de arrastre) y `pruebas/medir-qs.sh` (abrir/cerrar tocando la barra).

## Hueco del actualizador en la barra (6-dic 04:05)

`omamobile.bar/Bar.qml` carga `/usr/share/uke-omarchy/actualizador/BarItem.qml` (paquete uke-omarchy ≥ 0.4.0, sesión «actualizador»)
a la derecha del reloj / llamada / avisos, solo si el fichero existe. Tras instalar o quitar ese paquete: `omarchy-restart-shell`.


## Panel de avisos agrupado (10-dic-2026, diseño final de avisos)

El panel de avisos (la tarjeta junto a los ajustes rápidos, `omamobile.quicksettings`) lee los avisos por el IPC de
`uke.avisos` (`qs ipc call notifications list`) en vez de los `live/history.json`; si el servicio no tiene `list` (el
`omarchy.notifications` original, tras `uke-avisos off`), vuelve a leer los ficheros como antes. Los avisos van **agrupados
por app**: un grupo de más de uno lleva cabecera «App · N · hace…» y se pliega o despliega con un toque; al abrir el panel
solo el grupo más reciente está desplegado (decisión del dueño). Deslizar una fila la olvida, como antes; deslizar la
cabecera de un grupo olvida el grupo entero. Guarda hasta 40 avisos (antes 10). La tarjeta de música sigue arriba.
Código: `NotificationsModel.js` (`fromList`, `groups`, `groupOpen`) y `QuickSettings.qml` (`GroupHeader`); pruebas:
`node pruebas/notifications-model.test.js`. Se instala copiando esos dos ficheros a `~/.local/share/omamobile-tablet/plugins/`
y `~/.config/omarchy/plugins/` (o `deploy.sh instalar`) y hace falta `omarchy-restart-shell` (el `.js` no se recarga en caliente).

## Arreglos tras la prueba del dueño (10-dic-2026)
- Ajustes rápidos de lado: **una sola hoja** centrada con los avisos debajo (antes, dos columnas). `"dosColumnas": true` en
  `~/.config/omamobile/quicksettings.json` vuelve a las dos (se pierde si se editan las casillas).
- Barra: **control de grabación** (tiempo, ⏸/▶, ⏹) a la derecha del obrero mientras graba `omamobile-screenrecord`
  (`state.json` en `$XDG_RUNTIME_DIR/omamobile-screenrecord/`), y **botón de teclado** 󰌌 a la derecha.
- Bluetooth: el panel es una hoja del ancho de los ajustes rápidos, no la pantalla entera.
- Widget `uke.tailscale` 0.5.0: 1×1 = icono; tocar abre la tarjeta entera.
- **Panel de avisos con el diseño final** (estilo C de `docs/diseno/20261206-avisos/`): «Avisos · N» y «󰆴 Borrar todo»; cada app es
  una tarjeta con su icono en un cuadrado de color, nombre, número, hora y flecha; desplegada, filas con avatar redondo (glifo o
  iniciales), título, cuerpo, hora y barra de progreso si la hay; al deslizar asoma el rojo con la papelera; vacío = «Sin avisos».
  Un grupo de un solo aviso es la cabecera con la vista previa (tocar la abre). Colores de app en `NotificationsModel.appColor`.
- Ajustes rápidos, página Grabar y hoja de Bluetooth **en español**.
- `omamobile-screenrecord`: sin aviso al empezar (lo enseña la barra) y **un solo aviso «Grabación guardada»** por grabación,
  que reemplaza al anterior y abre el vídeo al tocarlo.
