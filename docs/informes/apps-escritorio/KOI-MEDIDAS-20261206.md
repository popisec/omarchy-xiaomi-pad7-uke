# Koi: línea base y prueba G0 (6-dic-2026, 02:00–02:15)

Turno `pantalla` de la sesión `koi-medidas`. Tablet en el inicio, sin ninguna app delante (`hyprctl clients` → «no open windows»),
cafeína activa. El dueño había quitado Media y Batería de `home.json` a las 01:59:53 (confirmado); la base restaurada es ese
`home.json` de 979 bytes, sha256 `0e2d9337…ed63`.

## Método

- Medidor: las filas de 1 s que escribe el servicio `uke-fps` en `~/.local/state/uke/fps/2026-12-06.csv`
  (`cpu_qs` = % de un núcleo de `quickshell`, `cpu_hypr` = Hyprland, `gpu_mhz`, `late`, `max_late_ms`). Un script temporal esperaba N s
  y resumía las filas del intervalo (media y máximo). Los % son de un núcleo.
- Cambio de página: dedo simulado con `/tmp/hum.py "drag:600,300,1800,0.35,1.0"` (a la página 1) y `"drag:2600,300,-1800,0.35,1.0"` (a la 2),
  en la franja vacía de arriba. Funciona a la primera.
- Toques: `mt-inject.py --path-file … --wait 0.5 tap1:0.55,0.3 tap1:0.75,0.35 tap1:0.85,0.3 tap1:0.65,0.45 tap1:0.8,0.45`
  (dentro de la casilla del koi, separados 1,5 s por el propio script: ~9 s en total).

## A. Línea base del koi OWL actual (4x2 en la página 2)

| Estado | Ventana | quickshell media (máx) | Hyprland media (máx) | GPU MHz media (máx) | late / max_late_ms |
|---|---|---|---|---|---|
| A1 página 1 (koi fuera de vista) | 59 s | 0,8 % (4) | 0,4 % (5) | 261 (633) | 0 / 6,6 |
| A2 página 2, koi quieto a la vista | 60 s | **69,1 % (82)** | **18,9 % (37)** | 538 (736) | 1 / 10,8 |
| A3 página 2, ventana de 60 s que incluye 5 toques de comida | 60 s | **71,3 % (93)** | 17,2 % (27) | 483 (736) | 0 / **8,2** |

- El pico de quickshell durante los toques fue 93 % (segundo del toque), pero **no hay tirón**: el peor retraso de fotograma en la
  ventana fue 8,2 ms (con 8,3 ms por fotograma a 120 Hz, es menos de un fotograma). Esto desmiente la sospecha F4 del plan (tirón por `trips`),
  al menos con 2 peces y 5 toques.
- Confirma los 68–72 % de `PRUEBAS-20261205.md` E8. **Nuevo dato: Hyprland sube de 0,4 % a ~18 %** con el koi a la vista; el coste
  no es solo del shell, también de la composición.
- Fase 0, puntos 2 (variantes OWL) y 4 (tema claro) y la atenuación (F6): **no se hicieron** (fuera de este encargo).
- Capturas: `archivo/capturas/koi-20261206/A1-pagina1.png`, `A2-pagina2-quieto.png`, `A3-toques-comida.png`.

## B. Prueba G0: ShaderEffect en un widget de usuario

Carpeta `deploy/omamobile-tablet/widgets/uke.koi-prueba/` (`manifest.json`, `Widget.qml`, `pond.frag`, `pond.frag.qsb`).
Shader GLSL 440 compilado en el PC con `/usr/lib/qt6/bin/qsb --glsl "100 es,120,150" --hlsl 50 --msl 12` (las mismas opciones que el
`seekbar_wave.frag.qsb` de serpbar, que se vio con `qsb -d`: SPIR-V + GLSL 100 es/120/150 + HLSL 50 + MSL 12). Contenido: agua de 3 tonos,
tramado Bayer 4x4 fijo (sin arrays, por compatibilidad con GLSL ES 100), ondulación lenta y un pez-cápsula naranja con ojo que recorre una
elipse; todo evaluado en `floor(uv*artSize)`, con `artSize = (floor(w/5), floor(h/5))` (≈ 210x79 en la casilla 4x2). Uniforme `time` movida por un `Timer` de 83 ms
(12 fps) con `running: shown && !editing`.

- **Carga:** sí, a la primera, sin errores. `omamobile-widget scan`: `status ok`, qmllint sin errores, **no pide aprobación** (sin capacidades).
  Tres avisos SLOW, esperados: «uses layer.enabled», «uses a blur, shadow or shader effect», «has a timer faster than once a second».
  Único mensaje en el log: `WARN quickshell.qmlscanner: Module path ".../widgets/uke.koi-prueba" is outside of the config folder` (inofensivo; ya existe con `uke.navidrome-home`).
- **Nitidez:** píxeles de arte cuadrados y nítidos en las dos variantes, sin suavizado visible. Se anima (dos capturas con md5 distinto).
  Tamaño de píxel de arte en pantalla: 5 px lógicos = 10 px físicos.
- **Parada:** con la página 1 delante el consumo vuelve a la línea base; con una app (foot) delante, quickshell 0,7 % y Hyprland 0,8 % durante 20 s
  (B-b-app-delante), GPU a 255 MHz. El `shown` del host funciona.

| Variante | Ventana | quickshell media (máx) | Hyprland media (máx) | GPU MHz media (máx) | late / max_late_ms |
|---|---|---|---|---|---|
| a) ShaderEffect 210x79 con `layer.textureSize`, `layer.smooth: false` y escalado ×5 | 60 s | **11,1 % (14,9)** | **10,3 % (13)** | 491 (736) | 1 / 10,9 |
| b) ShaderEffect a tamaño completo, cuantizado en el shader | 60 s | **10,6 % (12,3)** | **10,3 % (17)** | 478 (736) | 1 / 8,4 |
| a) página 1 (oculto) | 31 s | 2,5 % (incluye el gesto de deslizar, pico 32) | 3,0 % (pico 51) | 267 | 0 / 6,3 |
| b) página 1 (oculto) | 30 s | 3,1 % (pico 37) | 3,9 % (pico 51) | 287 | 0 / 6,2 |
| b) con app delante | 20 s | 0,7 % (2) | 0,8 % (7) | 255 | 0 / 6,0 |

(Las ventanas «oculto» arrancan justo tras el deslizamiento y llevan su pico; no son un régimen estacionario limpio.)

- Capturas: `B-a-captura.png`, `B-a-captura2.png`, `B-b-captura.png`, `B-b-captura2.png`, `B-b-app-delante.png`, `B-b-vuelta.png`.
- Comparación con el koi OWL: quickshell 69 → ~11 % (÷6), Hyprland 19 → ~10 %. **El criterio del plan (< 8 % de un núcleo) no se cumple con este widget de prueba**: queda
  en ~11 % con un shader trivial y un único pez. Hyprland sigue en ~10 % porque cada fotograma sigue ensuciando la superficie del shell
  (12 fps de repintado de ~1050x400 lp). Hay un suelo de coste fijo por repintar+componer que conviene medir con un shader aún más trivial
  y con 6 fps antes de prometer < 8 %.
- Las dos variantes cuestan lo mismo (diferencias dentro del ruido); la **a** es la preferible porque la GPU evalúa 16 600 píxeles
  en vez de ~2,1 M y el escalado entero sin suavizado salió limpio. No se pudo distinguir su coste de la **b** en CPU; en GPU la frecuencia media es parecida (491 vs 478 MHz).
- No hizo falta corregir nada (0 reintentos).

## Veredicto G0

**Vale la vía del shader (variante a recomendada, b también funciona).** Un widget de usuario QML carga un `.qsb` con `Qt.resolvedUrl`, sin
capacidades ni aprobación, dibuja pixel-art nítido y se detiene fuera de vista. Pendiente: la cifra de ~11 % está por encima del objetivo, así que G1
debe medir el suelo de coste (fps menor, menos área, sin `layer`) antes de dar por bueno el objetivo < 8 %.

## C. Estado final de la tablet

- `home.json` restaurado a los bytes exactos del estado base: sha256 `0e2d933713c9523ca16f7d5b494632ea7c7c39ee48e10d30f49fb8169f55ed63` (la copia
  `home.json.bak-koi-pruebas` se sobrescribió con ese estado y se deja).
- **Incidencia:** al restaurar, el shell ignoró la primera escritura porque `Home.qml loadText()` descarta un texto igual al último que escribió él
  (`text === lastWritten`) y siguió mostrando la tarjeta de error «No widget called uke.koi-prueba». Se arregló escribiendo el mismo JSON con un salto de línea
  final (el shell lo recargó) y volviendo a poner el original (que el shell ignora por igual). Conviene recordarlo al restaurar un `home.json` a mano.
- Widget de prueba borrado de la tablet (`~/.config/omamobile/widgets` solo tiene `uke.navidrome-home`); copia en el repo.
- Captura final con el koi OWL de vuelta: `archivo/capturas/koi-20261206/C-restaurado.png`. `find /home/omarchy -user root` = 0.
- Ningún `foot` ni app abierta (el que se lanzó para la prueba «app delante» se cerró con `pkill -x foot`; no había otro). Turno `pantalla` soltado.
- Temporales de la tablet (`/tmp/koi-cap`, `/tmp/med.py`, `/tmp/setv.py`) borrados.
