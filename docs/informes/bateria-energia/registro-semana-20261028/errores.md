# Errores, avisos y cuelgue de las 13:30 — registro `semana-20261027` (parcial, 27-oct 22:43 → 28-oct 15:26)

Medido el 28-oct-2026 entre las 15:30 y las 15:45. Fuentes: datos del registro (`journal-*`, `lento-*`, `rapido-*`, `eventos.jsonl`),
`journalctl -b -1/-b 0` y `/proc`/`/sys` de la tablet (solo lectura, sin tocar `/sys/kernel/debug`), `coredumpctl`, y los documentos del
proyecto hermano (`FLASH-LEDGER.md`, `LECCIONES.md`, `REFUTADO.md`) y NOTAS-2026-09/10. Nada del repo se ha modificado.
Todo lo marcado **[H]** es hipótesis no verificada.

---------------------------------------------------------------------------------------------------

## 0. Resumen en 12 líneas

1. **El cuelgue de las 13:30 no tiene nada que ver con un watchdog que "falló": no había ninguno armado.** `RuntimeWatchdogUSec=0`, ningún proceso
   tiene abierto `/dev/watchdog0` (barrido de `/proc/*/fd`), el watchdog que existe es `gunyah-wdt` (no el `qcom_wdt` de R-42, que es `=m` y no está cargado) y
   el kernel está compilado **sin** `SOFTLOCKUP_DETECTOR`, `HARDLOCKUP_DETECTOR`, `DETECT_HUNG_TASK` ni `WQ_WATCHDOG`.
2. **No es el primer cuelgue silencioso en 27 h.** El 27-oct a las 10:39 hubo otro igual (journal en seco, SoC vivo a ≈0,65 W, 57 min colgado, lo
   arrancó el dueño; `pstore` vacío). Entonces estaba cargado `uke_icc_sync.ko` (A1); **hoy no estaba** (`lsmod` y `modules-load.d` sin él, `uke_sync_nodrv=N`),
   así que A1 deja de ser el sospechoso único.
3. **La carga de compilación no es condición necesaria**: el cuelgue del 27-oct fue con pantalla apagada y CPU ≈2 %; el de hoy, con `cargo` al 42 % de CPU y 62 °C.
4. **El cuelgue ocurrió entre 13:30:05,8 (última fila rápida, con fsync) y ≈13:30:31** (la siguiente línea de `uke-touchd` ya no llegó a disco).
   Los 10 minutos previos son completamente normales: sin warnings, sin presión de memoria, sin PSI, sin throttling, 4,17 V.
5. **La firma `pureason=0x80100 pdreason=0x20` no sirve de prueba de nada**: es la que dejan los autorresets por hardware (24-oct 00:32, 14-sep) y, posiblemente,
   el reinicio manual del dueño (hipótesis: hoy el reset fue manual a las 15:16, 106 min después). Hay que preguntar cómo lo reinició.
6. El `0x800001` del arranque de 21:20 **no fue un cuelgue**: fue el reset con teclas para entrar en fastboot del flasheo #679 (NOTAS 27-oct 21:20).
7. De los ≈1000 avisos/errores del journal, **solo 4 familias son problemas reales**: (a) cuelgues silenciosos, (b) segfault de `quickshell` en el arranque
   (misma pila en 11 informes de crash, 6 días), (c) timeouts SPI/GPI del táctil (3 en 16 h, **sin relación con la carga**), (d) presión de memoria (OOM 00:13 con la swap llena; 188 MB libres a las 08:34).
8. Todo lo demás es ruido conocido y estable: avisos de overlay DT, device links, WARNING de `spmi-pmic-arb` en cada arranque, `gpiod_set_value` del wcd939x, Lucid PLL, Qt/locale C, text-input-v3, etc.
9. `uke-gestos-captura.service` "caído" **es un falso positivo**: unidad transitoria con `RuntimeMaxSec=1h` que acabó por `timeout` a las 00:54:34 (diseño).
10. Mejora nº 1 (riesgo nulo): sonda externa desde el PC (ping/TCP al tailnet cada 5 s) + que el dueño anote qué ve en pantalla en el siguiente cuelgue: separa "kernel muerto" de "kernel vivo con E/S atascada".
11. Mejora nº 2 (riesgo bajo, un reinicio): prueba controlada con `sysrq-b` para ver si `ramoops` (consola, 2 MiB) sobrevive a un reset; hoy `record_size=0` ⇒ no hay registros de panic.
12. Mejora nº 3 (riesgo medio): armar y **probar** `gunyah-wdt` con turno `sistema` y consola ACM leyendo, y compilar el siguiente kernel con los detectores de lockup/hung-task.

---------------------------------------------------------------------------------------------------

# 1. HALLAZGOS VERIFICADOS

## 1.1 Clasificación de errores y avisos (1015 líneas con prioridad ≤ warning en 16,7 h)

Conteo propio sobre `journal-2026-10-27.jsonl.gz` + `journal-2026-10-28.jsonl` (líneas con pri ≤ 4, 1015; las 3131 totales incluyen info del kernel).
Las líneas con fecha `1970-01-12` son de los primeros segundos de arranque (RTC aún sin fijar): son **del arranque 15:16, no de otro día** (el INFORME.md las cuenta como un día aparte).

| Familia | Líneas | Origen | ¿Real? | Cuándo / cuánto | Causa probable y evidencia |
|---|---|---|---|---|---|
| Qt "Detected locale C … not UTF-8" | 185 | `qmlimportscanner` 144, `rcc` 30, `uke-notes` 11 (uid 1001) | Ruido (de despliegue) | ráfagas al hacer `deploy.sh apply` de serpbar | Se lanzan por ssh/`runuser` sin `LANG`. El `uke-notes` vivo sí tiene `LANG=C.UTF-8`. |
| Qt Wayland `QWaylandTextInputv3::disableSurface … but 0x0 is focused` | 132 | `uke-notes` | Ruido (bug de Qt) | todo el periodo | Desajuste de foco text-input-v3 al cambiar de superficie (OSK). Sin efecto visible. |
| Kernel: `OF: overlay: WARNING: memory leak will occur if overlay removed` | 74 | kernel | Ruido (esperado) | 1 ráfaga por arranque (3–8 s) | Overlays DT aplicados en caliente (`uke_cam_*`, `uke_tapa`, audio, BT). Nunca se retiran. |
| `uke-notes: inotify_add_watch(/root) failed (Permission denied)` | 69 | `uke-notes` como uid 1001 | Real pero menor | 22:47→09:34, ráfagas de 3 al abrir un selector | Ver 1.5. **[H]** el `FolderListModel` del `FilePicker.qml` cuelga en `/` y `QFileSystemWatcher` intenta vigilar `/root`. |
| Kernel de arranque: `arm-scmi failed to setup channel protocol 0x10`, `arm-smmu … Failed to create device link`, `ufshcd MCQ`, `demura_region`, `va-macro #gpio-cells`, `soundwire din/dout-ports`, `qcom_q6v5_pas Handover`, `SANITY CHECK ID_AA64MMFR1`, `spmi pmic_arb … can't request region` | ≈83 | kernel | Ruido conocido | en cada arranque (y `scmi` también en cada reanudación: 11:08:06) | Constantes entre boots -4…0; el DT/ABL es el de la uke. No evolucionan. |
| Kernel WARNING `spmi-pmic-arb.c:316 pmic_arb_check_chnl_status_v1` (reg 0x3208, PMIC SID 0xd, error -5, `pmic-spmi 0-0d probe failed`) | 1/arranque | kernel | Ruido conocido (en cada arranque a 2,29 s) | `warn_count` +1 en cada boot | Segunda ruta SPMI (`c432000`) no sondea; la principal sí. **[H]** el PMIC SID 0xd no se usa. |
| Kernel WARNING `gpiolib.c:4037 gpiod_set_value` desde `wcd939x_probe` (×2) | 2/arranque | kernel | Ruido conocido | 21:20:54; boot 0 igual | Driver wcd939x llama la variante no-sleep sobre un `gpio_shared_proxy` que duerme. Inofensivo. |
| Kernel WARNING `dpu_crtc_debugfs_state_show` | 1 | kernel | **Descartar** | 10:23:59 | Lo provocó un `grep` sobre debugfs (dato del encargo). |
| Bluetooth: `hci0 0xfc00 tx timeout`, `Reading QCA version failed (-110)`, `unexpected event 0xfc48`, `RFCOMM … Protocol not supported`, `adv_monitor … NULL`, `avctp Refusing unexpected connect` | 22 | kernel/bluetoothd | Ruido conocido | 3 timeouts de `0xfc00` en el arranque 21:21, 1 en el 15:16; `0xfc48`/`adv_monitor` en la suspensión 11:08 | El módulo BT reintenta y acaba VERDE (`uke-bt-up.sh`, NOTAS 18–21-oct). Cuesta ≈20 s de arranque. Sin RFCOMM en el kernel: HFP no puede. |
| `bluetoothd: input-hog profile accept failed for 02:00:5e:00:00:xx` | 6 | bluetoothd | Ruido | 23:58:17, 11:08:07, 15:16:43/44 (al conectar) | Ese MAC es el **Xiaomi Focus Pen** (LAPIZ-20261018.md). BlueZ intenta aceptar el perfil HoG y se lo niega; el lápiz va por `uke-lapiz.service` (cliente BLE propio). Conectado y estable ahora (`Connected: yes`). |
| NM/ath11k/chrony/resolved: `Failed to set country regulatory -22`, `link timed out`, `Activation failed 'RED-EJEMPLO-3'`, `Spurious quick kickout`, `no selectable sources`, `degraded feature set` | 30 | NetworkManager, ath11k, chronyd, resolved | Real pero transitorio | 02:14:16–02:27:58 (2 caídas de Wi-Fi, ≈1 min cada una), y en cada suspensión/reanudación | Señal media −76,5 dBm, peor −84 (INFORME §5). `country regulatory -22` ocurre en cada suspensión. Nextcloud falló 2 veces (02:16 y 02:52) por esa red: es ruido derivado. |
| AT-SPI/secrets/dbus-broker: `Error retrieving accessibility bus`, `asked to register /org/freedesktop/secrets … already`, `Ignoring duplicate name` | 25 | `user@1001` | Ruido | al arrancar la sesión y al reiniciar la shell | `org.a11y.Bus` enmascarado (decisión del proyecto), `gnome-keyring` y `nextcloud` duplican `.service` de dbus. |
| `bluetoothd`/`kernel` en 1970-01-12 16:32:54 y `modprobe`/`systemd` (ordering cycle `swap.target`, `acpi_call` no existe, `sysctl kernel.sched_pelt_multiplier` no existe, `uke-root: recovering journal / Clearing orphaned inode` ×4) | ≈15 | systemd, e2fsck | Ruido conocido salvo fsck | arranque 15:16 | El **fsck** sí es consecuencia del cuelgue: recuperó el journal y borró 4 inodos huérfanos de uid 1001 (ficheros abiertos y sin enlace). Sin pérdida de metadatos. |
| **Segfault `quickshell`** | 1 coredump (+10 informes) | kernel/systemd-coredump | **REAL** | 27-oct 23:04:57 | Ver 1.4. |
| **SPI/GPI**: `spidev spi0.0 SPI transfer timed out`, `gpi a00000 CH STOP completion timeout ch0+ch1`, `spi_master … failed to transfer` | 22 (3 sucesos × 7 líneas + …) | kernel | **REAL (leve)** | 00:22:16, 05:57:03, 11:21:48 | Ver 1.3. |
| **OOM kernel**: `kswapd0 invoked oom-killer`, mató `steamwebhelper` | 14 líneas | kernel | **REAL** | 00:13:28 | Ver 1.6. |
| `uke-lapiz-registro-dueno.service: Failed … exit-code` | 1 | systemd | Menor | 1 vez | Servicio de captura del dueño; no analizado. |
| `uke-bootguard touch: intento marcado … / ok` | 12 | uke-bootguard | **Informativo** (prio 4 por diseño) | por arranque | No es error. |

Contadores del kernel: `warn_count` 3→4 (10:24, debugfs, descartar) y 1→3 en el arranque 15:16 (spmi + 2× gpiod). `oops_count` 0 y `rcu_stall_count` 0 en todo el periodo.
`uke-gestos-captura.service` en `caidas` durante 151 muestras: falso positivo (ver 1.5).

### Crítico (pri 2 = `crit`): 5 líneas
Todas son `systemd-coredump`: 1 `quickshell` (27-oct 23:04:57) y 4 `/tmp/app-estudio-prebuilt` / `ld-linux-aarch64.so.1` como root entre 15:24:54 y 15:25:55 de **hoy**
(sesión SSH `session-15`, `--version`, SEGV_MAPERR, cores de 5,6 KB). Es trabajo de otra sesión (binario prefabricado probado en la tablet) y no es del sistema.

## 1.2 El cuelgue de las 13:30

### Cronología (todas las fuentes)
| Hora | Evento | Fuente |
|---|---|---|
| 13:20:04–13:22:09 | tres sesiones ssh root desde `100.64.0.10` (PC); lanzan `cargo build --release -p app-estudio -j3` | journal `-b -1`; NOTAS 28-oct 15:16 |
| 13:23:04 | `rustc` 2,16 GB RSS; `earlyoom` ve 2426 MiB disponibles, swap 69 % libre | lento 13:23, earlyoom |
| 13:24:04 en adelante | CPU 42–45 % constante; núcleos 3–6 al 55–85 %, policy3 a 2073 MHz; 6–7 W; load1 3,0–3,5 | rapido |
| 13:25:36–13:28:48 | `hypridle` "Idled … Ignoring, inhibit locks: 1"; resumido 13:26:47 y 13:28:48 (alguien tocó la pantalla) | journal |
| 13:26:27/13:29:37 | Nextcloud sync OK (2,1 s y 1,4 s) cada 3 min | journal |
| 13:28:05 | lento: `rustc` 809 MB, `claude-desktop` 912 MB, `quickshell` 356 MB; DDR a 4224 MHz; RAM disponible 3,6 GB | lento |
| 13:30:01,28 | **última línea del journal** (`uke-touchd` rutinario) | journal `-b -1` |
| 13:30:05,8 | **última fila del registro** (fsync por línea): 84,85 %, 6,06 W, CPU 42 %, 61 °C el máximo (cpuss-1), `enfr`=0 en las 5 zonas, PSI 0, libre 2005 MB, swap 1440 MB, io_ms normal | rapido |
| 13:30:31 (esperado) | la línea de `uke-touchd` de las :31 **no llegó a disco** | journal |
| 13:30:35,8 (esperado) | la fila siguiente del registro **no existe** ⇒ cuelgue en [13:30:05,8, 13:30:35,8) | rapido |
| 13:30–15:16 | batería 84,85 → 65,83 %: **19,0 puntos / 106 min ≈ 950 mA ≈ 3,9 W medios** (≈1,68 Ah sobre 8,85 Ah). Cargador 0, `Discharging` | rapido, eventos |
| 15:16:15 | arranque nuevo; `pureason=0x80100 pdreason=0x20`; fsck recupera journal, 4 inodos huérfanos | eventos, `last -x`, journal |

`journalctl -b -1 -k --since 12:30` vacío (dato del encargo): el último mensaje de kernel es `fs19xx-codec: amps parados` a las 12:01:25.
No hay en ningún sitio: oops, BUG, WARNING, rcu stall, hung task, OOM, `ufshcd`, `hangcheck`, `gpu fault`, SMMU fault ni SError.

### Lo que el registro NO puede decir (limitaciones propias)
- El volcado `journal-*.jsonl` del registro se hace **cada 10 min** y solo con prioridad ≤ warning (+kernel): **su última línea de ese boot es de las 12:01:25**. Los 10 min
  previos al cuelgue solo se pudieron reconstruir con `journalctl -b -1` en la tablet (el journal del sistema sí llegó a las 13:30:01).
- El `journald` del experimento sincroniza cada 1 min y el fsync del registro es por línea: por eso la fila rápida (13:30:05,8) es más tardía que la última línea de journal (13:30:01,3).
- La resolución es de 30 s; no hay forma de saber si fue una congelación instantánea o una degradación.

## 1.3 SPI/GPI (táctil NT36532)

- `spi0.0` = **NT36532** (`NVT-ts-spi`, driver `spidev`; `/sys/bus/spi/devices/spi0.0 -> …/ac0000.qcom,qupv3_0_geni_se/a90000.spi/spi_master/spi0`), abierto por
  `uke-touchd` (60 Hz × 2 lecturas; IRQ `uke-touch` 120/s y `gpi-dma` 122/s, que es toda la actividad de `gpi a00000`).
- 3 sucesos en el arranque `ba76d33f`: **00:22:16, 05:57:03, 11:21:48**; cada uno = `SPI transfer timed out` → `CH STOP completion timeout` canal 0 **y** 1 → `Error with cmd:CH STOP ret:-5` →
  `failed to transfer one message` → `uke-touchd: SPI TimeoutError(110) (1 seguidos): se reintenta`. En cada uno `touchd` se recuperó a la primera. Intervalo ≈5,5 h (20087 s y 19485 s).
  Por arranque (`journalctl -k` en la tablet): boot -3: 1; **-2: 0**; **-1: 3**; boot 0: 0 (hasta ahora, 22 min). NOTAS 27-oct (21:20) cita 12 en el -2 del momento (25–27 oct).
- **Hipótesis "relación con la carga de CPU" (NOTAS 27-oct 21:20): refutada con estos datos.** En los tres sucesos CPU total 4,4–8,1 %, load1 0,5–1,2, tmáx 37–39 °C, `psi_cpu` ≈1 %, pantalla encendida; ninguno
  durante compilaciones. El suceso 11:21:48 ocurrió 13 min tras una suspensión de 2 s (11:08), el de 05:57 y el de 00:22 sin suspensión cerca.
- Causa probable **[H]**: el GSI/GPI no confirma el `CH STOP` del canal SPI (completion de DMA perdida). Sin información de `spi-geni-qcom`/`gpi` en debug no se puede ir más allá.
  Impacto: ≈1,3 s sin táctil cada 5,5 h; sin relación aparente con los cuelgues (los 2 cuelgues no están precedidos de ningún SPI timeout en la hora anterior; 00:22/05:57/11:21 son otras horas).

## 1.4 Coredump de `quickshell` (27-oct 23:04:57)

- `coredumpctl info quickshell`: PID 82389, `SIGSEGV si_code=SI_TKILL` (lo relanza su propio manejador), Boot ba76d33f, unidad `wayland-wm@hyprland.desktop.service`, core de 6,9 MB **presente**.
- Informe propio de quickshell (`/home/omarchy/.cache/quickshell/crashes/qer18o6lnt/report.txt`, `Quickshell 0.3.2 rev 2b4501a2`, Qt 6.12.0):
  ```
  #1 comparesEqual(QDir const&, QDir const&)   libQt6Core
  #2..#5 /usr/bin/quickshell (+0x34c757)
  #7 QQmlTypeLoader::interceptUrl(...)  → #13 QtObject::createComponent(...)  (desde JS de la shell)
  ```
  Es decir, el SEGV está en **el interceptor de URLs de quickshell durante la carga de QML**, comparando dos `QDir`.
- **Misma pila (`comparesEqual(QDir…)`, offset +0x34c757) en 11 de los 13 informes** de `~/.cache/quickshell/crashes/` (22-oct 22:20, 23-oct ×2, 24-oct 01:13, 26-oct ×6, 27-oct 23:04). Los 2 de 20-oct no la tienen.
  Los 6 coredumps de quickshell listados por `coredumpctl` el 26-oct (00:18, 01:44, 01:46, 11:00, 11:24, 12:04) y el de hoy son el mismo fallo.
- Cronología del 27-oct: 23:04:56 `omarchy-shell[77464]: Exiting due to IPC request` (reinicio deliberado de la shell por una sesión de trabajo), `omarchy-shell[82178]: Launching config…`, y a los **≈1 s**, en pleno
  `qmlscanner` del plugin `USUARIO.serpbar`, el SEGV. El supervisor lo relanzó y a las 23:05:01 ya estaba cargando de nuevo (`omarchy-shell[82426]`). Fue **un fallo al arrancar**, no en régimen.
- **[H] condición de carrera** entre el hilo del cargador QML (interceptUrl) y el hilo principal que modifica/mueve un `QDir` (los avisos `Module path … is outside of the config folder` apuntan a que el plugin
  `USUARIO.serpbar` se carga desde `~/.config/omarchy/plugins/` y no desde la carpeta de config). Más probable cuando la CPU está cargada. `quickshell` está en `IgnorePkg`, no se puede actualizar sin romper `uke-hold`.
- Efecto en usuario: la barra desaparece unos segundos al reiniciar la shell; no afecta al resto.
- Hoy a las 15:16 (arranque) no hubo ningún crash de quickshell; el último informe es el de las 23:04:57.

## 1.5 `uke-gestos-captura.service`, `uke-notes` y otros

- **`uke-gestos-captura.service`**: no es un fallo. `journalctl -b -1`:
  `23:54:34 Started captura pasiva gestos (sesion gestos-cerrar, 1 h)` → `00:54:34 uke-gestos-captura.service: Service reached runtime time limit … Failed with result 'timeout'` (CPU 1,36 s, 15 MB).
  Es una unidad transitoria (`systemd-run --user -p RuntimeMaxSec=3600`) que **acaba "failed" por diseño** y queda en la lista hasta `reset-failed`. En el arranque 0 `systemctl --user` responde `could not be found`.
  Eso es lo que el registrador contó 151 veces en `caidas`.
- **`uke-notes inotify_add_watch(/root)`** (69 líneas, uid 1001): el proceso vivo tiene `HOME=/home/omarchy`, `LANG=C.UTF-8`, cwd `/home/omarchy`; no es el HOME. El `FilePicker.qml` de uke-notes
  (`Projects/uke-notes/pkg/src/notas-nueva-0.2.1/uke-app/qml/components/FilePicker.qml`, sustituto del `FileDialog`) navega hasta `/`. **[H]** al listar `/`, `FolderListModel`/`QFileSystemWatcher` intenta vigilar `/root` (700). Ráfagas de 3.
- **`uke-nextcloud-sync`** falló 2 veces (02:16:36, 02:52:29) coincidiendo con las caídas de Wi-Fi (02:14:31 y 02:26:58 `link timed out`): consecuencia de la red.

## 1.6 Presión de memoria (real)

- **00:13:28 OOM del kernel**: `kswapd0 invoked oom-killer`, `Free swap = 104 kB`, mató `steamwebhelper` (oom_score_adj 300). Memoria disponible 2672 → 865 MB en 30 s, swap 2471 → 3398 MB (+0,9 GB), `libre_mb` 111.
  En ese momento `chromium` 1,18 GB, `steamwebhelper` 0,68 GB, `python` 0,53 GB, `uke-notes` 0,35 GB, `app-estudio` 0,21 GB. **`earlyoom` (pid 618) no llegó antes** (ráfaga de ≈1,9 GB en <30 s, con la swap casi llena).
- **08:32–08:34**: `cc1plus` 1,6 GB (compilación `cmake` en la tablet, regla 6) ⇒ disponible 188 MB a las 08:34:14, PSI mem 4,5 %. Sin OOM.
- **13:23**: `rustc` 2,16 GB (pico 3,0 GB en el periodo). Sin OOM.
- Hoy a las 15:16 vuelve a haber compilación en marcha (la misma `cargo build`).

## 1.7 Qué había (y qué no) para cazar un cuelgue — evidencia en vivo

| Mecanismo | Estado | Evidencia |
|---|---|---|
| Watchdog HW | **Desarmado**. Existe `/dev/watchdog0` = `gunyah-wdt` (`/sys/class/watchdog/watchdog0/device -> /sys/devices/platform/gunyah-wdt`). `CONFIG_QCOM_WDT=m` y no cargado; `CONFIG_GUNYAH_WATCHDOG=y`; `CONFIG_WATCHDOG_SYSFS` off ⇒ no hay `state/timeout` en sysfs | `systemctl show -p RuntimeWatchdogUSec` → `0`; `/etc/systemd/system.conf` con todo comentado; `for p in /proc/[0-9]*; … fd | grep watchdog` → sin titulares |
| Detectores de bloqueo | **Compilados fuera**: `# CONFIG_SOFTLOCKUP_DETECTOR`, `# CONFIG_HARDLOCKUP_DETECTOR` (solo `HAVE_HARDLOCKUP_DETECTOR_BUDDY=y`), `# CONFIG_DETECT_HUNG_TASK`, `# CONFIG_WQ_WATCHDOG`, `CONFIG_PANIC_TIMEOUT=0` | `/proc/config.gz`; `/proc/sys/kernel/{watchdog,softlockup_panic,hung_task_*}` no existen |
| RCU stall | Activo: `RCU_CPU_STALL_TIMEOUT=21`, `kernel.panic_on_rcu_stall=1`, `panic=10` | cmdline y config. **No se disparó** (`rcu_stall_count=0`) |
| `pstore/ramoops` | Montado (`/sys/fs/pstore`), región `0xa7000000` 4 MiB, `console_size=2097152 pmsg_size=2097152 **record_size=0** ecc=0 mem_type=2 dump_oops=-1 max_reason=2`; consola de pstore activada (`printk: legacy console [ramoops-1] enabled`) | `/sys/module/ramoops/parameters/*`; `dmesg`: "X9COLD fin: **0 ficheros de pstore leídos**" |
| `mtdoops/block2mtd` | **Inerte**: la cmdline trae `block2mtd.block2mtd=/dev/block/by-name/oops …`, pero `CONFIG_MTD_OOPS` no está y `/dev/block/by-name/oops` no existe | cmdline Android heredada |
| Consola ACM/`ttyGS0` | Solo si hay cable al PC y un lector. Con la tablet en batería no hay | `usb=0` en `eventos.jsonl` |
| Volcado persistente | El `S136` de `ukeinit` vuelca el log a `sda30` **solo durante el initramfs** ("volcado justo antes del switch_root" a 1,46 s). `sda30 ("rescue", 128 M)` guarda `forklog-*.txt` de 1970 | `dmesg`, `debugfs -R "ls -l /" /dev/sda30` |
| `ukeinit-arch` K62b (build/init) | Contiene un "watchdog armado 12 s" (líneas 252-257) **con un fallo de diseño**: `echo V > /dev/watchdog0` abre, escribe el carácter mágico y cierra cada 5 s ⇒ el cierre mágico **lo para**. Y en el `dmesg` vivo no hay ninguno de sus `say` (sí los de `S136`) | `build/init/ukeinit-arch`; `dmesg | grep -i "watchdog armado"` vacío |
| Hallazgo previo | GPU-SENEMOS-20261017.md: "la tablet no tiene watchdog armado" | doc |

⇒ **Un cuelgue total no puede producir ni panic, ni pstore, ni reset automático con la configuración actual.** Solo un reset de hardware autónomo (lo que pasó el 24-oct 00:32 y el 14-sep) lo reinicia.

## 1.8 Cuelgues silenciosos previos (de `last -x`, NOTAS y ledger)

| Fecha | Boot | Duración / síntoma | pureason/pdreason | Observaciones |
|---|---|---|---|---|
| 14-sep 03:43 | — | reinicio solo; journal acaba en `Stopping User Manager` | `0x80100` | NOTAS-2026-09:504 |
| 23-oct 18:06→ y 18:35/18:38 | v8a/b | `last -x` "crash" ×3 (también arranques en 2 min) | — | no analizado |
| **24-oct 00:32** | v8b | `a6xx_irq … gpu fault ring 0 … hangcheck recover!` a las 00:31:47 (Firefox, `iova=0`); journal corta 00:32:12; **arrancó solo a 00:32:47** | **`0x80100 / 0x20`** | RAM-OPTIM-LOGS-20261023:293. pstore vacío; consola ACM no capturó |
| **27-oct 10:39** | v8c (`ouke8`) | journal en seco a las 10:38:40; **colgada 57 min** (94,72→93,11 %, ≈0,65 W: SoC vivo); lo arrancó el dueño 11:36:53; pantalla apagada, CPU 2 %; **`uke_icc_sync.ko` cargado desde 09:28** | `0x80001 / 0x80` | NOTAS-2026-10:5266–5277 |
| **28-oct 13:30** | v8d (`ouke9`) | ver 1.2; **106 min**; **sin A1** | `0x80100 / 0x20` | este informe |

Ledger/proyecto hermano: `0x80100` "reset duro" tras **silencio** en L46/L47 (FLASH-LEDGER:12986, 11574), tras un volcado de regmap MMIO del operador (13295: SError + reset PMIC); `0x80110` coherente con WDT (12215, cuando `ukeinit` armaba el watchdog);
diccionario consolidado: `reboot`/`reboot -f` = `0x80001`, fastboot = `0x800001`, panic = `0x80011`. `pdreason=0x2` no discrimina (LECCIONES:613 y NOTAS:1135). **No hay diccionario fiable de `0x80100`/`pdreason=0x20`**; solo que aparece con (a) resets duros autónomos y (b) cuelgues
rearrancados.

### Qué NO es 0x800001 del arranque de 21:20
`eventos.jsonl` marca `anterior_limpio:false` con `pureason=0x800001`, **pero** el boot anterior (`e60f0680`) acaba a las 21:18:02: es el flasheo #679 (NOTAS 27-oct 21:20: "arranque anterior (21:17, reset con teclas para fastboot) detectado como «no limpio»";
ledger #679: fastboot 21:18:17). No es un cuelgue; el registrador lo clasificó mal por diseño (no sabe de flasheos).

---------------------------------------------------------------------------------------------------

# 2. HIPÓTESIS (todas **[H]**, con la evidencia que las separaría)

Hechos que cualquier hipótesis debe cubrir: (i) dos cuelgues silenciosos en 27 h con firmas de carga distintas; (ii) kernel mudo ≥ 30 s antes (nada en `-k`), sin RCU stall;
(iii) batería drenando a ritmo medio (3,9 W hoy; 0,65 W el 27-oct), no a cero; (iv) ningún reset autónomo en 106/57 min; (v) 4,17 V, 61 °C, sin throttling, memoria sana.

| # | Hipótesis | A favor | En contra | Evidencia que la separaría |
|---|---|---|---|---|
| H1 | **Bloqueo del fabric/bus SoC** (todos los núcleos atascados en un acceso a un dominio sin reloj/energía o con voto de ICC erróneo). Sin watchdog y sin NMI nada lo ve | Firma "silencio → reset duro" del proyecto hermano (L46/L47, SMMU/GDSC); `pd_ignore_unused`, `clk_ignore_unused`, `regulator_ignore_unused`; sin SError (arm64 entregaría un aborto externo como SIGBUS/oops, LECCIONES:35); sin RCU stall (si todos los núcleos están parados, nadie detecta) | Sin conexión específica con la hora ni con una operación concreta | **Sonda externa**: si no responde ping/TCP/ARP desde el PC ⇒ H1/H5; y **¿pantalla congelada con imagen?** (el DPU sigue escaneando el último frame aunque la CPU esté parada) |
| H2 | **Bloqueo de la E/S a UFS/sda32**: userspace y journald se quedan en `D`, la red y el kernel siguen vivos; sin `DETECT_HUNG_TASK` nadie lo avisa; mensajes en `dmesg` pero no en disco | 27-oct 10:39: SoC vivo a 0,65 W; el registro y el journal se detienen a la vez; hoy había ≈27 GiB/día de escritura y `cargo` escribiendo mucho a `/root/tutor-rs-target` | Ningún `ufshcd_*` previo; PSI io 0 en 13:30:05 | Sonda externa: **responde a ping y a SYN** pero no al banner ssh ⇒ H2; con ACM leyendo habrá `ufshcd`/timeouts |
| H3 | **Estado de bajo consumo del cluster (cpuidle `*-cluster*`, PSCI OSI)** no sale (despertar perdido). Estados disponibles: `WFI`, `silver-c3`/`gold-c3`/`gold-plus-c3`, `*-cluster*` (latencia 1,3–1,85 ms) | `cpuidle.governor=teo`, usos recientes de los `*-cluster*` por miles; hang 1 con CPU en reposo | Hang 2 con CPU 42 % (aunque núcleos 0-2/7 sí duermen) | **Bisecar**: deshabilitar `state2` (y `state1`) en todos los núcleos 24–48 h (sysfs, reversible); si los cuelgues desaparecen ⇒ H3 |
| H4 | **Bug del kernel `senemos`/overlays DT/CMA** (mm/slab corrupción ⇒ cuelgue sin traza) | Kernel propio, `PREEMPT(full)`, `Tainted: S` (CPU_OUT_OF_SPEC), módulos OOT (`uke_tapa`); el 27-oct era v8c (ouke8) y hoy v8d ⇒ no es nuevo de v8d | Habría trazas más a menudo | Detectores compilados + panic; un cuelgue capturado con lockup detector |
| H5 | **Secure/hypervisor** (Gunyah/TZ/XBL: el hipervisor para la VM de Linux, p.ej. un fallo de un SMC) | Linux corre bajo `gunyah_hyp_region`; el watchdog es de Gunyah; hang 24-oct acabó en reset PMIC | Ningún SMC raro conocido | Si el reset autónomo llega en 24-oct pero no hoy, **un watchdog de Gunyah** armado lo mostraría |
| H6 | **A1 (`uke_icc_sync`)** | El hang 27-oct con el módulo cargado | **Hoy no estaba cargado** (`lsmod` sin él, sin `modules-load`, `uke_sync_nodrv=N`) | Ya refutada como causa *única*; sí podría agravar |
| H7 | **Compilación en la tablet (carga/térmica)** | hoy `cargo` 42 % CPU | el 27-oct no hubo carga; 62 °C; sin throttling; 4,17 V | Refutada como necesaria; **[H]** puede aumentar la tasa |
| H8 | **Brownout/PMIC** | `pureason` 0x80100 aparece con resets PMIC | Tensión 4,17 V/1,5 A estable, batería 85 % | Telemetría de bajada de rail: no hay |

**Importante sobre `0x80100`**: hoy no puede atribuirse al cuelgue. Si el cuelgue duró 106 min y el reinicio fue manual (hipótesis, pregunta abierta al dueño), la firma puede describir el **método de reinicio**, no la causa.
Discriminar con una prueba barata y reversible: reiniciar a propósito de las dos formas (pulsación larga de encendido; y pulsación larga + volumen) y anotar `pureason/pdreason` del siguiente arranque.

## 2.1 ¿Por qué no actuó el watchdog (R-42)?
Respuesta verificada: **porque no había ninguno armado** (sección 1.7). R-42 (REFUTADO.md:134) era el watchdog APSS `qcom_wdt` en `0x17c10000`, mal configurado en el DT del proyecto hermano (bucle de reinicios);
esa pieza **no está** en este kernel (`QCOM_WDT=m`, no cargado). Lo que sí aparece es `gunyah-wdt`, de una vía distinta (SMC a Gunyah) que nadie ha probado en la uke:
- No consta que arme (hay que abrir `/dev/watchdog0`),
- No consta que **reinicie** (puede que el hipervisor lo ignore),
- `systemd` no lo toca (`RuntimeWatchdogSec` por defecto).
`CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y` solo ayuda si el watchdog ya corre al arrancar, que no es el caso. Y el watchdog "arrancable" del `ukeinit-arch` (K62b) está mal diseñado (cierre mágico) y no está en la imagen viva.
**Aviso**: un watchdog solo convierte el cuelgue en reset (≈10–30 s); no explica la causa, y R-42 muestra que uno mal configurado es peor que ninguno.

---------------------------------------------------------------------------------------------------

# 3. MEJORAS PROPUESTAS (ordenadas por beneficio/riesgo)

Leyenda: B = beneficio, R = riesgo, T = turno necesario (`uke-turno`), F = flash.

| # | Mejora | B | R | Cómo (concreto) | T/F |
|---|---|---|---|---|---|
| 1 | **Sonda externa de latido desde el PC** durante todo el experimento: ping ICMP + `nc -z uke 22` + lectura del banner ssh cada 5 s, con marca de tiempo, a un fichero | Alto | Nulo | `while :; do date +%s.%N; ping -c1 -W1 uke; timeout 2 nc -w1 uke 22 </dev/null | head -c20; sleep 5; done >> hb.log` desde el PC (tailnet 100.64.0.3 o RNDIS 192.168.42.129). Distingue H1/H5 (todo mudo) de H2 (kernel vivo) y acota el cuelgue a 5 s | No |
| 2 | **Protocolo del dueño en el próximo cuelgue** (30 s): ¿imagen congelada o negra? ¿táctil responde? ¿el LED de carga? ¿cómo lo reinició (qué teclas, cuánto)? **antes de reiniciar**, probar ping/ssh desde el PC | Alto | Nulo | Anotar con `uke-registro marca` después; añadir las preguntas a `deploy/registro/README.md` | No |
| 3 | **Registrador**: (a) copiar el journal del sistema con `journalctl -f` en streaming + fsync (o cada 30 s) en vez de cada 10 min; (b) fila de latido cada 5 s (loadavg, `/proc/interrupts` total, `nr_running`), no cada 30 s; (c) volcar `dmesg -w` a fichero con fsync; (d) saber de flasheos/`fastboot` para no marcar un reset de fastboot como cuelgue; (e) marcar `reanuda` también para suspensiones < 5 s (hoy faltó la de 11:08 de 2 s); (f) fechar por `_BOOT_ID`+monotónico para no crear el "día 1970-01-12" | Alto | Bajo (solo `deploy/registro`) | Sí (`sistema`) | No |
| 4 | **Prueba de `ramoops` con `sysrq-b`**: `sync; echo b > /proc/sysrq-trigger` y al arrancar ver `/sys/fs/pstore/console-ramoops-0`. Si el consola sobrevive a un warm reset, **ya hay caja negra** para cualquier reset que conserve DRAM. Si no (LECCIONES R-10: "pstore vacío incluso desde el recovery"), descartar `ramoops` | Alto | Bajo (1 reinicio, sin flash; consume 1 contador de arranque, `uke-boot-ok` a los 90 s lo repone) | Sí (`sistema`) | No |
| 5 | **Bisecar cpuidle (H3)**: `for c in /sys/devices/system/cpu/cpu*/cpuidle/state[12]/disable; do echo 1 > $c; done` 24–48 h y comparar nº de cuelgues. Coste: batería. Revertir con 0 o al reiniciar | Medio-Alto | Bajo (reversible, no persistente) | Sí (`sistema`) | No |
| 6 | **Ruido que limpiar ya** (cero riesgo): (a) `LANG=C.UTF-8` en los despliegues ssh/`runuser` de serpbar y uke-notes (−185 líneas); (b) `systemctl --user reset-failed uke-gestos-captura.service` / lanzar las transitorias con `--collect` (así no quedan "failed"); (c) filtrar en el analizador `disableSurface`, `OF: overlay WARNING`, `AT-SPI` y el WARNING de `spmi`; (d) el analizador debe separar ruido de arranque (primeros 60 s) | Medio | Nulo | Parcial | No |
| 7 | **Probar `gunyah-wdt`** (en vez de `qcom_wdt`): script de prueba que abra `/dev/watchdog0`, `WDIOC_SETTIMEOUT` 30 s, ping 60 s, **deje de acariciar sin cerrar** y mida si hay reset ≤ 30 s; consola ACM + vigía leyendo, cargador de pared, batería ≥ 3700 mV. Si resetea, activar `RuntimeWatchdogSec=60`, `RebootWatchdogSec=…` en un drop-in | Alto (cierra el hueco de R-42) | **Medio**: R-42 (bucle de reinicios si el WDT muerde sin que nadie acaricie; coste de contadores de slot) | Sí (`sistema`+`pantalla` si hace falta) | No (runtime) |
| 8 | **Detectores en el siguiente kernel (v8e)**: `SOFTLOCKUP_DETECTOR` + `BOOTPARAM_SOFTLOCKUP_PANIC`, `HARDLOCKUP_DETECTOR` (buddy o perf si hay NMI pseudo-GIC: `irqchip.gicv3_pseudo_nmi=1`), `DETECT_HUNG_TASK` + `BOOTPARAM_HUNG_TASK_PANIC`, `WQ_WATCHDOG`, `PANIC_TIMEOUT=10`. Convierten H2 y cuelgues parciales en panic+pstore | Alto | Medio (un flash; ≤ 2 escrituras/día; gate normal) | Sí (flash con presupuesto) | **Sí** |
| 9 | **Arreglar `ramoops` para guardar panic**: hoy `console_size=2 MiB + pmsg_size=2 MiB = 4 MiB`, `record_size=0` ⇒ no se guardan records de oops/panic (`max_reason=2`); `pmsg` no está compilado. Poner `record_size=0x20000`, `pmsg_size=0` (DT o `ramoops.*` en cmdline; **comprobar** si el valor del DT manda sobre el parámetro de módulo) | Medio | Medio (dtbo o boot.img; gate `fdtoverlay`) | Sí | **Sí** |
| 10 | **Limpiar cmdline** de `block2mtd`/`mtdoops` (inertes: `CONFIG_MTD_OOPS` off) y `bootconfig` (`CONFIG_BOOT_CONFIG` off, aviso al arrancar) | Bajo | Bajo | Sí | Con el flash de #8 |
| 11 | **`quickshell` (carrera en `interceptUrl`)**: no reiniciar la shell mientras la anterior sigue saliendo (esperar a que muera el pid antes de relanzar en `deploy.sh`/`omarchy-restart-shell`); probar a colocar el plugin dentro de la carpeta de config; abrir un informe upstream con 2-3 de los 11 `report.txt` (misma pila, `Quickshell 0.3.2 2b4501a2`, Qt 6.12.0). No tocar el paquete (en `IgnorePkg`) | Medio | Bajo | Sí (`pantalla`) | No |
| 12 | **Presión de memoria**: subir el umbral de `earlyoom` para la swap (p. ej. `-S 15`) y/o subir `vm.min_free_kbytes`; y, sobre todo, **no compilar en la tablet** (regla 6): cc1plus 1,6 GB y rustc 3 GB provocan 188 MB libres y casi OOM | Medio | Bajo | Sí (`sistema`) | No |
| 13 | **`uke-notes`**: limitar el `FilePicker` a `$HOME` o excluir `/root`; filtrar `disableSurface` | Bajo | Nulo | No | No |
| 14 | **SPI/GPI**: no tocar. Impacto de 1,3 s cada 5,5 h; la solución sería en `gpi`/DT del SPI (otro proyecto). Si se quiere, medir el `rate` en la próxima semana: 1 suceso/5,5 h es un buen contador | Bajo | — | — | — |

### Orden recomendado
1 → 2 → 6 (hoy, sin riesgo) → 3 → 4 (una vez, con un reinicio) → 5 (soak 24–48 h con la sonda 1 corriendo) → 7 (con presupuesto de operación) → 8+9+10 (un flash conjunto cuando haya hipótesis de dónde).
**No hacer**: leer debugfs/MMIO, activar `uke_sync_nodrv`, repetir un cuarto ciclo sobre una hipótesis (regla «techo de 3 ciclos»), ni dejar un watchdog sin probar activado en el `systemd` de producción.

---------------------------------------------------------------------------------------------------

## Anexo: hechos medidos usados (para reproducir)

- `lsmod | grep icc` → nada; `cat /sys/module/icc_core/parameters/uke_sync_nodrv` → `N`.
- `ls /sys/class/watchdog` → `watchdog0`; `readlink -f …/device` → `/sys/devices/platform/gunyah-wdt`; `systemctl show -p RuntimeWatchdogUSec` → `0`.
- `zcat /proc/config.gz | grep -E "LOCKUP|HUNG|WQ_WATCHDOG|QCOM_WDT|GUNYAH_WATCHDOG|PSTORE|MTD_OOPS"`.
- `cat /sys/module/ramoops/parameters/*` → `console_size=2097152 pmsg_size=2097152 record_size=0 mem_size=4194304 mem_address=2801795072 mem_type=2`.
- `coredumpctl list`; `coredumpctl info quickshell`; `/home/omarchy/.cache/quickshell/crashes/*/report.txt`.
- `journalctl -b N -k` recuento por mensaje: SPI timeouts boot -3:1, -2:0, -1:3, 0:0; `Lucid PLL latch failed` en 4 de 5 arranques (ruido de arranque de la GMU).
- `last -x -F` (marcas `crash` del 23, 24 y 27-oct).
- Batería: `charge_uah` 7509000 a 84,85 % (13:30:05); primera lectura del arranque 15:16: 65,83 %.
- Sin tocar: `/sys/kernel/debug`, servicios, paquetes, ficheros del repo.
