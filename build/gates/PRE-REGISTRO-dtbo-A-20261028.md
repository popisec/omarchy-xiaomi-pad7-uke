# PRE-REGISTRO — dtbo «ciclo A» (térmico CPU + ramoops) — 28-oct-2026

**Estado: PREPARADO, NO FLASHEADO.** Nada de esto se ha escrito en la tablet. Esta fila debe copiarse al ledger del proyecto
hermano (`~/proyectos/otro-proyecto/docs/FLASH-LEDGER.md`, siguiente número tentativo **#680**) con el sha de abajo
**antes** de cualquier `fastboot flash`. Todo lo medido en vivo lleva fecha 28-oct-2026 (caduca el 11-nov).

## 1. Qué cambia (un solo ciclo, dos cosas, solo `dtbo_a`)

Par vigente (ESTADO-VIVO, #679): `boot_a` = v8d `8e31ef81…7f03` (NO se toca) + `dtbo_a` = stock `27e61d21…b3d8`.
Par propuesto: `boot_a` v8d (igual) + `dtbo_a` = **imagen nueva** (stock + 17 fragmentos `target-path`, 300–316).

1. **Enfriamiento cpufreq de la CPU.** En el DT vivo (= base `3f973c78…` + dtbo stock, comprobado: las 150 zonas/nodos `thermal-zones/cpu*`,
   `cpus/*` y `ramoops_region` de `/sys/firmware/fdt` de la tablet son idénticos al fusionado base+stock, salvo `cpu_therm`) todos los
   `cooling-maps` de CPU apuntan a `/soc/qcom,cpu-pause/cpuN-pause` (`qcom,thermal-pause`, sin driver en mainline). El overlay añade, por zona,
   trips `passive` nuevos y mapas a los cdev `cpufreq-cpu0/3/7` (phandles base `0x1b/0x1e/0x22` = `cpu@0/@300/@700`, los tres con
   `#cooling-cells = <2>`; en vivo `cooling_device0..2` = `cpufreq-cpu0/3/7`, `max_state` 13/17/15):

   | Grupo (zonas) | trips (hist.) → estados cpufreq | cdev |
   |---|---|---|
   | prime `cpu-2-0-0/1/2` | 85 °C (5) → 0–5 · 95 (5) → 5–10 · 105 (3) → 10–15 | `cpu@700` (`0x22`) |
   | gold `cpu-1-{0..3}-{0,1}` (8) | 88 (5) → 0–6 · 96 (5) → 6–12 · 105 (3) → 12–17 | `cpu@300` (`0x1e`) |
   | little `cpu-0-0-0`, `cpu-0-1-0`, `cpu-0-2-0` | 92 (5) → 0–5 | `cpu@0` (`0x1b`) |
   | `cpuss-0`, `cpuss-1` | 90 (5) → gold 0–8 **y** prime 0–8 | `cpu@300` + `cpu@700` |

   - **Los mapas viejos a `cpuN-pause` (trip 110 °C) no se borran** (un overlay no puede): se **reapuntan in situ** al estado máximo del cdev
     cpufreq (`<0x22 15 15>`, `<0x1e 17 17>`, `<0x1b 13 13>`). Resultado: ninguna zona CPU/cpuss referencia ya `cpu-pause`; no queda phandle colgante
     (gate G-C/G-D). Los nodos `cpuN-pause` siguen en el árbol sin referencias de CPU (los usa `pm8550ve_tz` → `apc1-pause`, no se toca).
   - `polling-delay-passive` pasa a **100 ms** en las 17 zonas (los `cpu-*` traían 10 ms; los `cpuss-*` traían **0**: sin sondeo `step_wise` no avanzaría
     más de un escalón por cruce de umbral). Es decisión mía, no está en `termico.md`: 10 ms × 15 zonas es sondeo innecesario.
   - **GPU intacta** (fragmentos y `gpuss-*` no se tocan: G-B comprueba que ningún nodo fuera de `thermal-zones/cpu*|cpuss*` y `ramoops_region` cambia).
   - **No** se añade `critical` ≥118 °C (opcional en el encargo): con `CONFIG_THERMAL_EMERGENCY_POWEROFF_DELAY_MS=0` un pico espurio de sensor apagaría
     el equipo; el DT stock tampoco tiene ninguno. Queda como ciclo posterior si se mide que no hay picos espurios.
2. **ramoops** (`/reserved-memory/ramoops_region`, `reg = <0 0xa7000000 0 0x400000>`, `mem-type = <2>`): `record-size = <0x40000>` (antes ausente = 0),
   `console-size` intacto `0x200000`, `pmsg-size` **0x200000 → 0**. Motivo: `CONFIG_PSTORE_PMSG` **no está puesto** en el kernel vivo
   (`zcat /proc/config.gz`, 28-oct), así que esos 2 MiB no servían. Reparto: 2 MiB console + **8 registros dmesg de 256 KiB** = 4 MiB exactos.
   Potencias de 2 (el kernel redondea hacia abajo si no, `fs/pstore/ram.c:765-772`). `max-reason`/`ecc-size`/`ftrace-size` sin tocar
   (por defecto `max_reason` = OOPS, ya visible en `/sys/module/ramoops/parameters/max_reason` = 2: guarda panic y oops). `ramoops_parse_dt` lee estas props
   del DT y estas props **mandan** sobre los parámetros de módulo de la cmdline.

## 2. Artefactos (shas medidos 28-oct-2026)

| Artefacto | Ruta | Bytes | sha256 |
|---|---|---|---|
| **dtbo nuevo (a flashear en `dtbo_a`)** | `build/bootimg/dtbo-A-termico-ramoops-20261028.img` (ignorado por git: `build/bootimg/*.img`) | **603417** | `1ac9c65f2c3171e5fbebdd6fb3acda154b89ef255784a1e77b50fe8978e7e9d6` |
| payload (dt_table entrada única, offset 64) | `/var/tmp/uke-dtbo-A/new.dtb` (regenerable) | 603353 | `ef6944a067a844c9a0a466924ee89465ff80f625d28cddb5f4440f44814f9529` |
| dtbo stock (rollback) | `build/backup-par-bueno/android-20261017/dtbo_b.img` = `android/flash-b/dtbo-b-stock.img` | 25165824 | `27e61d21fd6a0858135e322eef9e8a223f6612ad24b1913fd7d9d680d602b3d8` |
| payload stock | — | 591733 | `e8f991e3324048ee3915fe8342c0b599c630ee2baf8929d4670820b388ecbcfc` |
| base DT (vendor_boot) usada en los gates | `/home/USUARIO/tmp/uke-audit/base.dtb` (derivado de Xiaomi: NO versionar) | 1888256 | `3f973c78f7dc6a66f1acea363be27774c51ff174fbf71117ebe74c385547562e` |
| boot (sin cambios) | `build/bootimg/boot-uke-senemos-7.2.9-v8d.img` | 100663296 | `8e31ef81507bb0b30d706496b9e3ed65c42b2f43e34ec255863d50345c1e7f03` |

Fuentes versionables: `build/gates/dtbo-termico-ramoops/{gen-dtso.py,cycle-a.dtso,check-a.py,GATES-dtbo-A.log}` y `build/gates/mk-dtbo-a.sh`
(`bash build/gates/mk-dtbo-a.sh` reconstruye todo y es **reproducible**: dos ejecuciones dan el mismo sha).
La imagen mide 603417 B pero la partición `dtbo_a` es de 25165824 B: tras flashear, el resto conserva bytes del stock;
**la relectura se hashea al tamaño exacto de la imagen** (`head -c 603417 /dev/disk/by-partlabel/dtbo_a | sha256sum`, patrón ledger #241).

**Qué entrada aplica el bootloader.** El dtbo stock tiene **una sola entrada** (`dt_table` v0, `count=1`, `id=0 rev=0 custom=0`, raíz con
`qcom,msm-id = <0x282 0x278 0x283 0x266>`, `board-id = <8 0>`, `compatible = qcom,cliffs-mtp`, modelo «Uke based on SM8635»). No hay selección por board-id:
la imagen nueva conserva cabecera y entrada **byte a byte** (solo difieren `total_size` y `dt_size`; gate G6) y mantiene el contenido de los 119 fragmentos
stock sin tocar (G3: el DT fusionado base+stock es idéntico antes y después del viaje dtc). El mismo formato de 1 entrada es el de todas las imágenes sNNN que arrancaron.

## 3. Gates (salida real en `build/gates/dtbo-termico-ramoops/GATES-dtbo-A.log`)

```
G0  OK pins stock 27e61d21… y base 3f973c78…; cycle-a.dtso == gen-dtso.py
G1  OK fdtoverlay(base, stock) == fdtoverlay(base, stock recompilado por dtc): DT fusionado idéntico (33571 líneas)
G2  OK fdtoverlay(base, cycle-a.dtbo standalone, dtc -@) verde
G3  OK 119 fragmentos existentes (max 124) + 17 nuevos (300..316), existentes intactos; dtc determinista; payload 603353 B (stock 591733)
G4  OK fdtoverlay -i base.dtb -o m-new.dtb new.dtb  (mismo libfdt que el ABL)
G5  check-a.py: TODO VERDE
      G-A  phandles base 0x1b/0x1e/0x22 = cpu@0/@300/@700, #cooling-cells=[2]
      G-B  111 nodos distintos, 0 fuera de thermal-zones/cpu*|cpuss* y ramoops_region; 0 nodos borrados; 81 añadidos
      G-C  1805 phandles, 0 duplicados; todos los trip/cooling-device de TODOS los cooling-maps resuelven (0 colgantes; cada trip dentro de su zona)
      G-D  17 zonas revisadas; ninguna apunta ya a cpu-pause; p.ej. cpu-2-0-1: 110C->cpu@700[15-15] 85C->[0-5] 95C->[5-10] 105C->[10-15]; cpuss-1: 90C->cpu@300[0-8] 90C->cpu@700[0-8]
      G-E  ramoops: record 0x40000, console 0x200000, pmsg 0 -> 8 registros + console = 0x400000 (cabe); mem-type/compatible/reg intactos
      G-F  __fixups__ idéntico al stock (0 símbolos de la base nuevos: solo phandles numéricos y etiquetas propias); __local_fixups__ 257 entradas, 0 rotas (63 de las nuestras)
G6  OK cabecera/entrada idénticas al stock salvo total_size y dt_size; roundtrip del payload byte a byte; 603417 B <= 610304 (techo histórico) y <= 25165824
G7  uke-dtbo-check.py: fdtoverlay OK, 4290 nodos, 1805 phandles, «OK» (OJO: ese checker es del stack display y aquí detecta perfil vacío: es vacuo; el valor real está en G5)
G9  OK uke_abl_transform = 1 (ADMITIDO) + uke_abl_native OK (overlay display O82-42) para stock Y para el nuevo; en el DT final el record-size y el mapa del prime sobreviven
G8  dtc -I dtb -O dts del fusionado muestra los cooling-maps nuevos y ramoops (ver el log)
```

Fragmento del `dtc` del fusionado (`cpu-2-0-1`): `uke-cpu7-map0 { cooling-device = <0x22 0x00 0x05>; trip = <alert0 0x6f8>; }`, `…map1 <0x22 5 10>`, `…map2 <0x22 10 15>`,
`cpu201_cdev { trip = <0x27b>; cooling-device = <0x22 0x0f 0x0f>; }` (antes `<0x27a 1 1>` = `cpu7-pause`); ramoops: `record-size = <0x40000>; console-size = <0x200000>; pmsg-size = <0x00>;`.

**Por qué G9 importa:** el kernel v8d no acepta cualquier DT: `uke_abl_transform` (port `kernel/pokes/senemos-7.2.9/dt/check-uke-abl.py`) **rechaza** (cuelgue mudo) un DT que no
sea el stock (el control negativo con `s288` lo demuestra). Aquí se ha ejecutado el port con el DT fusionado + raíz del dtbo (`abl-root-merge.py`): **ADMITIDO**.
Es un *port a mano*, no el código del kernel: sigue siendo una hipótesis hasta el primer arranque (ver §6).

## 4. Rollback

1. Tablet con el cable y cargador de pared, fastboot a mano por el dueño (Power + Vol−) tras apagado limpio.
2. `fastboot flash dtbo_a build/backup-par-bueno/android-20261017/dtbo_b.img` (stock, 25165824 B, `27e61d21…`; no es read-back de la tablet pero es el
   mismo fichero que hoy está en `dtbo_a`, relectura #679).
3. Relectura `head -c 25165824 /dev/disk/by-partlabel/dtbo_a | sha256sum` = `27e61d21fd6a0858135e322eef9e8a223f6612ad24b1913fd7d9d680d602b3d8`.
`boot_a` (v8d) no se toca ni en la ida ni en la vuelta; el rollback del kernel (`flash-senemos-v8d-gated.sh --rollback v8c`) sigue disponible y es independiente.
Si el arranque del slot A falla, el contador de slots (a:6 b:7 en #679) cae a B. Qué contiene el slot B hoy: **no lo he comprobado** (ESTADO-VIVO no lo dice) — leerlo antes.

## 5. Evidencia esperada tras arrancar (solo lectura, SSH; nada de debugfs)

```bash
ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke '
uname -r                                  # 7.2.9-senemos.1.4054.3-ouke9 (v8d sin cambios)
# --- ramoops ---
xxd /sys/firmware/devicetree/base/reserved-memory/ramoops_region/record-size     # 0004 0000
cat /sys/module/ramoops/parameters/{record_size,console_size,pmsg_size}           # 262144 / 2097152 / 0
dmesg | grep -iE "ramoops|pstore"         # "ramoops: using 0x400000@0xa7000000" SIN "no room"/"record count == 0"/"console size"
# --- térmico ---
ls /sys/class/thermal | grep -c thermal_zone                                      # 37 (igual que antes)
for z in /sys/class/thermal/thermal_zone*; do t=$(cat $z/type); case $t in cpu*) echo $t $(ls $z | grep -c "^cdev[0-9]*$") cdevs;; esac; done
#   esperado: cpu-2-0-* 4 cdevs · cpu-1-*-* 4 · cpu-0-0-0 1 · cpu-0-1-0 y cpu-0-2-0 2 · cpuss-0/1 2   (HOY: 0 en todas)
z=$(grep -l "^cpu-2-0-1$" /sys/class/thermal/thermal_zone*/type | xargs dirname); cat $z/trip_point_*_temp $z/cdev*/type  # entre los trips: 85000 95000 105000 (nuevos) además de 110000/115000/125000 ; cpufreq-cpu7 x4
cat $z/cdev0_trip_point $z/policy 2>/dev/null; cat /sys/class/thermal/cooling_device*/cur_state              # 0 en reposo
'
```

- Prueba funcional (**opcional, con orden del dueño y turno `sistema`**, nada escrito en sysfs): `taskset -c 7` un bucle 60 s y leer `cooling_device2/cur_state` y `cpuinfo_cur_freq`
  de `policy7`: con la zona >85 °C `cur_state` debe subir (0→5) y la frecuencia bajar; sin carga vuelve a 0 con la histéresis. Cuenta como medida de H1 de `termico.md`.
- pstore: **no hay forma de verlo funcionar sin provocar un panic.** Con `panic=10` en la cmdline, `echo c > /proc/sysrq-trigger` (previo `sync`, tablet cargando, consola ACM armada; solo con
  orden expresa) debe dejar tras el reinicio `/sys/fs/pstore/dmesg-ramoops-0`. Si tras un reinicio por panic real `ls /sys/fs/pstore` sigue vacío con `record_size=262144`,
  la RAM de `0xa7000000` no sobrevive al reset en este SoC (hipótesis, aún no medida) y el cambio no sirve (no perjudica).

## 6. Riesgos abiertos y criterios de abortar

**Riesgos (todos no medidos en la tablet):**
- R1. El port `check-uke-abl.py` admite el DT, pero es un port a mano del `uke_abl_transform` del kernel; si el transform real mirara algo más, el kernel haría `pr_crit` + `while(true)` mudo. Solo toco props de `thermal-zones/cpu*|cpuss*` y `ramoops_region`, que el checker no inspecciona (`grep` de thermal/ramoops/cpus en `check-uke-abl.py` y `uke-abl.c`: sin coincidencias).
- R2. **`uke-termico` (commit a2e74e45, desplegado el 28-oct) pelea con el kernel.** Cuando el cdev esté enlazado a una zona, `thermal_cdev_update` reescribe `cur_state` con el máximo de sus instancias y pisa lo que escriba el demonio (y el demonio pisa al kernel). Antes del primer arranque con esta imagen: `deploy/termico/deploy.sh revert` (turno `sistema`) para que la medición sea limpia; reevaluar si se queda o se retira.
- R3. Umbrales conservadores: balanced llega a 83–84 °C compilando con 8 núcleos (`termico.md` §1.1); 85/88 °C recortarán algo el rendimiento de las compilaciones. Interacción con el LMh del firmware (H1) sin medir.
- R4. `step_wise` con `lower`≠0 salta de golpe al `lower` del mapa al cruzar el trip (p. ej. gold 96 °C → estado 6); es el comportamiento esperado, no un fallo.
- R5. 15 zonas × 100 ms de sondeo pasivo solo mientras hay trips cruzados: coste pequeño, no medido.
- R6. ramoops: la console sigue en 2 MiB, pero el layout interno cambia (console pasa de `0xa7000000` a `0xa7200000`); el contenido previo se descarta por firma inválida (inocuo). Que DDR retenga el contenido en un reset caliente no está demostrado (por eso hoy el pstore está vacío con `record_size=0`; no es evidencia en contra).
- R7. Semáforo inter-proyecto y otra sesión con trabajo en curso en el árbol (hay ficheros sin versionar de `v8e`: v8e activa softlockup/hardlockup/hung-task con panic → su captura **necesita** este ramoops; conviene que el dueño decida si el orden es dtbo A primero o junto con v8e; el criterio «un cambio por ciclo» pide dtbo A primero).

**Presupuesto de operación (gate previo, regla del 27-sep):** orden expresa del dueño; fila en el ledger con los shas de §2 **antes** de flashear; semáforo libre con `ubuntu-permanente`; turno `sistema`;
`fastboot getvar battery-voltage` ≥ 3700 mV y cargador de pared; `fastboot getvar all` (4 `slot-retry-count`) antes y después; **1 escritura** (`dtbo_a`), ≤ 2 por día (#679 ya consumió 1 el 27-oct; hoy 0);
si `slot-retry-count:b` < 3 solo lectura; `bin/uke-console-cap.sh` armado y el vigía `bin/uke-fastboot-watch.sh` en pausa mientras se flashea; `sync` antes de cualquier reinicio; no hay recuperación automática del CM3.

**Criterios de abortar / revertir al stock (techo de 3 ciclos por hipótesis):**
1. No hay SSH a los 120 s del reinicio, o `uke-boot-ok.service` no marca el slot a los 90 s, o cae a slot B → rollback inmediato a dtbo stock (§4); no insistir.
2. Consola ACM/`dmesg` con `pr_crit` del transform, `Failed to bind`/`thermal` con errores nuevos, o cualquier `no room`/`record count == 0` de ramoops → revertir el dtbo.
3. Las zonas CPU siguen con 0 `cdev*` (el overlay no se aplicó o el bind falló) → anotar como refutado (no un cuarto flash): revisar `dmesg | grep -i thermal` y el DT vivo.
4. Con el demonio parado, una zona cruza 95 °C sin que `cur_state` suba, o la CPU queda atascada con `cur_state` > 0 por debajo de 80 °C → revertir y volver a `uke-termico`.
5. Regresión visible de rendimiento en reposo/perfil balanced (cualquier throttling < 80 °C) → revertir.
6. Reinicio/cuelgue espontáneo en las 24 h siguientes con el pstore vacío no es evidencia contra el dtbo, pero con `pureason` nuevo distinto de los vistos → revertir y comparar.
