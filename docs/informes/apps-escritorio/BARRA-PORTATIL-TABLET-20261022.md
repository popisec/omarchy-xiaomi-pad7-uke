# La barra del portátil en la tablet uke — 22-oct-2026 (sesión plugins-tablet)

Orden del dueño, literal: «quiero que se porte la barra entera que tengo en este sistema, tal cual, misma estética».
Turnos cortos con `uke-turno` (21:34–21:47). Todo reproducible con `deploy/serpbar-tablet/deploy.sh`.
Dudas: `docs/dudas/DUDAS-PLUGINS.md`.

## 1. Qué tiene el portátil (medido 22-oct)

- **Barra**: `USUARIO.serpbar`, la barra de ilyamiro portada vía serpantinum. Usa su propio tema (preset Tokyo, Adwaita Mono)
  sobre el tema de Omarchy `catppuccin` y un fondo `wallhaven-8g5gej`.
- **Módulos** (`~/.config/omarchy/serpbar/settings.json`):
  - izquierda: ajustes, buscar, 8 escritorios, música (MPRIS), Navidrome y bandeja;
  - centro: hora, fecha y 3 indicadores circulares (sysmon);
  - derecha: omaplug, OmaScale, omafind y hyprmoncfg, y después Wi-Fi, Bluetooth, volumen y batería.
- **Plugins**: USUARIO.serpbar, USUARIO.bitwarden, cjkaufman.omascale, omaplug, backmeupplz.navidrome, crmne.hyprmoncfg,
  radimsem.omafind y p0werj0int.powerbar. *First-party* de Omarchy `dev`: elsewhen, dock y remote-session.
- Ninguno lleva binarios ELF. Lo que sí depende de la arquitectura está fuera de los plugins:
  - `/usr/bin/hyprmoncfg` (paquete AUR `hyprmoncfg-bin`, Go);
  - el `llama-server` de omafind, que se compila en cada máquina.

## 2. Copia de seguridad (antes de tocar nada)

`deploy.sh backup` hace un tar de `shell.json`, `plugins/`, el estado de serpbar y serpantinum y `current/`.
- En la tablet: `~omarchy/.local/share/uke-plugins/barra-20261022-213430.tar.gz`.
- En el PC: `~/backups/uke-barra-20261022-213430/`.
- Las dos copias tienen el mismo sha256, `64be86345f53…`.
- Para volver: `deploy.sh revert`.

## 3. Paquetes (ALARM `extra`, con `pacman -S --print` antes)

- **Instalados**: `cava` 1.0.0, `ddcutil` 3.0.2 (con `i2c-tools`), `matugen` 4.2.0, `wf-recorder` 0.6.0 y `xdg-terminal-exec` 0.14.3.
  - Son nuevos y no actualizan nada.
  - El hook de `ddcutil` deja `i2c-dev` en `modules-load.d`. No se cargó ningún módulo (`lsmod`) y dmesg quedó limpio.
- **No instalado**: `gpu-screen-recorder`, que da 404 en los 5 espejos. No hice `-Sy` para no actualizar a medias.
- **`hyprmoncfg-bin` 1.24.0** (la misma versión que el portátil):
  - Paquete local construido con `makepkg` en la tablet desde `serpbar-tablet/hyprmoncfg-bin/PKGBUILD`, una copia del AUR fijada a la 1.24.0.
  - Usa el tarball oficial `linux_arm64` con sha256 `e0d308d3…` (sacado del `checksums.txt` de la release).
  - Binarios Go estáticos para aarch64. El daemon `hyprmoncfgd` está **sin activar** (ver dudas).

## 4. Copia y adaptación (`deploy.sh apply`)

**Copiado tal cual:**
- los plugins serpbar, hyprmoncfg y omafind;
- `~/.config/omarchy/serpbar/` y `~/.config/serpantinum`, y el estado `~/.local/state/{omarchy/serpbar,serpantinum}`;
- `backgrounds/catppuccin` y `~/Wallpapers`, con el enlace `current/background` apuntando al mismo fondo;
- las rutas `/home/USUARIO` cambiadas a `/home/omarchy`.
- Sin credenciales: el script se niega si encuentra `token/password/secret/apikey`.

**`shell.json`** (`merge-shell.py`):
- `bar` entero del portátil;
- los widgets de la tablet añadidos al layout para que sigan activos: `uke.launcher`, `uke.bateria`, `omarkyy.tablet`, `uke.navidrome`;
- `omarchy.network` → `uke.network` (Wi-Fi con QR) y `omarchy.elsewhen` → `uke.elsewhen` (en español, °C, 24 h);
- los ajustes de omafind con las carpetas de la tablet, y el `dock` del portátil (inerte en la tablet);
- **`idle` de la tablet**, sin tocar: es de la sesión de batería.

**Adaptaciones** (`adapt-serpbar.py`, idempotente, marca `uke-tablet`):
- **Widgets de la tablet como módulos de serpbar**, cada uno con su icono y la acción de su botón de Omarchy: lanzador, teclado,
  Bitwarden (candado abierto o cerrado), Wi-Fi QR y batería exacta (icono de perfil y vatios). Van en un grupo nuevo a la derecha.
- **Ancho.** La tablet tiene 1600 px lógicos (escala 2) frente a 1920. Con todo dentro, el grupo derecho tapaba el reloj y los indicadores.
  Medido con capturas en 5 iteraciones, el resultado es:
  - altura 42 (el portátil, 40; 48 y 44 no cabían);
  - 5 escritorios en vez de 8;
  - música a `mediaWidth` 80, el mínimo de su deslizador;
  - nombres de Wi-Fi y Bluetooth recortados a 96 px;
  - vatios sin % en la batería exacta.
- **Bluetooth**: serpbar detectaba «sobremesa» con `ls /sys/class/power_supply/BAT*` y escondía la píldora. La batería de la tablet
  se llama `battery`, así que ahora se busca cualquier `type=Battery` (BtFace y WifiFace).

## 5. Comparativa y pruebas

- `capturas-barra-portatil-20261022/barras-lado-a-lado.png`: la barra del portátil a 1920 px y la de la tablet a 1600 px lógicos.
  Mismo estilo, colores, fuentes, píldoras y orden. Diferencias: 5 escritorios, el grupo de la tablet, nombres más cortos y los iconos de bandeja de cada equipo.
- (La captura de las dos pantallas completas se retiró: mostraba el navegador del portátil.)
- **Toques** (uinput + `grim`; `mosaico-toques-19.png`). Abren con el dedo:
  - ajustes, búsqueda y música (guía de serpantinum);
  - Navidrome (formulario de conexión);
  - reloj (calendario y el tiempo: 15 °C en Pontevedra);
  - sysmon (CPU, RAM y temperatura);
  - omaplug, OmaScale y el asistente de omafind;
  - lanzador, teclado, Bitwarden y Wi-Fi QR (panel de Omarchy);
  - Wi-Fi, Bluetooth y volumen (paneles de serpantinum) y el panel de batería.
- La batería exacta cambia el perfil: devuelto a «ahorro».
- hyprmoncfg abre su panel, pero vacío (sin daemon).
- Journal de la shell: solo bucles de binding de serpbar (también en el portátil), lecturas de cachés que no existían aún y
  `PowerProfilesDaemon` ausente (la tablet usa `uke-perfil`). No hay errores de carga.

## 6. Incidente

A las 21:44:43 cerré la sesión gráfica con el segundo toque de la prueba de batería: el panel lateral se abre encima de la píldora
y su botón «Logout» queda justo debajo.
- **Se perdió**: Firefox, Nextcloud y el `notas_sync` en curso.
- **Recuperación** (21:46, con turno): `systemctl restart sddm`. La GPU ya estaba abierta por el saludo, así que no era el primer arranque de riesgo. El autologin volvió (sesión 1291, tty1).
- **Vuelve solo**: `notas-sync.timer` relanza la sincronización cada 2 min, y Nextcloud y udiskie arrancan desde el autostart.
- **Avisos**: sesión principal y, por el panel restaurado abierto, immich-sp-re.
- **Duda 1**: confirmación en «Logout».

## 7. Pendiente

- omafind: `deploy.sh omafind` (compila `llama-server` en la tablet, desprendido y con `nice`) y `deploy.sh omafind-roots`. Necesita turno.
- Las decisiones del dueño: «Logout», `hyprmoncfgd` y altura 42 frente a 48.

## 8. Ronda final (22:00–22:45): lo que pidió el dueño tras revisar los plugins

**Decisiones del dueño** (preguntas en el chat):
- **Quitados:** powerbar, uke.apps, hyprmoncfg (con su paquete `hyprmoncfg-bin`), el tiempo de Omarchy, el Navidrome viejo
  (`backmeupplz`), `uke.network`, `uke.bateria` y omafind.
- **Fuera de la barra, pero instalados:** la píldora del teclado (el teclado en pantalla sigue), la del lanzador (lo abren la lupa
  y el gesto de 3 dedos) y la del reloj mundial (`uke.elsewhen` instalado, desactivado).
- Navidrome: se queda `uke.navidrome` (el fork de resto-apps), como píldora de música de serpbar.

**En serpbar** (`adapt-serpbar.py`, marca `uke-tablet`):
- **Wi-Fi:** nodo «Add by QR» en la lista de redes y en la vista de información. Cierra el panel y lanza `uke-wifi-qr`.
- **Panel de batería:**
  - % exacto y vatios (`uke-bateria-lectura`).
  - Selector de **3 modos** sobre `uke-perfil`; antes dependía de `PowerProfilesDaemon`, que no existe en la tablet.
  - Primera lectura al crearse el panel, y sin «NaN».
- **Confirmaciones:**
  - Con segundo toque en 3 s: Logout del panel de batería (además pasa a «Confirm» en rojo), apagar Wi-Fi o BT, modo avión y «Unpair» de BT.
  - Mantener pulsado más tiempo: reiniciar 2,2 s y apagar 2,75 s.
- **Bluetooth:** con solo el lápiz conectado, la píldora dice «On».
- **Lupa:** abre `uke.launcher`.
- **sysmon:** temperatura de la CPU desde `cpuss_0`.
- **Widgets dentro de serpbar:** reciben sus ajustes reales de `shell.json`; antes `{}`, y por eso Elsewhen perdía las ciudades.
- **Medidas finales** (medidas con capturas): 48 px de alto en DSI-1 y, con el grupo reducido, **8 escritorios, texto de música y SSID
  como en el portátil**. Todo cabe en 1600 px (`barras-lado-a-lado-final.png`).

**Menú de Omarchy** (`menu/omarchy-menu.jsonc` → `~/.config/omarchy/extensions/`):
- Logout, Reboot y Shutdown son submenús con «Cancel» primero (`menu-confirmacion.png`, abierto por IPC).

**Plugins de terceros** (`tactil-plugins.py`):
- omaplug: interruptor y «⋮» a 40 px, y sin autoenfoque del buscador.
- `uke.navidrome`: «Sign out» con segundo toque. Avisado resto-apps para que lo lleve a su repo.

**`shell.json`** (`merge-shell.py`):
- El 4.0.6 solo cuenta `left/center/right` para activar un widget, así que Elsewhen pasa de `centerEnd` a `center`.
- `omarkyy.tablet` también va en `plugins[]`.

**QR con la cámara** (`wifi-qr`):
- `CAMERA=1`. `camera-hook` abre Megapixels (o lo trae al frente), espera la foto nueva en `~/Pictures` y la lee.
- Si no hay QR, avisa y deja hacer hasta 3 fotos.
- Probado: disparador por toque → foto → «No pude leer el QR: acércate un poco y haz otra foto». La foto de prueba se borró.
- **Falta probarlo con un QR real.**

**Revisión con subagentes** (3, solo lectura): todos los plugins que quedan cargan sin errores propios. Además encontraron:
- **OmaScale:** su ON/OFF cortaría Tailscale, y los nodos de salida no sirven con `userspace-networking`. El dueño no pidió tocarlo.
- **Un reintento de socket** (~1/s) atribuido a omafind, que ya está quitado.

**Pruebas con toques** (`mosaico-toques-final.png`, 16 paneles): abren bien ajustes, lupa→lanzador, música, Navidrome, reloj,
sysmon, omaplug, OmaScale, Elsewhen (en español, con 5 ciudades), lanzador, Bitwarden, Wi-Fi, BT y volumen. El panel de batería
se abrió por IPC (**nunca se toca esa esquina**).

**Incidencias de esta ronda:**
- **Permisos:** el `apply` de las 21:35 dejó `~`, `~/.config`, `~/.local` y `~/.local/state` como root (por un `cp -a`).
  - Lo avisaron immich-sp-re y la gestora, y está arreglado.
  - Ahora `apply` va con tar como omarchy y `--no-overwrite-dir`, y comprueba al final que hay 0 ficheros de root.
- **Shell:** un SIGSEGV de la shell a las 22:21 (`QQmlThread`) al recargar justo después de copiar los plugins. Se reinició sola y no se repitió.
- **SSH:** la clave de host de la tablet cambió a las 22:35. El dueño la aceptó; se comprobó la huella `SHA256:BycMS7…` por USB y por Tailscale.

## 9. Música compacta (23:05, orden del dueño)
En la barra, el módulo de música (MPRIS) queda en **carátula (o nota) + play/pausa**: sin título ni anterior/siguiente.
Tocar la carátula abre el desplegable de serpantinum con título, progreso, anterior/siguiente, salida de audio y ecualizador.
Es el parche `1i` de `adapt-serpbar.py`, solo en la barra horizontal, y deja `mediaShowIcon` siempre a true. Probado con un toque: abre el
desplegable (`current_widget` = music).

## 10. Escritorios dinámicos (23:08, orden del dueño)
Solo se ven los escritorios con ventanas y el activo, **más uno**: el primer vacío, para abrir otro tocándolo.
Se activa con `bar.hideEmptyWorkspaces` y el parche `1j` de `isShown()` en `WorkspacesFace.qml`.
Probado en la tablet:
- Con ventanas en 1 y 2 y el 2 activo, se ven 1, 2 y un vacío.
- Al tocar el vacío pasa al 3, y se ven 1, 2, el 3 activo y un vacío nuevo.

## 11. Guía de ajustes y selector de fondos (23:1x–23:28, revisión con 3 subagentes)
- **Selector de fondos: funciona.** Lo reproduje en la tablet. Se abre desde la guía (Theme → «Select wallpaper») y por IPC.
  Un toque en una miniatura aplica el fondo, deslizar con el dedo recorre las 16 imágenes, y el fondo se mantiene al cerrar y al
  reiniciar la shell. «Monochrome» o «Blue» no es un filtro: es la etiqueta de color de la imagen centrada.
  Si cambia el fondo de Omarchy (tema u `omarchy background`), el puente de `Bar.qml` lo pone encima de la elección.
  Te dejé el fondo que tenías (`8g5gej`).
- **Pestañas:** la guía solo tiene Welcome, General, Theme, Bar y About. Display, Notifications, Wellbeing, Dock, Idle,
  Launcher y OSD existen en el código pero no se muestran (igual que en el portátil); Display sería peligrosa (cambia escala y modo).
- **Arreglos** (`adapt-serpbar.py` 1k):
  - Sin aviso ni botón de actualización: lanzaban `curl …/install.sh | bash`.
  - La ubicación manual valida lat/lon: con texto, `jq` fallaba y se borraba todo el bloque `general`.
  - Fuera «Autohide», con `bar.autohide = false`: con el dedo la barra y la rueda no volvían a salir.
  - `qs_manager.sh` usa `wallpaperDir` para las miniaturas.
- **Pendiente** (dudas):
  - La guía no tiene botón de cerrar: se cierra con la rueda.
  - El botón «Reset» de la barra pone el layout del portátil.
  - El deslizador de grosor no hace nada, porque manda `monitors.DSI-1`.
  - Faltan sonidos SFX, y Quickactions y la captura al soltar son ajustes muertos.
  - El teclado en pantalla tapa la parte baja de la guía.
  - Los objetivos de toque de deslizadores e interruptores miden menos de 48 px.
  - En «Available» siguen ofreciéndose módulos de plugins quitados.

**Incidente (PC):** a las 23:25:36, al probar `location_manual.sh` sin el parche (el adaptador falló por un error de sintaxis), el
script escribió en el `~/.config/omarchy/serpbar/settings.json` **del portátil** y lo dejó en 556 bytes.
Lo restauré a las 23:26 desde la copia de 7 s antes (`b6`): las rutas volvieron a `/home/USUARIO/` y se conservó la ubicación nueva.
La barra del portátil quedó como antes (captura comprobada). **Lección:** los scripts de serpbar escriben en el `HOME` real.
Se prueban en la tablet o con `QS_SETTINGS` y `HOME` falsos.

## 12. Consumo de serpbar (23-oct 00:0x–00:35; aviso de escritorio-tactil: 3× CPU al cambiar de app)
Medido con CPU de `/proc` (Hyprland y la shell), en 20 cambios de escritorio o en 24 s de reposo. Scripts en
`~omarchy/.local/share/uke-plugins/medida/`; todas las pruebas restauraban los ficheros, y se comprobó con `cmp`.

**La causa no está en los cambios de escritorio, sino en el reposo: serpbar redibujaba casi sin parar.**

Cambios de escritorio (20):

| Prueba | Hyprland | Shell |
|---|---|---|
| Barra estándar de Omarchy | 0,29 s | 0,17 s |
| serpbar | 3,4 s | 4,65 s |

Reposo (24 s), quitando piezas de serpbar:

| Prueba | Hyprland | Shell |
|---|---|---|
| Tal cual | 11,4 s | 11,3 s |
| Sin la píldora de batería | 2,9 s | 3,4 s |
| Sin batería ni sysmon | 0,9 s | 0,9 s |

- **Batería:** mientras carga, la «ola» se anima de forma infinita a 120 Hz. La tablet casi siempre está enchufada.
- **sysmon:** cada 2 s, cada uno de los tres círculos anima 600 ms con un shader.
- **Sin efecto:** el fondo de Omarchy, la capa flotante, el motor de fondos, `Main`, `current_focus.sh` y el resto de módulos no cambian la cifra
  (las de Hyprland con otras apps dibujando a la vez son ruido).

**Arreglos** (`adapt-serpbar.py` 1l y 1m): la píldora de batería queda quieta (mismo color y nivel, sin ola) y sysmon pasa a su valor sin transición.

| Reposo (24 s) | Hyprland | Shell |
|---|---|---|
| Antes | 11,4 s | 11,3 s |
| Después | 0,2–0,6 s | 0,5–1,1 s |

## 13. Coste por cambio de escritorio (23-oct 01:00–02:20; segundo aviso de escritorio-tactil)

Medida: `mide-barra.sh` (20 cambios entre dos ventanas sin campo, animaciones de Hyprland apagadas). **Cada variante, con el shell reiniciado entero**
(`omarchy restart shell`): la recarga en caliente deja vivas las ventanas de la variante anterior (`wallpaper-bg`, `qs-floating-overlay`), y eso
invalidó las pruebas de la madrugada que descartaban serpbar con un «adaptador vacío».

**No es ruido de fondo.** Con A/B/C alternados ×2, la barra de Omarchy da 0,26–0,29 s (Hyprland) y 0,21–0,33 s (shell); serpbar da 3,3–3,4 s y 4,6–4,8 s.

| Variante (shell reiniciado) | Hyprland | Shell |
|---|---|---|
| Adaptador vacío (sin serpantinum) | 0,27 s | 0,05 s |
| Solo la ventana de barra de serpantinum (`Bar {}`) | 3,6–3,7 s | 4,6–4,7 s |
| Todo serpbar menos `Bar {}` | 0,26 s | 0,08 s |
| `PanelWindow` mínimo con el mismo namespace y tamaño | 0,25 s | 0,08 s |
| `Bar {}` sin `TopBar` ni `SideBar` | 0,26–0,34 s | 0,11–0,14 s |
| Repeaters de módulos vacíos (Top y Side) | 0,24 s | 0,09 s |
| `TopBar` solo con `workspaces` (`SideBar` vacío) | **3,3 s** | **2,65 s** |
| `TopBar` con left, media, tray y navidrome | 0,66 s | 0,44 s |
| `TopBar` con reloj y sysmon | 0,31 s | 0,16 s |
| `TopBar` con wifi, bt, vol y bat | 0,19 s | 0,04 s |

**Tampoco son** opacidad, estilo `fill`, máscara, zona exclusiva, `WallpaperBlur` (ni su `FrameAnimation`), las esquinas con shader,
`WindowTracker`, ni las duraciones de animación (todas a 0 en todo `dist/` y el coste sigue).

**Mecanismo** (`WAYLAND_DEBUG` y `qt.scenegraph.time.renderloop`): solo la superficie de la capa `quickshell` (la barra) hace commit,
unos **40 frames seguidos tras cada cambio** (~0,35 s), con daño de superficie completa. No hay `configure` del compositor: lo pide la barra.
Cada frame cuesta en el shell (hilo QML + `QSGRenderThread` + hilo de Mesa) y en Hyprland, que recompone.

**Causa: el módulo `workspaces` de serpantinum.** `TopBar` y `SideBar` instancian todos los módulos registrados, aunque estén
inactivos y aunque la barra sea horizontal, así que había dos copias del módulo reaccionando a cada cambio.

**Por qué no lo veía con las duraciones a 0:** en `PillsFace.qml` (el estilo de escritorios en uso), `onCurIdxChanged` vuelve a poner
`startAnim.duration`/`endAnim.duration` a 300–400 ms en cada cambio. El indicador del escritorio activo se desliza 400 ms (a 120 Hz,
~48 frames: cuadra con los ~40 medidos), y la pastilla que crece y encoge anima su ancho otros 400 ms.

**Arreglo** (`adapt-serpbar.py` 1n, preparado el 23-oct en el PC):
- `PillsFace.qml`: las transiciones del indicador (`actualStart`/`actualEnd`, `lift`), del ancho de las pastillas y de su color pasan a
  `enabled: false`. El indicador salta directo, como en la barra de Omarchy. El aspecto en reposo no cambia.
- `SideBar.qml`: el repeater de módulos solo se llena si la barra es vertical. Así desaparece la copia oculta de todos los módulos.
- Comprobado en seco sobre una copia de la barra del portátil: se aplica, la segunda pasada dice «ya adaptado», el diff son solo esas
  7 líneas y `qmllint` no da errores.
- **Desplegado y medido en la tablet (23-oct 02:45–02:50).** La tablet no se había caído: hypridle la suspendió 5 min después del último
  SSH (lo confirmó `ram-optim`, d328542). Se cambiaron solo los dos ficheros, tras comprobar por sha256 que en la tablet eran idénticos
  a los del portátil. Las copias previas están en `medida/*.antes1n`. Antes y después, en el mismo script y reiniciando el shell:

| 20 cambios de escritorio | Hyprland | Shell |
|---|---|---|
| Antes de 1n | 3,50 s | 4,32 s |
| Después de 1n (dos tandas) | 0,36–0,39 s | 0,40–0,51 s |
| Barra de Omarchy (referencia) | 0,26–0,29 s | 0,21–0,33 s |

  Reposo (24 s): 0,59/0,98 s antes y 0,39/0,72 s después; no empeora. El aviso «Binding loop detected for property glassBackdropItem»
  del `SideBar` (27 líneas por arranque) desaparece. El `TypeError ... hideTooltip` que sale al reiniciar el shell ya existía antes
  (436 en dos días) y no viene de serpbar. En pantalla (`capturas-barra-portatil-20261022/barra-tras-1n.png`) la barra se ve igual.
  Al pasar al escritorio 1 el indicador ya ha saltado a los 0,3 s, con el 2 como ocupado y uno vacío detrás.

## 14. Memoria de quickshell con serpbar (23-oct ~03:20; pista de ram-optim)

Medido con el shell reiniciado en cada variante (`medida/ram1.sh`, 35 s tras arrancar). «GPU residente» es la suma de
`drm-resident-memory` por `drm-client-id` en `/proc/PID/fdinfo`. Una sola muestra por variante.

| Variante | GPU residente | PSS |
|---|---|---|
| serpbar completo | 470–473 MB | 421 MB (535 MB en otra muestra) |
| Sin `Floating` (capa `qs-floating-overlay`) | 413 MB | 398 MB |
| Sin `WallpaperEngine` (capa `wallpaper-bg`) | **223 MB** | 393 MB |
| Sin los dos | 263 MB | 370 MB |

- **El motor de fondos de serpantinum ocupa unos 250 MB de GPU.** Es una segunda capa de fondo a pantalla completa (3200×2136) encima de
  la de Omarchy (`omarchy-background`, que sigue mapeada debajo), con dos capas A/B para las transiciones y efectos con `layer`.
- `Floating` (la barra lateral de acciones rápidas, una overlay transparente a pantalla completa siempre mapeada) ocupa unos 60 MB.
- **No se ha cambiado nada:** quitar el motor de fondos pierde las transiciones de serpantinum y el fondo por pantalla (decisión del dueño).
  Opciones, sin probar:
  - Dejar solo uno de los dos fondos (el de Omarchy o el de serpantinum).
  - Limitar `sourceSize` de las imágenes al tamaño de pantalla y liberar la capa inactiva tras cada transición.

### 14.1 Recorte del motor de fondos (23-oct; el dueño eligió «conservarlo, pero recortado»)

- **Lo que pidió ya lo hace el código original de serpantinum.** Las dos capas A/B cargan la imagen con `sourceSize` igual a la
  pantalla, y al acabar cada transición la capa vieja se vacía (`pathA`/`pathB = ""` en `transitionAnim.onFinished`).
  Los `WallpaperBlur` cargan el fondo a ¼ de la pantalla.
- **Medido (`medida/ram2.sh` y `ram3.sh`, shell reiniciado en cada variante, 35 s tras arrancar).** «GPU» = `drm-resident`
  sumado por cliente.

| Variante | GPU | PSS |
|---|---|---|
| Completo (5 muestras) | 270, 275, 484, 512, 525 MB | 398–511 MB |
| Imágenes A/B sin caché (`cache: false`) | 525 MB | 435 MB |
| Sin `sourceSize` | 572 MB | 400 MB |
| Sin el fondo de Omarchy (`disabledPlugins: ["omarchy.background"]`) | 210, 211, 215, 325 MB | 404–497 MB |

- La caché y el `sourceSize` no ahorran nada. El fondo es un PNG de 1920×1080.
- **Lo que sí ahorra es quitar la capa de fondo de Omarchy**, que queda tapada al 100 % por la de serpantinum (no se ve).
  Sin ella, la GPU queda estable en ~210 MB. Con ella, a veces ~270 MB y a veces ~500 MB. La hipótesis, sin comprobar, es que la
  animación de entrada de `omarchy.background` (`oldFrame`/`incomingFrame` a resolución original, sin `sourceSize`) retiene memoria
  un tiempo tras arrancar.
- **No aplicado.** Falta medir el «completo» ya asentado (2–5 min tras arrancar) para saber si el ahorro real son ~60 MB o ~300 MB.
  La muestra se cortó: la sesión se interrumpió y la tablet se reinició hacia las 14:35. Además, si el fondo de serpantinum fallase,
  no quedaría fondo debajo.
  Si se aplica: `merge-shell.py` debería añadir `omarchy.background` a `disabledPlugins`, y hay que comprobar que SUPER+W y el
  cambio de tema siguen cambiando el fondo (el puente de `Bar.qml` vigila `current/background`, no el plugin).

### 14.2 Aplicado: sin la capa de fondo de Omarchy (23-oct 18:20–18:50; orden del dueño «mide asentado y, si ahorra, aplícalo»)

Medida asentada (`medida/ram4.sh`, lecturas a 1, 2 y 3 min de arrancar el shell):

| Variante | 60 s | 120 s | 180 s |
|---|---|---|---|
| Completo, tanda 1 | 510 MB | 482 MB | 482 MB |
| Sin `omarchy.background`, tanda 1 | 210 MB | 210 MB | 323 MB |
| Completo, tanda 2 | 483 MB | 483 MB | 483 MB |

(GPU residente. Se cortó en la cuarta variante: alguien apagó la tablet de forma limpia a las 18:37; no fue este script.)

- **Ahorro: 160–270 MB de memoria de GPU.** El PSS sube con el tiempo en todas las variantes (563→734 MB) y no se puede atribuir.
- **Aplicado:** `shell.json` de la tablet con `"disabledPlugins": ["omarchy.background"]`; el resto es igual al original (comprobado
  con `jq` sin esa clave). En el repo, `merge-shell.py` lo añade (`QUITAR_FONDO_OMARCHY = True`).
- **Cambiar el fondo sigue funcionando.** Ojo: en esta versión SUPER+W no es el fondo (el selector es SUPER+CTRL+ESPACIO,
  `omarchy-menu toggle background`). Se probó el comando que usan ese selector y el menú: `omarchy-theme-bg-next` cambia
  `current/background` y el motor de serpantinum pasa a la misma imagen en 4 s. Captura en un escritorio vacío:
  `capturas-barra-portatil-20261022/fondo-siguiente-sin-capa-omarchy.png`. Después se dejó el fondo original con
  `omarchy-theme-bg-set` (enlace y motor comprobados).
- **Riesgo aceptado:** si serpbar no cargase, el escritorio quedaría sin fondo (negro) hasta reactivar el plugin
  (quitar `omarchy.background` de `disabledPlugins`).

## 15. Botón de cerrar en la guía de ajustes (24-oct 01:10–01:20; auditoría táctil de bitwarden-fix)

- **Problema:** la guía (rueda, capa `qs-master`) solo se cerraba tocando otra vez la rueda o con Esc. Un toque fuera pasa a la app
  y no había × (`AUDITORIA-TACTIL-20261024.md`; era también una duda abierta en `docs/dudas/DUDAS-PLUGINS.md`).
- **Arreglo** (`adapt-serpbar.py` 1o): botón redondo de 48 px con el glifo «󰅖» (el de las notificaciones de serpantinum), abajo del
  menú lateral. Arriba a la derecha pisaba el avatar de la pestaña «General». Hace lo mismo que Esc
  (`masterWindow.switchWidget("hidden", "")` y, si no existe, `closePopup()`). Captura: `capturas-barra-portatil-20261022/guia-boton-cerrar.png`.
- **Comprobado en la tablet** con clic de puntero sintético (`pl-click.py`): «Theme» cambia de pestaña (control) y la × cierra la guía.
  **Toque real comprobado por bitwarden-fix** (24-oct, uinput multitáctil): la guía se abre con la rueda, un toque en la × (236,872
  lógicos) y la capa `qs-master` desaparece. Mi propio inyector no llegaba tras el reinicio; lo suyo sí.
- **Fallo aparte, previo:** al reiniciar el shell con `omarchy restart shell`, la instancia nueva hizo SIGSEGV dos veces
  (23-oct 18:23:42 y 24-oct 01:13:01; coredump presente). El shell se relanza solo, pero queda abierto el diálogo «Quickshell has
  crashed», tapado por otras capas. Lo cerré (era el proceso informador, pid 51289). No es de la ×: el crash fue 2 min antes de tocarla.

## 16. Cafeína (25-oct 02:00–02:40; el dueño: «el widget de cafeína no va, arréglalo y actívalo»)

- **Por qué no iba:** el botón de cafeína del panel de acciones rápidas de serpbar solo guarda `idle.manualInhibit` (y la hora de fin,
  1 h por toque). Quien actuaba era `idle/Idle.qml` de serpantinum, que el adaptador no carga, porque en la tablet el reposo lo llevan
  otros:
  - `hypridle` (`~/.config/hypr/hypridle.conf`: atenuar a 60 s, pantalla apagada a 120 s, suspensión a 300 s), que respeta los
    inhibidores de logind.
  - El servicio `idle` del shell de Omarchy (salvapantallas y bloqueo), con su «stay-awake» (`~/.local/state/omarchy/indicators/stay-awake`).
- **Primer intento descartado:** el `IdleInhibitor` de Wayland, igual que el de `Idle.qml`. La capa se creaba, pero no servía. Medido con
  dos hypridle de prueba que ignoraban los inhibidores de logind/D-Bus y solo anotaban: A respetaba los de Wayland y B no; los dos
  marcaron «idle» a los 30 s con la cafeína puesta.
- **Arreglo** (`adapt-serpbar.py` 1p, en el `Bar.qml` del adaptador). Con la cafeína activa y antes de su hora de fin:
  - Un `systemd-inhibit --what=idle --who=serpbar-cafeina` vivo; es el mismo mecanismo que `uke-idle-guard`.
  - El fichero stay-awake de Omarchy creado; al apagarse la cafeína se borra.
  - La hora de fin se comprueba cada 30 s en el adaptador, porque el temporizador del botón vive en el panel de sistema, que solo se carga
    al abrirlo. Sin esto, la cafeína no caducaría nunca con el panel cerrado.
- **Comprobado en la tablet:** tras reiniciar el shell con la cafeína puesta (la había activado el dueño a las 01:37 CET, hasta las
  02:37:50), `systemd-inhibit --list` muestra `serpbar-cafeina` y existe el fichero stay-awake. El efecto aislado sobre hypridle no
  se pudo medir, porque había otros dos inhibidores de logind activos (`uke-idle-guard` con un SSH abierto y `uke-notes` de otra sesión).
- **De paso:** `adapt-serpbar.py` fija el reloj a `HH:mm` (orden del dueño vía ram-optim, 25-oct 00:51), para que un `deploy.sh apply`
  no devuelva los segundos.
- **Caduca sola (comprobado):** a las 02:39, pasada la hora de fin (02:37:50), ya no había inhibidor ni fichero stay-awake, con el
  panel cerrado y aunque `settings.json` seguía diciendo `manualInhibit: true`.
- **Activada (25-oct 12:45, «actívalo»):** igual que un toque del botón, 1 h hasta las 13:45. Se escribieron `idle.manualInhibit`,
  `caffeineStartTime`/`EndTime` y el estado del botón (`/run/user/1001/serpantinum/caffeine_state.json`, que el panel lee al abrirse).
  La barra lo cogió en caliente: el inhibidor `serpbar-cafeina` y el stay-awake aparecieron sin reiniciar el shell. Más horas: el
  botón «+» del panel suma 1 h.
- **Sin límite (25-oct 12:48, el dueño: «tiene que hacer que no se apague NUNCA»; `adapt-serpbar.py` 1q):**
  - Un toque del botón la enciende hasta que se vuelva a tocar (fin a 100 años). La cuenta atrás muestra «∞». El «+» sigue sumando
    1 h. La caducidad de 1p no cambia.
  - En la tablet: `SystemPanelQuickActions.qml` instalado (copia en `medida/SPQA.antes1q`) y la cafeína encendida hasta 2126
    (ajustes + `caffeine_state.json`). La barra la cogió en caliente: inhibidor `serpbar-cafeina` y stay-awake presentes.
  - Shell reiniciado a las 12:50 por orden del dueño («hazlo ahora»), con aviso previo a revisar-notas-nueva, que tenía el turno
    (`uke-notes`). La cafeína siguió encendida (inhibidor y stay-awake), sin diálogo de crash ni errores del panel: el botón nuevo
    ya está cargado.

## 17. Música sonando: la barra repintaba 2 veces por segundo (26-oct; hallazgo de navidrome-plugin)

- navidrome-plugin midió +2,4 % de un núcleo en quickshell mientras sonaba algo por MPRIS (mpv con mpv-mpris).
- **Mecanismo** (shell con `WAYLAND_DEBUG`, 20 s, reproductor de prueba `mpv --ao=null av://lavfi:sine`, sin sonido): la capa
  `quickshell` (la barra) hacía 46 commits con música frente a 5 sin ella. No era el visualizador (`cava` no arranca), ni el título
  desplazable (ancho 0 en modo compacto), ni widgets de escritorio (no hay), ni el servicio de música de Omarchy.
- **Causa:** `MprisController` actualiza `livePosition` cada segundo. El texto de tiempo de la píldora de música («01:24 / 03:42»),
  oculto en el modo compacto (1i), seguía dependiendo de él, y cada cambio repintaba la barra entera.
- **Arreglo** (`adapt-serpbar.py` 1u): en modo compacto ese texto queda vacío y no depende de la posición. Desplegado en la tablet
  (copia en `medida/MediaFace.antes1u`).
- **Medido después:** 5 commits en 20 s con música y 5 sin ella.
- La primera medida de CPU (sin WAYLAND_DEBUG) coincidió con pruebas de navidrome-plugin en la tablet y no vale como cifra.
