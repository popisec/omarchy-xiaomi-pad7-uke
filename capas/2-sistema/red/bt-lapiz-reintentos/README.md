# bt-lapiz-reintentos: backoff de los reintentos de conexión al lápiz (preparado 1-nov-2026; en la tablet desde el 1-nov, en `capas/2-sistema/entrada/lapiz/uke_lapiz_ble.py` desde el 10-dic)

## Resumen

La «tormenta de reconexión de BlueZ» al Focus Pen (`02:00:5e:00:00:xx`) **no la hace BlueZ: la hace `uke-lapiz`**. Su bucle de
arranque llama a `bluetoothctl connect` y duerme 2 s (`capas/2-sistema/entrada/lapiz/uke_lapiz_ble.py`, `run()`, líneas 657-664 del original).
Cuando `hci0` está caído, ese `connect` falla al instante y el bucle lo repite cada 2 s; bluetoothd solo deja constancia con
`device_connect_le() ... No route to host`. Por eso **no se toca BlueZ** (ni `main.conf`, ni `input.conf`, ni `Trusted`, ni
plugins): se añade backoff solo a los fallos instantáneos del bucle de `uke-lapiz`.

## Evidencia (medida el 1-nov-2026 en la tablet, solo lectura)

| Hecho | Evidencia |
|---|---|
| 1022 de las 1056 líneas están a **exactamente 2 s** una de otra, en **una sola ráfaga: 30-oct 17:04:04 → 17:39:53 (~35 min, no 20 h)** | `journalctl -u bluetooth --since "2026-10-30 17:04" --until "2026-10-30 20:40" -o short-unix` → histograma de intervalos: `2 s ×1022`, `312 s ×1`, `10347 s ×1` (suspensiones). Por horas del 30-oct: h17 = 1024, resto 1-2 |
| Arranca con un `btd_adv_monitor_power_down()` (el adaptador se apaga) en el mismo segundo que la primera línea (17:04:04) | mismo journal; vuelve a salir a 17:45:36 y 20:38:03 |
| El bucle de 2 s es el de `uke-lapiz` (activo desde el 30-oct 00:10 hasta el 31-oct 18:12) | `uke_lapiz_ble.py:657-664`: `bluetoothctl connect` + `time.sleep(2)`. GUIA-USO.md:24,30 y LAPIZ-20261018.md:148 dicen lo mismo: «hoy lo conecta un bucle de `bluetoothctl connect`» |
| `No route to host (113)` = `EHOSTUNREACH` = el kernel no encuentra ningún `hci` levantado | Linux `l2cap_chan_connect()`: `hdev = hci_get_route(...); if (!hdev) return -EHOSTUNREACH;` https://github.com/torvalds/linux/blob/v7.0/net/bluetooth/l2cap_core.c#L7086 |
| Con el lápiz fuera de alcance y `hci0` arriba el `connect` NO falla al instante (BlueZ escanea hasta el `timeout 6` de `uke-lapiz`) y no deja líneas | sin ráfagas: 3-4 líneas sueltas por día fuera de la del 30-oct |
| Estado actual: `Paired/Bonded/Trusted: yes`, `Connected: yes`; `main.conf` y `input.conf` sin ajustes propios salvo `PairableTimeout`/`AutoEnable` | `bluetoothctl info`, `grep -v '^#' /etc/bluetooth/*.conf`; BlueZ 5.87 |

Corrección sobre `ANALISIS-VIVO-20261101.md` §4: dice «~20 h, 876 líneas el 30-oct»; la medida es **~35 min y 1022 líneas**
(2 s × 1022 = 34 min) en una sola ráfaga con `hci0` caído, y la hipótesis «quitar el autoconnect de BlueZ» queda **refutada** (ver abajo).
La ráfaga no se produjo en una ventana de varias horas despierta, así que el coste en batería medido es pequeño (35 min de
`bluetoothctl` + python cada 2 s); el arreglo es barato y reduce el ruido del journal, pero no es una gran palanca de batería.
(Los `input-hog profile accept failed` ×80 son otra cosa: salen en **cada** conexión entrante del lápiz, ver «Descartado».)

## Qué hace BlueZ por su cuenta (y por qué no es el problema)

- Con el kernel moderno, el autoconnect LE de un dispositivo bonded/trusted lo hace **el kernel** (`MGMT_OP_ADD_DEVICE` con acción
  `0x02`, lista de aceptación del controlador), no bluetoothd; no reintenta cada 2 s y no escribe nada en el journal:
  https://github.com/bluez/bluez/blob/5.87/src/adapter.c (`adapter_auto_connect_add`; `adapter_connect_list_add` retorna sin hacer
  nada si hay `KERNEL_CONN_CONTROL`).
- `device_connect_le()` (el origen de la línea del journal) solo se llama desde `Device1.Connect()` por D-Bus, desde el emparejamiento
  y desde el viejo camino de passive-scan sin soporte del kernel: https://github.com/bluez/bluez/blob/5.87/src/device.c (`device_connect_le`, ~L6608; `connect_le`, ~L2860).
  El único cliente D-Bus que llama a `Connect()` cada 2 s es `uke-lapiz` (vía `bluetoothctl connect`).
- `ReconnectUUIDs/ReconnectAttempts/ReconnectIntervals` (`[Policy]` de `main.conf`) son del plugin `policy`: solo reconecta tras
  pérdida de enlace los UUID de HSP/HFP/A2DP (por defecto) y con intervalos `1,2,4,8,16,32,64`, no 2 s fijos y no HoG
  (UUID 1812): https://github.com/bluez/bluez/blob/5.87/plugins/policy.c y `src/main.conf` (secciones `[Policy]`).

## Candidatos evaluados

| Candidato | Veredicto |
|---|---|
| **Backoff solo en fallos instantáneos del bucle de `uke-lapiz`** (este directorio) | **Elegido.** No cambia la detección del pegado (los intentos que agotan los 6 s siguen cada 2 s); en la ráfaga del 30-oct habría dejado ~50 intentos en vez de 1022 |
| `input.conf` `UserspaceHID` / `LEAutoSecurity` | No afectan a reconexión: son de uhid/seguridad de HoG |
| `main.conf` `[Policy] ReconnectAttempts=0` | No aplica: el lápiz (HoG) no está en `ReconnectUUIDs`; solo afectaría a audio (HFP/A2DP) |
| Quitar `Trusted` (`bluetoothctl untrust`) | Desactiva el autoconnect del kernel (`device_set_auto_connect(FALSE)` si no `trusted`, `device.c` ~L2319 y ~L5486), pero `Connect()` lo reactiva (L2862): no para el bucle y **empeora** la reconexión tras reinicio; además cambia el bond persistente. Descartado |
| `--noplugin=input` / desactivar HoG | Afecta a **todos** los HID (teclados/ratones BT) y a la conexión HoG del lápiz; sin evidencia de que `uke-lapiz` (que lee los informes por GATT/`busctl`) siga funcionando igual. No necesario: el `accept failed` es ruido en cada conexión (`service_accept()` de `service.c` registra cuando `hog_accept` devuelve error). Descartado sin probar |
| Que `uke-lapiz` espere a `Connected` sin llamar a `connect` y confíe en el autoconnect del kernel | **No**: LAPIZ-20261018.md:148 («sin ese bucle no reconecta solo tras el reinicio») y L70 (el lápiz anuncia poco tiempo tras pegarlo). Queda como idea para un cambio mayor, a probar con el lápiz delante |

## Qué cambia

`uke_lapiz_ble-backoff.patch` (aplica sobre `capas/2-sistema/entrada/lapiz/uke_lapiz_ble.py`, verificado con `patch -p0`): nueva función pura
`next_connect_delay(delay, elapsed)`. Si el `bluetoothctl connect` tarda ≥ 3 s (BlueZ está escaneando; lápiz fuera de alcance) la
pausa sigue siendo **2 s**, igual que hoy. Si falla en < 3 s (hci caído, adaptador apagándose), la pausa pasa a 2, 4, 8, 16, 30 s
(tope `LAPIZ_CONNECT_BACKOFF_MAX`, por defecto 30) y vuelve a 2 s al primer intento lento o al conectar. Latencia máxima de
re-detección tras volver `hci0`: 30 s (con `hci0` caído no se puede conectar de todos modos).

Ficheros (solo esta carpeta; **no se ha tocado `capas/2-sistema/entrada/lapiz/`** ni la tablet):
- `deploy.sh` — `comprobar` (solo lectura) / `apply` / `revert`
- `uke_lapiz_ble-backoff.patch`
- `test_backoff.py` — 5 pruebas offline del backoff
- `README.md`

Al aprobar: `git apply`/`patch` el parche sobre `capas/2-sistema/entrada/lapiz/uke_lapiz_ble.py` y borrar la carpeta, o dejar `deploy.sh` como está
(si se funde el parche en `capas/2-sistema/entrada/lapiz/`, `deploy.sh apply` se negará porque el original ya no coincidirá; entonces usar `install-lapiz.sh`).

## Cómo aplicar / revertir (en la tablet; pedir turno `sistema`, regla 1)

```bash
capas/2-sistema/red/bt-lapiz-reintentos/deploy.sh comprobar   # sin escribir: aplica el parche a una copia, py_compile, 5+28 pruebas, diff contra la tablet
capas/2-sistema/red/bt-lapiz-reintentos/deploy.sh apply       # copia de seguridad en /root/bt-lapiz-reintentos-bak-<fecha>/ e instala; NO reinicia
ssh … 'systemctl restart uke-lapiz'              # activarlo (corta ~2 s la conexión del lápiz; hacerlo sin usar el lápiz)
capas/2-sistema/red/bt-lapiz-reintentos/deploy.sh revert      # restaura la copia (o el original del repo) y luego: systemctl restart uke-lapiz
```
`apply` se niega si el fichero de la tablet no es idéntico (sha256) al de `capas/2-sistema/entrada/lapiz/` del repo. Interruptor de emergencia sin
tocar nada de esto: `touch /etc/uke/no-pen` (desactiva el lápiz por completo).

## Plan de prueba (lo ejecuta el dueño, con la tablet delante)

Prerrequisito: `dmesg -n 7`; abrir `journalctl -fu uke-lapiz -u bluetooth` en una sesión SSH aparte (solo lectura).

1. **Lápiz en alcance**: con el parche activo (`systemctl restart uke-lapiz`), despegar y pegar el lápiz.
   Esperado: `bluetoothctl info 02:00:5e:00:00:xx | grep Connected` → `yes` en ≤ 10 s; dibujar con el lápiz: presión y botones llegan
   (la prueba de siempre de GUIA-USO.md); sin líneas `No route to host`.
2. **Lápiz fuera 10 min** (lápiz lejos, no pegado), tablet despierta:
   `journalctl -u bluetooth --since "-10min" | grep -c device_connect_le` → esperado `0` (como hoy, porque con `hci0` arriba no hay fallo instantáneo).
3. **Reproducir la ráfaga** (el caso que arregla): con el lápiz fuera de alcance, `bluetoothctl power off` durante ~2 min y
   volver a `power on`. SIN parche se verían ~60 líneas `No route to host` (una cada 2 s); CON parche ≤ 6 (en los segundos 0, 2, 6, 14, 30, 60...)
   y, al encender, `uke-lapiz` vuelve a intentar en ≤ 30 s. Contar con
   `journalctl -u bluetooth --since "-3min" | grep -c 'No route to host'`.
   (`power off` toca solo el adaptador: aceptable en turno `sistema`; si se prefiere no hacerlo, saltarse esta prueba.)
4. **Tras la prueba 3, con el lápiz pegado**: debe conectar solo (≤ 30 s tras el `power on`).
5. **Revertir si algo falla** (`deploy.sh revert` + restart) y anotar en NOTAS del mes.

Criterio de «hecho»: pruebas 1 y 4 OK, y en la 3 ≤ 8 líneas en 3 min. Medir 48 h después:
`journalctl -u bluetooth --since "-48h" | grep -c device_connect_le` (referencia: 1056 en 7 días, 1022 en una ráfaga).

## Pendientes / no verificado

- La ráfaga del 30-oct no se reprodujo en vivo; la atribución a `uke-lapiz` se basa en el intervalo exacto de 2 s (= `time.sleep(2)`),
  en que el único `Connect()` periódico del sistema es ese bucle y en que BlueZ no reintenta a 2 s fijos. Falta la confirmación con
  `busctl monitor org.bluez` / `dbus-monitor` durante una prueba 3 (hipótesis, no medido).
- Por qué `hci0` quedó caído 35 min el 30-oct con el adaptador «Powered» para BlueZ (¿resume incompleto?) no se investigó; el
  backoff no lo arregla, solo evita el ruido.
