# Rendimiento de la uke — diagnóstico medido y cambios reversibles (10-nov-2026)

> Sesión `rendimiento-20261110`. Kernel `7.2.9-senemos.1.4054.3-ouke10` (v8e), 8 núcleos
> (3×A520 1,90 + 4×A720 2,61 + 1×X4 2,80 GHz), 7.443 MiB de RAM, zram 8 GiB (zstd, tope 3.584 MiB
> de RAM real), panel DSI-1 3200×2136@120 Hz con `scale=2`, Mesa 26.2.6 + `vulkan-freedreno`,
> Steam con `proton_11-arm64` + FEX-Emu **FEX-2607-76-g37265b1** (juego `compatdata/2057760`,
> *Esoteric Ebb*, Unity x86-64).
>
> Medición: 16:38–17:02 del 10-nov-2026, por SSH, **sin reiniciar, sin relanzar el juego** y sin
> tocar SSH/Tailscale.

## 1. Resumen en cinco líneas

1. **El cuello de botella del juego no es la GPU: es la memoria.** El 10-nov a las 16:25 el sistema
   pasó de 0,04 % a **85,6 %** de PSI de memoria (porcentaje de tiempo con las tareas paradas
   esperando memoria) mientras el kernel tenía **3,73 GiB del juego en zram** y **4,7 GiB de caché de
   ficheros** que se podía tirar sin coste: `vm.swappiness=100` estaba eligiendo exactamente al revés.
2. Consecuencia: el juego no iba lento *por falta de CPU o de GPU*, iba lento **porque cada página que
   tocaba había que descomprimirlo de zram** (ratio 4,8:1; 3,7 GiB en 780 MiB de RAM). Ese es el
   `41 % sy` y la `load 34` que se veían.
3. **La GPU no está ociosa ni falta potencia: falta presupuesto de píxel.** A 3200×2136@120 Hz el
   compositor solo ya tiene la GPU al **835–950 MHz el 44 % del tiempo de encendido** con un
   escritorio quieto; a un juego de Unity en esa resolución no le queda casi nada.
4. **En reposo se queman ~0,9 de los 8 núcleos**: Steam (0,6) + quickshell (0,16) + táctil (0,05) +
   kworkers de WiFi (0,14). Con el juego, esa mitad de núcleo compite por la X4 con el bucle principal.
5. Aplicado hoy: `swappiness 100→60`, `min_free_kbytes` 44→128 MiB, y dos herramientas nuevas
   (`uke-juego` modo juego en caliente, `uke-juego-sonda` que graba la próxima sesión de juego). Plan
   de kernel priorizado en §9. **No se ha recompilado ni flasheado nada.**

## 2. Línea base en reposo (16:38–16:41, recién arrancada a las 16:28)

| Medida | Valor |
|---|---|
| `load average` | 3,58 / 2,95 / 1,57 al empezar; 0,41 al final (con Steam ya asentado) |
| CPU | 7,2 % us, 3,4 % sy, 0,0 % wa, **88,8 % id** |
| RAM | 3.847 MiB usados, 4.509 buff/cache, **3.576 MiB disponibles** |
| Swap/zram | 3,5 MiB (prácticamente sin usar) |
| PSI memoria | 0,00 / 0,00 / 0,00 (avg10/60/300) |
| GPU | 255 MHz de 950, gobernador `simple_ondemand` |
| Térmicas | 56,8 °C en el sensor más caliente (sin throttling) |
| Ventana abierta | **solo una**: Steam 1100×700, sin pantalla completa |

Consumo por proceso (top con 2 muestras separadas, % de **un** núcleo):

| Proceso | % CPU | RSS | Nota |
|---|---|---|---|
| `steamwebhelper` ×3 | 31,1 + 16,3 + 12,3 | 628 MB + 575 MB + 149 MB | **≈0,6 núcleo** con la UI quieta |
| `quickshell` | 16,2 (pico) | 433 MB (360 MB PSS) | la barra |
| `kworker/u32:2,3` (`qca_wq`) | 8,4 + 6,0 | — | driver WiFi ath11k |
| `uke-touchd-pen.py` | 4,8–5,8 | 20 MB | **tiene IRQ** (`gpiochip6` línea 54, flanco de subida), no sondea |
| `Hyprland` | 2,8–3,0 | 168 MB | |
| `Xwayland` | 3,6 | 137 MB | |

GPU desde el arranque (`trans_stat`, ~700 s de encendido): **950 MHz 142,7 s (20 %)**, 835 MHz
170,0 s (24 %), 736 MHz 57,0 s, 255 MHz 288,3 s (41 %). Con la pantalla en un escritorio quieto.
Es el precio de componer 6,84 Mpx a 120 Hz.

## 3. La sesión de juego del 10-nov (`/var/log/uke-informes/2026-11-10.csv`, cada 5 min)

El propietario jugó entre ~16:10 y las 16:28, y reinició a mano a las 16:28 (no fue panic ni OOM:
el arranque anterior termina limpio en el CSV).

| Hora | RAM disp. | Swap | RAM de zram | PSI memoria avg300 | W |
|---|---|---|---|---|---|
| 16:05 | 3.822 MiB | 770 MiB | 150 MiB | 0,00 % | 2,9 |
| 16:10 | 3.228 MiB | 413 MiB | 92 MiB | 0,04 % | 6,5 |
| 16:15 | **1.300 MiB** | **3.686 MiB** | 772 MiB | **5,39 %** | 8,2 |
| 16:20 | 1.477 MiB | 3.722 MiB | 779 MiB | **61,40 %** | **41,5** |
| 16:25 | 1.460 MiB | 3.730 MiB | 780 MiB | **85,57 %** | 38,2 |
| 16:28 | reinicio del propietario | | | | |

Lectura:

- **En 5 minutos el juego pasó de 0,4 a 3,7 GiB en swap.** El ratio de compresión es excelente
  (3.730/780 = **4,8:1**, zstd hace bien su trabajo), pero no es gratis: cada falta de página cuesta
  una descompresión.
- **PSI de memoria 85,6 %**: el sistema pasa el 85 % del tiempo con procesos durmiendo esperando
  memoria. Eso es lo que se percibe como «casi parado», y con `load 34` el scheduler tiene 34 tareas
  listas para 8 núcleos.
- **Con 1,46 GiB «disponibles» y aun así thrashing.** No era falta de RAM libre: era que el kernel
  había mandado 3,7 GiB de memoria **anónima caliente** (el juego) a zram y se había quedado con
  **4,7 GiB de caché de ficheros** del ext4, que es re-leíble y por tanto lo barato de tirar.
- Ese reparto lo decide `vm.swappiness`. Estaba en **100**, que le dice al kernel «trata la anónima
  igual de barata que la de ficheros». Con 7,4 GiB de RAM y un juego que necesita ~5 GiB anónimos,
  es la decisión equivocada.
- `Committed_AS` llegó a 35 GB según la medición previa del propietario (ahora, en reposo, 7,05 GB):
  hay mucho overcommit (`vm.overcommit_memory=0`), así que las reservas se conceden y luego se
  pelea por lo real. **No se ha tocado**: con memoria GC el overcommit estricto hace que los juegos
  revienten en vez de ir lentos, y es peor experiencia.

## 4. Los cuatro cuellos de botella, por orden de impacto

1. **Thrash de memoria (medido, el que explica «MUY malo»).** §3.
2. **Presupuesto de GPU en el compositor (medido).** 3200×2136@120 Hz con `scale=2`. La GPU está a
   835–950 MHz el 44 % del tiempo con el escritorio quieto, y además
   `directScanoutBlockedBy: user settings` + `render:direct_scanout = 0`: **cada fotograma del juego
   se copia entero por el compositor** en vez de entregarse directo al KMS.
   `allow_tearing = false` en los valores por defecto de Omarchy.
3. **Ruido de fondo de CPU (medido).** 0,6 núcleo de Steam + 0,16 de quickshell + 0,14 de WiFi +
   0,05 del táctil. En un SoC 1+4+3, cuando el juego pide la X4 (cpu7, 2,8 GHz) el `steamwebhelper`
   ya la está usando para animar la tienda.
4. **Traducción x86 (no medida en caliente).** FEX-2607 traduce un juego Unity; el coste real no se ha
   podido medir (no se ha relanzado el juego). Queda instrumentado para la próxima vez (§10).

## 5. Cambios aplicados y su reversión exacta

Copia de todo lo tocado en **`/home/omarchy/backups/uke-perf-20261110/`** (en la tablet).

### 5.1 `vm.swappiness` 100 → 60 — el cambio importante

`/etc/sysctl.d/99-uke-zram.conf` (con el razonamiento y la reversión escritos dentro).
Aplicado en caliente y persistente.

- **Qué hace**: el kernel tira caché de ficheros (re-leíble) antes que páginas anónimas calientes.
- **Reversión**: `sysctl -w vm.swappiness=100` (al instante), o dejar el valor 100 en el fichero.
- **Cómo saber si sirvió**: en la siguiente sesión, `PSI memoria avg300` debe quedarse por debajo de
  ~10 % y el swap por debajo de ~1 GiB con el juego. Si sigue subiendo, el siguiente paso es **40**
  (no hay nada más que ganar bajando más).

### 5.2 `vm.min_free_kbytes` 45056 → 131072

`/etc/sysctl.d/98-uke-vm.conf`, línea añadida al final.

- **Qué hace**: reserva 128 MiB (antes 44) para que las asignaciones grandes de buffers de GPU/Vulkan
  no caigan en reclaim directo (que es lo que produce los parones de PSI).
- **Coste**: 84 MiB de RAM que no usa nadie más.
- **Reversión**: `sysctl -w vm.min_free_kbytes=45056` y borrar la línea.

### 5.3 `uke-juego` — modo juego en caliente (nuevo, `/usr/local/bin/uke-juego`)

No se aplica solo: lo lanza el propietario (o la sesión) al empezar a jugar.
`uke-juego on` / `off` / `estado`. Guarda el estado previo en `/run/uke-juego.estado`.

| Qué toca | Antes → en juego | Por qué (medido) |
|---|---|---|
| `devfreq 3d00000` `min_freq` | 255 → **633 MHz** | el devfreq **no tiene gobernador `performance`** (escribirlo da `EINVAL`) y `target_freq` es de solo lectura: la única palanca es el suelo. Con `simple_ondemand` sigue pudiendo llegar a 950. |
| `devfreq 3d00000` `polling_interval` | 50 → **20 ms** | rampa de reloj más rápida (escribible, comprobado) |
| `devfreq 1d84000.ufshc` `min_freq` | 100 → **403 MHz** | cargas de assets de Unity: el UFS no se queda a 100 MHz |
| Hyprland `render:direct_scanout` | 0 → **2 (auto)** | con el juego a pantalla completa el buffer va directo al KMS: se ahorra una copia de 6,84 Mpx por fotograma. Comprobado que el motivo de bloqueo pasa de `user settings` a `windowed mode` (o sea: armado y esperando una ventana completa). |
| `nice` de `steamwebhelper` y `quickshell` | 0 → **+10** | 0,6 + 0,16 de núcleo que dejan de competir por la X4 |
| `ionice` de `steamwebhelper` | — → **clase idle** | compila shaders de fondo sin adelantar al juego |

- **Reversión**: `uke-juego off` (devuelve el estado guardado) o, si se perdió el estado, un reinicio
  del compositor + `echo 255000000 > .../min_freq`. Quitar del todo: `rm /usr/local/bin/uke-juego`.
- **Ojo, trampa comprobada**: en Hyprland 0.56 con parser Lua **`hyprctl keyword` no funciona**
  («keyword can't work with non-legacy parsers. Use eval.»); cualquier ajuste en caliente va por
  `hyprctl eval 'hl.config({...})'`. Esto afecta a cualquier sesión futura que intente `keyword`.
- **Si un juego se ve negro o gris** con el modo juego: `uke-juego off`. Es el único cambio que
  podría manifestarse así.

### 5.4 `uke-juego-sonda` — sonda automática (nuevo, servicio `uke-juego-sonda`)

Detecta el juego por prefijo de Proton (`uid 1001` + `steamapps/compatdata/<appid>` en el cmdline),
y mientras dura escribe una muestra cada 1 s (los primeros 120 s) y luego cada 5 s en
`/var/log/uke-perf/juego-AAAAmmdd-HHMM.csv`: CPU por grupo de procesos (juego / steamwebhelper /
steam / quickshell / Hyprland / Xwayland / resto), PSI de memoria, `/proc/meminfo`, swap, zram
(`mm_stat`), `/dev/shm`, `/tmp`, frecuencia de GPU, térmica máxima y los 3 mayores RSS.

- Coste medido en reposo: **0,42 % de un núcleo**. Solo lectura, `ProtectSystem=strict`,
  `MemoryMax=64M`, `Nice=10`.
- Probado de punta a punta con un juego simulado (15 muestras, columnas cuadradas contra `df` y
  `/sys`); se corrigieron en la prueba tres fallos (PSI en bytes vs str, desfase de 4 columnas y
  autodetección del propio `ssh` como juego).
- **Reversión**: `systemctl disable --now uke-juego-sonda` y borrar
  `/etc/systemd/system/uke-juego-sonda.service` + `/usr/local/bin/uke-juego-sonda`.

### 5.5 Lo que se ha mirado y **no** se ha tocado (a propósito)

- **Compresor de zram (zstd)**: 4,8:1 es un resultado excelente. Pasar a lz4 bajaría la CPU de
  descompresión pero el mismo swap ocuparía **~1,5 GiB de RAM en vez de 780 MiB**, que es justo lo
  que falta. No se cambia sin medir.
- **Tope de zram (3.584 MiB)**: nunca se llegó a él (máximo 780 MiB). No es el problema.
- **`/dev/shm` (3,7 GiB = mitad de la RAM)**: con el juego, `Shmem` llegó a 3,4 GiB. Si eso es
  `/dev/shm`, estaba al 92 % y Proton/DXVK pueden fallar por `ENOSPC`. **Hay que medirlo antes de
  subirlo** (la sonda lo graba: columna `shm_dev`).
- **Frecuencia de refresco / VRR**: cambiar a 60–90 Hz ahorra GPU, pero reflúye ventanas y el
  propietario quiere 120 Hz para el dedo. `misc:vrr` está a 0 y el panel no anuncia VRR; queda como
  propuesta, no como cambio.
- **`vm.overcommit_memory`**: ver §3.
- **`earlyoom`** (`-m 12 -s 100`): funcionó como debía (no mató nada con 1,4 GiB disponibles).
- **Reiniciar, flashear, tocar SSH/Tailscale**: nada de eso se ha hecho.

## 6. Estado del kernel que importa para el rendimiento (de `/proc/config.gz`)

```
CONFIG_HZ=250                      CONFIG_THP_SWAP=y         CONFIG_TRANSPARENT_HUGEPAGE=y (madvise)
CONFIG_LRU_GEN=y                   # CONFIG_LRU_GEN_ENABLED is not set   (activo en runtime: 0x0003)
CONFIG_SCHED_CLASS_EXT  -> NO EXISTE  (no hay sched_ext ni scx_*)
CONFIG_DAMON            -> NO EXISTE
# CONFIG_UCLAMP_TASK is not set
CONFIG_ZRAM=m  (comp: lz4 + zstd)   # CONFIG_ZSWAP is not set   # CONFIG_ZRAM_WRITEBACK is not set
CONFIG_PREEMPT_DYNAMIC=y (full)     CONFIG_PSI=y               CONFIG_MEMCG=y
```

Devfreq de la GPU (`3d00000.qcom,kgsl-3d0`): OPP 255/353/500/633/684/736/835/900/950 MHz,
`available_governors = userspace simple_ondemand` (no hay `performance` ni el `msm-adreno-tz` de
Android), `target_freq` es `-r--r--r--`.

## 7. Plan de kernel (v8f) — priorizado, **no ejecutado**

Nada de esto se ha compilado ni flasheado: hace falta el OK del propietario y una ventana con cable
y batería. La mecánica ya existe y se copia de v8e:
`build/gates/build-v8e.sh` (árbol en `kernel/pokes/optim-ouke6/linux-7.2.9-v8e`, `scripts/config`
sobre `.config`, clang 23.1.4), `build/gates/repack-senemos-v8e.py`,
`build/gates/mk-modules-v8e.sh`, `build/gates/flash-senemos-v8e-gated.sh`.
Para v8f: clonar el árbol, `LOCALVERSION=-senemos.1.4054.3-ouke11`, `KBUILD_BUILD_VERSION=12`,
`repack-senemos-v8f.py`, `mk-modules-v8f.sh`, **recompilar todos los `.ko`** (`MODVERSIONS` está
apagado: cualquier cambio de config invalida los de ouke10).

| # | Cambio | Impacto esperado | Riesgo | Cómo se revierte |
|---|---|---|---|---|
| **P1** | `CONFIG_SCHED_CLASS_EXT=y` (+`BPF_SYSCALL`, `BPF_JIT`, `DEBUG_INFO_BTF`) y usar **`scx_lavd`** (`scx-scheds`, no instalado) | **Alto** en fluidez: el SoC es 3+4+1 y scx_lavd está diseñado exactamente para híbridos y juegos (sesgo a núcleos de capacidad, sin migraciones tontas). Es lo único que ataca el reparto de los 8 núcleos con `load 34`. | Medio: scheduler nuevo. Se carga **en runtime** (`scx_lavd &`), así que si va mal se mata el proceso y se vuelve a CFS sin reflashear. | `pkill scx_lavd` / no cargarlo. Volver de kernel: `flash-senemos-v8e-gated.sh --rollback v8d` o reflashar v8e. |
| **P2** | gobernador devfreq para kgsl: exponer `performance`/`msm-adreno-tz` y hacer `target_freq` escribible | **Medio-alto**: hoy el reloj de GPU solo puede subir por `simple_ondemand` a 50 ms; un `msm-adreno-tz` con histéresis sube antes y sostiene mejor. Complementa el `min_freq` de `uke-juego`. | Medio: código de gobernador traído de downstream; hay que probar que no se queda clavado. | El gobernador se elige por sysfs; si no convence, `simple_ondemand`. Kernel anterior por rollback. |
| **P3** | `CONFIG_LRU_GEN_ENABLED=y` (MGLRU desde el arranque en vez de encendido por sysfs) | **Bajo-medio**: ya está activo (`0x0003`); hornearlo quita una dependencia y permite `min_ttl_ms` desde el arranque. MGLRU decide mejor bajo presión, que es justo el caso del §3. | **Bajo**. | Ya es el comportamiento actual. |
| **P4** | `CONFIG_DAMON=y` + `DAMON_VADDR`/`DAMON_SYSFS` | **Medio si el thrash sigue**: reclaim proactivo (DAMOS) sobre las regiones frías antes de que el asignador se atore. | Medio: hay que afinarlo; sin afinar puede robar páginas calientes. | `echo off > /sys/kernel/mm/damon/admin/kdamonds/0/state`. |
| **P5** | `CONFIG_UCLAMP_TASK=y` | **Bajo-medio**: permite que el lanzador del juego pida `uclamp.min` alto y el scheduler lo mande a la X4. | **Bajo**. | Nada lo usa hasta que se le ponga. |
| **P6** | `CONFIG_HZ=250 → 1000` | **Bajo**: menos granularidad de temporizador para rampas y entrada; sube el coste en reposo (la tablet vive de la batería). | Bajo, pero afecta a todo el sistema y al consumo. **No lo pondría antes que P1–P3.** | Rollback de kernel. |

**Descartado a propósito**: `ZSWAP` (ya hay zram y no hay dispositivo de bloques de apoyo),
`ZRAM_WRITEBACK` (no hay swap de disco detrás), `TRANSPARENT_HUGEPAGE_ALWAYS` (con presión de
memoria, la compactación de THP añade parones), `overcommit_memory=2` (haría fallar reservas del
juego).

## 8. Qué medir después (y con qué)

La sonda ya lo graba sola en la próxima partida; para leerla:

```bash
# en la tablet
ls -l /var/log/uke-perf/
# curva de las tres cifras que deciden: memoria, swap y CPU del juego
awk -F, 'NR==1 || NR%6==0 {printf "%s psimem300=%s swap=%sMB juego_cpu=%s%% steam=%s%% gpu=%sMHz\n",
  $2,$10,$18/1024,$28,$29,$24}' /var/log/uke-perf/juego-*.csv
```

Criterio de éxito de los cambios de hoy: **PSI memoria avg300 < 10 %** y **swap < 1 GiB** con el
juego, y que `pcpu_juego` sea mayor que `pcpu_steamweb`. Si el PSI sigue alto con el swap bajo, el
problema ya no es memoria y toca mirar GPU/FEX.

Además, en la próxima sesión conviene medir lo que hoy no se ha podido:
1. **Qué es el `Shmem` de 3,4 GiB**: `du -sh /dev/shm /tmp` y `ls -l /dev/shm | sort -k5 -n | tail`
   con el juego. Si es `/dev/shm`, hay que decidir entre subirlo y quitarle basura.
2. **FPS reales y resolución interna del juego** (ajustes de *Esoteric Ebb*): si renderiza a
   3200×2136 no hay GPU que lo mueva; bajarlo a 1600×1068 es la mejora más grande que queda sin
   tocar el kernel. `gamescope` (no instalado) haría el escalado; instalarlo es decisión del dueño
   (`pacman`, y mirar antes `/etc/pacman.d/uke-hold.conf`).
3. **Si `direct_scanout` engancha** con el juego a pantalla completa:
   `hyprctl monitors | grep directScanout`.
4. **Reparto de CPU por proceso durante el juego** (`pcpu_juego` frente al resto), que es lo que
   dirá si P1 (sched_ext) merece la pena.

## 9. Lo que no se ha podido medir

- **Nada en caliente con el juego**: no se ha relanzado (regla de la sesión). Todo el diagnóstico del
  juego sale del CSV de 5 min de `uke-informe5` y de las cifras que aportó el propietario
  (`Committed_AS 35 GB`, `Shmem 3,4 GiB`). Por eso la sonda queda instalada.
- **FPS, tiempo de fotograma y uso de GPU del juego**: hacen falta dentro de la partida.
- **Coste real de FEX**: sin perf en caliente no se puede separar traducción de render.
- **Si `direct_scanout` y el suelo de GPU mejoran algo de verdad**: hay que verlo con el juego; por eso
  son conmutables y no se han dejado puestos.
- **VRR**: el panel no lo anuncia (`vrr: false` en Hyprland); no se ha probado a forzarlo.

## 10. Ficheros

| Dónde | Qué |
|---|---|
| `deploy/rendimiento/uke-juego` | modo juego en caliente (fuente en el repo; instalado en `/usr/local/bin/`) |
| `deploy/rendimiento/uke-juego-sonda` | sonda de la sesión de juego (fuente en el repo; instalado + servicio) |
| `/etc/systemd/system/uke-juego-sonda.service` | servicio de la sonda |
| `/home/omarchy/backups/uke-perf-20261110/` | copia de los ficheros tocados, `sysctl -a`, `/proc/config.gz` y el estado previo; con `LEEME.md` de reversión |
| `/var/log/uke-perf/` | las muestras de la sonda y `marcas.log` (cuándo se puso y quitó el modo juego) |
