# S4 — Catálogo de pruebas ejecutables por componente (uke, Omarchy 4.6.0, 5-dic-2026)

Fuente: lectura (sin tocar la tablet) de `docs/planes/PRUEBAS-20261205.md`, `docs/proyecto/AGENTS.md`, `docs/proyecto/ESTADO-VIVO.md`,
`docs/notas/NOTAS-2026-12.md` y los `deploy/*/{README.md,deploy.sh,root/…}` del repo `omarchy-uke`.
Ninguna prueba de esta lista se ha ejecutado: es el plan.

## Convenciones

```bash
cd ~/proyectos/otro-proyecto/omarchy-uke
S="ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke"
# como el usuario de la sesión (uid 1001), regla 3 (setpriv, nunca runuser en bucle):
U='u(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy USER=USUARIO-uke XDG_RUNTIME_DIR=/run/user/1001 WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr|head -1) OMARCHY_PATH=/usr/share/omarchy LANG=C.UTF-8 PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin "$@"; };'
#   ejemplo:  $S "$U u hyprctl configerrors"
T="deploy/turno/uke-turno"   # OJO (I3): su clave por defecto es la ruta vieja; usar siempre UKE_KEY=$PWD/build/rootfs/uke-arch-root
#   UKE_KEY=$PWD/build/rootfs/uke-arch-root $T pedir --recurso pantalla|sistema S4 "<qué>"  ...  $T soltar --recurso … S4
```

Columnas: **Turno** L = solo lectura (sin turno) · P = `pantalla` · Sis = `sistema` · P+Sis = los dos.
**Riesgo**: no / bajo / ALTO (reinicio, suspensión, apagado, desenchufar, flasheo, pacman).
**Dueño**: qué necesita de él (mirar, dedo, lápiz real, desenchufar, contraseña…). **Auto** = automatizable sin el dueño.

Avisos generales que salen de la lectura:
- **Hosts por defecto distintos en los deploy.sh.** Van por Tailscale (`root@uke`) `bateria`, `registro`, `termico`, `limites`,
  `touch-mode`, `plugins-tablet`, `serpbar-tablet`, `resto-apps`, `llavero`, `nextcloud-*`, `escritorio-tactil`, `uke-omarchy`.
  Van por USB (`192.168.42.129`) si no se cambia: `arranque` (`--host uke`), `omarchy` (`UKE_HOST=uke`), `carga`
  (`UKE_HOST=root@uke`), `autorotacion`/`tablet-t2-rotacion` (`UKE_HOST=root@uke`), `wifi-qr`/`wifi-omarchy`/`tapa`/`bt`
  (`UKE_HOST=uke` o `--host uke`), `tablet-t3-osk`/`tablet-t5` (`--host uke`), y `brillo-dual` (USB **fijo en el código**).
- **Pruebas viejas que darán FALLA falsos tras greetd:** `deploy/omarchy/deploy.sh verify` (`remote/verify.sh` aún exige
  `sddm enabled` y `/etc/sddm.conf.d/20-uke-autologin.conf`); `deploy/arranque/deploy.sh verify` mira `wpa_cli … wpa_state=COMPLETED`
  y `uke-wifi.service enabled`, que pueden no valer si el Wi-Fi lo lleva NetworkManager (`deploy/wifi-omarchy`). Leer esos FALLA con eso en mente.
- **Capturas de pantalla:** `deploy/turno/README.md` dice que no necesitan turno; AGENTS regla 1 las pone en `pantalla`. Pedir `pantalla` por si acaso.
- **Reinicios:** nunca de noche (nadie puede hacer el reset físico, `turno/README.md`); `sync` antes; un lector de `/dev/ttyACM0` abierto durante el arranque.
- Clics sintéticos (regla 9): antes de cada toque `hyprctl activewindow -j` debe ser la app; nunca la esquina de Logout (regla 4).

---

## A. Arranque, login y apagado (greetd)

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| A0 (nuevo) | PC: `deploy/arranque/deploy.sh check` (manifiesto + `test-bootguard.sh`) y `bash deploy/carga/tests/offline-test.sh` | `check` sin errores; offline-test rc 0 | — (PC) | no | no | sí |
| A0b (nuevo) | `deploy/arranque/deploy.sh verify --host uke` y `deploy/arranque/deploy.sh status --host uke` | `RESULTADO: N pasan, 0 fallan` (ojo FALLA falsos de wpa_cli/uke-wifi, ver avisos); `uke-bootguard status` → `desktop fallos=0`, sin `*.pending` tras 200 s | L | no | no | sí |
| A1 | Turno Sis; `$S 'sync; systemctl reboot'`; consola ACM leída; a los ~3 min A0b + `$S 'journalctl -b -o short-monotonic \| grep -E "arrancando greetd\|Started Greeter daemon\|session opened for user USUARIO-uke"; loginctl list-sessions; pgrep -a Hyprland; pgrep -a quickshell; systemctl is-active sddm'` + a los 90 s `$S 'qbootctl \| grep -A3 "SLOT _a"'` | greetd ~26 s, sesión de `USUARIO-uke` en seat0/tty1, Hyprland y quickshell vivos, `sddm` inactive, slot `_a` `Successful 1` (`uke-boot-ok`) | Sis | ALTO (reinicio) | estar cerca (reset físico si cuelga); de día | parcial (el reinicio sí; la decisión no) |
| A2 | Dueño: con el cargador puesto, apagar (la ABL la vuelve a encender por el cable). Luego `$S 'tail -3 /var/log/uke-bateria/arranques.log; ls -l /run/uke-modo-carga; systemctl is-active greetd uke-modo-carga'`. Después pulsar Encendido y repetir | 1.ª lectura: pureason de cargador, `/run/uke-modo-carga` existe, greetd **inactive**, pantalla a 0. Tras el botón: greetd **active** y escritorio | Sis | ALTO (apagado) | sí: apagar, mirar pantalla, pulsar botón | no |
| A3 | Dueño: Logout desde el menú de Omarchy (no desde la píldora de batería, regla 4). Mirar qué sale. Por SSH: `$S 'loginctl list-sessions; journalctl -b -u greetd -n 30 --no-pager'`. Recuperación si se queda colgado: `$S 'systemctl restart greetd'` (vuelve el autologin) | sale el greeter de Omarchy y se puede volver a entrar con el táctil/OSK; o, si no, vuelve a la sesión sin dejar la pantalla negra | P+Sis | medio (pierde la sesión, apps abiertas) | sí (mirar, teclear contraseña) | no |
| A4 | Tras A1, sin más acciones: `$S 'journalctl -b -1 -o short-monotonic --no-pager \| tail -60 \| grep -E "Stopping\|Stopped\|stop job\|timed out\|SIGKILL\|greetd\|splash"'` | sin `A stop job is running`/esperas de 90 s ni `SIGKILL`; greetd y `omarchy-shutdown-splash` se paran en < 5 s | L | no | no | sí |
| A5 | Turno Sis, con cargador, doble captura (ACM + `$S 'dmesg -w' > archivo/logs/a5-dmesg.txt`): `$S 'rtcwake -m no -s 40 && systemctl suspend'`; al volver: `$S 'tail -3 /var/log/uke-bateria/suspensiones.csv; journalctl -b --since -3min -t uke-power-button -t systemd-sleep --no-pager; systemctl is-active greetd; pgrep -x Hyprland; nmcli -t -f STATE g'`. Variante del dueño: botón de encendido | despierta por RTC, greetd y Hyprland siguen (mismo PID), Wi-Fi `connected`, fila nueva en `suspensiones.csv` | Sis (+P si se mira) | ALTO (cuelgue s2idle «causa 2» conocido) | para la variante del botón | parcial (rtcwake sí, con riesgo) |
| A6 | `$S "$U u omarchy-lock-screen"` (o el atajo de bloqueo) y desbloquear | hyprlock sale; el OSK aparece/usable en el campo de contraseña; desbloquea | P | bajo | **sí**: la contraseña la teclea el dueño | no |

## B. Actualizaciones (uke-omarchy / uke-update)

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| B0 (nuevo) | PC: `deploy/uke-omarchy/test/all`. Tablet: `deploy/uke-omarchy/deploy.sh status` (= `pacman -Q uke-omarchy omarchy; uke-omarchy-parches verify; uke-update check` como usuario) + `$S 'tail -20 /var/log/uke/omarchy-parches.log'` | test sin `FALLA`; `uke-omarchy 0.2.4`, `ok 6 patches in place on omarchy 4.6.0-1`; última entrada del log `result ok` | L | no | no | sí |
| B1a | Solo lectura de compatibilidad: `$S 'grep -oE "omarchy-update-[a-z-]+" /usr/bin/omarchy-update \| sort -u \| while read b; do command -v $b >/dev/null && echo "ok $b" \|\| echo "FALTA $b"; done; ls /usr/lib/uke-omarchy/'` y en el PC `diff` de `deploy/uke-omarchy/lib/update-bin/*` contra los `omarchy-update-*` de 4.6.0 bajados por `$S cat` | sin `FALTA`; lista concreta de ayudantes nuevos de 4.6.0 que `update-bin/` (4.0.6) no cubre | L | no | no | sí |
| B1b | Update real: `$S "$U u uke-update check"` → si hay paquetes y el dueño da el OK: turno Sis, batería ≥ 30 % o cargando, el dueño toca el icono (o `uke-update` como usuario, **nunca root**). Después: `uke-omarchy-parches verify`, `hyprctl configerrors`, `/usr/lib/uke-omarchy/uke-gpu-check`, `pacman -Q linux-aarch64 linux-firmware mesa` | update completo; `uke-update` no deja pasar kernel/firmware; parches reaplicados; GPU por hardware; reinicio limpio (A1) | Sis | ALTO (pacman) | sí (OK y sudo) | no |
| B2 | `$S "$U u uke-update available; echo rc=\$?"` + captura de la barra | rc 0 ⇔ icono amarillo a la derecha del reloj; al tocarlo abre terminal con `omarchy update` → `uke-update` | L (+P para tocar) | bajo (tocarlo lanza el update: no confirmar sudo) | para tocar | parcial (rc sí) |
| B3 | `$S 'for f in channel-set refresh-pacman reinstall-pkgs upgrade-to-quattro; do printf "%s " $f; grep -c "prohibido en la uke" /usr/bin/omarchy-$f; done'`. **Solo si las 4 dan ≥1**: `$S "$U u timeout 10 omarchy-refresh-pacman </dev/null; echo rc=\$?"` | 4 × ≥1; la ejecución sale con rc 1 y «prohibido en la uke» sin tocar `/etc/pacman.conf` (`sha256sum /etc/pacman.conf` igual antes/después) | L | bajo si el grep pasa; ALTO si se ejecuta sin parche | no | sí |
| B4 (nuevo) | `$S 'grep -E "^(IgnorePkg\|NoUpgrade)" /etc/pacman.d/uke-hold.conf; pacman-conf IgnorePkg; grep -n -A1 "^\[omarchy\]" /etc/pacman.conf'` | IgnorePkg = `linux-aarch64 linux-firmware*`; `[omarchy]` stable antes de `[core]` | L | no | no | sí |

## C. Hyprland 0.57.2

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| C1 | `$S "$U u hyprctl configerrors; $U u hyprctl getoption gestures:workspace_swipe_distance; $U u hyprctl version \| head -2"` (tras A1) | configerrors vacío; `int: 2000`; Hyprland 0.57.2 | L | no | no | sí |
| C2a | Turno P: `UKE_KEY=$PWD/build/rootfs/uke-arch-root deploy/escritorio-tactil/con-turno.sh "gestos-e2e" deploy/escritorio-tactil/gestos-e2e.sh` (mt-inject + instancia de prueba de `uke-gestures.py`, abre 2 ventanas propias). Antes: `$S 'ls /usr/local/share/uke/gestures/uke-gestures.py; ls /run/user/1001/'` (debe existir `wayland-1`) | `RESULTADO: OK` (pellizco divide/separa, 3 dedos izq/der, bordes = Atrás, 3 arriba = lanzador, ✕ lo cierra, 3 abajo cierra y vuelve a la anterior) | P | bajo (toques sintéticos; no tocar la tablet mientras corre) | no | sí |
| C2b | Igual pero `mt-inject.py … swipe4_left swipe4_right flick3_left flick3_right` (no están en gestos-e2e) comprobando `hyprctl activeworkspace` antes/después | 4 dedos lleva la ventana al escritorio de al lado; flick3 cambia de app | P | bajo | no | sí |
| C2c | Dueño con los dedos: 3 dedos en horizontal (sigue al dedo con 2000), 4 dedos, bordes, 3 abajo | «se siente como antes», cambio a 1/5 de pantalla | P | no | **sí** | no |
| C3 | `$S 'grep -iE "deprecat\|error\|warn" /run/user/1001/hypr/$(ls -t /run/user/1001/hypr\|head -1)/hyprland.log \| sort \| uniq -c \| sort -rn \| head -30'` | nada de `deprecated`; errores solo conocidos/inocuos | L | no | no | sí |

## D. Shell (Quickshell de 4.6.0 + plugins)

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| D1 | `$S 'grep -i omamobile /var/log/pacman.log \| tail -20; pacman -Qs omamobile; ls -la --time-style=full-iso /home/omarchy/.config/omarchy/plugins \| grep -iE "omamobile\|uke\.\|serpbar"; grep -n omamobile /home/omarchy/.config/omarchy/shell.json; systemctl list-units --all "*omamobile*"; systemctl --user -M USUARIO-uke@ list-units --all "*omamobile*"; journalctl --since "2026-12-05 21:00" --until "2026-12-05 21:45" --no-pager \| grep -iE "omamobile\|pacman\|plugin" \| head -40'` + `$S "$U u omarchy plugin list"`. omamobile = paquetes de derekross/omarchy-mobile (de donde salen uke-update y 0010/0018) | saber qué paquete/plugin/servicio hay, quién lo instaló y si hay duplicados con `USUARIO.serpbar`, `uke.launcher`, `uke-suspender` (omamobile-sleepd) o `uke-update` (omamobile-update) | L | no | no | sí |
| D2 | Captura (`deploy/omarchy/deploy.sh shot` con `UKE_HOST=uke`) + `$S 'timedatectl show -p NTPSynchronized; bluetoothctl show \| grep Powered; nmcli -t -f DEVICE,STATE d; uke-bateria-lectura --short'` + dueño toca cada icono | hora/BT/Wi-Fi/batería de la captura = valores por SSH; cada panel abre con el dedo | P | bajo | para tocar | parcial (la comparación sí) |
| D2b (nuevo) | Widgets de serpbar con lectura: `deploy/serpbar-tablet/deploy.sh comprobar` | 0 diferencias repo↔tablet; shell viva, sin `failed to load` | L | no | no | sí |
| D3 | Turno P: abrir quicksettings y switcher por la IPC (`$U u omarchy-shell <plugin> …`; nombres a sacar de D1/`omarchy plugin list`) o con `mt-inject tap1:` comprobando la ventana activa; captura | abren, responden y cierran; switcher lista las apps abiertas | P | bajo | no (sí para «se siente bien») | parcial |
| D4 | `UKE_HOST=root@uke deploy/touch-mode/deploy.sh test` (osk-test.sh: foot, gnome-text-editor, Firefox) y `bash deploy/escritorio-tactil/osk-pred-test.sh`; latencia: copiar `osk-latencia.py`+`osk-entry.py` a /tmp y `$S "$U u python3 -I /tmp/osk-latencia.py 10"` | osk-test y pred-test rc 0; latencia de aparición estable (comparar con 22-oct) | P | bajo (roban el foco; no tocar) | no | sí |
| D5 | Turno P: `$S "$U u pkexec true"` en segundo plano → captura; luego cancelar con el botón Cancelar (o `pkill -u 1001 -f 'pkexec true'`) | diálogo de polkit visible y el OSK usable/encima (parche 0010); cancelar no deja nada | P | bajo (no teclear contraseña) | para aceptar con contraseña | parcial |
| D6 | Turno P: abrir el menú de Omarchy, entrar a un submenú y `mt-inject path:` deslizando a la derecha; captura antes/después; tocar el botón atrás de la cabecera | vuelve al nivel anterior (0018) y el botón atrás funciona | P | bajo (no pulsar Reboot/Shutdown/Logout) | no | sí |
| D7 | `$S "$U u notify-send -u normal 'S4 prueba' 'texto'"`; captura; deslizar para descartar (mt-inject) y bajar desde arriba | aviso con redacción táctil (0020); gesto rápido lo descarta; bajar desde arriba abre el panel | P | bajo | no | sí |
| D8 | `$S "$U u omarchy-shell uke.launcher status"`; 3 dedos arriba (C2a) o toque; captura; `$S 'grep -l "^Name=" /usr/share/applications/org.gnome.Nautilus.desktop; grep -E "^(Name\|NoDisplay)" /usr/share/applications/org.gnome.Nautilus.desktop /home/omarchy/.local/share/applications/org.gnome.Nautilus.desktop 2>/dev/null'` | lanzador `open/closed` coherente, reloj e iconos; Nautilus sale como «Archivos» (si sale `org.gnome.Nautilus`, buscar qué lee el lanzador: `Name` vs id) | L/P | no | no | sí |

## E. Widgets

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| E1 | `deploy/plugins-tablet/deploy.sh check` (plugins activos + WARN/ERROR de quickshell agrupados) + `deploy/escritorio-tactil/deploy.sh status` | todos los `uke.*`/`USUARIO.*` listados; ningún `failed to load`; WARN solo conocidos | L | no | no | sí |
| E2 | `deploy/resto-apps/deploy.sh status` + `$S 'curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:14533/app/'`; reproducir: dueño toca play (o IPC del plugin) y `$S "$U u pactl list short sinks"` | `uke-navidrome-fwd` active, `navidrome.json` → 127.0.0.1:14533, HTTP 200/302; con play un sink `RUNNING` | L (+P para play) | no | para oír | parcial |
| E3 | [mejora] — sin prueba hasta que exista | — | — | — | — | — |

## F. Fondo

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| F1 | Antes: `$S 'readlink -f /home/omarchy/.config/omarchy/current/background; stat -c %U /home/omarchy/.config/omarchy/current/background'`; elegir otro fondo con el selector (dedo o el comando de Omarchy que use el selector, como usuario); captura; tras A1 repetir lectura | el enlace cambia, la captura lo muestra, persiste tras reiniciar, dueño = USUARIO-uke (regla 10) | P | bajo | no (sí para elegir) | sí |
| F2 | [mejora] | — | — | — | — | — |

## G. Hardware

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| G1 Wi-Fi | `$S '/usr/local/sbin/uke-wifi-omarchy status; nmcli -t -f ACTIVE,SSID,SIGNAL,FREQ d wifi \| grep ^yes; iw reg get \| head -3; ping -c3 -W3 1.1.1.1; dmesg \| grep -ciE "ath11k.*(fail\|timeout)"'` + `deploy/wifi-qr/deploy.sh check` (`UKE_HOST=uke`; muestra perfiles **sin** claves) | NM active, wlan0 conectado, país ES, ping 0 % pérdida, 0 errores ath11k, perfiles root 600 `psk-flags=0` | L | no | no | sí |
| G1b (nuevo) | `UKE_HOST=uke deploy/wifi-qr/deploy.sh test` (QR ficticio `uke-qr-test`, crea y borra el perfil) | decodifica, perfil con `psk-flags=0`, borrado al final | Sis (crea perfil NM) | bajo | no | sí |
| G2 BT | `$S 'systemctl is-active bluetooth uke-bt; bluetoothctl show \| grep -E "Powered\|Name"; bluetoothctl devices Paired; journalctl -b -t uke-bt-wait -t uke-bt-up --no-pager \| tail -5; ls /sys/class/bluetooth'`; `deploy/bt/ciclo-prueba.sh --check` (lectura, por USB) | `active active`, Powered yes, hci0, `org.bluez en el bus` ~9,5 s; pares (lápiz, auriculares) listados | L | no | no | sí |
| G2b | Dueño: conectar auriculares/teclado BT; suspensión con auriculares (etapa `suspension` de `ciclo-prueba.sh`) | reconecta tras reanudar | Sis | ALTO (suspensión) | sí | no |
| G3 Audio | `$S "$U u wpctl status \| sed -n '/Sinks/,/Sources/p'; $U u wpctl inspect @DEFAULT_AUDIO_SINK@ \| grep node.name; ls /usr/share/wireplumber/wireplumber.conf.d /etc/wireplumber/wireplumber.conf.d 2>/dev/null \| grep -i uke"`; micro: `$S "$U u timeout 5 pw-record --channels 1 /tmp/s4mic.wav"; scp …` y `python3 deploy/audio/mic/uke-mic-rms.py s4mic.wav`; altavoces: `pw-play` de `deploy/audio/altavoces/gen-wavs.py` (L/R) | sink de los altavoces UKE por defecto; el WAV del micro con RMS > ruido de fondo (no -inf); L/R correctos | L (lectura) / Sis+P (sonar) | bajo (volumen) | **sí** para oír L/R y escalón 3 (pendiente desde 23-oct) | parcial (micro sí) |
| G4 Cámaras | `$S 'systemctl is-active uke-camaras uke-camaras-lente 2>&1; ls /dev/video* /dev/media*; media-ctl -d /dev/media0 -p \| grep -E "entity\|ov13b10\|ov08d10" \| head'`; Megapixels: turno P, abrir `uke-megapixels`, captura, foto trasera y frontal, cerrar | sensores ov13b10 y ov08d10 enlazados; preview de las dos y foto guardada en `~/Imágenes` | L / P | bajo | para enfocar algo con sentido | parcial |
| G5 Lápiz | Estado: `$S 'systemctl is-active uke-touch uke-lapiz; ls /etc/uke/no-pen; journalctl -u uke-touch -b \| grep -E "modo lapiz" \| tail -3; bluetoothctl info 02:00:5e:00:00:xx \| grep Connected'` + `$S "$U u uke-pen-mapper --check; $U u uke-pen-sync --status; $U u systemctl --user is-active uke-pen-sync.path; $U u hyprctl devices \| grep -iA2 pen"`; sintético: `deploy/lapiz/desktop/prueba-dedo/prueba-dedo.py` (5/5 del 27-oct); PC: `python3 -m pytest deploy/lapiz deploy/tactil` (test_*.py con fixtures) | servicios active, sin `no-pen`, `modo lapiz activo`, Connected yes despegado, mapa válido, transform acorde a la rotación; pruebas PC verdes | L (P para el sintético) | no | **sí**: punta = dedo, botones grandes = PageUp/PageDown, botón pequeño, dibujo en rnote/uke-notes, rotaciones | parcial |
| G5b (nuevo) | `bash deploy/uke-notes-cross/prueba-modo-lapiz.sh BINARIO PDF` (instancia aparte de uke-notes, lápiz y dedo sintéticos) y `deploy/bt-lapiz-reintentos/deploy.sh comprobar` | eventos de tableta llegan a la ventana; parche de backoff = lo instalado | P / L | bajo | no | sí |
| G6 Táctil | `deploy/tactil/deploy.sh status` + `$S 'journalctl -u uke-touch -b --no-pager \| grep -E "base min\|reposo\|palma\|mudo\|rearm" \| tail -10'`; PC: `python3 deploy/tactil/test_palma.py; python3 deploy/tactil/test_reposo.py` | uke-touch active, CPU del demonio ~< 10 %, sin `chip mudo`; tests PC verdes | L | no | **sí** para palma real y peines | parcial |
| G7 Rotación | `$S "$U u uke-rotate status; $U u uke-autorotate status; $U u systemctl --user is-active uke-autorotate"`; activa: turno P `uke-rotate 90` → status/captura → `uke-rotate 0` | transform del monitor = táctil = lápiz (`uke-pen-sync --status`); vuelve a 0 | L / P | bajo | sí para girar la tablet de verdad (sensor) | parcial |
| G8 Brillo | Lectura por Tailscale: `$S 'cat /sys/class/backlight/uke-backlight/{brightness,actual_brightness,max_brightness}'` y, por USB, `deploy/brillo-dual/deploy.sh check` (lee regs 0x04/05/08 de los dos KTZ8866) | `OK-IGUALES` (los dos chips iguales); brightness = actual | L (i2c) | bajo | no (`apply` escribe y pide al dueño) | sí (por USB) |
| G9 Batería/carga | `deploy/bateria/deploy.sh status` + `UKE_HOST=root@uke deploy/carga/deploy.sh verify` (`uke-carga-verify.sh --post`) + `$S 'uke-bateria-lectura --short; tail -3 /var/log/uke-bateria/*.csv'`; sostenida: `deploy/carga/deploy.sh verify --watch 6 30` | ningún `[FALLA]` en verify; `Charging` con el cable y corriente de carga > 0; perfil y W coherentes | L | no | **sí** para desenchufar/enchufar y carga rápida | sí (con cable) |
| G10 Suspensión profunda | `deploy/bateria/suspension-profunda/soltar-votos.sh estado` (lectura) + `$S 'cat /sys/power/suspend_stats/success; cat /sys/kernel/debug/qcom_stats/* 2>/dev/null \| head'`; experimento: `deploy/bateria/suspension-profunda/` (votos rpmh) **solo con OK del dueño** | lectura: saber si `sync_state` sigue pendiente (12/14 icc); experimento: cxsd/ddr > 0 tras 15 min sin cable | L / Sis | ALTO (experimento en runtime, desenchufar) | **sí** (OK + desenchufar) | parcial (solo lectura) |

## H. Apps

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| H0 (nuevo) | `$S 'pacman -Q firefox chromium nautilus foot steam app-estudio uke-notes rbw claude-desktop 2>&1; ls /home/omarchy/.local/share/applications \| head -40'` | inventario real (ESTADO-VIVO dice «Firefox, único»; la lista dice H1 Chromium: aclarar cuál es el navegador y si Kavita/Jellyfin son webapps de Chromium) | L | no | no | sí |
| H1–H3 | Por app, turno P: `$S "$U u uwsm-app -- <app> &"`; esperar; `hyprctl clients -j` (clase presente) y `activewindow`; captura; cerrar **solo por PID** o con 3 dedos abajo; `journalctl --user -b` del arranque de la app | ventana en < 5 s, sin coredump (`coredumpctl list --since -10min` vacío), cierra limpia | P | bajo | para usarla de verdad | sí (arranque y cierre) |
| H4 app-estudio | Igual que H1 + `$S 'pacman -Q app-estudio'` (= 0.5.0-22) y, si hay API, `curl` al tutor por el proxy `HTTPS_PROXY=http://127.0.0.1:1055` | abre, el chat responde | P | bajo | sí para el lápiz de app-estudio | parcial |
| H5 Steam | `$S 'ls -l /usr/local/bin/uke-juego*; systemctl is-active uke-juego-sonda; ls -t /var/log/uke-perf/ \| head -3'`; turno P: `uke-steam --bigpicture` → captura; juego: dueño (`uke-juego on` antes, `off` después) | Steam abre; con juego, la sonda escribe `juego-*.csv`; PSI de memoria baja (medida pendiente 10-nov) | L / P+Sis | medio (RAM, térmico) | sí para jugar | parcial |
| H6 Nextcloud | `deploy/nextcloud-cmd/deploy.sh status` + `deploy/llavero/deploy.sh status` + `$S 'readlink /home/omarchy/Notas'` | timer activo, últimas ejecuciones sin error, sin 3 fallos seguidos, `.sync_*.db` reciente; llavero `login` desbloqueado | L | no | no | sí |
| H7 Bitwarden | `$S "$U u env HTTPS_PROXY=http://127.0.0.1:1055 rbw unlocked; echo rc=\$?"`; plugin: `omarchy plugin list \| grep bitwarden` | rc 0 si desbloqueado (si no, el dueño desbloquea: **nunca** meter la contraseña); plugin activo | L | no | sí para desbloquear/rellenar | parcial |
| H8 Kavita/Jellyfin | `$S 'curl -s -o /dev/null -w "%{http_code} " https://tailnet-ejemplo.ts.net:9444/'`; turno P: abrir la webapp, captura, 3 dedos abajo la cierra | 302/200; abre; cierra con 3 dedos (27-oct); pellizco no amplía (pendiente `--disable-pinch`) | L / P | bajo | para leer | parcial |
| H9 (nuevo) Claude Desktop / OpenCode | arrancar/cerrar como H1 | abre con sesión | P | bajo | no | sí |
| H10 (nuevo) Dictado | `deploy/dictado/deploy.sh status` + `$S 'uke-dictar status'`; `deploy/dictado/deploy.sh bench` (WER/RTF con los wav de prueba) | modelo Parakeet presente; bench con WER ≈ medidas del 22-oct | L / Sis (bench usa CPU) | bajo | no (sí para dictar de verdad) | sí |

## I. Mantenimiento

| ID | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|
| I1 | `$S 'find /home/omarchy -xdev -user root \| wc -l; find /home/omarchy -xdev -user root -printf "%TY-%Tm-%Td %p\n" \| sort \| head -40'` | 0 (hoy 37: backups, tutor-f0, compatdata 2057760, deepseek-harness). Arreglo = `chown` con turno Sis y OK | L | no | OK para corregir | sí |
| I2 | `deploy/optimizacion/earlyoom/deploy.sh comprobar` (diff repo↔tablet) + `deploy/optimizacion/earlyoom/deploy.sh status` + `$S 'cat /etc/default/earlyoom'` | decidir `-m 8` o `-m 12`; `--avoid` con `greetd` (y sin `sddm`) | L | no | decidir el valor | sí |
| I3 | `grep -n KEY= deploy/turno/uke-turno`; probar `UKE_KEY=$PWD/build/rootfs/uke-arch-root $T estado` y sin `UKE_KEY` | con UKE_KEY funciona; sin él falla hoy (ruta `~/proyectos/omarchy-uke/…`) → arreglar ruta | L | no | no | sí |
| I4 | `grep -n sddm deploy/omarchy/remote/uke-setup.sh deploy/omarchy/remote/verify.sh` | anotar como histórico o portar a greetd (también `verify.sh`) | — (PC) | no | no | sí |
| I5 (nuevo) | `$S 'systemctl --failed --no-legend; systemctl is-system-running'` | 0 unidades fallidas (ESTADO-VIVO: «degraded sin unidades fallidas», sin explicar) | L | no | no | sí |
| I6 (nuevo) | `$S 'coredumpctl list --since "2026-12-05" --no-pager \| tail; ls /sys/fs/pstore/'` | sin coredumps nuevos de quickshell/Hyprland; pstore vacío (o volcados explicados) | L | no | no | sí |

## Componentes que no están en la lista inicial

| ID | Componente | Prueba | «Bien» = | Turno | Riesgo | Dueño | Auto |
|---|---|---|---|---|---|---|---|
| J1 | Slot A/B (`arranque-slot`) | `$S 'qbootctl; systemctl status uke-boot-ok --no-pager \| tail -3'` | slot `_a` Active, `Successful 1`, `Bootable 1`; uke-boot-ok `exited` OK | L | no | no | sí |
| J2 | Watchdog (`deploy/watchdog`) | `$S 'systemctl show -p RuntimeWatchdogUSec -p RebootWatchdogUSec; cat /sys/class/watchdog/watchdog0/{state,timeout} 2>/dev/null; journalctl -b -k \| grep -i gunyah \| tail -3'`. La prueba de mordida (dejar de acariciar) **no**: solo con OK y de día | 30 s / 2 min; `active`. Pendiente del ESTADO: rearme tras suspender en v8e → tras A5 mirar que sigue `active` | L | no (la mordida = ALTO, reinicio) | OK para la mordida | sí (lectura) |
| J3 | Guardas de módulos (`deploy/guardas`) | `$S 'sha256sum /etc/modprobe.d/uke-senemos-guard.conf'` frente a `sha256sum deploy/guardas/etc/modprobe.d/uke-senemos-guard.conf` (si difieren, `$S cat …` y `diff`) | iguales; ninguna línea de un módulo ya probado | L | no | no | sí |
| J4 | Hora (`deploy/hora`) | `$S 'uke-rtc-offset status; systemctl is-active uke-rtc-offset uke-rtc-offset-save.timer chronyd; chronyc tracking \| head -4'` | `ntp=si`, desfase guardado ≈ actual; tras A1 la hora correcta antes de la red (`journalctl -b -t uke-rtc-offset`) | L | no | no | sí |
| J5 | Térmico (`deploy/termico`) | `deploy/termico/deploy.sh estado` | `uke-termico` active; `cur_state` 0 en reposo; sin escalones repetidos en el journal | L | no | no | sí |
| J6 | Tapa/funda (`deploy/tapa`) | `UKE_HOST=uke deploy/tapa/deploy.sh --check` (lee `/sys/kernel/debug/gpio`); dueño cierra y abre la funda 10 veces; `$S 'journalctl -b -t systemd-logind \| grep -i lid \| tail -20; tail /var/log/uke-bateria/suspensiones.csv'` | módulo `uke_tapa` cargado, servicio enabled; con la funda: suspende/despierta una vez por cierre (debounce 400 ms), sin rebotes | L / Sis | ALTO (suspensiones) | **sí** (funda real) | no |
| J7 | Botón de encendido (`deploy/suspension`) | PC: `bash deploy/suspension/test-power-button.sh` (23 casos); tablet: `$S 'sha256sum /usr/local/bin/uke-power-button; cat /etc/uke/power-button-holdoff 2>/dev/null'`; dueño: reanudar y pulsar a los 2-3 s, 10 veces (README §Prueba) | PC verde; en la tablet ninguna suspensión a < 12 s de una reanudación en `suspensiones.csv` | Sis+P | ALTO | **sí** | parcial (PC) |
| J8 | Reposo/cafeína (`uke-suspender`, hypridle) | `$S "$U u uke-suspender --estado; $U u uke-suspender --simular"; journalctl -t uke-suspender -n 5` y con audio sonando (E2) repetir `--simular` | sin cafeína ni audio → «suspendería»; con audio → «NO suspendería»; con cafeína la pantalla no se atenúa (reposo real de 3 min, pendiente) | L (P para el reposo real) | no | no (sí para el reposo real mirando) | sí |
| J9 | Perfiles de energía | `$S 'uke-perfil status; powerprofilesctl get'` y ciclo `uke-perfil cycle` ×3 volviendo al inicial (turno Sis) | los tres perfiles se aplican y vuelve al de partida; `uke.bateria` lo refleja | Sis | bajo | no | sí |
| J10 | Memoria (zram, límites, fugas) | `deploy/optimizacion/zram/deploy-tamano.sh estado`, `deploy/limites/deploy.sh estado`, `deploy/optimizacion/fugas/deploy.sh status`, `$S 'sysctl vm.swappiness vm.min_free_kbytes; cat /proc/pressure/memory; dmesg \| grep -ci oom-kill'` | zram 8 GiB con tope 3584 MiB, swappiness 60, user-0.slice con MemoryHigh/Max, 0 OOM, PSI some avg300 bajo | L | no | no | sí |
| J11 | Registro largo (`deploy/registro`) | `deploy/registro/deploy.sh estado` (= `uke-registro estado`) | saber si `semana-20261027` sigue activo (lleva > 5 semanas, journal a 2 GB) → decisión del dueño de pararlo | L | no | decidir parar | sí |
| J12 | Tailscale / proxy | `$S 'tailscale status \| head -5; ip -br a show tailscale0; curl -s -o /dev/null -w "%{http_code}\n" -x http://127.0.0.1:1055 https://tailnet-ejemplo.ts.net:9454/status.php'` | tailscale0 = 100.64.0.3; 200 | L | no | no | sí |
| J13 | Teclado en pantalla y teclado físico | `deploy/tablet-t3-osk/deploy.sh status --host uke`, `UKE_HOST=root@uke deploy/touch-mode/deploy.sh status`; dueño conecta teclado BT/USB | OSK = plugin `omarkyy.tablet` (squeekboard desactivado); con teclado físico el OSK se oculta | L | no | sí para el teclado físico | parcial |
| J14 | Teclado ES (`deploy/teclado-es/input.lua`) | `$S "$U u hyprctl getoption input:kb_layout; $U u hyprctl devices \| grep -A3 -i keyboard"` | `es` (y variantes del repo) | L | no | no | sí |
| J15 | Pulido sistema (fuentes, iconos, tema) | `$S "$U u fc-match sans-serif; $U u gsettings get org.gnome.desktop.interface icon-theme; ls -l /home/omarchy/.config/omarchy/current/theme"` | Inter; Papirus-Dark; tokyo-night (si 4.6.0 no lo cambió) | L | no | no | sí |
| J16 | Escritorio táctil (tablet.lua, lanzador) | `deploy/escritorio-tactil/deploy.sh status` | `require("hypr.tablet")` presente, configerrors vacío, `uke.launcher` cargado, sin nwg-drawer | L | no | no | sí |
| J17 | Gestos (servicio) | `UKE_HOST=root@uke deploy/touch-mode/deploy.sh status`; `$S 'sha256sum /usr/local/share/uke/gestures/uke-gestures.py'` vs `sha256sum deploy/touch-mode/uke-gestures.py` | `uke-gestures` active; sha = repo (`d2fb5d2f…`) | L | no | no | sí |
| J18 | Llavero (`deploy/llavero`) | `deploy/llavero/deploy.sh status` | `uke-gnome-keyring` active, colección `login` `locked=false`, un solo daemon | L | no | no | sí |
| J19 | Modo juego / sonda | ver H5 | — | — | — | — | — |
| J20 | Sonda del PC (`deploy/sonda`) | `systemctl --user is-active uke-sonda; tail archivo/sonda/sonda-2026-12.log` (en el PC) | active; sin caídas sin explicar desde el 5-dic | — (PC) | no | no | sí |
| J21 | Turnos | `UKE_KEY=$PWD/build/rootfs/uke-arch-root $T estado` | sin cerrojos colgados (> 45 min) antes de empezar | L | no | no | sí |
| J22 | Integridad de parches de Omarchy en vivo | `resto-apps/omarchy-parche-servicefor.sh status`: `$S "grep -c 'LOCAL PATCH (USUARIO)' …; pacman -Qkk omarchy \| tail -1"` | saber si el parche local de `servicefor` sobrevivió a 4.6.0 (pacman -Qkk lo marcará modificado) | L | no | no | sí |
| J23 | GPU | `UKE_HOST=uke deploy/omarchy/deploy.sh evidence` + `$S /usr/lib/uke-omarchy/uke-gpu-check` | `drm-driver: msm`, `drm-engine-gpu` creciendo, sin `llvmpipe/kms_swrast`; uke-gpu-check OK | L | no | no | sí |

---

## Lote automatizable sin el dueño (orden sugerido, todo de día)

1. **PC, sin tablet:** A0, B0 (test/all), G5/G6 (pytest de `lapiz`/`tactil`), J7 (test-power-button.sh), I3, I4, `deploy/touch-mode/deploy.sh check`, `deploy/escritorio-tactil/deploy.sh check`.
2. **Solo lectura por SSH (sin turno):** A0b, A4 (tras un reinicio), B1a, B2 (rc), B3 (grep), B4, C1, C3, D1, D2b, D8, E1, E2 (status/curl), G1, G2, G3 (lectura), G4 (lectura), G5 (estado), G6, G7 (status), G9, H0, H6, I1, I2, I5, I6, J1–J5, J8, J10–J12, J14–J18, J21–J23.
3. **Con turno `pantalla` (toques/ventanas sintéticos, nadie usando la tablet):** C2a, C2b, D3–D8, F1, G7 activa, H1–H3, H9, G5b, G1b (este con `sistema`).
4. **Con turno `sistema`, riesgo controlado:** J9, H10 bench, A5 con rtcwake (doble captura), A1 reinicio (con alguien cerca).

**Necesitan al dueño sí o sí:** A2 (apagado con cargador), A3 (logout), A6 (contraseña), B1b (update real), C2c (dedos reales),
G2b, G3 (oír L/R), G5 (lápiz real), G6 (palma), G7 (girar), G9 (desenchufar), G10, H5 (jugar), H7 (desbloquear), J6 (funda), J7 (botón).

**Hallazgos de la lectura que conviene arreglar antes de fiarse de las pruebas:**
- `deploy/omarchy/remote/verify.sh` sigue exigiendo sddm → FALLA seguro con greetd (I4 ampliado).
- `deploy/arranque/deploy.sh verify` comprueba `wpa_cli … COMPLETED` y `uke-wifi.service enabled`: revisar si siguen siendo el criterio con el Wi-Fi en NetworkManager.
- `deploy/turno/uke-turno` clave en la ruta vieja (I3); `deploy/brillo-dual/deploy.sh` con host USB fijo.
- `deploy/escritorio-tactil/gestos-e2e.sh` usa `wayland-1` y `/usr/local/share/uke/gestures/uke-gestures.py`: comprobar que siguen así con greetd/4.6.0 antes de leer un FALLA.
- El registro `semana-20261027` puede seguir activo desde hace > 5 semanas (journal a 2 GB): J11.
