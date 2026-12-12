# Kernel «v8» (RAM/CPU/energía + journal del rootfs) — PROPUESTA 23-oct-2026

Solo PC y lectura en la tablet. **Nada compilado, nada flasheado, ledger real sin tocar, sin commit.**
Material: `deploy/optimizacion/kernel/ouke8.config.delta`, `build/init/ukeinit-v8.diff`.
Las ganancias son **estimaciones** salvo que diga «medido».

## 0. Hechos medidos hoy (23-oct, ~03:00, por `scratchpad/u`, solo lectura)
| Hecho | Evidencia |
|---|---|
| Kernel en marcha = v7 | `uname -a` → `7.2.9-senemos.1.4054.3-ouke5 #7 SMP PREEMPT`; `/proc/config.gz` **cmp idéntico** a `optim-ouke6/build7/.config` |
| La config ya es «magra» | `DEBUG_INFO_NONE=y`, sin KASAN/KFENCE/LOCKDEP/KMEMLEAK/DEBUG_PAGEALLOC/DEBUG_VM/UBSAN; `SLUB_DEBUG=y` pero no `_ON`; `CC_OPTIMIZE_FOR_PERFORMANCE=y`; `LTO_NONE` |
| Lo que falta de verdad | `PSI` n, `LRU_GEN` n, `ZSWAP` n (bien), `UCLAMP_TASK` n, `RCU_NOCB_CPU` n (oculto tras `RCU_EXPERT`) |
| CPU | 3×A520 (0xd80) + 4×A720 (0xd81) + 1×X4 (0xd82); `cpu_capacity` 385/874/1024; **EAS activo** (`sched_energy_aware=1`); schedutil `rate_limit_us=1000`; sin LPA2 (no aparece en `CPU features`) ⇒ `VA_BITS=52` cae a 48, sin coste |
| RAM | MemTotal 7,27 GiB, MemAvailable 3,3 GiB; zram0 4 GiB (51 MiB usados), swappiness 100; Slab 215 MiB; CMA 548 MiB (pools del DT, reutilizables); AnonHugePages 616 MiB con THP `madvise`; `Memory: … 541756K reserved, 561152K cma-reserved` |
| cmdline | 3 trozos: **prefijo ABL** (`/chosen/bootargs` del DT vendor + vendor_boot, hasta `bootconfig`), **lo nuestro** (`rdinit=/ukeinit … audit=0`), **sufijo ABL** (`bootinfo.* … mtdoops.*`) |
| Parámetros muertos | dmesg: `Unknown kernel command line parameters "kasan=off disable_dma32=on rcu_nocbs=0-7 hung_task_timeout_secs=20 watchdog_thresh=10", will be passed to user space` (init/main.c:863) |
| rootfs | `dumpe2fs -h /dev/sda32`: features `ext_attr resize_inode dir_index filetype sparse_super large_file` (**sin has_journal**), `not clean with errors`, **FS Error count 15**, max mount count −1; `findmnt /` → `rw,relatime,norecovery` (el `noload` del ukeinit se arrastra al remount rw); `systemd-fsck-root`: «start condition unmet» (`ConditionPathIsReadWrite=!/`: el ukeinit ya entrega `/` en rw) |
| .ko fuera de `kernel/` | `extra/` 15 + `updates/` 3 (vermagic ouke5), **`/usr/lib/uke-camaras/*.ko` 11 (insmod por ruta)**, `/usr/local/share/uke/mods/` 10 (vermagic `7.2.0-rc2-palawan`) |
| Puertas de versión en scripts | `/usr/local/sbin/uke-audio-up.sh:52` y `uke-audio-amps-up.sh:93`: `case "$(uname -r)" in *senemos*ouke[45]*)` ⇒ **una release nueva deja el audio sin cargar** si no se tocan |

## 1. `.config`: lista priorizada (ganancia/riesgo)

### 1.1 Restricción que manda: ABI sin MODVERSIONS
`MODVERSIONS=n` y v6/v7 reutilizan la release `-ouke5`. Cualquier opción que cambie structs usadas en línea por los
`.ko` propios hace que **carguen sin error y con offsets malos** (oops/corrupción, no un fallo limpio): PSI
(`include/linux/sched.h:1320-1322`, `psi_flags` en `task_struct`), LRU_GEN (`include/linux/mm_types.h:1390-1402` en
`mm_struct`; `include/linux/page-flags-layout.h:58`, bits en `folio->flags`), UCLAMP_TASK (`sched.h:757-790`), NR_CPUS
(tamaño de `cpumask`), PREEMPT_DYNAMIC, HZ (constantes de `msecs_to_jiffies` horneadas en cada `.ko`). Por eso v7 no
activó PSI (`ouke7.config`, cabecera).
**Propuesta**: el bloque que toca ABI va con **release nueva `-senemos.1.4054.3-ouke8`** y recompilación de todos los
`.ko` propios (audio `deploy/audio/*/build*.sh`, BT `deploy/bt/build.sh`, tapa, qcom-stats, cámaras) contra `build8`.
Ventajas: un `.ko` viejo se **rechaza por vermagic** (falla seguro); los módulos de v8 se instalan en un directorio
nuevo **antes** del flash (sin ventana de «arranca sin módulos», sin huérfanos) y el rollback a v7 no toca nada
(`/lib/modules/…-ouke5` intacto). Coste: coordinar audio/BT/cámaras y cambiar `ouke[45]` → `ouke[458]` en los dos
scripts de audio (y revisar los que usan `/usr/local/share/uke/mods`).

### 1.2 Cambios propuestos
| Prio | Opción | Actual → propuesto | Ganancia (estimación) | Riesgo | ¿ABI? |
|---|---|---|---|---|---|
| 1 | `PSI` / `PSI_DEFAULT_DISABLED` | n → **y** / n | `/proc/pressure/*` (diagnóstico de los cortes de RAM), `systemd-oomd` posible (hoy earlyoom); coste CPU <1 % en cambios de contexto (est.) | bajo | **sí** |
| 2 | `LRU_GEN` / `_ENABLED` / `_STATS` | n → **y** / **n (dormido)** / n | con presión de RAM (Steam, Claude Desktop 796 MiB, navegadores) + zram: menos CPU de kswapd y menos refaltas; en uso normal ≈0 (hoy 3,3 GiB disponibles). Se enciende/apaga en caliente (`/sys/kernel/mm/lru_gen/enabled`, `Documentation/admin-guide/mm/multigen_lru.rst:27-61`) ⇒ A/B en el mismo arranque | bajo | **sí** |
| 3 | `TRANSPARENT_HUGEPAGE_*` | ALWAYS → **MADVISE** | ≈0 (userspace ya pone madvise); evita THP «always» hasta que corre el deploy | nulo | no |
| 4 (opc.) | `KFENCE` (+`SAMPLE_INTERVAL=100`) | n → y | ayuda al bring-up (oops de slab de cámaras del 22-oct); ~2 MiB RAM, CPU despreciable | bajo | (en el lote) |
| 5 (opc.) | `DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT` (sin BTF) | NONE → DWARF | 0 en la tablet (Image sin `.debug_*`, `.ko` con `INSTALL_MOD_STRIP=1`); `faddr2line` en el PC | nulo | no |
| 6 (opc.) | `NR_CPUS` | 512 → 16 | <1 MiB (est.) | bajo | **sí** |
| 7 (opc.) | `PREEMPT_DYNAMIC` | n → y (sigue `full`) | 0; permite A/B `preempt=lazy` por cmdline (kernel-parameters.txt:5374) | bajo | **sí** |
| 8 (ciclo propio) | `RCU_EXPERT`+`RCU_NOCB_CPU`+`RCU_LAZY` | n → y | reposo: 0,02–0,1 W (est., sin medir aquí); **activa el `rcu_nocbs=0-7` del prefijo ABL** (hoy muerto) | medio | no (interno RCU) |

### 1.3 No tocar (y por qué)
- **Mantener (bring-up)**: `DEBUG_FS`, `DYNAMIC_DEBUG`, `KALLSYMS_ALL`, `FTRACE`/`FUNCTION_(GRAPH_)TRACER`/`DYNAMIC_FTRACE`
  (NOPs cuando no se traza; los buffers se expanden solo al usarlos), `KPROBES`/`KPROBE_EVENTS`, `SLUB_DEBUG` (apagado,
  activable con `slub_debug=`), `PM_DEBUG`/`PM_SLEEP_DEBUG`, `DRM_MSM_GPU_STATE`, `PSTORE_RAM`, `MAGIC_SYSRQ`,
  `IKCONFIG_PROC`, `LOG_BUF_SHIFT=21`, `RCU_TRACE`. Su coste en CPU es ≈0 en reposo y unos MiB de RAM.
- **Rendimiento ya correcto**: `HZ_250` (GKI usa 250; con `NO_HZ_IDLE` el tick no corre en reposo; 300/1000 = más
  despertares sin ganancia medible; la propuesta del 21-oct ya descartó HZ=100), `PREEMPT` full (latencia táctil),
  `SCHED_MC`/`SCHED_CLUSTER`, `ENERGY_MODEL` (EAS activo), schedutil por defecto, TEO, `CC_OPTIMIZE_FOR_PERFORMANCE`.
- **No**: `ZSWAP` (con zram como único swap = doble compresión; zswap solo tendría sentido con swap en UFS, que
  desgasta), `DAMON` (sin presión que lo justifique), `UCLAMP_TASK` (nadie en userspace lo usa), `LTO_CLANG_THIN`
  (0–3 % en rutas del kernel a cambio de: los `.ko` externos pasan a bitcode LTO, builds más lentos y depuración
  peor; riesgo > ganancia en bring-up), `CFI`, `MODVERSIONS` (útil, pero cambiaría el formato de todos los `.ko`:
  ciclo aparte si se quiere), `NUMA`/`NUMA_BALANCING` (un nodo: el balanceo no se activa), `KSM` (run=0, sin coste),
  `PAGE_REPORTING` (solo actúa con virtio-balloon), CMA/DMA_CMA (pools del DT).
- **Pila de periféricos (no tocar nada)**: MEDIA/V4L2/`I2C_QCOM_CCI` (cámaras), SND/SoundWire/q6apm (audio), BT/
  `SERIAL_DEV_BUS`, ATH11K (WiFi), DRM_MSM/DSI (pantalla), netfilter de v7 (Tailscale TUN).

## 2. cmdline (la nuestra; el prefijo/sufijo ABL no se puede quitar, solo anular después)
Regla: los `module_param`/`core_param` toman el **último** valor; nuestros tokens van **después** del prefijo ABL
y **antes** del sufijo. Doc: `Documentation/admin-guide/kernel-parameters.txt` (árbol `senemos-ouke5/linux-7.2.9`).

| Token (origen) | Efecto hoy | Propuesta | Fuente |
|---|---|---|---|
| `cpufreq.default_governor=performance` (prefijo) | cada CPU arranca a máxima frecuencia hasta que userspace pone schedutil | **añadir `cpufreq.default_governor=schedutil`** (gana el último: `module_param_string`, drivers/cpufreq/cpufreq.c:3084) | :1017 |
| `rcupdate.rcu_expedited=1` (prefijo) | gracias RCU expeditas (IPIs a todas las CPUs) | **añadir `rcupdate.rcu_normal_after_boot=1`** (expedito durante el arranque, normal después). Prioridad baja: la prueba en caliente del 22-oct no midió efecto | :6252, :6270 |
| `rcu_nocbs=0-7` (prefijo) | **muerto** (`RCU_NOCB_CPU=n`, dmesg «Unknown») | nada; se activa solo si entra el bloque C | :5546 |
| `kpti=0` (prefijo) | KPTI apagado (dmesg «forced OFF»); A520/A720/X4 no son vulnerables a Meltdown | mantener (ahorra coste en cada syscall) | :3034 |
| `log_buf_len=256K` (prefijo) / `=2M` (sufijo) | gana 2M = `LOG_BUF_SHIFT=21` | nada (2 MiB útiles en bring-up) | :3660 |
| `printk.always_kmsg_dump=0` (nuestro) | **muerto**: el sufijo ABL pone `=1` después | **quitar** el nuestro (no cambia nada; con PSTORE_RAM el volcado al reiniciar es útil) | :5401 |
| `ftrace_dump_on_oops` (prefijo) | si hubiera traza activa, un oops la vuelca por consola (lento a 115200 → retrasa el `panic=10`) | opcional `ftrace_dump_on_oops=0` (kernel/trace/trace.c:270-290 lo acepta); recomiendo **mantener** en bring-up | :1742 |
| `hung_task_timeout_secs=20 hung_task_panic=0 watchdog_thresh=10` (nuestros) | **muertos** (`DETECT_HUNG_TASK`/`SOFTLOCKUP`/`HARDLOCKUP` = n) y se pasan a init | **quitar** los 3 | :2105, :8403 |
| `cgroup.memory=nokmem,nosocket` (prefijo) | sin contabilidad kmem/socket en memcg (menos CPU) | mantener | :759 |
| `irqaffinity=0-2` (prefijo) | IRQ a los A520 | mantener (energía) | :2698 |
| `kasan=off disable_dma32=on sysctl.kernel.sched_pelt_multiplier=4 service_locator.enable=1 no-steal-acc can.stats_timer=0` (prefijo) | muertos/sin efecto | no se pueden quitar; inocuos | :7454 (sysctl.*), :4639 |
| `psi=1` | — | **no hace falta** con `PSI_DEFAULT_DISABLED=n`; `psi=0` queda como interruptor de emergencia | :5468 |
| `transparent_hugepage=madvise` | — | no hace falta si entra `TRANSPARENT_HUGEPAGE_MADVISE` (si v8b no sale, sirve en un ciclo de solo cmdline) | :7798 |
| `fw_devlink.sync_state=timeout deferred_probe_timeout=30` | — | ciclo propio (plan 22-oct: 0,1–0,4 W est., riesgo medio pantalla/GPU) | :1820, :1214 |

Gate del repack: quitar `printk.always_kmsg_dump=0`, `hung_task_*`, `watchdog_thresh` no toca `REQUIRED`
(`repack-senemos-v7.py:111-113`); los nuevos tokens no chocan con `FORBIDDEN`.

## 3. initramfs: `/ukeinit` sin `noload` (+ e2fsck opcional)
**Base correcta**: el `/ukeinit` del cpio embebido `build/init/uke-k34-fw-k52b2-initramfs.cpio.gz` (sha cpio
`ebc2de46…48bc`, ukeinit `fcdd63f1…81fc`). `build/gates/ukeinit` **no** es la base (lleva K50/K51).
**Parche**: `build/init/ukeinit-v8.diff` (aplica con `patch -p1`, `sh -n` y `busybox ash -n` OK):
1. `mount -o ro` en lugar de `ro,noload`; si falla, respaldo `ro,noload` con aviso por kmsg (no se pierde la tablet).
2. Bloque `e2fsck -p` **antes** de montar, activo solo si el cpio trae `/bin/e2fsck`: preen (con el fs limpio sale al
   instante), rc por kmsg, **nunca reinicia** (un reboot antes de `uke-boot-ok` gasta `slot-retry-count`); rc≥4 → sigue.

**Por qué funciona igual sin journal**: `fs/ext4/super.c:5511-5540`: sin `has_journal` se entra por la rama
nojournal tanto con `noload` como sin él. Con `has_journal`, `ro` carga el journal y **lo reproduce aunque sea ro**
(`Documentation/admin-guide/ext4.rst:143-146`); `noload` lo salta (ext4.rst:166-170, «inconsistencies»).
**Riesgo de rollback** (importante): `__ext4_remount` **no comprueba `needs_recovery`** al pasar a rw
(super.c:6720-6758). Si con v8 queda un journal sucio y se vuelve a v7 (`ro,noload` + remount rw), se escribiría
sobre un journal sin reproducir. ⇒ antes de volver a un kernel con `noload`: apagado limpio, o `e2fsck` (reproduce
el journal) en frío, o `tune2fs -O ^has_journal`.

**e2fsck en el cpio**: busybox no trae applet `e2fsck` (lista medida). Arch ARM no publica `e2fsck.static`
(hipótesis no verificada: compilable desde e2fsprogs con su objetivo estático). **Recomendado**: el patrón ya probado
`build/gates/mkcpio-k50.py` (#510): `e2fsck` dinámico + 7 libs (`ld-linux-aarch64.so.1 libext2fs libcom_err libblkid
libuuid libe2p libc`, 3,2 MB sin comprimir; smoke con `qemu-aarch64`), tomados de la tablet (`e2fsprogs 1.47.4-1`,
`glibc 2.43`, `ldd /usr/bin/e2fsck` medido hoy). Margen del Image: 13,0 MiB (revisión v7). Lección del 3-oct
(#513): el fsck embebido murió al leer metadata corrupta con el kernel de entonces; con senemos el fsck en frío del
21-oct funcionó. Por eso `-p` (no `-fy`) y nunca bucle de reinicio. **Alternativa descartada**: dejar `/` en ro y
que lo haga `systemd-fsck-root` — un rc≥4 lleva a `emergency.target` sin sshd.

**Orden seguro** (un cambio por ciclo):
1. *(sin flash, dueño)* `fsck-journal.sh pre → backup → fsck` con el fs **sin** journal → `clean`, 0 errores.
2. *(flash v8a)* Image v7 + cpio con `ukeinit-v8` (+ e2fsck). PASA si: dmesg `V8-FSCK: rc=0`, `mounted … ro without
   journal`, `findmnt /` **sin `norecovery`**, verify 20/0. Fs sin journal ⇒ comportamiento idéntico a v7.
3. *(sin flash, dueño)* `fsck-journal.sh journal` (`tune2fs -O has_journal`, fs limpio y ro) → `reboot`.
   PASA si: dmesg `mounted filesystem … with ordered data mode`, hilo `jbd2/sda32-8`, `dumpe2fs` con `has_journal`.
- **Orden inverso** (journal antes de v8a): seguro pero inerte (journal sin cargar nunca; `needs_recovery` nunca se
  marca). **v8a sin journal**: idéntico a hoy salvo que `e2fsck -p` repara lo sencillo en cada arranque.

## 4. `--post-modules`: instalar en limpio e intercambiar
Fallo de v7: `tar -x … -C /` encima de `/lib/modules/$KREL` deja los `.ko` que ya no vienen (2 huérfanos de v6
rompieron zram). Propuesta (mismo fs ⇒ `rename` atómico; `mv --exchange` = `renameat2(RENAME_EXCHANGE)`, coreutils
9.12 en la tablet lo trae, medido). Bash (usa `<( )`), por `ssh … bash -s` como el v7; sin ejecutar:
```bash
set -eu; K=/lib/modules/$KREL; TB=/root/v8-staging/modules-$KREL.tar.zst; TS=$(date +%Y%m%d-%H%M%S)
[ "$(stat -c %d /root)" = "$(stat -c %d /lib/modules)" ] || { echo "/root y /lib en fs distintos"; exit 2; }
zstd -t "$TB"; T=$(mktemp -d /root/modnew.XXXXXX); zstd -dc "$TB" | tar -x --no-same-owner -C "$T"
N=$T/lib/modules/$KREL; [ -d "$N/kernel" ] || exit 3; rm -f "$N/build" "$N/source"
# misma release (estilo v7): conservar los .ko propios; release nueva (v8b): deben venir en el tar
for d in extra updates; do [ -e "$N/$d" ] || { [ -d "$K/$d" ] && cp -a "$K/$d" "$N/"; } || true; done
for f in $(find "$N/extra" "$N/updates" -name '*.ko' 2>/dev/null); do
  [ "$(modinfo -F vermagic "$f" | cut -d' ' -f1)" = "$KREL" ] || { echo "vermagic mala: $f"; exit 4; }; done
depmod -b "$T" "$KREL"
modprobe -d "$T" -S "$KREL" -R 'of:NspiT(null)Cqcom,geni-spi' | grep -q spi_geni_qcom || exit 5
[ -d "$K" ] && { comm -23 <(cd "$K" && find kernel -name '*.ko*' | sort) <(cd "$N" && find kernel -name '*.ko*' | sort) > "$T/quitados.txt"; }
if [ -d "$K" ]; then mv --exchange "$N" "$K"; mv "$N" "/root/modules-$KREL-prev-$TS"; else mv "$N" "$K"; fi
sync; echo "previo en /root/modules-$KREL-prev-$TS (quitados: $(wc -l < $T/quitados.txt 2>/dev/null || echo 0))"
```
**Rollback**: `mv --exchange /root/modules-$KREL-prev-$TS /lib/modules/$KREL && sync` (el árbol previo lleva sus
`modules.*`; no hace falta `depmod`). Con release nueva (v8b) ni eso: el directorio `-ouke5` no se toca y la
instalación puede hacerse en `--pre`, **antes** del flash. Coste: un árbol previo (~76 MiB) en `/root`.

## 5. Ciclos propuestos (≤2 escrituras/día; un cambio por ciclo; techo 3)
| Ciclo | Contenido | Módulos | Riesgo |
|---|---|---|---|
| v8a | v7 + cpio `ukeinit-v8` (+e2fsck) + quitar 4 tokens muertos | ninguno (misma `.config`, misma release) | bajo |
| (sin flash) | `tune2fs -O has_journal` en frío | — | bajo |
| v8b | `ouke8.config.delta` bloque A (+B opc.) + release `-ouke8` + `cpufreq.default_governor=schedutil` | **todos los propios recompilados**, instalados antes del flash | medio (coordinación) |
| v8c | bloque C (RCU lazy) **o** `fw_devlink.sync_state=timeout` — uno por ciclo | según bloque | medio |

## 6. Borrador de fila de ledger (NO copiar sin orden del dueño)
**#6xx · <fecha> · FLASH KERNEL "V8a" = V7 + INITRAMFS ukeinit-v8 (mount ro sin noload + e2fsck -p) + cmdline sin
tokens muertos (1 escritura): `fastboot flash boot_a` ← `omarchy-uke/build/bootimg/boot-uke-senemos-7.2.9-v8a.img` —
PRE-REGISTRO, SIN orden del dueño.**
- Base/rollback: v7 `0f86cd77129ca643d97c6010fb8049cae2f807bedb82462228e492b6cb9650e4` (1 escritura); v6 `a9641556…9577`.
- Artefactos: Image sha `<…>` (release `…-ouke5`, `.config` == build7 salvo `INITRAMFS_SOURCE`), cpio sha `<…>`, boot sha `<…>` (tamaño exacto `<…>`).
- Precondición: `fsck-journal.sh fsck` hecho (fs `clean`); semáforo inter-proyecto; turno de tablet.
- Gates: ≥3700 mV + cargador de pared; `getvar all` antes/después (retry b ≥3); ≤2 escrituras/día; lector ACM único armado; vigía al par v7 con `touch /tmp/uke-fastboot-watch.pause`; relectura `boot_a` al tamaño exacto == sha.
- Hipótesis: (H1) `findmnt /` sin `norecovery`; (H2) `V8-FSCK: rc=0|1` en <5 s con fs limpio; (H3) sin cambio funcional en ausencia de journal. Techo 3 ciclos.
- PASA: arranca, SSH, verify 20/0, `uke-boot-ok` → `Successful: 1` del slot actual (qbootctl sin `-a`), 0 `EXT4-fs error` nuevos, dmesg sin «Unknown … hung_task/watchdog_thresh».
- Rollback: `--rollback v7`; si ya hay journal, antes apagado limpio o e2fsck (ver §3).
