# Registro `semana-20261027`: análisis a fondo (28-oct-2026, 16,7 h)

Cuatro subagentes (Sonnet) analizaron la copia en vivo del registro semanal (27-oct 22:43 → 28-oct 15:26) sin pararlo,
con lecturas de la tablet por SSH (nada de debugfs ni escrituras). Sus informes completos, con la evidencia de cada
afirmación, están junto a este fichero: `termico.md`, `energia.md`, `memoria-disco.md` y `errores.md`. La gestora comprobó
en la tablet las afirmaciones clave (marcadas ✔). **El experimento sigue grabando.**

## Lo que hay que saber

1. **La tablet se cuelga en silencio y nada la recupera ni deja rastro.** No hay watchdog armado ✔ (`RuntimeWatchdogUSec=0`;
   `/dev/watchdog0` es `gunyah-wdt`, sin abrir) y `ramoops` no guarda pánicos ✔ (`record_size=0`). El cuelgue de hoy (13:30) **no es
   el primero**: el 27-oct a las 10:39 hubo otro igual, con la CPU al 2 %. Por eso la compilación no es una causa probable. La
   consola ACM es lo único que podría capturar el siguiente.
2. **La CPU no tiene enfriamiento desde Linux.** El DT que arranca es el de Xiaomi y sus `cooling-maps` de CPU apuntan a
   `qcom,thermal-pause` ✔ (driver de Android que mainline no tiene), así que no queda nada enlazado. La GPU **sí** está enlazada ✔
   (lo contrario de lo que decía el análisis parcial). Probablemente el hardware limita igualmente: las IRQ `dcvsh` se dispararon
   972 y 301 veces ✔. El registrador no lo ve porque lee `scaling_cur_freq`. Pico: 100 °C en el núcleo prime a las 15:22, con el perfil Rendimiento.
3. **Regresión del táctil, el mayor consumidor de CPU.** Desde el umbral 300,210 del 28-oct 00:14 (commit 01701b77),
   `uke-touchd-pen.py` pasó del 6 % de un núcleo al 25–36 % ✔. Con ese umbral el filtro rápido de reposo deja de actuar ✔
   («pico en reposo -») y recorre los 2400 nodos en Python a 60 Hz.
4. **Compilaciones en la tablet: 13 pasadas en 16,7 h** (7 de `cargo build` de app-estudio y 6 de `makepkg` de uke-notes con 10
   `cc1plus` a la vez), lanzadas por SSH como root desde el PC. Causaron todo lo siguiente: el OOM de las 00:13, los 8
   Firefox que mató earlyoom (06:15 y 11:35), los 188 MB libres y el **57 % de las escrituras** a disco.
5. **Batería: casi todo es la pantalla.** Con pantalla, 4,4 W de media (unas 7,7 h). El panel y el brillo son el 65–70 %. La
   tablet no suspendió en todo el periodo: la cafeína y el guardián de SSH vetaron los 233 avisos de inactividad. La DDR está
   el 99,98 % del tiempo a 4224 MHz, así que no hay reposo profundo.
6. **Disco: ~27 GiB/día.** 57 % compilaciones; el suelo en reposo (156 MiB/h) sale probablemente de Nextcloud cada 3 min
   (hipótesis). La UFS está al 0–10 % de vida gastada: no corre prisa.

## Mejoras propuestas (ordenadas por beneficio/riesgo; nada aplicado)

| # | Mejora | Ganancia | Riesgo | Quién decide |
|---|---|---|---|---|
| 1 | **No compilar en la tablet** (PC con sysroot o qemu-user); si hace falta, `user-0.slice` con `MemoryMax=3500M` y `CPUQuota=400%`, y `-j3` en el cmake de uke-notes | quita los OOM, el 57 % de escrituras y los 100 °C | nulo | dueño (afecta a las sesiones del tutor) |
| 2 | **Arreglar el táctil:** volver a 600,420 o `--idle-div`, o el prefiltro con `any(map(operator.ge, …))` (−40 %, medido) | 20–30 % de un núcleo, ~0,2 W | bajo | sesión lápiz/dedo |
| 3 | **Brillo máximo en Equilibrado 50 → 35** (`/etc/uke/perfiles.conf`) | +1,2–2 h | nulo | dueño |
| 4 | **Sonda externa de cuelgues** desde el PC (ping/ssh cada 5 s) y apuntar qué se ve en pantalla | distingue «kernel muerto» de «E/S atascada» | nulo | — |
| 5 | **Mejoras del registrador:** `cpuinfo_cur_freq` y `dcvsh`, `write_bytes` por proceso, journal en streaming, inhibidores reales y DPMS | la próxima semana se verá el throttling y quién escribe | nulo | — |
| 6 | `power-saver` automático en batería | ~1 W (estimado, nunca medido) | bajo | dueño |
| 7 | Nextcloud cada 15 min o por `.path` | −2,2 GiB/día | nulo | dueño |
| 8 | Que el guardián de SSH no bloquee `idle`, solo `sleep` | +1 h | bajo | dueño (la cafeína es orden suya del 27-oct) |
| 9 | Demonio provisional `uke-termico` (limitar cpufreq a partir de 85 °C) | protección térmica sin flash | bajo-medio (persistencia sin probar) | dueño |
| 10 | Probar `gunyah-wdt` (turno, ACM, cargador) | se reinicia solo si se cuelga | medio (R-42: bucle de reinicios) | dueño |
| 11 | **En el próximo flash:** `cooling-maps` de CPU a cpufreq (prime 85/95/105 °C), lockup/hung-task con panic, `record_size` en ramoops | arreglo de verdad | medio (ciclo de flash con gates) | dueño |

## Pendiente de medir o de saber

- Cómo reinició el dueño a las 15:16 y qué mostraba la pantalla durante el cuelgue (para leer `pureason 0x80100`).
- Una hora en batería con `power-saver` y brillo 25 %; el coste de `uke-camaras-lente`; por qué el táctil gasta 13 % (no 29 %) tras el reinicio.
- Si `cpuinfo_cur_freq` baja de verdad bajo carga (cerraría la hipótesis del throttling por hardware).
