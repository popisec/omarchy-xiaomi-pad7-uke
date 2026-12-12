# Kernel «v8c» — LISTO PARA FLASHEAR (24-oct-2026, ~01:00)

Preparado en el PC por orden del dueño («prepáralo»). **Nada flasheado, nada de fastboot, tablet solo leída por SSH (RNDIS 192.168.42.129),
ledger real sin tocar, sin commit.** Binarios en carpetas ignoradas (`build/bootimg/*.img`, `kernel/pokes/`; `git check-ignore` comprobado).
Antecedentes: `KERNEL-V8-PROPUESTA-20261023.md` §5 («v8c: RCU lazy **o** `fw_devlink.sync_state=timeout`, uno por ciclo»),
`KERNEL-V8B-LISTO-20261023.md`, `deploy/optimizacion/kernel/cmdline-propuesta.txt` (grupo B), PENDIENTES-OPTIMIZACION §1.

## 0. Elección: **RCU lazy** (bloque C). `fw_devlink.sync_state=timeout` queda para una prueba **en caliente**, no para un flash

### 0.1 Lo medido en la tablet (24-oct 00:15, v8b `#8 … 13:00`, `boot_a` = `28ce7ec3…`, solo lectura, sin debugfs)
| Hecho | Evidencia |
|---|---|
| `rcu_nocbs=0-7` del prefijo ABL está **muerto** | dmesg `Unknown kernel command line parameters "kasan=off disable_dma32=on rcu_nocbs=0-7"`; `/proc/config.gz`: `# CONFIG_RCU_EXPERT is not set` (sin `RCU_NOCB_CPU`) |
| Todas las gracias son expeditas | dmesg `All grace periods are expedited (rcu_expedited)`; `/sys/kernel/rcu_expedited` = 1 (lo pone `rcupdate.rcu_expedited=1` del prefijo ABL) |
| Actividad (5 s, pantalla encendida, cargando, load 0,8) | softirq RCU **324/s**; IRQ 11 (timer) 2108/s; IPI1 (function call) 1197/s; IPI0 91/s; IRQ 218 (táctil) 123/s. Con `--pre` (00:55, 30 s, load 3,9 tras el reinicio): RCU 725/s, IPI1 1696/s, IRQ 2439/s |
| sync_state pendiente | **135** líneas `sync_state() pending due to …` a los **36,69 s** (al vencer `deferred_probe_timeout`), en **8 proveedores**: `qcom,rpmh-regulator` 50, `camcc-cliffs-uke` 37, `gcc-cliffs` 22, `qnoc-cliffs-usb` 16 (5 nodos icc), `disp_cc-sm8550` 6, `gpu_cc-cliffs` 2, `tcsr_cc-pineapple` 1, `genpd_provider cluster-pd` 1 |
| Quién bloquea | nodos *downstream* sin driver: `soc:regulator-ocp-notifier` (19), `cam-cpas`, `vidc`, `sde_rscc`, `dsi-display-primary`, `bt_wcn6750`, `remoteproc-cdsp`, `qcom,gmu`, `88e8000.ssphy`, csiphy0-4, gdsc de cámara/vídeo, `soc:cluster-device`…; `waiting_for_supplier=1` en 7 (msm_cdc_pinctrl@32, regulator-ocp-notifier, dsi-display-primary, ssphy, xiaomi_fingerprint, bt_wcn6750, cdsp); devlinks 887 (273 active, 269 available, 275 dormant, 70 not) |
| `*_ignore_unused` actúan | dmesg 0,94 s `clk: Not disabling unused clocks`, `PM: genpd: Not disabling unused power domains`; 31,73 s `regulator: Not disabling unused regulators` |

### 0.2 Por qué NO `fw_devlink.sync_state=timeout` como v8c (fuentes del árbol `senemos-ouke5/linux-7.2.9` == `optim-ouke6/linux-7.2.9`, `cmp` de los ficheros citados)
- Hoy el modo es `strict`: `drivers/base/core.c:1751-1754` (`#ifndef CONFIG_FW_DEVLINK_SYNC_STATE_TIMEOUT` ⇒ 0 = STRICT). Con `timeout`,
  `fw_devlink_dev_sync_state()` (core.c:1842-1867) **fuerza** `sync_state()` en los 8 proveedores de golpe cuando vence
  `deferred_probe_timeout` (dd.c:301-317; `CONFIG_DRIVER_DEFERRED_PROBE_TIMEOUT=10`, se reinicia con cada registro de driver, dd.c:320-331/361-364;
  hoy cae a los ~36,7 s). Doc: `kernel-parameters.txt:1820-1832`, `:1214`.
- Qué se soltaría (código de este árbol): `qcom-rpmh-regulator-uke.c:2122` y `gdsc-regulator-uke.c:337` → `regulator_proxy_consumer_sync_state`
  (= `regulator_proxy_consumer_unregister`, `qcom-proxy-consumer-uke.c:361-364`; `CONFIG_REGULATOR_PROXY_CONSUMER=y`, no LEGACY) ⇒ caen los
  votos «proxy» del arranque en cx/mx/mmcx/mxc/lcx, smpb1-3, ldob2/4/7/8…; `gcc-cliffs.c:3189-3197`, `gpucc-cliffs.c:658-666`,
  `uke-dispcc-votes.c:120-128`, `tcsrcc-uke.c:161-165` → `clk_sync_state()` (clk.c, «Xiaomi clock hold/sync»: suelta las referencias
  `CLK_HOLD_STATE` de los relojes encendidos por el bootloader) + `clk_vdd_proxy_unvote` (voto de tensión de arranque);
  `qnoc-cliffs-usb.c:708` → `icc_sync_state()` (interconnect/core.c:1218-1245: pone a 0 `init_avg/init_peak`, que sin `get_bw` valen
  **INT_MAX**, core.c:1081-1088, ⇒ hoy la NoC/DDR tiene un suelo de ancho de banda máximo; solo baja cuando **todos** los proveedores han
  sincronizado, `count < providers_count`); `genpd_provider_sync_state` (pmdomain/core.c:3709-3737) → `stay_on=false` + apagado ⇒ el
  `cluster-pd` podría colapsar el clúster de CPU **por primera vez** en este kernel.
- **Interacción con `clk_ignore_unused pd_ignore_unused regulator_ignore_unused`: ninguna protege.** Solo saltan el barrido genérico de
  «no usados» (clk.c:1601-1614, `__initdata`, late_initcall; pmdomain/core.c:1356-1387 `genpd_power_off_unused`; regulator/core.c:6850-6875
  `regulator_late_cleanup`). `sync_state()` es otro camino: suelta proxies, holds, suelos icc y `stay_on` aunque estén los tres.
- Riesgo por subsistema (estimado, sin medir): **pantalla** — el panel mainline sí tiene sus propios consumidores (overlay `display.dtbo`:
  `vddio-supply = L8B`, DSI `vdda = L4B`, PHY `vdds = L2B`, mdss `interconnects mdp0-mem/cpu-cfg`), pero dependen del voto MMCX y de los
  relojes de disp_cc que hoy sostiene el bootloader; **USB/RNDIS** (nuestra vía de SSH) — ldob4 alimenta `ssphy` (sin driver) y csiphy: no sé
  si también al PHY HS; **BT** — smpb1-3/ldob7 los retiene el nodo downstream `bt_wcn6750`, no sé si `uke_bt_*` los pide por su cuenta;
  **cámaras** (ldob2/ldob4 de csiphy), **GPU** (gmu, sin uso al arrancar), **CDSP** (sin uso); **cluster-pd** — colapso de clúster sin
  probar ⇒ un cuelgue exige reset físico (el watchdog no está arreglado, R-42). Fallo a los ~37 s, **antes** de `uke-boot-ok` (90 s) ⇒ gasta
  reintentos de slot.
- Ganancia: 0,1–0,4 W (estimación de PENDIENTES §1, **sin medir**; el suelo icc INT_MAX y los votos de tensión de arranque la hacen
  plausible). Mayor que la de RCU lazy, pero todo-o-nada y con el radio de daño de arriba.
- **Hay un camino mejor que el flash**: `/sys/devices/…/state_synced` es **escribible**: `echo 1` fuerza el `sync_state()` de **un** proveedor
  (dd.c:561-578; `Documentation/ABI/testing/sysfs-devices-state_synced`). Permite probar en caliente, uno a uno y midiendo (p. ej. primero
  `tcsr_cc`, luego `gpu_cc`, `camcc`, un nodo icc… y `cluster-pd`/rpmh-regulator al final), sin escribir particiones; se deshace reiniciando.
  Es una **escritura en la tablet**: queda como propuesta para el dueño (§7), no la he ejecutado.

### 0.3 Por qué SÍ RCU lazy
- Activa lo que el prefijo ABL ya pide (`rcu_nocbs=0-7`, `kernel-parameters.txt:5546-5552`): los callbacks RCU salen de softirq a kthreads
  `rcuop/N` (que EAS puede llevar a los A520) y, con `RCU_LAZY`, los `call_rcu()` no urgentes se **agrupan hasta 10 s**
  (`LAZY_FLUSH_JIFFIES (10 * HZ)`, `kernel/rcu/tree_nocb.h:251`) o hasta presión de memoria (shrinker `rcu-lazy`, tree_nocb.h:1317-1324).
  Ayuda del Kconfig: «*To save power, batch RCU callbacks…*» (`kernel/rcu/Kconfig:339-354`) y NOCB «*offload RCU callback invocation to
  energy-efficient CPUs in battery-powered asymmetric multiprocessors*» (`Kconfig:274-294`).
- **No cambia la ABI de módulos — demostrado**, no supuesto (§3): los 1134 `.ko` del árbol compilados contra build9 son **byte a byte iguales**
  a los instalados en la tablet (tarball v8b `d05d3708`), y los 26 propios también (uke_fs19xx: ver §3). Motivo en el fuente:
  `struct rcu_segcblist` solo cambia `long len` → `atomic_long_t len` (mismo tamaño, `include/linux/rcu_segcblist.h:398-409`);
  `call_rcu_hurry` pasa de inline a exportada (`include/linux/rcupdate.h:120-125`, ningún propio la usa). ⇒ **misma release `-ouke8`**,
  sin `--pre-modules`, sin tocar los scripts de release, y el rollback a v8b es una escritura sin nada que deshacer.
- Ganancia esperada: **pequeña** — 0,02–0,1 W en reposo (estimación de la propuesta v8 §1.2, sin medir aquí ni con fuente externa
  re-medida). Con pantalla a 120 Hz y táctil a ~120 IRQ/s la CPU casi nunca está ociosa >10 s, así que el lazy se notará sobre todo con
  pantalla apagada/reposo; con la tablet en uso, ≈0. Ojo: `rcu_expedited=1` (prefijo ABL) no lo toca el lazy (afecta a
  `synchronize_rcu()`, no a `call_rcu()`): las IPI1 (1200–1700/s) no tienen por qué bajar.
- Riesgo: medio-bajo. Cambia solo el subsistema RCU (configuración estándar del árbol, sin parches propios); fallo temprano posible pero
  improbable; `TASKS_TRACE_RCU_NO_MB` (que `RCU_EXPERT` haría visible con valor y) se deja en n a mano para no cambiar el inline
  `rcu_read_lock_tasks_trace()` (`include/linux/rcupdate_trace.h:60-128`). Los `call_rcu()` de módulos externos pasan a ser lazy (liberan
  memoria hasta 10 s más tarde; `rcu_barrier()` los vacía): grep en `deploy` = ningún propio usa `call_rcu/srcu/synchronize_rcu`.

## 1. Qué cambia
- `.config` build9 = build8 (`b23a61b0`) + `RCU_EXPERT=y RCU_NOCB_CPU=y RCU_LAZY=y` + los que RCU_EXPERT hace visibles con su defecto:
  `RCU_FANOUT=64 RCU_FANOUT_LEAF=16`, n: `RCU_LAZY_DEFAULT_OFF RCU_NOCB_CPU_DEFAULT_ALL RCU_BOOST RCU_DOUBLE_CHECK_CB_TIME
  TASKS_TRACE_RCU_NO_MB FORCE_TASKS_RCU FORCE_TASKS_RUDE_RCU FORCE_TASKS_TRACE_RCU FORCE_NEED_SRCU_NMI_SAFE RCU_CPU_STALL_NOTIFIER
  RCU_DYNTICKS_TORTURE` (`build9/config-diff-build8.txt`). Nada más; `MODVERSIONS` n, HZ 250, PSI/MGLRU/THP de v8b intactos.
- Mismo initramfs embebido (cpio v8a `af355bb9`, ×1; el viejo ×0), **misma cmdline** que v8b == v8a byte a byte (335 B), mismo DT/overlays.
- Banner `#9 SMP PREEMPT 2026-10-24 12:00:00 UTC` (v8b: `#8 … 2026-10-23 13:00:00`); `uname -r` igual (`7.2.9-senemos.1.4054.3-ouke8`).

## 2. Artefactos
| Artefacto | Ruta | Tamaño | sha256 |
|---|---|---|---|
| **boot v8c** | `build/bootimg/boot-uke-senemos-7.2.9-v8c.img` (+ `.sha256`, `repack-senemos-7.2.9-v8c-report.txt`) | **100663296 B** | **`75842b16800a9ca2e77a424c0b404a5fadaae9f76c187730a58c40806e1d1e6b`** (repack reejecutado 2 veces más: mismo sha) |
| Image.gz | `kernel/pokes/optim-ouke6/build9/arch/arm64/boot/Image.gz` | 17699241 B | `8b0ac821ed2ef469e411ad60ecaad5558ade035066992fdfea60f3ca18c3ab11` |
| Image | `…/build9/arch/arm64/boot/Image` | 52275712 B (`image_size` 55050240 < 64 MiB) | `4539c7d67f918ebea8f3dac9b7067a5706f80a34042f3cda71bba8219b5760b7` |
| .config | `…/build9/.config` | | `54f6731fa5b206e6834ad53be138c4a00c21fd75f41d6575971613c9c174f896` |
| prueba de ABI | `…/build9/ABI-v8c.txt` | | `RESULTADO ABI: IDENTICA` |
| módulos | **los de v8b, ya instalados** (tarball `d05d3708…fb11`) | | sin cambios |
| rollback v8b | `build/bootimg/boot-uke-senemos-7.2.9-v8b.img` | 100663296 B | `28ce7ec3a29f46c07ce225be0b6eef650dcf5fe392fccde2d63370d135e67db3` |
| rollback v8a | `build/bootimg/boot-uke-senemos-7.2.9-v8a.img` | | `bd26d49671c42acf114431b64a9e4b68531c1d336c525674fdebcebc5971bad4` |

## 3. Scripts nuevos (texto) y qué se probó
- `build/gates/build-v8c.sh` (desprendido, 00:21→00:37, 16 min): gate de `.config` (solo símbolos RCU; `=y` nuevos exactamente los 3;
  sha de build8). La 1.ª pasada **abortó en el gate** por `TASKS_TRACE_RCU_NO_MB=y` (visible con RCU_EXPERT) ⇒ se fijó a n.
- `build/gates/build-v8c-propios.sh` (copia de `build-v8b-propios.sh`, modo `v8c` contra build9; recetas sin tocar): 27 `.ko`, vermagic
  ouke8 (la familia `bt` da «FALLO rc=1» igual que en v8b: son las pruebas del arnés, los `.ko` salen; ARTEFACTOS v8 §4).
- `build/gates/compare-abi-v8c.sh` + `compare-abi-v8c-fs19xx.sh` → `build9/ABI-v8c.txt`:
  **árbol 1134/1134 byte a byte iguales** al tarball instalado; **propios 26/27 iguales**; el 27.º, `uke_fs19xx.ko`, difiere porque su
  **fuente** cambió después del tarball (commit `8f5a796`, 23-oct 14:40, parámetro `uke_fs_rx_dup`): el fuente de `cc03982` compilado contra
  build9 da **exactamente** el sha del tarball (`4c4c9450…`) y el fuente actual da el mismo `.ko` con build8 y con build9 (`e169000d…`).
- `build/gates/repack-senemos-v8c.py` (de v8b): G0 (config = build8 + bloque C exacto; System.map con `__ksymtab_call_rcu_hurry`,
  `rcu_nocb_cpu_offload`, `rcu_nocb_{gp,cb}_kthread`, `lazy_rcu_shrink_count`, ausentes en build8; vermagic == v8b; exige `ABI-v8c.txt`
  IDENTICA), G2 (cmdline == v8b byte a byte), G3 (banner #9, cpio v8a ×1), G4–G8. Todo en verde.
- `build/gates/flash-senemos-v8c-gated.sh` (de v8b). Modos: `--check` · `--verify-modules` · `--pre` · flash · `--post` · `--rollback v8b|v8a|v7`.
  `--pre-modules`/`--undo-modules` se niegan (no hay módulos que instalar).
  - `--check`: 1 escritura `boot_a` / 0 `dtbo_a` (gate estático); shas (v8c ≠ v8b, rollbacks, dtbo stock 24 MiB, s288); cabecera: cmdline ==
    v8b == v8a, kernel == `8b0ac821`, **fuera de kernel/cmdline v8c == v8b byte a byte**, banner #9, vermagic, cpio; admisión del DT ×4 +
    control negativo s288; `ABI-v8c.txt` IDENTICA; tarball de módulos + `depmod -e -F build9/System.map` = 0 símbolos sin resolver.
  - `--pre` (lectura): v8b vivo (`#8 … 13:00`), `boot_a` == v8b, rootfs clean + has_journal, scripts de release parcheados, módulos ouke8
    verificados, **los 26 propios de la tablet == los probados** (fs19xx: `4c4c9450` o `e169000d`), lsmod, **línea base de 30 s**
    (softirq RCU/s, IPI0/IPI1/s, IRQ/s, batería) en `/var/tmp/uke-v8c-pre-base.txt`; marcador `/var/tmp/uke-v8c-pre-ok` (el flash lo exige < 3 h).
  - flash: `--check` + marcador + gates fastboot (≥3700 mV, `slot-retry-count:b` ≥3, lector ACM único) + `fetch dtbo_a` si se puede →
    **1 escritura `boot_a`** → `set_active a` → reboot → `--post`.
  - `--post` = G1–G12 de v8b (banner #9; módulos de v8b todos presentes) + **G13**: `/proc/config.gz` NOCB+LAZY; dmesg
    `Offload RCU callbacks from CPUs: 0-7.` (tree_nocb.h:1336); ya **sin** `Unknown … rcu_nocbs`; 8 `rcuop/N` + ≥1 `rcuog/N`
    (tree_nocb.h:1390/1403); `/sys/module/rcutree/parameters/enable_rcu_lazy` = Y (tree.c:3188-3189); sin RCU stalls; y la **misma medida
    de 30 s** que `--pre`, impresa junto a la línea base (informativa).
  - `--rollback v8b`: 1 escritura `boot_a` ← `28ce7ec3` (misma release, mismos módulos: nada más que hacer).

| Prueba | Resultado |
|---|---|
| `flash-senemos-v8c-gated.sh --check` | **GATES DE PC OK** (24-oct ~00:52, 3 s) |
| `--pre` contra la tablet real (lectura, 00:55) | **EN VERDE** (todo lo de arriba; 26 propios == probados). Marcador **borrado** a mano después (no hay orden de flash) |
| lógica «propios probados» de `--pre` en local (root falso = tarball) | tarball → OK; con fs19xx `e169000d` → OK; `.ko` alterado → RECHAZO; `.ko` ausente → RECHAZO |
| `--pre-modules` | se niega (rc 2), como debe |
| **NO probado** | el Image v8c arrancando (sin emulación del ABL); efecto real en energía; flash, `--post`, rollback (escriben en la tablet) |

## 4. Pasos exactos (orquestador, con orden expresa del dueño)
1. Semáforo inter-proyecto (último del ledger hermano: #677) + turno de tablet. Presupuesto: 1 escritura (+1 si hay rollback) ≤ 2/día.
2. Pre-registrar #678 (borrador §5) en `~/proyectos/otro-proyecto/docs/FLASH-LEDGER.md`.
3. **Línea base de energía en v8b** (§6, con el dueño desenchufando) — antes del flash, mismo día.
4. `bash build/gates/flash-senemos-v8c-gated.sh --check` → GATES DE PC OK.
5. `bash build/gates/flash-senemos-v8c-gated.sh --pre` → «--pre EN VERDE» (guarda la línea base de 30 s).
6. `bash build/gates/uke-consola-lector.sh` (lector único) y `touch /tmp/uke-fastboot-watch.pause`; cargador de pared.
7. Apagado limpio: `ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@192.168.42.129 'sync; systemctl poweroff'`; esperar; el dueño:
   Power + Vol− hasta fastboot.
8. `bash build/gates/flash-senemos-v8c-gated.sh` → gates → 1 escritura `boot_a` → `--post`; a los >90 s `qbootctl` `Successful: 1` del slot a.
   `rm -f /tmp/uke-fastboot-watch.pause`.
9. Si falla: apagado limpio, fastboot, `bash build/gates/flash-senemos-v8c-gated.sh --rollback v8b`.
10. Medida de energía en v8c (§6) en las mismas condiciones que el paso 3.

## 5. Borrador de fila de ledger (NO copiar sin orden del dueño)
**#678 · <fecha> · FLASH KERNEL "V8c" = V8b + RCU_NOCB_CPU + RCU_LAZY (bloque C; activa el `rcu_nocbs=0-7` del ABL), MISMA release `-ouke8`
(ABI de módulos idéntica, probada byte a byte) (1 escritura): `fastboot flash boot_a` ← `omarchy-uke/build/bootimg/boot-uke-senemos-7.2.9-v8c.img`
— PRE-REGISTRO, SIN orden del dueño.**
- Base/rollback: v8b `28ce7ec3a29f46c07ce225be0b6eef650dcf5fe392fccde2d63370d135e67db3` (#677 PASA; 1 escritura, `--rollback v8b`, directo);
  v8a `bd26d496…bad4`.
- Artefactos: boot **`75842b16800a9ca2e77a424c0b404a5fadaae9f76c187730a58c40806e1d1e6b`** (100663296 B; relectura hasheada a ese tamaño);
  Image.gz `8b0ac821…ab11` (Image `4539c7d6…60b7`, `.config` `54f6731f…f896` = build8 + RCU_EXPERT/NOCB_CPU/LAZY), banner `#9 2026-10-24 12:00`;
  initramfs v8a `af355bb9` ×1; cmdline == v8b byte a byte; módulos: los de v8b (`d05d3708`), `build9/ABI-v8c.txt` = IDENTICA (1134/1134 árbol,
  26 propios byte a byte + fs19xx explicado por fuente). Detalle: `omarchy-uke/docs/informes/kernel/KERNEL-V8C-LISTO-20261024.md`.
- Precondiciones: `--pre` en verde (v8b vivo, clean, has_journal, propios probados, línea base); línea base de energía desenchufada (§6);
  apagado limpio.
- Gates en fastboot: ≥3700 mV + cargador de pared; `getvar all` antes/después (b ≥3); escrituras del día ≤2; lector ACM único; vigía en pausa.
- Hipótesis: (H1) arranca igual que v8b (mismo DT, cpio, cmdline, módulos); (H2) dmesg `Offload RCU callbacks from CPUs: 0-7.` y 8 `rcuop/N`;
  (H3) `enable_rcu_lazy=Y`, sin RCU stalls; (H4) consumo en reposo ≤ v8b (−0,02…−0,1 W esperado, puede ser ≈0 con pantalla encendida).
  Techo 3 ciclos.
- PASA: `--post` G1–G13 (salvo los FALLA conocidos: G8 rieles de cámara `enabled`, `wlan0` sin red conocida) y `uke-boot-ok` → `Successful: 1`.
  La energía (H4) **no** decide PASA/FALLA del arranque: decide si v8c se queda (si consume más, volver a v8b).
- Rollback: `--rollback v8b`.

## 6. Plan de medida del efecto en energía
- **Con cable (lo que se puede hacer solo por SSH)**: no mide consumo (la batería carga o está llena; `current_now` es el neto del cargador).
  Sí mide la **causa**: `--pre`/`--post` comparan softirq RCU/s, IPI0/IPI1/s e IRQ/s en 30 s; repetir 3 veces en cada kernel con la
  misma situación (pantalla encendida sin tocar, mismo perfil `uke-perfil`, mismo brillo, sin Firefox) y anotar load. Esperado en v8c:
  softirq RCU mucho menor (los callbacks van a `rcuop/N`), wakeups de `rcuop`/`rcuog` en su lugar; IPI1 sin cambio (expedited).
- **Sin cable (la medida de verdad; necesita al dueño desenchufando)**: `uke-perfil medir 90` (README de `deploy/bateria`) o
  `deploy/bateria/carga-rapida/medir-linux-descarga.sh`, y el CSV de `uke-bateria-log` (columna `w`, una fila/min en
  `/var/log/uke-bateria/`; resumen con `uke-bateria-informe`). Protocolo A/B, mismo día, misma batería (60–90 %), misma temperatura:
  1. v8b: 30 min pantalla encendida en reposo (perfil Equilibrado, brillo fijo, 120 Hz) + 30 min pantalla apagada (hypridle/DPMS, sin suspender).
  2. flash v8c (§4) y repetir exactamente igual.
  3. Comparar W medios por tramo (`uke-bateria-informe --csv …`); diferencia < ±0,03 W = ruido (4 muestras por lectura, `current_now` ruidoso).
- No hay A/B en caliente: `rcutree.enable_rcu_lazy` es 0444 (tree.c:3189) y el offload no se quita por sysfs; la alternativa es un boot.img
  v8c con `rcutree.enable_rcu_lazy=0` en la cmdline (otro flash: solo si el resultado es dudoso).

## 7. Riesgos
- **Arranque** (bajo): RCU es núcleo; un fallo sería temprano (sin SSH). Diagnóstico por ACM: `rcu:`/`Offload RCU`/`stall`. Rollback v8b directo.
- **Latencia/memoria** (bajo): callbacks lazy liberan memoria hasta 10 s más tarde; con presión el shrinker `rcu-lazy` los vacía; earlyoom
  y zram siguen igual. Contexto: NOCB sube el coste de `call_rcu()` y los cambios de contexto (Kconfig:283-286) ⇒ con carga alta (Steam,
  compilación) podría costar algo de CPU: vigilar `top_cpu` del log de batería.
- **`rcu_expedited=1`** (prefijo ABL) sigue: limita la ganancia (las gracias de `synchronize_rcu` siguen siendo IPI a todas las CPU).
  Siguiente ciclo posible (uno por ciclo): `rcupdate.rcu_normal_after_boot=1` en la cmdline (kernel-parameters.txt, propuesta v8 §2).
- **Módulos**: ninguno cambia; `--pre` se niega si en la tablet hay un propio distinto de los probados (p. ej. un fs19xx recompilado después).
- **fw_devlink.sync_state** (NO incluido): propuesta para otro día, **en caliente y con orden del dueño**: `echo 1 > /sys/devices/…/state_synced`
  de un proveedor cada vez (empezar por `tcsr_cc`/`gpu_cc`, nunca `cluster-pd` ni `rpmh-regulator` sin cargador, lector ACM y plan de reset),
  midiendo `uke-bateria-lectura` antes/después. Si algo se apaga: reiniciar (no hay escritura de particiones).
- Observación de la sesión: la tablet **se suspendió** a las 00:21:28 (journal: `Unit now frozen-by-parent`, `Suspending console(s)`),
  despertó a las 00:31:11, a las 00:31:47 hubo un fallo de GPU (`hangcheck recover`, tarea `Renderer (/usr/lib/firefox/firefox)`) y se
  reinició sola (~00:32:12, `last -x`: «crash»; arranque 00:32:47, `bootinfo.pureason=0x80100`, sigue en slot _a `Successful: 1`). No lo causó
  este trabajo (lectura a las 00:15, sin acceso entre 00:16 y 00:51; hubo sesiones SSH de otro cliente a las 00:31-00:32). Queda para el dueño.

## 8. Ficheros nuevos (texto, para el commit del orquestador)
`build/gates/{build-v8c.sh,build-v8c-propios.sh,compare-abi-v8c.sh,compare-abi-v8c-fs19xx.sh,repack-senemos-v8c.py,flash-senemos-v8c-gated.sh}`,
`docs/informes/kernel/KERNEL-V8C-LISTO-20261024.md`, `build/bootimg/{boot-uke-senemos-7.2.9-v8c.img.sha256,repack-senemos-7.2.9-v8c-report.txt}`,
(`archivo/logs/v8c-pre-{lsmod,base}-*.txt` de la prueba de `--pre`: carpeta ignorada). Binario (ignorado): `build/bootimg/boot-uke-senemos-7.2.9-v8c.img`;
build9 y v8c-propios en `kernel/pokes/` (ignorado).
