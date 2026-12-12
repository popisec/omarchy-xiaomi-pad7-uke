# PRE-REGISTRO — kernel «v8f» (P1/P3/P4/P5 del informe de rendimiento) — 11-nov-2026

**Estado: BLOQUEADO — NO CONSTRUIDO (falta el árbol v8e exacto; ver §0 y `build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md`). NO FLASHEADO.** No se ha escrito nada en la tablet ni se ha tocado el slot. Esta nota
pre-registra el qué, los shas y los criterios; la fila del ledger (`docs/ledger/FLASH-LEDGER.md`) la escribe quien
flashee, **ANTES** de la escritura y solo con la orden del dueño.

Base: `docs/informes/rendimiento/RENDIMIENTO-20261110.md` §7 (plan v8f P1–P6) y las mediciones de esa sesión.
La tablet corre **v8e** (`7.2.9-senemos.1.4054.3-ouke10`, `boot_a` `61b2362b…`, `dtbo_a` ciclo A `1ac9c65f…`).

## 0. Cómo se ha construido (y por qué es de fiar)

El árbol `kernel/pokes/optim-ouke6/linux-7.2.9-v8e` **no existía** en esta copia del repo (carpeta ignorada por
git; comprobado 11-nov 02:10). Se reconstruyó desde `~/r3-work/dest2/linux-7.2.9` (salida de
`reproducir-arbol.sh`: tarball 7.2.9 + 44 parches senemos + boot/display) **+** `0001-icc-uke-sync-nodrv` (v8d)
**+** `0002-gunyah-wdt-resume` (v8e), y se **validó reproduciendo v8e bit a bit**:

| Entrada | Valor | Comprobación |
|---|---|---|
| `.config` v8e | `a3d2a9c5…cb25` | leído de `/proc/config.gz` de la tablet == `build11/.config` (pre-registro v8e §2) |
| initramfs v8a | `af355bb9…1591` | extraído del `Image` de `boot-uke-senemos-7.2.9-v8e.img` con `IKCFG`/gzip |
| `Image.gz` v8e | `bde9052f…b713` | recompilado desde el árbol reconstruido: **mismo sha** (build11r) |

Solo con ese sha igual se construiría v8f (`build/gates/build-v8f.sh` falla si `bde9052f` no sale).

**La comprobación FALLÓ (11-nov 03:10):** el árbol reconstruido no reproduce v8e —`Image.gz` `e3dc636b…` vs
`bde9052f…`, `Image` `b6c73863…` vs `88b112a1…`— y le faltan parches uke (`camera ACTLR write did not stick`,
`qcom,cliffs-camss`) y le sobra el overlay USB viejo (`qcom-battmgr-usb`, que v8e eliminó). Por eso **no hay
build12, ni módulos, ni boot v8f**: el artefacto no existiría con garantías. El pre-registro se conserva porque
los scripts y el análisis sí quedan listos; en cuanto se restaure el árbol, la secuencia es la de §4.

## 1. Qué cambia (solo `.config`; **ni una línea de código**)

`build12/.config` = `.config` de v8e + `scripts/config` + `olddefconfig`. El diff completo (60 líneas, 34 símbolos)
está en **`build/gates/v8f-config-diff-esperado.txt`** y el build compara contra él (`cmp`) antes de compilar.

| # | Cambio | Por qué (dato medido) | Riesgo | Reversión |
|---|---|---|---|---|
| **P1** | `DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT=y`, `DEBUG_INFO_BTF=y` (en `.ko` **no**: `DEBUG_INFO_BTF_MODULES=n`), `SCHED_CLASS_EXT=y` | `SCHED_CLASS_EXT` **existe** en el árbol (`kernel/Kconfig.preempt:169`) pero es **invisible** con `depends on BPF_SYSCALL && BPF_JIT && DEBUG_INFO_BTF`; en v8e `DEBUG_INFO_NONE=y`, por eso no aparecía ni como `# … is not set`. `BPF_SYSCALL=y`/`BPF_JIT=y` ya venían. Habilita cargar `scx_lavd` (paquete `scx-scheds`) **en runtime**, que es lo único que ataca el reparto de 8 CPUs con `load 22–34` del §3 | medio: scheduler nuevo, pero **se elige en runtime**; sin cargarlo no cambia nada | `pkill scx_lavd` / no cargarlo; kernel: `--rollback v8e` |
| **P3** | `LRU_GEN_ENABLED=y` | Medido hoy 02:25 en v8e: `/sys/kernel/mm/lru_gen/enabled` = **`0x0000`** (apagado). El `0x0003` del informe del 10-nov era un `echo y` de esa sesión: el `tmpfiles.d/uke-mglru.conf` del repo **no está instalado** en la tablet (grep en `/etc` = 0). Hornearlo quita la dependencia | bajo: MGLRU ya está compilado (`LRU_GEN=y`); se puede apagar en caliente (`echo n > …/enabled`) | `echo n > /sys/kernel/mm/lru_gen/enabled` (runtime); kernel: rollback |
| **P4** | `DAMON=y`, `DAMON_VADDR=y`, `DAMON_SYSFS=y` | Palanca para reclaim proactivo si el thrash sigue (§7 P4). **kdamond no arranca solo**: sin configurar, coste 0 | bajo (código muerto hasta que se configura) | no configurar; `echo off > /sys/kernel/mm/damon/admin/kdamonds/0/state` |
| **P5** | `UCLAMP_TASK=y` (+ `UCLAMP_BUCKETS_COUNT=5` auto) | Permite que el lanzador del juego pida `uclamp.min` alto y el scheduler lo mande a la X4 (hoy no hay forma de pedirlo desde userland) | bajo hasta que se use | nada lo usa si no se configura |

**Lo que NO se toca, y por qué:**

- **`HZ` 250 (P6)**: no ataca el cuello medido (memoria/scheduler); sube el coste en reposo y la tablet vive de la batería. Se queda en 250.
- **zram**: `ZRAM=m`, `ZRAM_MULTI_COMP=y`, `ZRAM_DEF_COMP="zstd"`, backends lz4+zstd. El ratio medido fue **4,8:1** (3,73 GiB → 780 MiB) y nunca se llegó al tope: no se cambia el compresor (§5.5 del informe). No se añade lz4hc: no hay problema de CPU de compresión medido y añadiría superficie sin dato.
- **THP**: `TRANSPARENT_HUGEPAGE_MADVISE` + `THP_SWAP=y` se quedan. `THP_ALWAYS` descartado a propósito (compactación bajo presión = parones).
- **PSI**: ya estaba `y` (y `MEMCG=y`). systemd-oomd no se usa, pero PSI es lo que mide la sonda y lo que decide el éxito (`PSI memoria avg300 < 10 %`).
- **ZSWAP / ZRAM_WRITEBACK**: fuera (no hay dispositivo de bloques de apoyo; el informe ya los descartó).
- **P2 (gobernador devfreq `msm-adreno-tz`/`performance`)**: no es config, es código downstream; queda fuera de v8f.

## 2. Comparación con los kernels de Android del repo (`android/`)

Fuente: `android/rendimiento-20261019/` (captura 19-oct, kernel **6.1.138-android14** del fabricante) y
`android/sistema-20261017/thermal.txt`. Todo medido por ADB, solo lectura.

| Tema | Android (6.1.138) | Nuestro v8e/v8f (mainline 7.2.9) | ¿Copiar? |
|---|---|---|---|
| CPU governor | **`walt`** (Qualcomm; tunables `hispeed_freq` 1113600, `hispeed_load` 90, `down_rate_limit_us` 0); disponibles walt/conservative/powersave/performance/schedutil | `schedutil` (mainline) en las 3 policies | **No**: `walt` es módulo del vendor, no está en mainline. El equivalente mainline es **sched_ext + uclamp** (P1/P5) |
| GPU devfreq | `msm-adreno-tz`, `max_gpuclk` **835 MHz** (devfreq max 835) | `simple_ondemand`, max **950 MHz**, sin `performance` ni `msm-adreno-tz`; `target_freq` de solo lectura | **No por config** (P2, código). Nuestro `uke-juego` ya sube `min_freq` a 633 |
| zram | `zram.ko`+`zsmalloc.ko` como módulos; device de **8 GiB** (16 777 216 sectores), swap prioridad **-2** | `ZRAM=m`+`ZSMALLOC=m`; zram 8 GiB zstd, swap -2 | **Ya igual** (tamaño y prioridad). Compresor: ellos no lo exponen en las capturas; nuestro zstd da 4,8:1 |
| I/O scheduler | registra `mq-deadline`, `kyber`, `bfq`; UFS con **mq-deadline** | igual: `sda` = `[mq-deadline]` (medido hoy por SSH) y los tres compilados | **Ya igual**, nada que hacer |
| cpuidle | WFI + c3 + `cluster rail-pc` (1,3–1,85 ms de latencia) | `cpuidle.governor=teo` en cmdline; estados del DT | No tocar: `teo` ya elige bien y el rail-pc es lo que el `teo` evita en cargas sensibles |
| Térmico | `step_wise` en 40+ zonas | `step_wise` (dtbo ciclo A, ramoops + enfriamiento) | **No**: ya es el mismo gobernador; el dtbo no se toca en v8f |
| MGLRU | no consta (6.1 vendor no lo trae activo) | compilado y **ahora horneado** (P3) | ventaja nuestra; mantener |

**Conclusión**: de Android no hay nada estructural que copiar (gobernadores propietarios, sin fuente). Lo que sí
confirma es que **nuestro reparto ya coincide** en lo barato (mq-deadline, zram 8 GiB) y que la palanca que falta
—reparto de CPU fino— es exactamente sched_ext/uclamp, no un gobernador.

## 3. Artefactos

| Artefacto | Ruta | Tamaño B | sha256 |
|---|---|---|---|
| **boot v8f (a flashear en `boot_a`)** | `build/bootimg/boot-uke-senemos-7.2.9-v8f.img` | 100663296 | `@BOOT_SHA@` |
| Image.gz build12 | `kernel/pokes/optim-ouke6/build12/arch/arm64/boot/Image.gz` | @IMGZ_SIZE@ | `@IMGZ_SHA@` |
| Image build12 | idem `Image` | @IMG_SIZE@ | `@IMG_SHA@` |
| .config build12 | `kernel/pokes/optim-ouke6/build12/.config` | — | `@CFG_SHA@` |
| módulos ouke11 (+26 propios) | `kernel/pokes/optim-ouke6/v8f-propios/modules-7.2.9-senemos.1.4054.3-ouke11-con-propios.tar.zst` | @TB_SIZE@ | `@TB_SHA@` |
| sha de los 26 propios | `…/v8f-propios/propios-ouke11.sha256` | @SH_SIZE@ | `@SH_SHA@` |
| parche scripts release | `deploy/optimizacion/kernel/v8f-parches/scripts-release-ouke11.diff` | — | `6f7d4f6ea8ebb5b1823b627cc1a0208d1e6f2c731b66f979fc41f3dc22489cff` |

Relectura tras flashear: `head -c 100663296 /dev/disk/by-partlabel/boot_a | sha256sum` == `@BOOT_SHA@`
(tamaño EXACTO de la imagen, patrón #241).

## 4. Orden de flasheo (NO ejecutar sin orden del dueño)

0. `bash deploy/optimizacion/kernel/v8f-parches/aplicar.sh --apply` — los 3 scripts de release pasan a aceptar
   `ouke11` (test en PC: `test-scripts-release.sh` → **21 PASA / 0 FALLA** contra copias de los scripts vivos).
   Con v8e en marcha el comportamiento no cambia.
1. `bash build/gates/flash-senemos-v8f-gated.sh --pre-modules` — instala `/lib/modules/…-ouke11` y
   `/usr/lib/uke-camaras/ouke11` (directorios NUEVOS; ouke10 no se toca).
2. `bash build/gates/flash-senemos-v8f-gated.sh --pre` — solo lectura: exige tablet en v8e, `boot_a` == v8e,
   `dtbo_a` == ciclo A, fs `clean` sin errores, scripts parcheados y módulos ouke11 completos.
3. Lector ACM único armado, vigía en pausa; `sync; systemctl poweroff`; el dueño: **Power + Vol-** a fastboot.
4. `bash build/gates/flash-senemos-v8f-gated.sh` — **1 escritura (`boot_a`)**, `set_active a`, `reboot`, `--post`.
   `dtbo_a` (ciclo A) **no se escribe**; `slot b` intacto.

Presupuesto (docs/proyecto/AGENTS.md): `battery-voltage` ≥ **3700 mV** y cargador de pared; registrar los 4 `slot-retry-count`
antes/después; ≤ 2 escrituras/día; semáforo y turno `sistema`.

## 5. Rollback a v8e (el par bueno)

`bash build/gates/flash-senemos-v8f-gated.sh --rollback v8e` — **1 escritura**: `boot_a` ←
`boot-uke-senemos-7.2.9-v8e.img` (`61b2362b…7239`, 100663296 B). Arranca con los `.ko` ouke10, que **siguen
instalados** (el `--pre-modules` solo añade ouke11). Los ouke11 se pueden dejar inertes o retirar con
`--undo-modules`. También `--rollback v8d|v8c` (releases ouke9/ouke8, sus módulos siguen instalados).
Requisito: fastboot a mano (Power+Vol-) tras apagado limpio. Los scripts parcheados por v8f aceptan ouke10, así
que el rollback no necesita revertir el parche.

## 6. Evidencia esperada tras arrancar (solo lectura, `--post`)

- `uname -r` = `7.2.9-senemos.1.4054.3-ouke11`; `uname -v` = `#12 SMP PREEMPT_DYNAMIC 2026-11-11 12:00:00 UTC`.
- `/proc/cmdline` **idéntica** a v8e byte a byte (el repack lo exige contra el boot v8e).
- G1–G15 como v8e (display, GPU, WiFi, escritorio, SMMU, V8-FSCK, RCU, Landlock, detectores de cuelgue) + **G16**:
  `CONFIG_SCHED_CLASS_EXT/BTF/UCLAMP_TASK/LRU_GEN_ENABLED/DAMON`, `/sys/kernel/btf/vmlinux`,
  `/sys/kernel/sched_ext`, `lru_gen/enabled` ∈ {0x0003, 0x0007}, `/sys/kernel/mm/damon/admin` y uclamp visibles.
- `/sys/kernel/btf/vmlinux` ≈ 3–8 MB; `Image` con BTF < **64 MiB** (techo del ABL; el repack aborta si se pasa).
- `scx_lavd` **no** se instala aquí: si el dueño quiere probarlo, `pacman -S scx-scheds` en la tablet y
  `scx_lavd --performance &`; si va mal, `pkill scx_lavd` (vuelve CFS) sin reflashear.

## 7. Riesgos y criterios de abortar

1. El árbol reconstruido **no** reproduce v8e → no se construye v8f (gate `bde9052f` en `build-v8f.sh`).
2. `Image` > 64 MiB por BTF → el repack aborta; plan B: `DEBUG_INFO_BTF_MODULES` ya está en n, y si aun así no
   cupiera, se quitaría también `DEBUG_INFO` (y con él sched_ext) → se replantearía P1.
3. Sin SSH a los 120 s del reinicio o `uke-boot-ok` no marca el slot a los 90 s → **rollback a v8e** inmediato.
4. Panic espurio por softlockup/hardlockup sin cuelgue real (los detectores de v8e siguen puestos) → más de 1 en
   24 h: rollback; primero probar `kernel.watchdog_thresh=20` en caliente.
5. MGLRU horneado: si el reclaim empeora (PSI memoria sube con el juego frente a v8e), `echo n > /sys/kernel/mm/lru_gen/enabled`
   en caliente y anotarlo; no hace falta rollback.
6. sched_ext: si `scx_lavd` cuelga o da `-EINVAL`, `pkill scx_lavd`; si el kernel peta al cargarlo, rollback.

## 8. Qué esperamos medir (criterio de éxito, del §8 del informe)

Con el juego: **PSI memoria avg300 < 10 %** y **swap < 1 GiB**; `pcpu_juego` > `pcpu_steamweb`; load < 10; GPU
sostenida ≥ 633 MHz. v8f añade a eso: (a) MGLRU activo desde el arranque, (b) posibilidad de `scx_lavd` y de
`uclamp.min` para el hilo principal, (c) DAMON disponible si el thrash sigue. **No** promete FPS: eso es
resolución interna/`direct_scanout` (§4.2 y §8.2 del informe).

## 9. Lo que v8f **no** arregla (contexto del 11-nov, posterior al informe)

La sesión de las 01:40–02:40 del 11-nov (`docs/notas/NOTAS-2026-11.md`, informe
`docs/informes/rendimiento/CUELGUE-MEMORIA-GPU-20261111.md`) afinó el diagnóstico con la sonda v4 **dentro del
cuelgue**: el `shmem` que se va a zram son **objetos GEM de `drm/msm`** (`shmem_gap` 1,90 GiB, `top_shmem` vacío),
y Turnip anuncia **VRAM 5582 MB** con 7,4 GiB de RAM total. La cuenta no cuadra por ~1,1 GiB: el pico del cargador
no cabe y el kernel puede **intercambiar páginas GEM que el driver está usando**.

Consecuencia honesta para este ciclo: **P1/P3/P5 no crean memoria**. P3 (MGLRU) y P4 (DAMON) mejoran *cómo* se
elige qué expulsar; P1/P5 mejoran *quién corre en qué núcleo* cuando el sistema está a `load 22–52` (el 70–86 %
de `sy` es compresión/descompresión de zram, y eso sí es CPU). Ninguno impide que las páginas GEM se vayan a zram.

El candidato real para el cuelgue es **K1** (que `drm/msm` marque las páginas GEM como no intercambiables mientras
el objeto está en uso — `MSM_BO_*`/`msm_gem_get_pages`/`shmem_read_mapping_page_gpu` → `SetPageUnevictable` o
`mlock` acotado por objeto) y **K2** (bajar la VRAM que anuncia Turnip). K1 es un cambio de driver con riesgo real
(una página mal marcada = OOM del driver): **no entra en v8f**, que es deliberadamente solo-config y reversible.
Queda propuesto como v8g con su propio pre-registro y su propio gate de memoria.

## 10. Reorientación del 11-nov (K1/K2/K3) — plan, no construido

Tras la corrección del dueño (el cuello es memoria GEM, no CPU), el orden pasa a ser **K1 > K3 > K2 > P1/P5**:

- **K1 (máxima prioridad, kernel, riesgo alto)**: que `drm/msm` no deje intercambiar las páginas GEM mientras el
  objeto está en uso. Puntos exactos en el árbol (verificados): `drivers/gpu/drm/msm/msm_gem.c`
  `pin_obj_locked()` (~295), `msm_gem_unpin_locked()` (~488), `get_vaddr()` (~717), `msm_gem_vunmap()` (~875),
  `msm_gem_free_object()` (~1042); ya existe `is_unevictable()` **interno** en `msm_gem.h:419` (pin_count/vaddr),
  pero solo lo usa el shrinker del driver, no el VM. Diseño: marcar el *mapping* shmem del objeto
  (`mapping_set_unevictable(obj->filp->f_mapping)`) al pin/vmap y limpiarlo al soltar, con
  `module_param` `gem_unevictable` (0/1/2) y tope global (`gem_unevictable_max_mb`, por defecto 2048). El
  mecanismo es el mismo de `SHM_LOCK` (`mm/shmem.c:2891`) y **MGLRU lo respeta**
  (`mm/vmscan.c:3315`: `if (mapping_unevictable(mapping)) return true;` en `vma_evictable`), así que P3 y K1 se
  refuerzan. Riesgo: si el tope no se respeta o se marca de más, se cambia swap por OOM; exige probar con
  `stress-ng --vm` + el juego y medir `shmem_gap` y `PSI`. **No se ha escrito el parche: sin árbol v8e no se
  puede compilar ni probar; y un parche de driver GPU sin probar no se entrega como candidato.**
- **K2 (usuariospace, no kernel)**: la «VRAM 5582 MB» la anuncia **Turnip/Mesa**, no el kernel. Mainline
  `drm/msm` no implementa `MSM_PARAM_GMEM_SIZE` (solo está en `include/uapi/drm/msm_drm.h:75`, herencia kgsl);
  el número sale de la heurística de `freedreno`/`tu_device`. Se arregla en Mesa (heap DEVICE_LOCAL) o, sin
  tocar Mesa, con `dxvk.conf` (`dxgi.maxDeviceMemory=2048`, ya probado por el dueño). Fuera del alcance de un
  kernel.
- **K3 (usuariospace)**: `systemd-oomd` (mira PSI) en lugar de/añadido a `earlyoom` (ciego a PSI; ya en `-m 20`
  con el juego primero en `--prefer`). Es un drop-in de systemd en la tablet, reversible, sin kernel.
- **P3/P5**: se mantienen en la config propuesta pero **secundarios**: P3 (MGLRU) es además requisito de que K1
  funcione en el camino de reclaim; P5 no hace nada sin userland que ponga `uclamp.min`.
- **P1 (sched_ext/BTF)**: queda en segundo plano; solo se justifica si tras K1 sigue habiendo `sy` alto por
  scheduler. BTF cuesta build y ~MB de Image; no ataca el thrash.
