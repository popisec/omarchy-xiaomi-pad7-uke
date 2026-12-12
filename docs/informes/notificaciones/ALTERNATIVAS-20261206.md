# Avisos de la uke: qué hay hoy y qué los podría sustituir o mejorar

Fecha: 2026-12-06. Solo investigación: no se cambió nada en la tablet ni en el repo (salvo este informe).
Lecturas en la tablet: `ssh ... root@uke`, solo comandos de lectura (ls, grep, sed, pacman -Si/-Ss/-Q).

## 1. Resumen

El plugin actual (`omarchy.notifications` 2.0.0) ya no es «básico» en lo que cubre: agrupa, guarda historial, tiene no molestar,
imágenes, botones de acción y detección de códigos. Lo que le falta es **lo táctil y lo «de móvil»**:
las tarjetas emergentes no se descartan con el dedo (solo con clic derecho/medio), no hay respuesta en línea,
ni barra de progreso, ni sonido, ni reglas por app, y el panel lateral de omamobile lee el historial a través de ficheros
en vez de tener una API viva. Ninguna alternativa externa de las investigadas arregla eso mejor que mejorar el plugin:
Quickshell ya expone en `Notification` lo que falta (`hasInlineReply`, `sendInlineReply`, hints), y cambiar de demonio
significa perder el agrupado/historial/DND integrados y reconstruir la integración con la barra y el panel.

**Recomendación**: camino B (mejorar el plugin actual, con swipe y reply primero), y como segundo paso opcional C
(centro propio inspirado en end-4/caelestia). El camino A (swaync o mako) queda como plan de reserva.

## 2. Qué hacen hoy los avisos de la tablet

Estado observado el 2026-12-06 en la tablet (aarch64, Quickshell 0.3.2 de Omarchy, quickshell ~400 MB RSS en total para toda la shell;
no se aisló lo que cuesta el plugin de avisos).

Ficheros:
- `/usr/share/omarchy/shell/plugins/notifications/` (3506 líneas): `Service.qml` (1785, el demonio), `Toast.qml` (649, la tarjeta),
  `Store.js` (persistencia), `Delivery.js` (DND/fullscreen/botones), `Detect.js` (códigos y enlaces), `Markup.js`, `Security.js`, `Layout.js`, `Icons.js`, `DeedButton.qml`.
- `~/.local/state/omarchy/notifications/{live,history,quiet}.json`.
- omamobile: `~/.config/omarchy/plugins/omamobile.quicksettings/` (`QuickSettings.qml` con el «shade», `NotificationRow.qml`, `NotificationsModel.js`, `MediaCard.qml`),
  `omamobile.bar/Bar.qml` (contador de no leídos), `omamobile.home` (widget `notifications`, widget de interruptores con DND).
- Parche 0020: reescribe «Click to» a «Tap to» y quita pistas «Super + …» en `omarchy-notification-send`. Es solo texto; no cambia el comportamiento táctil.

| Función | Estado hoy | Evidencia |
|---|---|---|
| Servidor `org.freedesktop.Notifications` | Sí, el `NotificationServer` de Quickshell dentro de la shell | `Service.qml:1447-1454` |
| Acciones | Sí, botones por tarjeta (números de teclado, copiar código, `--action` de Omarchy, acciones del emisor) | `Delivery.js deeds()` |
| Imágenes | Sí (`image-data` vía `image://qsimage`, rutas locales, icono resuelto) | `Toast.qml:281-319` |
| Agrupado | Sí, mazo con grupos por app (`groupKey`, `Layout.js`) | `Service.qml:630` |
| Historial | Sí, `history.json`, con retención y restauración tras reinicio | `Store.js`, `Service.qml:1260-1360` |
| No molestar | Sí, persistente; también modo pantalla completa; pasan los códigos y los avisos de Omarchy | `Delivery.js quietReason` |
| Acceso a DND desde fuera | Solo por `qs ipc ... notifications setDnd` (lo usa omamobile) | `QuickSettings.qml:814-840` |
| Respuesta en línea | **No**. Quickshell la ofrece (`hasInlineReply`/`sendInlineReply`), el plugin no la usa | grep sin resultados |
| Progreso (hint `value`) | **No** | grep sin resultados |
| Sonidos | **No** (sin `sound-name`, sin canberra). La tablet tiene libcanberra, gsound y sound-theme-freedesktop instalados | grep + `pacman -Q` |
| Reglas por app | **No** (solo el caso fijo de `omarchy-action` y `notify-send` crítico) | `Delivery.js bypassesQuiet` |
| Descartar con el dedo en la tarjeta emergente | **No**: `MouseArea` con clic izquierdo = activar, derecho/medio = descartar; en táctil no hay clic derecho | `Toast.qml:635-648` |
| Deslizar para quitar en el panel (shade) | Sí, `NotificationRow` con `swipeHandler` | `NotificationRow.qml` |
| Panel lateral con historial | Sí, pero lo construye omamobile **leyendo los JSON** (la IPC no devuelve la lista) y «olvida» vía IPC `forget` | `QuickSettings.qml:852-910` |
| Tarjeta de música | Sí, en el shade (MPRIS), separada de los avisos | `MediaCard.qml` |
| Contador de no leídos en la barra | Sí, por marca de tiempo en `~/.local/state/omamobile/notifications-seen` | `Bar.qml:230-450` |
| Animaciones | Sí (entrada 250 ms, salida 200 ms) | `Service.qml:470-472` |

Qué le falta, ordenado por impacto para uso táctil:
1. Deslizar la tarjeta emergente para descartarla, y pulsación larga para silenciar la app (hoy no hay forma táctil de descartar).
2. Respuesta en línea (chat, mensajería) con el teclado en pantalla de la tablet.
3. Progreso, sonido/vibración (ninguno hoy) y reglas por app (silenciar, prioridad, sin historial).
4. Agrupado también en el shade (hoy lista plana por orden de llegada, según lo leído) y acciones en las filas del shade (hoy el toque abre o actúa, sin botones).
5. API limpia entre el demonio y omamobile en vez de leer ficheros.

## 3. Alternativas (consultadas el 2026-12-06)

Regla de convivencia: solo un proceso puede ser dueño de `org.freedesktop.Notifications`. Cualquier demonio externo exige
**desactivar** el plugin `omarchy.notifications` (Quickshell lo toma al arrancar). Con ambos arrancados, gana el primero o falla el segundo
(mako y dunst traen `--replace`/D-Bus activation; swaync trae `--replace`). La disponibilidad se comprobó en la base de paquetes de la tablet (`pacman -Si`, repos `extra`/`alarm`, aarch64).

### 3.1 Demonios independientes

**SwayNotificationCenter (swaync)**
- Fuente: https://github.com/ErikReider/SwayNotificationCenter (consultado 2026-12-06). Última versión: 0.12.7 (30-nov-2026); 0.12.6 (23-mar), 0.12.5 (12-mar). En Arch/ALARM `extra`: 0.12.7-1, compilado el 2026-12-03, aarch64 en la tablet. Depende de GTK4, libadwaita y gtk4-layer-shell (todo en `extra`; gtk4 y libadwaita ya instalados). Tamaño instalado 1 MiB.
- Funciones: agrupado, acciones, respuesta en línea (desde 0.12.4), imágenes y carátulas, historial en panel, DND con persistencia, códigos 2FA al portapapeles, scripts por app/resumen/cuerpo/urgencia/categoría, widgets (título, DND, notificaciones, etiqueta, calendario nuevo en 0.12.7, MPRIS, menú, rejilla de botones, volumen, brillo), tema CSS. Progreso y sonido: no figuran en la documentación consultada.
- Táctil: la documentación no menciona táctil; hay gesto de trackpad para cerrar. Hay que probarlo con el dedo antes de apostar. GTK4 trata el táctil como clic y gestos, pero los botones pequeños no están pensados para dedo.
- Consumo: GTK4 con renderizado GPU (Adreno/Mesa): no medido. Es el más pesado de los cuatro demonios.
- Choque con la shell: sí; sustituye al plugin y al panel. El panel de swaync (centro de control) sustituiría al shade de omamobile, o convivirían dos paneles.
- Integración con barra y panel de omamobile: media-alta. `swaync-client -c/-swb/-t` (contador y alternar), `--close [ID]` y `--action` nuevos en 0.12.7, pero el shade de omamobile habría que dejarlo para mostrar la tarjeta de música y los interruptores, y la lista de avisos pasaría al panel GTK o a un parser de `swaync-client -swb`. Los contadores de no leídos de la barra saldrían de `swaync-client`.

**mako**
- Fuentes: https://github.com/emersion/mako, https://man.archlinux.org/man/mako.5.en, https://github.com/emersion/mako/releases (2026-12-06). Última 1.11.0 (26-mar-2026): JSON en `makoctl list/history`, propiedad D-Bus `Notifications` que avisa de cambios, `include`. En `extra`: 1.11.0-1, 217 KiB, dependencias mínimas (cairo, pango, gdk-pixbuf2).
- Funciones: acciones (`invoke-action`), agrupado (`group-by`), historial (`history`, `max-history`, `makoctl history`), modos (do-not-disturb con `makoctl mode`), criterios por app, progreso con el hint `value` y `progress-color`, sonido por `on-notify=exec`, iconos, `max-visible`, **`on-touch` (acción al tocar, por defecto descartar)**. Sin respuesta en línea (no figura en el man), sin panel/centro: solo avisos emergentes e historial por CLI.
- Táctil: único demonio simple con opción de táctil documentada, pero solo toca = acción; no hay deslizar ni botones grandes.
- Consumo: el más ligero (C, cairo, sin GTK).
- Choque: sí, sustituye al plugin. Perdería la integración con tarjeta de código, historial en el shade y DND por IPC.
- Integración: media. La barra puede leer `makoctl list -j` y la propiedad D-Bus `Notifications` (útil para el contador); el shade tendría que reconstruirse sobre ese JSON (lo mismo que hace hoy con los ficheros).

**dunst**
- Fuente: https://dunst-project.org/documentation/ (2026-12-06; manual de 2026-02-19). En `extra`: 1.13.2-3 (compilado 2026-10-04) y **ya está instalado en la tablet**, sin uso (`Required By: None`, sin config).
- Funciones: progreso (`value`), apilado (`stack_duplicates`, `x-dunst-stack-tag`), historial (`dunstctl history`), pausa con niveles, reglas por app, acciones solo mediante menú contextual con dmenu, imágenes (`image-data`), scripts por regla. Sin respuesta en línea. Soporte Wayland desde 1.6.0 con límites. Táctil: «un toque en Wayland actúa como clic izquierdo»; sin deslizar.
- Consumo: bajo. Choque: sí. Integración: media-baja. Es el que menos aporta a un uso táctil.

**fnott**
- Fuente: https://codeberg.org/dnkl/fnott (2026-12-06; último commit visible 2026-11-20). En `extra` 1.8.0-1 (compilado jul-2025), dependencias muy pequeñas (fcft, dbus, wayland), requiere compositor con layer-shell, Hyprland vale.
- Funciones: acciones (con utilidad tipo dmenu), PNG y SVG, progreso, pausa. Sin historial (`fnottctl list` solo lo vivo), sin agrupado, sin táctil documentado. El proyecto prohíbe contribuciones con IA.
- Valor para la tablet: bajo. Choque: sí. Integración: baja pero con muy poco que ganar.

**wired-notify**
- Fuente: https://github.com/Toqozz/wired-notify (2026-12-06). Rust; dependencias de X11 y xss; no figura soporte Wayland en el README consultado; no está en los repos de la tablet (solo AUR). Descartado.

**Otros demonios sin comprobar**: tiramisu, hyprnotify, nwg-notifications (resultados de búsqueda en https://wiki.archlinux.org/title/Notification: la página no se pudo leer entera por el filtro anti-bots, así que no se evaluaron). Ninguno es un centro táctil.

### 3.2 Centros hechos en Quickshell, AGS/Astal u otros

Ventaja de los basados en Quickshell: **usan el mismo `NotificationServer` que el plugin actual**, así que su código se puede copiar o imitar sin cambiar de demonio.

**end-4 / illogical-impulse** (https://github.com/end-4/dots-hyprland, consultado 2026-12-06; GPL-3.0; 6344 commits, 16,8k estrellas; exige Hyprland 0.55+ con configuración Lua).
`dots/.config/quickshell/ii/services/Notifications.qml` (leído en bruto): persistencia en fichero, agrupado por app (`groupsByAppName`), popups inhibidos si el panel está abierto o `silent`, acciones, temporizadores por tarjeta, contador de no leídos. **No tiene respuesta en línea ni sonido**, y DND no impide guardar. Es una referencia buena para un diseño de panel agrupado, pero el plugin de Omarchy ya cubre casi todo eso.

**caelestia-dots/shell** (https://github.com/caelestia-dots/shell, 2026-12-06). Quickshell git + plugin C++; ajustes `groupPreviewNum`, `expandThreshold`, `clearThreshold`, `actionOnClick`, DND y tiempos de pantalla completa. Los umbrales de expandir y de borrar sugieren gesto de deslizar, no confirmado. Requiere compilar su plugin C++ con CMake y depende de una pila grande (caelestia-cli, libcava, fish, etc.). Útil como diseño, caro como transplante; no hay mención de aarch64.

**DankMaterialShell / dux-shell** (https://github.com/AvengeMedia/DankMaterialShell, 2026-12-06). Quickshell + backend en Go. En `extra` figura como `dux-shell` 2.1.2-1 en la tablet (aarch64 visible en la base). Avisos con agrupado, texto enriquecido y navegación con teclado; resto de funciones no documentadas en lo leído. Es una shell entera: sustituiría a la de Omarchy; descartada.

**Noctalia shell** (https://github.com/noctalia-dev/noctalia-shell y https://docs.noctalia.dev/noctalia/services/notifications/, 2026-12-06). Documentación de avisos muy completa: reglas por app (`[notification.filter.<n>]` con toast, historial, sonido, bypass de DND, duración, urgencias), agrupado por app en historial, `keep_dismissed_in_history`, retención, barra de progreso (cuenta atrás), imágenes, historial cifrado. **Ya no usa Quickshell**: el README dice «Wayland y OpenGL ES, sin Qt ni GTK»; el fork `noctalia-qs` fue archivado el 15-jul-2026. No está en los repos de la tablet. Sin respuesta en línea según la doc. No se integra con Omarchy; **sí es la mejor referencia de modelo de reglas por app** (copiar la idea, no el código).

**HyprPanel / Astal-AGS** (https://raw.githubusercontent.com/Jas-SinghFSU/HyprPanel/master/README.md, 2026-12-06). HyprPanel está en modo mantenimiento (solo arreglos). Sus avisos usan el servicio de notificaciones de AGS; si hay otro demonio hay que pararlo. Astal `notifd` sigue vivo (AUR `libastal-notifd-git` actualizado 2026-05-17). Habría que traer AGS/GTK además de Quickshell: dos pilas gráficas en una tablet con 7,4 GB de RAM de los que 2,2 GB quedaban libres; sin ventaja. Descartado.

**iNiR** (https://inir.space/docs/notifications/ aparece como destino de la wiki de https://github.com/snowarch/inir/wiki/NOTIFICATIONS, no se pudo leer). Fork de dots de Quickshell. Sin datos fiables; no evaluado.

### 3.3 Lo que usan los móviles Linux

- **Phosh** (https://linuxiac.com/phosh-0-59-linux-mobile-shell-adds-voice-input-new-quick-settings/, 2026-11-17; https://phosh.mobi/releases/rel-0.59.0/ citado por el artículo). Versión 0.59, en `extra` (0.59.0-1, 5,3 MB) junto con feedbackd 0.8.9. Los avisos de Phosh (banner, cajón con grupos por app, despertar la pantalla por categoría y urgencia en 0.28, avisos en pantalla de bloqueo desde 0.29, según https://phosh.mobi/releases/rel-0.28.0/ y rel-0.29.0) están integrados en phosh-shell (GTK + compositor phoc); **no hay demonio independiente** y no corre bajo Hyprland. Lo reutilizable: **feedbackd** (sonidos y vibración por evento, https://gitlab.gnome.org/World/Phosh/feedbackd), que se podría llamar desde nuestro plugin para dar sonido/háptico, y el diseño de interacción (deslizar para descartar, agrupar por app, tocar para abrir).
- **Plasma Mobile** (https://plasma-mobile.org/, 2026-12-06: lo último que se leyó es de diciembre de 2025). Los avisos son del servidor de notificaciones de plasma-workspace (historial, DND por horarios, respuesta en línea, progreso de trabajos, grupos). Está atado a plasmashell y KDE Frameworks; no hay forma razonable de usarlo sin Plasma. La tablet tiene Plasma parcialmente (`layer-shell-qt 6.8.3-2 (plasma)` instalado), pero no el servidor de avisos. No evaluado en detalle; es referencia de diseño.

## 4. Comparativa

| | Agrupado | Acciones | Resp. en línea | Imágenes | Historial | DND | Reglas por app | Progreso | Sonido | Táctil | Peso | Paquete aarch64 | Choca con Omarchy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plugin actual | sí | sí | no | sí | sí | sí | casi no | no | no | solo panel | ya cargado | n/d | n/d |
| swaync 0.12.7 | sí | sí | sí | sí | sí | sí | scripts | no (en la doc) | no | no documentado | alto (GTK4) | sí (`extra`) | sí |
| mako 1.11.0 | sí | sí | no | iconos | sí (CLI) | sí (modos) | sí | sí | por script | `on-touch` | mínimo | sí | sí |
| dunst 1.13.2 | apila | por menú | no | sí | sí | pausa | sí | sí | por script | clic | bajo | sí (instalado) | sí |
| fnott 1.8.0 | no | por menú | no | PNG/SVG | no | pausa | no | sí | no | no | mínimo | sí | sí |
| wired-notify | n/d | clic | n/d | n/d | n/d | n/d | n/d | n/d | n/d | n/d | n/d | solo AUR, X11 | n/d |
| Qs de end-4 | sí | sí | no | n/d | sí | parcial | no | no | no | n/d | = Quickshell | = Quickshell | no |
| caelestia | sí | sí | n/d | n/d | n/d | sí | n/d | n/d | n/d | umbrales | = Quickshell + C++ | no verificado | no |
| Noctalia | sí | sí | no | sí | sí (cifrado) | sí | sí, muy completo | sí | sí | n/d | nativo | no | sí (shell entera) |

Dónde pone n/d es que la documentación consultada no lo dice; no se probó nada en la tablet.

## 5. Caminos recomendados

### Camino B (primero): mejorar el plugin actual
Esfuerzo: medio (pocos días de trabajo, en parches sobre `Service.qml`/`Toast.qml` y omamobile).
Riesgo: bajo-medio. `/usr/share/omarchy/...` lo pisa una actualización de Omarchy; hay que mantener los cambios como parches numerados (ya existe la serie `deploy/uke-omarchy/parches/`, p. ej. un `0040-avisos-*`), reaplicables, o copiar el plugin a `~/.config/omarchy/plugins/` como `uke.avisos` si el cargador de plugins lo permite (a comprobar, no se probó).
Qué gana el dueño, por orden de valor:
1. Descartar tarjetas con el dedo (swipe) y pulsación larga para silenciar la app. Es lo que más se nota hoy.
2. Respuesta en línea con `hasInlineReply`/`sendInlineReply` de Quickshell 0.3.2 (campo de texto en la tarjeta que abre el teclado en pantalla).
3. Barra de progreso (hint `value`) y sonido (`sound-name`/`canberra-gtk-play`, ya instalado) o vibración (feedbackd si se instalase; no se ha instalado nada).
4. Reglas por app en un JSON (silenciar, sin historial, siempre mostrar), con el modelo de Noctalia como guía.
5. Grupos y acciones en el shade de omamobile; una pequeña IPC `list` en el plugin para dejar de leer ficheros (cambio pequeño en el parche).

### Camino C (después, si B se queda corto): centro propio en Quickshell inspirado en caelestia/end-4
Esfuerzo: alto (nuevo plugin con su propio `NotificationServer`, UI propia). Riesgo: medio (se desactiva `omarchy.notifications`; hay que reimplementar DND, códigos 2FA, pantalla completa, los avisos de Omarchy y la IPC que usa omamobile).
Qué gana: un diseño pensado para pantalla de 3200x2136 (tarjetas grandes, tiras de acciones con dedo, panel de grupos con tarjeta de música integrada), sin depender de los parches contra los ficheros de Omarchy.
Consejo: hacerlo solo copiando de B (swipe, reply, reglas) y de la IPC que ya expone el plugin; no por la estética.

### Camino A (reserva): cambiar de demonio
- **A1: mako**: esfuerzo bajo-medio, riesgo medio. Gana consumo mínimo, progreso, reglas, `on-touch` y un `makoctl` con JSON; pierde respuesta en línea (que hoy tampoco hay), el panel integrado y la detección de códigos. El shade tendría que reconstruirse leyendo `makoctl history -j`.
- **A2: swaync**: esfuerzo medio, riesgo medio-alto. Es el único con panel lateral, respuesta en línea y widgets de serie; pero GTK4 con un renderizado extra, táctil sin comprobar, y duplicaría el panel de omamobile (o lo sustituiría). Útil como prueba rápida: se puede arrancar con `swaync --replace` tras parar el plugin, pero **no se probó aquí** (era solo investigación).
Qué gana el dueño: sobre todo un panel ya hecho con widgets; qué pierde: la integración con la barra y el DND compartido, y se arriesga a que Omarchy siga reiniciando el plugin.

## 6. Pruebas pendientes (no hechas, solo lectura)

1. En una sesión de pruebas: parar el plugin (IPC o deshabilitarlo) y arrancar swaync/mako para medir RAM y fluidez con el dedo. Medir cuánto consume hoy el plugin de avisos por separado.
2. Confirmar si un plugin de usuario puede reemplazar a `omarchy.notifications` sin tocar `/usr/share`.
3. Comprobar con una app real que envíe `inline-reply` (Telegram, Fractal, Signal) que `hasInlineReply` llega al servidor de Quickshell.
4. Ver si Hyprland 0.57.2 entrega bien los eventos táctiles a la capa donde viven las tarjetas (`Toast.qml` usa `MouseArea`; para el swipe harían falta `DragHandler`/`SwipeHandler`, como en `NotificationRow.qml`).

## 7. Fuentes consultadas (todas el 2026-12-06 salvo indicación)

- https://github.com/ErikReider/SwayNotificationCenter y /releases (0.12.7 del 30-nov-2026; 0.12.6, 23-mar; 0.12.5, 12-mar)
- https://archlinux.org/packages/extra/x86_64/swaync/ (resultado de búsqueda; 0.12.6-2, 2026-11-09 en x86_64; en la tablet `pacman -Si` da 0.12.7-1, 2026-12-03)
- https://github.com/emersion/mako, /releases, https://man.archlinux.org/man/mako.5.en
- https://dunst-project.org/documentation/
- https://codeberg.org/dnkl/fnott
- https://github.com/Toqozz/wired-notify
- https://github.com/end-4/dots-hyprland y https://raw.githubusercontent.com/end-4/dots-hyprland/main/dots/.config/quickshell/ii/services/Notifications.qml
- https://github.com/caelestia-dots/shell
- https://github.com/AvengeMedia/DankMaterialShell
- https://github.com/noctalia-dev/noctalia-shell, https://docs.noctalia.dev/noctalia/services/notifications/ (rolling main; navegación con v5.6.0)
- https://github.com/noctalia-dev/noctalia-qs (archivado 15-jul-2026, según resultado de búsqueda)
- https://raw.githubusercontent.com/Jas-SinghFSU/HyprPanel/master/README.md, https://aylur.github.io/astal/guide/libraries/notifd, https://aur.archlinux.org/packages/libastal-notifd-git
- https://quickshell.org/docs/v0.2.0/types/Quickshell.Services.Notifications/Notification/
- https://linuxiac.com/phosh-0-59-linux-mobile-shell-adds-voice-input-new-quick-settings/ (17-nov-2026), https://phosh.mobi/releases/rel-0.28.0/ y rel-0.29.0 (resultados de búsqueda)
- https://plasma-mobile.org/ (última entrada visible: 5-dic-2025)
- https://github.com/snowarch/inir/wiki/NOTIFICATIONS (solo redirige a https://inir.space/docs/notifications/)
- Fallidos: https://wiki.archlinux.org/title/Desktop_notifications (bloqueado por Anubis), https://invent.kde.org/plasma-mobile/plasma-mobile (pide login), https://gitlab.gnome.org/World/Phosh/phosh (HTTP 406).

Límites: las funciones se leyeron de README, man y docs; las que dicen «n/d» o «no documentado» no se han descartado, solo no aparecen.
Nada se ha probado en la tablet. Las versiones de paquetes son las de la base de sincronización de la tablet a 2026-12-06.
