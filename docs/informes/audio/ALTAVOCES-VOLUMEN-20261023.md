# Altavoces: volumen bajísimo y los de abajo más bajos — 23-oct-2026

Sesión `altavoces-volumen`. Estado: **diagnóstico hecho, arreglo preparado y copiado a la tablet sin cargar; prueba con el dueño PENDIENTE** (el dueño autorizó la recarga en caliente y subir hasta el escalón 3, pero la prueba queda para cuando esté presente).

## 1. Diagnóstico (solo lectura, tablet ouke5 `7.2.9-senemos.1.4054.3-ouke5`, 14:39 CEST)
Cadena medida, de la app al altavoz:
| Etapa | Valor | Fuente |
|---|---|---|
| Volumen de `uke-speakers` y `uke-alsa-sink` (WirePlumber) | 1,00 / 1,00 | `wpctl get-volume 39` / `34` |
| Filtro `uke-speakers` (paso alto de 70 Hz, 6.º orden) | ganancia **×0,25 (−12 dB)**, recorte **±0,3** | `uke-nivel.sh --estado`; `/etc/pipewire/pipewire.conf.d/51-uke-speakers.conf` == repo (abfb8bc3…) |
| Mezcladores ALSA de la ruta TDM | sin ganancia (solo `FS19XX Volume` = 224, `FS19XX Scene` = 0) | `amixer -c UKE contents` |
| Registro de volumen de los 4 FS19xx (0x16) | **224 (0xE0)**, volmax 224 | `/sys/module/uke_fs19xx/parameters/` y `/etc/modprobe.d/uke-audio-amps.conf` |
| Android (referencia, traza I²C del 19/20-oct) | amps **siempre a 243 (0xF3)**; el volumen se regula en el ADSP (−0,3 dB a 150/150, −6,4 dB a 122/150, −12 dB a 100/150) | `AUDIO-ANDROID-FSADSP-RESULTADO-20261020.md` |
| Topología / TDM | `UKE-tplg.bin` c3ff8ed1 (MultiMedia1 **2 canales** S16); TDM 4 slots × 32 bit, `slot_mask` = (1<<canales)−1 = **0x3** | sha en la tablet; `snd_q6apm` `uke_tdm_slots=4`; `AUDIO-E8-DIAG3-PREPA` §tabla |
| Batería | 25,0 °C, 4,41 V, 99 %, cargando | `qcom-battmgr-bat` (no existe `battery/`: el vigía usa `qcom-battmgr-bat/temp`) |

**Causa de «los de abajo más bajos» (preset, `dryrun.py` sobre `fs19xx.fsm` f319e71d…, fuera de git):** los 4 amps tienen exactamente las mismas tablas (51 comunes + 15 de escena 0, misma ganancia) **salvo dos registros**: 0x1a (slot TDM de recepción por nibble) y 0x1c (slots de V/I por TX). Con las escenas de una esquina del preset (7/9/11/13 = TL/TR/BL/BR) y el orden de canales del FSADSP (TR, BR, TL, BL, `fsalgo_rdc.txt`):

| Amp | Esquina | 0x1a | Slot RX | 0x1c |
|---|---|---|---|---|
| 0x35 | TR | 0x0000 | 0 | 0x4042 |
| 0x37 | BR | 0x0011 | 1 | 0x4446 |
| 0x34 | TL | 0x0022 | 2 | 0x484a |
| 0x36 | BL | 0x0033 | 3 | 0x4c4e |

Android manda **4 canales** al TDM (MFC 2→4 del ACDB); nosotros 2 (`slot_mask 0x3`), así que **TL y BL leen los slots 2 y 3, que van vacíos**. En horizontal (borde derecho del vertical arriba), TR/BR son los de arriba y TL/BL los de abajo: encaja con lo que oye el dueño. Lo que suena abajo será fuga mecánica/acústica, no señal (HIPÓTESIS hasta la prueba L/R del §3).
**Causa de «bajísimo»:** −12 dB de cadena + amps a 224 en vez de 243 + solo 2 de 4 altavoces con señal.

## 2. Arreglo preparado (PC; copiado a la tablet en `/root/uke-altavoces/`, SIN cargar)
- **`fs19xx/uke_fs19xx.c`: parámetro `uke_fs_rx_dup` (bool, 0444, defecto Y).** Al escribir la tabla común, el valor de 0x1a se hace `& 0x11`: TL lee el slot 0 (= TR) y BL el slot 1 (= BR). 0x1c (TX de V/I) queda como el preset, para que no choquen las salidas. No cambia la topología, el ADSP ni el micro. Se aplica en el `reg_init` (primer PCM tras cargar el módulo). `.ko` `out-ouke5/uke_fs19xx.ko` **4cb9d34d…** (el instalado sigue siendo 2bafe13f…). `dryrun.py` replica el cambio (`--no-rx-dup` para ver el preset tal cual).
- Se descartó la topología de 4 canales (`UKE-tplg-4ch.bin` 45c3713a, del 18-oct): es anterior a la tarjeta e9a con micro y obligaría a rehacer la cadena de PipeWire.
- `altavoces/recarga-fs19xx.sh`: recarga en caliente **mínima** (para PipeWire del usuario → `modprobe -r uke_audio_e9a` → `-r uke_fs19xx` → instala el `.ko` (copia del anterior en `/root/uke-altavoces/uke_fs19xx.ko.<sha8>`) → `depmod` → `modprobe uke_fs19xx` (4 DEVID) → `modprobe uke_audio_e9a` → mezclador + `amic1` → PipeWire). No toca e5/WCD/SoundWire. Para ante cualquier oops.
- `altavoces/escalon.sh N`: escalón N (0..3; el 4 rechazado) de `uke-nivel.sh` + ruido rosa −18 dBFS 8 s por `uke-speakers`, con `altavoces/vigia-termica.sh` (corta y baja al escalón 0 si la batería ≥ 40,0 °C o sube 4 °C).
- `altavoces/gen-wavs.py`: `lr-1k-m18.wav` (3 s solo L, 1 s silencio, 3 s solo R), `rosa-m18-8s.wav` (pico −4,4 dBFS), `1k-m12-8s.wav`.
- `/usr/local/sbin/uke-nivel.sh` de la tablet actualizado a la versión del repo (7d986a1e; el escalón 4 exige `--yes` y vuelve solo al 2). Copia del anterior: `/root/uke-altavoces/uke-nivel.sh.6de29acb`.

**Actualización 18:30 (kernel v8b `-ouke8`, flasheado por ram-optim):** el `uke_fs19xx` que recompiló v8b (4c4c9450…) sale del fuente anterior, sin `uke_fs_rx_dup`. Recompilado el mío contra `optim-ouke6/build8` (vermagic `…-ouke8`, sin avisos): **e169000d…**, copiado a `/root/uke-altavoces/uke_fs19xx-ouke8.ko` (sin cargar; borrada la copia ouke5 de esa carpeta). La recarga se hace con ese fichero; marcha atrás: la copia que `recarga-fs19xx.sh` guarda del instalado.

## 3. Prueba (PENDIENTE: dueño presente, sala en silencio, turno `sistema`)
Autorizado por el dueño el 23-oct: recarga en caliente; subir los topes hasta el **escalón 3** (amps 243, cadena ×0,479 con recorte ±0,6 ≈ Android 122/150). El 4 no.
1. Antes del cambio: `pw-play --target uke-speakers lr-1k-m18.wav` (escalón 0). Esperado: L solo arriba-izquierda, R solo arriba-derecha, abajo nada.
2. Vigía `/root/vigia-adsp.sh` + doble captura (`cat /dev/ttyACM0` en el PC, un único lector + `ssh … dmesg -w` a fichero) → `recarga-fs19xx.sh /root/uke-altavoces/uke_fs19xx-ouke8.ko`.
3. Repetir la prueba L/R: esperado L en los dos de la izquierda, R en los dos de la derecha.
4. `escalon.sh 0`, `1`, `2`, `3`: el dueño compara de oído (y con el móvil a 30 cm si puede); anotar T/V antes y después.
5. Persistir el escalón elegido: `/etc/modprobe.d/uke-audio-amps.conf` (`uke_fs_vol=243 uke_fs_volmax=243`) y `Mult`/`Max` en `51-uke-speakers.conf`.
Marcha atrás: `recarga-fs19xx.sh /root/uke-altavoces/uke_fs19xx.ko.4c4c9450` (o `uke_fs_rx_dup=0` en modprobe.d); `uke-nivel.sh 0`.

## Resultados
(pendiente)
