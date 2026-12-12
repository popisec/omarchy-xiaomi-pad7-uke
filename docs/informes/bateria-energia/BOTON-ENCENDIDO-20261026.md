# Botón de encendido y funda: arreglos 1–3 (26-oct-2026, sesión boton-encendido)

Encargo: aplicar en la tablet los arreglos 1–3 de la investigación en solo lectura del 25-oct (~23:47) y probarlos.
El cuelgue en s2idle (causa 2) queda **fuera**: pendiente, necesita captura ACM + `dmesg -w`.

## Diagnóstico de partida (medido el 25/26-oct en la tablet)

- logind: `HandlePowerKey=ignore`, `HandleLidSwitch=suspend` (`30-uke-tapa.conf`). Hyprland: `XF86PowerOff` →
  `/usr/local/bin/uke-power-button` (`bindings.lua:33-34`, `locked=true`).
- **Causa 1, «no se apaga»**: `systemctl suspend` como omarchy respeta los inhibidores `block`. A las 00:04 del 26-oct había dos
  (`uke-idle-guard` «sesion SSH abierta», `uke-notes-r5` «bench») y `login1.suspend-ignore-inhibit` es `auth_admin_keep`
  (`/usr/share/polkit-1/actions/org.freedesktop.login1.policy`): falla en silencio, sin log. Journal 25-oct: 5 pulsaciones
  (14:56:44–14:57:11, «Power key pressed short») sin suspensión; la tapa sí suspende a las 14:57:17 (logind ignora los
  inhibidores para la tapa).
- **Causa 3**: con la pantalla atenuada o en DPMS off, la pulsación es actividad para hypridle (on-resume: dpms on) y a la vez
  suspende: parpadeo y tablet apagada.
- **Causa 4**: la pulsación que despierta llega a Hyprland 0,7–1,3 s después; la guarda era de 3 s **en segundos**
  (`date +%s`) y se comía pulsaciones legítimas.
- **Causa 5**: la funda rebota. Journal 25-oct 19:04:52: `Lid opened` .621 → `Lid closed` .721 → `Lid opened` 19:04:53.432
  (100 ms y 700 ms). El `debounce-interval` del overlay era 30 ms. Al despertar por la funda no hay evento de entrada: hypridle
  no hace su on-resume y la pantalla se queda negra/atenuada.

## Cambios

| Pieza | Repo | Qué hace |
|---|---|---|
| Polkit | `deploy/suspension/root/etc/polkit-1/rules.d/50-uke-power.rules` | omarchy puede `login1.suspend`, `suspend-ignore-inhibit` y `suspend-multiple-sessions` |
| Botón | `deploy/suspension/root/usr/local/bin/uke-power-button` | ver «Lógica del botón» |
| Encender | `…/uke-pantalla-encender` | DPMS on + deshacer el atenuado (si hay marcador); modo `despertar` para el after_sleep de hypridle |
| Política | `…/uke-suspension-critica` | ver «Política» |
| Marcador | `…/uke-reposo atenuar\|restaurar` | lo de antes (`brightnessctl -sd … set 5%` / `-rd`) + marcador `$XDG_RUNTIME_DIR/uke-reposo` |
| Gancho | `…/system-sleep/uke-resume-stamp` | `/run/uke-last-resume` pasa a nanosegundos (el botón acepta también el formato viejo) |
| hypridle | `deploy/bateria/root/etc/uke/hypridle-{normal,ahorro}.conf` | `after_sleep_cmd = uke-pantalla-encender despertar`; listener de atenuado con `uke-reposo`. **Timeouts sin tocar** (son de ram-optim, avisado) |
| Funda | `deploy/tapa/dts/uke-tapa.dtso` + `out-ouke8/` | `debounce-interval` de `lid-hall` 30 → **400 ms** (el de `table-hall` sigue en 30) |
| Despliegue | `deploy/suspension/deploy-boton.sh` | `--check`, `--install` (copia previa en `/root/boton-backup-<fecha>/`), `--revert FECHA` |

### Lógica del botón (`uke-power-button`, en orden)
1. < 1,5 s desde `/run/uke-last-resume` → ignorada (pulsación que despertó).
2. < 2 s desde la última suspensión pedida por el propio botón (`$XDG_RUNTIME_DIR/uke-power-button.suspend`) → ignorada.
3. Pantalla en reposo → **solo encender** (`uke-pantalla-encender boton`) y salir. Reposo = existe el marcador `uke-reposo`
   (atenuada por hypridle), o hypridle lo quitó hace < 1,5 s (la propia pulsación es actividad: carrera con su on-resume),
   o algún monitor con `dpmsStatus=false`.
4. `uke-suspension-critica` dice que no → aviso «No se suspende: <motivo>» (3 s) y log.
5. Aviso «Suspendiendo…» (0,8 s, feedback visual), `systemctl suspend --check-inhibitors=no` (equivale a `-i` en systemd 262)
   y log con el código de salida y los inhibidores `block` ignorados.

Todo al journal: `journalctl -t uke-power-button -t uke-pantalla`.

### Política (decidida en esta sesión; documentada en `uke-suspension-critica`)
El dueño que pulsa el botón manda sobre los inhibidores normales (SSH abierto de `uke-idle-guard`, benchs). Solo frenan:
- `pacman` vivo (un `db.lck` sin proceso es un cerrojo viejo y no frena);
- `dd`, `e2fsck`/`fsck`, `mkfs.ext4`, `tune2fs`, `resize2fs`, `fastboot`, o un `flash-*.sh`;
- el turno de **sistema** ocupado (< 45 min) con un motivo que diga medida/batería/consumo/desenchufada/flash/fsck;
- un inhibidor `block` de sleep cuyo WHO empiece por `uke-critico` (vía explícita para otras sesiones:
  `systemd-inhibit --what=sleep --who=uke-critico-<x> --why=… <orden>`).
Forzar sin mirar nada: `touch /run/uke-suspension-critica.off`. La tapa no pasa por aquí (logind la suspende siempre).

### Funda al despertar (`uke-pantalla-encender despertar`)
Lo lanza hypridle tras cada reanudación. Solo actúa si `/sys/power/pm_wakeup_irq` es la funda (`uke-lid-hall`) o el botón
(`pmic_pwrkey`); espera 0,6 s (el SW_LID llega tras el debounce de 400 ms) y, si logind dice `LidClosed=true`, no enciende.
Un despertar por la alarma RTC no toca la pantalla.

## Despliegue (26-oct, turnos de sistema/pantalla de la sesión boton-encendido)

- 00:43 `deploy-boton.sh --install`: copia previa en `/root/boton-backup-20261026-004304/` (`previo.tar` + `uke_tapa.ko.084e39c5`);
  `--check` 8/8 sha OK; hypridle reiniciado (perfil normal) sin errores de config (`found 3 rules`); como el config tiene
  `after_sleep_cmd`, hypridle toma un inhibidor **delay** («Hypridle wants to delay sleep…»), no block.
  `pkcheck --action-id org.freedesktop.login1.suspend-ignore-inhibit` sobre el hypridle de omarchy → `result=yes`.
- Funda: `uke_tapa.ko` nuevo (`out-ouke8/`, vermagic `-ouke8`, sha `abf55375…`; dtbo `926a092c…`, gate `fdtoverlay` OK sobre
  `res-live-final.dtb` **y** sobre el DT vivo `/sys/firmware/fdt`; `debounce-interval` 400 en lid-hall y 30 en table-hall
  verificado con `fdtget`; dtbo embebido en el `.ko`) instalado con `deploy.sh --install`. **No entra en caliente**:
  `rmmod uke_tapa` → `OF: overlay: overlay #1 is not topmost` (`of_overlay_remove: -16`, los overlays de BT, audio y cámaras se
  aplicaron después) y el `modprobe` siguiente da `of_overlay_fdt_apply: -22` (nodo ya presente). Estado resultante: overlay
  viejo aplicado (30 ms, `/proc/device-tree/soc/uke-hall/lid-hall/debounce-interval` = 30), `uke-hall` presente y su IRQ 187
  registrada; módulo descargado (es lo previsto: el FDT del overlay se copia al aplicar). **El debounce de 400 ms entra en el
  próximo arranque** (`uke-tapa.service` → `modprobe uke_tapa`). El dueño decidió no reiniciar ahora.
  Lección: un overlay en caliente solo se puede cambiar si es el último aplicado; para ajustar uno antiguo hay que reiniciar.

## Pruebas en la tablet (26-oct, 00:50–01:28)

| Prueba | Cómo | Resultado |
|---|---|---|
| Pulsación tras reanudar | `/run/uke-last-resume` = ahora, botón a los 0,4 s | `ignorada: 409 ms tras reanudar` ✅ |
| Doble pulsación tras suspender | `uke-power-button.suspend` = ahora, botón a los 0,5 s | `ignorada: 515 ms tras pedir suspension` ✅ |
| Política: nada crítico | `uke-suspension-critica` | rc 1 (se puede) ✅ |
| Política: inhibidor `uke-critico-prueba` | `systemd-inhibit --who=uke-critico-prueba …` | `inhibidor uke-critico-prueba` ✅ |
| Política: turno con medida | copia del script con un `dueno` falso «medida de bateria desenchufada» | frena; con el turno de hace 50 min no frena ✅ |
| Política: pacman | binario `sleep` copiado como `/tmp/pacman` | `pacman en curso` ✅ |
| DPMS off → botón | `hyprctl dispatch dpms off`, botón | `pantalla en reposo (dpms off): solo encender`; dpms `true`, brillo 512 sin cambios ✅ |
| Atenuada + DPMS off → botón | `uke-reposo atenuar` (brillo 512 → 102) + dpms off, botón (dentro del gestor de usuario) | `solo encender`; `atenuado=restaurada brillo=512`, dpms `true` ✅ |
| Carrera con el on-resume de hypridle | marcador quitado 0,3 s antes del botón | `atenuada (hypridle ya la desperto)`: solo encender ✅ |
| **Suspensión con inhibidor block** | `rtcwake -m no -s 40`; botón vía `systemd-run --user` con `uke-notes` (block, sleep:idle) activo | `suspender: rc=0 inhibidores_block_ignorados=[uke-notes]`; `PM: suspend entry (s2idle)` 01:27:28 → exit 01:28:05; `suspend_stats/success` 8 → 9 ✅ |
| Despertar por RTC | after_sleep de hypridle | `despertar por irq 183 (pm8xxx_rtc_alarm): no se toca la pantalla` ✅ |

Nota de método: `brightnessctl` como omarchy escribe por logind (`SetBrightness` de la sesión «auto»); desde un `setpriv` dentro
de una sesión SSH de root da `Operation not permitted`. Para probarlo hay que entrar en el gestor de usuario:
`systemd-run --machine=omarchy@.host --user --wait --pipe …`.

**Prueba física: NO hecha** (el dueño no estaba junto a la tablet; contadores de IRQ de `pmic_pwrkey` y `uke-lid-hall` sin
cambios desde las 00:05). Pasos pendientes: (1) botón con la pantalla encendida → «Suspendiendo…» y suspende; (2) botón →
despierta y se queda despierta; (3) esperar al atenuado/apagado y pulsar → solo enciende; (4) cerrar la funda → suspende,
abrirla → pantalla encendida con su brillo (`uke-pantalla: encender (despertar, uke-lid-hall)`); (5) tras el próximo
reinicio, cerrar/abrir la funda deprisa y comprobar que logind ve un solo cambio.
Comprobar con `journalctl -t uke-power-button -t uke-pantalla -u systemd-logind`.

## Pendiente
- Prueba física (arriba) y la funda con rebotes tras el próximo reinicio.
- Si el dueño abre la funda y no toca la pantalla, hypridle sigue en estado «inactivo» (sus listeners ya dispararon antes de
  suspender) y no volverá a atenuar/suspender hasta la primera entrada. Era así antes; no verificado si `dpms on` de Hyprland
  reinicia el contador de inactividad.
- **Causa 2 (cuelgue en s2idle)**: fuera de este encargo; necesita consola ACM + `dmesg -w` durante una suspensión.
