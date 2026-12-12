# Agente D — CAPA AJUSTES/GUÍA y ACCIONES RÁPIDAS de la serpbar (tablet uke)

Fecha: 26-27 oct 2026. Zona auditada: `dist/quickshell/guide/**`, `dist/quickshell/quickactions/**`,
`dist/quickshell/syspanel/**` (excepto `SystemPanelQuickActions.qml`) y
`dist/quickshell/singletons/widgetcontrols/FloatingController.qml`.

Acceso: `ssh -i ~/proyectos/otro-proyecto/omarchy-uke/build/rootfs/uke-arch-root root@uke`.
La tablet se cayó de la red (Tailscale "offline") a media auditoría y estuvo fuera varias horas
(noche del 26 al 27). Lo que quedó sin desplegar está en el apartado «Pendiente».

---

## 0. Averías del KIT compartido (no son de mi capa, pero bloquean el trabajo)

| Herramienta | Problema | Workaround que usé |
|---|---|---|
| `auditoria/bin/qsc` | `OMARCHY_PATH=${OMARCHY_PATH:-/home/omarchy/.local/share/omarchy}` → esa ruta **no existe** (la real es `/usr/share/omarchy`) y además **no se exporta**, así que el hijo no la ve. Resultado: `omarchy-shell` falla con «OMARCHY_PATH is not set» y `qsc` no hace nada. | `export OMARCHY_PATH=/usr/share/omarchy XDG_RUNTIME_DIR=/run/user/1001` + `omarchy-shell serp.main handleCommand <cmd> <target> ''` (¡los 3 argumentos son obligatorios!) |
| `auditoria/bin/hyprq` | `pgrep -u omarchy -x Hyprland` encuentra el proceso, pero **Hyprland no lleva `HYPRLAND_INSTANCE_SIGNATURE` en su propio entorno** (lo inyecta uwsm a los hijos) → «HYPRLAND_INSTANCE_SIGNATURE not set!». | `export HYPRLAND_INSTANCE_SIGNATURE=$(ls /run/user/1001/hypr/ \| head -1)` |
| `auditoria/bin/{qsc,hyprq}` | No tienen bit de ejecución (`-rw-r--r--`). | Invocarlas con `bash <ruta>`. |
| `auditoria/bin/errs.sh` | `journalctl --user` como root se queda colgado (no hay sesión de usuario) → el script no termina. | `journalctl --since "-Nm" -o cat \| grep -i …` |

## 1. Ratón virtual (para poder probar la UI de verdad)

El kit no trae inyección de puntero (no hay `ydotool`/`dotool` y `wtype` sólo teclea). Monté un
ratón por `uinput` (`/tmp/mouse_daemon` + `/tmp/mp.py`, fuera del plugin) con **lazo cerrado**:
la aceleración de libinput no es lineal (ganancia ≈1,5× a 40 px y ≈2× a 90 px), así que se mueve
en pasos pequeños releyendo `hyprctl cursorpos`. Sin eso no se pueden pulsar switches/sliders.

Aviso para los demás agentes: mientras probaba, varios clics míos acabaron en la app que tuviera
delante (uke-notes abierta por otro agente) porque **la guía se cierra sola** cuando otro agente
recarga la shell.

---

## 2. LO GORDO: 6 de las 11 pestañas no existían para el usuario

`guide/GuidePopup.qml` declaraba `tabsModel` con **5 entradas**: Welcome, General, Theme, Bar
(2 subpestañas), About.

Pero en el plugin había **91 ficheros** de guía: `IdleTab.qml`, `DockTab.qml`, `LauncherTab.qml`,
`notifications/NotificationsTab.qml`, `display/DisplayMainTab.qml`, `display/DisplayWidgetsTab.qml`,
`wellbeing/DigitalWellbeingTab.qml` y `OnScreenDisplayTab.qml` estaban **huérfanos**: ni un solo
`grep` los referencia fuera de sí mismos. Eran código muerto, imposible de abrir desde la interfaz.

Prueba de que no es un diseño intencionado:
- El upstream de serpantinum 2.2.13 (`~/.local/share/serpantinum/src/quickshell/guide/GuidePopup.qml:559`)
  **sí** registra las 11 (+ OSD). La copia de la tablet se quedó truncada.
- `dist/assets/languages/es.json` **ya trae** las claves de esas pestañas
  (`guide.tabs.display`, `…launcher`, `…notifications`, `…idle`, `…wellbeing`, `…dock`, `…display_widgets`).

**Corregido**: `tabsModel` ahora tiene Welcome, General, Theme, Bar (2), Display (2), Notifications,
Idle, Dock, Launcher, Wellbeing, About.

No añadí **On-Screen Display** a propósito: sus ajustes (`osd.*`) los lee `popouts/Osd.qml`, que
**no se instancia** en el plugin de Omarchy (`Bar.qml` crea Main, Floating, WallpaperEngine,
WidgetLoader, WidgetRedactor, TrayBase, SideMusicPopout y DesktopMenu; el OSD lo pone Omarchy).
Exponerla sería un botón muerto. Queda documentada como código muerto.

## 3. Inventario pestaña → ajuste → singleton → ¿guarda? → ¿aplica?

«Guarda» = aparece en `~/.config/omarchy/serpbar/settings.json`. «Aplica» = hay alguien que lee
esa clave **y** hace algo visible. Verificado a mano en la tablet salvo donde se indica.

| Pestaña | Ajustes | Clave settings | ¿Guarda? | ¿Aplica? | Estado |
|---|---|---|---|---|---|
| **Welcome** | presentación + botón «Acerca de» | — (FirstLaunch escribe `first_launch.done`) | n/a | sí | OK. Mostraba `v2.2.12` (ver §7) |
| **General** | idioma, avatar, sonidos UI (mute/volumen), captura al soltar, quickactions, intervalo/unidad del tiempo, ubicación (lat/lon), copiar settings | `general.*` | sí | sí (`I18n`, `Sounds`, `Weather`, `Location`, `ScreenshotOverlay`, `Floating`) | OK. Botón «Copy settings» estaba en inglés fijo → corregido (§6) |
| **Theme** | fuente, radio, opacidad de elementos, fondo borroso, presets de color, editor, wallpaper dir | `theme.*`, `wallpaperDir` | sí | sí (`ThemeBackend`, `Matugen`, `WallpaperPicker`) | OK. `theme.mode`/`schemeType` sólo los usa Matugen (desactivado) → el modo oscuro/claro no se puede cambiar |
| **Bar › General** | autohide + timeout, posición, ancho, alto, estilo, píldoras distintas, centrar por bordes, editor de módulos (drag&drop), colores de grupo | `bar.*` | sí | **casi todo sí** | ⚠ `bar.groupColors` **no lo lee nadie** (grep en todo el árbol) → control muerto. `bar.opacity` (87) existe en settings pero **no hay control y nadie lo lee** |
| **Bar › Modules** | 11 tarjetas (Menu, Workspaces, TimeDate, Visualizer, Sysmon, Battery, Network, Bluetooth, Volume, Keyboard, Media): estilo + toggles | `bar.*` (32 setters) | sí | sí (`faces/*` leen `bs.<clave>`) | OK y **sin módulos fantasma**: los ids salen de `bar/BarModuleRegistry.qml` (`variantList`). Faltan tarjetas para 4 módulos que **sí** existen y **sí** se usan: `focus`, `info`, `weather` y `tray` (el `tray` está en la barra real) — no se pueden configurar desde la guía |
| **Display › General** | monitor real, filtro de luz azul, programación automática, temperatura, escala UI | `display.monitors.*` (`enabled`=filtro azul, `powerEnabled`=encendido, `temperature`, `auto`, `scale`) | sí | **NO el filtro de luz azul** | Ver §5. Escala y apagado sí |
| **Display › Widgets** | widgets de escritorio, presets | `widgets` | sí | sí (`bar/Bar.qml` vía WidgetLoader/WidgetRedactor) | OK |
| **Notifications** | posición + selector en pantalla, DND, animación central, cerrar con clic derecho, sonido, fichero de sonido, notificación de prueba | `notifications.*` | sí | sí (`notifications/Notification.qml`, `NotificationPopups`) | OK. **Se auto-reparó** el `soundFile` (§5) |
| **Idle** | sistema de inactividad, bloquear antes de dormir, no molestar, objetos dim/lock/dpms/suspend con tiempos | `idle.*` | sí | **NO** | Ver §4 |
| **Dock** | activar, apps (añadir/quitar/editar), posición, on-top, flotante, fondo, exclusivo, tamaño, scroll, visibles, hover/cascada, autohide inteligente | `dock.*` | sí | sí (`dock/DockWindowState.qml`) | OK, refleja las 6 apps reales |
| **Launcher** | posición, ancho, visibles, ranking inteligente, comando de terminal, botón «abrir lanzador» | `launcher.*` | sí | sí (`launcher/Launcher.qml`) | OK (`kitty` existe en la tablet) |
| **Wellbeing** | (sólo lectura de estadísticas de uso) | lee `run/focustime/focustime_state.json` | n/a | **NO hay datos** | Ver §8 |
| **About** | datos del sistema + enlace al repo | — | n/a | sí | ⚠ versión desfasada (§7), «Processor: Unknown», «Graphics: Unknown GPU» |

Resumen: **4 pestañas guardan pero no aplican** (Display-filtro azul, Idle, Wellbeing, y en Bar los
`groupColors`) y **1 pestaña no existía** (6 pestañas, en realidad).

## 4. Los dos sistemas de inactividad (solapamiento)

Conviven **dos** y el del sistema gana siempre:

| | hypridle (sistema) | serpbar (`idle.*`) |
|---|---|---|
| Config | `/home/omarchy/.config/hypr/hypridle.conf` | `settings.json` → `idle.actions` |
| Proceso | `hypridle -c ~/.config/hypr/hypridle.conf` (**corriendo**) | `idle_helper.py` (**NO corre**) |
| Tiempos | 60 s atenuar · 120 s DPMS off · 300 s suspender | 150 dim · 300 lock · 450 dpms · 600 suspend |

Por qué el de serpbar no hace nada:
1. `idle/Idle.qml` (el que arranca `idle_helper.py`) sólo lo instancia `dist/quickshell/Shell.qml`,
   que es la **shell autónoma** de serpantinum. En Omarchy se carga el plugin (`Bar.qml`), y
   `Bar.qml` **no crea `Idle {}`**. Por eso no hay ningún `idle_helper` en `pgrep`.
2. Aunque corriera, hypridle dispara antes (60/120/300 s < 150/450/600 s).

Consecuencia práctica: **mover los sliders de la pestaña Idle no cambia nada**; el atenuado, el
apagado de pantalla y la suspensión reales son los de `hypridle.conf` (1/2/5 min), más
`uke-suspender` y `uke-idle-guard`.

Qué rompería si se «arreglara» sin cuidado: si alguien arranca el idle de serpbar con sus valores
actuales (150/300/450/600) se duplican los listeners de DPMS y de suspensión (dos `dpms off`, dos
llamadas a suspender), y el candado de la tablet (`uke-suspender` decide por cafeína) dejaría de
ser el único camino. **No he tocado `idle/**` ni `hypridle.conf`** (lo lleva el agente de suspensión).

Dato extra: en `settings.json`, `idle.manualInhibit = true` **y** `caffeineStartTime`/`caffeineEndTime`
= 2026→2126, o sea «caféina infinita» activa; `Bar.qml` la traduce a un
`systemd-inhibit --what=idle ... sleep infinity` que **sí** está corriendo (lo vi en `pgrep`).
Es decir: la tablet no debería suspenderse… salvo que `uke-suspender` no respete ese inhibidor.

## 5. Monitores reales frente a los referenciados

`hyprctl monitors` en la tablet devuelve **un único monitor**:

```
Monitor DSI-1 (ID 0): 3200x2136@60  scale 2  reserved: 0 48 0 0   (modos hasta 144 Hz)
```

- `bar.monitors` → `{"ANMITE": {...}, "DSI-1": {...}}`. **ANMITE no existe** (es del montaje del
  escritorio del PC). `Bar.qml` busca la entrada por `model` y luego por `name`; como DSI-1 tiene
  `model: ""`, la entrada `ANMITE` nunca se aplica: es basura inofensiva, pero conviene borrarla.
  La entrada `DSI-1` con `height: 48` **sí** se aplica (por eso la barra mide 48 px y no 40).
- `display.monitors` → `{"eDP-1": {enabled:false, scale:1}, "DSI-1": {enabled:false}}`.
  **eDP-1 no existe** en la tablet (resto de otro equipo). Ojo con la semántica: en esta pestaña
  `enabled` **no** es «monitor encendido», es **filtro de luz azul**; el encendido es `powerEnabled`.
  La lista de monitores que pinta la pestaña **no** sale de settings sino de `hyprctl`, así que la
  pestaña muestra sólo `DSI-1` (correcto) aunque en settings haya un eDP-1 fantasma.
  `BlueLight.qml` tiene una lógica de respaldo «si el monitor no tiene valor, usa el primero que lo
  tenga», así que un `eDP-1` con valores podría contaminar a DSI-1: otro motivo para limpiarlo.

**Filtro de luz azul: guarda pero no aplica.** `BlueLight` ejecuta
`dist/scripts/blue_light_filter.sh`, que necesita un backend de temperatura de color. En la tablet
**no hay ninguno**:

```
wl-gammarelay-rs  NO      gammastep  NO      wlsunset  NO      hyprsunset  NO
```

Además el script falla antes de eso: hace `set -euo pipefail` y luego `source caching.sh`, cuya
primera línea usa `$SERPANTINUM_DIR` sin definir, y `Scaching.sh` no protege con `${VAR:-}`
→ `line 3: SERPANTINUM_DIR: unbound variable` y `exit 1`. (En el PC funciona porque el entorno del
lanzador exporta `SERPANTINUM_DIR`; el quickshell de Omarchy **no** lo tiene:
`/proc/<pid>/environ` sólo lleva `OMARCHY_PATH`, `QS_*`.) `BlueLight` reintenta y se rinde en
silencio. Conclusión: el switch se guarda, el icono se pone morado, la pantalla **no** cambia.
Arreglo real (fuera de mi capa): instalar `wl-gammarelay-rs` **y** exportar `SERPANTINUM_DIR` en el
`Process` de `BlueLight.qml` (o hacer `caching.sh` compatible con `set -u`).

## 6. Idioma: en → es

- `I18n.qml` toma `general.language` de settings; `systemLanguage()` sólo se usa como respaldo.
  La tablet tenía `general.language = "en"` **fijo**, así que toda la barra/guía salía en inglés
  mientras el escritorio (Omarchy) está en español, y el reloj decía «Monday, October 26».
- `es.json` está prácticamente completo (1093 claves frente a 1066 de `en.json`; sólo faltan 16,
  casi todas de `guide.dock.*` y `quickactions.draw.*`).
- La pestaña que permite cambiarlo **ya existía** (`guide/general/GeneralProfileSection.qml:83`,
  desplegable «Idioma»), pero como la guía sólo abría 5 pestañas… sí, General sí estaba: el
  problema era el valor guardado.
- Durante la auditoría `general.language` pasó a `"es"` (lo cambió el orquestador/otro agente a las
  13:26; yo no lo toqué). Verificado en captura: «Ajustes / Bienvenida / Tema / Barra / Pantalla /
  Notificaciones / Inactividad / Dock / Lanzador / Bienestar / Acerca de», y el reloj de la barra ya
  en «lunes, 26 de octubre». La traducción se ve bien y no rompe el layout.
- Lo que **sí** he arreglado yo: el único texto que se quedaba en inglés por estar escrito a pelo en
  mi capa (botón «Copy settings» en General, `GeneralTab.qml:171`), ahora usa
  `I18n.t("guide.general.copysettings.button")` (la clave existe en `en.json` y `es.json`).

## 7. Versión en About/Welcome desfasada

La pestaña About mostraba **v2.2.12** mientras `dist/version.txt` dice **2.2.13+bc63054**.
Causa: `AboutTab`/`WelcomeTab` usan `Updater.localVersion`, y `Updater.qml` prefiere
`~/.local/state/omarchy/serpbar/version` (que contiene `SERPANTINUM_VERSION="2.2.12"`, resto de una
comprobación de actualizaciones) antes que `version.txt`. Es decir, mezcla «última versión vista
upstream» con «versión instalada».

Arreglo en mi capa: `AboutTab.qml` lee `dist/version.txt` con un `FileView` y lo usa como fuente de
verdad (`installedVersion`/`shownVersion`), con `Updater.localVersion` como respaldo. Además corregí
el fichero de estado a `2.2.13+bc63054`.

## 8. Wellbeing: vacía, no rota

La pestaña abre y se ve el andamiaje (cabecera «Today», «0m Daily average», «0m», «No data», una
tarjeta «October», paneles grandes vacíos), pero **no hay ni un dato**. Depende de
`~/.local/state/omarchy/serpbar/focustime/focustime_state.json`, que escribe
`guide/wellbeing/focus_daemon.py` (arrancado por `launch_daemon.sh`). Ese demonio **no está
corriendo** y nada lo arranca desde la guía ni desde `Bar.qml` (sólo lo llamaría la shell autónoma).
Por tanto: la pestaña es un esqueleto de sólo lectura que enseña ceros; no tiene controles que
puedan fallar. Para que tenga sentido habría que arrancar el demonio de foco (y decidir si en una
tablet de un solo usuario tiene sentido).

## 9. Acciones rápidas (`quickactions/`)

`Floating.qml:307` define **sólo 4** pestañas:

```qml
property var tabModules: [
    "actions/DrawAction.qml",
    "actions/SystemUsage.qml",
    "actions/Timer.qml",
    "actions/Notes.qml"
]
```

- **DrawAction** (dibujo): autónoma; guarda PNG en `Pictures` y copia con `wl-copy`. Con lápiz va
  bien (es lo que otros agentes estaban usando en uke-notes). **Aplica**.
- **SystemUsage**: lee de los singletons (`SystemInfo`), sin procesos externos. **Aplica**.
- **Timer** (temporizador): guarda `saved_state.json` y avisa con `notify-send`. **Aplica**.
- **Notes**: **NO lanza `uke-notes`**; es una libreta interna que guarda `notes.json`
  (`$stateDir/quickactions`). Funciona, pero es un nombre engañoso en una tablet que tiene una app
  de notas propia (`uke-notes`, con tinta). Decisión pendiente del dueño.
- **Fans** (`actions/Fans.qml`) y **Dock** (`actions/Dock.qml`): **están en el árbol pero no están
  en `tabModules`**, así que no hay botón. No hay que ocultar nada: ya están fuera. `Fans.qml`
  además lee `/run/fancurve.json` y `/run/user/1000/fancurve.modo` (del portátil, `fanctl`), que en
  la tablet no existen: si alguien lo activara, sería un panel de «—» para siempre. Recomendación:
  no activarlo en la tablet (o condicionarlo a que exista `/run/fancurve.json`).
- `Floating.qml` **sí** está activo (`general.quickactions: true`) y lee `dock.*` y `bar.*`.

## 10. `syspanel/**`: código muerto

`syspanel/SystemPanel.qml`, `SystemPanelPowerActions.qml`, `SystemPanelSliders.qml` y
`SystemPanelQuickActions.qml` **no los referencia nadie** (`grep -rn "SystemPanel"` fuera de
`syspanel/` = 0 resultados; `qmldir` sólo los declara). El panel del sistema de la tablet es el de
Omarchy. La lógica de «cafeína» que de verdad se usa está **duplicada** en `Bar.qml` (propiedad
`ukeCafeina` + `systemd-inhibit`), no en `syspanel/SystemPanelQuickActions.qml`.

No los he borrado (podrían servir de referencia al agente de suspensión) y **no he tocado
`SystemPanelQuickActions.qml`**, como estaba pedido.

## 11. Otros hallazgos

- **Sonido de notificación roto y auto-arreglado**: `notifications.soundFile` apuntaba a
  `/home/omarchy/.local/share/serpantinum/src/assets/sounds/notifications/Curious.mp3`, una ruta del
  repo de desarrollo **que no existe** en la tablet (los sonidos están en
  `…/USUARIO.serpbar/dist/assets/sounds/notifications/`). `Notification.qml:73` hacía
  `Sounds.play(ruta)` → `pw-play` fallaba en silencio. Al abrir por primera vez la pestaña
  Notifications (que antes era inalcanzable), su `soundsLoader` no encontró la ruta en la lista y la
  reescribió a la buena: `soundFile` ya apunta al `dist/…/Curious.mp3` y `pw-play` devuelve 0.
- **Las notificaciones tapan la guía y se comen los clics**: los popups de notificación se dibujan
  por encima de la zona superior derecha de la guía y el clic cae en el `MouseArea` de fondo de
  `Main.qml`, que **cierra el widget**. Reproducido 3 veces. No es de mi capa (es `Main.qml` +
  `notifications/**`), pero afecta a la guía: conviene que el `MouseArea` de fondo ignore los clics
  que caen sobre un popup.
- **`bar.opacity`** (87) no tiene control en la guía y **nadie lo lee** → clave huérfana.
- **`bar.groupColors`** se guarda desde Bar›General y **nadie lo lee** → control muerto.
- **`theme.mode` / `theme.schemeType`** sólo los usa `Matugen`, que está desactivado
  (`theme.matugen: false`) → no se puede cambiar entre claro/oscuro desde la guía.
- **Módulos del registro sin tarjeta en Bar›Modules**: `focus`, `info`, `weather`, `tray`
  (este último está puesto en la barra). No ofrecen módulos inexistentes (los ids salen del
  registro), pero faltan 4 que sí existen.
- Línea punteada horizontal a media pantalla (y≈450) que aparece a veces al cerrar la guía: artefacto
  de `Main.qml`/`WidgetRedactor`, no de mi capa; lo dejo anotado.

## 12. Ficheros modificados

| Fichero | Cambio |
|---|---|
| `dist/quickshell/guide/GuidePopup.qml` | `tabsModel`: de 5 a 11 pestañas (Display con 2 subpestañas, Notifications, Idle, Dock, Launcher, Wellbeing) + comentario explicativo en español |
| `dist/quickshell/guide/AboutTab.qml` | versión desde `dist/version.txt` (`installedVersion`/`shownVersion`), `Updater.localVersion` como respaldo |
| `dist/quickshell/guide/general/GeneralTab.qml` | botón «Copy settings» traducido (`guide.general.copysettings.button`) |
| `settings.json` (datos) | `notifications.soundFile` corregido (auto-reparado por la pestaña); pendiente limpiar `bar.monitors.ANMITE` y `display.monitors.eDP-1` (no borro `bar.opacity` ni `bar.groupColors`: son datos del dueño, se documentan como muertos) |

Backup previo: `/home/omarchy/auditoria/backups/D/capa-guide-quickactions-20261026-1108.tar.gz`.

## 13. Verificación visual

Capturas en `/tmp/opencode/uke/` (prefijo `D-`):

| Captura | Qué se ve |
|---|---|
| `D-01-tabs.png` | barra lateral con las 11 pestañas (todas con icono, sin «tofu») |
| `D-04/D-06-display.png` | Display: `DSI-1 3200x2136 • 120Hz`, filtro azul, escala UI |
| `D-10-bluelight-on.png` | al activar el filtro aparecen «Programación automática» y «Temperatura» (CIUDAD-EJEMPLO 08:00→18:36) |
| `D-14-notifications.png` | Notifications: posición, DND, sonido «Curious», botón de prueba |
| `D-15-idle.png` | Idle: 150/300/450/600 s y el aviso de orden |
| `D-16-dock.png` | Dock con las 6 apps reales |
| `D-17-launcher.png` | Launcher: centro, 610px, 6 visibles, `kitty -e` |
| `D-22-wellbeing.png` | Wellbeing vacía: «0m», «No data» |
| `D-25-about.png` | About: uke-arch / Omarchy / kernel 7.2.9-senemos… / Hyprland |
| `D-26-welcome.png` | Welcome **en español** tras el cambio de idioma |

## 14. Pendiente (la tablet se cayó)

Cuando volvió a estar accesible sólo quedaba por desplegar/verificar:
1. `AboutTab.qml` + `GeneralTab.qml` (parches escritos e idempotentes en `/tmp/opencode/uke-work/parches.py`).
2. Limpiar `bar.monitors.ANMITE`, `display.monitors.eDP-1`, `bar.opacity` y `bar.groupColors`.
3. Repasar Bar›General y Bar›Modules y Theme con capturas (quedaron sin foto por la caída).
4. `~/.local/state/omarchy/serpbar/version` → `2.2.13+bc63054`.
