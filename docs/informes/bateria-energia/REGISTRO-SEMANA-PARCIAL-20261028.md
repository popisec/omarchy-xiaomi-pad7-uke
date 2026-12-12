# Registro `semana-20261027`: análisis parcial (28-oct-2026 15:27)

> **Corrección 28-oct 16:00:** el análisis a fondo (`registro-semana-20261028/README.md`) corrige el punto 1: la **GPU sí**
> tiene enfriamiento enlazado; la CPU no, porque el DT de Xiaomi la enlaza a `qcom,thermal-pause` (sin driver en mainline). El hardware
> probablemente sí limita (IRQ `dcvsh`), pero el registrador no lo ve.

Copia en vivo (`deploy/registro/deploy.sh traer`, sin parar el experimento) analizada con
`deploy/registro/analiza-registro.py`. Periodo **27-oct 22:43 → 28-oct 15:26 (16,7 h)**: 1785 muestras rápidas (30 s),
178 lentas (5 min), 29 eventos, 3131 líneas de journal. Informe completo y gráfica en
`archivo/registro/semana-20261027-vivo-analisis/` (ignorado por git). **El experimento sigue en marcha.**

## Lo importante

1. **Temperatura sin freno: 100 °C y cero limitación.** Tras el reinicio, la compilación de `app-estudio` en la tablet llevó
   `cpu-2-0-1` (núcleo prime) a **99–100 °C entre 15:22 y 15:24**; en el periodo también hubo 94/92/90 °C en otros núcleos.
   Ningún dispositivo de enfriamiento se activó nunca (`cur_state` 0 en las 1785 muestras). Leído en la tablet (sysfs,
   solo lectura): las zonas de CPU tienen trips **pasivos** a 110/115/125 °C pero **ningún `cdevN` enlazado**: el kernel
   no limitaría la CPU a ninguna temperatura y no hay trip `critical`. Solo queda la protección del propio SoC (LMh en
   firmware), que no se ve desde Linux. **Hipótesis:** falta el `cooling-maps` en el DT de la uke. Para arreglarlo habría
   que tocar el DT, y eso es un ciclo de flash.
2. **Cuelgue a las 13:30:01, 107 min sin muestras.** Sin rastro en el kernel, sin OOM, tmáx 67 °C en los 5 min previos y
   3,6 GB libres. Lo reinició el dueño a las 15:16 (`pureason 0x80100`); entre medias la batería bajó del 85 % al 66 %, así que
   estuvo **colgada pero encendida** (el watchdog no actuó, R-42). En marcha a esa hora: `cargo build` de app-estudio
   (lanzado por SSH desde el PC a las 13:22). Detalle en NOTAS-2026-10 (15:16). La misma compilación, repetida tras el
   reinicio, terminó bien (binario 15:24:53): **causa sin aclarar**.
3. **Compilaciones en la tablet todo el día** (regla 6): `cc1plus` 4,5 GB a las 00:00, `rustc` 3,0 GB a las 02:26 y
   compilaciones de Rust/C++ a las 05:41, 06:01, 08:12, 08:32, 11:32, 11:52, 13:23 y 15:21. Coinciden con los peores
   momentos de memoria: **188 MB disponibles (08:34), 249 MB (06:15), 402 MB (11:34)**, zram lleno (4052 de 4095 MB a las 05:40)
   y un **OOM a las 00:13** que mató `steamwebhelper`.
4. **El SoC nunca entra en reposo profundo:** `cxsd`, `aosd` y `ddr` a 0 entradas en 16,7 h, y una sola suspensión (110 s,
   23:38). Con pantalla, **13,5 %/h (~7 h de autonomía)**, 4,4 W de media.
5. **Disco:** 18,9 GiB escritos en 16,7 h (**~27 GiB/día**), mucho para una tablet; probablemente lo escriben las
   compilaciones y el swap (sin desglosar).

## Otros datos

- CPU despierta: media 16,8 %, p95 43,9 %. GPU: 276 MHz de media, ocupación media 5 %.
- Lo que más CPU gasta: `python3` (3,95 CPU-h; el demonio táctil `uke-touchd`, ~20–30 % de un núcleo constante),
  `claude-desktop` (2,64 CPU-h, 1–1,8 GB RSS), Hyprland 2,2. El registrador: 0,2 % de un núcleo.
- Wi-Fi flojo: −76,5 dBm de media, peor −84; un corte en 178 muestras.
- Errores: `uke-gestos-captura.service` (usuario) caído todo el periodo; `quickshell` hizo core dump a las 23:04;
  `gpi-dma CH STOP timeout` (6); el WARNING del DPU de las 10:23 lo provocó mi lectura de debugfs (ver NOTAS 28-oct 10:15).
  El resto es ruido conocido (locale de Qt, `uke-notes` con `inotify /root`, avisos de overlay del DT al arrancar).

## Pendiente

- Decidir con el dueño: compilar fuera de la tablet (regla 6) y si se prepara un ciclo de DT para enlazar el enfriamiento.
- Al terminar la semana: análisis completo con el `.tar` final.
