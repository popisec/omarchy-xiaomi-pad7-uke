# Batería y suspensión (s2idle) — 22-oct-2026, sesión bateria-suspension

**Estado (CERRADO 22-oct 23:20):** arreglos desplegados y verificados; log permanente en marcha; `qcom_stats` funcionando sin flash. **Sin medidas sin cable**: el dueño las dejó para otro día (la tanda se canceló limpia: turnos libres, `notas-sync.timer` activo, sin inhibidor, sin unidades ni alarma RTC, `/run/uke-tanda.*` borrados). La tabla de W por perfil queda pendiente.

**Resumen de lo desplegado en la tablet:** refresco 120↔60 Hz por evento (regla udev arreglada) · `power_save` del WiFi por perfil (gancho NM) · `setpriv` en vez de `runuser` · perfil Ahorro 1/2/**5** min · micro a la base (se cierra sin uso) · `uke-bateria-log` `Restart=always` · gancho `uke-susp-log` → `/var/log/uke-bateria/suspensiones.csv` · módulo `uke_qcom_stats.ko` en `extra/` + `modules-load.d`. Revertir: `bateria/deploy.sh revert` (+ `rmmod uke_qcom_stats` y borrar el `.ko`; micro: `audio/pipewire/mic-abierta.sh --go` para volver a la variante).

## 1. Qué se hizo (commits `1cc6359`, `8ff0031`, `8cbc024` y el de este informe)
| Cambio | Evidencia |
|---|---|
| **Refresco por evento arreglado.** `90-uke-icl.rules` llamaba a `systemd-run --collector` (opción inexistente): el cambio 120↔60 Hz al enchufar/desenchufar **nunca se había ejecutado**. Ahora `--collect`. | Tablet 18:54: `systemd-run: unrecognized option '--collector'`; journal 16:01 y 18:46 `uke-refresco auto' failed with exit code 1`. Tras desplegar (19:44): `Started [systemd-run] /usr/local/bin/uke-refresco auto`, sin error. |
| **`power_save` del WiFi por perfil que sobrevive a NetworkManager.** Omarchy fija `wifi.powersave = 2` (`/etc/NetworkManager/conf.d/omarchy-wifi-powersave.conf`) y NM lo reaplica en cada conexión (p. ej. tras suspender): el perfil Ahorro estaba con `Power save: off`. Nuevo gancho `/etc/NetworkManager/dispatcher.d/90-uke-wifi-ps`. | 18:54 perfil `power-saver` con `Power save: off`; tras el gancho `on`. `comprobar-reanudacion.sh` lo verifica tras cada reanudación. |
| **`setpriv` en vez de `runuser`** en `uke-perfil`, `uke-refresco`, `uke-bateria-log` (este cada 60 s) y `medir-mic-ab.sh`. | Columna `hz` del log sigue saliendo (120) con setpriv; cambio 60→120 Hz manual OK. |
| **Log permanente** (petición del dueño): gancho `/usr/lib/systemd/system-sleep/uke-susp-log` → `/var/log/uke-bateria/suspensiones.csv`, una fila por suspensión (duración, Δcarga en µAh/h y mW, estado, IRQ que despertó, fuentes de despertar y IRQ durante la suspensión, `qcom_stats` si se carga). `uke-bateria-log` pasa a `Restart=always`. | Primera fila real 20:46→21:16 (1792 s). 4 filas a las 22:50. |
| **Tanda sin cable preparada** (`optimizacion/medidas/tanda-sin-cable.sh`): una sola desconexión para B1 (refresco), perfiles × {pantalla, carga fija, DPMS off}, WiFi PS A/B, táctil A/B, micro A/B y s2idle 30 min. Carga fija calibrada en la tablet (sha256 1 MiB: 0,99 ms núcleo medio a 1,4 GHz; 1,46 ms pequeño ⇒ K=12). `uke-s2idle-run.sh` anota fuentes de despertar e IRQ y activa `pm_debug_messages` durante la suspensión. `comprobar-reanudacion.sh` (solo lectura). selftest 29/29. | Arrancada a las 22:48 y parada por orden del dueño antes de desenchufar (CSV vacío). |

## 2. Suspensión: lo que se sabe (todo con cable; drenaje en s2idle sin medir)
- **s2idle aguanta sin despertares espurios con cable:** 17:35→18:46 (70 min, `PM: suspend entry (s2idle)` … `suspend exit`), y cuatro más por reposo/botón (20:46→21:16 1792 s; 203 s; 8 s; 3 s). `suspend_stats`: 0 fallos. Siempre la despertó el botón (`pm_wakeup_irq=120` = `pmic_pwrkey`).
- **Fuentes de despertar activas** (`power/wakeup=enabled`): pwrkey, RTC (pmk8550), `soc:uke-hall` (funda), `soc:gpio_key`, `qcom-battmgr-{usb,bat,wls}`, tsens0/1/2, `remoteproc-adsp`, `remoteproc-wpss`, `888000.qcom,qup_uart` (BT; el gancho `uke-bt-sleep` lo desactiva al suspender, `uke-bt.log` 16:53 lo confirma). `qcom-battmgr-bat` suma eventos durante la suspensión (7 en 30 min con carga) **sin** despertar la tablet: no hay que tocarlo.
- **IRQ durante la suspensión** (log nuevo): IPI «Function call» ~2/s, `glink-smem`/`ipcc` ~0,3/s, y `acb6000.isp_msm_csid0` 3103 cuentas en 30 min con Megapixels colgado ⇒ **una app de cámara abierta (o colgada) mantiene la ISP disparando incluso suspendida**; vigilarlo en el log de la semana.
- **Reanudación fiable:** `comprobar-reanudacion.sh` tras la de las 22:01: 10/10 PASA (WiFi NM 100 + IPv4, Tailscale Running, uke-touch y uke-touchd, uke-lapiz, PipeWire con sinks, BT encendido, power_save del perfil, refresco). Al volver, WiFi y Tailscale tardan 1–3 s (`network is unreachable` transitorio, normal). El lápiz BT (`Xiaomi Focus Pen`) reintenta conexión LE ~7 veces/h cuando no está: inocuo.
- **Funda (hall):** el journal no recoge nunca `Lid closed` desde el 18-oct (retención corta). Prueba con el dueño pendiente (aceptada, aplazada con la tanda).
- **Botón:** el arranque tras el modo carga dio `pureason=0x80011 pdreason=0x80` (19:05) — dato para B5.

## 3. Perfiles: qué cambia de verdad (análisis, sin medir hoy)
- Palancas que existen en este kernel: brillo tope, refresco (ahora sí por evento), governor/`scaling_max_freq` por clúster (no hay EPP: `qcom-cpufreq-hw`), devfreq de GPU (`kgsl` 255–950 MHz) y de UFS. **No hay devfreq de bus** (ni bwmon ni llcc expuestos): la palanca «bus» no existe sin kernel. `cpuidle` = `menu` (v7 trae `teo`).
- En reposo el governor no cambia nada (ya medido el 20-oct); las diferencias reales entre perfiles son: brillo tope (2,3 mW/paso), reposo/suspensión (Ahorro 1/2/10 min) y, desde hoy, el WiFi PS de Ahorro de verdad. La carga fija de la tanda es la que mostrará el efecto de los topes de CPU.
- `uke-touchd` (`--pen`) ya usa IRQ con `--idle-div 3` (60 frames/s en reposo): ~9 % de un núcleo pequeño con pantalla encendida. Cambiar su ritmo es de la sesión táctil; la tanda mide su coste (fase `tactil`, ahora con `systemctl kill -s STOP/CONT uke-touch.service`).
- Micro siempre abierto: con él el códec (rx/tx/va macro, soundwire, wcd939x) está en runtime `active` en reposo. Coste pendiente del A/B.

## 4. Incidente (18:58)
Esta sesión apagó la tablet por error: un `ssh … "sha256sum $(echo $LISTA)"` lanzado desde zsh envió la lista con saltos de línea y el bash remoto ejecutó cada ruta, entre ellas `/usr/local/bin/uke-apagar`. Rearrancó sola en modo carga (cable) y el dueño la recuperó con el botón (19:05). Lección en la memoria del proyecto: no interpolar listas en comandos ssh; pasar por stdin.

## 5. Para dentro de una semana (lo que hay que leer)
1. `/var/log/uke-bateria/suspensiones.csv`: filas con `estado_pre=Discharging` ⇒ **drenaje real en s2idle** (mW) y qué la despierta; buscar despertares que no sean `pmic_pwrkey`/RTC.
2. `/var/log/uke-bateria/AAAA-MM-DD.csv(.gz)` (cada 60 s; se comprimen a los 2 días, se borran a los 60): `uke-bateria-informe 7` y filtrar `estado=Discharging` por perfil/brillo/hz para la tabla W y %/h de uso real.
3. Si falta algo, la tanda: `UKE_TURNO=1 bash tanda-sin-cable.sh run` (turno exclusivo, parar `notas-sync.timer`, cerrar Megapixels).
Decisiones del dueño abiertas en `docs/dudas/DUDAS-BATERIA.md`.

## 6. Respuestas del dueño aplicadas (22-oct 23:00–23:10)
- Ahorro suspende a 5 min (1/2/5). Micro a la base: PCM de captura `closed` y códec `suspended` en reposo.
- **`qcom_stats` arreglado sin flash**: módulo propio `uke_qcom_stats.ko` con el compatible del DT de Xiaomi (`qcom,rpmh-stats-v4`), en `extra/` y en `modules-load.d`; `uke-susp-log` anota apss/aosd/cxsd/ddr (entradas y segundos, ticks de 19,2 MHz) por suspensión. **Hallazgo**: desde las 19:05, con varias suspensiones (todas con cable), **aosd = cxsd = ddr = 0** y APSS ~48 min acumulados ⇒ solo duerme la CPU; el SoC no llega a colapso de CX ni la DDR a su modo de bajo consumo (`ddr_stats`: estado 0xd0 durante todo el arranque). Con el USB conectado puede ser esperable (USB mantiene CX); **la semana de log sin cable dirá si es un problema real**. Si sigue a 0 sin cable, es el primer sospechoso del consumo en suspensión (votos de reloj/raíl retenidos: `*_ignore_unused`, display, etc.).

## 7. Pendiente (con su primer paso)
| # | Pendiente | Primer paso |
|---|---|---|
| 1 | **Consumo en s2idle sin cable** (hipótesis ≤0,3 W, sin verificar) y si el SoC llega a AOSD/CXSD sin cable | Leer `/var/log/uke-bateria/suspensiones.csv`, filas con `estado_pre=Discharging`: columnas `mW_aprox` y `qcom_stats` (`aosd`/`cxsd` > 0). Sin filas así ⇒ `UKE_TURNO=1 bash deploy/optimizacion/medidas/medir-s2idle.sh arm 1800` con la tablet desenchufada. |
| 2 | **Tabla W y %/h por perfil** (pantalla, carga fija, DPMS off) | Primero `uke-bateria-informe 7` filtrando `estado=Discharging`; lo que falte, con la tanda: turno exclusivo, parar `notas-sync.timer`, cerrar Megapixels, `UKE_TURNO=1 bash tanda-sin-cable.sh run "perfiles wifi tactil"` y desenchufar cuando lo pida. |
| 3 | **B1: refresco al desenchufar** (arreglado, sin probar en batería real) | Desenchufar y `ssh … hyprctl monitors -j` (o la fase `refresco` de la tanda): debe pasar a 60 Hz en <15 s. |
| 4 | **Prueba de la funda** (cerrar 1 min, abrir) | Con el dueño delante: cerrar/abrir y `bash deploy/optimizacion/medidas/comprobar-reanudacion.sh` (debe dar 10/10 y `Lid closed` en el journal). |
| 5 | Si aosd/cxsd siguen a 0 sin cable: **qué impide el colapso de CX** | `cat /sys/kernel/debug/qcom_stats/*` antes/después de una suspensión sin cable y revisar votos (`/sys/kernel/debug/interconnect`, `clk_summary` sin volcar MMIO, raíles `*_ignore_unused` de la cmdline). Hipótesis, sin evidencia aún. |
| 6 | Coste de `uke-touchd` y del WiFi PS | Fases `tactil` y `wifi` de la tanda. |
| 7 | Chasquido del micro tras volver a la base | Si el dueño lo nota, decidir con la sesión de audio (la variante sigue en `mic-abierta.sh`). |
