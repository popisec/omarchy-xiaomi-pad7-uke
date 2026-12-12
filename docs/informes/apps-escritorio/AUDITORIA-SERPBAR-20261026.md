# Auditoría de la barra "serpbar" y del escritorio de la tablet uke (26-oct-2026)

Auditoría exhaustiva del plugin `USUARIO.serpbar` (puerto de la barra de *serpantinum* de @ilyamiro a Omarchy),
del gestor de apps de Omarchy y de los plugins propios de la tablet. Ejecutada con **5 subagentes en
paralelo** más trabajo directo del orquestador, sobre la tablet uke en caliente (capturas reales, log de
Quickshell y measurements), no solo lectura de código.

Material completo en la tablet: `/home/omarchy/auditoria/` (`notas/`, `shots/`, `backups/`, `logs/`, `bin/`).

---

## 1. Resumen ejecutivo

| Ámbito | Estado antes | Estado después |
|---|---|---|
| Claude Desktop | instalado (584 MB) | **desinstalado**, Claude Code conservado |
| Módulos de barra muertos | 4 registrados sin plugin detrás | **eliminados** |
| Duplicado de música | 2 widgets de música en la barra | **1** (el tuyo, `uke.navidrome`) |
| Sonidos del plugin | **`dist/assets/sounds/` no existía** → 18 SFX mudos | **38 ficheros** copiados del upstream |
| Imagen de notificación | `pushy.gif` inexistente → popup roto | **recuperada** del upstream |
| Notificaciones | **mudas** y centro de notificaciones vacío | **suenan** y el centro tiene historial |
| Idioma de la barra | inglés (locale `C` + `general.language="en"`) | **español** |
| Apps en el gestor | 26 visibles, 4 duplicados de apps propias | **22 visibles** |
| PNG | — | **313 validados, 0 corruptos** |
| Sistema de idle | **dos** (hypridle + el de serpbar) | documentado (ver §8) |
| Errores QML | WARN constante (`chassis_type`, `c.json`, `pushy.gif`, binding loops) | **reducidos** |

---

## 2. Arquitectura: lo que nadie leía

`USUARIO.serpbar/manifest.json` declara `kinds: ["bar"]` y `entryPoints.bar = Bar.qml`.
**Omarchy carga `Bar.qml` (el adaptador raíz), NO `dist/quickshell/Shell.qml`.** Todo lo que solo se
instanciaba en `Shell.qml` **no existía en tiempo de ejecución**:

| Fichero | Instanciado en | Estado real |
|---|---|---|
| `Launcher {}` | solo `Shell.qml:51` | **no existía** → enganchado (agente C) |
| `Dock {}` | solo `Shell.qml:56` | **no existía** → enganchado (agente C) |
| `PopoutManager {}` (→ `Osd`, `DockAppMenu`) | solo `Shell.qml:54` | **no existía** → enganchado (C) |
| `Clipboard {}` | solo `Shell.qml:52` | huérfano (Omarchy ya da SUPER+V) |
| `Polkit {}` | solo `Shell.qml:53` | huérfano (Omarchy trae agente) |
| `Lock {}` | solo `Shell.qml:47` | huérfano (Omarchy trae `plugins/lock`) |
| `ScreenshotOverlay {}` | solo `Shell.qml:19` | huérfano + **roto** (su IPC no existe) |

Los popups tipo panel (`network`, `volume`, `calendar`, `notifications`, `guide`, `system`, `wallpaper`,
`music`) sí existen: los crea `Main.qml` bajo demanda con `WindowRegistry.js`.

**No hay doble barra**: `hyprctl layers` muestra una sola superficie de barra (namespace `quickshell`,
1600×60 lógicos, `reserved: 0 48 0 0`). La barra nativa de Omarchy no se dibuja porque
`shell.json` → `"bar": {"id": "USUARIO.serpbar"}`.

**El dock no estaba duplicado: no había ninguno.** Omarchy 4.0.6 no trae plugin de dock y la clave
`dock { pinned, position }` de `shell.json` **no la lee nadie** en esta versión.

---

## 3. Lo que se ha corregido

### 3.1 Claude Desktop eliminado, Claude Code conservado
`pacman -Rns claude-desktop` → **584,71 MiB liberados** (`Required By: None`). Proceso cerrado,
`~/.config/Claude/` respaldado en `auditoria/backups/F/Claude-config-backup/`, `.desktop` de usuario
eliminado. Se conserva `uke-claude-code.desktop` → `~/.local/bin/claude` (2.1.310).

**Efecto colateral correcto**: el icono ✳/estrella del cluster izquierdo de la barra era el **icono de bandeja
de Claude Desktop** (`TrayFace.qml` usa `SystemTray.items`). Desaparecer al desinstalarlo es lo pedido.

### 3.2 Cuatro módulos muertos fuera del gestor de apps (`Bar.qml`)
Los plugins instalados son exactamente los 9 directorios de `~/.config/omarchy/plugins/`. Registrados en la
barra sin plugin detrás: `backmeupplz.navidrome` (además duplicaba `uke.navidrome`), `crmne.hyprmoncfg`,
`radimsem.omafind` (el botón lupa que no hacía nada) y `uke.network` (que además tapaba el `omarchy.network`
nativo). Eliminados, más la variable `launcher` que solo usaba la entrada muerta.

### 3.3 El widget de música duplicado → **se queda el tuyo**
La barra mostraba ♪+▶ (módulo `media`, de serpantinum) y ♫ (plugin `omarchy:uke.navidrome`).
Datos que deciden:
- `mpv` corre como `mpv --idle=yes --no-video --input-ipc-server=/run/user/1001/uke-navidrome-mpv.sock
  --load-scripts=no`: lo pilota **el propio plugin `uke.navidrome` por socket IPC** y, con
  `--load-scripts=no`, **no carga `mpv-mpris`**.
- Por tanto **no hay ningún reproductor MPRIS**: el módulo `media` no tenía nada que controlar. Además
  `MprisController.qml` usaba `busName`, propiedad **inexistente en Quickshell 0.3.2** (la real es `dbusName`),
  así que `activePlayerId` caía a `"identity"` y nunca detectaba nada (corregido).
- El `AVISO-NAVIDROME-DEL-DUENO.md` de la tablet lo deja por escrito: *"píldora de Navidrome sí, «media» no"*.

**Layout actual**: `left = [left, workspaces, omarchy:uke.navidrome, tray]`.
El código de `media` no se borra: se puede volver a añadir desde la guía (pestaña Barra) si algún día se usa un
reproductor con MPRIS.

### 3.4 Sonidos: `dist/assets/sounds/` **no existía**
18 efectos de sonido estaban **mudos** y el sonido de notificación apuntaba a una ruta de una instalación
vieja inexistente. Copiados los **38 ficheros** del upstream (`ilyamiro/serpantinum`), y
`notifications.soundFile` corregido a la ruta real. `start/background.wav` venía a **44,6 MB** (96 kHz float)
→ remuestreado a **2,4 MB** (mono 22,05 kHz).

### 3.5 Imagenes: `pushy.gif` / `pushy2.gif` no existían
La animación "pushy" de las notificaciones (`reusables/display/NotificationBox.qml:249`) y el placeholder
(`reusables/layout/Reserved.qml:27`) apuntaban a ficheros **inexistentes en todo el sistema** → el
`ImageBox` fallaba y **el popup de notificaciones no se dibujaba**. Recuperados del upstream
(`master:src/assets/`, 14.520 B y 29.131 B, byte a byte idénticos).

### 3.6 Las notificaciones: mudas y con centro vacío → **suenan y tienen historial**
Quickshell 0.3.2 **solo admite un servidor** de `org.freedesktop.Notifications` (el módulo exporta
`NotificationServer`, no hay cliente). Dos implementaciones en el mismo proceso: la de Omarchy
(`omarchy.notifications`, first-party) y la de serpbar. **Ganaba Omarchy** → serpbar se quedaba sin
tostadas, **su centro de notificaciones siempre vacío** y **su sonido nunca se disparaba**.
Además **Omarchy no tiene ningún sonido de notificación** (no hay `pw-play`/`paplay`/`canberra` en todo
`/usr/share/omarchy/`): las notificaciones mudas eran su comportamiento.

**Solución aplicada**: serpbar es el servidor (`NotificationManager.qml`: `NotificationServer` `active: true`)
y `omarchy.notifications` queda en `shell.json` → `disabledPlugins`. Verificado:
`pw-play ... /dist/assets/sounds/notifications/Curious.mp3` se lanza con cada aviso, y el toast sale con el
diseño de serpbar.

### 3.7 Idioma de la barra → español
Dos motivos encadenados:
1. `settings.json` → `general.language` era `"en"`.
2. El locale del sistema es **`C`/POSIX** → `I18n.qml:systemLanguage()` devolvía `"c"`, que no es un idioma:
   se intentaba leer `assets/languages/c.json` (inexistente) en cada arranque → `WARN` constante.

Correcciones en `singletons/system/I18n.qml`:
- `systemLanguage()`: `"c"`/`"posix"` → `"en"`.
- `t(key, args)`: el 2º argumento ahora admite **mapa de interpolación o texto de reserva**. Antes solo se
  aceptaba el mapa, así que las **394 llamadas** `I18n.t("clave", "Reserva")` devolvían **la clave cruda**.
- `settings.json` → `general.language = "es"` (`es.json` con 1123 claves, `en.json` con 1082).

### 3.8 Cuatro apps duplicadas fuera del gestor de apps
Duplican apps propias y **nunca se han usado** (sin config, binario solo tocado al instalar):
`scrcpy` y `scrcpy-console` (duplican `uke-movil`), `com.github.flxzt.rnote` (duplica `uke-notes`) y
`cafe.avery.Delfin` (duplica `foot`). Ocultas con `NoDisplay=true` en `~/.local/share/applications/`,
el patrón que ya usa la tablet (30 entradas previas). **Lanzador: 26 → 22 apps visibles.**

> `rnote` se comprobó contra las ventanas abiertas: lo que hay en pantalla es **`uke-notes`** (la app propia
> con el lápiz), no RNote. `uke-notes` sigue visible y en uso.

**Bug latente corregido**: `omarchy-refresh-applications` hace
`cp $OMARCHY_PATH/applications/*.desktop ~/.local/share/applications/` y **sobrescribe** las copias sombra de
`Disk Usage` y `Docker` quitándoles el `NoDisplay=true` (volverían al lanzador). Se puso `NoDisplay=true`
también en los ficheros fuente.

### 3.9 Otros bugs corregidos por los agentes
- `singletons/info/SystemInfo.qml`: `FileView /sys/class/dmi/id/chassis_type` no existe en ARM → WARN en cada
  arranque. Ahora se lee como campo 8 de `hwProc` (`isDesktop=false` por batería).
- `singletons/audio/MprisController.qml`: `busName` → `dbusName` (Quickshell 0.3.2).
- `singletons/audio/Sounds.qml`: `candidates()`/`shq()`/`playScript()`/`_reallyPlay()` — resolución de rutas
  candidatas (`ruta pedida` → `<assets>/<sub>/x` → `<assets>/notifications/x` → `<assets>/x` → sonido del
  sistema) en vez de lanzar `pw-play` contra rutas muertas.
- `reusables/media/WavySeekBar.qml:64`: `setPaused() cannot be used when animation isn't running`.
- `reusables/display/MarqueeText.qml:101`: `property variant source` → **`property Item source`** (con `variant`
  Qt no renderiza el item al shader y avisa `'source' does not have a matching property`).
- `singletons/system/FirstLaunch.qml:47`: `Qt.resolvedUrl("../serp/Start.qml")` resolví­a a una ruta inexistente
  (el real es `dist/quickshell/serp/Start.qml`) → **la pantalla de bienvenida nunca cargaba**.
- `network/NetworkPopup.qml:220,363`: `network/error.wav` no existe → `network/disconnect.wav`.
- `assets/themes/Nightfox.json` estaba a **0 bytes** → `theme_sorter.py` lo saltaba en silencio y **el tema no
  existía** en el selector. Reconstruido (selector: 106 → 107 presets).
- `settings.json` → `bar.monitors.ANMITE`: monitor inexistente (el solo real es `DSI-1`).
- `quickactions/actions/Dock.qml`: `Caching.qsDir + "/applauncher/app_fetcher.py"` → el directorio es
  `launcher/` y el fichero **no existe** → la acción «dock» del panel rápido está rota.
- `settings.json` → `dock.apps`: las 5 entradas eran **del portátil** (`steam`, `opencode-desktop`,
  `mullvad-browser`, `zcode-USUARIO`, `tabby`) y **ninguna existe en la tablet**; además los nombres con puntos
  no resolvían icono (cuadrado magenta). Sustituidas por 6 reales con icono resoluble.
- `~/.cache/omarchy/serpbar/launcher/last_tab.txt` no existía → WARN en cada apertura.

---

## 4. Inventario de la barra (15 módulos + 8 de plugin, todos verificados en pantalla)

| Módulo | Cara | Qué muestra | Estado |
|---|---|---|---|
| `left` | `LeftFace` (icon) | engranaje→guía + lupa→`uke.launcher` | OK |
| `workspaces` | `WorkspacesFace`→pills/numbers/pacman | escritorio activo + primer vacío | OK |
| `focus` | `FocusFace` | título de la ventana activa | OK (fuera de la barra) |
| `media` | `MediaFace` | ♪ + ▶ / título | **fuera del layout** (sin MPRIS) |
| `vis` | `VisFace`→`Visualizer` | 16 barras | OK (fuera) |
| `tray` | `TrayFace` | iconos SNI | OK |
| `timedate` | `TimeDateFace`→classic/material/badge | hora + fecha | OK (3 variantes probadas) |
| `info` | `InfoFace` | grabación/temporizadores | OK (invisible sin contenido) |
| `weather` | `WeatherFace` | icono + temperatura | OK (fuera) |
| `sysmon` | `SysMonFace` (circle) | CPU %, RAM %, **temp °C** | OK |
| `kb` | `KbFace` | distribución de teclado | OK (fuera) |
| `wifi`/`bt`/`vol`/`bat` | button/text | SSID · On · % · % | OK |
| `omarchy:*` (8) | `PluginFace`→`PluginPill` | puzzle, grid Tailscale, candado, ♫ | OK |

El "38"/"40" del centro **no es un número raro: es la temperatura de la CPU en °C** (`sysmon` pinta 3 círculos:
CPU %, RAM % y temp como número).

---

## 5. Shaders y animaciones

**27 `.frag` + 27 `.qsb`, los 27 referenciados y ninguno ausente.** Barrido inverso de todas las rutas
`assets/shaders/…` del QML → 0 referencias rotas. Los `visualizer_*` solo parecían huérfanos porque
`Visualizer.qml:231` compone el nombre con un ternario.

Comparación uniform a uniform: **ningún shader recibe menos properties de las que declara** (la causa típica
del "efecto en negro"). Las que sobran son helpers que el QML pliega en un `vec4` (`radii`, `fillet`, `box`,
`srcRect`).

Grupos: `audio` (seekbar_wave, visualizer_{bars,wave,ring_wave}), `effects` (curtain_wipe, liquid_glass,
screen_wipe, vignette), `fluid` (fluid_wave, liquid_fill, logo_water_wave), `gauges` (circular_wave_gauge,
clock_lumen_dial, clock_second_arc), `transitions` (wallpaper_blend, wallpaper_transition), `ui` (corner_cutout
en 25 sitios, dashed_ellipse, grid_pattern, loader_blob, marquee_scroll, rounded_mask), `vfx` (eq_lightning,
node_beams_clipped), `widgets` (pacman, widget_outline).

**Rendimiento**: `quickshell` ≈ **20–24 % de un núcleo y 418 MB RSS** en reposo. Los sospechosos son los
**binding loops** (§6), no los shaders (blur/liquid/fluid están apagados: `blurBackground: false`).

---

## 6. Lo que queda pendiente de arreglar

| # | Qué | Dónde | Prioridad |
|---|---|---|---|
| 1 | **Binding loop** `glassBackdropItem` (decenas de WARN/min) | `bar/TopBar.qml:828` + `bar/BarModule.qml:38,109` | **alta** (ruido + CPU) |
| 2 | **Iconos con puntos no resuelven** → cuadrado magenta en el lanzador (Apuntes, Celluloid, Document Viewer, Files) | `launcher/Launcher.qml:1772-1779` (`image://icon/<nombre>`) | alta |
| 3 | `quickactions/actions/Dock.qml` → `app_fetcher.py` inexistente | acción «dock» rota | media |
| 4 | `SideMusicPopout` inalcanzable con barra horizontal (solo se invoca desde `verticalBody`) | `bar/faces/media/MediaFace.qml:364-374` | media |
| 5 | `dist/scripts/screenshot.sh` llama a un IPC (`screenshotOverlay`) que solo vivía en `Shell.qml` | no hace nada | baja (Omarchy cubre PRINT) |
| 6 | `popups/DesktopMenu.qml` y `TrayBase.qml` sin prueba visual (no hay herramienta de clic en la tablet: `ydotool` no está, `wtype` solo teclea) | sin probar | baja |
| 7 | **SIGSEGV de Quickshell 0.3.2** en `comparesEqual(QDir…)` ← `QQmlTypeLoader::interceptUrl` al crear componentes en caliente | crashes en `~/.cache/quickshell/crashes/` | media |
| 8 | `Ui/WidgetButton.qml:42` → `hideTooltip is not a function` en el `PluginBarApi` de widgets de terceros | host Omarchy | baja (transitorio) |

---

## 7. PNG e imagenes: auditoría completa

- **313 PNG** validados con `file --mime-type` **y** `magick identify` (decodificación real):
  **0 corruptos, 0 truncados, 0 de 0 bytes**.
- **0 symlinks rotos** en `~/.config/omarchy`, `/usr/share/omarchy`, `~/.local/share/icons`,
  `/usr/share/icons/hicolor`, `/usr/share/pixmaps`.
- **0 `.desktop`** con `Icon=` absoluto inexistente. Los SVG propios intactos.
- El único "raro" (`/usr/share/omarchy/default/chromium/extensions/copy-url/icon.png` → symlink relativo) es
  **correcto**: resuelve a `/usr/share/omarchy/icon.png`.
- Los "PNG ausentes" que salen al buscar referencias en el QML (`$TMP_DIR/${trackHash}_blur.png`, `{iid}.png`…)
  son **rutas generadas en tiempo de ejecución**: falso positivo.
- **Conclusión: no había ningún PNG roto.** Lo roto eran dos **GIF** (§3.5) y la ruta del **sonido** (§3.4).
- Upstream vs port: de los 302 ficheros de `src/assets` + `src/scripts`, **44 no están** en `dist/`: 38
  **fuentes** (2–13 MB cada una; el selector solo ofrece las 4 presentes), 4 scripts y 2 shaders de huella.
  **Ninguno está referenciado por el QML portado** → son restos del upstream, no bugs.

---

## 8. Sistema de idle: dos planificadores conviviendo

- `hypridle` (sistema): atenuar 2 min / pantalla fuera 3 min / **suspender 15 min**.
- serpbar `idle` (`settings.json`): dim 150 s / lock 300 s / dpms 450 s / **suspend 600 s**.

El de serpbar **sí** respeta la cafeína (`manualInhibit` → `isIdleSystemActive = idleEnabled && !manualInhibit`),
pero **`hypridle` no**: hace `systemctl suspend` directamente, y un inhibidor de tipo `idle` (que es el que crea
la barra: `systemd-inhibit --what=idle --mode=block`) **no bloquea una suspensión explícita**. De ahí la queja
original. Solución en curso por el subagente de suspensión (ver `SUSPEND-CAFEINA-20261026.md` en la tablet).

**Y un dato de batería que encaja**: la suspensión en s2idle **no consume nada** (mediana 0 mW; 0,0 % en el
tramo más largo sin cargador) → suspender no es un problema de energía, es de usabilidad. Ver
`bateria-energia/MAPA-CONSUMO-LINUX-20261026.md`.

---

## 9. Preguntas para el dueño

1. **Barra nativa muerta**: `shell.json` conserva el layout de la barra nativa de Omarchy (`omarchy.agents`,
   `omarchy.elsewhen`, `omarchy.weather`, `omarchy.system-update`, `omarchy.indicators`,
   `omarchy.keyboard-layout`, `omarchy.monitor`) pero al estar sustituida por serpbar **no se dibuja**.
   ¿Se recupera alguno en la barra de serpbar (p. ej. `omarchy.agents` o el aviso de actualizaciones) o se
   limpia `shell.json`?
2. **Teclado en pantalla**: `omarkyy.tablet` (el plugin del teclado táctil) estaba en el layout de la barra
   **nativa** y **no** en el de serpbar → se perdió el botón visible. El demonio `osk-daemon` **arranca solo**
   y el teclado funciona, pero no hay forma de invocarlo desde la barra. ¿Se añade
   `omarchy:omarkyy.tablet` a la zona derecha?
3. **Batería en la barra**: `omarchy:uke.bateria` ("Bateria exacta", %+W+perfil) está registrado pero **fuera
   del layout**; la barra muestra la `bat` genérica (redondeada) y el panel de Omarchy da el 67,2 % exacto.
   ¿Se sustituye `bat` por `omarchy:uke.bateria`?
4. **Idle**: ¿qué sistema de idle queda? Propuesta: dejar **hypridle** (lo controla el sistema y ya sabe de la
   cafeína) y desactivar el de serpbar, o al revés.
5. **Apps visibles**: se han dejado por si las quieres — `Komikku`, `Foliate`, `Fractal`, `Loupe`, `Papers`,
   `Text Editor`, `Celluloid`, `Nextcloud Desktop`. (Hay `~/Nextcloud/Notes/`, así que Nextcloud parece en uso.)
6. **Fuentes**: 38 del upstream no están en el port (el selector solo ofrece 4: AdwaitaMonoNerdFont,
   JetBrainsMono ×2, SymbolsNerdFontMono). ¿Se instalan (~100 MB) para que el selector ofrezca las de verdad?
7. **Notificaciones**: ahora serpbar es el servidor (suena y el centro tiene historial) y el plugin
   `omarchy.notifications` está desactivado, con lo que la sección "Notifications" del **panel nativo** de
   Omarchy queda vacía. ¿Se prefiere al revés (Omarchy como servidor, sin sonido y sin centro de serpbar)?
8. **`media` en la barra**: si algún día se usa mpv con MPRIS, `media` se puede volver a añadir desde la guía.

---

## 10. Cómo reproducir la auditoría

En la tablet, `/home/omarchy/auditoria/bin/`:
- `shot.sh <nombre>` — captura PNG de la pantalla.
- `reload.sh` — recarga el shell (con lock compartido; **falla visiblemente** si no recarga).
- `qsc <cmd> [target] [arg]` — IPC del shell (`qsc open guide`, `qsc toggle network`…). **3 argumentos
  obligatorios**: `handleCommand` los exige y con `-q` el error se pierde en silencio.
- `errs.sh [min]` — errores QML/WARN de Quickshell.
- `hyprq <args>` — `hyprctl` con el env del usuario (la firma no está en el env del propio Hyprland, sino en
  el de sus clientes).
- `referencias.py` — **detector de referencias colgantes** del plugin (rutas QML, assets, scripts, caras de
  módulo). Es el control estático que destapó los bugs de rutas.
- `analiza-bateria.py` — análisis del histórico de batería (`/var/log/uke-bateria/`).
- `verificar.sh` — verificación de integración final (recarga, errores, referencias, módulos vs plugins,
  apps visibles, Claude, assets, capturas de cada popup, inhibidores).

Notas de los agentes en `/home/omarchy/auditoria/notas/`:
`A-widgets-media.md`, `A-para-B.md`, `AVISO-NAVIDROME-DEL-DUENO.md`, `B-barra.md`, `C-popups.md`,
`E-shaders-assets.md`, `F-apps.md`, `HALLAZGOS-ORQUESTADOR.md`, `BATERIA.md`.
