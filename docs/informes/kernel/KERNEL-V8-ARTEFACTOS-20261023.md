# Kernel «v8» — ARTEFACTOS construidos en el PC (23-oct-2026, 03:15–04:30)

Implementa `KERNEL-V8-PROPUESTA-20261023.md`. **Nada flasheado, nada de fastboot, tablet solo leída por SSH, ledger real sin
tocar, sin commit.** Binarios (imágenes, cpio, `.ko`, tarballs) en carpetas ignoradas (`kernel/pokes/`, `build/bootimg/*.img`;
comprobado con `git check-ignore`).

## 1. v8a — LISTO PARA FLASHEAR (con la precondición del fsck en frío)

| Artefacto | Ruta | Tamaño | sha256 |
|---|---|---|---|
| **boot v8a** | `build/bootimg/boot-uke-senemos-7.2.9-v8a.img` (+ `.sha256`) | 100663296 B (= partición) | **`bd26d49671c42acf114431b64a9e4b68531c1d336c525674fdebcebc5971bad4`** |
| Image.gz | `kernel/pokes/optim-ouke6/v8a/kernel/Image.gz` | 17652273 B | `f3d19271f02f5b5cc9e6ddc32965ed7616eb0ae918ddbbe1d57b01ccf0e124e2` |
| Image | `…/v8a/kernel/Image` | 52206080 B (`image_size` 54984704 = 52,4 MiB; v7 51,0 MiB; techo 64 MiB) | `05272387549b188943ad7de1938ea35f333145b7244f81a7b0cd233a4f257acf` |
| .config | `…/v8a/kernel/.config` | | `cdc444f16c2f4f222697fcaf1129cd74da6a07dccb09d6f307c77fcf5ab80fcd` |
| initramfs | `kernel/pokes/optim-ouke6/v8a/uke-k34-fw-v8a-initramfs.cpio.gz` | 2609079 B (cpio 5767168 B, +3,7 MB) | `af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591` |
| /ukeinit nuevo | `…/v8a/ukeinit-v8a` | 18180 B | `af193dbe7f0dc134d9fca1cb626e24614cc74f00272b7c217834e94c50623816` |
| rollback v7 | `build/bootimg/boot-uke-senemos-7.2.9-v7.img` | | `0f86cd77129ca643d97c6010fb8049cae2f807bedb82462228e492b6cb9650e4` |

**Qué es**: el Image de v7 **sin recompilar nada** salvo el enlace. El initramfs va embebido (`CONFIG_INITRAMFS_SOURCE`,
`ramdisk_size 0`), así que sustituirlo exige re-enlazar: `build/gates/build-v8a.sh` copia `build7` (rsync, sin `modinst`),
cambia **solo** `INITRAMFS_SOURCE` y hace `make Image.gz` con la misma LOCALVERSION/toolchain (clang/lld 23.1.3).
Recompiló 3 objetos (`usr/initramfs_data.o`, `init/version.o` por el banner, `kernel/configs.o` por `/proc/config.gz`) + enlace
(no es un no-op ni un rebuild completo; log `v8a/kernel/build8a.log`). Banner `… -ouke5 … #8 SMP PREEMPT 2026-10-23 12:00:00 UTC`.
- `diff build7/.config v8a/.config` = solo `CONFIG_INITRAMFS_SOURCE`; vermagic del Image idéntico a v7
  (`7.2.9-senemos.1.4054.3-ouke5 SMP preempt mod_unload aarch64`) ⇒ **mismos `.ko`, no se instala ningún módulo**.
- `build8a` se reconvirtió luego en `build8` (disco); los artefactos se conservaron con `cp -p`. `build-v8a.sh` lo regenera en ~2 min.

**cpio** (`build/gates/mkcpio-v8a.py`, reproducible: 2 ejecuciones = mismo sha): base `uke-k34-fw-k52b2` (`ebc2de46…`, el de v7) y
`/ukeinit` base `fcdd63f1…`. No se extrae a disco: se reescribe en formato newc (el escritor re-emite el cpio base **byte a byte**),
así las 47 entradas heredadas conservan modo/uid/mtime/orden; cambia el cuerpo de `/ukeinit` (`patch -p1` de `build/init/ukeinit-v8.diff`
limpio, sin fuzz) y se añaden `/bin/e2fsck` + `/lib/{ld-linux-aarch64.so.1,libext2fs.so.2,libcom_err.so.2,libblkid.so.1,libuuid.so.1,libe2p.so.2,libc.so.6}`.
Binarios del staging, **sha == mtree de pacman == ficheros de la tablet** (medido por SSH): e2fsprogs 1.47.4-1, glibc 2.43; libblkid/libuuid
son de util-linux-libs **2.42.4-1** (el mtree del staging es de 2.42.2 y está desfasado: el pin sale del mtree instalado en la tablet,
cuyo `.pkg.tar.xz.sig` está en su caché). ELF64 AArch64, cierre de NEEDED dentro del cpio, intérprete `/lib/ld-linux-aarch64.so.1` presente;
smoke `qemu-aarch64 -L <cpio> /bin/e2fsck -V` → `e2fsck 1.47.4 (6-Mar-2025)`.

**cmdline v8a** (`build/gates/repack-senemos-v8a.py`, gates G0–G8 de v7 en verde + nuevos): v7 **menos** `hung_task_timeout_secs=20
hung_task_panic=0 watchdog_thresh=10 printk.always_kmsg_dump=0` **más** `cpufreq.default_governor=schedutil` al final; todos los
`REQUIRED` 1 vez; los 4 tokens muertos añadidos a `FORBIDDEN`. 335 B, acaba en ~1175 < 2048. `unpack_bootimg`: kernel == Image.gz,
cmdline == G2. G6: solo cambian kernel_size, campo cmdline y zona del kernel respecto a la base s240.

**Script** `build/gates/flash-senemos-v8a-gated.sh` (derivado del de v7): mismos gates de PC (shas, admisión del DT ×4 + control
negativo s288, 1 escritura `boot_a`, 0 a `dtbo_a`) y de fastboot (≥3700 mV, `slot-retry-count:b` ≥3, lector ACM único); nuevo gate
de cabecera (cmdline exacta, kernel == `f3d19271`, cpio `af355bb9` embebido byte a byte); `--pre` de **solo lectura** (v7 #7 vivo +
`dumpe2fs -h`; **aborta si el fs está «with errors»**); `--post` = gates de v7 + **G11 v8a** (V8-FSCK rc 0|1 y su duración, `mount ro`
sin respaldo, `findmnt /` sin `norecovery`, 0 `EXT4-fs error`, cmdline sin tokens muertos y con schedutil, dmesg sin «Unknown … hung_task»,
todas las políticas en schedutil); modetest de G3 **desactivado por defecto** (display = v7 byte a byte; `V8_MODETEST=1` lo activa);
`--rollback v7` (1 escritura). Sin `--post-modules` (misma release). `UKE_IP` para usar Tailscale (por defecto RNDIS como v7).
- `--check` en el PC: **GATES DE PC OK** (23-oct 03:22).
- `--pre` (por Tailscale, 03:23): **ABORTA como debe**: `Filesystem state: not clean with errors`, `FS Error count: 15`,
  `rw,relatime,norecovery` ⇒ falta el fsck en frío.

### Qué se probó del /ukeinit nuevo y qué no
| Prueba | Resultado |
|---|---|
| `sh -n` y `busybox ash -n` con el busybox **del cpio** bajo qemu-aarch64 | OK |
| `build/gates/test-ukeinit-v8a.sh`: el texto **real** del bloque S123/V8 ejecutado por el busybox ash del cpio (qemu) con el e2fsck aarch64 del cpio sobre imágenes ext reales, reloj de 1970 como en el initramfs (`E2FSCK_TIME=514245`, rtc-pm8xxx «1970-01-06» medido) y `mount` simulado | **8/8 PASA** (salida en `v8a/test-ukeinit-v8a.out`): sin journal limpio rc=0 → `mount ro` → switch_root; ext3 limpio rc=0; sin journal «not clean with errors» → preen rc=1; journal con `needs_recovery` → e2fsck lo reproduce rc=0; corrupto (bitmap fuera del fs) → rc=4, AVISO y **sigue**; `ro` falla → respaldo `ro,noload`; ambos fallan → fallback fork; cpio sin e2fsck → monta sin fsck. 0 `reboot` fuera de comentarios |
| Montaje con el **kernel real** del PC (7.2.11, udisksctl, sin root): imagen con las features de sda32 (sin has_journal), `-t ext4 -o ro` | `ext4 ro,nosuid,nodev,relatime` (**sin norecovery**), dmesg «mounted filesystem … ro without journal» (`v8a/test-kernel-mount-pc.txt`) |
| ext3 con `needs_recovery` | «recovery complete» (el automontador lo montó rw antes; el caso exacto «ro reproduce» no se aisló: queda por ext4.rst) |
| **NO probado** | el Image v8a arrancando (uke-abl.c entra en pánico con un DT que no sea el de la uke ⇒ no hay qemu-system posible); **duración de un `e2fsck -p` completo sobre sda32** (106 GB, 6,9 M inodos) con el fs sucio; comportamiento con 7.2.9 (el del PC es 7.2.11) |

## 2. v8b — compilado (Image + módulos + .ko propios), SIN boot.img todavía

| Artefacto | Ruta | sha256 |
|---|---|---|
| Image.gz ouke8 | `kernel/pokes/optim-ouke6/build8/arch/arm64/boot/Image.gz` | `dc267c59edcac1b395e9d234c5c66a94c39612c2b08f4331f7d15335568aae99` |
| .config build8 | `…/build8/.config` (diff en `build8/config-diff-build7.txt`) | `b23a61b05719048f23d3193ae37a5bd59f02dbf09b7806cbe3dae0d3d2e1c291` |
| módulos del árbol | `…/build8/modules-7.2.9-senemos.1.4054.3-ouke8.tar.zst` (17664948 B, 1134 .ko = mismos que v7) | `528d159ce0893143500f01dab8d720fe8cfe6d9aad7c9a5c2c3c00e950d99a99` |
| **árbol + propios** | `…/v8b-propios/modules-7.2.9-senemos.1.4054.3-ouke8-con-propios.tar.zst` (17930806 B; `lib/modules/…-ouke8/{kernel,extra,updates}` + `usr/lib/uke-camaras/ouke8/`, depmod hecho) | `d05d3708025e883b404d011379c99b69a5d796d6dec2af4549073c340484fb11` |
| shas de los 26 propios | `…/v8b-propios/propios-ouke8.sha256` | |

- `build/gates/build-v8b.sh` (desprendido, 03:24–04:16): `.config` = build7 + bloque A de `ouke8.config.delta` + `INITRAMFS_SOURCE` = cpio v8a.
  Gate interno: el diff contra build7 es **exactamente** `PSI=y`, `PSI_DEFAULT_DISABLED` n, `LRU_GEN=y`, `LRU_GEN_ENABLED` n, `LRU_GEN_STATS` n,
  `LRU_GEN_WALKS_MMU=y` (automática), THP `ALWAYS`→`MADVISE`, `INITRAMFS_SOURCE`. `MODVERSIONS` sigue n. **Bloques B y C: no** (B es decisión
  del dueño y DEBUG_INFO no cabe en el disco del PC; C es ciclo propio).
- Release `7.2.9-senemos.1.4054.3-ouke8`, banner `#8 … 2026-10-23 13:00:00 UTC`, vermagic `…-ouke8 SMP preempt mod_unload aarch64`;
  6961 CC, 0 warnings; `image_size` 55050240 (52,5 MiB). En System.map: `psi_init`, `psi_proc_init`, `pressure_write`,
  `lru_gen_init_*` ⇒ `/proc/pressure/*` y `/sys/kernel/mm/lru_gen/` existirán (MGLRU dormido hasta `echo y > …/enabled`).
- `build8` **podado** tras compilar los propios (sin `.o/.cmd/.ko` intermedios; 281 MiB): sirve para módulos externos (verificado:
  `uke_qcom_stats.ko` recompilado tras podar = mismo sha) pero un cambio del kernel exige build completo (~50 min). PC: 16 GB libres.

### Módulos propios (`build/gates/build-v8b-propios.sh`, mismas recetas del repo, salida en carpeta ignorada)
**Prueba de receta**: el modo `repro` compila contra el árbol ouke5 y compara con lo **instalado en la tablet** (sha leído por SSH):
**26 de 27 byte a byte idénticos** ⇒ las recetas son exactamente las que produjeron lo que corre hoy, y su salida ouke8 es de fiar.

| Destino en la tablet | Fuente / receta | ouke5 instalado = repro | ouke8 (sha16) |
|---|---|---|---|
| extra/uke_audio_e2d,e3,e5,e7i2c,e8b,e9a | `deploy/audio/module/` · `audio/build-module.sh` | sí (6/6) | 0122cf15 72ac421e 5c0660a8 567fab69 aed49862 2c8c9256 |
| extra/uke_fs19xx | `deploy/audio/fs19xx/` · `build.sh` | sí | 4c4c9450 |
| updates/snd-q6apm, q6apm-lpass-dais | `deploy/audio/q6apm-port/` + `audio/kernel/0005–0009` · `build.sh` | sí | 514b2ef1, 58d116f7 |
| extra/uke_bt_a, _b, _uart | `deploy/bt/module/` · `bt/build.sh` | sí | aae6ba2e 08de11f3 3457987b |
| updates/hci_uart | `deploy/bt/hciqca/` · `build-hciqca.sh` | sí | 8eba1664 |
| extra/uke_qcom_stats | `deploy/bateria/qcom-stats/src/` (receta de su build.sh replicada: el original escribe en `out/` del repo) | sí | a86a6d64 |
| extra/uke_tapa | `deploy/tapa/module/` + `tapa/out/uke-tapa.dtbo` (ídem) | sí | 084e39c5 |
| /usr/lib/uke-camaras: camcc, camcc-cliffs, rear, ov13b10, camss(overlay), front, ov08d10, **uke-camss** | `deploy/camaras/{module,dts,patches/gen-modules.py}` · `camaras/build.sh` con `CPPX=-DWITH_IOMMU UKE_SENSDBG=1 UKE_RXIRQ=1 UKE_CSID_LOG=1 UKE_PHY_LOG=1 UKE_CAMSS_NAME=qcom-camss` (**sin** `UKE_CPHY_RX_HZ`: descubierto por diff de `.rodata` 400 MHz vs 19,2 MHz) | sí (8/8) | ver `propios-ouke8.sha256` |
| /usr/lib/uke-camaras: ldob14, cam_lens, dw9714 | `deploy/camaras/vcm/` · `build-vcm.sh` | sí (3/3) | 8f448678 67f00e71 41a858f5 |
| extra/uke_audio_e8a | `audio/module/uke_audio_e8a.c` | **NO** (el instalado es del 19-oct, fuente posterior) | **no se lleva a ouke8**: ningún script lo carga (amps usa e8b/e9a) |
| extra/snd-q6apm-uke, q6apm-lpass-dais-uke | copias viejas con otro nombre de fichero (19-oct) | — | **no se llevan** (duplican a updates/) |
| /usr/local/share/uke/mods/*.ko (10) | vermagic `7.2.0-rc2-palawan`; solo los usa `uke-adsp.service` (`ConditionKernelVersion=!*senemos*`) | — | **nada que hacer** |

`depmod -e -F build8/System.map` sobre árbol+propios: **0 símbolos sin resolver**; `modprobe -R 'of:NspiT(null)Cqcom,geni-spi'` →
`spi_geni_qcom`; `snd-q6apm`/`hci_uart` resuelven a `updates/`. En `bt/build.sh` fallan pruebas del arnés de **scripts de despliegue**
(`test-bt-wait`, `test-deploy-sim`: tiempos con la máquina a carga 20 y simulaciones de deploy), no de módulos: su sección 4 (vermagic,
símbolos, dtbo embebido, reproducible en 2 rutas) está entera en verde.

### Scripts de la tablet que miran la release (grep por SSH en /usr/local, /etc y /usr/lib/uke-camaras)
Parche preparado **sin aplicar**: `deploy/optimizacion/kernel/v8b-parches/scripts-release-ouke8.diff`
(aplica limpio con `patch -p1 -d /` sobre copias idénticas a la tablet; `bash -n` OK; con ouke5 no cambia nada):
- `/usr/local/sbin/uke-audio-up.sh:52` y `uke-audio-amps-up.sh:93`: `*senemos*ouke[45]*` → `*senemos*ouke[458]*`.
- `/usr/lib/uke-camaras/uke-camaras-up.sh:9`: exige `== …-ouke5` → acepta ouke8 cargando de `/usr/lib/uke-camaras/ouke8/`
  (los `.ko` ouke5 se quedan donde están ⇒ rollback sin tocar nada).
- Resto revisado y genérico (sin cambio): `uke-bt-up.sh:87` y unidades `ConditionKernelVersion=*senemos*`, `uke-carga-*`
  (vermagic == `uname -r`), `uke-wifi-up.sh`, `uke-adsp-load.sh` (`/lib/modules/$(uname -r)`), `omarchy-update-restart`.

## 3. Pasos del flash de mañana (v8a; un cambio por ciclo)
1. *(sin flash, dueño)* semáforo inter-proyecto + turno; `deploy/optimizacion/fsck-journal.sh pre` → `backup` → `fsck`
   (USB, interactivo) → `reboot` → `post`: fs **`clean`**, sin «with errors». **No** activar todavía el journal.
2. Pre-registrar la fila en el ledger hermano (borrador en la propuesta §6) con boot **`bd26d496…`** (100663296 B), Image.gz `f3d19271…`,
   cpio `af355bb9…`, rollback v7 `0f86cd77…`.
3. `bash build/gates/flash-senemos-v8a-gated.sh --check` y `UKE_IP=uke bash build/gates/flash-senemos-v8a-gated.sh --pre` (debe pasar).
4. Lector ACM único armado (`uke-consola-lector.sh`), vigía en pausa; **apagado limpio** (`poweroff`), el dueño pone fastboot
   (Power+Vol-), cargador de pared.
5. `bash build/gates/flash-senemos-v8a-gated.sh` → gates fastboot → 1 escritura `boot_a` → `set_active a` → reboot → `--post` automático.
6. PASA = G1–G10 como v7 + G11; a los >90 s `qbootctl` `Successful: 1` del slot activo. Anotar `V8-FSCK` rc y duración.
7. Después, en otro momento *(sin flash)*: `fsck-journal.sh journal` + reboot (propuesta §3 paso 3).
8. **v8b** es otro ciclo, otro día: falta `repack-senemos-v8b.py` + `flash-senemos-v8b-gated.sh` (boot.img con el Image.gz `dc267c59…`
   y la cmdline de v8a), instalar el tarball «con-propios» en `--pre` (release nueva ⇒ antes del flash, sin tocar `-ouke5`; las cámaras
   a `/usr/lib/uke-camaras/ouke8/`) y aplicar `scripts-release-ouke8.diff`.

## 4. Riesgos abiertos
- **e2fsck -p de arranque sin medir en sda32**: con el fs limpio sale al instante; tras un apagado sucio (sin journal el fs queda
  «not clean») hará un chequeo **completo** en cada arranque así (duración desconocida, 106 GB). No hay `timeout` (busybox lo trae:
  `busybox timeout` sería posible, pero matar e2fsck a medias es peor que esperar; decisión del dueño). Un cuelgue de e2fsck dejaría
  el arranque parado antes de `uke-boot-ok` (el slot no se marca; el watchdog no rescata, R-42). Mitigación: precondición del fsck en frío
  y el journal después.
- Con `rc ≥ 4` el arranque **sigue** montando un fs con errores (igual que v7 hoy); el AVISO queda en kmsg/G11.
- **Rollback con journal** (propuesta §3): una vez activado `has_journal`, volver a v7 solo desde apagado limpio o tras e2fsck en frío.
- El primer `--post` de v8a no prueba el journal (fs sin él); el camino `ro` + replay en 7.2.9 queda por ver en el paso 7.
- v8b: cambio de ABI ⇒ cualquier `.ko` olvidado se rechaza por vermagic (falla seguro); cámaras y audio dependen del parche de scripts.
- El mtree de util-linux-libs del staging está desfasado (2.42.2 en la db, ficheros de 2.42.4).
- Pruebas `bt/build.sh` del arnés de despliegue en rojo con la máquina cargada: re-ejecutar en frío antes de desplegar BT ouke8.

## 5. Ficheros nuevos (texto, para el commit del orquestador)
`build/gates/{mkcpio-v8a.py,build-v8a.sh,repack-senemos-v8a.py,flash-senemos-v8a-gated.sh,test-ukeinit-v8a.sh,build-v8b.sh,build-v8b-propios.sh}`,
`docs/informes/kernel/KERNEL-V8-ARTEFACTOS-20261023.md`, `build/bootimg/{boot-uke-senemos-7.2.9-v8a.img.sha256,repack-senemos-7.2.9-v8a-report.txt}`,
`deploy/optimizacion/kernel/v8b-parches/scripts-release-ouke8.diff`.
