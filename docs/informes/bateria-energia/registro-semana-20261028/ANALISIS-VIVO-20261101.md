# Análisis en vivo del registro semana-20261027 (1-nov-2026, 116,5 h, sin parar el registro)

Copia de solo lectura (`tar` por SSH) en el scratchpad de la sesión gestora; `analiza-registro.py` sobre ella y cinco
subagentes de solo lectura (Sonnet). Cada punto lleva su evidencia; lo marcado «hipótesis» no está comprobado.
Comprobaciones de la gestora en la tablet el 1-nov 19:15-19:25: `user-1001.slice` sin límites, IRQ 120/186/187 =
pmic_pwrkey/uke-table-hall/uke-lid-hall, `qcom_stats` cxsd/ddr/aosd Count 0, carga a 5 A el 28-oct en `rapido`.

## 1. Reinicios al entrar en suspensión (30-oct 00:10 y 1-nov 16:12)
- La última línea del journal (`PM: suspend entry (s2idle)`) no dice dónde murió: en TODAS las suspensiones las líneas
  del kernel posteriores llegan a journald solo al despertar.
- El cargador NO es la causa: suspensiones con cargador (hasta 7,6 h, una entrada 8 s tras enchufar) salieron bien.
- Patrón común: el dueño pulsando Encendido cada 1-10 s (cadenas de suspender/despertar de 1-8 s); la entrada fatal llegó
  3,4 s (1-nov) y 9,1 s (30-oct) tras despertar, con el Wi-Fi reasociando y el firmware BT recién recargado
  (`uke-bt-resume`). Hipótesis H1: cuelgue al entrar con el WCN6750 recién recargado; H2: carrera con una pulsación.
- pureason distintos: 30-oct 0x80100/0x20 (como el mordisco del 29-oct), 1-nov 0x80001/0x2 (reset en caliente «por
  software»; ¿reinicio a mano del dueño?). Cuentas de tiempo: 1-nov encaja con un mordisco del watchdog de gunyah
  (~30 s); 30-oct, no (reset a los 2-6 s). pstore vacío en ambos (ramoops no sobrevive siempre: NOTAS 345/1105).
- Pendiente: preguntar al dueño qué pulsó tras el fallo; próxima vez, consola ACM + `dmesg -w` por SSH.

## 2. Batería en suspensión
- Sin cargador: ~100 mA, ~1,2 %/h (5 tramos ≥ 2 h, 20,5 h, 2048 mAh). La fila «suspendida −2,29 %/h» del INFORME mezcla
  carga: corregir `analiza-registro.py` (solo tramos con usb=0).
- Todos los despertares los causó el dueño (botón o tapa). Las 3404 «rtc» son stay-awake despierto (hipótesis: chrony).
- cxsd/aosd/ddr = 0 sigue siendo la causa conocida (SUSPENSION-PROFUNDA-20261026.md): votos TURBO de los proxies de
  cx/mx/mmcx/mxc sin `sync_state()` y 38 nodos de interconexión en INT_MAX; DDR a 4224 MHz dormida. A1 (colgó a los
  71 min el 27-oct) y A2 (nunca probado, el dueño dijo «no» el 26-oct) siguen fuera. `wpss` (Wi-Fi) tampoco duerme.

## 3. Memoria y disco
- RAM 7443 MiB, zram 4 GiB, UFS SK hynix (vida usada 0-10 %). 51,5 GiB escritos en 82 h muestreadas; 19 horas > 1 GiB
  suman el 69 %: compilaciones en la tablet (rustc, 10× cc1plus) el 28 y 30-oct.
- OOM 28-oct 00:13: zram lleno (104 kB libres) con 10 cc1plus del uid 1001; earlyoom (`-m 5 -s 10` entonces) no actuó;
  mató steamwebhelper. Desde el 29-oct nunca < 1 GB disponibles. `user-1001.slice` sin límites.
- journald con el drop-in del registro: `SyncIntervalSec=1m`, `SystemMaxUse=2G` (se quita al parar el experimento).
- Sugerencias (no aplicadas): builds con `systemd-run --user --scope -p MemoryMax=… ` y `-j2`; zram a 8 GiB;
  `--prefer` de earlyoom con cc1plus/rustc/cargo; añadir `write_bytes` por proceso al registro.

## 4. Errores
- Bluetooth: ráfaga de reconexión al lápiz (02:00:5e:00:00:xx) cada 2 s, **30-oct 17:04-17:45 (1024 de las 1056 líneas
  de la semana)**, no ~20 h como se dijo primero (corregido 1-nov). Error 113 = hci0 caído; la causa es el bucle
  `bluetoothctl connect` + `sleep(2)` de `uke-lapiz` (hipótesis fuerte, no BlueZ). Arreglo preparado:
  `deploy/bt-lapiz-reintentos/` (espera creciente 2→30 s solo si el connect falla rápido). Ahorro pequeño.
- Megapixels: 3 volcados en 3 días (SIGSEGV en libgallium; 2 SIGABRT, uno en libwayland-client).
- warn_count: +3 por arranque (spmi-pmic-arb:316, gpiolib desde wcd939x_probe ×2); +2 por reanudación en el arranque
  ae1e53df (reloj qdss «already disabled/unprepared», coresight); +1 por leer debugfs de DPU (propio, no repetir).
- Watchdog «did not stop!» al apagar (28-oct 17:21 y 17:30).
- Ruido conocido: uke-gestos-captura (transitorio caducado), nextcloud-sync tras reanudar sin Tailscale, arm-scmi,
  ath11k regdom, inotify(/root) de uke-notes, plugins de corrector.

## 5. Velocidad de carga
- La carga rápida SÍ funciona en Linux: 28-oct 02:15 y 22:22 a ~5 A (~20 W), 40→80 % en 48 min. La negocia el ADSP;
  `usb_type` dice SDP siempre (dato crudo del firmware, no fiable).
- El resto de la semana: fuente de 5 V a 0,5-1 A (puerto de PC o adaptador simple: gadget USB `configured`). Con brillo
  > ~25 % el sistema gasta más que eso y la batería baja enchufada. 1-nov 19:24: 4,95 V, límite 1 A, 0,35-0,6 A a la
  batería, 9 %.
- Sugerencias: registrar VBUS/límite/tipo del USB; probar el cargador de 33 W con cable C-C.
