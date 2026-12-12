# KOI F9 — pantallazo negro y «muchos peces de golpe» (10-dic-2026)

Sesión `koi-negro`, turno `pantalla` 17:22–17:39 (esperé de 16:59 a 17:22: lo tenían `grabador` y `lapiz-archivos`). Encargo: el dueño probó `uke.koi` con el dedo y dijo
«El widget de los peces de vez en cuando se pone en la pantalla en negro y luego sigue. Aparte, aparecen un montón de peces rápidamente».
Capturas en `archivo/capturas/koi-20261206/f9/` (ráfagas `grim -g` a escala 0,25, dos clientes en paralelo, ~12 capturas/s en total; nunca wf-recorder).

## 1. Fallo 1: la casilla se queda negra un momento y sigue

**Causa (reproducida):** cada `host.saveSettings({estado})` del widget pasa por `Home.setConfig` → `commit` → `layout` nuevo → el `Repeater` de la página
rehace **todas** sus casillas (`Home.qml` 1500–1505 + `commit`, 208–213). El koi recién creado tarda en pintar: subsuperficie nueva (`WindowContainer` + `Window`),
`ShaderEffect` nuevo y estado tras el `Timer tamano` de 300 ms. Mientras, la casilla enseña la tarjeta vacía (oscura, con el fondo transparentándose) y luego agua sin peces.

El widget guardaba **con la casilla a la vista**: el `Timer` de 30 s llamaba a `guardar(false)` en cuanto había algo «sucio» (una comida, `st.sucio++`) y habían
pasado 3 min, y los eventos mayores (cría, muerte) guardaban al momento. Por eso «de vez en cuando» y siempre poco después de dar de comer.

Evidencia:
| Prueba (código viejo, HEAD) | Resultado |
|---|---|
| `e2`: rehacer la página a la vista (fusionar `{"f9":1}` en `w7.config`, 17:24:10) | **0,7 s de casilla vacía** (brillo 29,7 contra 69,6) **+ 0,3 s de agua sin peces**, luego sigue igual (`02-antes-rehacer-pagina.png`) |
| `e5`: dar de comer 17:27:40, abrir los ajustes rápidos 17:27:56 y cerrarlos 17:28:11 | el propio widget guarda a las **17:28:13** (inotify: `MOVED_TO home.json`) y la casilla sale negra 12,0–12,9 s y vacía hasta 13,1 s (`03-antes-cerrar-ajustes-rapidos.png`) |
| `e1`, `e3` (calma; toque en el agua) | 0 caídas en 30 + 219 capturas |
| Cambio de shader completo → calma (2,5–3 s después de cada rehacer, en `e2`) | 0 caídas: **el cambio de `pond.frag.qsb` a `pond.base.frag.qsb` no deja la casilla en negro** |

Descartado con esto: recompilación del shader y paso completo↔calma (no se ve ningún fotograma vacío en el cambio), pausa fuera de la vista (al volver de la página 1 se ve
bien), relogin (no hace falta: se reproduce con la shell de las 17:29). Apagar la pantalla **no se probó** (no hay una orden de DPMS segura con `hyprctl` 0.57 sin turno de sistema);
con el arreglo, apagar la pantalla deja la casilla oculta, así que el guardado cae ahí y no se ve.

**Arreglo (Widget.qml + koi.js):**
1. `K.tocaGuardar(c)`: nunca guarda con el estanque a la vista ni durante un hundimiento. Al ocultarse se arma `guardarOculto` (8 s; un vistazo a los ajustes rápidos
   no rehace la página); oculto, el `Timer` de 30 s sigue guardando cada ≥ 3 min si hay cambios. La caché (`setCached`) sigue igual, así que nada se pierde al rehacerse.
2. Si otro rehace la página (otro widget, edición, un `home.json` editado a mano), la casilla nueva: crea el estado **desde la caché sin esperar los 300 ms**
   (`crearYa`), escribe las uniformes en cuanto existe el `ShaderEffect` (`rehacerDestino` directo) y **pinta en la escena** hasta que la subsuperficie ha entregado
   2 fotogramas con uniformes (`subListo`, `Window.onFrameSwapped`); el `Estanque` de la subsuperficie es invisible hasta tener uniformes.

Después (instalado 17:32: `koi.js` `ed2504c2…`, `Widget.qml` `5bbc6d25…`, iguales en la tablet y en git; la instalación de 17:29 no llevaba aún `crearYa` y dejaba 1 captura negra + 0,3 s de agua vacía):
| Prueba (código nuevo) | Resultado |
|---|---|
| `d3`, `d4`: rehacer la página a la vista desde fuera | 0 y 1 captura vacía (≤ 0,15 s; antes 0,7 s + 0,3 s de agua vacía). Sin agua sin peces (`07-despues-rehacer-pagina.png`) |
| Dar de comer 17:33:44 y mirar 4 min 20 s | **ninguna escritura de `home.json`** del widget mientras se ve (inotify) |
| `d5`: ajustes rápidos abiertos 15 s y cerrados | 0 caídas al destaparse (`05-despues-cerrar-ajustes-rapidos.png`) |
| Pasar a la página 1 (17:38:06) | guarda a las **17:38:15** (8 s oculto); `d6`: volver a la página 2 → peces desde el primer fotograma (`06-…`) |

Queda: el fotograma (≤ 150 ms) en que se rehace la casilla cuando la página la rehace **otro**; quitarlo del todo pide que el inicio no rehaga las casillas al cambiar
la `config` de una (parche de `Home.qml`/`HomeModel`, fuera de este encargo).

## 2. Fallo 2: «aparecen un montón de peces rápidamente»

**La hipótesis del forzado de fecha es falsa.** `settings.fecha` solo llega a `Re.farolillos` y a `claveClima` (Widget.qml); `Koi.step/ponerAlDia/cargar` reciben siempre
`Date.now()` (ahora además lo comprueba `test-f9.js`). El estado del dueño es coherente con el reloj real:

| Copia | `ah` (reloj) | `ud` | peces (id: nacimiento) | huevos |
|---|---|---|---|---|
| `bak-koi-opt` 6-dic 13:24 | 6-dic 13:24 | 5-dic | 1, 2 (adultos) | **3** puestos el 6-dic |
| `bak-koi-f2/f4` 10-dic 03:35 | 10-dic 02:19 | 9-dic | 1, 2 + **3, 4, 5 (6-dic 00:00)** | 0 |
| actual 17:38 | 10-dic 17:38 | 9-dic | 1, 2, 3, 4, 5; `id` 6; `gn` 2 | 0 |

**Causa:** la única puesta (3 huevos, 6-dic) eclosionó **entera** al cerrarse el día y las 3 crías nacieron el mismo instante, así que pasaron a joven casi a la vez
(fórmula de `etapa` con sus comidas: el 9-dic a las 18:20, 21:40 y 23:40). De alevines (4 px, en banco tras un adulto) se ven poco; de jóvenes son peces de 11 px y los más
rápidos (14 px/s, reacción 0,05–0,3 s a la comida). Para el dueño, de 2 peces se pasó a 5 de golpe y moviéndose deprisa. Población dentro de 1..6, sin días de más ni peces fantasma.
Además, con varias crías a la vez solo hay 2 brillos en el shader (`bri0..1`): la tercera entraba sin brillo.

**Arreglo (koi.js):**
- Un huevo por día: el huevo k de una puesta eclosiona al cerrarse el día de la puesta + k (el nido va quedando con menos huevos), y por tanto cada cría pasa a joven un día distinto.
- La cría recién salida espera en `st.entrada` (cuenta para la población, el álbum y los nombres; en `guardar`, `p[12] = 1`) y **entra en el agua de una en una y a la
  vista**: la primera 1,5 s tras mostrarse, las demás cada 6 s, junto al nido y con su brillo, también tras días sin mirar. En los días sin mirar, los adultos que aún esperan
  cuentan para la puesta (no para el cortejo en vivo) y pueden morir de viejos.
- `separar` (empujón entre cabezas) ahora mira el cuerpo entero (`valido`) y no solo la cabeza: el cambio de trayectorias destapó en `test.js` («vivo 90 d») un viejo parado
  cuya aleta salía 0,2 px del margen al empujarlo.

**Estado del dueño: no hay que restaurar nada** (ni días de más ni peces de más; nada pendiente de entrar). Si se quisiera volver al de antes de las pruebas de hoy, el más
reciente es `home.json.bak-koi-f5` (05:33, mismos 5 peces); jq preparado, **no aplicado**:
```bash
# EN la tablet, como USUARIO-uke (copia antes): w7.config.estado <- el de home.json.bak-koi-f5
H=/home/omarchy/.config/omamobile/home.json; cp -a $H $H.bak-koi-f9
jq --slurpfile b $H.bak-koi-f5 '(.pages[].items[]|select(.id=="w7")|.config.estado) = ($b[0].pages[].items[]|select(.id=="w7")|.config.estado)' $H > $H.tmp && mv $H.tmp $H
```
(con la shell abierta, la caché en memoria pisaría el fichero en el siguiente guardado: haría falta reiniciar la shell después).

## 3. Pruebas
- `node test.js` TODO EN VERDE (incluye clima, criaturas, F2, F4, F5 y el nuevo F9), `test-giro.js`, `test-f2.js`, `medir/test-reloj.js` y `test-f9.js` (30 comprobaciones): en verde.
- `test-f9.js`: `tocaGuardar` nunca con el estanque a la vista; Widget.qml no guarda al ocultarse sino con `guardarOculto`; ningún forzado llega al reloj del ciclo de vida;
  una puesta de 3 eclosiona 1-1-1 en tres días y sus crías pasan a joven en días distintos; tras 6 días sin mirar, 3 crías entran a 1,5 / 7,6 / 13,7 s, una a una y con brillo;
  guardar/cargar conserva las que esperan; un estado o una caché de antes de F9 cargan; 400 días con vistazos: población 1–6, 11 crías, ninguna a menos de 6 s de otra.
- `test.js`: el visitante ahora eclosiona a `st.entrada` y entra con brillo al verse; `vivos()` cuenta las que esperan.
- Shaders sin cambios (no hubo que compilar `.qsb`); widget instalado 909 KiB (< 1024).

## 4. Tablet y cierre
- Instalado con `medir/instalar-koi.sh` dos veces (17:29 y 17:32; copias `uke.koi.bak-20261210-172939` y `-173211`) y `omarchy-restart-shell` (sin turno de la sesión de avisos).
- **Toque fantasma** al reiniciar la shell a las 17:29:53: `gtk-launch com.anthropic.Claude.desktop` (uwsm 17:29:54), antes de mi deslizamiento de las ~17:30:02; lo cerré
  (era una ventana que provocó mi reinicio). En el segundo reinicio no pasó.
- Al acabar: `w7.config` = `{estado}` sin forzados (`{}` + estado: 5 peces, `ah` 17:38), audio 0,40 sin silenciar, «Stay awake» intacto (inhibidor `serpbar-cafeina` 3526943,
  el mismo de antes), 0 ficheros de root en el home (los 4 de `tutor-f0/` ya no estaban), sin grim ni wf-recorder, sesiones de captura **1 antes y 1 después** (la del
  xdph que dejó el botón «Grabar» de la sesión grabador; el encargo decía 0), espacio de trabajo 1 con Folio como lo encontré, ficheros temporales borrados, turno soltado 17:39.
