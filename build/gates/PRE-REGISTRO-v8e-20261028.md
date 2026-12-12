# PRE-REGISTRO — kernel «v8e» (deteccion de cuelgues + 0002 gunyah_wdt) — 28-oct-2026

**Estado: PREPARADO, NO FLASHEADO.** Prohibido apagar/reiniciar la tablet hasta que el dueño lo diga. Esta nota pre-registra shas y criterios; la fila del
ledger hermano (`~/proyectos/otro-proyecto/docs/FLASH-LEDGER.md`) la escribe quien flashee, ANTES de la escritura.

## 1. Qué cambia (v8d → v8e)
Base: v8d (`boot_a` `8e31ef81…7f03`, release `-ouke9`, #679) + dtbo_a **ciclo A** (`1ac9c65f…e9d6`, 603417 B, #680 PASA). v8e NO toca dtbo_a ni el slot b.

1. `.config` (build11 = build10 + `scripts/config` + `olddefconfig`; diff EXACTO en `build/gates/v8e-config-diff-esperado.txt`, 26 líneas, revisado a mano):
   `SOFTLOCKUP_DETECTOR=y` + `BOOTPARAM_SOFTLOCKUP_PANIC=1`; `HARDLOCKUP_DETECTOR=y` variante **BUDDY** (arm64 sin pseudo-NMI no tiene PERF; `HAVE_HARDLOCKUP_DETECTOR_PERF` no está) +
   `BOOTPARAM_HARDLOCKUP_PANIC=y`; `DETECT_HUNG_TASK=y` timeout 120 s, `BOOTPARAM_HUNG_TASK_PANIC=0`; `WQ_WATCHDOG=y` (`BOOTPARAM_WQ_STALL_PANIC=0`).
   Arrastres de olddefconfig (derivados, sin decisión nuestra): `LOCKUP_DETECTOR`, `SOFTLOCKUP_DETECTOR_INTR_STORM` (default y con NR_CPUS<=128), `GENERIC_IRQ_STAT_SNAPSHOT`,
   `HARDLOCKUP_DETECTOR_COUNTS_HRTIMER`, `DETECT_HUNG_TASK_BLOCKER` (default y). Sin cambios de toolchain (clang 23.1.4 como v8d).
2. Parche `deploy/optimizacion/kernel/v8e-parches/0002-gunyah-wdt-resume.patch` (árbol `linux-7.2.9-v8e` = v8d + 0002; gate en `build-v8e.sh`: diff == parche, solo `gunyah_wdt.c` sin inodo compartido):
   en `gunyah_wdt_start()` un DISABLE inicial fallido (ya parado por `gunyah_wdt_suspend()`) ya no devuelve error: `dev_dbg` y sigue con SET_TIME + ENABLE.
3. Cmdline **idéntica** a v8d byte a byte (ya lleva `panic=10`); initramfs v8a `af355bb9…` idéntico.
4. **ABI: release nueva `7.2.9-senemos.1.4054.3-ouke10`** (banner `#11 SMP PREEMPT_DYNAMIC 2026-10-28 12:00:00 UTC`). Motivo: `DETECT_HUNG_TASK` añade campos a `task_struct`
   (`last_switch_count`, `last_switch_time`, `blocker`), y `MODVERSIONS` está apagado, así que un .ko ouke9 cargaría sin protesta con offsets equivocados. Todos los .ko recompilados.
   Consecuencia: los 3 scripts de release de la tablet (`uke-audio-up.sh`, `uke-audio-amps-up.sh`, `uke-camaras-up.sh`) filtran por `ouke[4589]` y **no aceptan ouke10**; hay que
   aplicar `v8e-parches/aplicar.sh --apply` antes (test en PC: `test-scripts-release.sh`, 20 PASA / 0 FALLA contra copias de los scripts vivos).

## 2. Artefactos (todos en carpetas ignoradas salvo scripts/texto)
| Artefacto | Ruta | Tamaño B | sha256 |
|---|---|---|---|
| **boot v8e (a flashear en `boot_a`)** | `build/bootimg/boot-uke-senemos-7.2.9-v8e.img` | 100663296 | `61b2362b69256bcb2f018b33b39100f6ff51c8d9003f7adbe92b30fc7a617239` |
| Image.gz build11 | `kernel/pokes/optim-ouke6/build11/arch/arm64/boot/Image.gz` | 17624535 | `bde9052f85c32f974bb37cc47c2deaf6d14a0cf2f7212f759c65d3b36f35b713` |
| Image build11 | idem `Image` | — | `88b112a1acaf7ea402fb1726b8db37a3a2e96ef9a93b122037306c285611771b` |
| .config build11 | `…/build11/.config` | — | `a3d2a9c55e3373afa6db167d062d4605a41549522d4bbec886bfa3fb1446cb25` |
| modulos ouke10 (+26 propios) | `kernel/pokes/optim-ouke6/v8e-propios/modules-7.2.9-senemos.1.4054.3-ouke10-con-propios.tar.zst` | 13893654 | `2f842394d2b6e4b99f72cc68a25f31e4a52a1984060205cbab10ff1204c12e13` |
| sha de los 26 propios | `…/v8e-propios/propios-ouke10.sha256` | 3148 | `fc00df8f039134b28597d135ebc15c97d428356177897ed16d5aa97af0e4c477` |
| parche 0002 | `deploy/optimizacion/kernel/v8e-parches/0002-gunyah-wdt-resume.patch` | — | `bb385aa93bdbaeb5a218917a535f80e4ac03e5f1aeae32ece68d8b0534071e84` |
| scripts-release-ouke10.diff | `deploy/optimizacion/kernel/v8e-parches/` | — | `c953e0248ee48a337a1a2003e21e5cfaddd5329f7f3b21a574eecaca2efc1218` |

Relectura tras flashear: `head -c 100663296 /dev/disk/by-partlabel/boot_a | sha256sum` == `61b2362b…7239` (tamaño EXACTO de la imagen, patrón #241).
Pipeline (todo en `build/gates/`): `build-v8e.sh` (desprendido, log `kernel/pokes/optim-ouke6/build11.log`, "FIN OK" 17:44) → `repack-senemos-v8e.py` (gates G0–G8 verdes;
**base = boot v8d**, porque `~/trabajo/…/boot-s240-mem2g.img` ya no existe; G6 prueba que solo cambian kernel_size/cmdline/kernel) → `build-v8e-propios.sh ouke10`
(15 de 15 familias, el `bt/build.sh` da «2 FALLO(S)» en su autochequeo igual que en v8d y sus .ko salen bien) → `mk-modules-v8e.sh` → `flash-senemos-v8e-gated.sh --check` (OK).

## 3. Orden de flasheo (NO ejecutar sin orden del dueño)
0. `bash deploy/optimizacion/kernel/v8e-parches/aplicar.sh --apply` (escribe en la tablet; inocuo con v8d).
1. `bash build/gates/flash-senemos-v8e-gated.sh --pre-modules` (instala `/lib/modules/…-ouke10` y `/usr/lib/uke-camaras/ouke10`; no toca ouke9/ouke8) y `--pre` (solo lectura; exige boot_a == v8d y dtbo_a == ciclo A).
2. Lector ACM único armado, vigía en pausa; `sync; systemctl poweroff`; el dueño: Power+Vol-.
3. `bash build/gates/flash-senemos-v8e-gated.sh`: **1 escritura (`boot_a`)**, `set_active a`, `reboot`, `--post`. `dtbo_a` (ciclo A) no se escribe (el script lo comprueba con `fastboot fetch` si existe).

## 4. Gates de presupuesto (docs/proyecto/AGENTS.md)
Batería `fastboot getvar battery-voltage` ≥ **3700 mV** (último valor medido 3879 mV, 28-oct) y cargador de pared; registrar mV inicial/final.
`fastboot getvar all`: registrar los 4 `slot-retry-count` antes y después (último: a:6 b:7); ≤ 2 escrituras/día (hoy ya hubo #680, `dtbo_a`; v8e sería la 2ª: no más ese día);
si `slot-retry-count:b` < 3, solo lectura. Consola ACM armada (un solo lector) y vigía apuntando al par vigente (`boot_a` v8e + dtbo ciclo A) con la pausa mientras se flashea.
Sin recuperación automática: el watchdog del `s229` no consta arreglado; un cuelgue exige reset físico. Semáforo con `ubuntu-permanente` y turno `sistema` (`uke-turno`); `uke-termico` parado si
se vuelve a tocar el dtbo (no es el caso aquí).

## 5. Rollback
`bash build/gates/flash-senemos-v8e-gated.sh --rollback v8d` (1 escritura: `boot_a` ← `boot-uke-senemos-7.2.9-v8d.img`, `8e31ef81…7f03`, 100663296 B; arranca con los .ko ouke9, que siguen instalados; los ouke10
quedan inertes o `--undo-modules`). Requiere fastboot a mano (Power+Vol-). También `--rollback v8c|v8b` (releases ouke8). Los scripts parcheados aceptan ouke5/8/9/10, así que v8d sigue funcionando tras `aplicar.sh`.
Revertir los scripts (innecesario): `aplicar.sh --revert`.

## 6. Evidencia esperada tras arrancar (SSH, solo lectura)
- `uname -r` = `7.2.9-senemos.1.4054.3-ouke10`; `uname -v` = `#11 SMP PREEMPT_DYNAMIC 2026-10-28 12:00:00 UTC`; cmdline igual que v8d.
- `/proc/sys/kernel/softlockup_panic` = **1**; `hardlockup_panic` = **1**; `hung_task_timeout_secs` = **120**; `hung_task_panic` = **0**; `watchdog` = 1 (en v8d el fichero no existía);
  `soft_watchdog` = 1; `nmi_watchdog` = 1; `watchdog_thresh` = 10; `watchdog_cpumask` = 0-7; `/sys/module/workqueue/parameters/watchdog_thresh` = 30; `panic` = 10; `panic_on_rcu_stall` = 1.
- `zcat /proc/config.gz`: los símbolos de §1. dmesg: **ausente** «Hard watchdog permanently disabled» (si sale, el buddy no arrancó: v8e no cumple su objetivo) y ausentes `BUG: soft lockup`, `Watchdog detected hard LOCKUP`, `blocked for more than`.
- gunyah: `/dev/watchdog0` (driver gunyah) vivo; systemd (`RuntimeWatchdogSec=30s`) lo alimenta.
- **Tras un suspend/resume REAL** (suspensión por botón, ≥ 1 ciclo): en dmesg **no** aparece `gunyah_wdt_start: Failed to stop gunyah wdt -22` (ahora es dev_dbg, invisible sin dynamic_debug) y `journalctl -k` sin errores nuevos de gunyah.
  **Prueba de mordida tras el suspend**: parar la alimentación del watchdog (parar el pet de systemd de forma controlada, p. ej. `deploy/watchdog/`) durante 32 s ⇒ mordida y reinicio en ~45 s sin bucle,
  `pureason` 0x80100 (como la prueba sin suspend de hoy). Sin suspender, repetirla también. Si tras suspender NO muerde, el parche 0002 no resuelve el caso: anotar como hipótesis refutada.
- pstore (ramoops del ciclo A, 256 KiB): tras cualquier panic provocado por los detectores debe aparecer `dmesg-ramoops-*` en `/sys/fs/pstore` tras el reinicio.
- G1–G14 del script como v8d (`--post`), más G15 nuevo (sysctl, config, ausencia de «permanently disabled», gunyah, pstore).

## 7. Criterios de abortar / revertir
1. Sin SSH a los 120 s del reinicio, `uke-boot-ok` no marca el slot a los 90 s, o cae a slot B ⇒ rollback inmediato a v8d; no insistir (techo de 3 ciclos por hipótesis).
2. **Panic espurio**: reinicio con `softlockup`/`Hard LOCKUP` en pstore sin cuelgue real (p. ej. durante suspend/resume, carga alta, `fsck`, volcados por ttyGS0) ⇒ revertir a v8d o bajar el umbral
   (`kernel.watchdog_thresh=20`, sysctl, runtime; no requiere flash) antes de decidir. Más de 1 panic espurio en 24 h ⇒ revertir.
3. Cualquier `disagrees about version`/`Invalid module format` o módulo propio ausente respecto a v8d (G12) ⇒ no es fallo de arranque: mirar el módulo; si es el `task_struct`, revertir.
4. Consumo: los detectores arman un hrtimer por CPU cada ~4 s que despierta CPUs inactivas (v8d ya no tiene reposo profundo largo, registro 28-oct). Si la batería en reposo empeora de forma medible
   frente a v8d con la misma carga, anotarlo; reversible con `echo 0 > /proc/sys/kernel/watchdog` (runtime, sin flash).
5. `hung_task` solo avisa (sin panic): no revertir por avisos de UFS/IO salvo que vengan con congelación real.

## 8. Riesgos abiertos
- **No cubre cuelgues que paren también los temporizadores/interrupciones de TODAS las CPUs** (p. ej. bloqueo del hypervisor/SMMU/PSCI): ni softlockup ni buddy dispararán; ahí solo ayuda el watchdog gunyah (de ahí el 0002 y la prueba de mordida tras suspend).
- Buddy sin NMI: una CPU con IRQs apagadas es detectada por la vecina vía hrtimer, pero si la vecina también cuelga a la vez no hay detección.
- Primer boot con release nueva: 1160 .ko recompilados; el `uke_audio_e8a.ko` no se instala (igual que v8d). El checker del `bt/build.sh` da «2 FALLO(S)» preexistente.
- `DETECT_HUNG_TASK_BLOCKER`/`INTR_STORM` añaden código de diagnóstico (sobrecoste despreciable); `DEFAULT_HUNG_TASK_TIMEOUT` 120 s.
- El texto del script «control negativo … dtbo_a <- stock» es heredado: ya no se flashea `dtbo_a`; el control solo demuestra que el checker discrimina con s288.
- `post` lee `/sys/kernel/debug/sched/preempt` y monta debugfs (heredado de v8d): leerlo en la tablet es decisión de quien ejecute `--post`.
