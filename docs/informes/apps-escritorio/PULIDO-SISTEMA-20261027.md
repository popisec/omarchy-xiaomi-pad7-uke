# Pulido del sistema de la tablet — 27-oct-2026 (sesión pulido-sistema)

Estado (02:06): **primera ronda aplicada y probada en la tablet**, shell reiniciada con OK del dueño (02:01, sin SIGSEGV). Pendiente:
la prueba con el dedo de los gestos desde arriba y las propuestas 6–8 sin decidir.
A las 01:41 el dueño estaba usando la tablet (uke-notes abierto 38 min), así que no se abrieron menús ni el lanzador
para capturarlos: la captura de antes es la pantalla tal cual (`capturas-pulido-20261027/antes-notas-0141.png`) y
las del lanzador son las del 22-oct (`capturas-escritorio-tactil-20261022/lanzador.png`).

## Medido (27-oct 01:41, uptime 2 d 23 h)

| Qué | Valor | Cómo |
|---|---|---|
| quickshell | RSS 336 MB, 0,7 % CPU | `ps -u omarchy` |
| Hyprland | RSS 124 MB, 0,8 % CPU | ídem |
| **localsearch-3** (indexador de GNOME) | **14,6 % de un núcleo de media**: 2 h 08 min de CPU en 14 h 41 min | `ps -o etime,time -p 1243189` |
| Capas | `qs-dock` y `qs-floating-overlay` a pantalla completa (1600×1068) siempre puestas | `hyprctl layers` |
| Animaciones | las de `tablet.lua` (150–220 ms, `popin 92%`, `slide`) | `~/.config/hypr/tablet.lua` |
| Redondeo de ventanas | 0 | `hyprctl getoption decoration:rounding` |
| Temas | serpbar «Tokyo» (Tokyo Night), GTK `Adwaita-dark`, iconos `Yaru-purple`, fuente de la barra `Adwaita Mono` | `settings.json`, `gsettings` |

## Gestos vigentes (`~/.config/uke-gestures.conf`)

| Gesto | Acción |
|---|---|
| 1 dedo desde arriba | **menú de apagado** (`omarchy.power`), donde está Logout |
| 1 dedo desde abajo | teclado en pantalla |
| 1 dedo desde izquierda o derecha | Atrás (`alt+left`, los dos bordes) |
| 2 dedos desde arriba / abajo | panel de audio / rotar |
| 3 dedos arriba / abajo | lanzador / cerrar app |
| 3 dedos izq./der. | app siguiente / anterior (salta, no sigue al dedo) |
| pellizco 3 dedos dentro / fuera | dividir-unir / pantalla completa |

## Propuestas (por prioridad)

1. **Bajar desde arriba abre el menú de apagado.** En una tableta ese gesto es el de notificaciones y ajustes
   rápidos; hoy un roce en el borde superior pone Logout/Reboot a un toque. Propuesta: centro de notificaciones
   (o el panel de ajustes rápidos de serpbar) y dejar el apagado en el botón físico y en la barra.
2. **localsearch-3 gasta ~15 % de un núcleo sin parar** (indexa ficheros para la búsqueda de Nautilus). No es UI,
   pero es lo que más batería gasta de lo visto. Propuesta: apagarlo (o limitarlo a `~/Documentos`).
3. **Dock de serpbar**: capa a pantalla completa permanente, con 6 apps fijas que repite el lanzador; la RAM de
   quickshell subió de ~295 a ~595 MB al activarlo (A/B pendiente). Propuesta: medir con y sin dock y, si ahorra,
   quitarlo (el lanzador de 3 dedos arriba ya hace de «home»).
4. **Lanzador**: letra monoespaciada, iconos sueltos con fondo negro cuadrado (Fractal, Image Viewer), entradas sin
   icono («Nuevo apunte», «Sincronizar notas») y duplicados. Propuesta: letra sans, iconos en una cuadrícula uniforme
   con forma común, sin entradas sin icono.
5. **Coherencia visual**: cuatro estilos a la vez (Tokyo Night en la barra, Adwaita-dark, iconos Yaru morados y
   letra mono). Propuesta: un solo tema y un solo juego de iconos.
6. **Ventanas**: sin redondeo; en modo dividido, huecos de 3/6 px y borde de 3 px. Propuesta: esquinas de ~12 px
   y separador fino al dividir (coste de GPU nulo en reposo).
7. **Barra**: 4 píldoras de utilidades (omaplug, omascale, Bitwarden) además de las de sistema. Propuesta: agruparlas
   o moverlas al panel de ajustes rápidos.
8. **Cambio de app con 3 dedos**: salta sin seguir al dedo; las animaciones ya van a 150–220 ms. Mantener salvo que
   el dueño prefiera otra velocidad.

## Respuestas del dueño (27-oct 01:45)
- Borde superior: «las notificaciones aparecen a la derecha cuando clico la batería; deslizar el dedo no abre nada».
- Indexador: apagarlo. Dock: quitarlo ya. Estilo: Tokyo Night + letra sans + iconos Papirus-Dark + esquinas de 12 px.

## Aplicado (27-oct 01:47–02:00, turnos cortos `pantalla`/`sistema`, copias en `~omarchy/.local/share/uke-pulido/backup-20261027/`)

| # | Cambio | Comprobado en la tablet |
|---|---|---|
| 1 | **Dock quitado**: `serpbar/settings.json` → `dock.enabled = false`. Se aplica en vivo (el `Loader` lo descarga) | la capa `qs-dock` (1600×1068) desaparece de `hyprctl layers` |
| 2 | **localsearch-3 enmascarado** (`systemctl --user mask --now`) | sin proceso; `is-active` = inactive |
| 3 | **Gestos rotos arreglados.** El demonio detectaba `edge_top` (journal, 01:44:15–21, tres intentos del dueño) pero mandaba `omarchy-shell omarchy.power toggle` → «Target not found» (con serpbar ese módulo no se carga). Igual `two_edge_top` → `omarchy.audio`. Ahora: 1 dedo desde arriba = panel de batería con notificaciones de serpbar (`serp.main handleCommand toggle system`); 2 dedos desde arriba = panel de volumen (`… toggle volume`). Conf: `deploy/touch-mode/uke-gestures.conf`, recargada con `SIGHUP` | IPC probado: `despues-panel-system.png`, `despues-volumen.png`; sha256 de la conf igual al repo. **Falta el dedo del dueño** |
| 4 | **Letra sans.** serpbar `theme.fontFamily` Adwaita Mono → **Inter** (en vivo). **Hallazgo**: con `LANG=C`, fontconfig resolvía `sans-serif` a **Noto Naskh Arabic**; nuevo `~/.config/fontconfig/fonts.conf` (`deploy/pulido-sistema/fonts.conf`) fija Inter para sans/system-ui, Noto Serif para serif y deja JetBrainsMono NF como mono. GTK `font-name` = Inter 11 | `fc-match sans-serif` → Inter; barra en Inter: `despues-barra-inter.png`. Las apps abiertas lo cogen al relanzarse |
| 5 | **Iconos Papirus-Dark**: `pacman -S papirus-icon-theme` (20260801-1, `any`, 24,5 MiB; sin dependencias nuevas, `uke-hold.conf` no le afecta). `icon-theme` Yaru-purple (que **no estaba instalado**: caía en hicolor/Adwaita) → Papirus-Dark. El lanzador prefiere Papirus y de él solo escanea 64×64 (Papirus trae ~30 000 SVG; el bucle de `<mask>` haría un `grep` por cada uno): escaneo 0,5 s, 8812 rutas | `despues-lanzador.png`, `lanzador-zoom.png`: iconos uniformes, Fractal e Image Viewer ya sin recuadro negro |
| 6 | **Esquinas de 12 px al dividir** (`rounding = 12`, `rounding_power = 2.4`); con una sola app siguen rectas (regla de ventana `w[tv1]` → `rounding = 0`; el campo `rounding` no existe en `hl.workspace_rule`, lo dijo `configerrors`) | `configerrors` vacío; `despues-dividir.png` (dividido 1 s y vuelto a unir) |

**Letra del lanzador**: `Launcher.qml` ya pide Inter y está desplegado (sha256 igual al repo), pero el shell no recarga el QML de un plugin
en caliente (ya visto el 26-oct con el OSK): **entra al reiniciar la shell**. No la reinicié porque el dueño la estaba usando y hay un SIGSEGV
conocido al reiniciar (`QUICKSHELL-CRASH-REINICIO-20261024.md`).

### Coste (antes 01:45 → después 02:00, 30 s en reposo con dos apps abiertas)

| | antes | después |
|---|---|---|
| quickshell PSS + swap | 373 + 188 = 561 MB | 415 + 52 = 467 MB |
| quickshell CPU | 0,73 % | 0,67 % |
| Hyprland CPU | 1,90 % | 1,13 % |
| localsearch-3 | 14,6 % de un núcleo | 0 |

Ojo: la RAM no es un A/B limpio (la swap volvió a memoria al abrir el lanzador y los paneles). Sin reiniciar la shell, quitar el dock solo
bajó 7 MB al momento (01:48); la cifra real se mide tras el próximo reinicio de la shell.

### Tras reiniciar la shell (02:01, OK del dueño)
`omarchy-restart-shell` como omarchy: pid 114731 → 1307142, **sin coredump** (`coredumpctl list quickshell` vacío). Capas: fondo, barra y
`qs-floating-overlay` (sin `qs-dock`). Teclado en pantalla `loaded:true`, `uke-touch` activo, `uke-gestures` vivo. El lanzador ya sale en
**Inter** con 8583 iconos indexados (`tras-reinicio-lanzador-zoom.png`).

| quickshell, 30 s en reposo | antes del reinicio (con dock, 01:45) | 1 min tras reiniciar | 3 min tras reiniciar |
|---|---|---|---|
| PSS + swap | 561 MB | 331 + 0 MB | **335 + 0 MB** |
| CPU | 0,73 % | 0,90 % | 0,97 % |

Bajan ~225 MB, pero se comparan 3 días de uptime con una shell recién arrancada: la parte que se debe al dock no se puede separar
sin volver a activarlo y reiniciar otra vez (no se hizo). Para comparar: ~295 MB por la mañana del 26-oct, antes de activar el dock y el
lanzador de serpbar. Hyprland: 1,1–1,3 % de CPU, igual que antes.

### Revertir
Ver `deploy/pulido-sistema/README.md`.

## Segunda tanda (27-oct 12:40–13:00, tras despertar la tablet; uptime 1 h, shell pid 2103)

Respuestas del dueño (12:45): fondo **se mantiene**; acentos de la barra **a Tokyo Night**; 3 dedos **que sigan al dedo**; omaplug +
omascale **se quedan así**. Antes, en el chat: «bitwarden puedes quitarlo».

| # | Cambio | Comprobación |
|---|---|---|
| 7 | Bitwarden fuera de la barra | JSON válido, `quickshell` vivo (pid 2103 sin cambio) |
| 8 | Tema Omarchy → tokyo-night, sin cambiar el fondo (`OMARCHY_THEME_SKIP_BACKGROUND=1`) | `theme.name` = tokyo-night; fondo sigue en `backgrounds/catppuccin/wallhaven-8g5gej…`; `icon-theme` sigue Papirus-Dark (overlay `icons.theme`, sin él habría puesto Yaru-magenta, no instalado); `gtk-theme` Adwaita-dark; borde activo `ff7aa2f7`; `hyprctl configerrors` vacío; 4 s, rc 0. Capturas `antes-tokyo-lanzador.png` / `despues-tokyo-lanzador.png` (cambio sutil: fondo del lanzador más azul noche) |
| 9 | Acentos de grupo de la barra a Tokyo Night | `despues-acentos-barra.png` (wifi #8aafff muestreado = #7aa2f7 aclarado por serpbar) |
| 10 | 3 dedos en horizontal siguen al dedo | ver abajo |

### 3 dedos que siguen al dedo (cómo)
El deslizamiento nativo de Hyprland (`hl.gesture` 3 dedos horizontal = workspace, ya en `looknfeel.lua`) solo existe para **touchpads**,
y el de pantalla táctil (`workspace_swipe_touch`) no arranca con este táctil (medido 22-oct). Solución: `uke-gestures.py` crea un
**touchpad virtual uinput** (`uke-gestures-virtual-touchpad`, 300×200 mm, 40 u/mm) y, cuando 3 dedos se mueven en horizontal más de
`three_follow_start` = 40 px con dominancia 1,5, le reenvía el desplazamiento del centroide (un ancho de pantalla = 3000 u =
`gestures:workspace_swipe_distance`, perfil plano ⇒ 1:1). Al levantar los dedos (o uno), se levantan en el touchpad y Hyprland decide
cambiar o volver (cancel_ratio 0,5; un golpe rápido fuerza el cambio). Arriba/abajo/pellizco de 3 dedos siguen igual (lanzador, cerrar,
dividir, pantalla completa).

Pruebas:
- **Prototipo en la tablet** (`tp-proto.py`, touchpad virtual de 4000 u): Hyprland lo lista en `hyprctl devices` y un deslizamiento de
  −2500 u cambió del escritorio 2 al 3 (12:51). Una prueba de recorrido parcial a −40/−80 u no movió nada (umbral de libinput) ⇒ se
  subió la escala ×10.
- **Prueba en seco en el PC** (eventos sintéticos al `Gestures` con un touchpad falso): 1200 px a la izquierda ⇒ `down`, 40 `move`
  hasta −1125 u, `up`, y **no** lanza `three_left`; con `three_follow = 0` lanza `three_left` como antes; 3 dedos hacia arriba ⇒
  `three_up` sin tocar el touchpad; levantar un dedo a mitad ⇒ `up` una sola vez.
- **Desplegado** 12:58: `hyprctl configerrors` vacío, `workspace_swipe_distance` = 3000, servicio `active`, log «uinput: puntero,
  teclado y touchpad virtuales creados».
- **Sin probar con dedos reales** (el dueño estaba usando la tablet; queda para él, como el deslizar de 1 y 2 dedos). Hipótesis no
  verificada: que 1:1 se sienta bien; si va corto o largo, se ajusta `three_follow_units` (conf + SIGHUP) junto con
  `workspace_swipe_distance` (tablet.lua).

### Coste (30 s en reposo)
| | 12:47 (antes de tema) | 12:59 (después) |
|---|---|---|
| quickshell PSS | 323 MB | **492 MB** (anon 455 MB) |
| quickshell CPU | 0,70 % | 1,50 % |
| Hyprland CPU | 6,6 % (dueño usando la tablet) | 3,1 % |

La subida de quickshell coincide con `omarchy-theme-set`, que al final hace `omarchy-theme-switcher --preload` (precarga en la shell el
selector de temas con sus vistas previas) y `omarchy-theme-bg-cache`. Hipótesis no verificada: se libera al reiniciar la shell (no se
reinició: el dueño estaba usando la tablet). El touchpad virtual no gasta nada en reposo (solo escribe mientras hay 3 dedos).

### Visto de paso (no tocado)
- `/home/omarchy/tutor-f0/backup/` tiene 2 ficheros de root (11:56) y `tutor-pkg-rs/.git` 6: son de la sesión del tutor, no de esta
  (regla 10: `find /home/omarchy -user root` ya no da 0).

### Segundo reinicio de la shell (13:10, OK del dueño)
`omarchy-restart-shell`: pid 2103 → 77285, **sin coredump**. Capas: `wallpaper-bg`, `quickshell` (barra), `qs-floating-overlay`.
`uke-gestures` y `uke-touch` activos; tema tokyo-night; lanzador en Inter + Papirus (`tras-reinicio-2-lanzador.png`).

| quickshell, 30 s en reposo | justo antes del reinicio | 1 min después | 3 min después |
|---|---|---|---|
| PSS + swap | 378 + 98 = 476 MB | 336 + 0 MB | **335 + 0 MB** |
| CPU | 0,57 % | 0,83 % | 1,07 % |

Confirmado: los ~150 MB de más eran de la sesión de shell vieja (precarga del selector de temas de `omarchy-theme-set`); tras
reiniciar vuelve a lo mismo que el primer reinicio sin dock (335 MB). **Regla práctica:** tras un `omarchy theme set`, reiniciar la shell.

## Tercera tanda (27-oct 14:20–14:50): gesto de arriba fuera, animaciones del cajón y de ajustes, iconos

Pedido del dueño: «gesto de bajar 1 dedo nunca funcionó, y no lo quiero; las de la esquina izquierda, cajón de apps y ajustes, esas
animaciones van mal; los iconos del cajón no me encantan».

**Gesto**: `edge_top` vacío (conf recargada con SIGHUP, «conf recargado»). `two_edge_top` (volumen) sigue.

### Animaciones: cómo se midió
`wf-recorder` de la tablet, región central 600×400 a 60 fps (`libx264 ultrafast`; a pantalla completa el propio grabador saturaba la
CPU y perdía fotogramas), fotogramas con `ffmpeg showinfo` y diferencia media entre fotogramas consecutivos.

| | antes (pantalla completa) | causa | después (región, 60 fps) |
|---|---|---|---|
| Cajón, abrir | ~3 pasos en 80 ms (fundido de 120 ms que empezaba en el mismo fotograma que la creación de la rejilla) + fundido de capa de Hyprland encima | QML + Hyprland a la vez | 8 fotogramas seguidos en ~140 ms (sube y aparece) |
| Cajón, cerrar | 1 salto con un fotograma fantasma | `LazyLoader` destruía la ventana sin animar | ~170 ms seguidos (baja y se desvanece) |
| Ajustes, abrir | ~0,7 s hasta el primer fotograma, luego ~0,65 s a pocos fps | botón → `bash qs_manager.sh` (3 `source` + `app_rank.py`) → IPC; entrada de 650 ms + escalonados hasta 830 ms, encima del fundido de 200 ms de la ventana común | IPC directo (115–160 ms frente a 210–270 ms medidos); entrada ~0,4 s casi toda a 60 fps |
| Ajustes, cerrar | — | salida 150+200 ms | 150+150 ms |

Código: `deploy/escritorio-tactil/uke.launcher/{Launcher,Service}.qml`, `tablet.lua` (`no_anim` para `uke-launcher`) y
`deploy/pulido-sistema/serpbar-animaciones.py` (parche aparte e idempotente sobre el plugin instalado, para no pisar los cambios sin
commit de la auditoría en `adapt-serpbar.py`). Shell reiniciada a las 14:25 (pid 77285 → 90589, sin coredump, `configerrors` vacío).
**Falta que el dueño lo pruebe con el dedo.**

> **27-oct tarde (sesión serpbar-despliegue):** `serpbar-animaciones.py` se movió a `deploy/serpbar-tablet/` y lo llama
> `adapt-serpbar.py` (paso 1z); dock, letra, Bitwarden y acentos están en `deploy/serpbar-tablet/ajustes-tablet.json`/`TABLET_IDS`.
> Redesplegar serpbar ya no deshace este pulido (`deploy.sh comprobar` = 0 diferencias con la tablet).

### Iconos
Comparativa con sus apps en 4 estilos (`comparativa-iconos.png`: A mezcla actual, B Papirus en todas, C Tela círculo, D originales).
Decisión del dueño: **mezcla actual, pero Steam y Claude con el icono de Tela círculo e Immich con su icono oficial**; tamaño igual
(92 px). Hecho y visto en `despues-iconos-lanzador.png`. El lanzador se recargó solo al tocar `Service.qml` («Local plugin changed,
reloading: uke.launcher»), sin reiniciar la shell.
