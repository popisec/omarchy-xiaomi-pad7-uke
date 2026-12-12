# Prueba de verdad de los widgets de serpbar en la uke (28-oct-2026, 02:22–03:10)

Sesión **probar-widgets-serpbar** (turno `pantalla`). Cada control se **tocó en la tablet** con toques sintéticos de dedo
(`mt-inject.py`, pantalla táctil uinput `uke-mt-prueba`, el mismo inyector de `deploy/escritorio-tactil/`) y se comprobó el
efecto con captura (`grim`) y con el estado real del sistema (`wpctl`, `/sys/class/backlight`, `powerprofilesctl`/cpufreq/GPU,
`systemd-inhibit --list`, `settings.json`, `hyprctl`, socket de mpv, `wl-paste`). Nada se dio por bueno leyendo código.

- Capturas: `archivo/capturas/widgets-serpbar-20261028/NN-*.jpg` (reducidas a 1000 px; el número de la tabla es el `NN`).
  Ojo: en el fondo salen la app Claude del dueño y la app `app-estudio` de otra sesión.
- Ayudantes usados (en `/tmp/pw` de la tablet, tmpfs, de omarchy): `pw` (setpriv como omarchy: `tap`, `path`, `sj`, `hc`, `close`)
  y `seq.sh` (secuencia de toques con un solo dispositivo uinput). Coordenadas lógicas 1600×1068.
- Estado inicial (02:22) y final (03:10), comprobado: volumen del sumidero por defecto 0,00, brillo 21/2047, cafeína activa
  (`manualInhibit` true + inhibidor `serpbar-cafeina`), No molestar apagado, filtro de luz azul apagado. Perfil: `balanced` a las
  02:22 y `power-saver` a las 02:47 (lo cambió otro, no esta sesión); se dejó en `power-saver`, el último visto antes de tocarlo.

## Resumen

| Veredicto | Cuántos | Cuáles |
|---|---|---|
| **Funciona** | 19 | Ajustes (navegación y cierre), lanzador, píldoras de escritorios, Navidrome, reloj/calendario/tiempo, monitor del sistema (pestaña Escritorios: ir a), Omaplug (abrir/cerrar), OmaScale (copiar, filtro, ping), panel Wi-Fi (vista), panel Bluetooth (vista), volumen (panel), brillo, volumen del panel de batería, perfiles de energía, cafeína, No molestar, centro de notificaciones (descartar con gesto y Limpiar), tostadas normales que caducan, Probar notificación |
| **Roto → arreglado** | 1 | Panel de batería/sistema tapaba la barra: el toque «para cerrarlo» caía en **Logout** y lo armaba. Parche 06, desplegado y re-probado |
| **Roto (pendiente)** | 1 | Filtro de luz azul (Ajustes → Pantalla y el botón luna del panel): guarda el ajuste pero no hace nada, falta `wl-gammarelay-rs` |
| **A medias** | 5 | Bandeja (el menú del icono no se abre con el dedo), Escritorios → «Mover» (el foco se va a la otra app), Bienestar (0 min, sin datos), Acerca de (CPU «Desconocido», «Unknown GPU»), Ajustes → General y Tema tardan > 1,2 s en abrir |
| **No probado** | — | Lo que corta acceso o la sesión (Wi-Fi, Bluetooth, avión, Tailscale, Logout, bloquear, suspender, reiniciar, apagar), escala de la interfaz, resto de pestañas del panel lateral, interior de Omaplug, fondos de pantalla y widgets fuera de la barra |

## Barra, izquierda

| Widget / control | Qué se tocó | Esperado | Qué pasó | Evidencia | Veredicto |
|---|---|---|---|---|---|
| Engranaje | toque (25,23) | abre Ajustes | abre Ajustes en la última pestaña (Barra → General) | 02 | funciona |
| Lupa | toque (63,23) | lanzador `uke.launcher` | capa `uke-launcher` a pantalla completa con las apps | 26 | funciona |
| Lanzador → app | toque en «Foot» | abre la app | `foot` en el escritorio 3 (`hyprctl clients`); cerrada después | 27 | funciona |
| Lanzador → buscar | `wtype kavi` | filtra | queda solo «Kavita» | 29 | funciona |
| Lanzador → X | toque (1524,60) | cierra | capa `uke-launcher` desaparece | 30 | funciona |
| Píldoras de escritorios | toque en la 1.ª, luego en la 2.ª | cambia de escritorio | `activewindow` firefox 1 → Claude 2; la píldora activa se alarga | 31 | funciona |
| Navidrome ♫ | toque | panel de música | panel con biblioteca de Navidrome (álbumes con carátula) | 32 | funciona |
| Navidrome → álbum → Reproducir | toque en «DOLCE DONCELLA» y en Reproducir | suena | mpv: `media-title` «DOLCE DONCELLA», `pause` false, `time-pos` 5,4 s; la píldora muestra ♫ ⏸ | 33, 34 | funciona |
| Navidrome → pausa | toque en ⏸ | pausa | mpv `pause` true, `time-pos` parado en 6,9 s | 35 | funciona |
| Navidrome (cerrar) | toque en la píldora | cierra | panel cerrado (se paró la cola con `stop` por el socket para dejarlo como estaba) | 36 | funciona |
| Bandeja ✳ (Claude) | toque; pulsación larga de 1,1 y 2,5 s | activar / menú | toque: no trae la ventana de Claude (llamar a `Activate` por D-Bus directamente tampoco: es la app). El menú del icono solo se abre con hover o clic derecho, y al dedo no hay ninguno de los dos. Se probó un `onPressAndHold` (abrir el menú): **no aparece ningún menú**; retirado del parche | 37, 38, 97–100 | a medias |

## Barra, centro

| Widget / control | Qué se tocó | Esperado | Qué pasó | Evidencia | Veredicto |
|---|---|---|---|---|---|
| Reloj | toque | calendario + tiempo | calendario de octubre, hora grande, previsión por horas y tiempo de CIUDAD-EJEMPLO | 39 | funciona |
| Calendario → mes siguiente; tiempo → día siguiente | toques en las flechas | cambia | «NOVIEMBRE 2026» y «JUEVES 18,1 °C» | 40 | funciona |
| Reloj (cerrar) | toque en la píldora | cierra | cerrado | 41 | funciona |
| Monitor del sistema (círculos) | toque | panel lateral en la pestaña Escritorios | aparece unos 0,5 s después del toque y **se esconde solo a los 3 s si no se toca** (es la «gracia» de `Floating.qml`); si se toca, sigue abierto | 42–46, 48 | funciona |
| Escritorios → Siguiente / Anterior | toques | cambia de escritorio | Siguiente desde el 2 va al 1 (es cíclico entre ocupados, `m+1`); Anterior vuelve | 47, 50 | funciona |
| Escritorios → teselas 1 y 2 | toques | va a ese escritorio | Claude 2, firefox 1 | — | funciona |
| Escritorios → Mover a la derecha / izquierda | toque «A la derecha» con Firefox; luego «A la izquierda» | mueve la app y la sigue | firefox pasó del 1 al 2 ✓, pero **el foco quedó en Claude** (la otra app de ese escritorio) y «A la izquierda» movió **Claude** al 1. Se dejó todo como estaba con `hyprctl` | 49 | a medias |
| Panel lateral → otras pestañas (CPU, temporizador, documento, círculo) | toques en la tira izquierda | cambia de pestaña | el panel se había cerrado antes y los toques cayeron en `app-estudio` (otra sesión), sin efecto visible | 88–91 | no probado |

## Barra, derecha

| Widget / control | Qué se tocó | Esperado | Qué pasó | Evidencia | Veredicto |
|---|---|---|---|---|---|
| Omaplug (puzle) | toque; otro toque | panel de plugins / cierra | «OMAPLUG 46 plugins · 30 enabled», lista de plugins; se cierra con la píldora. Dentro no se tocó nada (activar o quitar plugins es persistente) | 51, 52 | funciona (abrir/cerrar) |
| OmaScale (rejilla) | toque | panel de Tailscale | uke Connected, 100.64.0.3, dispositivos | 53 | funciona |
| OmaScale → Copy (IP local) | toque | copia | `wl-paste` = `100.64.0.3` y notificación «IP Copied». **Pisó el portapapeles del dueño** (no se pudo restaurar) | — | funciona |
| OmaScale → «En línea (5)» | toque | filtra | 5 dispositivos en línea | 54 | funciona |
| OmaScale → Ping (PC-PORTATIL) | toque | ping | «68ms (direct)» | 56 | funciona |
| OmaScale → ON/OFF, Admin, exit node | — | — | — | — | no probado: corta acceso |
| Wi-Fi | toque; otro toque | panel | RED-EJEMPLO-3 conectado, 192.0.2.187, 41 %, WPA2; se cierra con la píldora | 57 | funciona (vista) |
| Wi-Fi → botones (apagar, escanear, QR) | — | — | — | — | no probado: corta acceso |
| Bluetooth | toque; otro toque | panel | Xiaomi Focus Pen conectado, 100 % | 58, 59 | funciona (vista) |
| Bluetooth → desvincular, apagar, escanear | — | — | — | — | no probado: teclado/lápiz del dueño |
| Volumen | toque | panel | Altavoces de la tablet (UKE) predeterminados, salidas | 60 | funciona |
| Volumen → deslizador | toque al 30 % | sube | `wpctl` 0,30; la píldora pone 30 % | 61 | funciona |
| Volumen → silenciar | dos toques | mute / unmute | `0.30 [MUTED]` → `0.30` | — | funciona |
| Volumen → Entradas / Transmisiones | toques | cambia de pestaña | «Micro interno (UKE)» 100 % / «Altavoces de la tablet» | 62, 63 | funciona |
| Batería | toque | panel del sistema | usuario, deslizadores, botones rápidos, notificaciones, energía | 64 | funciona |

## Panel de batería / sistema

| Control | Qué se tocó | Esperado | Qué pasó | Evidencia | Veredicto |
|---|---|---|---|---|---|
| **Cerrar el panel con la píldora** | 2.º toque en la píldora de batería | cierra | **antes del arreglo:** el panel ocupaba toda la altura y tapaba la barra; el toque caía en **«Cerrar sesión»** y lo armaba («Confirm» 4 s, el resguardo 1e del 22-oct). Un tercer toque habría cerrado la sesión. **Después del parche 06:** el panel empieza bajo la barra; la píldora lo abre y lo cierra, y Logout no se arma (`loginctl`: la sesión de tty1 sigue) | 71, 92–96 | roto → **arreglado** |
| Brillo | toque al 25 % | sube | `brightness` 21 → 512; restaurado a 21 | 65 | funciona |
| Volumen | toque al 20 % | sube | `wpctl` 0,20; restaurado a 0 | — | funciona |
| Perfil Rendimiento | toque | cambia | `powerprofilesctl` performance | 66 | funciona |
| Perfil Equilibrado | toque | cambia | balanced, `policy7 max` 1900800, GPU 736 MHz | — | funciona |
| Perfil Ahorro | toque | cambia | power-saver, `policy7 max` 1209600, GPU 500 MHz | 68 | funciona |
| Cafeína | dos toques | apaga / enciende | off: `manualInhibit` False y desaparece el inhibidor `serpbar-cafeina`; on: vuelve (1) | 67 | funciona |
| Luna (botón rápido) | dos toques | filtro de luz azul | cambia `display.monitors.*.enabled` en settings.json, pero **no se aplica nada**: el script `blue_light_filter.sh` usa `wl-gammarelay-rs`, que no está instalado (tampoco `hyprsunset`) | 69 | **roto** |
| Silencio (No molestar) | toque, `notify-send`, toque | sin tostadas | `notifications.dnd` true; la notificación no sale como tostada y va al centro; apagado después | 70, 80, 81 | funciona |
| Notificaciones → gesto de descartar | arrastre rápido hacia la derecha | se va | el grupo «notify-send (3)» desaparece | 82, 83 | funciona |
| Notificaciones → Limpiar | toque | vacía | centro vacío (gato dormido), sigue vacío al reabrir | 85, 86 | funciona |
| Wi-Fi, Bluetooth, avión | — | — | — | — | no probado: corta acceso |
| Cerrar sesión, bloquear, suspender, reiniciar, apagar | — | — | — | — | no probado: corta la sesión |

## Ajustes (engranaje)

| Pestaña / control | Qué se tocó | Qué pasó | Evidencia | Veredicto |
|---|---|---|---|---|
| Bienvenida | toque | logo y «Acerca de» | 03 | funciona |
| General | toque | foto, idioma (Español), sonidos, clima CIUDAD-EJEMPLO… **Tarda más de 1,2 s**: con 1,2 s de espera seguía en Bienvenida; con 3 s, abierta | 04, 14 | funciona (lenta) |
| Tema | toque | fondo, fuente Inter, radio, temas de color. **Lenta** como General | 05, 15 | funciona (lenta) |
| Barra → General / Módulos | toque | posición, ancho, grosor, estilo, módulos por zona | 02, 16 | funciona |
| Pantalla → General | toque | DSI-1 3200×2136 120 Hz, filtro de luz azul, escala | 18 | funciona |
| Pantalla → filtro de luz azul | encender y apagar | el interruptor cambia y aparecen horario y temperatura, pero no hay ningún proceso de gamma: **no hace nada** (ver arriba) | 23, 24 | **roto** |
| Pantalla → escala de la interfaz | — | — | — | no probado (reescala la pantalla del dueño) |
| Pantalla → Widgets | toque | DSI-1 (0 widgets), «No hay widgets activos» | 22 | funciona (vacía) |
| Notificaciones | toque | posición, No molestar, sonido «Curious» | 20 | funciona |
| Notificaciones → Probar notificación | toque | tostada «Probar notificación». Es `notify-send -u critical`: **no caduca por diseño** (seguía a los 14 min hasta que se descartó). El sonido no se pudo oír: el volumen estaba a 0 | 21 | funciona |
| Notificación normal | `notify-send` | sale y se va sola antes de 7 s | 78, 79 | funciona |
| Inactividad | toque | atenuar 150 s, bloquear 300 s, DPMS 450 s, suspender 600 s | 06 | funciona (vista) |
| Dock | toque | «Activar dock» apagado (la tablet no lleva dock) | 07 | funciona (vista) |
| Lanzador | toque | posición, ancho, elementos | 08 | funciona (vista) |
| Bienestar | toque | «Hoy 0m», «Promedio diario 0m», «Sin datos» con la tablet en uso | 09 | a medias |
| Acerca de | toque | uke-arch, kernel 7.2.9-senemos, 7,3 GB… pero **Procesador «Desconocido»** y **«Unknown GPU»** | 10 | a medias (cosmético) |
| X (cerrar) | toque (238,876) | cierra Ajustes | 25 | funciona |

## Fuera de la barra (no probados)

`uke.bateria` (Batería exacta), `omarkyy.tablet` (teclado en pantalla), `USUARIO.bitwarden` y `uke.elsewhen` están instalados
pero **no están en el layout de serpbar** (Ajustes → Barra → Módulos, «Disponibles»): no hay nada que tocar en la barra.
Tampoco se probó el selector de fondos ni los widgets de escritorio (no hay ninguno activo).

## Arreglo aplicado: parche 06 (panel del sistema bajo la barra)

`deploy/serpbar-tablet/parches/06-panel-sistema-bajo-barra.patch` sobre `dist/quickshell/WindowRegistry.js`:
- `system` (barra arriba) pasa de `anchor: "right"` a `anchor: "top-right", mt: 52`, como los otros paneles de la derecha.
- `h: "fill"` descuenta `mt`/`mb` (solo afecta a `system`; los demás «fill» no tienen márgenes).

Desplegado con `deploy.sh apply` (turno `pantalla`; qmllint 303 QML sin errores de sintaxis; «64 WARN en 20 s, ningún
failed to load»; backup `barra-20261028-025835.tar.gz`, sha `14d10fd2…`), `comprobar` = EXACTAMENTE. Re-probado tocando (92–96):
abrir con la píldora, cerrar con la píldora, abrir y cerrar otra vez; el botón de Logout nunca se armó.
El resguardo del 22-oct (dos toques para Logout) se queda: ahora es una segunda red, no la única.

## Incidentes de la prueba (para que conste)

- **02:50:** un arrastre de prueba para descartar una tostada se hizo con el panel de batería todavía abierto (el toque «para
  cerrarlo» no lo cerró: es el fallo de arriba) y cruzó el deslizador de volumen: **volumen al 100 % unos 10 s**, con una
  notificación normal de por medio (pudo sonar). Se dejó otra vez a 0.
- El mismo toque fallido de las 02:50 **armó el Logout** durante 4 s. No se cerró la sesión.
- OmaScale «Copy» pisó el portapapeles del dueño.
- Entre las 02:50 y las 02:56 otra sesión (R12, del Claude del dueño) abrió `app-estudio` en el escritorio 3 sin turno, mientras
  esta sesión lo tenía. Cuatro toques destinados al panel lateral cayeron en esa app (sin efecto visible).
- `find /home/omarchy -user root` = 1, ajeno: `tutor-f0/backup/app-estudio-bin-e9b19036`. Esta sesión no escribió en el home.

## Pendientes

1. **Filtro de luz azul — ARREGLADO 28-oct ~10:45** (parche 07, ver NOTAS-2026-10): `hyprsunset` y `SERPANTINUM_DIR`. Lo de antes: necesita `wl-gammarelay-rs` (o cambiar `blue_light_filter.sh` a `hyprsunset`, que está en `extra`
   pero tampoco está instalado). Requiere pacman con turno `sistema` y comprobar antes que el DSI de la uke acepta tablas de gamma.
2. **Bandeja al dedo:** el menú del icono (`TrayMenuController` → `popouts/TrayBase.qml`) no se ve ni forzándolo con una
   pulsación larga. Falta averiguar si `TrayBase` se dibuja en algún caso (es el punto 6 de la auditoría del 26-oct).
3. **Escritorios → Mover:** tras mover con `follow = true`, el foco acaba en la otra app del escritorio destino (posiblemente
   el gancho de `tablet.lua`), así que el siguiente «Mover» mueve otra app. Enfocar la ventana movida por dirección.
4. **Bienestar** sin datos y **Acerca de** con CPU/GPU desconocidos.
5. **Ajustes → General y Tema** tardan más de 1,2 s en aparecer.
6. Probar a mano (con el dueño) lo que esta sesión no podía tocar: Wi-Fi, Bluetooth, avión, Tailscale, escala, botones de sesión.
