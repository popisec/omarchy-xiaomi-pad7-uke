# Suspensión profunda: por qué el SoC no llega a CXSD/AOSD/DDR — 26-oct-2026

**Sesión:** suspensión profunda (lanzada desde ram-optim). **Kernel:** `7.2.9-senemos.1.4054.3-ouke8` (v8c), uptime 2 d 16 h.
**Punto de partida:** RAM-OPTIM-LOGS §23. En s2idle sin cable la tablet gasta 290–305 mW (7,07 h → 545 mAh). En
`suspensiones.csv`, `apss` duerme en todas las suspensiones, pero `aosd`, `cxsd` y `ddr` suman +0 en todas. Lo esperable con este
SoC son 20–50 mW.

**Estado:** el diagnóstico está hecho **solo con lecturas** (18:44–19:10, tablet con cable, sin turno). El experimento
está **preparado y sin ejecutar**: falta el OK del dueño, el turno de sistema y desenchufar la tablet (ver §4).

## 1. Conclusión

El SoC no entra en reposo profundo porque **Linux deja dos votos máximos fijos en el set de *sleep* de RPMh**. No
es un periférico que se quede despierto. Los dos votos se deben a sync_state que nunca terminan:

1. **CX, MX, MMCX y MXC votados a TURBO en activo y en sleep.** Los proxy-consumer del regulador RPMh nunca se sueltan.
2. **Interconexión al máximo (INT_MAX) en los tres buckets, sleep incluido.** `icc_sync_state()` se queda en 12 de 14.

Mientras alguno de los dos siga ahí, AOSS no puede colapsar CX ni poner la DDR en autorrefresco, haga lo que haga el
resto del sistema. Además, los dos votos encarecen también la tablet despierta: hay raíles a nivel turbo y la DDR pasa
la mayor parte del tiempo medido a 4224 MHz.

## 2. Sospechosos ordenados (con evidencia)

| # | Sospechoso | Evidencia (26-oct, tablet) | Efecto en reposo |
|---|---|---|---|
| **1** | **Proxy-consumer de `rpmh-regulator-{cx,mx,mmcx,mxc}lvl` a TURBO** | DT (`/proc/device-tree/soc/rsc@17a00000/drv@2/…`): `regulator-pm_v6c-s1-level` (CX), `pm_v8-s8-level` (MX), `pm_v8-s6-level` (MMCX) y `pm_v6c-s6-level` (MXC) tienen `qcom,proxy-consumer-enable`, `qcom,proxy-consumer-voltage = <0x180 0xffff>` (0x180 = 384 = `RPMH_REGULATOR_LEVEL_TURBO`) y `qcom,set = 3` (activo + sleep). En sysfs, `state_synced = 0` en los cuatro, y en el debugfs de reguladores hay un consumidor `…-cxlvl-proxy` con `use 1`. dmesg 35,68 s: `rpmh-regulator-cxlvl: sync_state() pending due to 32300000.remoteproc-cdsp`, `16b004.qcom,gdsc` y `soc:regulator-ocp-notifier`. MXC espera además a `aaf0000.clock-controller` y a gdsc de vídeo/cámara, MX a `16c000`/`150018.qcom,gdsc` y MMCX a `af09000`/`af0b000.qcom,gdsc`. Son dispositivos que **nunca sondan** en este kernel. El código (`qcom-proxy-consumer-uke.c:361`) solo quita el voto en `sync_state()`, y `qcom-rpmh-regulator-uke.c:839` manda el set de sleep cuando `qcom,set` lo incluye. | **CX no puede colapsar** (cxsd = 0) y MX tampoco puede bajar a retención, así que tampoco hay aosd. Es la causa directa de `cxsd = 0`. |
| **2** | **`icc_sync_state()` incompleto: los nodos se quedan con `init_avg`/`init_peak` = INT_MAX** | `interconnect_summary`: **39 nodos con avg/peak = 2147483647** (p. ej. `ebi@soc:interconnect@1` = 2152662685 = INT_MAX + votos reales). El DT tiene **14** nodos con `#interconnect-cells`, y `of_count_icc_providers()` los cuenta todos. `qnoc-cliffs-usb` solo tiene driver para 12: le faltan `qcom,cliffs-pcie_anoc` (`interconnect@16C0000`) y `qcom,cliffs-nsp_noc` (`interconnect@320C0000`). Por eso `icc_sync_state()` se para en `count < providers_count` (`drivers/interconnect/core.c:1226`) y nunca pone `init_avg = 0`. `qcom_icc_aggregate()` (`icc-rpmh.c:101`) aplica el INT_MAX a **todos** los buckets, sleep incluido. Los 12 proveedores ya tienen `state_synced = 1` (unos desde el arranque y otros forzados el 25-oct), pero el contador estático no puede subir más por sysfs. `ddr_stats`: estado LPM `0xd0` (activo) durante todo el arranque (4481498258092 ticks ≈ el uptime), `0xd3`/`0xd4`/`0x11` con count 0, y frecuencia 4224 MHz con 83279225344 ticks frente a 200 MHz con 29248000 (los contadores de frecuencia solo se actualizan a ratos). | **La DDR no entra en autorrefresco** (ddr = 0) y los BCM del NoC siguen activos. Explica `ddr = 0` y una parte de la potencia despierta. Esto **corrige RAM-OPTIM §20**: el sync_state forzado el 25-oct no soltó el INT_MAX, porque faltaban 2 llamadas que no se pueden hacer desde sysfs. |
| 3 | **USB (dwc3) sin runtime PM** | `a600000.ssusb`: `runtime_status = active`, `power/control = on`. UDC `configured` (gadget `g1`, RNDIS + ACM, `console=ttyGS0`). Voto icc `xm_usb3_0` 240000/700000 y `gcc_usb30_prim_gdsc` en uso. | Con cable es lo esperado. Sin cable podría seguir votando (control = on). **Sin medir sin cable.** |
| 4 | **Cámara trasera encendida siempre** | `uke-camaras-lente.service` (`sleep infinity`, PID 2967) mantiene abierto `/dev/v4l-subdev28` (dw9714 `8-000c`). `8-0010` (OV13B10) y `8-000c` en runtime `active`; `camera_wide_avdd_ldo` y `pmr735a_l6`/`pmxr2230_l14`/`l20` encendidos; `cam_cc_titan_top_gdsc` `on` con `genpd:3:acb6000.isp` `active` (MMCX). El 22-oct ya se vio la ISP disparando IRQ suspendida con Megapixels colgado (BATERIA-SUSPENSION §2). | Mantiene MMCX y unos reguladores LDO. El `dw9714` apaga su regulador en el suspend del sistema, pero el sensor y el gdsc de la ISP no están verificados. Es secundario frente a #1 y #2. |
| 5 | WPSS (Wi-Fi) | `qcom_stats/wpss`: Count 6 y última entrada a los ~24 s del arranque. ADSP sí duerme (1,2 M entradas, 97 % del tiempo). `Power save: off` en `wlan0` (perfil Equilibrado). | Hipótesis: o WPSS no vuelve a su reposo o el firmware deja de actualizar el contador. Se mira después de #1 y #2. |
| 6 | Cmdline `clk_ignore_unused pd_ignore_unused regulator_ignore_unused` | `/proc/cmdline`. | Deja encendidos los relojes y reguladores que dejó el cargador de arranque. No impide CXSD por sí mismo, porque los relojes no votan RPMh, pero puede sumar en cuanto #1 y #2 se suelten. Para v8d. |

Descartados como causa principal:
- **APSS y clúster:** `cluster-pd` entra en su estado más profundo en s2idle (`idle_states`: S2 con `S2idle` 17228) y `apss` suma en cada suspensión.
- **Fuentes de despertar:** la suspensión de 24402 s solo la despertó la funda.
- **ADSP:** duerme el 97 % del tiempo.
- **sync_state de los clocks controllers:** ya se forzó el 25-oct y no cambió nada.

## 3. Por qué no se vio antes
El forzado del 25-oct (RAM-OPTIM §20) excluyó a propósito los reguladores RPMh, porque `ldob4` alimenta la PHY de UFS.
Por eso no tocó los `*lvl`, que son la causa #1. En las interconexiones puso `state_synced = 1`, pero el contador de
`icc_sync_state()` es global y llega a 12 de 14, así que el INT_MAX siguió ahí.

## 4. Experimento preparado (sin ejecutar: falta el OK del dueño)
> **26-oct, respuesta del dueño: «no».** Está usando la tablet; no hay OK para A1 ni A2. Mientras tanto, nada de `insmod`, ni `state_synced`, ni suspensiones forzadas. Se retoma cuando él lo diga.

Ficheros en `deploy/bateria/suspension-profunda/`:
- `src/uke_icc_sync.c` + `build.sh`. Es un módulo de 10 líneas que llama 2 veces a `icc_sync_state(NULL)`; el argumento no
  se usa. Está compilado contra `optim-ouke6/build9` con vermagic `7.2.9-senemos.1.4054.3-ouke8`, sha256
  `c2a05a25b850d5bcaf26737d8cb6fccfa772310a69b5d204909a560b5cc8c71c`. El clang 23.1.4 del PC difiere en la versión menor del
  23.1.3 del kernel, lo que no importa en un módulo sin estructuras.
- `soltar-votos.sh estado|icc|niveles`. Se ejecuta en la tablet, hace un paso por llamada y comprueba la salud (DSI,
  wlan0, Hyprland y errores en dmesg) después de cada paso. `estado` es solo lectura: a las 19:05 daba 39 nodos INT_MAX y
  `state_synced = 0` en los 4 niveles.

Orden propuesto, con turno de sistema, OK del dueño y la tablet **desenchufada** (≥ 30 %):

| Ciclo | Cambio | Medida | Qué se espera |
|---|---|---|---|
| A0 | ninguno (base) | `medir-s2idle.sh arm 900` + fila de `suspensiones.csv` | ~290 mW y cxsd/ddr +0 (ya medido, §23) |
| A1 | `soltar-votos.sh icc` | igual, 15 min | `ddr` > 0 si el proxy no lo impide; los nodos INT_MAX pasan de 39 a 0 |
| A2 | `soltar-votos.sh niveles` | igual, 15 min | `cxsd`/`aosd` > 0 y potencia ≪ 290 mW |
| A3 | parar `uke-camaras-lente` (y si hace falta, USB `power/control = auto`) | igual | lo que quede |

**Riesgo:** al soltar los votos, la DDR baja a lo que pidan los consumidores, y la CPU no vota ancho de banda porque
`soc:qcom,dcvs` no sonda. La pantalla sí vota (4,9 GB/s). Puede ir más lento con la pantalla encendida, haber underruns
o, en el peor caso, un cuelgue con CX a nivel bajo si algún reloj que dejó el cargador de arranque necesita más de lo
que se vota. **Todo es runtime: el reinicio lo deshace**, aunque un cuelgue obliga a pulsar el botón. No hay flash ni
cambios persistentes.

## 5. Arreglo de verdad (si A1/A2 confirman)
- **Kernel v8d:** añadir `qcom,cliffs-pcie_anoc` y `qcom,cliffs-nsp_noc` a `ignore_list` en `drivers/interconnect/core.c`, o
  bien proveedores vacíos en `qnoc-cliffs-usb`.
- **Kernel v8d o servicio:** soltar los proxy de los `*lvl` una vez arrancado el escritorio. Puede ser el mismo
  `printf 1` desde un servicio, o hacer que `qcom-proxy-consumer-uke` suelte el voto con un timeout como
  `fw_devlink.sync_state=timeout`. Otra opción es arrancar con `fw_devlink.sync_state=timeout`, pero eso afecta a todos
  los proveedores, también a `ldob4` (UFS), y requiere una medida aparte.
- Hasta que haya kernel, un servicio `uke-soltar-votos` (módulo + `printf 1`) que arranque después de `uke-boot-ok`.

## 6. Comandos usados (todos de lectura)
`cat /sys/kernel/debug/qcom_stats/*`, `pm_genpd_summary`, `interconnect_summary`, `regulator_summary`,
`/sys/bus/platform/devices/*/state_synced`, `find /proc/device-tree -name '#interconnect-cells'`, propiedades `qcom,*`
de los nodos `*lvl` del DT, `dmesg | grep 'sync_state() pending'`, runtime PM de cámara y USB, `fuser /dev/v4l-subdev*`,
`cluster-pd/idle_states`. No se leyó `clk_summary`, porque lee registros de los clock controllers (regla de no volcar MMIO).
Código: `kernel/pokes/optim-ouke6/linux-7.2.9/drivers/interconnect/{core.c:1194-1240,qcom/icc-rpmh.c:85-110,qcom/qnoc-cliffs-usb.c:686-708}`,
`drivers/regulator/{qcom-proxy-consumer-uke.c,qcom-rpmh-regulator-uke.c}`.

## 7. Riesgo de A2 analizado en el código (27-oct, sin tocar la tablet)
- **Los relojes de Linux votan su propio nivel.** `gcc-cliffs`, `gpucc-cliffs` y `uke-dispcc-votes` (dispcc) usan `vdd-class.c`:
  cada reloj preparado pide el nivel que corresponde a su frecuencia (`vdd_corner[]`: MIN_SVS … TURBO_L1) con
  `regulator_set_voltage` sobre los mismos `*_level`. Al soltar el proxy TURBO, CX y MX bajan al máximo de lo que pidan los
  relojes preparados. No caen a cero.
- **gcc ya tenía su propio proxy y se soltó sin problemas.** `gcc_cliffs_probe` hace `clk_vdd_proxy_vote` y `gcc_cliffs_sync_state`
  lo retira (`gcc-cliffs.c:3175` y `:3195`). Ese sync_state se forzó el 25-oct (RAM-OPTIM §20) y la salud se mantuvo. Es decir,
  la parte del voto de gcc ya se probó; lo que queda es el proxy del regulador.
- **Riesgo que queda:** los relojes que dejó encendidos el cargador de arranque y que Linux no prepara (`clk_ignore_unused`), y
  cualquier consumidor que encienda un raíl sin votar nivel. Si existe alguno, el fallo sería un cuelgue con la tablet despierta
  justo después del `printf 1`. Mitigación: hacerlo con cable y consola ACM leyendo, y un nivel cada vez (`soltar-votos.sh niveles`
  ya va de uno en uno con 15 s y comprobación de salud).
- **Aunque A2 salga bien, puede que cxsd no aparezca** si en s2idle sigue preparado algún reloj de gcc (UART del BT, I²C del táctil,
  UFS…), porque el voto de los relojes va al set de activo **y** al de sleep (`qcom,set = 3`). Cuando vuelva la tablet, la
  siguiente lectura es `clk_prepare_count`/`clk_enable_count` de debugfs, que son contadores de software y no leen registros (`clk.c:3812`).
  No leer `clk_rate` ni `clk_summary`, porque esos sí leen registros.
