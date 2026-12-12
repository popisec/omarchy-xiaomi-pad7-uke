> **27-oct:** v8d compilado y listo (`KERNEL-V8D-LISTO-20261027.md`). Entró todo menos el candidato 5 (`LOG_BUF_SHIFT`): el ABL añade
> `log_buf_len=2M` detrás del nuestro y gana (dmesg «2097152 + 7340032 bytes»), así que no ahorraría nada.

# Kernel v8d: candidatos (25-oct-2026, ram-optim; SOLO preparado, nada compilado ni flasheado)

Fuente: subagente de solo lectura sobre `kernel/pokes/optim-ouke6/build9/.config` (= el que corre, `#9 2026-10-24`, `-ouke8`)
y `zcat /proc/config.gz` en vivo. Conclusión: no queda ninguna opción de depuración cara (KASAN, KFENCE, LOCKDEP, PROVE_LOCKING, DEBUG_VM,
DEBUG_PREEMPT, SCHEDSTATS y SLUB_DEBUG_ON están apagadas). HZ=250 con NO_HZ_IDLE y TEO: el tick ya está casi siempre parado
(53/s en CPU0, 8,5/s en CPU7).

| # | Cambio | Ahorro esperado | Riesgo | ¿Cambia la ABI de módulos? |
|---|---|---|---|---|
| 1 | Desactivar RCU expedited tras el arranque: **probar antes en caliente** con `/sys/kernel/rcu_expedited` (`deploy/optimizacion/rcu-expedited-ab.sh`); si gana, persistir con tmpfiles o con `rcupdate.rcu_normal_after_boot=1` | Menos IPI1 (~20/s por núcleo) y que RCU_LAZY funcione de verdad | bajo | no |
| 2 | `PREEMPT_DYNAMIC=y` (por defecto sigue `PREEMPT`) para poder hacer A/B de `preempt=lazy` por cmdline | Menos cambios de contexto forzados | medio: hasta 4 ms de espera bajo carga frente a frames de 8 ms a 120 Hz | sí |
| 3 | `NR_CPUS` 512→16 y `NUMA=n` (un solo nodo) | < 1–2 MiB de RAM (estimado) | bajo | sí (ir en el mismo ciclo que #2, release `-ouke9`) |
| 4 | `ZRAM_MULTI_COMP=y` (lz4 de primario y recompresión zstd de páginas ociosas) | Menos CPU al hacer swap con presión | bajo | solo `zram.ko` |
| 5 | `LOG_BUF_SHIFT` 21→18 **y** `log_buf_len=256K` en la cmdline | ~1,75 MiB fijos | menos log de arranque | no |
| 6 | Mantener KFENCE apagado; si se enciende para depurar, `KFENCE_DEFERRABLE=y` | — | — | por verificar |

Descartado: HZ=100 (cambia la ABI y hace más lento schedutil), quitar ftrace o autogroup (cambian la ABI y no ganan casi nada; para
autogroup basta el sysctl `kernel.sched_autogroup_enabled=0`), zswap (ya se usa zram).
EAS es posible (3 dominios del modelo de energía, capacidades 385/874/1024), pero ahora todas las políticas están en `performance`
por el perfil Rendimiento (`uke-perfil`, 13:03). Con schedutil (perfiles Equilibrado/Ahorro) se activaría sola: es una elección de
perfil, no del kernel.
La palanca de energía en reposo más grande sigue fuera de `.config`: forzar `sync_state` proveedor a proveedor (suelo de ancho de
banda en INT_MAX y `cluster-pd` en `stay_on`); está en `KERNEL-V8C-LISTO-20261024.md` §0.2.

Pantalla y GPU (subagente aparte, solo lectura): Hyprland ya redibuja solo el daño (sin blur ni sombras). La GPU va con
`simple_ondemand`, se queda en 255 MHz en reposo y pasa el 91 % del tiempo suspendida. El panel trabaja en modo vídeo, sin VRR ni
PSR. La única propuesta es bajar a 60 Hz en reposo con cargador, que aporta poco porque con batería ya va a 60 Hz. No se aplica nada.

## Resultado del candidato 1 (25-oct 19:17, A/B en caliente, `archivo/logs/rcu-expedited-ab-20261025.log`)
Ventanas de 60 s intercaladas (pantalla encendida a 512, con cable): expedited=1 → IPI1 1217 y 898/s; expedited=0 → IPI1 1062 y 1074/s.
softirq RCU 14–17/s en las cuatro ventanas. **Sin diferencia por encima del ruido de actividad: DESCARTADO**; queda en 1 (el valor
original). 0 stalls reales (la única coincidencia es `panic_on_rcu_stall` en la cmdline). El turno de sistema estaba abandonado desde hacía
6 h (lapiz-latencia, la sesión no estaba en marcha y no tenía procesos en la tablet) y se rompió con `--forzar`, como prevén las normas.

## Candidato 7 (26-oct): Landlock (lo pide localsearch)
`localsearch 3.12` (el indexador de Archivos) se niega a extraer contenido sin Landlock y, sin el arreglo, lanzaba el extractor cada 1–2 s (7887 «Refusing to extract» en 12 h). Arreglo ya aplicado en userspace: `~/.config/systemd/user/localsearch-3.service.d/override.conf` con `ExecStart=/usr/lib/localsearch-3 --no-extractor`, que mantiene la búsqueda por nombre (Refusing: 101 en los 2 min de antes, 0 en los 2 de después). En el kernel: `CONFIG_SECURITY_LANDLOCK=y` y `CONFIG_LSM="landlock,selinux,bpf"`, sin tocar la cmdline. Landlock solo puede ir integrado en el kernel; se espera que no cambie la ABI, pero hay que comprobarlo con la comparación byte a byte de módulos. Con Landlock activo se puede quitar `--no-extractor` para buscar dentro de los ficheros. Fuentes: tracker-miners MR 530 (https://gitlab.gnome.org/GNOME/tracker-miners/-/merge_requests/530), kernel docs landlock.
