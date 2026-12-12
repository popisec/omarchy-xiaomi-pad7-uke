# Energía, batería y reposo — registro `semana-20261027` (parcial, 27-oct 22:43 → 28-oct 15:26)

Medido el 28-oct-2026 ~15:35 sobre la copia en vivo + lecturas SSH de solo lectura en la tablet (sin debugfs, sin escrituras).
Scripts de análisis (stdlib, sin pandas): `.../scratchpad/registro/an1.py … an5.py`; journal de hypridle extraído a `.../registro/hyp.txt`
(`journalctl -b -1 -t hypridle -t uke-suspender -t uke-idle-guard`, el journal del arranque anterior sí está entero).
Datos en `.../registro/datos/semana-20261027/`. Convención: capacidad 8,85 Ah ≈ **34 Wh** (nominal ~3,85 V).

Lo ya conocido y NO repetido aquí: causa raíz de la cafeína/hypridle (SUSPEND-CAFEINA-20261026), proxies de CX/MX/MMCX/MXC a TURBO e `icc_sync_state` 12/14
(SUSPENSION-PROFUNDA-20261026), la medida de suelo del 20/21/27-oct (NOTAS-2026-10: DPMS off despierta 0,72–0,93 W; pantalla 5 %/60 Hz ≈ 2,0 W; WiFi asociada 0,36 W;
backlight ≈ 0,04 W por punto; 120 Hz +0,45 W; perfiles CPU/GPU «n.s. en reposo»).

---

## 1. Hallazgos verificados

### 1.1 Convenciones de signo y carga (rapido-*.jsonl, campo `bat`)
- `i_a` y `w` son **positivos descargando y negativos cargando** (V·I del lado batería). Prueba: 28-oct 02:15–03:48, `Charging`, `i_a` −4,6…−5,1 A,
  `w` −18…−22 W, `pct` 36,4→100 en 1,55 h (≈ 41 %/h × 8,85 Ah ≈ 3,6 A medio, coherente).
- Carga real ≈ **20 W** en batería (4,0–4,4 V × 4,6–5,1 A) con taper desde ~87 %: 87,9→98,5 % a −8 W, →100 % a −3 W (Full a las 03:48).
  La CV es 4,45 V (`voltage_max` 4,48 V).
- **`usb_tipo = "SDP"` es mentira**: durante esos 20 W la etiqueta decía SDP (500 mA / 5 V = 2,5 W máx). Ahora mismo `qcom-battmgr-usb`
  da `usb_type [SDP]`, `current_max 500000`, `voltage_max 5000000`, online=1, y a la vez `qcom-battmgr-bat` carga a ~ −0,2…−0,5 A, o sea el campo no se actualiza
  con la negociación real (glink/battmgr). No fiarse de él para decidir potencia de entrada.
- **Ahora (15:16–15:35) está «Charging» pero con `i_a` +0,96 A de media (descarga neta)**: el 65,8 → 63,5 % en 10 min con `usb` conectado (tráfico `usb0` RNDIS visible en
  `red.usb0`). Hipótesis: está enchufada a un puerto del PC (~2,5 W) y compilando/ejecutando, así que no repone lo que gasta.
- Estado «Full» 03:48–09:58 (6,2 h): `pct` 100→95,5, `w` +0,63 W, pantalla al 1 %: con cargador la carga del sistema la cubre la entrada, la batería casi no se toca;
  luego recarga 95,5→100 % (09:58–10:38). No hay `charge_control_end_threshold` en sysfs (`ls /sys/class/power_supply/qcom-battmgr-bat` = capacity, charge_*, health, state_of_health…): **sin límite de carga**.
  Salud: `state_of_health 100`, `cycle_count 96`, `internal_resistance 68698`.

### 1.2 Presupuesto con pantalla (Discharging, dpms On; 603 muestras, 5,0 h)
Ventanas limpias de descarga (de `charge_uah`): 22:44–02:15 = 89,5→36,5 % en 3,52 h = **15,0 %/h** (4,7 W de media; brillo 50 %, CPU 5–29 %);
11:57–13:30 = 100→84,8 % en 1,55 h = **9,8 %/h** (4,0 W; brillo 40 %). Ponderado: 68,2 pt / 5,07 h = **13,5 %/h** ≈ 4,4 W ≈ **7,7 h**.
La diferencia entre ventanas (0,7 W) = ~10 puntos de brillo (0,45 W) + carga de CPU (chromium/steam, claude-desktop, kswapd, compilaciones).

Consumo en «reposo con pantalla encendida» (CPU total 3–6 %, perfil balanced, 60 Hz):

| brillo | W (media / mediana / p10–p90) | n |
|---|---|---|
| 38–42 % | 3,54 / 3,48 / 3,40–3,69 | 97 |
| 48–52 % | 4,13 / 3,98 / 3,85–4,42 | 203 |

→ **≈ 0,04–0,06 W por punto de brillo** (OLS con brillo+CPU+GPU, 570 muestras: `W = 1,28 + 0,049·brillo% + 0,064·CPU% + 0,039·GPU(100 MHz)`, R² 0,68;
el rango de brillo observado es estrecho, 40–50 %, así que la pendiente se apoya en las medidas del 20-oct: 2,3 mW/«paso», 50 % = +2,0 W).
Confirmación cruzada independiente: el cuelgue 13:30→15:16 (kernel vivo, CPU ociosa, pantalla congelada ~40 %): 84,85→65,83 % en 1,78 h = 10,7 %/h ≈ **3,6 W**; igual al 3,5 W de «reposo al 40 %».
Escalera con CPU: 3–6 % → 4,1 W; 10–20 % → 4,6 W; 20–40 % → 5,7 W; >40 % → 6,5–8,5 W (≈ **0,8 W por «núcleo equivalente» ocupado**, de la pendiente 0,064 W/% de 8 núcleos).

**Dónde van los 4,4 W (media, brillo 46 %, 60 Hz)** — combina esta medida con el suelo del 21/27-oct:

| bloque | W | % | origen |
|---|---|---|---|
| suelo despierto, pantalla apagada (SoC+DDR+WiFi 0,36+reguladores) | ~0,8 (0,72–0,93) | 18 % | medido 21-oct y 27-oct 10:14–10:39 |
| panel encendido + pipeline DSI/DPU + táctil (con 5 % de backlight) | ~1,2 (2,0 − 0,8) | 27 % | medido: 5 %/60 Hz = 1,97–2,0 W |
| backlight de 5 → 46 % | ~1,65 | 38 % | 0,04 W/pt, medido hoy y el 20-oct |
| CPU/GPU por encima de reposo (compilaciones, claude-desktop, Hyprland, touchd) | ~0,55 | 12 % | modelo reposo 3,87 W vs 4,4 W reales |

**El display (encendido + brillo) es ≈ 65–70 % del consumo con pantalla; el SoC despierto, el 18 %.** Energía sobre el modelo de reposo (2,0 W + 0,045 W/pt):
3,0 Wh de 22,2 Wh descargados (13 %); de ellos 1,6 Wh (7 %) en solo 0,58 h con CPU ≥ 20 % (compilaciones).
- GPU: 276 MHz de media, 255 MHz el 64 % del tiempo (devfreq_gpu_ms, 13:18), `gpu_busy_pct` ≈ 0,7 % en reposo: **despreciable** (coef. 0,039 W/100 MHz sobre un rango que casi no se usa).
- **Perfil**: no hay ni una muestra de `power-saver` en batería (todo `power-saver` fue con cargador: 264 muestras Charging + 896 Full) y solo 15 de `performance` (el primer minuto, brillo 81 %, 9 W).
  Los perfiles **no se pueden comparar** con estos datos. El único efecto probado de `power-saver` es `BRILLO_MAX=25` (`deploy/bateria/root/etc/uke/perfiles.conf`) frente a 50 % en balanced y sin tope en performance:
  25 pt × 0,04 ≈ **1,0 W** (estimación, no medida en batería). El cap de 50 % se nota: el brillo medio en batería fue 46 %.
- Wi-Fi: −76,5 dBm de media (5 GHz RED-EJEMPLO-3, rx 51 Mbit/s); `WIFI_PS=off` en balanced. El 20-oct `power_save on` fue «n.s.»; no se midió aquí.
- Refresco: 60 Hz en batería; el 120 Hz solo con cargador.

### 1.3 Por qué casi no hay suspensiones (hypridle, journal -b -1, 27-oct 22:41 → 28-oct 13:28)
- Suspendida **112 s en 16,7 h** (23:38, 110 s; otra de 2 s a las 08:28:04): 0,2 % del tiempo. `suspend_stats/success` = 0 en el arranque actual.
- **Todos los disparos de hypridle que llegaron a ejecutarse fueron vetados por la cafeína**: de 233 `Idled`, 89 los ignoró hypridle por `Inhibit locks: 1` (SSH, ver abajo) y los otros **144 =
  87 «atenuar» + 48 «DPMS off» + 9 «suspender», todos con `uke-suspender: cafeina activa: no se ejecuta…`**. Ni un solo disparo útil en 14,7 h (`grep -c 'cafeina activa' hyp.txt`).
  La cafeína (inhibidor `serpbar-cafeina`, `--what=sleep`) está activa **también ahora**, 1324 s después del arranque de las 15:16 → persiste a través de reinicios (no hay `manualInhibit` en
  `/home/omarchy/.config/omarchy/shell.json`; la fuente del estado, `Config.rawSettings.idle.manualInhibit` en `Bar.qml:82-87`, no se localizó; sin `caffeineEndTime` no caduca).
- **`uke-idle-guard` frena `idle` + `sleep` mientras haya cualquier conexión establecida al puerto 22** (`/usr/local/bin/uke-idle-guard`): **6 h 29 min de 14 h 39** (44 %) con `Inhibit locks ≥ 1`;
  hay 3 conexiones desde 100.64.0.10 ahora mismo y docenas de sesiones `root` por minuto en `hyp.txt`. Tramos largos: 22:42–23:22, 02:48–03:13, 06:22–06:53, 08:36–09:37, 11:32–12:00 + el que acabó en el cuelgue (13:20 →).
  Por diseño, `idle` apaga el dim y el DPMS aunque el SSH esté parado. Hoy hay además inhibidores `sleep:idle` ad hoc (`d15`, «prueba», `sleep 10800`) y, según NOTAS 27-oct, «compilando app-estudio».
- **Uso real**: hypridle contó 136 episodios de inactividad ≥ 2 min = **5,2 h de 14,7 h** (1,9 h con SSH, 3,35 h solo cafeína); el más largo 22,8 min, solo 2 superaron 20 min. Con la tablet en descarga (4,85 h) solo **0,78 h** fueron inactividad ≥ 3 min
  (media 5,3 W ahí: llevaban compilaciones). Es decir, aun sin cafeína ni SSH, la regla de 15 min habría suspendido como mucho 1–2 veces: **esta semana el reposo lo dicta el uso, no el cierre del reposo.**
  Si DPMS off a los 3 min hubiera funcionado en esos tramos: **3,0 Wh de 21,2 Wh (≈ 14 % de la descarga, ≈ +1 h)**; suspender a los 15 min añadiría solo 0,2 Wh más.
- No hay `wakeup_sources` problemáticos (`wakeups`: battmgr 15–16 eventos, rtc 31; el máximo `total_ms` 178). El suspend de 110 s se cortó por 120 IRQ; no hay fallos (`failed_* = 0`).
- `mem_sleep` = `s2idle [deep]` (el kernel pone `deep` por defecto; `sleep.conf.d/10-uke-s2idle.conf` fuerza `MemorySleepMode=s2idle` en systemd; `deep` no está probado). Todas las suspensiones han sido `PM: suspend entry (s2idle)`.

### 1.4 Por qué no hay reposo profundo (qcom_stats, última muestra antes del cuelgue, uptime 57 439 s)
- `ddr [0,0]`, `cxsd [0,0]`, `aosd [0,0]`, `wpss [6]` (último hace ~24 s del arranque), `adsp 749 338 entradas` (el ADSP sí duerme), `apss 5`.
- **DDR: 99,98 % del tiempo a 4224 MHz** (`ddr_stats`: 1 102 856 448 000 de 1 103 031 096 587 ticks en `DDR Freq 4224Mhz`; 3187 MHz 0,01 %, 200 MHz 0,003 %). La DDR no hace DVFS: consistente con el INT_MAX en los 39 nodos icc
  (SUSPENSION-PROFUNDA §2 #2; ahora `state_synced` sigue a 0 en `cxlvl`, `mxlvl`, `mmcxlvl`, `mxclvl`, `1400000/1600000/1700000.interconnect`, leído en sysfs). Esto es nuevo respecto a SUSPENSION-PROFUNDA:
  **el voto no solo impide dormir, también deja la DDR de LPDDR5X a máxima frecuencia durante todo el uso con pantalla.** Reguladores de nivel: `pm_v6c_s1_level use=5`, `pm_v8_s8_level use=6`, etc. enabled.
- 26 reguladores habilitados en la muestra final (`regs`): `camera_wide_avdd_ldo`, `pmr735a_l6`, `pmxr2230_l14/l20` (cámara trasera), `display_panel_vsp/vsn`, gdsc UFS/USB, niveles cx/mx/mmcx/mxc.
  **`uke-camaras-lente.service` está `active`** (PID 2723 `sleep infinity`, mantiene abierto `/dev/v4l-subdev28`): `8-0010` y `8-000c` en runtime `active` (comprobado ahora). No hay medida de su coste: `deploy/optimizacion/ab-lente-wifi.sh` lo mide (A/B) pero no hay resultado en NOTAS.
- Residencias de CPU (cpuidle, acumulado 57 439 s): cluster plata (cpu0–2): WFI 74 % / 60 % / 58 %, estado de cluster solo 0 % (cpu0) y 9–11 % (cpu1/2); medios/prime: estado de cluster 50–78 % (cpu7 77,6 %). **El cluster plata casi nunca se apaga**:
  todas las IRQ de dispositivo caen en CPU0 (`/proc/interrupts`: gpi-dma, uke-touch, ufshcd, msm-kms, ce2, dwc3, gpu-irq solo en CPU0; `irqaffinity=0-2`) y cpu0 está ocupada el 26 %.
  cpufreq (tiempo): policy7 78 % a 480 MHz, policy3 70 % a 480 MHz, policy0 47 % a 441 MHz.
- **IRQ medias del periodo** (lento-*, 178 muestras): `arch_timer` 1614/s (≈ 200/s por núcleo, incluso en la ventana más tranquila 00:45–01:40: 1130/s), `IPI1 Function call` 840/s (tranquila: 210/s),
  `gpi-dma` 122/s, **`uke-touch` 120/s constantes**, `msm-kms` 96/s (4/s en reposo; los 96 son actividad/120 Hz con cargador), `IPI0` 89/s, `ce2` 43/s (inexplicado; motor criptográfico), `gpu-irq` 37, `dwc3` 34 (RNDIS), `ufshcd` 21,
  `DP_EXT_IRQ` (datapath ath11k) ≈ 70/s sumando 6 líneas. `kernel_cmdline` incluye `rcupdate.rcu_expedited=1`, `sched_pelt_multiplier=4`, `rcu_nocbs=0-7`, `clk_ignore_unused pd_ignore_unused regulator_ignore_unused`.
  El 20-oct se midió que `rcu_expedited` era «n.s.» en consumo; no se midió en frecuencia de IPI.

### 1.5 El demonio táctil (`uke-touchd`): +20 % de núcleo desde el 28-oct 00:14
- Está en la tablet como `python3 -u /usr/local/share/uke/tactil/uke-touchd-pen.py --pen` (drop-in `pen.conf`, PID 1556; con `UKE_TOUCH_THR=300,210` de `umbral.conf` desde el 28-oct 00:14). Fuente: `deploy/tactil/uke-touchd.py` (`--idle-div 3` por defecto, `--hold-ms 500`) y `deploy/tactil/thp_algo.py` (`quick_idle_raw`, `quick_idle`).
- Procesa **60 frames/s** (1800 por 30 s, **todos «reposo rápido»**, journal en vivo 15:32–15:34) mientras el chip lanza ~180/s (IRQ 120/s medidas: 120 `uke-touch` + 122 `gpi-dma`, una transferencia SPI de 4864 B por frame; no se puede dormir el chip sin perder el táctil).
- CPU `python3` (proc_cpu_pct, 5 min): **0,2–6 % hasta las 00:15 (≈ 6 %, el número del README «10 %/3,4 %»); 24–34 % de 00:25 en adelante**, estable durante 14 h (promedio 26,6 % de un núcleo = 3,95 CPU-h, 1.º del periodo). El salto
  coincide con el despliegue de 00:00–00:14 (commits `1aba9a3c` «prefiltro de reposo arreglado: `min(base)` + comprobación nodo a nodo», `4a4e0889`, `01701b77`). El prefiltro sigue marcando todo como reposo, así que el coste extra es del propio camino de reposo/diagnóstico,
  no de procesar dedos.
- Energía: ≈ 0,8 W/núcleo-equivalente × 0,2 de núcleo extra ≈ **0,15–0,2 W (3–4 %)** + mantiene a cpu0 sin cluster-off (inferencia). Con pantalla apagada: el chip debería callar (por `touch_reset_state`), pero NOTAS 27-oct 17:00 vio el táctil a 67 IRQ/s con DPMS «off» registrado y sin ejecutar (cafeína).

### 1.6 Otros
- Por proceso (CPU-h, 14,9 h): `python3` 3,95 · `claude-desktop` 2,64 (picos de 85–125 % de un núcleo 02:06–03:45, RSS 1–1,8 GB) · `Hyprland` 2,23 · `rustc` 0,50 · `tailscaled` 0,39 (2,6 % de un núcleo) · `quickshell` 0,37. Suma de usuario ≈ 0,35 W.
- Temperatura sin freno hasta 100 °C: ya reportado en el informe parcial; aumenta fuga/leakage, no cuantificable aquí.
- La compilación en la tablet coincide con el pico de consumo (≥ 20 % CPU: 7 % de la energía de la descarga en 0,58 h).
- Brillo de la pantalla durante «Full»: 1 % constante 6 h con la pantalla encendida y la UI estática (ver 3.F: riesgo de retención en OLED, hipótesis).

---

## 2. Hipótesis (no verificadas)

1. **H1 – DDR a 4224 MHz + CX/MX en TURBO cuestan ~0,2–0,5 W despiertos.** Base: A1 (soltar icc, 27-oct 10:14) dio 0,72 W frente a 0,93 W de referencia v7 (una ventana de 25 min, otro kernel); sin repetir. El mecanismo (votos máximos) está probado; el vatiaje no.
2. **H2 – El cluster plata no se apaga** por las IRQ en CPU0 + touchd a 60 Hz + 200 timers/s por núcleo; coste ~0,1–0,3 W. No hay medida ni experimento.
3. **H3 – `rcu_expedited=1` y/o `sched_pelt_multiplier=4` inflan `arch_timer`/IPI1** (840/s; 210/s en reposo profundo del sistema). No se cuantificó; el A/B de energía de rcu_expedited ya dio «n.s.».
4. **H4 – Lo de 100 °C sin throttling** (sin `cooling-maps`): efecto de potencia desconocido.
5. **H5 – «SDP» y la carga**: la etiqueta SDP de `qcom-battmgr-usb` no sigue la negociación; ahora estaría en un puerto de 500 mA del PC (sin comprobar el cable/cargador).
6. **H6 – El regreso de la regresión del táctil lo causó** el prefiltro `min(base)` de `thp_algo.py` (6 % → 27 %); falta un `perf`/`py-spy` o `time` por frame (~2,5 ms/frame frente a 0,6 ms antes).
7. **H7 – La cafeína persiste tras el reinicio** (estaba activa 22 min tras el arranque de las 15:16); puede haberla activado el dueño al volver. Mirar `Config.rawSettings.idle`.
8. **H8 – `uke-camaras-lente` cuesta ~0,02–0,08 W** (reguladores LDO de cámara + dw9714); solo estimación.
9. **H9 – Las pruebas con uinput/toques sintéticos del agente reinician el contador de inactividad** y explican parte de los 84 % de «uso» (hypridle ve inactividad real = 5,2 h). Sin verificar.

---

## 3. Mejoras propuestas (ordenadas por horas ganadas / riesgo)

Referencia: 34 Wh, 4,4 W medios → **7,7 h**. Gano en horas = 34/(4,4 − ΔW) − 7,7. Las ganancias marcadas **[M]** salen de una medida de esta semana o de una pendiente medida; **[E]** son estimaciones.

| # | Cambio | Dónde | ΔW / efecto | Horas | Riesgo |
|---|---|---|---|---|---|
| **A** | **Bajar el tope de brillo en batería**: `P_equilibrado_BRILLO_MAX` 50 → 35 (y `power-saver` 25 → ya está; comprobar que `power-saver` en batería se usa) | `/etc/uke/perfiles.conf` (`deploy/bateria/root/etc/uke/perfiles.conf`), lo aplica `uke-perfil` | −0,6…−0,9 W **[M]** (0,04–0,06 W/pt) | +1,2 … +2,0 h (7,7 → 8,9–9,7 h) | Ninguno técnico; usabilidad con sol. |
| **B** | **Pasar a `power-saver` con la tablet descargando y sin cargador** (automático por udev/`uke-refresco`-style) | `uke-perfil` | `BRILLO_MAX=25` ≈ −1,0 W **[E]** sobre balanced; WIFI_PS on y tope de frecuencias | +2 h **[E]**, sin medir en batería | Bajo; hace falta una prueba de 1 h en batería real (nunca se ha hecho). |
| **C** | **Hacer efectivo el reposo con pantalla**: (1) `uke-idle-guard` no debe usar `idle` (`--what=sleep`) y `uke-suspender` debe comprobar «SSH establecido / inhibidores `uke-critico-*`» antes de `systemctl suspend` (la regla polkit `suspend-ignore-inhibit` ya lo ignora); (2) separar la cafeína en dos interruptores («no suspender» ≠ «pantalla siempre encendida»), o dejar que la pantalla se apague con cafeína tras N min | `deploy/bateria/root/usr/local/bin/uke-idle-guard`, `uke-suspender`; `Bar.qml:82-96`; `/etc/uke/hypridle-*.conf` | 3,0 Wh de 21,2 Wh **[M, con el uso de esta semana]** ≈ 14 % | +1,1 h en descarga; mucho más si se queda apoyada (cada hora con pantalla off = −3 W) | Bajo/medio: **contradice la orden del dueño del 27-oct** («con cafeína la pantalla tampoco se apaga»). Decidirlo con él; el SSH-guard sí es independiente. |
| **D** | **Arreglar la regresión del táctil (6 → 27 % de núcleo)**: perfilar `thp_algo.quick_idle_raw` + camino de lectura SPI; opciones sin riesgo: `--idle-div 6` (30 Hz en reposo, +≤16 ms al primer toque) | `deploy/tactil/thp_algo.py`, `uke-touchd.py`, drop-in `pen.conf` | −0,15…−0,2 W **[E]** (3–4 %) | +0,3 h | Bajo; verificar con `test_reposo.py` y `thp_validate.py --fast` (1224/4/1). |
| **E** | **Compilar fuera de la tablet** (regla 6 de AGENTS) y no mantenerla ocupada con builds en batería | proceso | ≥ 1,6 Wh de 22,2 Wh en 0,58 h **[M]** (7 %) y se evita el cuelgue 13:30 | +0,5 h con builds | Ninguno. |
| **F** | **Límite de carga/retención**: ahora 6 h en 100 % (4,45 V) tras la carga; no hay `charge_control_end_threshold`. Solo comprobar si battmgr lo permite (`charge_type`, `charge_control_*` por glink); si no, aceptarlo | kernel/battmgr; no es de efecto inmediato | 0 en autonomía; mejora el envejecimiento (cycles 96, SoH 100 %) | 0 h | Medio (ciclo de kernel). Aparte: pantalla estática encendida 6 h al 1 % en OLED → riesgo de retención **[H]**; DPMS off tras 3 min lo evita. |
| **G** | **Soltar votos** (A1 `uke_icc_sync` / A2 `*lvl` + `fw_devlink`) — la DDR deja de estar fija a 4224 MHz | `deploy/bateria/suspension-profunda/soltar-votos.sh`; fix definitivo en `icc` (`pcie_anoc`, `nsp_noc`) del kernel v8d+ | −0,2 W despierto (A1, **[H1]**) y la puerta a cxsd/ddr en s2idle (290 → ≪ 100 mW) | +0,4 h con pantalla; en reposo, de 4,7 días a semanas | **Medio-alto**: la tablet se colgó 71 min después de cargar `uke_icc_sync` (27-oct 10:39, sin explicar; `icc_core.uke_sync_nodrv=N` hasta entonces); el dueño dijo «no» el 26-oct. Hacer con consola ACM leyendo y cable. |
| **H** | **Parar `uke-camaras-lente.service` cuando no se usa la cámara** (arrancarlo bajo demanda desde Megapixels) | `systemctl stop uke-camaras-lente` (turno `sistema`); ya existe `deploy/optimizacion/ab-lente-wifi.sh` para medirlo | 0,02–0,08 W **[H8]** | +0,1 h | Bajo y reversible; primero medir con el script A/B. |
| **I** | Subir la afinidad de IRQ para que el cluster plata duerma (mover gpi-dma/uke-touch/ufshcd/ce2 entre cpu0–2 no sirve; probar el cluster plata solo para IRQ y que python/touchd quede fuera) y A/B de `rcu_expedited`/`sched_pelt_multiplier` | cmdline (flash) y `smp_affinity` (runtime) | desconocido **[H2, H3]** | ? | Cmdline = ciclo de flash; `smp_affinity` solo es runtime y reversible. |

Orden recomendado: **A → B (medir) → D → C(1: SSH-guard sin `idle`) → E → H → C(2: decisión del dueño) → G (cuando el dueño lo autorice) → I/F**.
Resumen de efecto combinado conservador: A+B(sin duplicar) + D + C ≈ −1,3…−2,0 W → **~11–14 h** con pantalla en uso, partiendo de 7,7 h; el 90 % viene del display, no del SoC.

### Observación sobre medidas aún faltantes (para cerrar hipótesis)
1. Una hora en batería con `power-saver` y brillo 25 % (los 4 perfiles no se compararon nunca descargando).
2. Medición de `uke-camaras-lente` y de `rcu_expedited` (IPI/s con `/proc/interrupts` diferencial, 30 s, ambas lecturas seguras).
3. Registrar los inhibidores en `uke-registro` (`systemd-inhibit --list` cada 5 min) y `dpms=Off` real: ahora el campo `dpms` fue `On` en las 1785 muestras, y no se puede separar «cafeína» de «SSH» sin reconstruir desde hypridle.
