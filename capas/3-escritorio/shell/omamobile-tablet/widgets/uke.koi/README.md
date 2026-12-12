# uke.koi (G1, 6-dic-2026)

Estanque de koi en pixel-art para el inicio de omamobile. Un unico `ShaderEffect` dibuja el estanque a resolucion de arte
(`floor(ancho/5) x floor(alto/5)`, ~212x80 en 4x2) con `layer.textureSize` y escalado entero sin suavizado. Diseno visual en
`docs/planes/DISENO-KOI-20261206.md` (referencia ejecutable: `diseno/maqueta.py`). Inspirado en «koi pond» de Simon Schubert (MIT).

- `Widget.qml`: contrato de widget de usuario; reloj `Timer` (solo con `shown && !editing`), toque -> pienso + onda, hora del dia -> paleta.
- `koi.js` (`.pragma library`): logica pura (nado con giro maximo, margenes, pienso, saciedad, uniformes). `node test.js` la prueba.
- `pond.frag` -> `pond.frag.qsb`: agua, piedras, hasta 6 peces completos, 8 alevines, huevos, 2 nenufares (+loto), pienso, ondas, burbujas, luna.

G1 = dos adultos (kohaku y ogon). Sin ciclo de vida, persistencia ni nombres (G2).

## Ajustes (`config` en home.json)
| clave | por defecto | efecto |
|---|---|---|
| `fps` | 8 | fotogramas/s de dia en calma (2-30); `fpsToque` 12 mientras hay onda o pienso; `fpsNoche` 6 (admite 5 y 4) |
| `momento` | `"auto"` | `"auto"` (hora real), `"dia"`, `"tarde"`, `"noche"` |
| `demo` | false | anade un viejo showa, un joven sanke, 4 alevines y huevos (como `escena()` de la maqueta) |
| `quieto` | false | peces parados (para comparar capturas con la maqueta) |

## Compilar el shader
```bash
/usr/lib/qt6/bin/qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o pond.frag.qsb pond.frag
```
Sin arrays de uniformes (GLSL ES 100): 6 peces x 4 `vec4`, 8 alevines, 3+4+3 `vec4` de pienso/ondas/burbujas.

## Volver al koi OWL
En `~/.config/omamobile/home.json` poner `"type": "owl:simonschubert.koi-pond"` y `"config": {"owlState": {}}` en el item; el shell
ignora una escritura cuyo texto es igual al ultimo que escribio el mismo (anadir un salto de linea final y volver a escribir).

## G3 (diseno final)
`pond.frag` pinta el diseno de `diseno/final.py` (agua C, peces B, asagi/bekko C, hundimiento, loto/rana/libelula con `atlas.png`, luna C). `atlas.png` se genera con
`python3 atlas.py`; `pondu.js` completa las uniformes de `koi.js`. Ajustes nuevos: `fps`, `fpsToque`, `fpsNoche` (hoy 8 / 12 / 6 por decision del dueno; G3 propuso 6 / 12 / 4), `t0`, `luna`. Informe: `docs/informes/apps-escritorio/KOI-G3-20261206.md`.

## Optimización (6-dic, KOI-OPTIMIZACION-20261206)
El estanque se pinta en su propia subsuperficie (`WindowContainer` en `Widget.qml`; dibujo en `Estanque.qml`; esquinas en `esquinas.frag(.qsb)`,
mismo `qsb` de arriba). Con edición/hojas/aviso (`host.covered`) se pinta dentro de la escena, quieto. Ajustes vigentes: `fps` 8 (día), `fpsToque` 12
(tocar/comer/cortejo/hundimiento), `fpsNoche` 6, `siesta` false (2 fps tras 90 s sin tocar el inicio), `sub` true (false = como G3), `radio`
(esquinas; por defecto `host.cornerRadius`), `prueba` (solo para medir: `vacio`, `sinPintar`, `soloTiempo`). Instalar: `medir/instalar-koi.sh` +
`omarchy-restart-shell`. Necesita el parche de `WidgetHost.qml`/`Home.qml` de omamobile-tablet (`covered`, `lastTouch`, `cornerRadius`); sin él
funciona igual salvo que en modo edición la subsuperficie solo se esconde por `editing`.

## Estaciones y clima (T1, KOI-T1-ESTACIONES-20261206)
`clima.js` (logica pura, `node test-clima.js`, tambien dentro de `node test.js`) y el final de `pond.frag`: estacion por fecha real con transicion de 7 dias
(hojas de otono B, petalos B), tinte del agua por banda de temperatura (<=2, 3-9, 10-19, 20-27, >=28 °C, bordes de 1 °C), hielo C (solo si <= 2 °C; escarcha
fina las mananas muy frias del invierno), copos si nieva, niebla C (mananas frias hasta las 10 h), sombra de nube B (cielo cubierto), orilla seca B (>= 28 °C) y
viento (deriva acumulada a pasos del agua). Datos: `host.weather()` (parche `omamobile-tablet:` en `WidgetHost.qml`; sin red: la respuesta en memoria del widget del
tiempo del inicio o `~/.local/state/omamobile/weather.json`); sin dato, 15 °C y despejado. Ajustes para forzar: `estacion` (`primavera|verano|otono|invierno|ninguna`),
`temp` (°C), `cielo` (`despejado|nublado|cubierto|niebla|lluvia|nieve` o 0..1), `viento` (km/h), `vientoDir` (grados de donde viene), `hora` (0..24, para la niebla).
Uniformes nuevas: `hie`, `est`, `ven` (y `amb`/`amb2`); cambian cada ~20 s como mucho, salvo `ven.xy` (deriva) que cambia con el reloj lento del agua.

## Criaturas, toques y secretos (T2, KOI-T2-CRIATURAS-20261206)
`criaturas.js` (logica pura, `node test-criaturas.js`, tambien dentro de `node test.js`) + el final de `pond.frag` (uniformes `ra nen cre gar bur bur2 tx0..tx3 pie gha..ghd gpa gpb gpc fug`) +
`atlas.png` (rana en el aire, patas, fuente 3x5 en y = 47). Rana C (sale de dia, croa cada 6-10 s, salta a los 1-3 min; 3x con lluvia, no sale con <8 °C),
renacuajos B (21-mar a 10-abr), sombra de garza B (como mucho una al mes, `st.garzaMs` se guarda como `gz`; los peces van bajo los nenufares), toques
(nenufar, pez = burbuja con nombre y edad, piedrecita = 5 toques en una orilla, pez fantasma = 3 toques en la luna de noche, si no pienso) y estrella fugaz
(10-14 de agosto, de noche). Sube a 12 fps solo mientras dura una animacion corta (`Cr.corto`). Ajustes para forzar: `garza` (true), `fugaz` (true | "siempre"),
`rana` (true | segundos que se queda), `renacuajos` (true | n). PC: `t2/render-t2.sh ESCENA DIR` (+ `t2/hoja.py`); tablet: `t2/tablet.sh`.

## Agua y estaciones (F2, KOI-F2-AGUA-20261210)
Todo son **estados largos** y van en el shader de calma (`pond.base.frag.qsb`), con uniformes nuevas `ver llu lib2 cam` (`Estanque.qml`): verano con dos nenúfares más
(final.py: (96,44) r6 con el 2.º loto y (190,62) r6; posiciones en `koi.js:nenufares`), loto cerrado en otoño/invierno y a mediodía con calor, calor ≥ 28 °C (`criaturas.js:pasoCalor`:
a las 12–16,5 h los peces van a la sombra de los nenúfares; de día un «beso» cada 10–22 s = burbuja + anillo con `calma`, que no sube los fps), libélula solo con ≥ 10 °C y una segunda
con ≥ 20 °C, niebla más rala y alargada, sombras de nube a dos peldaños en el corazón, lluvia (anillos de gotas; `cielo` `llovizna|lluvia|tormenta`), relámpago con tormenta
(un fotograma de 0,25 s cada ~45 s: la rampa un tono más clara), crestas con viento > 40 km/h, **loto de recuerdo con caducidad** (D2: `koi.js` `LOTO_DIAS` 30, se marchita
en los 3 últimos; `lo.w` = marchito 0..3) y **camino de piedras por generación** (`piedras(st)`, `cam.x`; 30 por fila, luego una segunda). Pruebas: `node test-f2.js`
(también dentro de `node test.js`). PC: `f2/render-f2.sh ESCENA DIR`; tablet: `f2/tablet-f2.sh` (grim -g en bucle, `f2/grabar-grim.py`; GIF con `f2/gif.sh`).

## Reacciones a la tablet (F4, KOI-F4-REACCIONES-20261210)
`reacciones.js` (lógica pura, `node test-f4.js`, también dentro de `node test.js`) + uniformes `got car lu0 lu1 mus far fa0 fa1` (los dos shaders) y `fu0..fu2` (solo el completo).
- **Gota** por cada aviso nuevo: `FileView` de solo lectura sobre `~/.local/state/omarchy/notifications/live.json` (lo escribe `uke.avisos`); la primera carga solo
  memoriza las `key`; después, una gota por `key` no vista con `ts` de hace < 10 s (las actualizaciones en sitio no disparan). Evento corto: 12 fps 1,7 s, shader de calma.
- **Cargando** (UPower `displayDevice.state == Charging`; «lleno y enchufado» no cuenta): agua 14 % hacia `#e3a36f` en 4 s y 3 luciérnagas B. Estado largo (shader de calma).
- **Música** (MPRIS: algún reproductor con `isPlaying`): nenúfares cabecean 1 px, anillo suave cada 2 s bajo el grande, cola +30 % (`st.ampCola`, `koi.js:espina`). En pausa, calma.
- **Farolillos C2** todo el día en `Re.FECHAS_FAROLILLOS` (16-oct, 31-dic, 22-abr, 23-ene; D4, sin ajuste) con la luz de `diseno/c/luz.py` (vela r18 + charco r26, 20 % de día,
  50 % al atardecer, entera de noche), reflejo tembloroso y llama de 3 posturas. Estado largo (shader de calma).
- **Fuegos C** el 1-ene 00:00–00:10: peonía, palmera y anillo con su luz (cercana 13·r + ambiente). Shader completo y 12 fps solo mientras duran.
- **Lápiz cerca**: no disponible (la shell no da la proximidad del lápiz a QML; `koi-noche/FUENTES-F3-F4.md` §4).
Ajustes de prueba: `avisosRuta` (otro fichero con el formato de live.json, p. ej. `~/.local/state/uke-koi/live-prueba.json`), `pruebaAviso` (al cambiar, una gota),
`cargando` (true|false), `musica` (true|"pausa"), `fecha` ("dd-mm"), `fuegos` (true). PC: `f4/render-f4.sh ESCENA DIR`; tablet: `f4/tablet-f4.sh` (`aviso`, `audio`, `instalar-b`, y lo de `f2/tablet-f2.sh`).

## Álbum (F5, KOI-F5-ALBUM-20261210)
`album.js` (lógica pura, `node test-f5.js`, también dentro de `node test.js`) + `album()` al final de `pond.frag` (**solo en el shader completo**: el de calma no cambia) con las uniformes
`alb alc alx alp at0..at5 apa..ape`. Datos: `koi.js:album()`; fuente 3×5 del atlas con dos glifos nuevos (`-` = 37, `/` = 38; `python3 atlas.py`).
- **Entrar**: pulsación larga (≥ 0,6 s) en el agua (no sobre un pez ni un nenúfar). El inicio entra en edición con 0,5 s en cualquier sitio (`LongPressEdit`): el widget se
  reserva la pulsación que empieza en su agua con `host.claimHold` (parche `omamobile-tablet:` en `WidgetHost.qml`, `Home.qml` y `LongPressEdit.qml`). Sin el parche, el álbum funciona pero el
  inicio pasa antes a edición. La pulsación larga sobre un pez, un nenúfar o fuera del koi sigue entrando en edición.
- **Dentro**: el agua baja al 55 % en 0,4 s, peces/criaturas/reacciones quietos (no se llama a sus `step`; el agua sigue), shader completo a 12 fps. Una ficha centrada: el koi adulto
  (largo 22) con su variedad y su semilla (el mismo `fishBody` del agua), de lado, solo ondula la cola; nombre, fechas («6 DIC - 4 FEB» / «6 DIC -»), «VARIEDAD GEN N».
  Raros (karasu, tancho): marco dorado tramado y nombre en oro. Orden: vivos por edad (mayor primero) y luego muertos (el más reciente primero). Debajo, puntos (≤ 9) o «3/14».
- **Pasar**: toque en el tercio izquierdo/derecho (da la vuelta). Sin deslizar: el deslizamiento lateral es del inicio (cambiar de página).
- **Salir**: toque en el tercio central, pulsación larga, 30 s sin tocar (con fundido); fuera de la vista, pantalla apagada, edición u hojas (de golpe).
- Ajuste de prueba `albumPrueba` (true): historia simulada de 6 meses (`Al.historiaPrueba`: koi.js real con semilla 16 desde el 10-jun-2026, 6 vivos, 14 muertos, un tancho,
  10 generaciones, corrida a hoy) en vez del estanque guardado; con ella no se guarda nada ni se toca la caché. PC: `f5/render-f5.sh HORA SEMILLA DIR`; tablet: `f5/tablet-f5.sh`
  (`pulsar larga:X,Y | toque:X,Y`, en píxeles de arte, con `f5/pulsar.py`).

## Arreglos F7 (KOI-F7-ARREGLOS-20261211)
- **Lluvia** (diseño del dueño): celdas de 12×9 px de arte, una tirada por celda y segundo con desfase propio; gotas de 2–3 pasos (0,5–0,75 s): punto claro de 1 px y
  anillo achatado de radio 1→2 o 2→3 que se trama; un tercio solo punto. Densidad `0,06 + 0,62·llu.x` (llovizna 0,3 < lluvia 0,6 < fuerte 0,9 < tormenta 1).
- **Crestas** de través al viento: `llu.w` = paso a sotavento en 8 rumbos (`pondu.js:sotavento`), la rayita de 2 px va perpendicular y el agua de sotavento baja dos peldaños.
- **Farolillos** que derivan (~1 px cada 3,5 s) hacia donde sopla el viento (`ctx.viento` = `clima.ven`); sin viento (< 3 km/h) una vuelta lenta de 150 s; rebote suave
  en la orilla, rodean los nenúfares y se mantienen a ≥ 20 px entre sí (`reacciones.js:pasoFarolillos/apartar`). En el shader solo pinta el farol más cercano a cada
  píxel (una copia de luz, reflejo y sprite en vez de tres). **Van en el shader completo** (`Re.pesado` en sus 4 fechas; `farolillos: false` los quita): la bisección
  apuntaba a que costaban GPU en la calma, el ABAB no lo confirmó (8,70 vs 8,75); el `.qsb` de calma baja 30 KB. Para volver a la calma: quitar el `#ifdef T2FULL` de
  `farolillos()` en `main` y `|| !!R.far` de `Re.pesado`.
- **Niebla de noche**: paleta gris de luna propia (entre R3 y R6 del agua de noche) y casi entera (antes, la de día al 30 %).
- `reloj.js` acepta 5 fps (divide 60 y 120 Hz): `fpsNoche: 5` deja la noche en ~7,4–7,5 % (por defecto sigue en 6, decisión del dueño).
- Bisección del shader de calma: `-DSIN_F2`, `-DSIN_F4` (ver cabecera de `pond.frag`); herramienta `f7/tablet-f7.sh`.

## Revisión final F7b (KOI-REVISION-FINAL-20261211)
Tabla hecho/distinto/falta contra el diseño en `docs/informes/apps-escritorio/KOI-REVISION-FINAL-20261211.md` (194 / 34 / 5 de 234 reglas). Arreglos pequeños, solo JS (la tablet estaba
suspendida: **en git, sin instalar ni medir**): los nenúfares de verano cuentan como hoja al tocar (`criaturas.js: hojas/sobreNenufar`, anillo sin hundirse); rana y garza no coinciden;
con 20–27 °C los peces dan «saltos a la superficie» (el beso de calma cada 30–66 s, `CALOR.tibio`); el pienso deriva con el viento (`st.viento` = `clima.ven`, la mitad que las hojas,
tope 2 px/s); con helada (≤ 2 °C) los objetivos de nado caen en la caja central. `f7/render-rev.sh ESCENA DIR` renderiza en el PC a 210×74 (el lienzo real de la casilla) las
escenas de `f7/escenas-rev.js` (hundimiento, variedades, viejos, luna) y las de `t2/` y `f2/` (`t2:garza`, `f2:calor`…). Ojo: los renacuajos (3 semanas de primavera) y los
farolillos (4 fechas) usan el shader completo todo el día.

## F9: pantallazo negro y crías de golpe (KOI-F9-NEGRO-Y-CRIAS-20261210)
- **Negro**: `saveSettings` rehace la página entera del inicio (Home.commit → Repeater) y la casilla recién creada salía ~0,7 s vacía (la tarjeta) y ~0,3 s con
  agua sin peces. Ahora el widget **solo guarda con el estanque oculto** (`K.tocaGuardar`; 8 s después de ocultarse o cada ≥ 3 min oculto) y, si otro rehace la
  página, la casilla nueva pinta en la escena hasta que su subsuperficie entrega fotogramas con uniformes (`subListo`) y crea el estado desde la caché sin esperar 300 ms.
- **Crías**: un huevo eclosiona por día y cada cría espera en `st.entrada` para entrar de una en una (1,5 s tras mostrarse, luego cada 6 s) con su brillo. Ver CICLO.md.
- Pruebas: `node test-f9.js` (también dentro de `node test.js`).
