# Térmico de la uke en `semana-20261027` (medido el 28-oct-2026, 15:2x–15:40)

Datos: `datos/semana-20261027/` (1785 muestras rápidas de 30 s, 27-oct 22:43 → 28-oct 15:26). Lecturas en vivo a la tablet: solo
`/sys/class/thermal`, `/sys/firmware/devicetree/base`, `/proc`, `/sys/devices/system/cpu`, `dmesg`; nada de debugfs, nada escrito.
Las consultas de datos son scripts de Python sobre los `.jsonl`; todas las horas son locales (CET).
Todo lo medido en vivo lleva fecha 28-oct-2026 (regla 6 de notas: caduca a los 14 días).

## 1. Hallazgos verificados

### 1.1 Episodios de temperatura alta (zona más caliente > 80 °C)

Solo hay **cinco** episodios >80 °C en 16,7 h; 21 muestras >70 °C (1,2 %) y 74 >60 °C (4,1 %) de 1785.

| # | Inicio–fin | Zona/pico | Perfil | Frec. (little/prime/gold) | Carga | Qué corría (lento, media de 5 min) |
|---|---|---|---|---|---|---|
| 1 | 28 00:00:18–00:00:48 (~1 min) | `cpuss-1` 82,4 | balanced | 1900/1900/2073 | 97 % total, load1 8,2 | `cc1plus` (RSS 4477 MB, compilación C++), chromium 13,7 %, python3 7,9 % |
| 2 | 28 00:13:20–00:18:22 (~5 min, 3 picos de 30–60 s) | `cpuss-1` 84,4 (00:17:21) | balanced | 1900/1900/2073 | 93–100 % total, load1 5–9 | lento 00:15: chromium 27,7 %, kswapd0 5,8 %; **no hay proceso que explique el 99 %**: son procesos efímeros (en 00:20 aparece `app-estudio`) y el OOM de las 00:13 (nota del análisis parcial) |
| 3 | 28 02:26:09 (1 muestra) | `cpuss-1` 82,1 | balanced | 1843/1900/2073 | 67 %, load1 5,7 | `rustc` 3,0 GB RSS (análisis parcial), cargando a ~18 W, GPU a 736 MHz |
| 4 | **28 15:22:51–15:24:51 (2 min)** | **`cpu-2-0-1` 100,2 (15:23:21)** | **performance** | 1900/**2803**/2611 | 40–45 % total (cpu7 al 94–99 %, resto 20–70 %) | `rustc` (RSS 919 MB, lento 15:21), compilación de `app-estudio` |
| 5 | (aviso) 27 22:43:37, 1.ª muestra | `cpu-2-0-1` 73,4 | performance | 1900/2803/2611 | 5 % total | arranque; 73 °C a 5 % de carga |

Pico por zona (todas son del episodio 4, 15:23–15:24): `cpu-2-0-1` 100,2 · `cpu-2-0-0` 93,9 · `cpu-2-0-2` 91,5 · `cpu-1-1-1` 90,3 ·
`cpu-1-3-1` 89,9 · `cpu-1-2-1` 87,6 · `cpuss-1` 86,4 · `cpuss-0` 83,6. Las zonas GPU (`gpuss-*`) no pasaron de **58,9 °C** (15:23:51) y
la batería de 35 °C.

Evidencia clave del episodio 4 (consulta sobre `rapido-2026-10-28.jsonl`, `ts` 1793197371):
- `eventos.jsonl`: `{"de":"power-saver","a":"performance","ts":1793197371.4,"ev":"perfil"}` = **15:22:51**. A las 15:22:21 la prime estaba a 53,2 °C
  en `power-saver`; a las 15:22:51 estaba a **98,6 °C** con la frecuencia al máximo (2803/2611/1900). El salto de perfil y el calentón son de la misma muestra.
- Núcleo 7 (el prime): `nucleos[7]` = 46 → 98,8 → 98,6 → 94,9 % (15:22:51 a 15:24:21). Una sola hebra al 99 % durante 2 min a 2803 MHz.
- A las 15:24:51 80,9 °C y a las 15:25:21 **45,3 °C** (acabó la compilación; perfil sigue en performance).

**Velocidades de calentamiento/enfriamiento** (sobre `cpu-2-0-1`, deltas de muestras contiguas): calentamiento máximo **+1,51 °C/s**
(53,2 → 98,6 en ≤30 s, 15:22:21→15:22:51); típico al arrancar una compilación de 8 núcleos **+1,1…+1,25 °C/s** (41,8 → 76,1, 00:12:50→00:13:20;
33,5 → 67,1, 23:53:17→23:53:47). Enfriamiento máximo **−1,18 °C/s** (80,9 → 45,3, 15:24:51→15:25:21). El sensor tiene muy poca inercia térmica:
el prime puede ir de 50 a 100 °C en ~30 s y volver en otros 30 s. Con muestreo de 30 s **no se ven los picos de <30 s**
(el pico real puede ser mayor que 100,2).

**¿Bajó la frecuencia sola con la temperatura?** En el log, **no**. Frecuencia de `policy7` (prime) por cubo de temperatura máxima de las zonas `cpu-2-*`:
90–99 °C: 3 muestras, las 3 a 2803 MHz; ≥100 °C: 1 muestra a 2803 MHz. 15:22:51–15:24:21: 2803 MHz constantes. Máximos vistos: policy0 1900, policy3 2611, policy7 2803.
**Pero esto no prueba que no haya limitación de firmware** (ver 1.4): el registro lee `scaling_cur_freq`
(`deploy/registro/root/usr/local/bin/uke-registro:356`), que en el núcleo es la frecuencia **pedida** por cpufreq (`policy->cur`), no la que concede el hardware.

**Dispositivos de enfriamiento:** `enfr` de las 1785 muestras: todos los dispositivos con `cur_state` 0 en todo momento
(`cpufreq-cpu0/3/7`, `devfreq-3d00000.qcom,kgsl-3d0`, `ath11k_thermal`).

**Batería:** `bat.temp_c` rango 24–35 °C. Descargando 25–31 (media 27,3), cargando 25–35 (media 29,7; máximo 35 °C el 28 02:50:15, ~18 W de carga), lleno 24–27.
Durante los 100 °C de CPU la batería estaba a 28–30 °C. **No hay ninguna temperatura de piel/carcasa** (ver 1.3).

**Cuelgue de las 13:30:01** (`pureason 0x80100`): en los 7 min previos la máxima fue **67,1 °C** (`cpu-2-0-1`, 13:26:05), perfil balanced, 2 GB libres, load1 3,5.
Esas muestras **no apoyan una causa térmica**; un pico <30 s no se descarta, pero es hipótesis sin base en los datos.

### 1.2 El DT del que sale el núcleo en la tablet (y por qué no hay `cdevN` en las zonas de CPU)

- **El DT en la tablet no es el de mainline sino el de stock de Xiaomi** (base de `vendor_boot` + `dtbo` de Android fusionados). Evidencia en vivo:
  `/sys/firmware/devicetree/base/compatible` = `xiaomi,uke qcom,sm7675 qcom,cliffs`; modelo `Xiaomi Pad 7`; hay nodos downstream
  (`soc/qcom,cpu-pause`, `qcom,cpufreq-cdev`, `qcom,cpu-hotplug`, `qcom,cpu-vendor-hooks`, `thermal-screen`, `limits-stat`).
  El DT mainline `sm7675-xiaomi-uke.dts` del árbol (`~/proyectos/otro-proyecto/omarchy-uke-publico/build/kernel-pokes/senemos-7.2.9/linux-7.2.9/arch/arm64/boot/dts/qcom/`,
  159 líneas, «compile-stage… this DTB is not boot accepted», sin `thermal-zones`) **no es el que arranca**.
- La fuente decompilada del DT vivo está en **`/home/USUARIO/tmp/uke-audit/merged-s229.dts`** (fusionado base+dtbo; `base.dts` es solo la base). Zona de la prime:
  `merged-s229.dts:31426` (`cpu7_emerg1: cpu7-emerg1-cfg`, `temperature = <0x1adb0>` = **110 000**, `hysteresis = <0x2710>` = 10 000, `type = "passive"`, `phandle = <0x27b>`)
  y `:31442` (`cooling-maps { cpu201_cdev { trip = <0x27b>; cooling-device = <0x27a 0x01 0x01>; }; }`). Los mismos valores salen de `/sys/firmware/devicetree/base` en la tablet.
- **El `cooling-device` apunta al phandle `0x27a` = `/soc/qcom,cpu-pause/cpu7-pause`** (comprobado en vivo recorriendo los `phandle` del DT:
  `0000027a ./soc/qcom,cpu-pause/cpu7-pause`), compatible **`qcom,thermal-pause`**: un driver *downstream* de Qualcomm que «pausa» (desconecta) el núcleo.
  **Mainline no tiene ese driver**: ningún dispositivo de enfriamiento se registra con ese `of_node`, así que el núcleo no puede enlazar el mapa.
  Los dispositivos que sí existen (`cooling_device0..2` = `cpufreq-cpu0/3/7`, `max_state` 13/17/15) se registran con el nodo `cpu@0/@300/@700`,
  que nadie referencia en ningún `cooling-maps` de CPU.
- **Volcado completo de `cooling-maps` del DT vivo** (script de lectura de `/sys/firmware/devicetree`, 28-oct):
  - Zonas CPU (`cpu-0-1-0`, `cpu-0-2-0`, `cpu-1-0-0/1`, `cpu-1-1-0/1`, `cpu-1-2-0/1`, `cpu-1-3-0/1`, `cpu-2-0-0/1/2`): **todas** a trip **110 °C** → `cpuN-pause` (estado 1/1). Ninguna a cpufreq.
    (`cpu-0-0-0` no tiene mapa.) `pm8550ve_tz` 95 °C → `apc1-pause`.
  - **GPU**: `gpuss-0..3`, trip `tj_cfg` **95 °C** → `qcom,kgsl-3d0@3d00000`, límites `<0 0xffffffff>` (0..THERMAL_NO_LIMIT). **Este sí está enlazado**:
    `thermal_zone22..25/cdev0 -> ../cooling_device3` (`devfreq-3d00000.qcom,kgsl-3d0`, `cdev0_trip_point=2`, `trip_point_2_temp=95000`, `max_state` 8).
    El análisis parcial decía «sin cdevN» en general: **es cierto solo para CPU**; la GPU sí tiene mapa y nunca se activó porque no pasó de 59 °C.
  - Resto: BCL de batería (`pm7550ba-bcl-lvlN`, `pmxr2230-bcl-lvlN`) → cdsp/kgsl/modem (QMI TMD, no registrados), `xo-therm` → `qcom,userspace-cdev/display-fps`, `pm8550vs_c_tz` → modem.
- **Trips de la zona prime vivos** (`/sys/class/thermal/thermal_zone12`): `trip_point_0/1 = 125000 passive` (`thermal-engine-config`, `thermal-hal-config`: marcadores para el demonio de
  usuario de Xiaomi), `trip_point_2 = 110000 passive`/hyst 10000 (`cpu7-emerg1-cfg`), `trip_point_3 = 115000 passive`/hyst 5000 (`reset-mon-cfg`). **No hay `hot` ni `critical`**, así que el núcleo no hace nada hasta ≥110 °C
  y aun ahí no hay ningún cdev enlazado; **el núcleo no apaga el equipo en ningún caso**. Política `step_wise`; `polling-delay-passive` = 10 ms, `polling-delay` = 0 (`/sys/firmware/devicetree/base/thermal-zones/cpu-2-0-1/polling-delay-passive` = `0x0a`).
  `CONFIG_THERMAL_GOV_POWER_ALLOCATOR=y` está compilado pero la gobernadora por defecto es step_wise; los nodos `cpu@N` traen `dynamic-power-coefficient` (verificado en vivo), luego `power_allocator` sería posible.
- **Comparación con mainline** (`linux-7.2.9/arch/arm64/boot/dts/qcom/sm8650.dtsi`, `thermal-zones` desde la línea 7776): las zonas de CPU solo tienen trips `hot`/`critical`
  (p. ej. `cpu7-critical` **110 °C** `type = "critical"`, líneas ~8009–8040, `cpuss*-hot`/`-critical` 115 °C) y **ningún `cooling-maps` en CPU**; el único mapa útil es el de GPU
  (`gpuss0-thermal` líneas 8263–8275, `cooling-device = <&gpu THERMAL_NO_LIMIT THERMAL_NO_LIMIT>`). Es decir, ni mainline limita la CPU por temperatura en el SM8650; el límite se
  apoya en el LMh del firmware. Diferencia importante: mainline usa trips `critical` a 110 °C (apagado ordenado), el DT de stock **no tiene ninguno**.
- **LMh:** no existe ningún nodo `lmh` en el DT vivo (`find /sys/firmware/devicetree/base -iname '*lmh*'` vacío; solo `soc/limits-stat`), ni en `sm8650.dtsi` (0 coincidencias de `lmh`).
  `CONFIG_QCOM_LMH=m` y `lmh.ko` existen, pero `drivers/thermal/qcom/lmh.c:235-237` solo casa con `qcom,sc8180x-lmh`, `qcom,sdm845-lmh`, `qcom,sm8150-lmh`: **no aplica a este SoC**.
  En el SM7675 el LMh va en el firmware (CPUCP, nodo `soc/qcom,cpucp@17400000`, compatible `qcom,cpucp`) y el núcleo solo se entera por las IRQ `dcvsh` del nodo `qcom,cpufreq-hw`
  (`compatible = qcom,cpufreq-epss`, `interrupt-names = dcvsh0_int, dcvsh1_int, dcvsh2_int`).

### 1.3 Cobertura de sensores

- 37 zonas registradas (`ls /sys/class/thermal | grep -c thermal_zone` = 37) de las que 36 son tsens/temp-alarm y 1 la batería. El DT define además
  `cpu_therm`, `display_therm`, `conn_therm`, `flash_therm`, `backlight_therm`, `charger_therm0`, `xo-therm` (todas con `thermal-sensors = <&adc-tm …>`, phandle `0x52f`)
  y `pm7550ba_tz`, `pm8550ve_tz`, `pmxr2230_tz`… **que no aparecen**: los módulos `qcom-spmi-adc5.ko` y `qcom-spmi-adc-tm5.ko` existen en
  `/lib/modules/7.2.9-senemos…/kernel/drivers/` pero **no están cargados** (`lsmod`: solo `qcom_spmi_temp_alarm`), y `dmesg` da `deferred probe pending` para varios `temp-alarm`.
  Consecuencia: **no hay temperaturas de piel** (las que usa Android para decidir su limitación), solo de silicio.

### 1.4 Limitación por firmware (LMh/DCVSH): hay indicios fuertes de que sí actuó, y el log no la ve

- Código del núcleo (`linux-7.2.9/drivers/cpufreq/qcom-cpufreq-hw.c`): `__qcom_cpufreq_hw_get` (líneas 168–179) devuelve, si hay IRQ `dcvsh`, **la frecuencia que concede el hardware**
  (`qcom_lmh_get_throttle_freq`, lectura de `reg_current_vote`), y `qcom_lmh_dcvs_notify` (línea 334) la usa para `arch_update_hw_pressure()`. Eso es lo que sale de `cpuinfo_cur_freq`.
  `scaling_cur_freq` (lo que registra `uke-registro`) es `policy->cur`, la petición del governor.
  En vivo, idle y en perfil performance, ambas coinciden (28-oct 15:35: 1900800/2611200/2803200 en las dos), así que no se ha comprobado qué pasa bajo carga.
- Contadores `/proc/interrupts` (28-oct 15:35:19, uptime 1145 s): `dcvsh-irq-3` = **972** (clúster gold) y `dcvsh-irq-7` = **301** (prime); `dcvsh-irq-0` = 0. Desde el arranque (15:16) no
  hubo más carga que la compilación de las 15:22–15:25. Confirmación por datos: `lento-2026-10-28.jsonl` a las 15:26 trae `irq_s: {"168:GICv3 63 Level dcvsh-irq-3": 3.2}`,
  3,2/s × 300 s ≈ 960 ≈ 972. **Las IRQ del LMh se dispararon cientos de veces justo en la compilación que llevó el prime a 100 °C.** Los contadores se quedaron fijos 15:26–15:35 (en reposo).
  La IRQ `dcvsh` se dispara cuando el hardware cambia el límite de frecuencia y el kernel la usa para reportar presión térmica (`arch_update_hw_pressure`), no hay otra lectura accesible sin debugfs/tracefs.
  **Hipótesis (marcada abajo):** el firmware está recortando la frecuencia del clúster gold y del prime bajo carga térmica y el registro, al leer `scaling_cur_freq`, no lo ve.

## 2. Hipótesis (no verificadas)

- **H1.** El LMh de CPUCP limita de verdad gold y prime durante las compilaciones (indicio: 972/301 IRQ `dcvsh`, pero la IRQ también podría dispararse por otros motivos de DCVS no térmicos, p. ej. límites de corriente/BCL).
  Falta la lectura de `cpuinfo_cur_freq` bajo carga con el prime a >90 °C para confirmarla.
- **H2.** Los 100 °C del prime (sensor `cpu-2-0-1`, el más caliente de las 3 sondas del prime, 93,9/91,5 en las otras) son una lectura puntual de un hot-spot pequeño (calentamiento +1,5 °C/s, enfriamiento −1,2 °C/s):
  el silicio tolera esto hasta cerca de ~110–115 °C (umbrales del propio DT de stock), pero **no tiene margen** y **no hay medida de piel**, luego no se sabe cuánto sube el chasis.
- **H3.** Las zonas `cpu-0-0-0` (sin `cooling-maps`) y el resto de trips a 125 °C («thermal-engine-config») son hooks del demonio `thermal-engine`/`thermal-hal` de Android, que aquí no existe: toda la política de limitación térmica «de Xiaomi» vive en espacio de usuario Android
  y **falta entera** en esta distro (inferido del nombre de los trips; no hay fichero de configuración de Android en la tablet contrastado).
- **H4.** El cuelgue de las 13:30 no fue térmico (67 °C en los 7 min previos), pero un pico entre muestras de 30 s no se puede descartar.
- **H5.** Escribir `cur_state` de un `cooling_device` que no está enlazado a ninguna zona **persiste** (el núcleo solo recalcula los dispositivos enlazados a una instancia de zona). No se ha probado (no se puede escribir en esta tarea).

## 3. Mejoras propuestas (ordenadas por beneficio/riesgo)

### Sin flash (en la tablet, reversibles)

1. **Medir de verdad antes de actuar (riesgo nulo, 10 líneas).** En `deploy/registro/root/usr/local/bin/uke-registro` (línea 356) añadir `cpuinfo_cur_freq` por política
   (`/sys/devices/system/cpu/cpufreq/policy{0,3,7}/cpuinfo_cur_freq`) y los tres contadores `dcvsh-irq-*` de `/proc/interrupts` en cada muestra rápida, y bajar el período a 5 s mientras `max(temp cpu) > 75 °C`.
   Así H1 se zanja en el siguiente ciclo de compilación. También añadir una muestra de `thermal_zone*/cdev*` para ver el estado real de enlace de GPU. Lo ideal es hacerlo con el experimento aún en marcha: es un cambio de lectura.
2. **No compilar en la tablet (regla 6 ya existente) o, si hay que hacerlo, acotado** (riesgo bajo): `systemd-run --scope -p AllowedCPUs=3-6 -p CPUQuota=350% nice -n 19 cargo build -j3` (clúster gold, sin prime, sin little);
   evita que una hebra de `rustc` ocupe el prime a 2,8 GHz. Beneficio alto (el 100 % de los episodios >80 °C son compilaciones) y coste nulo en riesgo. No cuenta como DT ni flash.
3. **Recortar el perfil «Rendimiento»** en `/etc/uke/perfiles.conf` (fuente en `deploy/bateria/root/etc/uke/perfiles.conf`): hoy `P_rendimiento_MAX7=2803200`, `MAX3=2611200`, `GOV=performance`.
   Datos: en balanced (`MAX7=1900800`, `MAX3=2073600`) el techo medido bajo 8 núcleos al 99 % fue 83–84 °C y en performance 100 °C con solo 3 núcleos cargados.
   Propuesta: `P_rendimiento_GOV=schedutil` (el governor `performance` pinna 3 clústeres al máximo también en reposo: 28-oct 15:35 los tres a máximo con 0,84 de load; en reposo 40–45 °C frente a ~35 °C en balanced),
   `MAX7=2304000` (o `2150400`), `MAX3=2361600`. Medir con `uke-perfil medir` y comparar temperatura/rendimiento. Riesgo bajo; coste: algo menos de pico.
4. **Demonio `uke-termico` (parche provisional hasta el DT)** (riesgo bajo-medio; requiere turno `sistema`): servicio systemd root, bucle de 1 s leyendo `max(cpu-2-0-0/1/2)`, `max(cpu-1-*)` y `cpuss-0/1`.
   Escribe el **estado de enfriamiento** del cdev, que respeta los topes del perfil porque es un QoS de frecuencia independiente de `scaling_max_freq`:
   `/sys/class/thermal/cooling_device2/cur_state` (`cpufreq-cpu7`, max 15), `cooling_device1` (`cpufreq-cpu3`, max 17), `cooling_device0` (`cpufreq-cpu0`, max 13). **No tocar `cooling_device3` (GPU)**: está enlazado y lo gobierna el núcleo.
   Con la tabla de 16 OPP del prime el estado N baja N escalones: 0=2803, 2=2457, 4=2150, 5=1900, 8=1459, 10=1209 MHz, 15=480 MHz.
   Valores sugeridos: prime ≥85 °C → estado 5; ≥92 → 8; ≥97 → 11; ≥104 → 15; histéresis 8 °C y bajar un escalón cada 5 s. Gold ≥88 → estado 6; ≥95 → 10; ≥102 → 17. Little ≥92 → 5.
   Si por H5 el valor no persiste, usar `scaling_max_freq` (que ya escribe `uke-perfil`: guardar el valor del perfil y restaurarlo al bajar). Añadir `ExecStopPost` que devuelva los estados a 0.
   Con +1,5 °C/s el prime tarda ~10 s en ir de 85 a 100 °C, así que 1 s de sondeo basta. Dejar un último recurso solo-registro (journal) a ≥108 °C; **no** apagar desde el demonio en la primera versión.
5. **Cargar `qcom-spmi-adc5` + `qcom-spmi-adc-tm5` en runtime** (riesgo medio, turno `sistema`) para ver `cpu_therm/display_therm/conn_therm…` y poder decidir por temperatura de piel.
   Hipótesis: puede dejar `deferred probe` colgado o tardar; no se ha probado. Hacerlo con tablet cargando y SSH abierto, sin `insmod` repetido. No hay que persistirlo hasta verlo estable.
6. **Alerta, no limitación:** un `systemd.timer` o regla de `uke-registro` que escriba al journal/`eventos.jsonl` cada vez que `max(temp) > 90` y calcule el tiempo acumulado >85 °C. Beneficio informativo, riesgo nulo.

### Con cambio de DT (necesita un ciclo de flash; no se planifica aquí)

7. **Overlay `sm7675-uke-thermal.dtso`** (mismo patrón que `ext-senemos/src/boot/sm7675-uke-ufs.dtso` y `-usb2.dtso`; pasar la puerta `fdtoverlay` + `bin/uke-dtbo-check.py` antes de flashear, regla de método 1; `dtbo_a` es de stock).
   Añadir **trips nuevos** y **mapas a cpufreq** (los de `qcom,cpu-pause` de stock se pueden dejar: no enlazan, pero si un día hubiera driver pausarían el núcleo a 110 °C).
   Los nodos `cpu@N` ya tienen `#cooling-cells = <2>` (verificado en vivo) y `cpufreq-cpu0/3/7` existen como cdev con el `of_node` de `cpu@0`, `cpu@300` y `cpu@700`.
   Esquema (cada zona hereda `polling-delay-passive = <10>` y step_wise):
   - Prime (`cpu-2-0-0`, `cpu-2-0-1`, `cpu-2-0-2`): `cpu7-alert0` **85 000** (hyst 5000, passive) → `<&cpu7 0 5>` (hasta ~1,9 GHz); `cpu7-alert1` **95 000** (hyst 5000, passive) → `<&cpu7 5 10>` (hasta ~1,2 GHz);
     `cpu7-hot` **105 000** (hyst 3000, `hot`) → `<&cpu7 10 15>`.
   - Gold (`cpu-1-0-0` … `cpu-1-3-1`, ocho sensores): `alert0` **88 000** → `<&cpu3 0 6>`; `alert1` **96 000** → `<&cpu3 6 12>`; `hot` **105 000** → `<&cpu3 12 17>` (usar el mismo cdev `&cpu3`; los `&cpu4/5/6` comparten política).
   - Little (`cpu-0-1-0`, `cpu-0-2-0`, más añadir mapa a `cpu-0-0-0` que hoy no tiene): `alert0` **92 000** → `<&cpu0 0 5>`.
   - `cpuss-0`/`cpuss-1` (hoy sin mapa): trip **90 000** → `<&cpu3 0 8>` y `<&cpu7 0 8>`.
   - GPU: sin cambios; ya enlazada a 95 °C, probablemente bajar `tj_cfg` a **90 000** (hasta ahora el máximo medido es 59 °C: sin urgencia).
   - Opcional: un trip `critical` a **118 000**–120 000 para al menos tener apagado ordenado por software (el DT de stock no tiene ninguno; mainline lo pone a 110). **Riesgo:** con `CONFIG_THERMAL_EMERGENCY_POWEROFF_DELAY_MS=0` un solo pico de sensor apagaría el equipo; subir a ≥118 y no antes de comprobar con el demonio que no hay picos espurios.
   Beneficio: el núcleo limita sin demonio y con latencia de 10 ms; evita la dependencia de un servicio en espacio de usuario. Riesgo: medio (hay que reflash del `dtbo`/`boot` y las reglas de presupuesto de operación: batería ≥3700 mV, ≤2 escrituras/día, consola armada, vigía).
   **Antes** de este paso hay que cerrar H1 (mejora 1) y tener funcionando el demonio (4): si el LMh ya recorta de forma efectiva, los trips de 85–95 °C pueden ser demasiado conservadores y costar rendimiento sin necesidad.
8. **Posterior y opcional:** `power_allocator` por zona (cpu* con `sustainable-power` y los `dynamic-power-coefficient` que ya hay en los `cpu@N`) en vez de step_wise: más fino, pero requiere calibrar y más pruebas. No antes de tener las temperaturas de piel (5).

## 4. Conclusión corta

El núcleo no limita nada en CPU por una razón concreta: los `cooling-maps` del DT de stock apuntan al driver `qcom,thermal-pause` (`/soc/qcom,cpu-pause/cpuN-pause`, a 110 °C), que mainline no incluye, y no existe ningún mapa a cpufreq; la GPU sí está enlazada (95 °C, `cdev0` → `cooling_device3`).
La limitación efectiva que haya la hace el LMh del firmware (972 IRQ `dcvsh` en el clúster gold y 301 en el prime durante la compilación de las 15:22), y el registro actual **no la mide** (`scaling_cur_freq` ≠ `cpuinfo_cur_freq`).
El episodio de 100 °C fue provocado por cambiar a perfil «Rendimiento» (governor `performance`, prime a 2803 MHz) con una compilación de Rust. Lo más rentable ahora: medir bien (1), no compilar en la tablet o hacerlo en el clúster gold (2), recortar «Rendimiento» (3), y un demonio provisional (4) hasta que haya DT (7).
