# Pulido de Ajustes, cambio de escritorio y notificaciones (27-oct-2026, 22:35–23:10)

Sesión `pulido-ajustes-notif`, lanzada por la gestora a petición del dueño: «pule cómo se abren los ajustes, cómo se desplaza
la pantalla, y las notificaciones». A mitad de la sesión el dueño añadió dos cosas: «cambiar de escritorio es difícil […] y los
gestos van mal» y «en el widget que aparece al tocar *sistema*, quita lo de ventiladores y dibujo rápido, y pon botones para mover
la pantalla seleccionada, con flechas para moverla a uno u otro».

Fuente: todo vive en `deploy/serpbar-tablet/serpbar-pulido-tactil.py` (paso 1z2 de `adapt-serpbar.py`, va después de
`serpbar-animaciones.py`) y en `deploy/serpbar-tablet/qml/Escritorios.qml`; Hyprland en `deploy/escritorio-tactil/tablet.lua`.
`deploy.sh comprobar` = 0 diferencias al terminar; `tablet.lua` de la tablet = el del repo.

## Cómo se midió

`wf-recorder` en la tablet (región de 600×400 o 400×400 lógicos, 60 fps, x264 ultrafast) mientras se abre o cierra por IPC,
y diferencia media entre fotogramas en el PC (`capturas-pulido-ajustes-notif-20261027/grabar-anim.sh` y `analizar-anim.py`).
Ojo: en las medidas de después el dueño tenía uke-notes (fondo blanco) detrás y un fotograma de cada dos salía repetido (~30 fps de
composición) **también en el panel del sistema**, cuyo código solo cambió en duraciones. Lo atribuyo a la carga de uke-notes y no a
estos cambios, pero es una **hipótesis sin A/B con el mismo fondo**. La primera apertura tras reiniciar la shell da tirones porque
crea el widget; no cuenta.

## Cambios

| # | Qué | Antes (medido) | Después (medido) |
|---|---|---|---|
| 1 | **Ajustes (engranaje), cerrar**: un solo fundido de 170 ms (OutQuad) de todo a la vez; antes iban el contenido (150 ms), luego `introBase` con InQuart (150 ms) y luego el fundido de la ventana común (140 ms) | 317 ms en **dos tramos con ~70 ms sin cambio en medio** (el «salto») | 100–180 ms en un tramo |
| 1b | **Ajustes, abrir**: entrada 220 ms OutCubic con escala 0,96→1 desde la esquina del engranaje (`transformOrigin` arriba-izquierda); bloques con 20/40 ms de retardo (antes 30/50/80) | 250 ms | 183–300 ms (con el fondo blanco) |
| 2 | **Panel del sistema** (batería + notificaciones): entrada 280 ms y bloques escalonados cada 15 ms (antes 320–340 ms y cada 25 ms, hasta 470 ms); salida 200 ms (antes 260) | abrir 400 ms, cerrar 283 ms | abrir 166–283 ms, cerrar 133–200 ms |
| 3 | **Cambio de escritorio con 3 dedos**: `gestures:workspace_swipe_cancel_ratio` 0,5 → **0,2**; curva del escritorio `ukeInOut` 200 ms → **`ukeSnap` (0.25,1 / 0.5,1) 250 ms**, que frena al soltar en vez de arrancar lento | hacía falta media pantalla | 1/5 de pantalla (`hyprctl getoption` = 0.200000, `configerrors` vacío). **Sin probar con dedos** |
| 4 | **Notificaciones**: un gesto rápido (> 0,6 px/ms hacia el mismo lado, ≥ 16 px, sin pararse antes de soltar) descarta la tarjeta o el popup; antes solo la distancia (18 % del ancho = 63 px) | — | popup descartado con un arrastre rápido de 50 px (`notif-gesto-rapido-antes-despues.png`, toque virtual `mt-inject path:`) |
| 5 | **Pestaña «Escritorios»** en el panel del monitor de sistema (orden del dueño): fuera **Dibujo** y **Ventiladores**; pestañas Escritorios, Sistema, Temporizador, Notas. Tocar el monitor de sistema abre Escritorios: «Escritorio N · app», **Ir a ◀ Anterior / Siguiente ▶** (`focus m±1`, como los 3 dedos), **Mover <app> ◀ A la izquierda / A la derecha ▶** (`window.move r±1, follow`, como los 4 dedos) y una fila de escritorios con la primera app (+N) para tocar e ir. Botones de 64 px lógicos (~1 cm) | — | `escritorios-pestana.png`; `hl.dsp.focus({ workspace = "4" })` probado (ok). **Mover sin probar** (habría desordenado lo que el dueño tenía abierto) |

## Hallazgos

- **Un popup tocado no se queda pegado**: sospecha refutada. Con un arrastre corto que vuelve, el popup se fue a los 5 s como el de
  control (`cardHover.containsMouse` no se queda a `true` con el toque). El popup «hace 3 min» de la primera captura era de otra sesión.
- **«Los gestos van mal»**: en el journal de `uke-gestures` de este arranque (desde 21:21) hay **0 `three_follow`**, 3 `three_down`,
  1 `four_right` (22:51:56, dx=359) y 2 `tap2`. Entre 22:39 y 22:52 `uke-touch.service` se reinició 4 veces (trabajo de la sesión del
  lápiz) y cada vez `uke-gestures` pierde el táctil ~1 s («dispositivo perdido» → vuelve a leer event5/event6). El `four_right` de
  22:51:56 llegó 4 s después de uno de esos reinicios: si el dueño quería 3 dedos, se leyó un 4.º contacto (¿palma o lápiz?).
  **Sin explicar**; no se tocó `uke-gestures` (no es de esta sesión).
- **Crash de quickshell al arrancar** (23:04:57, SIGSEGV, pid 82389, `coredumpctl`): en el 4.º de 5 `apply` de esta noche, durante el
  escaneo de módulos QML, antes de cargar los ficheros cambiados; la shell se relanzó sola en 1 s (pid 82426, viva) y salió el diálogo
  «Quickshell has crashed», cerrado por dirección. Los otros 4 reinicios, sin crash. Hipótesis: carrera al arrancar con la instancia
  vieja aún viva (la misma ejecución avisa de un `IpcHandler` duplicado de `omarchy.bar`). Core en `/var/lib/systemd/coredump/`.
- `find /home/omarchy -user root` = 3, **ninguno de esta sesión**: `~/.local/share/applications.bak` (22:17) y dos en
  `~/tutor-f0/backup/` (22:36).

## Copias y vuelta atrás

- serpbar: cada `apply` dejó backup (`~omarchy/.local/share/uke-plugins/barra-20261027-2242…2303.tar.gz` y copia en
  `~/backups/uke-barra-*` del PC). Revertir: quitar el paso 1z2 de `adapt-serpbar.py` y `./deploy.sh apply`, o `./deploy.sh revert`.
- Hyprland: `~omarchy/.local/share/uke-escritorio/tablet.lua.antes-pulido-ajustes-notif-20261027`; o `git revert` y
  `deploy/escritorio-tactil/deploy.sh hypr`.

## Para probar con el dedo

1. Cambiar de escritorio con 3 dedos: debería bastar ~1/5 de pantalla, y al soltar terminar suave. Si ahora cambia sin querer,
   subir `workspace_swipe_cancel_ratio` a 0,3 en `tablet.lua`.
2. Tocar el monitor de sistema de la barra (los tres circulitos junto a la hora): pestaña Escritorios; probar **A la derecha / A la
   izquierda** con una app abierta, y las flechas de Ir a.
3. Engranaje (Ajustes): abrir y cerrar; ya no debe haber parón al cerrar.
4. Batería → panel: más rápido al entrar.
5. Notificación: deslizarla rápido a un lado aunque sea poco.
