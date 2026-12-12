# Memoria, disco y CPU por proceso: registro `semana-20261027` (parcial, 27-oct 22:43 a 28-oct 15:26)

Medido el 28-oct-2026 entre las 15:27 y las 15:50 (hora de la tablet, CET). Fuentes: `rapido-*`, `lento-*`, `journal-*` y `eventos.jsonl` del registro;
`journalctl -b -1` de la tablet (el arranque `ba76d33f`, 21:18 a 13:30); `/proc`, `/sys` y `ps` en vivo en la tablet (solo lectura, arranque
`ba6f8229` con 16 a 30 min de vida, así que los contadores `/proc/*/io` son de ese arranque y no del periodo). Nada se modificó en el repo ni en la tablet.
Ojo con la muestra rápida: hay un hueco de 107 min (cuelgue 13:30 a 15:16) y el contador de disco se reinicia en el arranque; las cifras de disco
cubren 14,9 h de muestras reales.

Convención: **[V]** verificado con la evidencia citada; **[H]** hipótesis, no verificada.

---

## 1. Hallazgos verificados

### 1.1 Presión de memoria: 12 episodios, todos con una compilación en la tablet

El umbral de episodio es `disp_mb < 1500` o `PSI memory some10 > 2`. Cada fila lleva: la unidad de systemd que lo explica (`session-N.scope` del
journal de la tablet: «Consumed … X CPU time over Y wall clock time, Z memory peak»), el pico de memoria de esa unidad, y las medidas del registro.

| # | Hora | Qué corría (unidad: pico de RAM, CPU, duración) | Mínimo `disp_mb` | Swap máx (zram) | PSI mem some/full máx | Consecuencia |
|---|---|---|---|---|---|---|
| 1 | 23:59–00:02 | `makepkg` uke-notes (`session-1037`: 4,5 GiB, 14,7 CPU-min en 2 min 46 s; `rcc` en el journal; `cc1plus` 4 477 MB sumados) | 725 | 3 692 | 6,6 / 5,4 | swap 1 171 → 3 692 MB en 2 min |
| 2 | 00:13–00:18 | `makepkg` otra vez (`session-1162`: 4,7 GiB, swap pico 756 MB) y a las 00:16 una tercera (`session-1183`: 4,9 GiB) | 648 | 3 398 | 5,0 / 4,0 | **OOM del kernel a las 00:13:31** (`kswapd0 invoked oom-killer`, GFP_KERNEL, order 0): mata `steamwebhelper` (adj 300). earlyoom no actuó (swap libre 17 %, su umbral es ≤10 %) |
| 3 | 02:24–02:29 | `cargo build --release` (app-estudio, `rustc` 3 018 MB; `session-1662`: 3,3 GiB, 32 CPU-min en 12 min 45 s, swap pico 1 GiB) | 1 040 | 3 523 | 7,4 / 7,2 | |
| 4 | 05:39–05:40 | `cargo` (`session-2123`: 3,7 GiB, 29 CPU-min en 11 min 47 s) | 973 | **4 052 de 4 095 (lleno)** | 11,2 / 11,2 | zram agotado |
| 5 | 06:03 y 06:14–06:16 | `cargo` (`session-2128`: 4,0 GiB) y justo después `makepkg` (`session-2131`: 4,9 GiB, 20 CPU-min en 3 min 36 s) | **249** | 3 970 | 8,0 / 6,7 | **earlyoom mata 4 procesos de Firefox a las 06:15:51–52** (`journalctl -u earlyoom`) |
| 6 | 08:13 y 08:33–08:34 | `cargo` (`session-2866`: 4,4 GiB, 29 CPU-min) y `makepkg` (`session-2871`: **5 GiB**, `cc1plus` + `moc` + `ld`) | **188** (mínimo del periodo) | 2 108 | 4,5 / 4,1 | sin muertes: earlyoom veía el swap al 48 % libre |
| 7 | 11:32–11:35 | `makepkg` uke-notes (`session-3620`: 4,4 GiB, swap pico 1,2 GiB; `makepkg.log` termina 11:36:31, paquete `uke-notes-0.2.1-16`) | 402 (earlyoom vio **174 MB**) | 3 233 | **13,8 / 11,6** (máx. del periodo) | **earlyoom mata 4 procesos de Firefox, 11:35:07–08** (swap libre 401 MB = 9,8 %) |
| 8 | 11:52 | `cargo` (`session-3627`: 4,1 GiB, 26 CPU-min en 11 min) | 1 303 | 2 485 | 1,7 / 1,7 | |
| 9 | 13:23 | `cargo` lanzado por SSH a las 13:22 (la última antes del cuelgue de las 13:30) | 1 272 | 1 676 | 0,4 | **cuelgue a las 13:30:01** (sin rastro en el kernel; correlación, causa no probada) |
| 10 | 15:21–15:24 | `cargo` otra vez tras el reinicio (binario 15:24:53) | 4 230 (sin presión) | 0 | ~0 | 99–100 °C en el núcleo prime |
| – | 02:06–02:36 | `claude-desktop` 1,5–1,8 GiB + `Isolated Web Co` 1,7 GiB + Firefox: no es compilación | 2 674 | — | — | sin presión |
| – | 22:35 (antes del registro) | `cargo -j3` (`session-148`: 3,8 GiB, 19 CPU-min en 7 min) | — | — | — | citado en NOTAS 22:30 |

Resumen medido [V]:
- **Quién compiló.** Dos trabajos, ambos lanzados por SSH como root desde el PC (`100.64.0.10`; el journal del arranque anterior abre ~2 300 sesiones de logind en 16 h, 2,4/min de media (id de sesión hasta 3 630)):
  1. `cargo build --release --locked -p app-estudio -j3` sobre `/home/omarchy/tutor-pkg-rs/tutor_rs`, objetivo `/root/tutor-rs-target` (2,7 GiB en disco,
     `.cargo/registry` 812 MB, `.rustup` 498 MB). `Cargo.toml`: `lto = "thin"`, sin `codegen-units` ni `opt-level` propios (por defecto `opt-level 3`). Siete pasadas
     en el periodo: 02:23, 05:38, 06:00, 08:10, 11:49, 13:22 y 15:16, cada una de 11–13 min y 26–32 CPU-min, con 3,3–4,4 GiB de pico **a pesar de `-j3`**
     (la fase de LTO + el codegen de Slint pesan más que el número de jobs).
  2. `makepkg` de uke-notes en `/home/omarchy/Projects/uke-notes/pkg` (pkgrel 16 al terminar), seis pasadas: 23:59, 00:12, 00:16, 06:13, 08:31 y 11:32, de 3–4 min
     y 15–20 CPU-min. El `PKGBUILD` hace `cmake --build build` **sin `-j`**: ninja usa nproc+2 = **10 jobs** de `cc1plus`, ~450 MB cada uno, y de ahí los
     4,4–5 GiB. `/etc/makepkg.conf` tiene `#MAKEFLAGS="-j2"` comentado (y ninja ignora `MAKEFLAGS` de todas formas).
- **Tiempo real bajo presión**: `disp < 1 GiB` el 0,7 % del tiempo (6,5 min), `< 500 MB` 1,5 min. Los PSI acumulados del arranque `ba76d33f` suman solo
  **53 s de `memory some` y 48 s de `full`** en 16 h, más 44 s de `io some`. El problema no es la lentitud sino las **muertes**: 1 OOM del kernel
  (steamwebhelper) + 8 procesos de Firefox por earlyoom (4 a las 06:15 y 4 a las 11:35).
- **El zram de 4 GiB se agota por tamaño, no por RAM**: razón de compresión mediana **3,9:1** (mín. 3,5, máx. 7,3), pico de `zram_comp_mb` 939 MB frente a los 3 GiB
  de `mem_limit` (`mm_stat` campo 4 = 3 221 225 472). Con 4 052 MB de datos el swap está «lleno» usando solo 0,9 GB de RAM real.
  earlyoom dispara con `mem ≤ 5 %` **y** `swap libre ≤ 10 %`: las dos muertes de Firefox ocurrieron cuando el swap bajó del 10 % libre, no cuando
  se acabó la RAM.
- **El kernel mata antes que earlyoom** en la ráfaga de `cc1plus`: el OOM de las 00:13 lo lanzó `kswapd0` con el swap al 17 % libre (earlyoom necesita ≤10 %). **[H]**: 10 `cc1plus`
  reservan ~4,5 GiB en pocos segundos y el reclaim hacia zram (descompresión/compresión zstd en núcleos LITTLE) no da abasto; no se probó.
- **No hay swap en disco** [V]: `swapon` solo lista `/dev/zram0` (4 GiB, prio 100); no existe `/swapfile`, no hay `backing_dev` en zram0 (no hay writeback), no hay
  zswap (`/sys/module/zswap` no existe). El swap no escribe en UFS.
- Línea base sin compilar (excluidas las ventanas de compilación, 1 532 muestras): `disp_mb` p50 = 3 693 MB, p5 = 2 730, mínimo 2 060 (22:49, con Chromium + Steam + uke-notes abiertos). Siempre hay 1–2 GiB de páginas viejas en zram aunque sobre RAM.

### 1.2 Escrituras a disco: 18,8 GiB medidos en 14,9 h (~30 GiB/día de uso, ~27 con el hueco)

`escritos_sect × 512` (sda, UFS), deltas entre muestras, saltándose el reinicio. Desglose en tres grupos, con las ventanas de compilación sacadas del journal de la tablet
(inicio = fin − duración de cada `session-N.scope`):

| Grupo | MiB | % | Evidencia |
|---|---|---|---|
| **Compilación** (7 `cargo` + 6 `makepkg`) | **10 989** | **57 %** | `cargo`: 1 079–1 535 MiB por pasada (media 1 440); `makepkg`: 133–387 MiB. Picos de 20–22 MiB/s: 13:22, 08:11, 15:18, 02:24, 11:49, 06:01, 05:38 |
| Hechos puntuales | 2 512 | 13 % | 01:44–02:00 (**1 998 MiB**: `pacman -U claude-desktop-4.29.0` a las 01:57 y la copia previa del paquete a `/root`; **[H]** el resto, caches de Firefox/Claude al abrirlos) y 23:03–23:07 (**514 MiB**, coincide con el core dump de `quickshell` de las 23:04; el `.zst` ocupa 7,3 MB comprimido, **[H]** el resto es el volcado previo a comprimir) |
| **Resto («reposo» + trabajo ligero)** | 5 752 | 30 % | mediana **3,2 MiB/min**, p90 14,8, p99 107. Las horas más tranquilas (04:00 y 07:00) escriben **exactamente 156 MiB/h (2,6 MiB/min = 3,7 GiB/día)**: es el suelo |

Lecturas (41,7 GiB en total): **71 % en las ventanas de compilación** (29,7 GiB). Son los compiladores releyendo el registry de cargo (812 MB), el target (2,7 GiB)
y las cabeceras: caché de página que no cabe.

Medido en vivo en la tablet (arranque nuevo, 15:32–15:44, solo lectura) [V]:
- `/proc/*/io` `write_bytes` desde el arranque (17 min): `sshd` (hijos recogidos con `wait`, incluye la compilación de las 15:16) **1,19 GB**, `systemd` 278 MB,
  **`systemd-journald` 64,6 MB**, `systemd-coredump` 12,8 MB (3 core dumps de `app-estudio-prebuild`/`ld-linux` a las 15:24–15:25), `uke-registro` 8,6 MB (casi todo el arranque),
  `quickshell` 2,7 MB.
- Ventana limpia de 120 s (otras sesiones SSH activas): `sda` +38 MB; `systemd-journald` **6,9 MB**, `systemd --user` 4,8 MB (hijos: sync de Nextcloud, hwr), `sshd` 3,7 MB,
  `jbd2/sda32-8` 1,2 MB (ext4 ya **tiene** journal: `has_journal`; `/` montado `rw,noatime` desde fstab), `uke-registro` **20 KiB** (=10 KiB/min: **el registrador cuesta
  unos 14 MiB/día; no es un problema**), `uke-bateria-log` 8 KiB.
- El tráfico SSH es enorme: **~20 sesiones/min** ahora mismo (99 en 5 min, 12 líneas de journal cada una: `Accepted`, `New session`, `su`, `Removed session`…) = 1 187
  líneas y 1,35 MB de JSON en 5 min. En el periodo: 876 sesiones nuevas el 27 y 1 433 el 28; los picos coinciden con las compilaciones
  (386 sesiones nuevas en la hora 02, 473 en la 22; solo 6 en la 04 y 10 en la 07).
- Estado de los ficheros de la tablet que escribe el logger-adyacente: `uke-fugas` cada 10 min (CSV de 78 KB), `uke-informe5` cada 5 min, `fake-hwclock-save` cada 15 min,
  `uke-rtc-offset-save` cada 30 min: todo pequeño.
- **Sync de Nextcloud** (`uke-nextcloud-sync.timer`: `OnUnitInactiveSec=3min`, `nextcloudcmd` sobre `~/Nextcloud` de 1,7 GiB): el journal registra ~1 s de CPU y 15–90 MB de
  memoria por pasada, y **4,5–7,5 MB de escrituras por pasada** (§1.2-bis): es el mayor candidato a explicar el suelo de escrituras en reposo.

#### 1.2-bis Nextcloud: escritura por pasada

Medido en vivo con un bucle de solo lectura sobre `/proc/<pid>/io` de `nextcloudcmd` (sin `strace`; el último `write_bytes` antes de que muera el proceso), dos pasadas consecutivas [V]:
**15:43:56 = 7,47 MB** y **15:47:25 = 4,55 MB** de escrituras lógicas por pasada (media 6,0 MB). A 480 pasadas/día son **2,2–3,6 GiB/día (media ~2,8 GiB/día)**, o sea ~9–10 % de los
27 GiB/día y **60–95 % del suelo de 3,7 GiB/día** (156 MiB/h) de las horas quietas. Estado de la carpeta: 1 163 ficheros, `.sync_41619dc8c477.db` de 987 KB y su `-wal` de 1 MB que crece durante la
pasada (modo WAL): cada pasada reescribe el WAL entero y lo vuelca al `.db`. **[H]** la causa es que `nextcloudcmd` (csync) actualiza la tabla de metadatos de los 1 163 ficheros en cada
pasada aunque no haya cambios; no se comprobó con `strace` (no instalado). Caveat: son bytes lógicos; si las mismas páginas se reescriben entre pasadas antes de vaciar la caché, el flujo físico
a UFS puede ser algo menor (el suelo de 2,6 MiB/min medido en `sda` es físico y encaja).

#### Desgaste de UFS [V sobre el estado, H sobre la vida]

- `/sys/devices/platform/soc/1d84000.ufshc/health_descriptor`: `life_time_estimation_a = 0x01`, `life_time_estimation_b = 0x01`, `eol_info = 0x01` (normal).
  En JEDEC 0x01 significa **0–10 % de vida consumida**. Es un SK hynix `HN8T05DEHKX073` (117 GiB visibles).
- Ritmo: 27–30 GiB/día = ~10 TiB/año de escrituras de host. **[H]** Sin TBW publicado para esa referencia, con una clase de 128 GB TLC (150–300 TBW de host, supuesto) y un
  WAF de 2–3, a este ritmo serían 15–30 años. Aunque los días de compilación fueran 50 GiB/día seguirían siendo más de 8 años. **No es un problema de vida útil**; sí lo es de
  latencia (PSI io, UFS en pie 3 h de compilación) y de energía. Se puede volver a medir el descriptor al final de la semana: debe seguir en 0x01.

### 1.3 CPU por proceso: `python3` es el demonio táctil y su coste lo subió un cambio de umbral a las 00:14

- **Qué es** [V]: `ps` en la tablet: `/usr/bin/python3 -u /usr/local/share/uke/tactil/uke-touchd-pen.py --pen` (PID 1556, lanzado por `uke-touch.service` con el drop-in
  `pen.conf`), 161 CPU-s en 1 101 s de vida = **14,6 %** de un núcleo; muestreo directo de `/proc/1556/stat` durante 10 s: 125 ticks = **12,5 %**. El resto de los
  `python3` suman <1 % (`uke_lapiz_ble` 111 ticks, `uke-pen-mapper` 58, `uke-gestures` 7, `osk-touch-tap` 3 desde el arranque). Es el `uke-touchd` de `deploy/tactil/` (el binario
  desplegado `thp_algo.py` es **idéntico** al del repo; `uke-touchd-pen.py` es el demonio con el modo lápiz).
- **El salto** [V]: el agregado `python3` de `proc_cpu_pct` pasó de una media de **5,3 %** (17 muestras de lento entre 22:44 y 00:12) a **29,3 %** (157 muestras entre 00:25 y 13:30);
  el escalón está entre 00:15 (0,22 %, reinicio del servicio) y 00:30 (30,9 %). Son los 3,95 CPU-h del informe parcial; **unas 3,6 CPU-h sobran** respecto al nivel anterior.
- **La causa, con tres pruebas** [V]:
  1. `deploy/tactil/` tiene un commit de las 00:01 (`4a4e0889`, diagnóstico de «dedo flojo») y otro de las 01:48 (`01701b77`, desplegado a las **00:14:44**): el drop-in
     `/etc/systemd/system/uke-touch.service.d/umbral.conf` fija `UKE_TOUCH_THR=300,210` (antes 600,420) y el servicio se reinició a las 00:14:44 (`journalctl -u uke-touch`).
  2. El log de 30 s del demonio incluye «pico en reposo X». Ese valor solo se calcula dentro del prefiltro rápido `quick_idle_raw` (`thp_algo.py` líneas 140–144). Hasta las 00:15:14 sale
     **numérico en cada ventana** (`+67`, `+409`, `+23`…); **desde las 00:15:44 sale `-` en casi todas** (1 543 de 1 549 ventanas desde esa hora; 6 numéricas) y el log sigue diciendo
     «reposo rápido 1800» porque `idle` también cuenta la vía lenta. O sea: el prefiltro de bytes dejó de aceptar los frames de reposo.
  3. El prefiltro descarta los bytes altos `< h` con `h = (base_min + thr_peak) >> 8`. Con la base real de esta tablet (9 728…10 068, **ancho 340**) y `thr_peak=300`, `h = 39`, y los
     nodos con valor 9 984…10 239 tienen byte alto 39, así que siempre sobra algún byte y devuelve `False`. Con 600 daba `h = 40` y funcionaba. Solo con `thr_peak ≥ 512` el prefiltro vuelve
     a cubrir una base de ese ancho. Cuando falla, cada frame (60 Hz en reposo, medido: «frames válidos 1800» cada 30 s) cae en `quick_idle`, y como `top ≥ base_min + 300` casi siempre, en
     `any(m - b >= tp for m, b in zip(mutual, self.base))`: 2 400 iteraciones de generador de Python por frame.
  - Microbenchmark en la tablet (`taskset -c 1`, núcleo LITTLE a 1,9 GHz, solo cálculo): **1 356 µs/frame = 8,1 % de un núcleo a 60 Hz**; el mismo bucle a la frecuencia mínima de
    la política 0 (441 MHz, donde pasa casi todo el tiempo según `res.cpufreq`) cuesta ~4 veces más (**~30 %**), que es lo medido. `any(map(operator.ge, mutual, ceil))` con
    `ceil = [b + tp ...]` precalculado: **811 µs (−40 %)**; `max(array)` solo: 265 µs.
- **Sin explicar** [H]: tras el reinicio de las 15:16 el demonio gasta 12,5–14,6 % y el agregado `python3` del logger marca 9,4–19 %, bastante menos que el 29 % de antes del cuelgue.
  Con la misma configuración (`UKE_TOUCH_THR=300,210`, base 9 728…10 066). Puede ser que el reposo de la base cambie entre arranques, o que otros `python3` aportaran
  ~10 pp antes; no hay datos por proceso fino para separarlo.
- El IRQ del táctil sigue a 120/s sin tocar (`245:msmgpio 54 Edge uke-touch` en `irq_s`; el demonio procesa 60 de ~180 frames/s con `--idle-div 3`) y la CPU de la tablet nunca llega a
  reposo profundo (informe parcial §4): el demonio táctil es una de las razones.

### 1.4 Otros

- `claude-desktop`: RSS de 0,33 a 1,78 GiB (mediana 0,93 GiB, 138 muestras con el proceso vivo), 2,64 CPU-h en 16,7 h; hasta 125 % de CPU en ráfagas (02:21, 03:21). No escribe en disco de forma apreciable (ningún fichero de
  `~/.config/Claude` modificado en la última hora; 749 MB en total y 156 MB de `~/.cache/uke-claude-desktop`).
- El uso interactivo solo no provoca ningún episodio: sin compilar, el mínimo del periodo es 2 060 MB (p1 = 2 275).
- `uke-registro` cuesta 10 KiB/min de disco y ~0,2 % de un núcleo: no hay que tocarlo.

---

## 2. Hipótesis (marcadas, sin verificar)

1. **[H]** El suelo de 156 MiB/h (2,6 MiB/min) en las horas quietas procede **sobre todo del sync de Nextcloud** (medido: 4,5–7,5 MB lógicos por pasada × 20 pasadas/h = 90–150 MiB/h) y el
   resto de `systemd-journald` + `jbd2` (SSH con 12 líneas por sesión, `SyncIntervalSec=1m` que añadió el drop-in del registro; journald 3,4 MB/min medidos con 20 sesiones/min). La
   coincidencia numérica es fuerte pero **no se midió el suelo a las 04:00 y las 07:00** (`/proc/*/io` se reinicia con el arranque y el logger no guarda esos contadores).
2. **[H]** La proporción de 12 líneas de journal por sesión SSH y 20 sesiones/min en ráfaga multiplica las escrituras de journald (amplificación ×10 sobre el volumen lógico: 1,35 MB de
   JSON en 5 min frente a 6,9 MB escritos en 2 min). Correlación horaria débil con las sesiones (04:00: 6 sesiones = 2,6 MiB/min; 10:00: 71 sesiones = 12,3 MiB/min).
3. **[H]** El OOM de las 00:13 con el swap al 17 % libre lo causa una ráfaga de reserva que el reclaim a zram no cubre (ver §1.1); un `watermark_scale_factor` mayor lo mitigaría.
4. **[H]** El cuelgue de las 13:30 con `cargo` en marcha: correlación, sin prueba (ya anotado en NOTAS). Las zonas térmicas a 100 °C sin `cooling-maps` es lo más plausible que se pueda
   acotar compilando fuera.

---

## 3. Mejoras propuestas, ordenadas por beneficio/riesgo

Cada una dice qué se cambia, el efecto esperado (con la medida de la que sale) y el riesgo. **Nada de esto está aplicado.** Lo que toca la tablet necesita turno `sistema` (regla 1) y,
para el táctil, coordinación con la sesión del lápiz/dedo.

### P1. No compilar en la tablet: construir en el PC y copiar el binario (beneficio máximo, riesgo bajo, esfuerzo medio)

Quita de golpe **10,99 GiB de 18,8 (57 %)** de escrituras, **71 % de las lecturas**, los 12 episodios de memoria (el OOM, las 8 muertes de Firefox), los 99–100 °C del
prime y, posiblemente, el cuelgue de las 13:30. El PC tiene 16 núcleos y 15 GB.

- **app-estudio (Rust, Slint)**: `cargo build --release --target aarch64-unknown-linux-gnu` en el PC con `aarch64-linux-gnu-gcc` (paquete `aarch64-linux-gnu-gcc`, no instalado hoy) como
  linker, y un sysroot sacado de la tablet por `rsync -a root@uke:/usr/{lib,include} ...` (fontconfig, freetype, xkbcommon, wayland, mesa…) más `PKG_CONFIG_SYSROOT_DIR`/`PKG_CONFIG_PATH`.
  Compilar contra el sysroot de la tablet evita desajustes de glibc. Alternativa sin cross: `systemd-nspawn`/docker con un rootfs Arch ARM y **qemu-user con binfmt «F»**
  (`/usr/bin/qemu-aarch64` está instalado, pero `/proc/sys/fs/binfmt_misc` ahora solo tiene `CLR`/`DOSWin`: hay que registrar el handler; `docs/base/A…md` §5 ya dice que la emulación es
  lenta, con ~70 min de una build completa en una Ryzen 3700X: sirve para uke-notes, donde el PKGBUILD manda).
  Para el ciclo de desarrollo de app-estudio, un perfil sin LTO: en el `Cargo.toml` del workspace `[profile.dev-tablet] inherits="release", lto=false, codegen-units=16, opt-level=2` y
  `--profile dev-tablet`; reduce memoria y tiempo, y solo `release` se usa para el paquete final.
- **uke-notes (C++/Qt, makepkg)**: `PKGBUILD` con `cmake --build build -j4` (o `CMAKE_BUILD_PARALLEL_LEVEL`) si algún día se hace en la tablet; en el PC, con qemu-user o cross.
- Verificación: sha256 del binario en el PC y en la tablet tras el `scp`/`rsync`; `pacman -U` del paquete.
- Riesgo: de configuración (sysroot incompleto) y de proceso (la sesión del tutor tendría que cambiar de hábito). Hay precedente: la propia NOTAS del 28-oct 15:30 ya lo marcó como regla 6 rota.
  **Coordinar con la sesión «tutor» (Estudios)**: es trabajo suyo, no de omarchy-uke.

### P2. Si hay que compilar en la tablet: confinarlo en un cgroup (beneficio alto, riesgo bajo)

Drop-in `/etc/systemd/system/user-0.slice.d/50-uke-compila.conf` (las sesiones SSH de root cuelgan de `user-0.slice`, verificado: `0::/user.slice/user-0.slice/session-295.scope`, y el
controlador `memory` está activo: `MemoryAccounting=yes`):

```
[Slice]
MemoryHigh=2800M        # estrangula (reclaim hacia zram) por encima de esto, sin matar
MemoryMax=3500M         # cota dura: si se pasa, el OOM mata DENTRO del slice (cc1plus/rustc), no Firefox/Steam/Hyprland
CPUWeight=20
IOWeight=20
CPUQuota=400%           # 4 de 8 núcleos: baja el pico térmico (hoy 99–100 °C sin freno)
```

Y en `/etc/makepkg.conf` (o drop-in en `/etc/makepkg.conf.d/uke.conf`): `export CMAKE_BUILD_PARALLEL_LEVEL=3` (verificar que `export` en `makepkg.conf` llega a la función `build()`),
más `CARGO_BUILD_JOBS=2` en el entorno de las compilaciones y `CARGO_PROFILE_RELEASE_LTO=off` para pasadas de prueba.

- Efecto esperado: pico de memoria de las compilaciones de 4,4–5 GiB a ≤ 2,8–3,5 GiB (cc1plus ×3 ≈ 1,4 GiB; rustc ya pasaba de 3 GiB, así que `MemoryHigh` lo frena con swap a zram) y los
  episodios 1–7 dejan de comprometer `disp_mb` global. Se puede probar antes sin tocar el slice: `systemd-run --scope -p MemoryHigh=2800M -p MemoryMax=3500M -p CPUQuota=400% -- <cmd>`
  (la prueba funcional de zram del 23-oct ya usó este mismo patrón).
- Riesgo: bajo. Una sesión SSH de root que pase de 3,5 GiB (un `pacman` grande no lo hace) recibiría un OOM de cgroup. `MemoryHigh` solo retrasa. Reversible borrando el drop-in y `daemon-reload`.

### P3. zram de 4 → 8 GiB (beneficio medio-alto, riesgo bajo)

Con razón 3,9:1 y 939 MB de RAM real en el peor caso, 8 GiB de `disksize` solo cuestan ~2,1 GB de RAM real si se llenan (3,9:1) y el `mem_limit` de 3 GiB (`mm_stat` campo 4)
sigue acotando el peor caso. La razón mala (3,5:1) llevaría a 2,3 GB. Efecto: el episodio 4 (swap lleno a las 05:40) y las dos muertes de Firefox (06:15, 11:35: ocurrieron al bajar el swap libre
al 10 %) **no habrían disparado earlyoom**, porque el swap libre habría sido ~55–60 % (**esperado, no medido**). Se cambia en `deploy/optimizacion/zram/deploy.sh` (la variable de tamaño) y se
aplica en el próximo arranque (hay que hacer `swapoff` para redimensionar en caliente y ahora hay 1–2 GiB en zram; mejor en el arranque).
Riesgo: bajo; con swappiness 100 más swap disponible puede alargar el thrash antes de llegar al `mem_limit`. Revertir = valor anterior. Combinarlo con P4.

### P4. earlyoom: sacrificar primero las compilaciones (beneficio medio, riesgo muy bajo)

En `/etc/default/earlyoom` añadir a `--prefer`: `cc1plus|cc1|rustc|cargo|ninja|cmake|ld|as|moc|rcc|lto-wrapper|makepkg` (sin espacios ni comillas, como ya se hace). Hoy, cuando
earlyoom actúa, mata contenido de Firefox (lo que el usuario ve) y nunca el trabajo que causa la presión. Los compiladores son reintentables: `ninja`/`cargo` retoman. Efecto: las
muertes de las 06:15 y 11:35 habrían caído sobre `cc1plus`/`rustc`. Riesgo muy bajo (`systemctl restart earlyoom`; se ve en `journalctl -u earlyoom`).
Opcional, riesgo medio: **systemd-oomd** sobre `user-0.slice` con `ManagedOOMMemoryPressure=kill` y `ManagedOOMMemoryPressureLimit=60%` (PSI sí existe ahora: `/proc/pressure/memory` en la tablet;
el informe del 23-oct descartó oomd porque «no hay PSI», y eso ya no es cierto). Mata el cgroup entero de la sesión de compilación, no un proceso suelto. `systemd-oomd` está instalado y `disabled`.

### P5. Sysctl de reclaim: `vm.watermark_scale_factor` 10 → 50 y `vm.min_free_kbytes` 45 056 → 131 072 (beneficio medio, riesgo medio-bajo)

Hoy: `min_free_kbytes=45056`, `watermark_scale_factor=10`, `watermark_boost_factor=15000`. Con 7,4 GiB, el margen de kswapd es de ~7,5 MB. El OOM del kernel a las 00:13 lo lanzó
`kswapd0` con GFP_KERNEL order 0 mientras había 17 % de swap libre **[H]**. Subir los watermarks hace que kswapd empiece a reclamar con ~37 MB más de margen y absorba ráfagas de
`cc1plus`. Prueba reproducible y acotada: la A/B en cgroup (`drive.sh ab1`) de RAM-OPTIM §«Memoria, A/B en cgroup» con `MemoryMax` bajo. Reversible con `sysctl`. Coste: unos 80 MB menos de RAM libre «útil».

### P6. Táctil: arreglar el camino lento de reposo (beneficio medio, riesgo bajo; es de la sesión del lápiz/dedo)

Quitaría ~**20 pp de un núcleo** (de 29 % a ~6 %) y los ~3,6 CPU-h perdidos. Tres opciones, de menor a mayor esfuerzo:
1. **Sin código**: restaurar `UKE_TOUCH_THR=600,420` (borrar `umbral.conf`): el prefiltro vuelve a funcionar (h = 40), pero se pierde lo que buscaba el cambio (dedos flojos sin tierra, pico +400).
2. **Parche mínimo en `thp_algo.py::quick_idle`**: precalcular `self._ceil = [b + tp for b in self.base]` cuando cambia la base y sustituir el generador por `any(map(operator.ge, mutual, ceil))`
   (**−40 %, medido**: 1 356 → 811 µs). Además, 811 µs a 60 Hz sigue siendo ~5 % a 1,9 GHz y mucho más a 441 MHz.
3. **Mejor**: hacer que el prefiltro de bytes cubra una base ancha. Restar la base en C sin numpy no es posible; alternativa barata: comparar solo el byte alto contra `(base_max >> 8) + 1`
   (se cuenta cuántos bytes quedan `== h`; si son ≤ unos pocos, un solo `max()` sobre esos nodos) o ensanchar el umbral de reposo a `thr_peak ≥ 512` solo para el descarte rápido, manteniendo el 300
   para decidir un dedo. O bajar el ritmo de reposo con `--idle-div 6` (30 Hz: la mitad de despertares y de CPU; primer toque como mucho ~33 ms tarde frente a ~11 ms).
Validar con `test_reposo.py`, `test_palma.py` y `thp_validate.py` antes de desplegar (la regla 8: en la tablet). `numpy` no está instalado en la tablet (`ModuleNotFoundError`).
Riesgo: bajo-medio (sensor táctil: cualquier regresión se nota al instante; hay interruptores `/etc/uke/no-pen` y `UKE_TOUCHD_FAST_IDLE=0`).

### P6b. Nextcloud: sync cada 3 min → cada 15 min, o disparado por cambios (beneficio medio, riesgo nulo, esfuerzo mínimo)

Medido: 4,5–7,5 MB de escrituras y ~1 s de CPU por pasada, 480 pasadas/día (§1.2-bis). Cambiar `OnUnitInactiveSec=3min` a `15min` en
`~/.config/systemd/user/uke-nextcloud-sync.timer` (`systemctl --user daemon-reload`) deja ~0,56 GiB/día en vez de ~2,8: **−2,2 GiB/día (≈ −8 % del total de 27 y ≈ −60 % del suelo en
reposo)**, y 400 despertares y 400 conexiones HTTPS por Tailscale menos al día. Mejor aún: una unidad `.path` (inotify sobre `~/Nextcloud`) que dispare la sync cuando hay cambios locales, más el temporizador de
15 min para lo que llegue del servidor. Coste: hasta 15 min de latencia para recibir apuntes del servidor; las subidas pueden seguir siendo inmediatas con el `.path`. Riesgo nulo, reversible.
Si se quiere reducir también el coste por pasada, ver **[H]** de §1.2-bis (comprobar con `strace -c -e trace=write,fsync` qué escribe).

### P7. Menos sesiones SSH y menos ruido de journal (beneficio bajo-medio, riesgo nulo)

En el PC, `~/.ssh/config`: `Host uke` + `ControlMaster auto`, `ControlPath ~/.ssh/cm-%C`, `ControlPersist 120`. Con esto 20 sesiones/min pasan a una conexión con muchos canales: sin `Accepted`
/ `New session` / `su` / `Removed session` por comando, menos CPU del `sshd` y menos escrituras de journald y de `lastlog2.db`/`wtmp`. Las sesiones de monitorización (la de 10:21–10:56 hacía
una cada 2,5 min con 4,7 s de CPU) deberían agrupar sus comandos en una. Esperado: quitar la mayor parte de las ~12 líneas/sesión; el efecto exacto en MiB/día **[H]**, no medido. Riesgo: ninguno;
con la clave de host nueva (rotación 22-oct) hay que `ssh-keygen -R` si avisa.

### P8. Lo que se puede dejar como está (beneficio bajo)

- `noatime`: **ya aplicado** y verificado (`/dev/sda32 / ext4 rw,noatime`). ext4 `commit=` más largo (30–60 s): `jbd2` escribe 1,2 MB/2 min = 0,6 MiB/min; el ahorro sería <1 GiB/día y la
  ventana de pérdida tras un cuelgue (R-42, watchdog sin arreglar) sube de 5 s a 30–60 s: **no**.
- `SyncIntervalSec=1m` de journald (drop-in `uke-registro.conf`): costaría algo de escrituras frente a 5 min pero está puesto a propósito para el diagnóstico de cuelgues. Quitarlo al cerrar la
  semana (`uke-registro parar` ya lo hace).
- `claude-desktop`: RSS alto pero estable; no es la causa de ningún episodio.

### P9. Mejorar el experimento (para la semana siguiente)

Añadir a `lento-*.jsonl` los `write_bytes` acumulados por proceso (`/proc/*/io`, con la salvedad de que cuenta los hijos recogidos con `wait`), `pswpout`/`pswpin`/`pgscan_*`/`workingset_refault_file`
de `/proc/vmstat`, y `mm_stat` de zram completo (`orig`, `compr`, `mem_used`, `same_pages`, `huge_pages`). Con eso la hipótesis 1 se cierra sin tocar la tablet. Guardar también los **nombres con
argumentos** de los procesos que superen 500 MB RSS (hoy solo se agrega por `comm`, y `cc1plus`/`rustc` salen como la suma de todos sus procesos: «4 477 MB de cc1plus» son ~10 procesos de 450 MB).

### Tabla resumen

| # | Mejora | Beneficio | Riesgo | Esfuerzo |
|---|---|---|---|---|
| P1 | Compilar en el PC (cross o qemu), copiar binario por sha256 | muy alto: −57 % escrituras, −12 episodios, térmica | bajo | medio |
| P2 | `user-0.slice` con MemoryHigh/Max + CPUQuota + `-j3` | alto | bajo | bajo |
| P3 | zram 8 GiB | medio-alto | bajo | bajo (reinicio) |
| P4 | earlyoom `--prefer` compiladores (+ oomd opcional) | medio | muy bajo | muy bajo |
| P5 | `watermark_scale_factor` 50 / `min_free_kbytes` 128 MB | medio | medio-bajo | bajo |
| P6 | Táctil: quick_idle (−40 % o prefiltro) o idle-div 6 | medio (−20 pp de 1 núcleo) | bajo-medio | bajo |
| P6b | Nextcloud cada 15 min o por `.path` | medio (−2,2 GiB/día, −60 % del suelo) | nulo | mínimo |
| P7 | SSH ControlMaster en el PC | bajo-medio | nulo | muy bajo |
| P8 | commit= largo, Claude Desktop, SyncInterval | bajo | medio (commit=) | — |
| P9 | Más contadores en el registrador | informativo | nulo | bajo |

## 4. Comandos usados (reproducibles, solo lectura)

```
ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke '<cmd>'
swapon --show; zramctl; cat /sys/block/zram0/mm_stat; findmnt/ cat /proc/mounts; sysctl vm.*
journalctl -b -1 -g Consumed | grep -E 'session-[0-9]+.scope|app-.*scope'      # picos de memoria por unidad
journalctl -b -1 -u earlyoom | grep -E 'sending SIG|low memory'
journalctl -b -1 -u uke-touch | grep 'pico en reposo'
awk '/^write_bytes/' /proc/<pid>/io; /proc/diskstats (sda, campo 10); /proc/<pid>/stat (utime+stime)
cat /sys/devices/platform/soc/1d84000.ufshc/health_descriptor/{life_time_estimation_a,life_time_estimation_b,eol_info}
taskset -c 1 python3  (microbenchmark de generador vs map, sin escribir en disco)
```

Los análisis de `rapido`/`lento`/`journal` se hicieron con Python sobre la copia del scratchpad (`registro/work/load.py`). En la tablet solo se escribió en `/dev/shm` (tmpfs)
los scripts de muestreo, borrados al terminar; no se tocó nada del disco, ni procesos ni servicios.
