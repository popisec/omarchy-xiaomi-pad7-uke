# PRE-REGISTRO — kernel «v8g» de PRUEBA (K1: GEM no intercambiable) — 11-nov-2026

**Estado: LISTO PARA FLASHEAR (pre-registrado). NO FLASHEADO.** Gates de PC en verde el 11-nov 11:40. Autorizado por el dueño: se construye aunque el árbol **no** reproduzca
v8e exacto, porque el objetivo es probar **K1** (que `msm` no deje mandar a zram los buffers GEM en uso) y el
dueño autoriza tocar el kernel y reiniciar con él.

Base del diagnóstico (11-nov, `docs/notas/NOTAS-2026-11.md` y `CUELGUE-MEMORIA-GPU-20261111.md`): con el juego
cargando, `Shmem` 3,4 GiB **sin dueño en `/proc/*/smaps_rollup`** (son GEM de `drm/msm`), PSI memoria 97 %,
`cpu_sy` 70–86 % (zram comprimiendo/descomprimiendo en bucle) y GPU a 255 MHz esperando. En el PC el mismo save
carga; en ARM64 se queda en `Unloading 12 Unused Serialized files`.

## 1. Qué es v8g (y qué NO es)

- **Sí**: árbol reconstruido desde `r3-work/dest` + `0001-icc-uke-sync-nodrv` + `0002-gunyah-wdt-resume` +
  `0045-uke-rpmh-camera-rails` + `0046-uke-smmu-camera-ife` (cámara/SMMU) + **overlay USB v2** regenerado
  (sin `usb-psy-name`) + **K1**. Los 11 `.ko` de cámara y los 3 de VCM compilan contra este árbol (26 propios en total).
- **No**: no es v8e byte a byte. Faltan parches uke de la serie k/l que no están en el repo en orden aplicable
  (ver §5). Esto es un kernel **de prueba**, no un candidato a sustituir v8e sin medir.
- Config: la de v8e (`a3d2a9c5`) + **P3** `LRU_GEN_ENABLED=y`, **P4** `DAMON(+VADDR/SYSFS)`, **P5** `UCLAMP_TASK=y`.
  **Sin P1** (BTF/sched_ext): no ataca el thrash y encarece build/Image; queda para otro ciclo si hace falta.
  Diff exacto: `build/gates/v8g-config-diff-esperado.txt` (24 líneas).

## 2. K1 — qué hace exactamente

Parche: `build/gates/patches/v8g-k1-gem-unevictable.patch` (`drivers/gpu/drm/msm/msm_gem.{c,h}`).

- Añade `bool unevictable` a `struct msm_gem_object` y, cuando el objeto está **pinneado o con vmap** (modo 1,
  por defecto), marca su mapping shmem con `mapping_set_unevictable()`; al soltarlo lo limpia con
  `mapping_clear_unevictable()`.
- **Por qué funciona con P3**: con MGLRU, `vma_evictable()` consulta `mapping_unevictable()`
  (`mm/vmscan.c:3315`) y no mete esas páginas en el camino de swap. Es el mismo mecanismo que `SHM_LOCK`
  (`mm/shmem.c:2891`).
- **Tope**: `gem_unevictable_max_mb` (2048) contado en un `atomic64` global; si marcar el siguiente objeto pasaría
  del tope, no se marca (sigue siendo intercambiable). Evita convertir presión de memoria en OOM.
- **Parámetros** (built-in `msm`, en `/sys/module/msm/parameters/`):
  - `gem_unevictable`: `0` off, `1` pin/vmap (por defecto), `2` además todo objeto desde su creación (no se limpia
    al quedar ocioso; solo al liberarlo).
  - `gem_unevictable_max_mb`: tope en MiB (`0` = sin tope).
- **Reversión en caliente**: `echo 0 > /sys/module/msm/parameters/gem_unevictable` deja de marcar nuevos objetos
  (los ya marcados siguen así hasta que se despinneen/liberen; para limpiar del todo, reiniciar). No hace falta
  reflashear para apagar K1.
- **Riesgo asumido**: si el tope se queda corto, K1 no cubre todo el GEM (seguirá habiendo swap de GEM y el
  cuelgue); si se sube demasiado (p. ej. `4096`), la memoria no reclamable puede llevar a OOM del driver/juego.
  El valor de partida es 2048 MiB porque el GEM medido es ~3,4 GiB y el anónimo ~2 GiB: con 2 GiB marcados y
  zram para el resto, la cuenta cabe en 7,4 GiB. **Ajuste en caliente sin reflashear**, que es el objetivo.

## 3. Artefactos

| Artefacto | Ruta | sha256 |
|---|---|---|
| boot v8g | `build/bootimg/boot-uke-senemos-7.2.9-v8g.img` | `eee7535329ee6d197f79b476ea0ca6a1e297ae5e24b1cdb407060388cbf82c75` |
| Image.gz build12 | `kernel/pokes/optim-ouke6/build12/arch/arm64/boot/Image.gz` | `240bcec00a131fda281aea9687faf671f5e50f8d03e60c5ff67b13df552a5c89` |
| Image | idem `Image` | `d75104ea9e3b8a1b711553180eb73763df641786b08943cfde50c731f0871dd3` |
| .config | `kernel/pokes/optim-ouke6/build12/.config` | `8a9b1eb27ac758c54f775235cea896fdbb155f7d1756f6169321ad06b03c926e` |
| módulos ouke11 (+26 propios) | `kernel/pokes/optim-ouke6/v8g-propios/modules-…-ouke11-con-propios.tar.zst` | `bcc1a99d85c5826cb9d8a31fb44608d272d791f6e596a54d56dff9b203c73fda` |
| propios | `…/v8g-propios/propios-ouke11.sha256` | `8cd1dfe66861114975d829f3014edcd78919c259cbafdba591ac2dc78abf9b37` |
| K1 | `build/gates/patches/v8g-k1-gem-unevictable.patch` | `7ef45f0d28831e9fdde568f25c219afe7091749b67a4c798c38e39a9849e7ea7` |

## 4. Flash (NO ejecutar sin la orden del dueño) y rollback

0. `bash deploy/optimizacion/kernel/v8g-parches/aplicar.sh --apply` — los 3 scripts de release pasan a aceptar
   `ouke11` (test PC: 21 PASA / 0 FALLA).
1. `bash build/gates/flash-senemos-v8g-gated.sh --pre-modules` — instala `/lib/modules/…-ouke11` y
   `/usr/lib/uke-camaras/ouke11` (directorios nuevos; ouke10 intacto).
2. `bash build/gates/flash-senemos-v8g-gated.sh --pre` — solo lectura: tablet en v8e, `boot_a` == v8e,
   `dtbo_a` == ciclo A, fs clean, scripts parcheados, módulos ouke11 completos.
3. Lector ACM único armado; `sync; systemctl poweroff`; dueño: Power+Vol- a fastboot.
4. `bash build/gates/flash-senemos-v8g-gated.sh` — **1 escritura (`boot_a`)**, `set_active a`, `reboot`, `--post`.
   `dtbo_a` no se toca; slot b intacto.

**Rollback**: `bash build/gates/flash-senemos-v8g-gated.sh --rollback v8e` (1 escritura: `boot_a` ← `61b2362b…`,
los `.ko` ouke10 siguen instalados). Los ouke11 quedan inertes (`--undo-modules` los retira).

## 5. Qué falta respecto a v8e (riesgo asumido)

Evidencia: el `Image.gz` reconstruido **no** da `bde9052f` y al comparar cadenas con el `Image` real faltaban
`camera ACTLR write did not stick` (ya incorporado con 0046) y `qcom,cliffs-camss`, y sobraba el overlay USB v1
(`qcom-battmgr-usb`, ya corregido con el overlay v2 regenerado). Siguen **sin incorporar** los parches uke de la
serie k/l de los que no hay fuente en el repo:

- DT/xiaomi-uke y `qcom,cliffs-camss` (nodo de cámara del DT base; las cámaras en v8e cargan con el DTBO
  `uke-cam-camss.dtbo` de `deploy/camaras/dts`, que sí está, pero el DT base difiere).
- Posibles ajustes de `icc`/`arm-smmu` posteriores a la base senemos (los de v8d/v8e están: 0001/0002).
- Cualquier parche de la serie l (panel/KTZ) que la base senemos ya no lleve.

**Riesgo**: cámara y DT pueden comportarse distinto que en v8e; USB debería quedar como v8e (v2). El display, el
panel y el arranque vienen de la base senemos, que es la que arrancó en octubre; aun así **esto es un kernel de
prueba**: si no arranca o la pantalla queda mal, rollback a v8e.

## 6. Cómo saber si K1 sirvió (lo que hay que medir)

1. `cat /sys/module/msm/parameters/gem_unevictable` → 1 y `…_max_mb` → 2048; `grep Unevictable /proc/meminfo` > 0
   con el juego cargando.
2. Durante la carga: `Shmem` (meminfo) **no** debe aparecer como `orig_data_size` creciendo en
   `/sys/block/zram0/mm_stat`, y PSI memoria debe bajar de 97 %.
3. `cpu_sy` debe bajar de 70–86 % (menos compresión/descompresión) y la GPU no debe quedarse a 255 MHz esperando.
4. Si el juego sigue igual: subir el tope (`echo 4096 > …_max_mb`) y/o probar modo 2 (`echo 2 > …gem_unevictable`)
   antes de descartar K1; si aparece OOM o cuelgue del driver, bajar a 1024 o `echo 0`.
