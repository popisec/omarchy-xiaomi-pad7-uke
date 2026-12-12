# Focus Pen (M80P) en la Xiaomi Pad 7 «uke» — código de Linux

Estado a 20-oct-2026: **53 pruebas offline** (`PYTHONPATH=. python3 -m unittest test_lapiz test_uke_pen test_uke_lapiz_ble test_touchd_pen_smoke -v`).
La versión de commit `7dd843e` se desplegó UNA vez en la tablet el 19-oct (`/usr/local/share/uke/lapiz/` y `/usr/local/share/uke/tactil/uke-touchd-pen.py`; el `uke-touchd.py`
original no se toca) y se ejecutó una sesión con `lapiz-pen-session.sh`; **sus resultados no se han podido recuperar aún** (la tablet dejó de responder por USB al acabar).
Tras la revisión independiente del 20-oct (`android/lapiz-20261019/analisis/REVISION-MODO-INTEGRADO.md`) el código se corrigió (§23 del informe) pero **la versión corregida
NO está desplegada**: la de la tablet es la anterior. Informe: `docs/informes/lapiz/LAPIZ-20261018.md` §13–§23.

| Fichero | Qué es | Estado |
|---|---|---|
| `thp_pen.py` | frame de lápiz (magic 0x509) → X, Y, contacto | validado offline con la captura de Android (error mediano ~30/60 de 21360/31999); en Linux se vieron 128 frames y decodificó |
| `lapiz_ble.py` | handshake BLE (15 comandos), presión (informe 5), botones (teclado) | handshake idéntico byte a byte al de Android; en Linux el lápiz ACKea los 15 |
| `uke_pen.py` | modo lápiz del chip (BF 04 + 7B 01 con ACK), máquina de estados, uinput `uke Focus Pen`, socket `/run/uke-lapiz.sock`; `PenRuntime` aísla todos los errores (un fallo del lápiz desactiva el lápiz, nunca el táctil) | offline; versión antigua desplegada una vez |
| `uke_lapiz_ble.py` | cliente BLE (bluetoothctl) → mensajes al socket; analizador por líneas completas, eco del hall filtrado, `connected` tras el handshake | solo el analizador está probado; `HALL_ATTACHED` sin calibrar |
| `uke-touchd-pen.patch` | parche **opcional** de `uke-touchd.py` (`--pen`; no se aplica al original, se despliega como copia `uke-touchd-pen.py`); aplica limpio y compila | el demonio original lo mantiene la sesión del táctil |
| `uke_pen.py` (botones) | con el lápiz en rango salen como `BTN_STYLUS/2/3`; fuera de rango, como teclas `F19/PgUp/PgDn` por el nodo `uke Focus Pen Buttons` (modo presentador, como Android) | offline |
| `systemd/`, `install-lapiz.sh` | unidades `uke-lapiz.service` y drop-in `pen.conf` (demonio parcheado con `--pen`; interruptor `/etc/uke/no-pen`) e instalador con `--dry-run`/`--uninstall` y copia de seguridad | **INSTALADO el 20-oct-2026** (autorizado por el dueño; reinstalado tras restaurar userdata a las 23:05). Estado y validación: ver `GUIA-USO.md` e informe §30 |
| `lapiz-handshake.py`, `lapiz-hid-listen.sh`, `lapiz-run*.sh`, `lapiz-connect-run.sh` | scripts de prueba manual en Linux | usados el 19-oct |
| `lapiz-penenable.py/.sh`, `lapiz-penswitch-test.*` | pruebas que pausan `uke-touchd` (SIGSTOP) | NO ejecutar sin autorización; superadas por la integración en el demonio |
| `lapiz-thp-capture.*`, `thp-parse.py`, `thp-pen-load.py` | capturas/análisis de frames THP | análisis offline (usa `frames8k.bin` del scratchpad) |
| `lapiz-latprobe.py`, `lapiz-latana.py` | latencia por etapas (25-oct): sonda pasiva en la tablet (uinput + `busctl monitor` + `btmon`, todo en CLOCK_MONOTONIC) y análisis en el PC; con `LAPIZ_TRACE=<fichero>` en `uke-touch` el demonio añade IRQ→uinput por frame | ver NOTAS-OMARCHY «latencia y temblor del lápiz» |

Lo que Android hace y confirmado: al despegar el lápiz (BLE conectado): `[BF 04 00 01 00]`, ~22 ms, `[7B 01]` (id 1), ambos con ACK; al pegar solo `[BF 04 00 00 00]`;
nunca `7C` ni `pen_switch 0`. Frames 0x509 solo con el lápiz físicamente sobre la pantalla y emitiendo (informes de presión por BLE).
Pendiente: calibrar `HALL_ATTACHED`, la inclinación (sin decodificar) y la primera prueba real con `--pen` (ventana larga, sin pausar el demonio).

## Latencia y temblor (25-oct)
HCI→uinput ~1 ms e IRQ→uinput 1,4 ms (p50): el driver no encola. El retraso al empezar a escribir tras una pausa lo ponía el rearme (bloquea ~90 ms):
ahora espera `LAPIZ_REARM_GRACE` (60 ms) y, si dos rearmes seguidos no traen frames, el siguiente es un ciclo completo. Posición con filtro 1-euro
(`LAPIZ_FILTER="5,0.005"`, `0` lo quita). Medidas en NOTAS-OMARCHY.

## Estado tras las tres críticas independientes (20-oct, ver LAPIZ-20261018.md §28)
- **Corregido offline** (sin desplegar): la punta la decide el contacto del chip y la presión BLE solo se emite con contacto (suelo `PRESSURE_FLOOR`) y vuelve a 0 al levantar; filtro de saltos de posición;
  corrección armónica del sesgo de Y (error mediano ~60 → ~26); sin ejes de inclinación anunciados; marcas de tiempo monotónicas en el log; el cliente BLE reenvía el estado completo, sin `char0025`; SIGTERM como indicador.
- **Pendiente (necesita tablet/decisión del dueño):** rotación del nodo de lápiz (`input:tablet:*` de Hyprland frente a `uke-rotate`), cancelación de toque con `MT_TOOL_PALM` y palma, quirks de libinput (`AttrPressureRange`, `AttrTabletSmoothing`), consumo del cliente BLE (`AcquireNotify`),
  rearme tras un fallo, el interruptor `no-pen` (el chip sigue en modo lápiz), inclinación (segunda rejilla en `F+0x7E4`: TILT_X prometedor), y lo de fondo: conexión por el evento del cargador y **carga inversa** (no medida en Linux).
- **Regla práctica:** ninguna sesión del lápiz sin cargador de pared y batería >30 % (el 20-oct la tablet se apagó sola al 1–2 %).

## Integracion con el escritorio (20-oct, offline, NO instalada): `desktop/`
Rotacion (`input.tablet` + `uke-pen-sync`), quirks/udev de libinput, parche de palma `MT_TOOL_PALM` y tabla de botones; 12 pruebas (`cd desktop && PYTHONPATH=..:. python3 -m unittest test_desktop`). Ver `desktop/README.md` (URLs con fecha y lista de lo no verificado).

## Palma (26-oct)
Con la palma apoyada, los planos de la Y traían dos picos (lápiz estrecho y palma ancha) y la media se iba hacia la palma: peines horizontales. `thp_pen._pick`
elige el pico por forma (agudeza a 2 líneas) y los planos que discrepan se descartan por la mediana. Herramientas: `LAPIZ_RAWDUMP=<fichero>` en `uke-touch`
(volcado crudo) y `lapiz-palma-replay.py <volcado> [thp_pen viejo]` (cuenta dientes con la punta apoyada). El táctil descarta las manchas de ≥ 40 nodos
(`capas/2-sistema/entrada/tactil/thp_algo.py`, `palm_nodes`). Medidas en NOTAS-OMARCHY «Palma: peines del lápiz».

## Re-emparejado automático (10-dic-2026)
El 9-dic 23:12 el lápiz **olvidó el emparejamiento** (batería al 11 % al recuperarlo): conectaba, la tablet cifraba con la LTK vieja y el lápiz
contestaba `PIN or Key Missing` (btmon) → BlueZ cortaba con `org.bluez.Reason.Authentication`. En el journal solo se veía
`input-hog profile accept failed` cada 30 s (el backoff de `uke-lapiz` al tope). Arreglo a mano: `lapiz-repar.sh` (ahora hace `remove`
antes de `pair` y copia el bond viejo en `/root/lapiz-repar/bond-*`). Arreglo automático en `uke_lapiz_ble.py`: cada `connect` va con un
`busctl wait` de `Device1.Disconnected`; con esa razón **2 veces seguidas** (y como mucho una vez cada 10 min, `LAPIZ_REPAIR_MIN_INTERVAL`),
si el lápiz se está anunciando, copia el bond en `/var/lib/uke-lapiz/bond-*` (0700, las 3 últimas), `remove` + `pair` (NoInputNoOutput) +
`trust` + `connect`. Si no se anuncia, no toca el bond. `LAPIZ_AUTOREPAIR=0` lo desactiva. Desde el 10-dic el fichero del repo es el de la
tablet (incluye el backoff de `bt-lapiz-reintentos`, desplegado el 1-nov).
