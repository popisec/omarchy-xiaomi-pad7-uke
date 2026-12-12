# Kernel v8d listo para flashear (27-oct-2026) — preparado, NO flasheado

> Estado: **todo preparado y comprobado en el PC; nada escrito en la tablet salvo el módulo y el script de A1 en `/root`.**
> Para flashear hace falta la orden expresa del dueño («cuando puedas flashear te aviso», 27-oct ~09:45) y la fila del ledger
> (borrador en §5; **no** está escrita en el ledger real).

## 1. Qué es v8d
v8c (`build9`, `-ouke8`) + cinco cambios de config + un parche, con **release nueva `7.2.9-senemos.1.4054.3-ouke9`**, porque NUMA,
NR_CPUS y PREEMPT_DYNAMIC cambian la ABI de módulos (todos los `.ko` se recompilan, incluidos los 26 propios).

| Cambio | Para qué | Por defecto |
|---|---|---|
| `SECURITY_LANDLOCK=y`, `LSM="landlock,selinux,bpf"` | localsearch puede volver a extraer contenido (hoy enmascarado por pulido-sistema; reactivarlo es decisión aparte) | activo |
| `PREEMPT_DYNAMIC=y` | probar `preempt=lazy` por cmdline sin recompilar | `full`, igual que v8c |
| `NR_CPUS=16`, `NUMA=n` (arrastra `CPUMASK_OFFSTACK`, `NUMA_BALANCING`, `ACPI_NUMA`…) | menos estructuras por CPU/nodo; Image 160 KB menor | — |
| `ZRAM_MULTI_COMP=y` | zram con recompresión (lz4 + zstd) | sin usar hasta configurarlo |
| Parche `icc_core.uke_sync_nodrv` (`deploy/optimizacion/kernel/v8d-parches/0001-…`) | soltar el voto INT_MAX de los buses (DDR sin autorrefresco en s2idle) sin módulo externo | `N` = igual que v8c |

Descartado: `LOG_BUF_SHIFT` (el ABL añade `log_buf_len=2M` detrás del nuestro y gana; dmesg «2097152 + 7340032 bytes»).

## 2. Artefactos (todos reproducibles: dos montajes, misma suma)
| Pieza | sha256 | Fichero |
|---|---|---|
| boot v8d | **`8e31ef81507bb0b30d706496b9e3ed65c42b2f43e34ec255863d50345c1e7f03`** (100663296 B) | `build/bootimg/boot-uke-senemos-7.2.9-v8d.img` (ignorado) |
| Image.gz build10 | `78e28a30483d6f98e878ba624210d8efdee80a0df4b0ed5759703b1dcea38509` | `kernel/pokes/optim-ouke6/build10/` |
| `.config` build10 | `8417903c…` (diff contra build9 = `build/gates/v8d-config-diff-esperado.txt`) | |
| tarball de módulos | **`9e80580024df4218282cb3ba49d293190d72fe86450f9ee09550e3a55892242b`** | `kernel/pokes/optim-ouke6/v8d-propios/modules-…-ouke9-con-propios.tar.zst` |
| lista de propios | `f4670f95dfad21f656ce4bde2acd7c9de10ec541e15b2b1d0e6859b97e2c39db` (26 líneas) | `…/v8d-propios/propios-ouke9.sha256` |

- Banner: `#10 SMP PREEMPT_DYNAMIC 2026-10-27 12:00:00 UTC`, clang 23.1.4. Cmdline y cpio (`af355bb9`) idénticos a v8c byte a byte.
- Tarball: 1149 `.ko` en `lib/modules/…-ouke9` + 11 de cámaras en `usr/lib/uke-camaras/ouke9`, los 1160 con vermagic ouke9;
  `depmod -e -F System.map` sin símbolos sueltos. Fecha de los ficheros 27-oct 00:00 UTC (la primera versión, `3a2b27ef`, los fechaba
  a las 12:00 UTC, en el futuro; rehecha).
- `uke_tapa.ko` se compila con el overlay `deploy/tapa/out-ouke8` (debounce 400 ms, el instalado hoy).

## 3. Comprobaciones hechas (27-oct, PC)
- `bash build/gates/flash-senemos-v8d-gated.sh --check` → **GATES DE PC OK** (shas, cmdline == v8c, dtbo stock admitido por el
  transform del ABL en 4 DT, control negativo con s288, módulos ouke9 completos, alias y `updates/` de q6apm/hci_uart).
- `deploy/optimizacion/kernel/v8d-parches/test-scripts-release.sh` (nuevo, derivado del de v8b) sobre los 3 scripts bajados de la
  tablet → **17 PASA / 0 FALLA**: ouke5 y ouke8 se comportan igual que hoy; ouke9 pasa la puerta y carga las cámaras de `$U/ouke9`;
  ouke10 y kernels no senemos, rechazados.
- Corregido en el script de flash: el segundo rollback apuntaba a la propia v8d (resto de la sustitución v8b→v8d); ahora es
  `--rollback v8b` (`28ce7ec3`).

## 4. Pasos el día del flash (con orden del dueño)
0. Semáforo: `~/proyectos/otro-proyecto/docs/ESTADO-ACTUAL.md` y últimas filas del ledger; turno `sistema`; ≤ 2 escrituras/día.
1. Escribir la fila #679 en el ledger hermano (borrador abajo).
2. `bash deploy/optimizacion/kernel/v8d-parches/aplicar.sh --apply` (3 scripts; inocuo con v8c; revert con `--revert`).
3. `bash build/gates/flash-senemos-v8d-gated.sh --pre-modules` (escribe `/lib/modules/…-ouke9` y `/usr/lib/uke-camaras/ouke9`).
4. `bash build/gates/flash-senemos-v8d-gated.sh --pre` (solo lectura).
5. Lector ACM armado, vigía en pausa; `sync; systemctl poweroff`; el dueño pone fastboot (Power + Vol-) con cargador de pared.
6. `bash build/gates/flash-senemos-v8d-gated.sh` (gates fastboot ≥ 3700 mV → 1 escritura `boot_a` → `set_active a` → reboot → `--post`
   con G12 a G14).
7. Si algo falla: `--rollback v8c` (`75842b16`, arranca con los módulos ouke8, que siguen instalados).

Nota: A1 dejó soltado en caliente el voto de los buses (`uke_icc_sync.ko` cargado a las 09:28); el reinicio del flash lo deshace.
La medida de A1 se paró por orden del dueño, pero el registro de batería la recogió con la pantalla apagada y la tablet despierta:
0,72 W frente a 0,93 W del 21-oct (hipótesis, un tramo). **La tablet se colgó a las ~10:39 con el módulo cargado** (causa sin
saber; NOTAS 27-oct 14:30), así que `uke_sync_nodrv=Y` no se activa tras el flash hasta reproducirlo con consola.

## 5. Borrador de fila del ledger (NO escrita)
```
**#679 · <fecha> · FLASH KERNEL "V8d" = V8c + LANDLOCK + PREEMPT_DYNAMIC + NR_CPUS 16 + NUMA=n + ZRAM_MULTI_COMP + parche icc_core.uke_sync_nodrv (defecto N),
RELEASE NUEVA `-ouke9` (todos los .ko recompilados; 26 propios) (1 escritura): `fastboot flash boot_a` ← `omarchy-uke/build/bootimg/boot-uke-senemos-7.2.9-v8d.img`
— PRE-REGISTRO, ESTADO: <pendiente> (orden del dueño: <cita>). <n>.ª escritura del día.**
- Base/rollback: v8c `75842b16800a9ca2e77a424c0b404a5fadaae9f76c187730a58c40806e1d1e6b` (#678 PASA; `--rollback v8c`, directo); v8b `28ce7ec3…6db3`.
- Artefactos: boot **`8e31ef81507bb0b30d706496b9e3ed65c42b2f43e34ec255863d50345c1e7f03`** (100663296 B; relectura hasheada a ese tamaño);
  Image.gz `78e28a30…8509`, `.config` `8417903c…`, banner `#10 PREEMPT_DYNAMIC 2026-10-27 12:00`; cmdline y cpio `af355bb9` == v8c;
  módulos `9e805800…242b` (1149 + 11 .ko, vermagic ouke9), propios `f4670f95…39db`; scripts de release parcheados (b793502d/f40d971d/9a6dfc52).
- Pre: mV <…>, slot-retry-count a:<…> b:<…>. Post: G12–G14 (landlock en lsm, preempt full, kernel_max 15, NUMA n, zram recompress, uke_sync_nodrv N).
```

## 6. Sin probar
- Arranque real de v8d (lo prueba el flash). Landlock con SELinux en modo actual: sin probar fuera de los gates.
- `preempt=lazy`, la recompresión de zram y `icc_core.uke_sync_nodrv=Y`: medidas aparte después del flash.
- El efecto de A1 en la suspensión: la medida se paró sin analizar.
