# RAM, rendimiento y logs de la uke — 23-oct-2026 01:40–02:00

Sesión `ram-optim`. Todo lo de abajo se midió **en solo lectura** por SSH (Tailscale), con la tablet en el kernel **v7** (`#7 SMP PREEMPT 2026-10-21`, `cpuidle.governor=teo audit=0`), uptime 2 h 08 min, cargando por USB, perfil `power-saver`, panel a 120 Hz y brillo al 5 %.
Cambios en la tablet: **solo zram** (§6), aplicado a las 01:57 con el OK del dueño y turno de sistema. Todo lo demás de §4 sigue pendiente.
Revisión de logs: la hizo un subagente en paralelo y yo verifiqué los hallazgos graves. El detalle está en `RAM-OPTIM-LOGS-20261023-anexo-logs.md`.

> ⚠️ Una medida contaminada: mientras medí, `plugins-tablet` tenía el turno de pantalla y estaba midiendo la serpbar. Quickshell se reiniciaba cada pocos segundos con trazas de depuración, y Hyprland iba al 48 %. La CPU de este momento **no es la de reposo**. Para el reposo uso el CSV de `uke-bateria-log` (§3).

## 1. Logs: hallazgos por gravedad

| # | Hallazgo | Evidencia (medida 23-oct) | Causa probable | Propuesta |
|---|---|---|---|---|
| 1 | **El rootfs vuelve a estar corrupto y no tiene journal** | `dumpe2fs -h /dev/sda32`: `Filesystem state: not clean with errors`, `FS Error count: 10`, primer error 22-oct 23:35:04 (`__ext4_new_inode:1289 … doubly allocated?`, `mb_free_blocks … block bitmap corrupt`), último 23-oct 00:42:38 (`ext4_free_inode:363: Corrupt filesystem`). Las features **no incluyen `has_journal`** (ni `extent` ni `flex_bg`). Montado `rw,relatime,norecovery` y con el aviso `mounting unchecked fs` en cada arranque. `systemd-fsck-root` nunca corre porque `/` ya llega rw (`ConditionPathIsReadWrite=!/ was not met`) | El fsck del 21-oct dejó el disco limpio, pero no se le añadió journal. Desde entonces ha habido varios apagados sin sync: el `poweroff` de las 18:58, el arranque -2, que murió en 1 s, y el flash de v7. Sin journal, cada corte vuelve a corromper el disco. **Hipótesis**: la «copia del `.so` corrupta» de gtk2, que se atribuyó a un fallo del kernel, puede ser esto mismo | **Lo más urgente.** Hace falta una ventana contigo: backup, `e2fsck -fy` en frío (el procedimiento del 21-oct, §6 de `OPTIMIZACION-20261020.md`) y después `tune2fs -O has_journal` (y quitar `norecovery`). A medio plazo, un `e2fsck -p` en el initramfs antes de montar rw. Es un cambio de arranque, así que se lo propongo al dueño y no lo he hecho |
| 2 | **Inundación del journal por omarchy-shell** | 55 130 líneas en 30 min (~30/s) de 59 146 en total: `Local plugin changed, reloading: USUARIO.serpbar` 5 760 veces en 10 min, trazas `qt.scenegraph.time.renderloop`, `WAYLAND_DEBUG` (`wl_surface.commit`…), 746 avisos de `BarModule.qml` y 112 `QQmlVMEMetaObject: Internal error` | La instrumentación de `plugins-tablet` (medición de la serpbar). La recarga a ~10/s parece un bucle de inotify (**hipótesis**). Con `SystemMaxUse=150M` el journal rota en horas: **ya no quedan los arranques anteriores al 22-oct 15:46** (el D-Bus de las 03:50 y el oops de las 12:31 han desaparecido del journal) | Ya avisé a `plugins-tablet`. Propuesta para ti: subir `SystemMaxUse` a 500M. Hay 94 G libres y se conserva el historial de varios días. Es reversible |
| 3 | **Cliente de Nextcloud en bucle de login** | `nextcloud.log` creció 4,5 MB en 75 min con `login/v2/poll - server replied: Not Found (404)` en bucle. Usa 10–22 % de CPU (7:33 min de CPU en 70 min). Además hay 3 coredumps (00:12, 00:25, 00:31), pero son lanzamientos desde SSH sin display, no fallos reales | El login por navegador (Login Flow v2) nunca se completó (Firefox sigue abierto en «Nextcloud») y el cliente sondea sin parar | Decides tú: terminar el login en Firefox o cerrar el cliente. La sync de apuntes no lo necesita (usa `notas`) |
| 4 | **zram no carga en v7** | `modprobe zram` → `Exec format error`. En el dmesg del arranque: `zstd_compress: exports duplicate symbol zstd_cctx_set_param (owned by kernel)` | v7 compila zstd **dentro** del kernel (`CONFIG_ZSTD_COMPRESS=y`, `CRYPTO_ZSTD=y`), pero quedaron **2 `.ko` huérfanos de v6** (fecha 19-oct): `kernel/lib/zstd/zstd_compress.ko` y `kernel/crypto/zstd.ko`. Son los 2 únicos `.ko` anteriores a la instalación de v7 (de 1 136). `depmod` hace que zram dependa de ellos. `--post-modules` extrae el tar encima del árbol sin borrar lo viejo | §4: `zram/deploy.sh huerfanos` y luego `apply`. Para el script de flash, que `--post-modules` borre los `.ko` que no vengan en el tar |
| 5 | `shadow.service` fallido | `pwck`/`grpck`: no hay entrada en `/etc/shadow` ni en `/etc/gshadow` para `sshd` | El usuario `sshd` se creó sin shadow | `pwconv && grpconv` (escribe `/etc/shadow`). Mejor hacerlo después del fsck. Bajo riesgo |
| 6 | Sondeo SSH de las sesiones | 364 sesiones root por hora; `sshd-session` y `logind` generan 1 337 y 802 líneas en 30 min | Los agentes abren un ssh por comando | Que los scripts usen `ControlMaster`/`ControlPersist`. `audit=0` ya quitó las 30 k líneas de audit por arranque |
| 7 | tailscaled: 5 fallos de arranque | 23:38: `Referenced but unset environment variable … PORT` | Fue la transición a TUN de la sesión de v7 (edición de `/etc/default/tailscaled`); ahora `NRestarts=0` | Nada |
| 8 | Coredump de quickshell | 22:20:47, SIGSEGV en `QQmlThread` (`SI_TKILL`) | Hot-reload de la serpbar (**hipótesis**) | Vigilar después de las pruebas |
| 9 | Kernel | Ningún Oops/BUG, hung task, lockup, RCU stall, OOM ni fallo de SMMU en los 4 arranques. Sí hay avisos: 1 de ath11k `dp_rx.c:2525` (23:35), `gpiod_set_value` en `wcd939x_probe` en cada arranque, ath11k regulatorio `-22` tras reasociar, `SPI transfer timed out` ×3 | Ya conocidos o benignos | Nada |
| 10 | megapixels ×5 y uke-dng2jpg ×1 | 22-oct 16:41–19:44 | Pruebas de cámara | De la sesión de cámaras |

`bt-agent` ya no se reinicia en bucle (activo y sin reinicios). Los incidentes de hoy (D-Bus 03:50, slab 12:31, cierre de sesión 21:44, home de root 21:35) no se pueden verificar con el journal porque quedan fuera de lo que conserva (hallazgo 2).

## 2. RAM

| Medida (01:43) | Valor |
|---|---|
| `free` | 7 443 MiB en total, 4,3–4,5 GiB usados, **2,7–3,1 GiB disponibles**, sin swap |
| PSS de todos los procesos | **2 681 MiB** (2 145 MiB anónima) |
| Shmem / Unevictable | 1,8–2,0 GiB / 1,4–1,6 GiB: son **buffers de GPU** (GEM de msm sobre shmem, fijados). `dri/0/gem`: 963 objetos, **1,89 GB residentes** |
| tmpfs | `/dev/shm` 156 M, `/run/user/1001` 125 M, `/tmp` 33 M |
| journald | 145,5 MB en disco (tope de 150 M), RSS de 41 M |
| Slab | 205 MB (106 no reclamables) |

Mayores consumidores (PSS de CPU + memoria de GPU por cliente DRM en `fdinfo`):

| Proceso | PSS | GPU (drm resident) | Comentario |
|---|---|---|---|
| quickshell (serpbar) | 463 MiB | 403 MiB | Es lo que más ocupa. La medida es de un proceso recién recargado. El 20-oct, con la barra anterior, eran 543–819 MB de RSS |
| firefox (+5 hijos) | ~600 MiB | 247 MiB | Abierto con la página de login de Nextcloud |
| Hyprland | 199 MiB | 697 MiB (incluye 476 MiB de búferes importados de los clientes) | Normal a 3200×2136 |
| opencode `serve --service` | 213 MiB | — | ¿Hace falta que esté residente siempre? |
| nextcloud | 115 MiB | 178 MiB | Hallazgo 3 |
| delfin | 113 MiB | 78 MiB | App abierta |
| tailscaled | 83 MiB | — | Modo TUN |
| kavita-keyring + gcr-prompter | 125 MiB | — | Hay un aviso del llavero esperando respuesta desde hace 1 h |
| mpv ×2 (navidrome) | 110 MiB | — | Se lanzan **dos** con cada recarga de la shell (aviso a plugins-tablet) |

**Lectura.** Hoy no hay presión de memoria: el uso real son ~2,7 GiB de procesos y ~1,9 GiB de GPU. Pero no hay red de seguridad. Steam (~1,2 GiB de PSS según su informe), Firefox con pestañas y el modelo Parakeet juntos llevarían la tablet al OOM del kernel sin swap. Tampoco hay PSI (`CONFIG_PSI` no está), así que **systemd-oomd no puede funcionar**.

Propuestas, por orden:
1. **zram de 4 GiB con zstd** (`mem_limit` del 75 %, `swappiness=100`, `page-cluster=0`), con el despliegue ya preparado. Primero hay que quitar los huérfanos (§4). Es la mejora que más ayuda, se revierte con `deploy.sh revert`, y el kernel actual ya lo soporta.
2. **earlyoom** (`extra/earlyoom 1.9.0-1`, 69 KiB), porque sin PSI no hay systemd-oomd. Con `-m 5 -s 10 --prefer '(firefox|Isolated|steam|opencode)' --avoid '(Hyprland|quickshell|sddm|sshd|tailscaled)'` se evita que el kernel mate Hyprland o la barra. Va con pacman, así que necesita turno de sistema y tu OK.
3. Swapfile en ext4: **no**, mientras el ext4 esté sin journal y con errores. Zswap tampoco: no está en el kernel (`# CONFIG_ZSWAP is not set`).
4. `vm.vfs_cache_pressure` puede quedarse en 100: no hay presión y la caché de ficheros es lo que hace rápidas las aperturas. `min_free_kbytes` 45 MB y THP `madvise` ya están bien.
5. Apps residentes que se pueden cerrar si no se usan (decides tú): `opencode serve` (213 MiB), Nextcloud mientras no tenga login (115 MiB + CPU) y el aviso de `gcr-prompter` pendiente.

## 3. Rendimiento

**CPU en reposo** (CSV de `uke-bateria-log`, medias por hora): **3–7 %** de los 8 núcleos en las horas tranquilas del 22-oct (00–03 h, 06–15 h); 18–39 % en las horas de trabajo de otras sesiones. Ahora mismo (60 s de `/proc/*/stat`) es del 31,5 %: Hyprland 48,5 % de un núcleo, nextcloud 21,6 %, kworkers `ring0`/`devfreq` 15+13+15 % (GPU), `uke-touchd-pen.py` 8,8 % y tailscaled 1,4 %.
- `uke-touchd-pen.py`: entre 8,8 y 10,5 % constante, con la pantalla encendida. Ya está documentado (sondeo táctil) y pertenece a la sesión del táctil.
- tailscaled en TUN: 1,2–1,7 %. Bien.
- El panel pasa a 120 Hz al cargar aunque el perfil sea `power-saver`. Es así por diseño (la regla del 22-oct), pero con el cargador del PC la batería **baja** cargando (de 81,4 a 79,8 % en 30 min con 0,1–2,7 W).

**Arranque** (v7): kernel en 1,03 s; escritorio con sesión de omarchy en **26,2 s**; `multi-user.target` en 34,3 s. `systemd-analyze` da «2 min 4 s», pero solo porque `uke-boot-ok.service` es un oneshot con `sleep 90`. Si lo pasas a un `.timer` con `OnBootSec=90`, la medida de arranque vuelve a ser útil (cosmético).
- `uke-camaras.service` tarda 27,5 s y está en la cadena crítica de `multi-user`, pero **no retrasa el escritorio** (la sesión entra a los 26 s). Se puede dejar.
- `uke-bt` 9,2 s, `uke-wifi` 8,8 s y `uke-carga` 4,5 s: ya se habían visto antes.
- `systemd-networkd-wait-online` está enabled, pero no llegó a ejecutarse en este arranque (0). networkd solo gestiona `usb0`, así que no molesta.

**Tiempo de apertura de las apps: no medido.** Necesita el turno de pantalla, que tenía `plugins-tablet`. Queda pendiente.

## 4. Cambios preparados y pendientes de tu OK

| Cambio | Comando | Reversión |
|---|---|---|
| Apartar los 2 `.ko` huérfanos de v6 y `depmod -a` | `deploy/optimizacion/zram/deploy.sh huerfanos` (comprueba antes que `CONFIG_ZSTD_COMPRESS=y`; guarda los sha256 en `/root/modulos-huerfanos-v6/SHA256`) | `deploy.sh huerfanos-revert` |
| zram 4 GiB zstd | `deploy.sh apply` | `deploy.sh revert` |
| journald con `SystemMaxUse=500M` | Editar `/etc/systemd/journald.conf.d/` + `systemctl restart systemd-journald` | Volver a 150M |
| earlyoom | `pacman -S earlyoom` (antes con `--print`) + `/etc/default/earlyoom` | `pacman -R earlyoom` |
| `pwconv && grpconv` | Después del fsck | — |
| **fsck en frío + journal** | Ventana con el dueño (procedimiento del 21-oct) | Backup previo |

## 5. Pendiente
- Medir el reposo limpio (sin pruebas de otras sesiones) y la apertura de apps con el turno de pantalla: terminal, Firefox, Delfin, Nextcloud, Steam.
- Medir RAM antes y después de zram, con Steam o Firefox abiertos, en cuanto lo autorices.

## 6. Aplicado: zram (23-oct 01:56–02:03, OK del dueño, turno de sistema)
1. `zram/deploy.sh huerfanos`: los 2 `.ko` de v6 se movieron a `/root/modulos-huerfanos-v6/` (sha256 `974b3920…d307` `zstd_compress.ko` y `ee82f95c…c79b` `crypto/zstd.ko`, en `SHA256`) y se ejecutó `depmod -a`. `modprobe -n -v zram` ya solo carga `zsmalloc.ko` + `zram.ko`.
2. `zram/deploy.sh apply`: `/dev/zram0` de 4 GiB, `[zstd]`, prioridad 100, `mem_limit` de 3 GiB (`mm_stat` campo 4 = 3221225472), `vm.swappiness=100` y `vm.page-cluster=0`. `uke-zram.service` queda **enabled** para los próximos arranques. El aviso `net.core.default_qdisc` de `sysctl --system` es de `/usr/lib/sysctl.d/50-default.conf` (lleva prefijo `-` y `fq_codel` no está en el kernel): es benigno y anterior a este cambio.
3. Prueba funcional, contenida en un cgroup sin presión global: `systemd-run -p MemoryMax=200M -p MemorySwapMax=1G` con un proceso que escribe 600 MiB y los vuelve a leer. Resultado: `rc=0`, suma verificada, y `zram0 max_used` llegó a 248 MiB. (Un primer intento con un error en mi script lo mató el OOM **dentro de su unidad**, sin afectar a nada más.)

| | Antes (01:56) | Después (02:03) |
|---|---|---|
| Swap | 0 | 4 095 MiB (zram, 0 en uso: no hay presión) |
| MemAvailable | 2 829 MiB | 3 187 MiB (varía con las pruebas de otras sesiones: no es efecto de zram) |
| Margen total antes del OOM | ~2,8 GiB | ~2,8–3,2 GiB de RAM + hasta 3 GiB de RAM real para swap comprimido (con zstd, ~2,5–3:1, son ~4 GiB de páginas anónimas) |
| swappiness / page-cluster | 60 / 3 | 100 / 0 |

Reversión: `deploy.sh revert` (zram) y `deploy.sh huerfanos-revert` (devuelve los `.ko`; no tiene sentido mientras v7 tenga zstd dentro). Interruptor sin tocar ficheros: `touch /etc/uke/no-zram`. **Falta verificar** que `uke-zram` sube solo en el próximo arranque, y medir con carga real (Steam o Firefox con pestañas): cuánto swap se usa, la tasa de compresión y si hay tirones.

## 7. Aplicado: earlyoom (23-oct ~02:10, OK del dueño, turno de sistema)
- `pacman -S --needed --print earlyoom` → solo `extra/earlyoom-1.9.0-1-aarch64` (sin dependencias ni paquetes retenidos). Instalado con `pacman -S`.
- Configuración en `deploy/optimizacion/earlyoom/` (`deploy.sh apply|revert|status`). El original se guardó en `/etc/default/earlyoom.orig`. Servicio **enabled** y active.
- `-m 5 -s 10 -r 3600`: manda SIGTERM cuando la memoria disponible es ≤5 % **y** el swap libre ≤10 %, y SIGKILL a ≤2,5 % / ≤5 %. Ojo: earlyoom calcula el 5 % sobre la «user mem total» que él mismo mide, **4 735 MiB** (sin los buffers de GPU fijados), así que actúa con unos 237 MiB disponibles.
- `--avoid ^(init|systemd|systemd-journal|systemd-logind|dbus-broker|Hyprland|quickshell|Xwayland|uwsm|sddm|sddm-helper|sshd|sshd-session|tailscaled|pipewire|wireplumber|NetworkManager)$`.
- `--prefer ^(firefox|Isolated.Web.Co|Web.Content|steam|steamwebhelper|opencode|nextcloud|delfin|megapixels)$`.
- Detalle encontrado: el `/etc/default/earlyoom` de serie pone la regex entre comillas simples, pero systemd parte `$EARLYOOM_ARGS` por espacios **sin quitar las comillas**, así que las comillas llegarían literales. Por eso mis regex no llevan espacios ni comillas (con `.` en lugar del espacio en `Isolated Web Co`). El journal muestra las regex tal cual.
- Sin `-n`: necesita `systembus-notify`, que no está instalado. Por tanto **no hay aviso en pantalla** cuando mata algo; solo queda en el journal (`journalctl -u earlyoom`).
- Reversión: `earlyoom/deploy.sh revert` y, si se quiere, `pacman -R earlyoom`.
- Sin probar con presión real: forzar un OOM global sería arriesgado. Se verá con Steam o Firefox junto con la medida de zram.

## 8. Rootfs: procedimiento de fsck en frío + journal (preparado, NO ejecutado)
Script: `deploy/optimizacion/fsck-journal.sh pre|backup|fsck|journal|reboot|post`. Los pasos que escriben (`fsck`, `journal`, `reboot`) **solo funcionan por USB** y **exigen confirmación tecleada en un terminal interactivo** (`fsck-SI`…), así que una sesión de Claude no puede lanzarlos.

Estado al preparar el procedimiento (02:15): `not clean with errors`, **13 errores** (el último a las 02:14:25, así que sigue creciendo). 18 G usados de 105 G. Batería al 78 % cargando.

**Lo que descubrí y cambia el plan:** el `/ukeinit` del boot.img v7 (initramfs `build/init/uke-k34-fw-k52b2-initramfs.cpio.gz`, bloque S123) monta la raíz con `mount -o ro,noload` y luego hace `remount,rw`. Con `noload`, el kernel **no carga el journal**: `fs/ext4/super.c:5511-5537` deja `sbi->s_journal = NULL`. Por tanto:
- `tune2fs -O has_journal` sin más deja un journal **inerte**. No hace daño (nunca marca `needs_recovery`), pero **tampoco protege**.
- La protección real necesita un **boot.img nuevo** con el `ukeinit` montando `ro` en vez de `ro,noload` (un cambio de una palabra; el ext4 reproduce el journal en el montaje ro). Es un **ciclo de flash** aparte: ledger, gates y tu orden. Lo ideal sería añadir también `e2fsck -p` antes de montar, pero el busybox no lo trae: habría que meter un `e2fsck` estático en el initramfs.
- Mientras tanto, la única defensa es apagar siempre limpio (`sync` antes de `poweroff`/`reboot`) y no cortar la corriente.

**Orden propuesto:**
1. `pre` (solo lectura).
2. `backup` al PC. Excluye Steam (3,1 G, se puede volver a extraer), `~/.cache` (2,4 G) y la caché de pacman. Quedan unos 11 G sin comprimir, ~4–6 G con zstd. **El PC solo tiene 31 G libres (97 %).** El backup del 20-oct (2,2 G) se puede borrar cuando digas.
3. `fsck`, por USB: para sddm, la sesión, la red, BT, earlyoom…, enmascara journald en runtime, `remount,ro`, `e2fsck -fn` / `-fy` ×2 / `-fn`. La tablet queda en ro y sin escritorio.
4. `journal` (opcional; recomendado, porque deja hecho el primer paso del ciclo de flash).
5. `reboot` con la consola ACM leída (un solo lector) y contigo delante. Usa sysrq s,b igual que el 21-oct.
6. `post`.

**Qué necesito de ti:** (a) la tablet encendida, con el cable USB al PC y cargador (o >50 %); (b) que nadie más la use: hoy tenían turno `plugins-tablet` (pantalla) e `instalar-cc-oc-steam` (sistema); (c) guardar y cerrar lo que tengas abierto, porque se cierra la sesión gráfica unos 15–20 min; (d) tu decisión sobre el paso `journal` y sobre preparar el ciclo de flash del `ukeinit` sin `noload`; (e) que tú ejecutes `fsck`/`journal`/`reboot` en un terminal, o que me digas que lo haga yo contigo delante (yo no puedo saltarme la confirmación interactiva).

## 9. ⚠️ Incidente 23-oct 02:17 (culpa de esta sesión)
Al probar la gate «solo por USB» de `fsck-journal.sh`, lancé `./fsck-journal.sh fsck` creyendo que abortaría, pero el HOST por defecto ya **era** el USB y el paso se ejecutó de verdad. Paró sddm, la sesión de omarchy (incluido el Firefox con el login de Nextcloud), NetworkManager, tailscaled, BT, udisks, upower, earlyoom, coredumpd, chronyd y uke-touch/lapiz…, y enmascaró journald en runtime. **No llegó a remontar en ro ni a ejecutar e2fsck**: `findmnt` seguía en `rw` y no había ningún proceso `e2fsck`. Lo restauré por USB a las 02:17:50 (unmask runtime, arranque de todos los servicios y sddm). A las 02:18 estaban `active` journald, NM (wlan0 conectado), tailscaled (100.64.0.3), BT, sddm, user@1001 con Hyprland y quickshell, uke-touch, uke-lapiz, earlyoom y uke-bateria-log.
**A las 02:23:04 el USB de la tablet se desconectó del PC** (`usb 3-3: USB disconnect`), y a las 02:26 no responden ni USB ni Tailscale. **Causa desconocida**: puede ser apagado, suspensión, cuelgue o el cable. No puedo comprobarlo sin acceso. Hay que mirar la tablet en persona.
Corrección: los pasos que escriben ahora exigen un terminal interactivo y una confirmación tecleada.

### 9.1 Causa del corte de 02:23–02:34 (comprobada 02:45, solo lectura): suspensión normal por inactividad
- **No hubo reinicio** (uptime 3 h 08 min, mismo arranque 0), **ni OOM, ni intervención de earlyoom, ni problema de zram**: earlyoom solo registra su arranque de las 02:17:51, sin ninguna muerte, y zram tenía 52 MB en uso.
- Cadena: mi parada accidental reinició la sesión gráfica a las 02:17:55, y con ella hypridle (`hypridle.conf`: 60 s → brillo al 5 %, 120 s → DPMS off, **300 s → `systemctl suspend`**). `uke-idle-guard` solo bloquea el reposo mientras hay una conexión SSH establecida en el puerto 22. La **última sesión SSH se cerró a las 02:22:58** (100.64.0.10) y a las 02:23:03 hypridle ejecutó `systemctl suspend` → `PM: suspend entry (s2idle)` a las 02:23:04. El gadget USB y el WiFi se apagan al dormir: eso explica que desapareciera del PC.
- Despertó a las **02:34:36 por el botón de encendido** (`pmic_pwrkey`, 692 s en s2idle; fila en `suspensiones.csv`), con el WiFi y el BT reanudados por sus ganchos. A las 02:39 hubo otra suspensión de 33 s, también despertada con el botón.
- Conclusión: **zram y earlyoom no tienen nada que ver** y no hace falta corregirlos. Lo que conviene saber: los trabajos largos que se dejan en segundo plano en la tablet (`nohup`/`setsid`) **no están protegidos** por `uke-idle-guard` si no queda un SSH abierto, y la tablet se puede dormir a los 5 min con la pantalla sin tocar. Para esos trabajos: `systemd-inhibit --what=idle:sleep --why=… <comando>`.

## 10. Noche del 23-oct (02:50–03:20): optimización por partes con el OK del dueño
Respuestas del dueño en `docs/dudas/DUDAS-RAM.md`: un solo reinicio al final, táctil adaptativo solo «si no se nota», cerrar apps sin uso y usar la pantalla solo cuando acaben las demás sesiones. Investigación con 3 subagentes en solo lectura (táctil, servicios y kernel v8) y un cuarto que construye los artefactos de v8 en el PC.

| Parte | Cambio | Antes → después (medido) | Reversión |
|---|---|---|---|
| Apps | Cerrados el cliente Nextcloud (bucle de login; autostart con `Hidden=true`, copia `.Nextcloud.desktop.bak-ramoptim`), `opencode serve` (huérfano de una prueba) y su Firefox; cerrado un `hyprland-dialog` ANR huérfano de Claude Desktop (97 MB) | disponible 3 197 → 4 336 MiB | quitar `Hidden=true` |
| Táctil | `uke-touchd`: prefiltro de reposo en C (bytes altos + `translate`) en lugar de `max()` en Python sobre 2 400 nodos. Misma decisión y misma cadencia, **0 ms de latencia** (equivalencia: 3 000 frames, 0 discrepancias) | 10,8 % → **5,5 %** de un núcleo con la pantalla encendida (IRQ 120/s y 179 ctxsw/s, iguales) | `UKE_TOUCHD_FAST_IDLE=0` o `/root/backup-touchd-20261023` |
| Táctil (descartado) | Sondeo «profundo» a 30 Hz tras 20 s sin tocar | Ahorro ~1,5 puntos a cambio de +8 ms de media / +16,7 ms en el peor caso en el primer toque: **no cumple «si no se nota»** | — |
| notas-sync | Caché de hashes (tamaño, mtime_ns, ctime_ns, inodo) en `~/.cache`, con protección «racy» de 2 s. Repo `notas-nativas` 928f68b, 65/65 tests | Pico por pasada (cada ~2,5 min) **146,7 → 17–18 MB**; CPU 3,7 → 2,6 s; sync idéntica (0/0/0) | `/root/backup-notas_sync.py-0.3.2` |
| VM | `vm.stat_interval=10`; `dirty_background_bytes=64M`, `dirty_bytes=256M` (antes ~740 MB sucios posibles en un ext4 sin journal) | — | borrar `/etc/sysctl.d/98-uke-vm.conf` |
| RCU | `rcu_expedited=0` probado en caliente | IPI1 290/226 (=1) frente a 262/266 (=0) por s: **refutado**, se deja en 1 | — |
| idle-guard | Un solo inhibidor mientras dure el SSH (antes un `systemd-inhibit` cada 15 s) | ~50 líneas de hypridle cada 10 min → 0; inhibidores sin SSH = 0 (03:14:33) | `/root/backup-uke-idle-guard-20261023` |
| journald | `SystemMaxUse` 150M → 500M | Con 150M, una racha de spam borró los arranques del día anterior | volver a 150M |
| tailscaled | `--no-logs-no-support` en `/etc/default/tailscaled` | **Se aplica en el reinicio final** | `/root/backup-default-tailscaled-20261023` |
| zram + earlyoom | (§6–7) | zram con 50 MB en uso, ratio 7:1 | — |

**Global (log de batería, mismas condiciones: pantalla encendida a 120 Hz y brillo 5 %):** CPU de reposo media **4,8–7,3 % → 3,7 %** (15 min, 03:02–03:16). RAM usada **4 503 MiB (01:42) → 2 544 MiB (03:17)**; disponible **2 730 → 4 898 MiB**, más 4 GiB de zram.
No tocado (riesgo o decisión del dueño): udiskie/udisks2 (73 MB; ¿usas memorias USB?), at-spi (30 MB; accesibilidad/OSK), `direct_scanout` de Hyprland (riesgo de parpadeo; necesita prueba en pantalla), la memoria de GPU de quickshell/serpbar (de plugins-tablet, medido en BARRA-PORTATIL-TABLET §14: el WallpaperEngine de serpantinum ocupa ~250 MB de GPU, con 473 MB de drm-resident con todo y 223 MB sin él, y la capa de fondo de Omarchy sigue mapeada debajo, tapada. Opciones sin cambio visible: desmapear la capa tapada y liberar la capa A/B inactiva, que decide plugins-tablet. Quitar WallpaperEngine lo decide el dueño).

## 11. Estado al cerrar la noche (04:30) y lo que queda para mañana
- **Kernel v8 preparado, sin flashear** (`KERNEL-V8-ARTEFACTOS-20261023.md`, commit b68c103):
  - **v8a**: boot `bd26d496…bad4`. Gates de PC OK y `test-ukeinit-v8a.sh` 8/8. Es v7 con `/ukeinit` sin `noload`, `e2fsck -p` real y cmdline con schedutil desde el arranque.
  - **v8b**: release `-ouke8` con PSI, MGLRU y THP madvise. 26 módulos propios recompilados. Falta el repack, el script de flash y aplicar el parche de los scripts de release.
  - **Bloqueo para flashear v8a:** el fsck en frío (`fsck-journal.sh`), porque el rootfs está `not clean with errors`.
- **Reinicio final pendiente.** La tablet se suspendió (hypridle, ~04:00) antes de que acabaran las sesiones y no se puede despertar a distancia. Cuando la enciendas, verificar tras un reinicio limpio (`sync; systemctl reboot`):
  - `uke-zram` y `earlyoom` activos y `swapon` con zram0;
  - `sysctl vm.stat_interval vm.dirty_bytes`;
  - `tailscaled` con `--no-logs-no-support` (`ps`);
  - el inhibidor de `uke-idle-guard`;
  - `uke-touch` con el prefiltro (log: «reposo rapido» ≈ todos los frames);
  - `journalctl --disk-usage` con tope de 500M.
- Decisiones abiertas: fsck en frío y journal; orden de flash de v8a (y luego v8b); udiskie (¿memorias USB?); fondo de serpbar (lo lleva plugins-tablet); sacar `notas 0.3.3` con la caché.

### 11.1 Reinicio de verificación (23-oct 14:34, orden del dueño): PASA
`sync` + `systemctl reboot` a las 14:34:45. Respondía por SSH a las 14:35:41 (kernel v7 `#7`, slot `_a` `Successful 1`, ninguna unidad fallida).
- `uke-zram`: zram0 4G con prioridad 100. `earlyoom` activo; arranca antes que zram y lee el swap en cada vuelta.
- `vm.stat_interval=10`, `dirty_bytes` 256M / `dirty_background_bytes` 64M, `swappiness` 100, `page-cluster` 0.
- `tailscaled … --no-logs-no-support`. journald «max 500M».
- `uke-touch`: «frames validos 1798 (reposo rapido 1798)».
- `uke-idle-guard`: inhibidor estable con un SSH duradero. Con comandos SSH cortos puede no aparecer en el hueco de 10 s entre comprobaciones; es lo esperado.
- BT, WiFi (conectado), audio, amplificadores, cámaras y lápiz activos. Hyprland y quickshell levantados.
- RAM recién arrancada: 1 956 MiB usados, 5 486 MiB disponibles.
- ⚠️ 1 error EXT4 nuevo al arrancar: `ext4_mb_generate_buddy:1317: group 228, block bitmap and bg descriptor inconsistent` (el mismo grupo 228 de los errores del 22-oct). `FS Error count` 16. **El fsck en frío sigue siendo lo primero antes de flashear v8a.**

### 11.2 Backup del rootfs antes del fsck en frío (23-oct 15:52–15:57, orden del dueño)
- `fsck-journal.sh pre`: rootfs `not clean with errors`, 16 errores (el último a las 14:35:11); batería al 100 % (Full); turno de pantalla de plugins-tablet; USB vivo. La gate de espacio del PC FALLA (14 GB libres, 99 %), pero el tamaño del backup calculado (12,1 GiB sin comprimir) cabe. Al paso `backup` le añadí un vigilante que aborta si el PC baja de 4 GB libres, `zstd -9`, y comprobación de `PIPESTATUS` (tar=1 aceptado en un fs vivo).
- `backup` por USB: `~/backups/uke-rootfs-20261023.tar.zst` (en el PC = `/home/USUARIO/backups/`), **6 078 997 745 B** (12 736 235 520 B sin comprimir). `zstd -t` OK. sha256 **`abeabe01d52a762279ce70616edaee07ceb657f8fddc5e19f54a0113f7803f3e`** (en `.sha256`).
- Contenido comprobado (182 384 entradas): `etc/fstab`, `etc/shadow`, systemd, el estado de tailscaled, la configuración de Hypr, el táctil instalado, `/root/backup-*`, 321 ficheros de `~/Notas` y 1 503 de `usr/lib/modules/…-ouke5` (`/lib` es un enlace). Excluido, por regenerable: Steam (3,1 G), `~/.cache` (2,4 G) y la caché de pacman.
- **El PC queda con 8 GB libres (100 %).** El backup del 20-oct (2,2 GB) se puede borrar cuando digas.
- Siguiente paso (**espera tu orden**): `fsck-journal.sh fsck` por USB, en un terminal interactivo (confirmación `fsck-SI`).

### 11.3 Tablet lista para el fsck (23-oct 17:55)
- Por orden del dueño, avisadas plugins-tablet, bitwarden-fix y altavoces-volumen de que paren y suelten la tablet. A las 17:53 el único SSH abierto era el de ram-optim.
- El turno de pantalla de bitwarden-fix llevaba 6 778 s (más de 45 min, abandonado según `uke-turno`). Lo rompí con `pedir --forzar` y lo solté por USB. Ambos turnos quedan **libres**.
- WiFi `disconnected`: la tablet **no ve sus redes guardadas** (`RED-EJEMPLO-1`, `RED-EJEMPLO-2`); el escaneo solo muestra `RED-EJEMPLO-5` y `RED-EJEMPLO-3`. Tras cada reanudación, `nmcli device connect` falla con «A 'wireless' setting is required». No tiene que ver con la optimización: es la ubicación. Sin WiFi no hay Tailscale, así que solo se llega por USB (`192.168.42.129`), que es lo que exige el paso `fsck`.
- Pendiente del dueño: `fsck-journal.sh fsck` (confirmación `fsck-SI`), luego `journal` (opcional) y `reboot`. Después, la orden de flash de v8a. El kernel queda para mañana, como pidió el dueño («lo que necesite nuevo kernel, dejarlo preparado para mañana cuando yo diga»).

### 11.4 fsck en frío HECHO (23-oct 17:55–18:03, orden del dueño): PASA
- Con todas las sesiones quietas (cada una lo confirmó), `fsck-journal.sh fsck` por USB: paró el escritorio y la red, enmascaró journald en runtime, `remount,ro` correcto y `e2fsck` inventario → `-fy` ×2. A las 17:55:51 quedaba en `clean` (`Last checked`, `Mount count 0`).
- La salida del script no llegó al PC: el `sshd-session` remoto se quedó colgado al terminar, con journald parado. Por eso la verificación se repitió aparte, con el fs en ro y en solo lectura: **`e2fsck -fn` rc=0**, `Filesystem state: clean`, sin `FS Error count`, 201 203 ficheros (log en `archivo/logs/fsck-journal-20261023-1755-verificacion.log`). El paso `journal` **no** se hizo: se hará en frío junto con v8a (orden de la propuesta).
- Reinicio con `sync` + `systemctl reboot` a las 18:00:55, con lector único de la consola ACM (`uke-console-cap.sh`) armado. Volvió a las 18:01:37. A los 1,5 min estaban activos sddm, uke-desktop, uke-bt, bluetooth, uke-lapiz, uke-audio y amps, uke-wifi, uke-camaras, Hyprland y quickshell, zram y earlyoom. Ninguna unidad fallida. **0 errores EXT4**, sin el aviso de «unchecked fs» y sin «with errors» (el `not clean` es lo normal estando montado rw sin journal). Slot `_a` `Successful 1`.
- Lección: un `ssh` largo con journald parado puede no entregar su salida. Para la próxima, escribir el log también en la tablet (`/run`) y leerlo después.
- **Desbloqueado: el flash de v8a** (falta tu orden, mañana).

### 11.5 Kernel v8a flasheado y journal activo (23-oct 18:05–18:16, orden expresa del dueño): PASA
- `flash-senemos-v8a-gated.sh`: 1 escritura `boot_a` (4 408 mV, retry a:6 b:7). Relectura correcta. 38 PASA / 5 FALLA. Los FALLA son G8 ×2 (como en v7), WiFi sin redes conocidas, `V8-FSCK rc=4` y 7 errores EXT4. Estos dos últimos vienen de haber entrado en fastboot sin apagado limpio. `Successful 1`. Log completo en `archivo/logs/flash-v8a-20261023.log`.
- v8a hace lo previsto:
  - `e2fsck -p` antes de montar (8 s, con el disco sucio);
  - montaje `ro` sin `noload` a la primera;
  - `findmnt /` sin `norecovery`;
  - schedutil en todas las políticas desde el arranque;
  - cmdline sin los 4 tokens muertos.
- 2.º fsck en frío (18:11; log en la tablet `/run/uke-fsck.log`, copia en `archivo/logs/fsck-journal-20261023-1811.log`): rc=3 → 0, verificación rc=0.
- Journal: `tune2fs -O has_journal` falla con `/` en ro (EROFS: necesita crear `/.journal`). Con `/` remontado en rw, rc=0 y `/.journal` de 512 MiB. Remontado en ro → `clean`; reinicio. En el arranque, v8a lo pasa al inodo oculto, y el kernel: **`ro with ordered data mode`**. `Journal features: journal_incompat_revoke`.
- **Efecto:** un corte de corriente o un reinicio forzado ya no debería corromper el disco; el journal se reproduce en el montaje. Si aun así quedara algo, el `e2fsck -p` de v8a lo arregla en el arranque, salvo los casos rc≥4.
- ⚠️ **Rollback a v7 solo tras apagado limpio**: v7 monta con `noload` y no reproduce el journal.
- Pendiente: v8b (`-ouke8`: PSI y MGLRU). Faltan el repack, el script con gates y aplicar el parche de los scripts de release. Los módulos ya están compilados. Necesita tu orden.

### 11.6 Kernel v8b (-ouke8) flasheado y MGLRU activo (23-oct 18:35–18:55, orden del dueño): PASA
- Preparación con v8a en marcha:
  - `aplicar.sh --apply`: los 3 scripts con puerta de release aceptan ouke5 y ouke8; backup en `/root/v8b-parches-backup-20261023-183716`.
  - `--pre-modules`: 1 149 + 11 `.ko` en `/lib/modules/…-ouke8`; ouke5 intacto.
  - `--pre` en verde y fila #677 pre-registrada.
- Apagado limpio (`systemctl poweroff`). Con el cargador puesto, la tablet se vuelve a encender sola; el dueño entró en fastboot durante ese rearranque.
- Flash: 1 escritura (4 406 mV) y relectura correcta. **63 PASA / 3 FALLA**; los 3 FALLA son los conocidos. Log en `archivo/logs/flash-v8b-20261023.log`.
- Lo que aporta v8b:
  - **PSI**: `/proc/pressure/*`. Ya sería posible usar systemd-oomd; de momento se queda earlyoom, que funciona.
  - **MGLRU**: activado después en caliente y de forma persistente (`/etc/tmpfiles.d/uke-mglru.conf`: `enabled=y` → `0x0003`, `min_ttl_ms=1000` contra el thrashing).
  - **THP `[madvise]`** desde el arranque: antes, el kernel arrancaba en `always` hasta que tmpfiles lo cambiaba.
- RAM a los 11 min del arranque: 2 298 MiB usados, 5 144 MiB disponibles; PSI de memoria a 0.
- Rollback: `--rollback v8a` (directo, con journal). Los `.ko` ouke5 siguen instalados.
- Aviso de altavoces-volumen (23-oct ~19:00): el `uke_fs19xx.ko` del paquete ouke8 (`4c4c9450`) se compiló a las 03:50, antes de su commit 8f5a796 (`uke_fs_rx_dup`). Ellos tienen uno recompilado contra build8 (`e169000d`) en `/root/uke-altavoces/`, sin cargar; sustituirlo en `/lib/modules/…-ouke8/extra/` les toca a ellos, tras su prueba. Cualquier recompilación futura de los propios con `build-v8b-propios.sh` debe salir de HEAD.

## 12. Segunda tanda (23-oct 19:00–22:45, permiso del dueño: un solo reinicio al final, pacman sí)
**Incidencia de la sesión:** desde ~19:00, la herramienta Bash de Claude Code falla en cada orden («args[1] must be a string without null bytes»). El hook SessionStart del plugin `opencode` reescribió `~/.claude/session-env/<sesión>/sessionstart-hook-0.sh` con cientos de bytes nulos. El fichero se limpió (copia en `/tmp/claude-1000/sessionstart-hook-0.sh.bak`), pero el harness conserva en memoria la versión corrupta hasta reiniciar la sesión. Los subagentes heredaron el fallo y 2 de los 3 no pudieron hacer nada. A partir de ahí se trabajó tecleando en el panel de terminal. La tablet además estuvo suspendida (hypridle) de 19:08 a 22:37; un vigilante (`vigia.sh`) esperó y, al despertar, abrió un SSH de mantenimiento para que no se volviera a dormir.

**T1–T6 (`deploy/optimizacion/tanda2/tanda2.sh check|apply|revert`, backup en `/root/tanda2-backup/`):**
| Paso | Resultado |
|---|---|
| T1 TRIM | El UFS anuncia discard (`discard_max_bytes` 32 GiB): `fstrim.timer` **activado** (semanal; próximo, lunes 26). |
| T2 noatime | `/` remontado `rw,noatime` en caliente y en `/etc/fstab` (con journal es seguro y ahorra escrituras al UFS). Se verificará en el próximo reinicio. |
| T3 planificador | `mq-deadline` (read_ahead 1024, nr_requests 64): adecuado para UFS. **Sin cambios.** |
| T4 oomd.conf | Solo `[OOM]`, sin claves erróneas: **nada que hacer** (lo visto por el subagente no se confirmó). |
| T5 paquetes | Quitados `glib2-devel gobject-introspection gtk-doc autoconf automake` y 14 dependencias huérfanas (`pacman -Rs`; `-n` no admite `--print`). Nadie los requería. |
| T6 caché pacman | `paccache -rk2`: nada que podar (734 MB, ya con ≤2 versiones). |
Tras aplicar: 0 unidades fallidas, 0 `EXT4-fs error`.

**Memoria, A/B en cgroup** (`drive.sh ab1`: carga de 700 MiB anónimos contenida en `MemoryMax=600M`/`MemorySwapMax=1G` + 400 MiB de ficheros; 1 ronda; valores restaurados por `trap`):
| Variante | total | relectura anón. | PSI some | CPU | páginas escaneadas |
|---|---|---|---|---|---|
| **actual: swappiness 100, MGLRU on, min_ttl 1000** | **2,91 s** | **0,87 s** | 1,28 s | 2,20 s | 0,63 M |
| swappiness 150 | 3,07 | 0,92 | 0,99 | 2,39 | 0,63 M |
| swappiness 180 | 3,46 | 1,32 | 1,48 | 2,72 | 0,58 M |
| swappiness 200 | 3,12 | 1,14 | 1,37 | 2,50 | 0,47 M |
| min_ttl_ms 0 | 3,44 | 1,33 | 1,67 | 2,66 | 0,61 M |
| MGLRU off | **5,60** | 2,12 | 3,32 | 4,47 | **7,8 M** |
**Conclusión:** la configuración actual es la mejor de las probadas. MGLRU reduce casi a la mitad el coste del reclaim y escanea unas 12 veces menos páginas; `min_ttl_ms=1000` ayuda. **Sin cambios.** Hecho con una sola ronda: lo de MGLRU es una diferencia grande y clara; entre las variantes de swappiness la diferencia está cerca del ruido. zram con datos de prueba medio compresibles: 1,9:1. earlyoom frente a systemd-oomd: **se queda earlyoom**. Protege por nombre a Hyprland y quickshell, y no ha habido presión real: PSI de memoria a 0 fuera de las pruebas.

**CPU y arranque (22:40, perfil Rendimiento elegido en la barra a las 22:37:55):** las 3 políticas en `performance` a máxima frecuencia. Lo pone el perfil del dueño, no es un fallo. En reposo: `uke-touchd` 1,9 %, quickshell 0,6 %, Hyprland 0,3 %, tailscaled 0,1 %. cpuidle: los clusters pasan la mayor parte del tiempo en `cluster-off` (cpu3 1 530 s y cpu7 1 620 s, frente a ~200 s en WFI). IRQ: arch_timer 864/s, IPI1 265/s, táctil 120/s. Arranque v8b: kernel en 1,5 s y sesión de omarchy a los 27,4 s; `uke-camaras` (28 s) va en paralelo y no retrasa el escritorio. Sin cambios: reordenar los servicios del bring-up no compensa el riesgo.

**Pendiente:** el único reinicio de verificación de esta tanda, para confirmar `noatime` desde fstab y `fstrim.timer` enabled. No se hace sin preguntar, porque el dueño está usando la tablet desde las 22:37.

**A/B de memoria con 3 rondas (22:50, `ab2`):** total/relectura medios: **actual 2,96/0,89 s** · s150 3,15/1,05 · s200 3,21/1,18 · ttl0 3,28/1,19 · s180 3,43/1,34 · MGLRU off 5,93/2,14. La configuración actual gana en las 3 rondas y con la menor dispersión. Conclusión firme: **sin cambios**. Ficheros de prueba borrados.

### 12.1 Reinicio final de verificación (23-oct 22:47, «uno al final», autorizado): PASA
Tablet sin uso: hypridle marcaba inactividad desde las 22:41, el único SSH era el de ram-optim y no había turnos. Lector ACM único arrancado de nuevo, porque el PC se había reiniciado a las 19:03. `sync` + `systemctl reboot` a las 22:47:51; vuelve a las 22:48:21. A los 2 min:
- `/` `rw,noatime`; `fstrim.timer` enabled/active; ext4 «ro with ordered data mode»; V8-FSCK rc 0 en 1 s; **0 `EXT4-fs error`**.
- zram 4G prio 100; earlyoom activo; `lru_gen` 0x0003, `min_ttl_ms` 1000; THP `[madvise]`.
- `vm.swappiness` 100, `stat_interval` 10, `dirty_bytes` 256M; tailscaled `--no-logs-no-support`.
- sddm, uke-desktop, touch, lápiz, BT, audio y amps, cámaras, WiFi y NM activos; Hyprland vivo; 0 unidades fallidas; `_a Successful 1`.
- RAM: 2 538 MiB usados, 4 904 MiB disponibles.

## 13. Tercera tanda (24-oct 00:10, respuestas del dueño: «no uso USB, quítalos»; at-spi «sí, con prueba»; v8c «prepáralo»)
- **udisks2 + udiskie** quitados: `systemctl mask --now udisks2.service`; udiskie (lo lanza el autostart de serie de Omarchy, `/usr/share/omarchy/default/hypr/autostart.lua:10`, que no se edita) se cerró. En cada inicio de sesión volverá a lanzarse, no encontrará udisks2 por D-Bus y saldrá. Revertir: `systemctl unmask udisks2.service` y volver a iniciar sesión. Ya no se automontan memorias USB ni tarjetas.
- **at-spi** quitado: `systemctl --user -M omarchy@ mask at-spi-dbus-bus.service`, y parados el bus y `at-spi2-registryd`. Ni `osk-daemon` ni el dictado cargan atk/atspi. **Prueba del teclado en pantalla** (`escritorio-tactil/osk-pred-test.sh`, con escritura real por la IPC del plugin en un Gtk.Entry GTK4 nuevo y en foot): **11/11 PASA antes y 11/11 PASA después**, con autocorrección, sugerencias, la palabra rechazada y el texto largo del dictado. Revertir: `systemctl --user -M omarchy@ unmask at-spi-dbus-bus.service`.
- PSS liberado: udiskie 46 + udisksd 25 + bus de at-spi 8 + registryd 5 ≈ **84 MB**.
- **shadow.service** (fallaba cada día: `sshd` no estaba en `/etc/shadow` ni en `/etc/gshadow`): `pwconv && grpconv` con copia en `/root/backup-shadow-20261024`. `pwck -r` y `grpck -r` salen limpios y hay **0 unidades fallidas**.
- Lección repetida (2.ª vez hoy): no usar `pkill -f` con un patrón que aparezca en la propia línea de órdenes remota, porque mata el shell que lo ejecuta. Usar `pkill -x` o `grep '[p]atrón'`.

## 14. Kernel v8c preparado (24-oct 00:21–01:00, «prepáralo») y reinicio espontáneo de las 00:32
**v8c = v8b + RCU lazy** (RCU_EXPERT, RCU_NOCB_CPU y RCU_LAZY; activa el `rcu_nocbs=0-7` que el bootloader ya pasaba y que hasta ahora salía como «Unknown»). **No se ha flasheado.**
- Boot `75842b16800a9ca2e77a424c0b404a5fadaae9f76c187730a58c40806e1d1e6b` (100663296 B). Misma cmdline e initramfs que v8b, misma release `-ouke8`.
- **ABI de módulos sin cambios**: los 1 134 `.ko` del árbol y los 26 propios salen byte a byte iguales compilados contra build9 → no hay módulos que instalar.
- `flash-senemos-v8c-gated.sh --check` da GATES DE PC OK. `--pre` contra la tablet, en solo lectura: en verde.
- Ganancia esperada pequeña: 0,02–0,1 W en reposo (estimación); con la pantalla encendida, casi nula. Medirla de verdad exige desenchufar.
- Detalle: `KERNEL-V8C-LISTO-20261024.md`, con el borrador de la fila #678.
- Se descartó `fw_devlink.sync_state=timeout`. Hoy hay 135 avisos «sync_state() pending» de 8 proveedores (reguladores, relojes de GPU/pantalla/cámaras, interconnect, el dominio del clúster de CPU), y soltarlos todos de golpe a los ~37 s podría tirar la pantalla, el USB o la CPU antes de `uke-boot-ok`, lo que gastaría reintentos de slot. Alternativa propuesta para el dueño: forzar `state_synced` proveedor a proveedor, en caliente.

**Reinicio espontáneo (24-oct 00:32, solo lectura):** a las 00:31:11 la tablet vuelve de la suspensión. A las 00:31:47, `a6xx_irq … gpu fault ring 0 … hangcheck recover!`, causado por el `Renderer` de Firefox (`iova=0 TRANSLATION source=CP`). El journal se corta a las 00:32:12, sin apagado y sin pánico registrado; `last -x` lo marca como «crash». pstore está vacío y la consola ACM no lo capturó: el lector no tenía nodo durante la suspensión. Arrancó solo a las 00:32:47 en v8b, `_a Successful`, con `pureason=0x80100 pdreason=0x20`. **Hipótesis**: cuelgue del dominio GPU/GMU tras el fallo recuperado, que acaba en un reset por hardware (watchdog del PMIC/ABL). No viene de los cambios de optimización: la última escritura de ram-optim en la tablet fue a las 00:12 (udisks/at-spi). Le toca a la rama GPU; un `ramoops`/pstore persistente en un kernel futuro ayudaría a capturarlo.

## 15. v8c flasheado (24-oct 02:53, «esta en fasboot flashea»): PASA, ledger #678
- `FORCE_NOPRE=1` por orden del dueño (último `--pre` verde ~00:55 en v8b). 4407 mV; retry a 6 / b 7. `Writing 'boot_a' OKAY`; relectura boot_a `75842b16…` y dtbo_a stock.
- `--post` 69 PASA / 4 FALLA, las 4 explicadas: G8 rieles de cámara (×2, heredada); «MGLRU dormido» (0x0003 = lo enciende nuestro tmpfiles, el gate miraba el valor del kernel); `hidp` sin cargar al medir (bajo demanda: se cargó al conectar el BT HID).
- **G13**: «Offload RCU callbacks from CPUs: 0-7.», 8 `rcuop` + 2 `rcuog`, `enable_rcu_lazy=Y`, 0 stalls. **softirq RCU 725 → 20 /s**; IPI1 1696 → 1224 /s (informativo, estados distintos).
- `qbootctl` a los 7 min: `_a Successful 1`. Pendiente: medir energía desenchufado (H4) para decidir si v8c se queda (si no gasta más, se queda).

## 16. Cuarta tanda (24-oct 03:00–03:30, `/goal` «sigue optimizando»): censo de reposo en v8c, sin cambios aplicados
Todo en solo lectura salvo un A/B de 1 min con turno de pantalla (restaurado y comprobado con `cmp`).
- **Censo 60 s, sin forks** (`censo2.py`, pantalla apagada, con cable): CPU ocupada **3,1 % de 8 núcleos**; uke-touchd(-pen) 4,83 % de 1 núcleo (186 cs/s), quickshell 2,10, tailscaled 1,40, Hyprland 0,53, kworkers ~1,5; forks 4,5/s. RAM: 2 239 MiB usados, 5 203 disponibles, swap 0; PSI memoria 0.
- **tailscaled 15 % y nextcloud 11 % justo tras el arranque: falsa alarma.** Era la bajada de `Carpeta-sync` (rx 443 → 642 MB por WireGuard). Perfil de 60 s (`tailscale debug -cpu-profile`, `go tool pprof`) ya en reposo: 2,6 %, todo syscalls y cifrado chacha20; sin rastro del sondeo `portlist`. Los «all connection attempts failed» del journal eran de antes de que subiera la WiFi. Se descartan `TS_DEBUG_DISABLE_PORTLIST` y similares (subagente con fuentes del repo de tailscale: el sondeo de puertos cada 1 s, issue #10430, solo pesa si aparece en el perfil).
- **Lápiz: hipótesis refutada.** Un subagente vio que, en modo lápiz, toda trama 0x509 (también las de «ausente») fija `last_touch` y mantendría touchd a 240 Hz. En la tablet: `frames0x509=0 ruido=0` y 1 800 tramas/30 s («reposo rápido»), es decir, ya a 60 Hz. No se toca el parche. Su coste es el de 60 Hz con schedutil a frecuencia baja; bajar de 60 Hz se notaría en la latencia del primer toque.
- **Pila BT del lápiz** (`uke_lapiz_ble.py` + `bluetoothctl` + `busctl monitor` + bluetoothd ≈ 13 % en los primeros minutos): era la conexión del Focus Pen (`Connected: yes`) y el arranque. En reposo baja a 0,13 % (lapiz_ble). Quedan mejoras menores documentadas por el subagente: `select` con 0,25 s fijos (8 despertares/s), reenvío de estado cada 2 s y `bluetoothctl info` cada 20 s. No se aplican: la ganancia es < 0,5 % y tocan la lógica de reconexión, que tiene tests propios.
- **D-Bus y uevents en 15 s**: 1 uevent de batería y ~25 mensajes de sistema (NM, wpa) → sin tormentas. Runtime-PM: solo alternan los dominios de CPU y la GPU.
- **GPU en reposo con la pantalla ENCENDIDA: 1,15 despertares/s (~98 ms cada uno)**, sin ventanas abiertas. La causa más probable es el reloj de serpbar con segundos (`bar.time.format = "HH:mm:ss"`, `singletons/system/DateTime.qml:23,90-106`: cambia el texto cada segundo y repinta la barra). A/B con turno y la pantalla ya apagada: 0,10/s con segundos y 0/s con `HH:mm`, que no aporta nada porque, apagada, no se pinta. El formato con segundos está puesto a propósito, así que **lo decide el dueño**: con `HH:mm` el temporizador pasa a uno por minuto (lo hace el propio código, sin parches).
- **Reloj sin segundos APLICADO (25-oct 00:51, orden del dueño «Quita los segundos»):** `bar.time.format` `HH:mm:ss` → `HH:mm` en `~/.config/omarchy/serpbar/settings.json`, con turno de pantalla. Copia en `/root/serpbar-settings.antes-HHmm-20261025-0051`. GPU en reposo con la pantalla recién encendida: **0,05 despertares/s** (antes 1,15/s). No hay copia de ese fichero en el repo que lo pise; avisado plugins-tablet. Revertir: copiar la copia encima.
- **25-oct 02:12, al volver:** v8c lleva 1 día arriba (`_a Successful 1`). La tablet estaba al 98 % de CPU y con 1,6 GiB disponibles por un `makepkg` de uke-notes (sesión notas-nueva; ninja con ~10 `cc1plus` de 300–500 MB). PSI de memoria a 0 y swap 7 MiB: zram y earlyoom aguantan sin matar nada. No se interviene. H4 sigue sin datos: la batería estaba `Full`, con cable.
- **Herramienta para H4:** `deploy/optimizacion/energia-kernels.sh` (commit a9ddefb, test en verde) copia `/var/log/uke-bateria` en solo lectura y compara la mediana de W en descarga de v8b (desde el 23-oct 18:55) y v8c (desde el 24-oct 02:54) a igual brillo/Hz, más la suspensión ≥ 10 min sin cable. Necesita uso desenchufado con v8c.
- **Descartado tras leer el código:** bajar los `select` de 0,25 s de `uke_lapiz_ble.py` (`Session.step` L586–605, lector L398). En reposo el demonio gasta 0,13 %: ahorraría ~0,1 % a cambio de tocar la reconexión del lápiz sin poder probarla con el lápiz real.
- **Avisos a otras sesiones:** el de plugins-tablet se entregó; los de bitwarden-fix y altavoces quedaron retenidos (modo de permisos distinto) y caducaron sin entregarse.

## 17. Muestreador de fugas en la tablet (25-oct 02:40)
- El registro antiguo desde el PC (`fugas-memoria-20261023.csv`) **no sirve para fugas**: guarda una cifra por nombre, sin PID ni métrica, y 152 de sus 170 filas son «sin-conexion» porque la tablet dormía o estaba desconectada. Lo único que se ve es quickshell con +42 MiB en un arranque de 24 h, una sospecha débil. Parado.
- Sustituto **en la propia tablet**: `uke-fugas.timer` (cada 10 min de tablet despierta, Nice 19, E/S idle) → `/var/log/uke-fugas/AAAA-MM-DD.csv` con boot, PID, Pss, Pss_Anon, Pss_File y SwapPss de los procesos ≥ 20 MiB; rota (gzip > 2 días, borra > 30). Instalado con turno de sistema. `deploy/optimizacion/fugas/deploy.sh install|status|informe|revert`; `informe.py` calcula MiB/h de Pss_Anon por (arranque, PID) contando solo el tiempo despierto (test sintético en verde).
- Primera muestra: **`uke_hwr serve` (notas-nueva) 745 MB de PSS en reposo** (0 % CPU, 10 h arriba), el mayor consumidor de RAM. Propuesto a esa sesión activarlo por socket o descargar el modelo tras inactividad. Le siguen quickshell 539, uke-notes 220, Hyprland 134, tailscaled 88 y nextcloud 88 MB.
- **Validación con carga real (25-oct 12:45, mismo arranque de v8c que incluye el `makepkg` de uke-notes con ~10 `cc1plus` de 300–500 MB):** PSI de memoria acumulada en 35 h de uptime: `some` 0,34 s y `full` 0,29 s; `oom_kill 0`; earlyoom no mató nada; swap máxima 54 MiB, en zram con ratio 6,2:1; `pswpout` 37 613 páginas (147 MiB en total). zram 4G + MGLRU + swappiness 100 + earlyoom aguantan una compilación C++ paralela sin presión apreciable: **sin cambios**.
- El temporizador cuenta solo tiempo despierto: la primera muestra útil es la de las 12:44, al volver de una suspensión de 02:11 a 12:44. Para ver fugas hacen falta varias horas de uso; luego `deploy.sh informe`.
- **quickshell: diagnóstico de su RAM (25-oct 12:50, solo lectura).** 561 MB de PSS, 499 anónimos. De ellos, 397 MB están en 75 mmaps anónimos de 16–83 MB: son reservas vivas (glibc devuelve con munmap los bloques grandes liberados), no fragmentación, así que `MALLOC_ARENA_MAX` o jemalloc no ayudarían. Por tamaño apuntan a imágenes decodificadas a resolución completa (un RGBA de 3200×2136 = 27 MB). El JS GC heap ocupa 38 MB y las bibliotecas ~40 MB. Candidatos en el QML (subagente): el servicio de fondo de Omarchy, cargado debajo del WallpaperEngine de serpbar y sin `sourceSize` (`Background.qml:222/238/264`); las vistas previas de la guía, creada al arrancar y nunca destruida (`ThemeWallpaperPreview.qml:190`, `WidgetPresetCard.qml:127`); `cache:true` en el engine; y las vistas previas del portapapeles sin `sourceSize`. **Enviado a plugins-tablet como propuesta; ram-optim no edita la shell** (es suya y la estaba tocando).
- **Corrección (25-oct 13:00):** el servicio de fondo de Omarchy **no** está activo (`hyprctl layers` no muestra `omarchy-background`; solo `wallpaper-bg`, `quickshell` y `qs-floating-overlay`), así que esa hipótesis queda refutada. Con la shell recién reiniciada (23 s): 516 MB de PSS, 457 anónimos y 359 MB en 61 mmaps grandes. Es **coste de arranque**, no una fuga: tras 10 h solo había crecido ~45 MB. Corrección enviada a plugins-tablet, con el método para aislar el módulo (desactivarlos de uno en uno y medir Pss_Anon). Inventario por unidad: aparte de uke-hwr (713 MB), la shell (701 MB) y las pruebas de uke-notes, ningún demonio compensa quitarlo. Los portales xdg (~85 MB) y gvfs (16 MB) dan el selector de ficheros y la papelera.

## 18. Bisección de la RAM de quickshell (25-oct 12:55–13:35, orden del dueño «hazlo tú»; turno de pantalla, todo restaurado con `cmp`)
- **Variantes de configuración** (`quickshell-ram/aislar.sh`, 22 reinicios; logs `quickshell-ram-aislar*-20261025.log`). Base en 6 arranques: 507/430/393/504/501/432 MB de PSS. El arranque es **trimodal (~390/430/500), con ±60 MB de ruido entre reinicios idénticos**. Sin widgets de escritorio, sin el teclado, el lanzador y Bitwarden, con el directorio de fondos vacío o sin blur: todo cae dentro del ruido. Con la barra de Omarchy en lugar de serpbar: 192 MB, así que serpbar cuesta en conjunto ~270 MB.
- **Código: la precarga de la guía y del selector de fondos** (`Main.qml` `Component.onCompleted`, `ensureWidgetItem("guide"|"wallpaper")`). A/B intercalado, 5+5 (`ab-precarga.sh`): **con precarga 496/499/427/499/500 MB, sin ella 368/303/372/368/302 MB, unos −140 MB de PSS (−29 %)**; todas las medidas sin precarga quedan por debajo de todas las medidas con ella.
- **Coste:** la primera apertura de la guía tras arrancar la shell (`ab-apertura.sh`, 3+3) pasa de 1,2–1,5 s a **2,4–2,8 s (+1,2 s)**. Las aperturas siguientes no cambian. **No aplicado: lo decide el dueño** (calidad frente a RAM).
- **APLICADO (25-oct 13:40, el dueño: «Sí, aplícalo»):** parche 1b en `serpbar-tablet/adapt-serpbar.py` (idempotente, probado dos veces sobre una copia), para que no se pierda al redesplegar desde el portátil. El mismo cambio se aplicó en la tablet con turno de pantalla; copia en `/root/serpbar-Main.qml.antes-sin-precarga-*`. Tras reiniciar la shell: **Pss 368 MB / Pss_Anon 318 MB** (antes ~484/426 de media). La guía abre por IPC (`current_widget` = guide) y no hay errores de QML. Revertir: copiar la copia encima y reiniciar la shell, y quitar el bloque 1b del adaptador.
- **Acciones rápidas flotantes bajo demanda** (`ab-floating.sh`, A/B 5+5; el dueño: «Sí, aplícalo»). Con todos los módulos cargados al arrancar: 303/366/366/340/365 MB de PSS. Bajo demanda: 289/286/289/290/290 MB. Son **unos −60 MB y además mucho menos ruido entre arranques**. `Loader.active` solo para el módulo abierto, que se queda cargado una vez abierto; Timer va siempre cargado porque restaura su estado al arrancar y lo publica en la barra. Parche **1s** en `adapt-serpbar.py` (plugins-tablet renombró el mío de la precarga a 1r). Coste: la primera apertura de cada acción rápida carga su módulo (no medido: no hay IPC para abrir el panel flotante). Con 1r y 1s, quickshell pasa de ~484 a ~290 MB de PSS.
- **1s APLICADO en la tablet (25-oct ~14:05,** tras esperar el turno de pantalla de lapiz-latencia). Copia en `/root/serpbar-Floating.qml.antes-bajo-demanda-*`. Con la shell reiniciada: **Pss 298 MB / Pss_Anon 240 MB, 0 errores de QML**. Hoy, con 1r y 1s, quickshell ha bajado de ~484 a ~298 MB (−186 MB, −38 %).
- **Censo de CPU en reposo tras 1r+1s y el reloj HH:mm (25-oct ~14:10, pantalla ENCENDIDA a brillo 839, con cable):** CPU total **0,9 % de 8 núcleos** (antes 3,1 % con la pantalla apagada, 24-oct). quickshell **0,32 %** de 1 núcleo (antes 2,10 %), uke-touchd 1,92 % (antes 4,83 %; su pid es nuevo, así que lo ha reiniciado la sesión del lápiz y esa mejora puede ser suya), tailscaled 0,45 %, Hyprland 0,05 %. 4,2 forks/s.

## 19. Primera revisión de los registros (25-oct 22:50, solo lectura; sesión revisión-logs)
Datos: `uke-fugas` 25-oct 12:44 → 21:03, **26 muestras ≈ 4,2 h despierta** (la tablet durmió 14:55–19:12; arranque `9254bce3` = v8c, uptime 1 d 21 h). `uke-bateria` 19 → 25-oct 22:52. Nada cambiado en la tablet.
- **Sin fugas sostenidas.** `fugas/deploy.sh informe` (MiB/h de Pss_Anon despierta): tailscaled −5,7, nextcloud −9,1, Hyprland −12,2, rnote −21,9 (todos bajan), mpv 0,0.
- **quickshell (pid 217116, el de 1r+1s):** Pss_Anon 242 → 256 → 239–243 (14:04–14:55), luego **272–274 MB planos de 19:12 a 21:03** (Pss 320–327). El informe da +12,8 MiB/h, pero es un escalón de ~+30 MB alrededor del uso de la tarde y después una meseta de 2 h, no una pendiente. Línea base nueva: **~325 MB de Pss** (frente a 298 recién reiniciada). Vigilar en la próxima revisión.
- **uke-notes: escalón grande, no fuga.** Cada proceso arranca a ~100–230 MB de Pss y, a los pocos minutos de uso, salta a **~890–946 MB (865–903 anónimos)** y se queda plano: pid 57925 de 214 a 946 entre 12:54 y 13:04; pid 207062 de 107 a 893 entre 13:54 y 14:04, y luego **891 MB idénticos durante 7 h** (19 muestras). El +131,8 MiB/h del informe es ese escalón. ~0,9 GB anónimos es el mayor consumidor de RAM en uso; candidato a que notas-nueva lo mire (¿caché de páginas renderizadas o del modelo dentro del proceso?). **No investigado aquí** (hipótesis).
- **uke-hwr: el cierre por inactividad funciona.** El proceso viejo (pid 55452, 699 MB anónimos, sin cierre) desaparece entre 13:44 y 13:54 (reinstalación por notas-nueva). El nuevo (pid 241513) aparece a las 19:22 con 522 MB y **ya no está en la muestra de las 19:32**; el journal lo confirma: `19:31:58 … sin peticiones desde hace 600 s: salgo` y `Consumed 3.735s CPU … 502.4M memory peak`. A las 22:51 volvió a arrancar por socket al abrir uke-notes (pruebas de otra sesión con `systemd-inhibit … uke-notes-pruebas`). Un BrokenPipeError a las 19:21:58 (cliente cerrado a mitad de respuesta) quedó en el journal sin efecto.
- **Energía v8c frente a v8b: no comparable.** `energia-kernels.sh` → «Sin cubos comparables»: v8b tiene 1 fila desenchufada y **v8c ninguna** (desde el flash del 24-oct 02:54 solo hay `Charging`/`Full`; las filas `Full` con 0,8 W son con el cargador puesto). Suspensiones sin cable: 0 y 0. Referencia histórica (kernels anteriores, 19–23 oct, informe sobre copia saneada): power-saver **1,05 W** (1135 min), balanced 1,97 W, performance 2,57 W. **Para medir v8c hace falta ≥1–2 h de uso desenchufado** (y una noche suspendida sin cable para el drenaje en suspensión).
- **Fallo encontrado: `uke-bateria-informe` revienta en la tablet** (`ValueError: invalid literal for int()` con `\x00…`): los CSV de 20, 22, 23 y 24-oct tienen bloques de NUL (4096/278/276/276 bytes) de apagados sucios (el reinicio espontáneo de 24-oct 00:32 y anteriores). En el PC, con `tr -d '\000'`, funciona. Propuesta (no aplicada, toca la tablet): ignorar las filas con `ts` no numérico en `uke-bateria-informe` (una línea). `energia-kernels.py` ya las tolera.
- Otro detalle: el logger de batería no tiene filas entre 24-oct 03:32 y 25-oct 00:51 (la tablet estuvo suspendida con cable 21 h; `suspensiones.csv` registra 76 708 s), coherente, no es un fallo.

## 20. sync_state forzado en caliente (25/26-oct 23:16–00:08, orden del dueño; tablet desenchufada, por Tailscale; turno de sistema)
- **1.er intento fallido sin efecto:** `state_synced_store` hace `strcmp("1", buf)`, así que `echo 1` (que manda "1\n") devuelve EINVAL y no se soltó nada. Sus medidas sirven de **base**: 656–689 mA (pantalla a 512, CPU 13–22 ticks/s). Corregido con `printf 1` y una parada si no pasa a 1 (`deploy/optimizacion/sync-state/forzar-sync-state.sh`).
- **2.º intento: los 11 proveedores soltados** (`state_synced=1`): ade0000 camcc, 3d90000 gpucc, 1f40000, las interconexiones 1700000/1600000/1400000/24100000/soc:interconnect@1, af00000 dispcc, 100000 gcc y genpd cluster-pd. **Salud correcta en cada paso** (DSI activa, wlan0, Hyprland y 0 errores en dmesg). Reguladores RPMh excluidos (p. ej. ldob4 alimenta la PHY de UFS).
- **Energía: sin ahorro medible.** La actividad (CPU de 38 a 330 ticks/s y audio) tapa cualquier efecto por proveedor. Con CPU parecida, antes 656–689 mA y después 726–752 mA. Reposo de clúster: gold de ~22 a ~36 s/min y prime de ~36 a ~52 s/min, que sugiere una mejora, pero no se nota en la corriente; silver sigue en ~0 y genpd cluster-pd sigue «on». Logs: `archivo/logs/sync-state-20261025-2340.log` y `sync-state-medida-final-20261026.log`.
- Queda así hasta el próximo reinicio, que lo deshace todo. **No se hace persistente** sin una medida limpia (tablet sin tocar ~15 min, pantalla fija) que demuestre ahorro. Si se confirma, la persistencia sería un servicio que, ya arrancado el escritorio, haga `printf 1` en este orden.
- **Datos del registro de batería, misma noche (26-oct 01:36; uke-bateria-log, desenchufada, perfil balanced, 60 Hz, brillo 25 %):** antes de sync_state (23:17–23:57) **2,90 W** (CPU < 6 %, n=18; 2,94 W con CPU < 10 %, n=28). Después (≥ 23:57) **3,03 W** (CPU < 6 %, n=11; 3,18 W con CPU < 10 %, n=41). **sync_state no ahorra; como mucho +0,1 W, dentro del ruido. NO se hace persistente** (el próximo reinicio lo deshace).
- **Perfiles de CPU:** el histórico (20–26 oct) solo tiene datos de `balanced` a igual brillo y Hz con CPU < 10 %, así que no hay A/B posible con lo que ya existe. Lo que sí sale es que **el brillo manda**: balanced a 60 Hz gasta 1,87 W con brillo 0–9 % (n=67) frente a 3,08 W con 20–29 % (n=72), **+1,2 W**, más que todo lo optimizado en software.
