# registro — registro largo de la tablet (27-oct-2026)

Para medir la tablet durante días (una semana o más) y analizarlo después en el PC.
Recoge batería, carga, CPU, GPU, temperaturas, throttling, pantalla, memoria, disco, red, suspensiones, reposo
del SoC, fuentes de despertar, arranques y cuelgues, y todos los errores y avisos del journal.
Lo escribe a disco con fsync en cada línea, así que aguanta cuelgues y cortes.

## Uso (en la tablet, como root, con turno `sistema` para iniciar y parar)

```
uke-registro iniciar [nombre]   # por defecto semana-AAAAMMDD-HHMM; activa el servicio y amplía journald
uke-registro estado             # experimento, tamaño, muestras, coste del propio registrador
uke-registro marca "texto"      # anota algo (desenchufo, juego 1 h, viaje…) para cruzarlo en el informe
uke-registro parar              # cierra, comprime y deja /var/log/uke-registro/<nombre>.tar
```

El servicio `uke-registro.service` está habilitado mientras hay experimento: **sobrevive a reinicios** y cada arranque
queda anotado con el final del anterior (limpio o cuelgue). Sin experimento activo el servicio no arranca
(`ConditionPathExists=/var/lib/uke-registro/activo`).

En el PC:

```
bash herramientas/registro/deploy.sh traer            # copia del experimento activo, en vivo (archivo/registro/<n>-vivo.tar)
bash herramientas/registro/deploy.sh traer <nombre>   # el .tar final tras «parar»
python3 herramientas/registro/analiza-registro.py archivo/registro/<nombre>.tar   # -> <nombre>-analisis/INFORME.md + resumen.png
```

`deploy.sh check|apply|revert|estado|traer`. `apply` solo instala; no inicia ningún experimento.

## Qué se guarda (`/var/log/uke-registro/<nombre>/`)

| Fichero | Cada | Contenido |
|---|---|---|
| `rapido-AAAA-MM-DD.jsonl` | 30 s | batería (%, % exacto, µAh, V, I, W, temperatura, OCV, cargador y tipo), CPU total y por núcleo, MHz por clúster, load, IRQ/s, cambios de contexto/s, GPU MHz y governor, **las 37 zonas térmicas**, estado de los 5 dispositivos de enfriamiento (throttling), DPMS y brillo, perfil de energía, memoria y zram, PSI (cpu, memoria, io), bytes de red (wlan0, tailscale0, usb0), sectores del disco |
| `lento-AAAA-MM-DD.jsonl` | 300 s | top 15 de procesos por CPU y top 12 por RSS, **GPU por proceso** (fdinfo `drm-engine-gpu`) y ocupación total de la GPU, residencias acumuladas de cpufreq, cpuidle por núcleo y devfreq de la GPU, `qcom_stats` (reposo de apss, cxsd, aosd, ddr, wpss, adsp… y `ddr_stats`), `wakeup_sources`, `suspend_stats`, top 15 de IRQ, reguladores encendidos, Wi-Fi (SSID, señal, bitrate), contadores `warn_count`/`oops_count`/`rcu_stall_count`, unidades caídas (sistema y usuario), número de procesos y coste propio (CPU y RSS) |
| `eventos.jsonl` | al ocurrir | inicio y fin, arranque (kernel, pureason/pdreason, si el anterior acabó limpio), cada reanudación (tiempo suspendido, IRQ que despertó, fallos), cambios de cargador, pantalla y perfil, incrementos de warn/oops, marcas del dueño |
| `journal-AAAA-MM-DD.jsonl` | 10 min | journal de **todo** con prioridad ≤ warning, más el kernel hasta info (suspensiones, USB, Wi-Fi…); mensaje recortado a 600 caracteres |
| `arranque-<boot>.txt` | al arrancar | últimas 300 líneas del arranque anterior (contexto de cuelgues) |

Mientras dura el experimento, `/etc/systemd/journald.conf.d/uke-registro.conf` sube el journal completo a 2 GB, con
retención de un mes y sincronización cada minuto (antes: 500 MB, que no llegaban a una semana, y 5 min). `parar` lo quita.
**Se mantiene `SyncIntervalSec=1m` a propósito** (2-nov): `arranque()` lee del disco la cola del arranque anterior y los dos reinicios
al entrar en suspensión (30-oct, 1-nov) se localizaron por la última línea (`PM: suspend entry`); con 5 min se perderían hasta 5 min de
cola y esa línea dejaría de ser fiable. El coste medido (journald escribió ~261 MiB en 3 h frente a ~4,5 MB de texto) es el precio de ese
diagnóstico. Para una prueba sin cuelgues sospechosos: `UKE_REG_JOURNAL_SYNC=5m uke-registro iniciar …`.
Los días anteriores se comprimen con gzip cada hora.

## Novedades de la versión del 2-nov-2026 (para el SIGUIENTE experimento; la semana-20261027 sigue con la v1)

Registrador (`root/usr/local/bin/uke-registro`, `VERSION = "2026-11-02"`; sin desplegar). Formato compatible: solo se añaden campos.
- `rapido.usbin` (solo con cable): `v` (VBUS real, V), `lim_a` (`input_current_limit`), `max_a` (`current_max`), `tipo` (`usb_type`
  crudo del firmware) y `vmax`. No se guarda `current_now` de `qcom-battmgr-usb` (es una constante falsa).
- El journal exportado conserva **todas** las líneas de `earlyoom` (antes solo las ≤ warning, y el arranque/avisos/muertes salen en info).
- Evento `arranque`: `anterior_ultima` (última línea del journal del arranque anterior) y `version_registro`; `inicio` y `daemon_inicio`
  llevan `version` (y `inicio`, `journal_sync`).
- `lento.proc_escrito_mb` (escritura a disco por proceso, top 12 con ≥ 1 MiB por ventana de 5 min) **ya existía** desde el 28-oct
  (lee `/proc/*/io`); no se ha cambiado. Limitación: un proceso que muere dentro de la ventana no aparece (el informe lo anota como mínimo).
- Coste: `usbin` son 5 lecturas de sysfs solo con cargador; nada más añade trabajo por muestra.

Análisis (`analiza-registro.py`), válido con datos viejos y nuevos:
- §1: la fila «suspendida» ya no mezcla carga: solo tramos con `usb=0` al entrar y al salir y ≥ 1 h (contador de carga de la rápida previa y
  la primera tras reanudar), con tabla por tramo; las suspensiones con cargador son «suspendida cargando». Con la semana-20261027:
  5 tramos, 20,5 h, 100 mA, 1,17 %/h. Nueva subsección «Carga»: tramos continuos `Charging` ≥ 5 min partidos donde cambia rápida
  (> 2 A entrantes) / lenta, con mAh/h neto, %/h, I media y máx, y totales; con la fuente del cargador (`usbin`) si existe.
- §2: columnas «¿Acabó limpio el ANTERIOR?» y «Última línea del journal del anterior» (de `anterior_ultima` o, en datos viejos, de
  `arranque-<boot>.txt`); y «cadenas de botón»: suspensiones iniciadas < 15 s tras reanudar (por `PM: suspend entry/exit` del journal).
- §5: escrituras a disco por proceso (`proc_escrito_mb`).
- §7: unidades caídas únicas con primera/última vez y nº de muestras (antes se contaba cada muestra).

## Coste (medido el 27-oct, v8d)

- Lectura rápida: 8 ms de CPU; lectura lenta: 0,18 s (319 procesos). En total ≈ 0,05 % de un núcleo; el
  propio registrador lo apunta en `lento.yo` y el informe lo resume.
- Disco: ~1,7 KB por muestra rápida (~5 MB/día sin comprimir, ~0,5 MB comprimido), más el journal filtrado.
- No despierta la tablet: el bucle usa `CLOCK_MONOTONIC`, que se para durante la suspensión.

## Qué da el análisis (`INFORME.md`)

1. Tiempo y batería por estado (pantalla encendida, apagada despierta, suspendida sin cargador, suspendida cargando, cargando): mAh,
   %/h, mA, W, CPU y autonomía estimada; carga rápida/lenta por tramo; huecos sin muestras (cuelgues o apagados).
2. Arranques (¿el anterior acabó limpio?), suspensiones (número, duración, IRQ que despertó, fallos) y reposo del SoC.
3. CPU, frecuencias, GPU (MHz y ocupación) y procesos (CPU-horas, GPU-horas, RSS).
4. Temperaturas por zona (media, p95, máx) y tiempo con throttling.
5. Memoria, PSI, disco escrito por día y red (incluida la señal Wi-Fi).
6. Fuentes de despertar e IRQ más activas.
7. Errores: por prioridad y día, mensajes más repetidos, eventos graves (WARNING, Oops, BUG, watchdog, hung task,
   segfault, core dump, OOM) y unidades caídas.
8. Marcas del dueño y cronología de eventos. Más `resumen.png`: batería con las suspensiones sombreadas, W, temperaturas,
   CPU/GPU, RAM y brillo.

Revertir: `bash herramientas/registro/deploy.sh revert` (para el experimento si lo hay, y conserva los datos).
