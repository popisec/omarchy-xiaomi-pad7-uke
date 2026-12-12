# uke.koi F4: reacciones a la tablet (10-dic-2026, sesión koi-f4)

Widget `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/`. Plan: `docs/planes/PLAN-KOI-NOCHE-20261210.md` (F4, D4). Fuentes con fichero:línea:
`docs/planes/koi-noche/FUENTES-F3-F4.md` §2–§5. Diseño: `DISENO-KOI-20261206.md` §8.3; `koi-ab/ELECCION-FINAL.md` (farolillos **C2**, fuegos **C**, luciérnagas **B**,
luz de `diseno/c/luz.py` solo en las fuentes grandes). Capturas: `archivo/capturas/koi-20261206/f4/`.

## Qué se hizo
| Pieza | Fuente | Dónde | Shader |
|---|---|---|---|
| **Gota** por aviso nuevo | `FileView` (solo lectura, `watchChanges`) sobre `~/.local/state/omarchy/notifications/live.json` de `uke.avisos` | `reacciones.js:avisos/gota`, `Widget.qml` (`leerAvisos`), `pond.frag:gota` | calma (evento corto: 12 fps 1,7 s) |
| **Cargando**: agua 14 % hacia `#e3a36f` (sube y baja en 4 s) + 3 luciérnagas B que vagan ~2 px/s y parpadean (encendida/tenue/apagada, ciclos de 4,5–5,9 s) | UPower `displayDevice.state === Charging` (como `BatteryWidget.qml:16-21`) | `reacciones.js:step/luciernaga`, `pond.frag:main` (tinte), `luciernagas` | calma |
| **Música**: nenúfares cabecean 1 px (medio segundo de cada segundo, desfasados), anillo suave cada 2 s bajo el grande (radio 9→16), cola +30 % | MPRIS: algún reproductor con `isPlaying` (como `MediaWidget.qml:17-25`) | `reacciones.js:uniformes`, `koi.js:espina(…, extra)` (`st.ampCola`), `pond.frag` (anillo `mus`) | calma |
| **Farolillos C2** todo el día en `FECHAS_FAROLILLOS` = 16-10, 31-12, 22-04, 23-01 (D4, lista en el código, sin ajuste) | fecha local en el bloque lento de 20 s de `Widget.qml` | `reacciones.js:farolillos`, `pond.frag:farolillos` (luz vela r18 + charco r26 de `luz.py` con `borde`/`tope`/`realce`, reflejo tembloroso, llama de 3 posturas, cabeceo 1 px) | calma |
| **Fuegos C** el 1-ene 00:00–00:10 | ídem (pueden empezar hasta 20 s tarde) | `reacciones.js:pasoFuegos` (un estallido cada 0,45–1,3 s, ≤ 3 a la vez, 7 fotogramas de vida a 8 fps), `pond.frag:fuegos/estallido/fueLuz` (peonía, palmera, anillo; luz cercana 13·r + ambiente) | completo, 12 fps, solo mientras duran |
| **Lápiz cerca** | — | — | **no disponible**: nada en la shell da proximidad/hover del lápiz a QML (`FUENTES-F3-F4.md` §4; `/run/uke-lapiz.sock` es de entrada). No se hizo |

Detección de avisos (receta de FUENTES §2): la primera carga **solo memoriza** las `key`; después, una gota por cada `key` no vista con `ts·1000 > ahora − 10 s`.
No dispara al arrancar, al reconstruirse la página (el widget se recrea y vuelve a cebar), con las actualizaciones en sitio (misma `key`), ni con un fichero a medio escribir.
Red de seguridad: `reload()` en el bloque lento de 20 s. **Medido en la tablet**: el reemplazo atómico (tmp + `mv`) sí llega por `watchChanges` (la gota sale a ~0,5 s de escribir).
Solo se leen `key` y `ts`; el `live.json` real no se escribe nunca.

Ajustes de prueba (`config` de `w7`): `avisosRuta` (otro fichero con el formato de live.json; la prueba usa `~/.local/state/uke-koi/live-prueba.json`), `pruebaAviso` (al cambiar
de valor, una gota), `cargando` (true|false), `musica` (true|"pausa"), `fecha` ("dd-mm"), `fuegos` (true). Las uniformes F4 salen siempre con las mismas claves
(`Widget.qml` memoriza la lista cada 20 s). Herramientas: `f4/render-f4.sh` (PC), `f4/tablet-f4.sh` (`aviso`, `audio`, `instalar-b`, más lo de `f2/tablet-f2.sh`).

## Pruebas
- `node test.js` (con `test-f4.js`: 1653 comprobaciones), `node test-giro.js`, `node medir/test-reloj.js`: en verde. `test-f4.js`: farolillos los cuatro días a 00:59, 09:59 y 23:59 y
  ningún otro (7 vecinos); fecha forzada; fuegos 00:00 y 00:09 sí, 00:10 / 31-dic 23:59 / 01:05 / 1-feb no; avisos: cebado sin gota, misma key = nada, key nueva reciente = 1,
  actualización en sitio = 0, key de hace 23 s = 0, tres nuevas = 3, JSON a medio escribir/vacío/objeto = 0, memoria acotada; gota en el tercio de arriba, cola de 3; carga
  0,07 a 2 s y 0,14 a 4 s, luciérnagas dentro, ≤ 1 px por fotograma, parpadean; música: anillo cada 2 s del nenúfar grande, cabeceo 1 px, `ampCola` 1,3, espina más abierta;
  farolillos lejos de nenúfares; fuegos ≤ 3, los 3 tipos, pesado/corto solo mientras duran.
- `.qsb` compilados en el PC (`qsb --glsl "100 es,120,150" --hlsl 50 --msl 12`, con y sin `-DT2FULL`). PC (`f4/render-f4.sh ESCENA DIR`, escenas `gota cargando cargandoNoche
  musica farolillosDia/Tarde/Noche fuegos`) para iterar; la evidencia es la de la tablet.

## En la tablet (turno `pantalla`, `grim -g` en bucle, nunca wf-recorder ni notify-send)
Copia B como widget aparte (`uke.koi.f4b`) y `w7` cambiando de tipo con jq (sin reiniciar la shell para el ABAB). Casilla 210×74 de arte (1050×370 lógicos).
`grim` sacó ~4,7 fps reales (png y jpg): los GIF van a esa cadencia (se pierden fotogramas de los eventos de 8–12 fps).

| Captura | Forzado | Qué se ve |
|---|---|---|
| `gota-aviso.gif`, `gota-aviso-anillos.png` | `avisosRuta` → fichero de prueba con `[]` y luego `[{"key":"uprueba…","ts":ahora}]` (como 1001) | píxel claro y anillos 2 y 4 en el tercio de arriba, a ~0,5 s de escribir |
| `cargando-noche.gif`, `cargando-dia.gif`, `cargando-dia.png` | `cargando: true` | agua más cálida y tres luciérnagas que vagan y parpadean |
| `musica.gif`, `musica-pausa-calma.png` | `musica: true` / `"pausa"` | anillo bajo el nenúfar grande cada 2 s, cabeceo; en pausa, calma |
| `farolillos-noche.png`, `-tarde.png`, `-dia.png`, `farolillos-noche.gif` | `fecha: "16-10"` + `momento` | tres faroles de pie con su luz (entera de noche, mitad al atardecer, casi solo el papel de día), reflejo que tiembla |
| `fuegos-nochevieja.gif`, `fuegos-nochevieja-estallido.jpg` | `fuegos: true`, noche | estallidos con su luz rosa/oro/azul sobre el estanque |

**Sesiones de captura de Hyprland** (`herramientas/sonda/hypr-sesiones-captura.py`): **11 443 antes, 11 443 tras las ~270 capturas, tras los dos ABAB y tras reiniciar la shell**: no sube.

## Consumo (ABAB intercalado ×3, 60 s, página 2, de día forzado, ws 3 sin ventanas; filas `f4-*` de `medir/resultados.csv`)
Orden de cada ronda: A-calma, B-calma, B-cargando, B-musica, B-farolillos (A = `uke.koi` de HEAD 6c10e809 instalado; B = esta versión como `uke.koi.f4b`;
`momento: "dia"`; los forzados como en las capturas). 15 filas válidas, todas con ws 3 sin ventanas; cargador «Full».

| Situación | qs % (r1 / r2 / r3) | mediana qs | Δ vs A | mediana Hyprland | mediana GPU de qs |
|---|---|---|---|---|---|
| A calma (anterior) | 11,50 / 11,42 / 10,97 | **11,42** | — | 21,9 | 6,22 |
| B calma | 10,82 / 10,85 / 11,12 | **10,85** | −0,57 | 21,9 | 8,01 |
| B cargando (tinte + 3 luciérnagas) | 10,50 / 11,67 / 11,80 | **11,67** | **+0,25** | 22,1 | 8,05 |
| B música (cabeceo + anillo + cola) | 11,23 / 11,47 / 11,88 | **11,47** | **+0,05** | 21,8 | 8,18 |
| B farolillos (3 faroles C2 con su luz) | 11,35 / 10,95 / 10,77 | **10,95** | **−0,47** | 22,2 | 8,37 |

**CPU dentro del presupuesto de calma (+0,5 pt) en las tres piezas largas; ninguna se apagó.** Hyprland igual (~22 %, inflado por las 11 443 sesiones viejas).
**Hallazgo: la GPU de quickshell sube ~1,8 pt (6,2 → 8,0) con el shader nuevo incluso en calma** (columna `qs_gpu`, % de tiempo de motor GPU del proceso): es el
coste de tener más código en el shader de calma aunque sus ramas no se tomen (ocupación/registros). No es criterio del plan (mide CPU), pero queda para F7.
Segundo intento (fallido): sacar los farolillos a una **tercera variante** `pond.farol.frag.qsb` para que la calma volviera a ser ligera. Con tres `.qsb` de 5 destinos
el widget pasa de **1024 KiB** (`omamobile-widget`: `MAX_BYTES = 1 << 20`, «too big»: la casilla sale en rojo y no carga): las filas `f4v-C-*` de `resultados.csv` (qs 1 %)
son esa copia sin cargar y se descartan; la única válida, `f4v-A-calma-1` = 11,33. Se volvió a la versión medida (farolillos en la calma). Para bajar la GPU de la calma
haría falta recortar el `.qsb` (p. ej. sin `--hlsl`/`--msl`, inútiles en Linux) o mover código a una variante: decisión para F7.

## Qué difiere del diseño
- **Cargando** = estado `Charging` de UPower; «lleno y enchufado» (`Full`, lo normal de la tablet en el cargador) **no** cuenta, para que el estanque no esté cálido siempre.
- Luciérnagas: 3 (el diseño dice 2–3); al desenchufar no salen volando: se apagan de una en una mientras el agua se enfría (4 s).
- Música: el cabeceo es un pulso fijo de 1 s (no sigue el compás; el diseño pide «sin compás falso» en el sentido de no inventar ritmo: es un vaivén regular).
- Farolillos: posiciones fijas en el estanque (20 %/36 %, 60 %/50 %, 86 %/10 % del lienzo) que derivan 2 px; no derivan con el viento. Van en el shader de calma (una tercera
  variante no cabe en el límite de 1024 KiB del widget, ver Consumo).
- Fuegos: los tres tipos al azar (no siempre peonía-palmera-anillo); el `hsh` de la maqueta se sustituyó por el hash del shader (`hw`), así que las ascuas caen en otros sitios.
- Lápiz: no hecho (no disponible).

## Despliegue final
`medir/instalar-koi.sh` (copia previa `~/.config/omamobile/uke.koi.bak-20261210-052917`); el widget instalado medía 1 040 765 B (a 7,8 KB del límite), así que
`instalar-koi.sh` ya **no copia `pond.frag` ni `esquinas.frag`** (fuentes, no hacen falta en la tablet) y se quitaron de la carpeta instalada: 917 124 B, `omamobile-widget check` = ok.
Shas iguales a los medidos (`Widget.qml` f89ca7be…, `pond.base.frag.qsb` 32b4b5e0…, `pond.frag.qsb` 909c7788…, `reacciones.js` 4fd69b53…). `w7` vuelto a `user:uke.koi`
con `config` = `{estado}` (sin forzados); copias `uke.koi.f4b`/`.f4c` y el fichero de prueba `~/.local/state/uke-koi/` borrados; copia de `home.json` en `home.json.bak-koi-f4`.
`omarchy-restart-shell` con `medir/relanzar-shell.sh` (turno `pantalla` propio; `uke-turno estado`: ningún otro turno, la sesión de avisos sin turno).
Tras el reinicio: `final-tablet-noche.png` (calma: hoy no hay farolillos, la tablet está «Full», sin música). Audio silenciado durante las pruebas y devuelto a 0,40 sin silenciar;
`find /home/omarchy -user root` = 0; sin inhibidores propios; turno soltado.

## Pendiente
- GPU de la calma +1,8 pt (arriba). Margen de tamaño del widget: ~130 KB con los dos `.qsb` actuales; F5 (álbum) debe contarlo.
- La gota con avisos **reales** no se probó (prohibido `notify-send`): el camino probado es el mismo parser y el mismo `FileView` sobre otro fichero con el mismo formato.
- Música y carga reales no probadas (sin reproducir audio; la tablet estaba «Full», no «Charging»). [HIPÓTESIS] `Mpris.players.values` e `isPlaying` se comportan como en `MediaWidget`.
- Los fuegos solo se ven el 1-ene a las 00:00–00:10 (pueden empezar hasta 20 s tarde); grabados con `fuegos: true`.
