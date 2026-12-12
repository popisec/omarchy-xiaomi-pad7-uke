# S3 — Shell de Omarchy 4.6.0 en uke: fondo, widgets, Navidrome (5-dic-2026, solo lectura)

Fuentes: copia por tar de `/usr/share/omarchy/shell`, `~/.config/omarchy/plugins`, `shell.json`/`shell.toml` y del paquete
`~/.local/share/omamobile-tablet` en `/tmp/claude-1000/s/369391047701/scratchpad/S3/{tab,pkg}`; procesos, `hyprctl layers` y
el journal del arranque de las 23:31 (PID 2305 de quickshell). No se ha tocado nada en la tablet. Las llamadas IPC de
prueba (`omarchy-shell navidrome status`, etc.) las bloqueó el clasificador de permisos, así que no se han lanzado.
Rutas: `S/` = `/usr/share/omarchy/shell`, `P/` = `/home/omarchy/.config/omarchy/plugins`.

## Resumen

- **El fondo ya lo pinta `omarchy.background`** (capa `omarchy-background` en el nivel background, PID 2305), **y ya tiene
  transición animada**: un barrido diagonal de 840 ms. `omamobile.home` es transparente y está encima, en la capa bottom.
  `disabledPlugins` solo contiene `omarchy.dock`. El README de serpbar está desfasado. swaybg y hyprpaper están instalados
  pero no se ejecutan; swww/awww no están instalados.
- **La 4.6.0 no tiene un tipo «widget de escritorio».** Los tipos de plugin son `bar`, `bar-widget`, `panel`, `overlay`,
  `menu` y `service`. Los widgets de inicio son cosa de `omamobile.home`: tiene 8 integrados, unos 46 OWL integrados y los
  del usuario (tipo `home-widget` en `~/.config/omamobile/widgets/`, donde ahora no hay ninguno).
- **`uke.navidrome` hoy no funciona en la tablet.** Es un `bar-widget` cuyo panel es dueño del servicio (mpv + Subsonic), y
  `omamobile.bar` no dibuja `bar.layout`, así que nunca se instancia. No hay ningún proceso mpv y no existe el destino IPC
  `navidrome`.
- La compatibilidad de API está bien: todos los plugins compilan, no hay errores QML en el journal y los miembros de
  `qs.Commons` que usan existen. El cambio de fondo en la 4.6.0 es que un plugin de terceros **solo puede obtener su
  propio servicio** con `shell.serviceFor`.

---

## (a) Puntos nuevos de prueba y arreglo (con evidencia)

### Fondo (F)
- **F3 [mejora casi hecha] Comprobar que la transición ya anima.** La cadena es: `omarchy-theme-bg-set` (`/usr/bin/omarchy-theme-bg-set:24-31`)
  → `omarchy-shell shell switchBackground` (`S/shell.qml:1960-1962`) → `BackgroundSwitch.switchTo` → `setBackground(path,false)`
  (`S/services/BackgroundSwitch.qml:63-80`) → `transitionBackground` (`S/plugins/background/Background.qml:154-195`) → `revealAnimation`
  840 ms OutCubic (`Background.qml:431-452`) con una máscara diagonal (`Background.qml:554-615`, `slant -0.18`).
  - Solo es instantánea si `Style.reduceMotion` está activo, es decir, con `animations:enabled = false` en Hyprland
  (`S/Commons/Style.qml:372-379,437`). Hoy vale `true` (`hyprctl getoption`), así que debería animar.
  - Prueba: `omarchy-theme-bg-next` y el selector. Comprobar también que no se dispara al modo juego si este apaga las
  animaciones.
- **F4 Intros de vídeo (OWE).** El tema actual es `tokyo-night` y tiene `theme/backgrounds/intros/0-liftoff.mp4` (13 MB).
  Al elegir `0-liftoff.webp`, OWE (`owed`, paquete owe 0.2.20) reproduce un vídeo (`BackgroundSwitch.qml:180-188`).
  - Riesgo: la memoria GEM de la GPU msm (commit 5fadb5c6).
  - Probarlo. Si va mal: `omarchy theme bg intro disable` (crea `~/.local/state/omarchy/toggles/background-intros-off`).
- **F5 El fondo actual no pertenece al tema.** El enlace apunta a `~/.config/omarchy/backgrounds/catppuccin/wallhaven-8g5gej_1920x1080.png`,
  pero el tema es `tokyo-night`. Lo puso `deploy/serpbar-tablet/deploy.sh:160-171` copiando el del portátil.
  - `omarchy-theme-bg-next` solo recorre `backgrounds/tokyo-night` y los fondos del tema (`/usr/bin/omarchy-theme-bg-next:6-16,40-42`):
  el primer «siguiente» salta al primero y el selector no marca el fondo actual.
  - Probar y decidir si se copia la imagen a `backgrounds/tokyo-night/`.
- **F6 El selector depende de sustitutos caseros.** `~/.local/bin/{vipsthumbnail,ffmpegthumbnailer}` (ImageMagick/ffmpeg)
  sustituyen a libvips y ffmpegthumbnailer, que faltan porque la base de pacman está desfasada (`~/.local/share/omamobile-tablet/PLAN-MIGRACION.md:157`;
  los usa `/usr/bin/omarchy-menu-images:190-196`). Probar las miniaturas de un fondo nuevo y de un vídeo, y revisarlo tras cada `uke-update`.
- **F7 Camino táctil al selector.** El doble toque del escritorio (`Background.qml:652-661`) no llega, porque
  `omamobile-home` cubre toda la pantalla por encima. El camino real es: pulsación larga en el inicio → modo edición →
  «Style» (`P/omamobile.home/Home.qml:1080-1085`) → menú Style → Background
  (`/usr/share/omarchy/default/omarchy/omarchy-menu.jsonc:59`). Probarlo.
- **F8 [riesgo de regresión] `deploy/serpbar-tablet` rompería omamobile.** `merge-shell.py:73-81` vuelve a desactivar
  `omarchy.background` y `omarchy.notifications`, y pone `bar.id` del portátil (serpbar).
  - Si se redespliega con omamobile activo, el inicio se queda sin fondo (layer transparente) y sin notificaciones.
  - Además, `README.md:18` ya no describe el estado real.
  - Arreglo: proteger `deploy.sh` (que aborte si `omamobile-tablet status` da ACTIVO) o enseñar a `merge-shell.py` el modo tableta.

### Widgets y plugins (E/D)
- **E4 Widgets de barra cargados pero invisibles.** `bar.layout` sigue con `uke.navidrome`, `USUARIO.bitwarden`,
  `cjkaufman.omascale`, `omaplug`, `uke.launcher` y `omarchy.*`.
  - El host compila cada `bar-widget` colocado (`S/shell.qml:1574-1600`), pero `omamobile.bar` no lee `bar.layout`
  (`P/omamobile.bar/Bar.qml:14-21`; solo `panelWidgetIdAt` devuelve "", en la línea 296).
  - Resultado: componentes compilados sin usar y sin forma de llegar a sus paneles.
  - Decidir qué pasa a ajustes rápidos o a widgets de inicio (lo prevé `PLAN-MIGRACION.md:113-116`).
- **E5 `uke.navidrome` muerto** (ver la sección c): no hay mpv (`pgrep`), y el destino `navidrome` lo crea solo el
  `Service` que instancia el panel (`P/uke.navidrome/Panel.qml:14-19`, `Service.qml:721-731`). Prueba:
  `omarchy-shell navidrome status`, que debería fallar. Ojo: el plan de migración dice «Navidrome: fuera, no se rehace»
  (`PLAN-MIGRACION.md:16,113`), y E3 lo contradice.
- **E6 `mpv-mpris` no está instalado.** Poner `"mpris": true` en `~/.config/omarchy/navidrome.json` no haría nada
  (`Service.qml:734-744` solo quita `--load-scripts=no`). Ni el widget Media del inicio ni la MediaCard de ajustes rápidos verían Navidrome.
- **E7 Widget Media repetido en la página 2.** `~/.config/omamobile/home.json` tiene `w5` y `w8`, los dos `type: "media"`. Quitar uno.
- **E8 Koi pond en la página 2** (`owl:simonschubert.koi-pond`, OWL integrado, siempre activo, `Home.qml:590-600`). Está
  animado: medir CPU y GPU con el inicio visible (y la batería).
- **E9 Widgets de usuario de omamobile.home a medias.** `omamobile-widget` está en `~/.local/bin`, pero faltan:
  - `/usr/share/omamobile/shell/WIDGETS.md` (el contrato, `UserWidgets.js:14-15`, `omamobile-widget:43-48`);
  - `widget-examples/` y la plantilla, así que «Create with AI» o `new` y «Examples» fallan;
  - la tienda OWL `/usr/share/omamobile/owl-widgets`.
  `qmllint` sí está (`/usr/lib/qt6/bin/qmllint`). Además, los widgets OWL de usuario están apagados (no hay `features.json`,
  `Home.qml:433-447`). Probar: hoja Widgets → «Yours», «Examples» y «Create».
- **E10 `omamobile.voice` falta.** El journal avisa de que no existe `.../omamobile.voice/VoiceLinkClient.qml`. Lo cargan
  `P/omamobile.launcher/Launcher.qml:612-637` (mantener pulsada la píldora) y `P/omamobile.quicksettings/QuickSettings.qml:632-637`
  y `tile-action.sh:92-96` (tile de voz). Probar que la pulsación larga de la píldora y el tile no dejan nada roto, y quitar o ocultar el tile.
- **E11 Dos lanzadores a la vez.** El servicio de `uke.launcher` está activo (aparece en `bar.layout.left`) y además está
  `omamobile.launcher`. Comprobar que no se pisan los gestos ni la capa (`~/.config/hypr/tablet.lua:112-114` tiene reglas para `uke-launcher`).
- **E12 Doble teclado.** `omamobile.keyboard` es un puente a `omarkyy.tablet` (`P/omamobile.keyboard/Keyboard.qml:1-60`,
  con `omamobile-osk-watch`; hay dos instancias de `omamobile-osk-watch` en ejecución, PIDs 3781 y 3823). Comprobar que no
  hay dos vigilantes duplicados tras recargar plugins.
- **E13 API 4.6.0 y `serviceFor`.** Un plugin de terceros solo obtiene su propio servicio (`S/shell.qml:410-419,658-663`).
  Ningún plugin puede leer el servicio de otro (por ejemplo, el inicio no puede leer el de navidrome). `uke.navidrome` ya
  podría usar `serviceFor` para el suyo; el comentario de `Panel.qml:14-15` («4.0.6 sin serviceFor») está desfasado.
- **D9 Compatibilidad comprobada por análisis estático.**
  - Todos los miembros `Util.*`, `Style.*` y `Color.*` que usan `uke.*`, `omarkyy.tablet`, `USUARIO.bitwarden`, `omascale`
  y `omaplug` existen en `S/Commons`.
  - Los tipos `qs.Ui` que usan existen: Panel, BarWidget, WidgetButton, KeyboardPanel, CursorSurface, PanelHero, PanelSlider, etc.
  - El contrato de barra de serpbar sigue valiendo: los miembros nuevos (`drawn`, `panelWidgetIdAt`, `widgetSpans`,
  `debugBarGeometry`) se consultan con `typeof` (`S/shell.qml:1815,2000,2143-2150`).
  - Sin probar en ejecución: serpbar con la 4.6.0 (hoy está inactivo).
- **D10 `omamobile-tablet` se escribió para Omarchy 4.5.** Lo dice `~/.local/share/omamobile-tablet/README.md`, con el
  upstream en c6d2172. Hay que repetir las pruebas táctiles del plan (`PLAN-MIGRACION.md:152`) ahora con la 4.6.0.
- **D11 power-profiles-daemon no está.** El journal dice: «Could not launch service org.freedesktop.UPower.PowerProfiles».
  Probar el tile de perfil de energía y `omarchy-powerprofiles-*`.
- **D12 Fichero suelto en el paquete.** `S/shell.qml.pre-servicefor` (20-oct, de un parche de la 4.0.6) no pertenece a
  ningún paquete. Retirarlo; `pacman -Qkk omarchy` no lo ve, y `shell.qml` no está alterado.

### Suspensión (A5/G10)
- **A7 La cafeína está puesta desde las 21:08.** Existe `~/.local/state/omarchy/indicators/stay-awake` y `omamobile-cafeina`
  mantiene `systemd-inhibit --what=sleep --who=serpbar-cafeina` (PID 2438). Con eso, **no suspende**, y A5/G10 darían un
  falso «falla». Quitar el tile «Stay awake» antes de probar la suspensión y comprobar que el inhibidor desaparece.

---

## (b) Plan: fondo animado

**Estado:** ya anima (barrido diagonal, ver F3). Si se quiere un **fundido cruzado** (más suave y más barato en la GPU msm,
porque el barrido usa un `layer` a pantalla completa más `MultiEffect` con máscara en cada fotograma):

1. **No editar `/usr/share/omarchy`**: es del paquete `omarchy` y se pisa al actualizar. Clonar el plugin:
   `omarchy-plugin-clone omarchy.background`.
   - La copia va a `~/.config/omarchy/plugins/<id>/` con `omarchy.clonedFrom: "omarchy.background"`, según
   `/usr/share/omarchy/bin/omarchy-plugin-clone:61-75`.
   - Al activarse, el registro desactiva el original (`S/services/PluginRegistry.qml:584-585`) y dirige las llamadas a la
   copia (`resolveEnabledId`, líneas 175-186).
   - `BackgroundIntro` la encuentra con `firstPartyServiceFor("omarchy.background")` (`S/services/BackgroundIntro.qml:45`).
   - La copia hereda las capacidades del host (`PluginRegistry.qml:108-120`).
2. **Cambios en el `Background.qml` de la copia:**
   - L554-567 (`incomingLayer`): quitar `layer.enabled` y `layer.effect` (MultiEffect con máscara) y poner
   `opacity: panel.maskReady ? root.revealProgress : 0`. Opcionalmente, un zoom suave en `incomingFrame`:
   `scale: 1.03 - 0.03 * root.revealProgress`.
   - L588-615 (`revealMask`): borrarlo, y con él la `Shape` diagonal.
   - L431-438 (`revealAnimation`): `duration: Style.duration(600)` y `easing.type: Easing.InOutQuad`. Se respeta
   `reduceMotion` sin hacer nada más.
   - Lo demás no se toca: los tamaños de decodificación, `stillCacheEntry`/`stillPending` (de los que depende el bloqueo),
   la recuperación y las IPC `background set|transition|prepare`.
3. **Probar:**
   - `omarchy-theme-bg-next` varias veces seguidas (la cola de `BackgroundSwitch`, `queuedPath`).
   - El cambio de tema (`themeTransition` + `applyPendingTheme` a mitad del fundido).
   - Un fondo con intro de vídeo: OWE sigue sin pasar por este camino (L171-190).
   - La pantalla de bloqueo con el fondo desenfocado.
   - La CPU y la GPU durante el fundido.
4. **Mantenimiento:** después de cada actualización de Omarchy, hacer
   `diff -u /usr/share/omarchy/shell/plugins/background/Background.qml ~/.config/omarchy/plugins/<clon>/Background.qml`.
   Una copia no recibe arreglos. Volver atrás es solo quitar la copia de `plugins[]`.

**Descartado:** swww/awww. No están instalados, no está claro que haya paquete para aarch64 (con la base de pacman
desfasada) y obligarían a desactivar `omarchy.background`. Eso rompe el fondo desenfocado del bloqueo (usa la caché del
servicio), las intros OWE y la secuencia de `BackgroundSwitch`. swaybg y hyprpaper sobran (instalados, sin usar).

---

## (c) Plan: widget de Navidrome en el inicio

**Qué hace hoy `uke.navidrome` (0.3.0-uke):**
- Es un fork de backmeupplz. Lo hace todo `Service.qml`: Subsonic con token salado desde `~/.config/omarchy/navidrome.json`
  (servidor `http://127.0.0.1:14533`; el túnel escucha), con `ping`, `getAlbumList2`, `getArtists`, `search3`,
  `getSimilarSongs`, `getCoverArt`, `stream?format=opus&maxBitRate=128` y scrobble.
- Toca con **un mpv sin ventana**, que maneja por el socket JSON `$XDG_RUNTIME_DIR/uke-navidrome-mpv.sock` (`Service.qml:739-790`).
- Las carátulas van a la caché `~/.cache/uke-navidrome/covers/{200,640}/<id>.img` (`Service.qml:92-110`, las baja `nd-dl.py`).
- Descarga álbumes para escuchar sin conexión en `~/Music/navidrome`.
- IPC `navidrome`: `shuffle`, `random`, `radio`, `toggle`, `next`, `previous` y `status`, que devuelve JSON (`Service.qml:721-731`).
- **MPRIS apagado** (`--load-scripts=no`), y además `mpv-mpris` no está instalado.
- El panel crea su propio `Service {}` (`Panel.qml:14-19`): sin una barra que dibuje el widget, no hay música.

**Paso 0 (obligatorio): que el servicio viva sin barra.**
1. `P/uke.navidrome/manifest.json`: `kinds: ["service","bar-widget"]` y `entryPoints.service: "Service.qml"`.
   - Ya está activo por estar en `bar.layout.right`; para no depender de eso, añadir `{"id":"uke.navidrome"}` a `plugins[]`.
   - `ensureService` lo crea sin padre (`S/shell.qml:956-1000`).
2. `Panel.qml:16-17`: `nd: (shell && shell.serviceFor && shell.serviceFor("uke.navidrome")) || fallback.item`, con un
   `Loader { id: fallback; active: !(shell && shell.serviceFor && shell.serviceFor("uke.navidrome")); sourceComponent: Service{} }`.
   Así sigue funcionando bajo serpbar, y nunca hay dos mpv en el mismo socket.
3. `Service.qml`: exportar el estado a un fichero, porque **el inicio no puede leer el servicio de otro plugin** (E13).
   - Un `FileView { path: $XDG_RUNTIME_DIR/uke-navidrome/now.json; atomicWrites: true }` que escriba en
   `onCurrentChanged`, `onPausedChanged`, `onModeChanged` y al llegar la carátula.
   - Contenido: `{title, artist, album, cover:"file:///…/640/<id>.img"|"", paused, mode, duration, positionAt, updated}`.
   - Para la carátula, llamar a `coverUrl(current.coverArt, 640)`, que la encola si falta.
   - No escribir la posición en cada tic: basta `positionAt` + `updated` y que el widget la interpole.
4. Añadir a la IPC `navidrome`: `play()` (reanudar o barajar), `stop()` y `player()`.
   - `player()` necesita que `FullPlayer.qml` lo cree el servicio, no el panel, para abrirlo desde el inicio.
   - Ojo: no usar `open` como nombre en este `IpcHandler`.

**Paso 1 (rápido, sin QML nuevo, sin carátula): MPRIS.**
- Si `pacman -Si mpv-mpris` existe para aarch64: instalarlo y poner `"mpris": true`.
- El widget **Media** que ya está en la página 2 (`P/omamobile.home/MediaWidget.qml:17-24,68,110-140`) y la MediaCard de
  ajustes rápidos mostrarían título, artista y ⏮⏯⏭ sin escribir nada.
- Limitaciones:
  - Sin carátula: mpv-mpris solo publica `artUrl` de ficheros locales o yt-dlp, no de un stream Subsonic; con los álbumes
  descargados sí podría.
  - Unos 2,4 % de CPU más mientras suena (medido el 26-oct, `Service.qml:736-737`).

**Paso 2 (el widget completo): un widget de usuario de omamobile.home.** No hace falta parchear el plugin vendorizado.
- Carpeta `~/.config/omamobile/widgets/uke.navidrome-home/`. El id tiene que coincidir con la carpeta y no puede empezar
  por `omamobile.` (`omamobile-widget:56-62,135-160`).
- `manifest.json`:
  `{"schemaVersion":1,"id":"uke.navidrome-home","name":"Navidrome","version":"0.1.0","kinds":["home-widget"],"entryPoints":{"homeWidget":"Widget.qml"},"homeWidget":{"icon":"󰝚","size":[4,2],"min":[3,1],"max":[6,3],"capabilities":["commands"]}}`.
- `Widget.qml`. Recibe `host` (WidgetHost: `foreground`, `dimForeground`, `run`, `launch`, `cached`; `WidgetHost.qml:17-104`),
  `settings` y `editing` (`UserWidgetCell.qml:69-71,105`).
  - Un `FileView` sobre `now.json` con `watchChanges: true`. No necesita capacidad.
  - Carátula: `Image { source: state.cover; fillMode: PreserveAspectCrop }`, con un icono de nota de reserva.
  - Título y artista en negrita y atenuado, con el estilo de `MediaWidget.qml:84-102`.
  - ⏮ ⏯ ⏭: `host.run(["omarchy-shell","navidrome","previous"|"toggle"|"next"])`.
  - Un toque en la carátula: `host.run([...,"player"])`.
  - Estado vacío: «Navidrome parado» y un botón «Aleatorio» (`shuffle`).
  - Barra de progreso interpolada con un `Timer` de 1 s, solo mientras suena y la celda está visible (`host.shown`).
- Límite del contrato: `host.run` admite una orden cada vez y como mucho una cada 2 s por widget (`WidgetHost.qml:48-77`).
  - Poner la UI optimista (cambiar el icono ⏯ al momento).
  - Si molesta, la alternativa es un canal por fichero: el widget escribe `…/uke-navidrome/cmd` con `FileView.setText` y
  el servicio lo vigila. Es inmediato y no lanza procesos, pero se salta las barreras del contrato a propósito.
- Comprobarlo con `omamobile-widget check ~/.config/omamobile/widgets/uke.navidrome-home`; qmllint está.
  - Después: modo edición → Widgets → «Yours» → colocarlo en la página 2, en lugar del `media` repetido (E7).
- **Alternativa:** un integrado `navidrome` en `omamobile.home`.
  - Se añadiría a `REGISTRY`/`WIDGET_ORDER` (`HomeModel.js:26-40`) y se crearía `NavidromeWidget.qml`; `Home.qml:1566`
  resuelve el nombre solo.
  - Pero también tendría que leer `now.json` (no hay `serviceFor` entre plugins), y el parche se perdería al reinstalar
  desde `~/.local/share/omamobile-tablet/plugins`. Peor opción.

**Pruebas:**
- Con el inicio abierto y sin barra: `omarchy-shell navidrome shuffle` → suena, y el widget muestra la carátula en
  menos de 1 s tras la descarga.
- Tocar ⏯, ⏭ y ⏮ seguidos (el límite de 2 s).
- Sin servidor: canciones descargadas y estado vacío.
- `omarchy-shell shell reloadPlugins`: un solo mpv (`pgrep -c mpv`) y el handle del socket se recupera.
- CPU en reposo y sonando (meta: igual que la 0.3, sobre un 1,25 %).
- Volver a serpbar (`omamobile-tablet off`): el panel usa el servicio y no crea un segundo mpv.
