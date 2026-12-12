# Índice único de pendientes — 26-oct-2026

Sustituye a `PENDIENTES-INDICE-20261022.md`. Fecha de corte: 26-oct-2026, 01:40 (última entrada de `docs/proyecto/ESTADO-VIVO.md`).
Cada fila lleva su estado (`PENDIENTE`, `BLOQUEADO (dueño)` o `HECHO`), el primer paso y el fichero de origen.
Un `HECHO` aquí significa que un informe posterior lo da por resuelto. Si algo se reabre, se añade una fila nueva
en su área; no se edita este índice a mano en otro sitio.

Estado de la tablet al corte: kernel `v8c` (`-ouke8`, RCU lazy) en `boot_a`, flasheado el 24-oct (ledger #678);
Omarchy 4.0.6 y userland Qt 6.12 (`-Syu` hecho); shell y escritorio arriba; cámaras, audio y BT funcionando; Tailscale
todavía en `userspace-networking`.

## Lo que necesita al dueño

1. **Reinicio final único** (`docs/dudas/DUDAS-RAM.md`): hay que reiniciar una vez para cerrar la ronda de optimización y comprobar que
   la carga de cámaras, la funda y el arranque van bien. Hace falta estar delante por si hay que hacer el reset físico.
2. **Medidas sin cable**: desenchufar la tablet (con ≥30–40 % de batería) para medir s2idle, drenaje real, carga rápida y
   refresco en batería. Sin eso no hay tabla de W ni %/h por perfil.
3. **Prueba física del botón de encendido y de la funda** (`BOTON-ENCENDIDO-20261026.md`), tras el reinicio.
5. **Decisiones de producto**: sp-nativo o sp-web (las fuentes se contradicen, ver APP-06); modelo local y token de la IA
   de apuntes (Token Spy); si `notas-nueva` sustituye a `notas-nativas`; idioma de la sesión (`C.UTF-8` a `es_ES`); si se
   instala el plugin de Navidrome con la Biblioteca nueva.
6. **Publicación del repo**: cambiar la contraseña del usuario `USUARIO` del PC de build (R7); autorizar `gitleaks` y `git-filter-repo`
   (`sudo pacman`); decidir si se hace push de la copia limpia (`~/proyectos/otro-proyecto/omarchy-uke-publico`, commit `9a4e620`) y qué se
   hace con el historial privado, que todavía contiene secretos y binarios del fabricante.
7. **Autorizaciones de cambio**: `pacman` de libcamera 0.7.2; compilar y flashear `v8d` (si se quiere; no hay orden);
   `usb-psy-name` y `MaxPower` en el DT (requiere flash); `tailscale set --netfilter-mode=on` con reversión; hypridle más corto;
   subir mesa, kernel y firmware congelados (por fases y con backup); instalar en la tablet las apps nativas (Immich,
   sp-nativo, notas) con turno.
8. **Pruebas con el dedo y el oído del dueño**: altavoces en escalón 3 (sala en silencio); pellizco de 3 dedos y gestos con su
   mano; QR de Wi-Fi con la cámara; dictado con su voz; lápiz al pegarlo (reconexión automática, latencia, palma); crear un
   fichero en la tablet y verlo en la web de Nextcloud.
9. **Vibración**: decidir si se cierra sin medida física (la tablet no tiene motor de vibración según `ro.odm.mm.vibrator.motor_not_support=true`).

---

## Tablet y kernel

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| TK-01 | Kernel v7 (ledger #675) | HECHO | Superado por v8c, flasheado el 24-oct (ledger #678). v7 no se llegó a flashear | PENDIENTES-OPTIMIZACION-20261022 §1; ESTADO-VIVO 24-oct |
| TK-02 | Kernel v8d (NR_CPUS, PREEMPT_DYNAMIC, ZRAM_MULTI_COMP, LOG_BUF) | BLOQUEADO (dueño) | Compilar `-ouke9` en `kernel/pokes/` y gatear el repack; sin orden no se flashea | KERNEL-V8D-CANDIDATOS-20261025 |
| TK-03 | `fw_devlink.sync_state=timeout` (0,1–0,4 W) | HECHO | Descartado con medida: no ahorra (2,90 frente a 3,03 W) | RAM-OPTIM-LOGS-20261023 §20 (commit a944e0c) |
| TK-04 | `usb-psy-name` en dwc3 y `MaxPower` del gadget USB | BLOQUEADO (dueño) | Autorización y flash; puede retrasar el SSH por USB | PENDIENTES-BATERIA-20261022 §4 |
| TK-05 | Reinicio de verificación final único (`uke-boot-ok` y arranque en frío) | BLOQUEADO (dueño) | Reinicio con el dueño delante | DUDAS-RAM-20261023; PENDIENTES-OPTIMIZACION §1 |
| TK-06 | Comprobar que sshd arranca en frío tras el cambio de `uke-fix.service` | PENDIENTE | Anotar el resultado del próximo reinicio (TK-05) | PENDIENTES-OPTIMIZACION-20261022 (Hecho) |
| TK-07 | Congelados a propósito: mesa 26.2.5, kernel 7.2.11, linux-firmware | BLOQUEADO (dueño) | Subir por fases, con backup y quitando la entrada de `IgnorePkg` a conciencia | PENDIENTES-APPS-20261022 §4 |
| TK-08 | Caché de pacman (274 MB) | PENDIENTE | `paccache -rk1` tras el próximo `-Syu` (el de hoy no podó nada) | PENDIENTES-OPTIMIZACION-20261022 §4 |
| TK-09 | Arranque en frío de `uke-camaras` (27 s) y temporizador `uke-boot-ok` | PENDIENTE | Medir tiempos en el reinicio final (TK-05) | RAM-OPTIM-LOGS-20261023 (anotado en DUDAS-RAM) |
| TK-10 | `uke-boot-ok` marca el slot 90 s tras cada arranque sano | HECHO | Ya operativo (commit 5e79ffd) | PENDIENTES-INDICE-20261022 |
| TK-11 | Slots: hemorragia de reintentos sin `qbootctl` | HECHO | Resuelto por `uke-boot-ok` (TK-10) | PIPELINE-PANEL-20261014 §4 (superado) |
| TK-12 | Cuelgue de s2idle (causa 2), con consola ACM y `dmesg -w` durante una suspensión | BLOQUEADO (dueño) | Turno con el dueño; capturas dobles (ACM y `ssh … dmesg -w > fichero`) | BOTON-ENCENDIDO-20261026 §Pendiente |
| TK-13 | Watchdog muerto (R-42): un cuelgue exige reset físico | PENDIENTE | Evaluar el watchdog de v8c (no verificado); mientras, sin recuperación automática | PENDIENTES-BATERIA-20261022; docs/proyecto/AGENTS.md |
| TK-14 | Lápiz: comprobar que se conecta solo al pegarlo (tras el arreglo 211cac0) | BLOQUEADO (dueño) | Pegar el lápiz y mirar `uke-lapiz` | DUDAS-DUENO-20261022 §16 |
| TK-15 | Lápiz: latencia real, rechazo de palma y desplazamiento con dos dedos (pruebas hechas con eventos inyectados) | BLOQUEADO (dueño) | Prueba con el dedo y el lápiz del dueño | notas-nativas PENDIENTES §2 |
| TK-16 | Lápiz: arreglo de fondo del bucle BLE (no dormir sin leer la tubería de `busctl`; `WatchdogSec`) | PENDIENTE | Hilo dedicado o lectura continua en `uke_lapiz_ble.py`; añadir `WatchdogSec` a la unidad | docs/dudas/DUDAS.md (22-oct 03:50) |
| TK-17 | Bluetooth: `bt-agent` se reinicia 27 veces por minuto | PENDIENTE | Sesión BT: mirar el journal y el origen del reinicio | PENDIENTES-BATERIA-20261022 §4 |
| TK-18 | Copias de seguridad de particiones de Android (`vbmeta_system_a`, GPT, `modemst*`, `persist`); solo hay copia de userdata (20-oct) | PENDIENTE | Sin constancia de hecho: volcar a `/sdcard` con turno de Android, o a `~/backups/` | PENDIENTES-ANDROID-SISTEMA-20261017 §1 |
| TK-19 | Pendientes de periféricos en Android (táctil, lápiz, WiFi, BT, audio, batería) | HECHO | Superado: táctil, WiFi, BT, audio y cámara ya funcionan en Linux. Quedan rangos finos del lápiz (no bloquea) | PENDIENTES-ANDROID-PERIFERICOS-20261017 |
| TK-20 | Panel, luz y escritorio (L-series, 14-oct) | HECHO | Superado: escritorio en pie, luz KTZ8866 y kernel v6–v8c | PIPELINE-PANEL-20261014 |
| TK-21 | Puntos antiguos de REV-PENDIENTES-20261005 | HECHO | Superados por las rondas de 14-oct a 26-oct (ver §Notas de método) | REV-PENDIENTES-20261005 |

## Batería, energía y consumo

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| BAT-01 | s2idle sin cable: consumo y si el SoC llega a AOSD/CXSD | BLOQUEADO (dueño) | Desenchufar con >30 %, leer `suspensiones.csv` (`estado_pre=Discharging`); si no hay filas, `UKE_TURNO=1 … medir-s2idle.sh arm 1800` | BATERIA-SUSPENSION-20261022 §7.1; PENDIENTES-BATERIA §3.1 |
| BAT-02 | Qué impide el colapso de CX (aosd y cxsd a 0 con cable) | PENDIENTE | `qcom_stats` antes y después de una suspensión sin cable; revisar votos de interconnect | BATERIA-SUSPENSION §7.5; DUDAS-BATERIA §1 |
| BAT-03 | Tabla de W y %/h por perfil (pantalla, carga fija, DPMS off) | BLOQUEADO (dueño) | `uke-bateria-informe 7` con `estado=Discharging`; después la tanda sin cable | BATERIA-SUSPENSION §7.2 |
| BAT-04 | Drenaje con uso real y de larga duración (vídeo, navegador, perfiles) | BLOQUEADO (dueño) | `medir-linux-descarga.sh` (Tailscale, espera a ≥20 %) | PENDIENTES-BATERIA §3.2 |
| BAT-05 | Carga rápida completa en Linux (VBUS y tipo; el adaptador es PPS 33 W) | BLOQUEADO (dueño) | Batería <80 %, pared, sin cable al PC; `medir-linux-carga-rapida.sh 180` | PENDIENTES-BATERIA §3.3 |
| BAT-06 | `uke-refresco`: 60 Hz al desenchufar y 120 Hz al enchufar (probado solo con cargador) | BLOQUEADO (dueño) | Desenchufar y `hyprctl monitors -j` en <15 s | BATERIA-SUSPENSION §7.3; PENDIENTES-BATERIA §3.4 |
| BAT-07 | Funda: debounce de 400 ms (entra al reiniciar) y prueba cerrar/abrir (10/10) | BLOQUEADO (dueño) | Tras TK-05: `comprobar-reanudacion.sh` con el dueño delante | BOTON-ENCENDIDO-20261026; BATERIA-SUSPENSION §7.4 |
| BAT-08 | Botón de encendido: prueba física (arreglos 1–3 probados con suspensión real) | BLOQUEADO (dueño) | Seguir los pasos de `BOTON-ENCENDIDO-20261026.md` | BOTON-ENCENDIDO-20261026 |
| BAT-09 | Modo carga: `pureason` de un encendido normal con botón (`0x40001` frente a `0x40010`) | PENDIENTE | Anotar el `pureason` del próximo arranque con botón; si coincide con el de cargador, usar `forzar-escritorio` | PENDIENTES-BATERIA §3.5 |
| BAT-10 | Referencias de Android (descarga limpia y carga rápida) | BLOQUEADO (dueño) | Volver a Android, decisión del dueño; baja prioridad | PENDIENTES-BATERIA §3.6 |
| BAT-11 | hypridle más corto en Equilibrado y Rendimiento (ahorro ~0,3–0,8 W) | BLOQUEADO (dueño) | Decisión del dueño; Ahorro ya suspende a 5 min (22-oct) | OPTIM-USERSPACE-20261020 (en PENDIENTES-OPTIMIZACION §4) |
| BAT-12 | Interruptor «no suspender mientras carga» (propuesto el 23-oct) | BLOQUEADO (dueño) | Respuesta del dueño (no consta) | DUDAS-RAM-20261023 |
| BAT-13 | Energía v8c frente a v8b: no comparable, 0 filas desenchufadas | BLOQUEADO (dueño) | 1–2 h de uso sin cable; `energia-kernels.sh` | ESTADO-VIVO 25-oct |
| BAT-14 | `uke-bateria-informe` revienta con bytes NUL en CSV de apagados sucios | PENDIENTE | Aplicar el arreglo de una línea propuesto (sin aplicar) | ESTADO-VIVO 25-oct 22:55 |
| BAT-15 | Medir RAM y apertura de apps con zram y swap llena (Steam, Firefox) | PENDIENTE | Con turno de pantalla | RAM-OPTIM-LOGS-20261023 §5 |
| BAT-16 | `qcom_stats` (módulo propio) | HECHO | Arreglado sin flash el 22-oct 23:10 | DUDAS-BATERIA-20261022 §1 |
| BAT-17 | Ahorro suspende a 5 min | HECHO | Aplicado el 22-oct | DUDAS-BATERIA-20261022 §2 |
| BAT-18 | Journald de 702 MB a 150 MB y coredump recalibrado | HECHO | Aplicado el 20–22 oct | PENDIENTES-OPTIMIZACION §Hecho |
| BAT-19 | Medición de consumo de RAM y CPU con registros de 25-oct (fugas, bateria-log) | PENDIENTE | `deploy.sh informe` de fugas; revisar en 1–2 semanas | ESTADO-VIVO 25-oct 19:30 |

## Audio

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| AUD-01 | Coste de batería de la variante de micro «siempre abierto» | HECHO | Revertida a la base por petición del dueño (22-oct 23:00); medir solo si se vuelve a abrir | DUDAS-BATERIA-20261022 §3; PENDIENTES-AUDIO §1 |
| AUD-02 | Micro con pantalla apagada y tras suspensión (BOB asumido encendido) | PENDIENTE | Capturar 2 s con la pantalla apagada y tras `systemctl suspend` | PENDIENTES-AUDIO §2 |
| AUD-03 | Persistencia de la variante del micro tras reinicio y `-Syu` | HECHO | Superado: la variante se revirtió | PENDIENTES-AUDIO §3 |
| AUD-04 | Pruebas A3 (orden amp/BCLK), A4, A5 (nodo crudo `uke-alsa-sink`) y B2 (protección térmica) | PENDIENTE | Pruebas en `deploy/audio/` con turno de audio | PENDIENTES-AUDIO §4 |
| AUD-05 | Mapa físico de los micros (`mic/auto/`) y calibración acústica | BLOQUEADO (dueño) | Orden del dueño; luego calibración con el móvil a distancia fija | PENDIENTES-AUDIO §5 |
| AUD-06 | Causa raíz del chasquido al abrir el micro | PENDIENTE | Sin causa conocida; mitigado con la base de 5 s | PENDIENTES-AUDIO §6; DUDAS-BATERIA §3 |
| AUD-07 | Altavoces: escalón 3 (amps 243) con prueba L/R en sala en silencio | BLOQUEADO (dueño) | Autorizado el 23-oct: dueño presente, `pw-play lr-1k-m18.wav`, vigía y doble captura; persistir si se elige | ALTAVOCES-VOLUMEN-20261023 §3 |
| AUD-08 | Escalón 4 de `uke-nivel.sh` (requiere `--yes`) | BLOQUEADO (dueño) | Pausado por petición del dueño | PENDIENTES-AUDIO §Decisiones |
| AUD-09 | Warn `gpiod_set_value` en `wcd939x_probe`; SoundWire TX en `Alert` | PENDIENTE | Menor: parche opcional `gpiod_cansleep` | PENDIENTES-AUDIO §6 |
| AUD-10 | Dictado por voz (🎙 Voz): prueba con la voz del dueño | BLOQUEADO (dueño) | Abrir un campo de texto, tocar «🎙 Voz», hablar, «■ Parar» | DUDAS-RESTO-APPS §6 |
| AUD-11 | Clic sonoro del teclado | HECHO | Decidido: apagado por defecto (botón 🔇/🔊) | DUDAS-ESCRITORIO §1 |

## Cámaras

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| CAM-01 | Carga al arranque de los módulos de cámara (`uke-camaras.service`) | PENDIENTE | Comprobarla en el reinicio final (TK-05); el arreglo a 60 s no se ha visto en un arranque | PENDIENTES-CAMARAS-20261022 §Estado |
| CAM-02 | Grabar vídeo: Megapixels 1.8.3 no graba | PENDIENTE | Probar Megapixels 2.x (libmegapixels/libdng) o GStreamer `v4l2src` | PENDIENTES-CAMARAS §2 |
| CAM-03 | libcamera 0.7.2 (`pacman -S --needed libcamera …`) y prueba con `cam`/softISP | BLOQUEADO (dueño) | Autorización del dueño (DUDAS-CAMARAS §2) | DUDAS-CAMARAS-20261022 §2; PENDIENTES-CAMARAS §1 |
| CAM-04 | Calibración de CCM, LSC y AWB; persistencia de módulos | PENDIENTE | Tras CAM-03 | CAMARAS-MEGAPIXELS-20261022 («lo que queda») |
| CAM-05 | Histéresis del VCM en el barrido fino del AF; abortos de Megapixels con uinput | PENDIENTE | Hipótesis sin verificar; menor | PENDIENTES-CAMARAS §4 |
| CAM-06 | Coste en batería del ISP siempre encendido | PENDIENTE | Medir en la tanda sin cable (BAT-03) | PENDIENTES-CAMARAS §4 |
| CAM-07 | Vibración: confirmar con medida física o cerrar (sin motor) | BLOQUEADO (dueño) | Decisión del dueño | CAMARA-VIBRACION-20261018; PENDIENTES-CAMARAS §6 |
| CAM-08 | Megapixels 1.8.3 compilado en la tablet (`/usr/local`) con ambas cámaras | HECHO | Trasera OV13B10 y frontal OV08D10, preview y foto; autofoco de la trasera; AE/AWB por software | CAMARAS-MEGAPIXELS-20261022; DUDAS-CAMARAS §4 |
| CAM-09 | Revelado propio `uke-dng2jpg` y frame RAW validado (ciclos 16–22) | HECHO | Ninguna | CAMARAS-C5-CICLO16…21-22 |

## Apps

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| APP-01 | Immich instalado en la tablet (0.2.0) | HECHO | Ninguna (config en `~omarchy/.config/immich-nativo/` con proxy) | PENDIENTES-APPS §2; immich-nativo PENDIENTES §6 |
| APP-02 | Immich: escrituras contra el servidor real (14/14) | HECHO | Ninguna | immich-nativo PENDIENTES §1 |
| APP-03 | Immich: API key con permisos acotados (la actual es `all`/admin) y repetir `check --json` | BLOQUEADO (dueño) | El dueño crea la key en el servidor | immich-nativo PENDIENTES §1 |
| APP-04 | Immich: comparación lado a lado con la oficial (login en la web o en el móvil) | BLOQUEADO (dueño) | Iniciar sesión una vez en BrowserOS neo o instalar la app en el móvil | DUDAS-DUENO-20261022 §17; IMMICH-SP-PARIDAD §Pendiente |
| APP-05 | Immich: Wayland real y dedo (pinch, autoscroll, arrastre), RSS en la tablet | PENDIENTE | Turno de pantalla; medir RSS en la tablet (el tope de 150 MB solo vale offscreen) | immich-nativo PENDIENTES §2 |
| APP-06 | sp-nativo o sp-web: las fuentes se contradicen (PENDIENTES-APPS dice «elegido sp-nativo»; PENDIENTES-SP-NATIVO dice «decisión abierta») | BLOQUEADO (dueño) | Confirmar la elección; números en PENDIENTES-SP-NATIVO | PENDIENTES-APPS §2; PENDIENTES-SP-NATIVO |
| APP-07 | sp-nativo: fetch real de solo lectura contra Nextcloud (`sp-nativo setup`) | BLOQUEADO (dueño) | El dueño teclea la credencial | PENDIENTES-SP-NATIVO §1 |
| APP-08 | sp-nativo: escritura real en Nextcloud (activar la escritura; casos sin verificar) | BLOQUEADO (dueño) | Aprobación del dueño; después casos de 412, subtareas y SP 19.2 | PENDIENTES-SP-NATIVO §2; DUDAS-DUENO §12 |
| APP-09 | Super Productivity del PC: ¿sincroniza hoy con Nextcloud? (`sync-data.json` antiguo) | BLOQUEADO (dueño) | Respuesta del dueño | DUDAS-DUENO §10 |
| APP-11 | sp-nativo: UI (círculo gris offscreen, vista Hoy sin datos, ids huérfanos tras `deleteTask`, dedo sin probar) | PENDIENTE | Pruebas táctiles con turno de pantalla | PENDIENTES-SP-NATIVO §3 |
| APP-12 | Medir el Electron oficial de SP (aislar perfil) | PENDIENTE | `XDG_*` dentro del sandbox; nunca `--user-data-dir` | PENDIENTES-SP-NATIVO §4 |
| APP-13 | PKGBUILD aarch64 y despliegue de sp-nativo en la tablet | BLOQUEADO (dueño) | El dueño autoriza el despliegue | PENDIENTES-SP-NATIVO §5 |
| APP-14 | IA de apuntes (Token Spy): URL, modelo con visión, token y si la imagen puede salir a un modelo remoto | BLOQUEADO (dueño) | Elegir modelo local en `https://SERVIDOR-01…:18012/v1`; crear `~/.config/notas/ia.toml` (600) | notas-nativas PENDIENTES §1; docs/dudas/DUDAS.md (22-oct) |
| APP-15 | `notas-ia correct` de punta a punta con un cuaderno real | PENDIENTE | Cuaderno real en la tablet (depende de APP-14) | notas-nativas PENDIENTES §4 |
| APP-16 | `notas-sync` 0.3.3 empaquetado (el cambio de caché está instalado a mano en `/usr/lib/notas/`) | PENDIENTE | `makepkg -fd` y `pacman -U` con turno | notas-nativas PENDIENTES (23-oct) |
| APP-17 | Rúbricas por asignatura y estructura `~/Notas/<asignatura>/` | BLOQUEADO (dueño) | El dueño crea sus asignaturas | notas-nativas PENDIENTES §5 |
| APP-18 | Lanzador «Xournal++» en inglés; ventana translúcida por la regla de opacidad | PENDIENTE | Menor: usar «Apuntes» o regla opaca | notas-nativas PENDIENTES §4b |
| APP-19 | `notas-nueva` (uke-notes): bugs críticos C1 (edición sin guardar pisa la descarga) y C2 (hilo de sync sin conexión propia) | PENDIENTE | Arreglos 1 y 2 de la lista de REVISION-2026-10-24 con tests de dos dispositivos | notas-nueva REVISION-2026-10-24 §2 y §5 |
| APP-20 | `notas-nueva`: resto de la revisión (A1–A9, M1–M13 y el listado de tests que faltan) | PENDIENTE | Por orden de la sección 5 de la revisión | notas-nueva REVISION-2026-10-24 |
| APP-21 | `notas-nueva`: decidir si sustituye a `notas-nativas` | BLOQUEADO (dueño) | Hoy no; `notas-nativas` sigue en producción | notas-nueva REVISION-2026-10-24 §4 |
| APP-22 | `notas-nueva` nunca probada en aarch64 ni en la tablet | PENDIENTE | Toolchain aarch64 o SSH; después build y PKGBUILD | notas-nueva REVISION-2026-10-24 §5.12 |
| APP-23 | Navidrome 0.3: el dueño prueba la Biblioteca nueva con el dedo | BLOQUEADO (dueño) | Probar Álbumes, Artistas, Recientes y Descargas | NAVIDROME-PLUGIN-20261026 §7 |
| APP-24 | Navidrome 0.3: Editar y el menú ⋮ sin probar; listas de reproducción no pedidas | PENDIENTE | Probar con toques; no añadir listas sin petición | NAVIDROME-PLUGIN-20261026 §7 |
| APP-25 | Navidrome: el plugin consume ~2,4 % de CPU en quickshell mientras suena (MPRIS) | PENDIENTE | Identificar el consumidor MPRIS de la shell | ESTADO-VIVO 26-oct 01:30 |
| APP-26 | Navidrome: volver a medir CPU sin swap llena | PENDIENTE | Medir con el sistema sin presión de swap | NAVIDROME-PLUGIN-20261026 §7 |
| APP-27 | Navidrome: el parche de Omarchy hay que reaplicarlo tras actualizar Omarchy | PENDIENTE | `deploy/resto-apps/deploy.sh navidrome` tras cada update | DUDAS-RESTO-APPS §2 |
| APP-28 | Bitwarden: extensión de Firefox para passkeys (instalación, permisos y login autoalojado en PC-PORTATIL:8088) | BLOQUEADO (dueño) | Visto bueno del dueño; el toque de «Añadir» y los permisos los da el dueño | BITWARDEN-PASSKEYS-20261025 §Qué hace falta |
| APP-29 | Bitwarden: prueba de passkey con webauthn.io (diálogo de Bitwarden en lugar del de Firefox) | PENDIENTE | Después de APP-28 | BITWARDEN-PASSKEYS-20261025 §4 |
| APP-30 | Bitwarden: bóveda sin configurar en la tablet | BLOQUEADO (dueño) | El dueño da de alta la bóveda (correo, servidor y contraseña maestra) | DUDAS-PLUGINS (abiertas, punto 3) |
| APP-31 | Bitwarden: selector de contraseñas arreglado (teclado en pantalla y sugerencias por URL) | HECHO | Ninguna | BITWARDEN-FIX-20261023 |
| APP-37 | Webapps de Omarchy, Strawberry, Kavita sin Authelia, Navidrome y Matrix por proxy | HECHO | Resueltos (ver DUDAS-RESTO-APPS) | DUDAS-RESTO-APPS §1–§3 |
| APP-38 | 14 migraciones de Omarchy marcadas como hechas sin ejecutar; `omarchy-migrate --pending` vacío | HECHO | Ninguna; revisar las migraciones de versiones futuras | PENDIENTES-APPS §1 |
| APP-39 | Lanzadores duplicados (Xournal++ y Apuntes, Nuevo apunte y Text Editor) y `bw-unlock-gui.sh` suelto | PENDIENTE | Menor: limpiar `~omarchy/.local/share/applications/` | AUDITORIA-TACTIL-20261024 (propuestas) |
| APP-41 | Immich y SP: paridad restante (cabeceras, orden de álbumes, OCR, ajustes, socios, etc.) | PENDIENTE | Checklist de `PARIDAD.md` de cada app | immich-nativo PENDIENTES §3; IMMICH-SP-PARIDAD |
| APP-42 | Super Productivity: verificar HDL/HXD contra la oficial | PENDIENTE | Comparar con SP 19.1.0 | IMMICH-SP-PARIDAD §Pendiente |

## Escritorio, OSK y plugins

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| ESC-01 | `uke-touchd-pen.py` (root): 6–15 % de un núcleo en reposo | PENDIENTE | Abrir la sesión de revisión del demonio (propuesta aceptada por el dueño el 23-oct) | DUDAS-ESCRITORIO §8; BATERIA-SUSPENSION |
| ESC-02 | `uke-touchd` adaptativo (sondeo por IRQ) y prueba de latencia del primer toque | PENDIENTE | Medir latencia; revertir si se nota | DUDAS-RAM-20261023; PENDIENTES-OPTIMIZACION §4 |
| ESC-03 | Gestos de 3 dedos y pellizco con la mano real (umbral 0,64 frente a 0,65) | BLOQUEADO (dueño) | Prueba del dueño | ESCRITORIO-TACTIL-20261022 §No verificado |
| ESC-04 | Escritura con el dedo (comodidad del 40 %) | BLOQUEADO (dueño) | Prueba del dueño | ESCRITORIO-TACTIL-20261022 §No verificado |
| ESC-05 | Primer toque tras reiniciar la shell no abre nada | BLOQUEADO (dueño) | ¿Pasa con el dedo? | DUDAS-PLUGINS §4 |
| ESC-06 | La shell se ha caído (22:21 y 01:13 del 24-oct); marcos sin símbolos y fuente del `OmarchyLoadPatch` sin localizar | PENDIENTE | Reproducción controlada (reinicios en bucle) con turno de pantalla | DUDAS-PLUGINS §5; QUICKSHELL-CRASH-REINICIO-20261024 |
| ESC-07 | Diálogo de cuelgue del 24-oct 01:13 sin cerrar | PENDIENTE | Cerrarlo con turno de pantalla | QUICKSHELL-CRASH-REINICIO-20261024 |
| ESC-08 | QR de Wi-Fi con la cámara: probar con un QR de verdad | BLOQUEADO (dueño) | Wi-Fi de la barra → «Add by QR» → Cámara | DUDAS-PLUGINS §1 |
| ESC-09 | OmaScale (Tailscale): ocultar su ON/OFF (cortaría el acceso remoto) | BLOQUEADO (dueño) | Decisión del dueño | DUDAS-PLUGINS §2 |
| ESC-10 | Selector de fondos: qué fallaba (no abría, no cambiaba o volvía) | BLOQUEADO (dueño) | Respuesta del dueño | DUDAS-PLUGINS (guía de ajustes) |
| ESC-11 | Botón «Reset» de la barra (quitar o dejar) | BLOQUEADO (dueño) | Decisión del dueño | DUDAS-PLUGINS (guía de ajustes) |
| ESC-12 | Píldoras de 40 px con barra a 48: ¿cómodas con el dedo? | BLOQUEADO (dueño) | Respuesta del dueño | DUDAS-PLUGINS §6 |
| ESC-13 | Idioma de la sesión gráfica (`C.UTF-8` a `es_ES.UTF-8`) | BLOQUEADO (dueño) | Decisión; puede cambiar la salida que leen los scripts | DUDAS-DUENO §13; AUDITORIA-TACTIL §Propuestas |
| ESC-14 | Consumidor MPRIS de la shell (~2,4 %) | PENDIENTE | Ver APP-25 | ESTADO-VIVO 26-oct 01:30 |
| ESC-15 | Gastos de quickshell (~325 MB PSS en meseta; uke-notes sube a ~890 MB) | PENDIENTE | Vigilar con `uke-fugas` (RAM-OPTIM §19) | ESTADO-VIVO 25-oct 22:55 |
| ESC-16 | Llavero de GNOME: una vez por arranque; relanzar si el daemon muere | PENDIENTE | Vigilar; `uke-gnome-keyring.service` | ESTADO-VIVO 24-oct 01:30 |
| ESC-17 | Llavero: contraseña del llavero «Default» (dejar sin contraseña) | HECHO | Decidido por el dueño el 22-oct: se deja como está | DUDAS-RESTO-APPS §5 |
| ESC-18 | Plugin Navidrome y `uke-touchd`: CPU del reposo | HECHO | Medido: shell de 484 a 298 MB y CPU en reposo 0,9 % (25-oct) | ESTADO-VIVO 25-oct 19:30 |
| ESC-19 | Reloj de la barra en HH:mm | HECHO | Aplicado el 25-oct | ESTADO-VIVO 25-oct 19:30 |
| ESC-20 | Autocorrección, swipe, teclado acoplado, una app por escritorio, doble espacio, borde para atrás, OSK con zona reservable | HECHO | Respuestas del dueño del 23–24 oct aplicadas | DUDAS-ESCRITORIO (respuestas) |
| ESC-21 | Retirar hyprmoncfg y omafind; omaplug sin cambios | HECHO | Aplicado el 23-oct | DUDAS-ESCRITORIO §6–§7 |
| ESC-22 | Bitwarden: selector de contraseñas en el OSK | HECHO | Ver APP-31 | BITWARDEN-FIX-20261023 |
| ESC-23 | Auditoría táctil de la barra y 15 apps | HECHO | Llavero arreglado; Files con un toque | AUDITORIA-TACTIL-20261024 |
| ESC-24 | Ahorro de RAM: shell de 484 a 298 MB; swap zram 4 GiB; earlyoom | HECHO | Validado con la compilación de uke-notes (0 kills) | ESTADO-VIVO 25-oct |

## Red y Nextcloud

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| RED-01 | Sincronización de `Carpeta-sync/` completa | HECHO | Según indicación del dueño (cierre del 26-oct). Confirmar en el próximo ciclo que las pasadas duran segundos (RED-02) | NEXTCLOUD-CLIENTES-20261025; ESTADO-VIVO 24-oct |
| RED-02 | Nextcloud: confirmar que la puesta al día (1 079 ficheros, 2,6 GB) termina y las pasadas siguientes duran segundos | PENDIENTE | Mirar el journal de `uke-nextcloud-sync` | ESTADO-VIVO 26-oct 01:15 |
| RED-03 | Nextcloud: crear un fichero en la tablet y verlo en la web | BLOQUEADO (dueño) | El dueño hace la prueba | ESTADO-VIVO 26-oct 01:15 |
| RED-04 | Nextcloud: avisos de conflicto (valorar una notificación desde `uke-nextcloud-sync`) | PENDIENTE | Solo si el dueño echa de menos los avisos | ESTADO-VIVO 26-oct 01:15 |
| RED-05 | Nextcloud sin ventana: cliente gráfico fuera del autoarranque y de D-Bus | HECHO | Aplicado el 26-oct (`nextcloudcmd` cada 3 min) | NEXTCLOUD-CLIENTES-20261025 |
| RED-06 | Tailscale: pasar de `userspace-networking` a TUN (`nf_tables` ya está en el kernel v8c como módulo y se carga al arrancar) | PENDIENTE | Con turno: `tailscale set --netfilter-mode=on` con reversión automática (`deploy/tailscale/README.md`), probando antes `nft`/`iptables-nft` | PENDIENTES-OPTIMIZACION §1.4; PENDIENTES-APPS §3 |
| RED-07 | Acceso de las apps a PC-PORTATIL y SERVIDOR-01 por el proxy `127.0.0.1:1055` | HECHO | Vigente (Navidrome, Immich, notas, Kavita) | PENDIENTES-APPS §3; DUDAS-RESTO-APPS |
| RED-08 | Kavita detrás de Authelia: exposición sin Authelia en la tailnet | HECHO | Resuelto por Caddy en `:9455` y `tailscale serve` | DUDAS-RESTO-APPS §3 |
| RED-09 | WiFi: caída del 21-oct (NetworkManager recibió un SIGTERM externo) | PENDIENTE | Revisar `Restart=` de `uke-wifi-nm.service` e identificar el emisor del SIGTERM | WIFI-CAIDO-20261021-ANALISIS-20261022 §3 |
| RED-10 | WiFi: sin perfil de reserva (la tablet quedó sin WiFi tras un reinicio el 24-oct) | PENDIENTE | Copiar un perfil de reserva de `RED-EJEMPLO-3` a la tablet | ESTADO-VIVO 24-oct 01:30 |
| RED-11 | Bloqueo de D-Bus del 22-oct (dbus-broker sin cuota; logind y NM sin bus) | HECHO | Resuelto con reinicio (11:37); el arreglo de fondo del lápiz está en TK-16 | docs/dudas/DUDAS.md (22-oct 03:50) |
| RED-12 | Token Spy por proxy desde la tablet | BLOQUEADO (dueño) | Ver APP-14 | notas-nativas PENDIENTES §1 |
| RED-13 | Clientes de Nextcloud: decidir si se queda `nextcloudcmd` o se elige otro cliente | HECHO | `nextcloudcmd` con timer (26-oct) | NEXTCLOUD-CLIENTES-20261025 |
| RED-14 | Clave de host SSH y acceso por clave de la tablet (rotación R1–R4) | HECHO | Ejecutada el 22-oct 22:35–22:50; ver SEC-01 | PUBLICAR-AUDITORIA-20261022 §8 |

## Seguridad y publicación del repo

| # | Pendiente | Estado | Primer paso | Origen |
|---|---|---|---|---|
| SEC-01 | Rotación de credenciales de la tablet: root, claves de host, clave de cliente y `alarm` bloqueada (R1–R4) | HECHO | Ejecutada el 22-oct; la contraseña nueva vive en `~/.config/omarchy-uke/` (600) | PUBLICAR-AUDITORIA-20261022 §8 |
| SEC-02 | R7: cambiar la contraseña del usuario `USUARIO` del PC de build (era la del `sshpass`) | BLOQUEADO (dueño) | `passwd` en el PC y entrar solo por clave | PUBLICAR-AUDITORIA-20261022 §8 |
| SEC-03 | Copia pública limpia (`~/proyectos/otro-proyecto/omarchy-uke-publico`, commit `9a4e620`, squash, GPL-2.0) | HECHO | Preparada el 22-oct; sin push | PUBLICAR-AUDITORIA-20261022 §7 |
| SEC-04 | `gitleaks` y `git-filter-repo` en el PC; pasar gitleaks sobre la copia limpia | BLOQUEADO (dueño) | Autorizar `sudo pacman -S gitleaks git-filter-repo` | PUBLICAR-AUDITORIA-20261022 §6 |
| SEC-05 | Push de la copia pública a GitHub (`popisec/omarchy-xiaomi-pad7-uke`) | BLOQUEADO (dueño) | Decisión de publicar, después de SEC-04 | PUBLICAR-AUDITORIA-20261022 §7 |
| SEC-06 | Historial del repo privado: S1–S4 siguen en el historial (contraseña de root, shadow, tarball con claves de host, imagen de rootfs); el repo privado no se publica tal cual | BLOQUEADO (dueño) | Decidir entre publicar solo la copia limpia (opción A) o reescribir el historial | PUBLICAR-AUDITORIA-20261022 §1 y §7 |
| SEC-07 | Binarios del fabricante aún versionados en HEAD (firmware, `fs19xx.fsm`, `libfsalgocal`, XML OEM) | BLOQUEADO (dueño) | Sacarlos de git a `~/backups/` (citados por sha256); decisión del dueño | AUDIO-PENDIENTES §Decisiones; docs/proyecto/AGENTS.md |
| SEC-08 | Limpieza de R4: logs de dmesg duplicados, MAC y serie en logs, bullets obsoletos de `docs/proyecto/ESTADO-VIVO.md` | PENDIENTE | Con la copia limpia; no en el repo privado | PENDIENTES-AUDIO §7; PUBLICAR-AUDITORIA §5 |
| SEC-09 | `.gitignore` endurecido y `build/` de los binarios fuera de git | HECHO | Aplicado el 20–21 oct | docs/proyecto/AGENTS.md; PUBLICAR-AUDITORIA |
| SEC-10 | Respaldo de `rootfs` de 2,2 GB (`~/backups/uke-rootfs-20261020.tar.zst`) y copias de rotación | BLOQUEADO (dueño) | Borrable cuando el dueño quiera | PENDIENTES-OPTIMIZACION §Hecho; PUBLICAR-AUDITORIA §8 |
| SEC-11 | `sshd` acepta contraseñas (la cuenta `alarm` ya está bloqueada) | PENDIENTE | Decidir si se desactiva `PasswordAuthentication` tras comprobar el acceso por clave | PUBLICAR-AUDITORIA-20261022 §8 |
| SEC-12 | Documentación: README público y README-PROYECTO, `.gitignore` de la copia pública | HECHO | Hecho en la copia pública | PUBLICAR-AUDITORIA-20261022 §7 |
| SEC-13 | Informes A–G: aviso de histórico al principio | HECHO | Añadido el 26-oct (este índice) | docs/proyecto/AGENTS.md; esta sesión |
| SEC-14 | Arreglos pendientes de `G §6` (12, 13, 15–17) | PENDIENTE | Aplicar y marcarlos en `G §6` | docs/proyecto/AGENTS.md (protocolo de notas, punto 4) |
| SEC-15 | Informe H (backup y restauración) e informe I (lápiz) sin escribir | PENDIENTE | H: política y `backup-par-bueno.sh`; I: cadena NT36532 a app | G-auditoria-documental §6; PIPELINE-PANEL §5 |
| SEC-16 | Reglas de pacman de la tablet: `IgnorePkg` y `pacman -Su --print` vacíos | HECHO | Aplicado el 22-oct; el hook de usuario sigue sin instalar | PENDIENTES-APPS §1; ESTABILIDAD-REGLAS §6 |
| SEC-17 | Hook de usuario de pacman (`pre-refresh-pacman.d`) sin probar | PENDIENTE | Comprobar permisos y que el hook funciona | ESTABILIDAD-REGLAS-20261022 §6 |
| SEC-18 | Fabricante: `docs/dudas/DUDAS.md`, `docs/notas/NOTAS-OMARCHY.md` y el despliegue Tailscale citan el tailnet y la IP (S5) | BLOQUEADO (dueño) | Sustituir en la copia pública; en el repo privado es decisión del dueño | PUBLICAR-AUDITORIA §1 (S5) |

---

## Notas de método

- **Fuentes leídas**: los `PENDIENTES-*` de `docs/informes/` (AUDIO, APPS, SP-NATIVO, BATERIA, OPTIMIZACION, CAMARAS, INDICE-20261022, ANDROID-PERIFERICOS, ANDROID-SISTEMA); los `DUDAS-*` de la raíz (BATERIA, CAMARAS, DUDAS-DUENO-20261022, ESCRITORIO, PLUGINS, RAM, DUDAS); `DUDAS-RESTO-APPS` de `revision/`; `PIPELINE-PANEL-20261014/PENDIENTES-20261014.md`; `FEDORA-PENDIENTES-20261017.md`; `immich-nativo/PENDIENTES.md`, `notas-nativas/PENDIENTES.md` y `notas-nueva/REVISION-2026-10-24.md`; los informes de 22–26 oct con sección «Pendiente» o «Para el dueño»; y `docs/proyecto/ESTADO-VIVO.md` (entradas del 24–26 oct).
- **No incluidos como pendientes activos**: `REV-PENDIENTES-20261005.md` (no encaja con el patrón `PENDIENTES-*`; es de 5-oct y sus puntos están superados por la ronda de 22–26 oct, salvo lo recogido aquí) y `FEDORA-PENDIENTES-20261017.md` (trabajo de un proyecto ajeno; sus donaciones son opcionales).
- **Superados sin fila propia**: las rondas de cámaras ciclo 1–15 (sustituidas por los ciclos 16–22), los PLAN-SIGUIENTE v1–v4 y los informes del panel (L-series) de septiembre y octubre.
- **Discrepancia abierta**: APP-06 (sp-nativo). Hay que confirmar con el dueño antes de tocar nada.
- **Pendientes del mismo tipo en varias fuentes** (p. ej. batería y optimización comparten s2idle y medidas sin cable): aparecen una sola vez, en el área principal, y el resto remite a esa fila.
- **Lo que queda fuera del corte**: lo que pasó después del 26-oct 01:40 (ESTADO-VIVO) no se ha verificado.

## Recuento de abiertos por área

Abiertos = `PENDIENTE` + `BLOQUEADO (dueño)`. Recuento hecho sobre las tablas de este fichero (117 abiertos de 158 filas).

| Área | Abiertos | Bloqueados por el dueño | Pendientes | Hechos |
|---|---|---|---|---|
| Tablet y kernel | 14 | 7 | 7 | 7 |
| Batería, energía y consumo | 16 | 11 | 5 | 3 |
| Audio | 8 | 4 | 4 | 3 |
| Cámaras | 7 | 2 | 5 | 2 |
| Apps | 37 | 20 | 17 | 5 |
| Escritorio, OSK y plugins | 16 | 9 | 7 | 8 |
| Red y Nextcloud | 7 | 2 | 5 | 7 |
| Seguridad y publicación del repo | 12 | 7 | 5 | 6 |
| **Total** | **117** | **62** | **55** | **41** |

Filas por área: TK 21, BAT 19, AUD 11, CAM 9, APP 42, ESC 24, RED 14, SEC 18 (158 en total). Recuento hecho con un script sobre las tablas.
