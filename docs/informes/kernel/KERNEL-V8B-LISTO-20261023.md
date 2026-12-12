# Kernel «v8b» — LISTO PARA FLASHEAR (23-oct-2026, ~18:35)

Preparado en el PC. **Nada flasheado, nada de fastboot, tablet solo leída por SSH (RNDIS 192.168.42.129), ledger real sin tocar,
sin commit.** Binarios en carpetas ignoradas (`build/bootimg/*.img`, `kernel/pokes/`; `git check-ignore` comprobado).
Antecedentes: `KERNEL-V8-PROPUESTA-20261023.md`, `KERNEL-V8-ARTEFACTOS-20261023.md`; v8a flasheada a las 18:06 (ledger #676 PASA).

## 0. Estado de la tablet medido hoy (18:20–18:30, solo lectura)
| Hecho | Evidencia |
|---|---|
| Corre v8a | `uname -r` `7.2.9-senemos.1.4054.3-ouke5`, `uname -v` `#8 SMP PREEMPT 2026-10-23 12:00:00 UTC`; `boot_a` releído (hash a 100663296 B) == `bd26d496…bad4` |
| rootfs con journal | `dumpe2fs -h`: `has_journal … needs_recovery`, `Filesystem state: clean`, sin `FS Error count`; dmesg `V8-FSCK: rc=0 t=1s`, `mounted filesystem … ro with ordered data mode`; hilo `jbd2/sda32-8`; `findmnt /` `rw,relatime` |
| Espacio | `/` 82 G libres; `/root`, `/usr/lib/modules` y `/usr/lib/uke-camaras` en el mismo fs (st_dev 66320) ⇒ `mv` = rename atómico; `/lib -> usr/lib` |
| Herramientas | `patch`, `depmod`, `modinfo`, `zstd`, `tar`, `base64` presentes |
| Puertas de release | `grep -rn 'ouke[0-9]' /usr/local /etc /usr/lib/uke-*`: solo 3 funcionales (`uke-audio-up.sh:52`, `uke-audio-amps-up.sh:93`, `uke-camaras-up.sh:9`); el resto son comentarios. Además revisados `insmod\|ConditionKernelVersion\|senemos`: unidades `*senemos*` (genéricas), `uke-bt-up.sh:87` `*senemos*`, `uke-carga-start.sh` (`/lib/modules/$REL`), `/usr/local/bin/uke-adsp-load.sh` (`/lib/modules/$(uname -r)`), `/usr/local/sbin/uke-adsp-load.sh` (insmod de `/usr/local/share/uke/mods`, solo `uke-adsp.service`, `ConditionKernelVersion=!*senemos*` ⇒ no corre) |
| .ko cargados fuera de `kernel/` | 13 de `…-ouke5/{extra,updates}` (audio e2d/e3/e5/e7i2c/e9a, fs19xx, q6apm, lpass-dais, uke_bt_b, hci_uart, tapa, qcom_stats) + **11 de cámara por `insmod` de ruta** (`/usr/lib/uke-camaras/*.ko`). Táctil = `spi_geni_qcom` (árbol) + spidev/uinput; lápiz = BLE en Python (sin .ko) |
| Otros .ko sueltos (no los carga nadie al arrancar) | `/root/{uke-cam (9), uke-cam23 (8), uke-camaras-inst (11), uke-altavoces (1), modulos-huerfanos-v6 (2)}`, `/root/*.ko` (12), `/usr/local/share/uke/mods` (10, palawan) |
| Observación | THP hoy `[always]` aunque `/etc/tmpfiles.d/uke-thp.conf` escribe `madvise` (no investigado; con v8b el valor por defecto del kernel ya es madvise) |

## 1. Artefactos
| Artefacto | Ruta | Tamaño | sha256 |
|---|---|---|---|
| **boot v8b** | `build/bootimg/boot-uke-senemos-7.2.9-v8b.img` (+ `.sha256`, informe `repack-senemos-7.2.9-v8b-report.txt`) | **100663296 B** (= partición) | **`28ce7ec3a29f46c07ce225be0b6eef650dcf5fe392fccde2d63370d135e67db3`** (2 ejecuciones = mismo sha) |
| Image.gz | `kernel/pokes/optim-ouke6/build8/arch/arm64/boot/Image.gz` | 17690883 B | `dc267c59edcac1b395e9d234c5c66a94c39612c2b08f4331f7d15335568aae99` |
| Image | `…/build8/arch/arm64/boot/Image` | 52271616 B (`image_size` 55050240 = 52,5 MiB < 64) | `b6724eeb728675d588f0199092b82ba3c1343aa33d94766d2efd76853831472e` |
| .config | `…/build8/.config` | | `b23a61b05719048f23d3193ae37a5bd59f02dbf09b7806cbe3dae0d3d2e1c291` |
| initramfs embebido | `…/v8a/uke-k34-fw-v8a-initramfs.cpio.gz` (el de v8a) | 2609079 B | `af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591` |
| módulos árbol + propios | `…/v8b-propios/modules-7.2.9-senemos.1.4054.3-ouke8-con-propios.tar.zst` | 17930806 B | `d05d3708025e883b404d011379c99b69a5d796d6dec2af4549073c340484fb11` |
| shas de los 26 propios | `…/v8b-propios/propios-ouke8.sha256` | | |
| rollback v8a | `build/bootimg/boot-uke-senemos-7.2.9-v8a.img` | 100663296 B | `bd26d49671c42acf114431b64a9e4b68531c1d336c525674fdebcebc5971bad4` |
| rollback v7 | `build/bootimg/boot-uke-senemos-7.2.9-v7.img` | | `0f86cd77129ca643d97c6010fb8049cae2f807bedb82462228e492b6cb9650e4` |

**Requisito 1 (initramfs) — no hizo falta re-enlazar**: `build-v8b.sh` ya puso `INITRAMFS_SOURCE` = cpio v8a (y comprueba su sha
`af355bb9` antes de compilar). Medido sobre el Image descomprimido: el `.cpio.gz` v8a aparece **byte a byte ×1**; el cpio viejo
`build/init/uke-k34-fw-k52b2-initramfs.cpio.gz` (ukeinit con `noload`) **×0**; el cpio embebido trae `V8-FSCK: rc=`, `bin/e2fsck`, las libs y
`if ! mount -t ext4 -o ro "/dev/$UBUNTU"` (montaje sin `noload`; el `ro,noload` solo como respaldo).

**Requisito 2 (.config)** — `diff build7/.config build8/.config` (`build8/config-diff-build7.txt`), exactamente:
`CONFIG_PSI=y`, `# CONFIG_PSI_DEFAULT_DISABLED is not set`, `CONFIG_LRU_GEN=y`, `# CONFIG_LRU_GEN_ENABLED is not set`,
`# CONFIG_LRU_GEN_STATS is not set`, `CONFIG_TRANSPARENT_HUGEPAGE_ALWAYS` y→n, `CONFIG_TRANSPARENT_HUGEPAGE_MADVISE=y`,
`CONFIG_INITRAMFS_SOURCE` = cpio v8a. **Dependencia automática** (olddefconfig): `CONFIG_LRU_GEN_WALKS_MMU=y`. Nada más
(`MODVERSIONS` sigue n). Release `7.2.9-senemos.1.4054.3-ouke8`, banner `#8 SMP PREEMPT 2026-10-23 13:00:00 UTC`, vermagic único
`7.2.9-senemos.1.4054.3-ouke8 SMP preempt mod_unload aarch64`; System.map con `psi_init psi_proc_init pressure_write lru_gen_init_lruvec`.

**Requisito 3 (cmdline)** — campo de cabecera de v8b == el de v8a **byte a byte** (335 B; acaba en ~1175 < 2048 con el prefijo ABL):
`rdinit=/ukeinit panic=10 console=tty0 fbcon=map:0 fbcon=font:TER16x32 consoleblank=0 console=ttyGS0,115200 clk_ignore_unused
pd_ignore_unused regulator_ignore_unused fw_devlink.strict=0 msm.separate_gpu_kms=1 systemd.unit=multi-user.target plymouth.enable=0
iomem=relaxed cpuidle.governor=teo audit=0 cpufreq.default_governor=schedutil` — 12 REQUIRED ×1, sin los 4 tokens muertos.

## 2. Scripts nuevos (texto)
- `build/gates/repack-senemos-v8b.py` (derivado de v8a): G0 (config = build7 + bloque A exacto, valores, sha del Image.gz, System.map
  PSI/MGLRU, vermagic ouke8 ≠ v7), G2 (cmdline == v8a byte a byte + REQUIRED/FORBIDDEN/longitud), G3 (banner, cpio v8a ×1 / viejo ×0,
  ukeinit sin noload, overlays UFS/USB/display embebidos ×1, marcadores del transform de uke-abl.c), G4–G8 (ensamblado, AVB0/AVBf,
  deltas confinados frente a s240, relectura, `unpack_bootimg`). Todo en verde.
- `build/gates/flash-senemos-v8b-gated.sh` (derivado del de v8a). Modos:
  `--check` (PC) · `--pre-modules` (**escribe** en la tablet) · `--verify-modules` (lectura) · `--pre` (lectura) · flash · `--post` ·
  `--undo-modules` · `--rollback v8a|v7`.
  - `--check`: 1 escritura `boot_a` / 0 `dtbo_a` (gate estático), shas (boot v8b + tamaño 100663296 + `.sha256`, v8a, v7, dtbo stock 24 MiB,
    s288), cabecera (cmdline == v8a, kernel == `dc267c59`, banner, vermagic, cpio v8a ×1 / viejo ×0), dtbo stock (entrada `e8f991e3`),
    **admisión del DT por el port del transform de uke-abl.c ×4 + control negativo s288**, y los módulos: extrae el tarball a `/var/tmp`
    (se borra), 1149 + 11 `.ko` todos vermagic ouke8, 26 propios == sha, `depmod -e -F build8/System.map` sobre árbol + propios + cámaras
    = **0 símbolos sin resolver**, alias `spi_geni_qcom`, `snd-q6apm`/`hci_uart` → `updates/`.
  - `--pre-modules` (tablet en v8a): exige que `/lib/modules/…-ouke8` y `/usr/lib/uke-camaras/ouke8` **no existan**; `scp` del tarball +
    sha file a `/root/v8b-staging/`; en la tablet: sha, mismo fs, ≥512 MiB libres, extracción a `/root/modnew-…` (nunca en `/`: el tar
    trae la entrada `lib/`), sha de los 26 propios, vermagic de **todos** (cuenta = nº de `.ko`), `depmod -b`, alias spi, `mv` a
    `/lib/modules/7.2.9-senemos.1.4054.3-ouke8/` y `/usr/lib/uke-camaras/ouke8/` (rename), `depmod 7.2.9-…-ouke8`, `sync`; después
    `--verify-modules`. **No toca** `/lib/modules/…-ouke5` ni los 11 `.ko` de `/usr/lib/uke-camaras/`.
  - `--verify-modules` (lectura): cuentas, vermagic (un `.ko` ilegible cuenta como fallo), `modules.*`, alias/`updates`/`extra`
    resuelven para ouke8, árbol ouke5 y 11 cámaras ouke5 intactos.
  - `--pre` (lectura; tablet en v8a): `uname` v8a #8 12:00, `boot_a` == v8a, rootfs `clean` sin «with errors» ni `FS Error count`,
    `has_journal` (aviso si falta), `/` sin `norecovery/noload`, >1 GiB libre, los 3 scripts **ya parcheados** (sha), módulos ouke8
    verificados; guarda la lista de módulos cargados (`/var/tmp/uke-v8b-pre-lsmod.txt` + `archivo/logs/`) y el marcador
    `/var/tmp/uke-v8b-pre-ok`; **imprime el procedimiento de apagado limpio**. El flash exige ese marcador con < 3 h (`FORCE_NOPRE=1`
    solo con orden del dueño).
  - flash: `--check` + marcador + gates fastboot (≥3700 mV, `slot-retry-count:b` ≥3, lector ACM único armado con
    `build/gates/uke-consola-lector.sh`) + `fetch dtbo_a` si se puede → **1 escritura `boot_a`** → `set_active a` → reboot → `--post`.
  - `--post` = G1–G11 de v8a (con `KREL`=ouke8) + **G12**: `uname -r` ouke8 y banner 13:00; `/proc/pressure/{cpu,memory,io}` legibles;
    `/sys/kernel/mm/lru_gen/enabled` existe y = `0x0000`; THP `[madvise]`; audio/BT/tapa/qcom_stats cargados **desde
    `/lib/modules/…-ouke8/{extra,updates}`**; 11 cámaras cargadas + `/dev/media0`; `spi_geni_qcom`; servicios uke-carga, uke-touch,
    uke-lapiz, uke-audio-amps, uke-camaras, uke-tapa activos; 0 «disagrees about version» / «Exec format error» / «Invalid module format»
    (dmesg + journal); ningún módulo cargado en v8a ausente en v8b; journal: `with ordered data mode`, `jbd2/sda32`, `has_journal`.
  - `--rollback v8a`: 1 escritura `boot_a` ← `bd26d496`. Directo con journal (v8a monta `ro` sin `noload` y reproduce); los módulos ouke5
    nunca se tocaron. `--rollback v7` exige `ROLLBACK_V7_LIMPIO=1` (v7 = `ro,noload`).
  - `--undo-modules`: mueve (no borra) los dos directorios ouke8 a `/root/v8b-modulos-retirados-<TS>/`; se niega si la tablet corre ouke8.
- `deploy/optimizacion/kernel/v8b-parches/aplicar.sh` (PC → SSH): `--status` / `--dry-run` (lectura; el diff viaja por
  base64, sin fichero temporal en la tablet) / `--apply` (exige los 3 originales por sha; backup `cp -a` a `/root/v8b-parches-backup-<TS>/`
  con `SHA256SUMS`; `patch -p1 -d /`; sha + `bash -n` + modo 755; si algo no cuadra **restaura solo**) / `--revert [DIR]`.
  `APLICAR_ROOT=<dir>` ejecuta el mismo cuerpo en local sobre copias (así se probó).
- `deploy/optimizacion/kernel/v8b-parches/test-scripts-release.sh`: prueba en el PC del diff con `uname -r` falso.
- Sin cambios: `scripts-release-ouke8.diff` (del 23-oct 03:26).

Shas de los 3 scripts (tablet hoy = originales): `uke-audio-up.sh` `d1feae70…` → `095b6df9c257602dc810c4255ddaefb5054a1470d17f91f03981edaf5aa5dd7e`;
`uke-audio-amps-up.sh` `bdc51859…` → `967f352797ab16f6e02d435b091d2b10b08d8fe475bbf56ad64990943e0b7d09`;
`uke-camaras-up.sh` `caa90995…` → `f5c71aeb22e0991fc8217a771fc5a5afd3b4edde78bf6405c919c98cac66af76`.

## 3. Qué se probó y qué no
| Prueba | Resultado |
|---|---|
| `repack-senemos-v8b.py` | G0–G8 en verde; reproducible (2 ejecuciones = `28ce7ec3…`) |
| `flash-senemos-v8b-gated.sh --check` | **GATES DE PC OK** (23-oct 18:33, 3 s) |
| `--verify-modules` y `--pre` contra la tablet real (solo lectura) | **abortan como deben**: «no existe /lib/modules/…-ouke8» y «scripts NO parcheados» (antes de eso, `--pre` dio en verde: v8a vivo, `boot_a` == v8a, fs `clean` + `has_journal`, sin norecovery, 85 GB libres). Marcador no creado |
| Instalación de `--pre-modules` simulada en el PC (mismo cuerpo, rutas a un root falso con `lib -> usr/lib`, sin chown) | instala 1149 + 11 `.ko`, vermagic 1160/1160, propios OK, a través del enlace `/lib`; verificación OK; **negativo**: un `.ko` de cámara corrupto → FALLA (antes de corregir la cuenta pasaba: arreglado) |
| `test-scripts-release.sh` sobre copias de la tablet (scp, solo lectura) | **15/15**: ouke5 parcheado == original (11 `insmod` de `/usr/lib/uke-camaras`); ouke8 → 11 `insmod` todos de `…/ouke8/`; ouke8 sin `ouke8/` → sale 0 sin `insmod`; ouke9 y `7.2.11-arch1-1` rechazados; audio: ouke5 igual, ouke8 pasa (original rechaza), otros rechazados; `bash -n` de los 6 |
| `aplicar.sh` en local (`APLICAR_ROOT`) | status → dry-run → apply → apply (idempotente: «YA PARCHEADO») → revert (vuelve a los sha originales); apply sobre un fichero alterado → aborta sin tocar. En la tablet: `--status` y `--dry-run` (lectura) → ORIGINAL ×3, `patch --dry-run` limpio |
| **NO probado** | el Image v8b arrancando (no hay emulación posible del ABL/uke-abl.c); los `.ko` propios ouke8 cargando de verdad (solo vermagic + símbolos con `depmod -e`); efecto de PSI/MGLRU en rendimiento/energía (sin medir); `--pre-modules`, `aplicar.sh --apply`, flash, `--post`, rollbacks (no ejecutados: escriben en la tablet) |

## 4. Pasos exactos (orquestador, con orden expresa del dueño)
1. Semáforo inter-proyecto (último del ledger hermano: #676, misma sesión) + turno de tablet. **Presupuesto**: hoy ya hubo 1 escritura
   (#676) ⇒ v8b sería la 2.ª (límite ≤2/día) y **un rollback el mismo día sería la 3.ª**: recomendación, flashear v8b mañana (o asumir
   que un fallo hoy se queda en v8b/ACM hasta mañana).
2. Pre-registrar #677 (borrador §5) en `~/proyectos/otro-proyecto/docs/FLASH-LEDGER.md`.
3. `bash build/gates/flash-senemos-v8b-gated.sh --check` → GATES DE PC OK.
4. `bash deploy/optimizacion/kernel/v8b-parches/aplicar.sh --dry-run` y `--apply` (inocuo con v8a; anotar el directorio de backup).
5. `bash build/gates/flash-senemos-v8b-gated.sh --pre-modules` (≈18 MB por USB + extracción; acaba con `--verify-modules` OK).
6. `bash build/gates/flash-senemos-v8b-gated.sh --pre` → «--pre EN VERDE».
7. `bash build/gates/uke-consola-lector.sh` (lector único) y `touch /tmp/uke-fastboot-watch.pause`; cargador de pared.
8. Apagado limpio: `ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@192.168.42.129 'sync; systemctl poweroff'`; esperar a que se apague;
   el dueño pone fastboot (Power + Vol−). Nada de `reboot -f`/sysrq/arranque directo a fastboot sin apagar (así se ensució el fs en #676).
9. `bash build/gates/flash-senemos-v8b-gated.sh` → gates fastboot → 1 escritura `boot_a` → `--post` automático; a los >90 s `qbootctl`
   `Successful: 1` del slot a. `rm -f /tmp/uke-fastboot-watch.pause`.
10. Si falla: apagado limpio, fastboot, `--rollback v8a` (y, si se quiere, `--undo-modules` desde v8a; `aplicar.sh --revert` no hace falta:
    los scripts parcheados funcionan igual con ouke5).

## 5. Borrador de fila de ledger (NO copiar sin orden del dueño)
**#677 · <fecha> · FLASH KERNEL "V8b" = V8a + PSI + MGLRU (dormido) + THP madvise, RELEASE NUEVA `-ouke8` (todos los .ko recompilados,
instalados antes del flash) (1 escritura): `fastboot flash boot_a` ← `omarchy-uke/build/bootimg/boot-uke-senemos-7.2.9-v8b.img` —
PRE-REGISTRO, SIN orden del dueño.**
- Base/rollback: v8a `bd26d49671c42acf114431b64a9e4b68531c1d336c525674fdebcebc5971bad4` (1 escritura, `--rollback v8a`, directo con journal);
  v7 `0f86cd77…50e4` solo desde apagado limpio.
- Artefactos: boot **`28ce7ec3a29f46c07ce225be0b6eef650dcf5fe392fccde2d63370d135e67db3`** (100663296 B; relectura hasheada a ese tamaño);
  Image.gz `dc267c59…ae99` (Image `b6724eeb…472e`, release `7.2.9-senemos.1.4054.3-ouke8`, `.config` `b23a61b0…`) = build7 + PSI/LRU_GEN/THP
  (+ `LRU_GEN_WALKS_MMU` automática); initramfs embebido = el de v8a `af355bb9…591` (×1; el viejo ×0); cmdline == v8a byte a byte;
  módulos `d05d3708…fb11` (1149 + 11 cámaras, vermagic ouke8, 26 propios por sha). Detalle: `omarchy-uke/docs/informes/kernel/KERNEL-V8B-LISTO-20261023.md`.
- Precondiciones (sin flash, misma sesión): `aplicar.sh --apply` (3 scripts aceptan ouke5 y ouke8; backup en `/root/v8b-parches-backup-<TS>`);
  `--pre-modules` + `--verify-modules` OK (`/lib/modules/…-ouke5` intacto); `--pre` en verde (v8a vivo, `clean`, `has_journal`); apagado limpio.
- Gates en fastboot: ≥3700 mV + cargador de pared; `getvar all` antes/después (b ≥3); escrituras del día ≤2 (contar #676 si es el mismo día);
  lector ACM único armado; vigía en pausa.
- Hipótesis: (H1) arranca igual que v8a (mismo DT, cpio, cmdline); (H2) `/proc/pressure/*` y `/sys/kernel/mm/lru_gen/enabled`=0x0000;
  (H3) todos los propios cargan desde `-ouke8` sin errores de versión (audio, BT, tapa, qcom_stats, 11 cámaras); (H4) journal cargado
  (`ordered data mode`) y `V8-FSCK rc=0`. Techo 3 ciclos.
- PASA: `--post` G1–G12 (salvo los FALLA conocidos de v8a: G8 rieles de cámara `enabled`, `wlan0` sin red conocida) y `uke-boot-ok` →
  `Successful: 1` del slot a.
- Rollback: `--rollback v8a` (los `.ko` ouke5 no se tocaron).

## 6. Riesgos
- **Módulos fuera del árbol** (el riesgo principal). Con `MODVERSIONS=n` el vermagic es la única defensa: un `.ko` ouke5 se rechaza
  («Exec format error»/«version magic»), así que **falla seguro**, pero el servicio que lo cargue queda sin función:
  - **cámaras por `insmod` de ruta** (`/usr/lib/uke-camaras/uke-camaras-up.sh`): sin el parche el script dice «kernel distinto, no se
    carga» (sale 0: el servicio queda «active» sin cámaras → G12 lo detecta por los módulos, no por el servicio). Con el parche carga de
    `ouke8/`; si alguien ejecuta a mano `insmod /root/uke-cam*/…ko` o `/usr/lib/uke-camaras/*.ko` (ouke5) bajo v8b → rechazo.
  - `/root/*.ko`, `/root/uke-cam`, `uke-cam23`, `uke-camaras-inst`, `uke-altavoces` y `/usr/local/share/uke/mods` son ouke5/palawan:
    no los carga ningún servicio senemos (medido), pero cualquier script de pruebas que los use fallará con ouke8.
  - `uke_audio_e8a` y las copias `extra/snd-q6apm-uke.ko`/`q6apm-lpass-dais-uke.ko` **no** se llevan a ouke8 (nadie las carga). Si
    `uke-audio-amps` cae a `e8b` (marcador `e9a-hang`) funciona: `e8b` sí va.
  - Las recetas de los propios son reproducibles (26/27 byte a byte con ouke5) y `depmod -e` no deja símbolos sueltos, pero **ningún
    propio ouke8 se ha cargado aún** en un kernel real: un cambio de layout (PSI en `task_struct`, MGLRU en `mm_struct`/`folio->flags`)
    está cubierto porque se recompiló todo contra build8; un `.ko` olvidado no puede cargar (vermagic).
- **Tarball y `/lib -> usr/lib`**: el tar trae la entrada `lib/`; extraerlo en `/` sin `--keep-directory-symlink` sustituiría el enlace
  (tablet inservible). `--pre-modules` solo extrae a `/root/modnew-…` y mueve con `mv`; no hacerlo a mano de otra forma.
- **Presupuesto de escrituras**: v8b hoy = 2.ª escritura; un rollback hoy sería la 3.ª (fuera de la regla ≤2/día).
- **Apagado previo**: con journal un corte sucio ya no es grave (replay en el `mount ro` del ukeinit), pero el rollback a **v7** sí lo
  sería (noload): por eso solo `--rollback v8a` va sin condiciones.
- **e2fsck en el arranque**: igual que v8a (rc 0 en 1 s con fs limpio); tras un corte con journal, `e2fsck -p` reproduce el journal.
- **THP**: hoy la tablet lee `[always]` pese a `uke-thp.conf`; con v8b el valor por defecto pasa a `madvise` (G12 lo mira). Si algún
  servicio dependiera de THP siempre (no conocido), notaría el cambio.
- **MGLRU dormido** (`0x0000`): no cambia nada hasta `echo y > /sys/kernel/mm/lru_gen/enabled` (A/B en caliente, otro paso).
- `bt/build.sh`: pruebas del arnés de despliegue en rojo con el PC cargado (ARTEFACTOS §4): no afectan a los `.ko` (sección 4 en verde).
- Los scripts parcheados del **repo** (`audio/boot/root/usr/local/sbin/*.sh`, `camaras/persist/uke-camaras-up.sh`) siguen sin parchear:
  aplicar el mismo diff en el commit del orquestador para que un redeploy no deshaga el cambio.

## 7. Ficheros nuevos/cambiados (texto, para el commit del orquestador)
`build/gates/{repack-senemos-v8b.py,flash-senemos-v8b-gated.sh}`, `docs/informes/kernel/KERNEL-V8B-LISTO-20261023.md`,
`build/bootimg/{boot-uke-senemos-7.2.9-v8b.img.sha256,repack-senemos-7.2.9-v8b-report.txt}`,
`deploy/optimizacion/kernel/v8b-parches/{aplicar.sh,test-scripts-release.sh}`. Binario (ignorado): `build/bootimg/boot-uke-senemos-7.2.9-v8b.img`.
