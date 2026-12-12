# Plan de la noche: terminar el estanque koi (10-dic-2026, revisado tras auditoría)

Objetivo: dejar `uke.koi` completo según `DISENO-KOI-20261206.md` (§1–§9) y `koi-ab/ELECCION-FINAL.md`, probado y grabado
**en la tablet**, con el consumo dentro de presupuesto, y por la mañana un artefacto con todo para revisar.

Punto de partida (comprobado 10-dic): G0–G3, giro nuevo, ronda 2 de consumo, T1 (estaciones y clima) y T2 (criaturas y
secretos) en git; último commit del koi `bee7aad9`. La auditoría (subagente Opus, solo lectura) confirmó que ya están hechos:
`host.weather()` con media de 30 min (`WidgetHost.qml:33-73`, `Widget.qml:154,169`), renacuajos, estrella fugaz forzable,
escarcha fina, copos solo si nieva, algas, tercer nenúfar (el de la rana), nombres automáticos sin repetir (`koi.js:136`),
datos del álbum (`koi.js:825`), «tocar un pez» grabado (`t2/pez-burbuja.gif`), fila T2 de consumo, paletas fijas y siesta apagada.

## Cómo se trabaja

- **Diseño mío; implementación por subagentes.** Sonnet para código y pruebas; Opus para lo difícil (presupuesto del
  shader, fuentes del sistema); Fable 5.2 (razonamiento alto) para la revisión de arte de F7.
- **Un solo escritor a la vez** sobre los ficheros del koi (`pond.frag`, `Widget.qml`, `Estanque.qml`, `pondu.js`,
  `koi.js`, `clima.js`, `criaturas.js`, `atlas.*`) **y** sobre los del paquete omamobile (`WidgetHost.qml`, `Home.qml`,
  `HomeSheets.qml`, `bin/omamobile-weather`), que usan otros widgets. Las fases van en serie; en paralelo solo
  investigación o informes.
- **Turnos**: `pantalla` para toques, capturas y reiniciar la shell; `sistema` para medidas de batería, timers de systemd e
  instalar el paquete. Se piden por fase y se sueltan al acabarla; nunca más de 45 min seguidos.
- **Antes de cada `omarchy-restart-shell`**: avisar a la sesión «notificaciones» (reinicia su servidor de avisos) y no
  reiniciar si está probando.
- **Cada fase termina igual**: `node test*.js` en verde → desplegar → reiniciar la shell → grabar en la tablet (pantalla
  entera + recorte) → medir → commit con evidencia.

### Reglas de la tablet (se pasan literalmente a cada subagente)

- Prohibido reiniciar la tablet, flashear o compilar en ella (los `.qsb` se compilan en el PC).
- Audio silenciado durante las pruebas y dejado como estaba.
- `home.json`: solo con `jq`, copia antes, releer justo antes de escribir, tocar solo `w7`; nunca restaurar el fichero entero.
- **Nada de `wf-recorder`** (10-dic: en Hyprland 0.57.2 también la grabación de salida entera deja una sesión de captura por
  fotograma, 6 639 tras F1; solo se liberan con relogin). Las grabaciones se hacen con `grim -g "<caja>"` en bucle
  (ext-image-copy-capture, las sesiones mueren con el cliente) y se montan en el PC con ffmpeg. Antes y después de cada
  grabación: `herramientas/sonda/hypr-sesiones-captura.py` (m_sessions); si sube, parar y avisar. Nunca captura por región por wlr-screencopy; antes de cada toque sintético, comprobar con `hyprctl` que no hay ninguna
  app delante; no tocar la esquina de Logout; gestos cortos en la franja vacía.
- Nada root en `/home/omarchy` (`find /home/omarchy -user root` = 0 al acabar); `setpriv`, no `runuser` en bucle.
- Nunca interpolar listas de rutas en un `ssh` desde zsh (regla 11).
- Sin instrumentar SMMU ni volcar MMIO; sin `systemd-inhibit` abiertos al acabar.
- **Nada de `notify-send` real** (deja avisos en el historial del dueño): las notificaciones se simulan.
- Ni relogin, ni cerrar la sesión gráfica, ni `uke-aq-keepfb vuelta` sin el dueño.
- No tocar los ficheros de `uke-avisos` (tienen cambios sin commitear de otra sesión): solo leer.
- Commit solo de rutas propias, `git add` con la ruta real en `capas/…`; sin cambiar de rama, sin stash, sin reset.
- Si un permiso se deniega, **no se rodea**: se anota y se sigue con otra fase.

### Presupuesto de consumo

Medida: **ABAB × 3** de 60 s (A = versión anterior, B = nueva) en la misma sesión, **mediana** de qs y de Hyprland;
filas con columnas negativas o con otra app delante se descartan y se repiten (las repeticiones sueltas varían de 9,6 a 11,9 %).

| Situación | Límite |
|---|---|
| Koi a la vista, calma, de día | mediana B ≤ mediana A + 0,5 pt |
| **Estados largos** (cargando, música, lluvia, niebla, calor) | igual que la calma: van en el shader de calma o en una tercera variante barata, **nunca** en el shader completo de eventos |
| Eventos cortos (rana, gota, fuegos, piedrecita…) | hasta 12 fps y shader completo solo mientras duran |
| Noche | ≤ 7,5 % |
| Fuera de la vista / pantalla apagada | ~1 % / pausa (sin cambios) |

Si una pieza se pasa tras dos intentos: apagada por defecto con un ajuste y anotada.

## Decisiones del dueño (10-dic, al aceptar el plan)

| # | Decisión |
|---|---|
| D1 | Tiempo real: se activa la consulta de `omamobile-weather` con ubicación fija CIUDAD-EJEMPLO y se añade el viento (aceptada la propuesta) |
| D2 | **Loto de recuerdo con caducidad**: cada koi que muere deja su loto, pero no para siempre. Dura **30 días** y se marchita en los 3 últimos (pierde la flor, luego la hoja se encoge y se va). Sigue el máximo de 4 |
| D3 | Álbum dentro del estanque: pulsación larga → álbum, toque para volver (aceptada la propuesta) |
| D4 | **Farolillos todo el día en fechas fijas**: 16-oct, 31-dic, 22-abr y 23-ene. Lista en el código (`FECHAS_FAROLILLOS`), de momento sin ajuste. Fuegos: Nochevieja 00:00–00:10 como en el diseño |
| D5 | Nombres automáticos de la lista que ya hay en `koi.js`; el dueño elegirá otra lista más adelante (esta noche no se cambia) |

## Fases (por prioridad: F0–F2, F6 y F7 se terminan seguro; F3–F5 hasta donde llegue la noche)

### F0 — Estado de partida (≈20 min, Sonnet)
- Tablet viva, aq-keepfb activo, `w7` = koi, desplegado = `bee7aad9`; ABAB de referencia día/noche (la fila T2 existe, pero sin ABAB).
- **Hecho:** referencia en `medir/resultados.csv` y en NOTAS.

### F1 — Cerrar la tanda 2 (≈1 h, Sonnet)
- Grabar en la tablet: estrella fugaz (forzada), renacuajos, tocar un nenúfar (hundirse 1 px, anillo, salto de la rana).
- Garza según la **versión B** de ELECCION-FINAL: comprobar que la sombra se reconoce y que los peces se esconden y vuelven;
  si no se reconoce, subir contraste/silueta.
- Escribir `docs/informes/apps-escritorio/KOI-T2-CRIATURAS-20261206.md` (el nombre que ya cita el README) y NOTAS.
- **Hecho:** GIF por pieza grabado en la tablet + informe.

### F2 — Lo que falta del agua y las estaciones (≈2,5 h, Sonnet; Opus si no cabe en el shader)
- Verano: cuarto nenúfar y segundo loto.
- Calor ≥ 28 °C: peces a la sombra a mediodía, «besos» en la superficie, loto cerrado a mediodía; con calor, más libélula y rana (comprobar si ya está).
- Niebla: jirones más ralos y alargados; nubes: sombras que se vean.
- **Lluvia**: anillos de gotas (§2, §9); **tormenta**: relámpago; **viento > 40 km/h**: crestas.
- **Loto de recuerdo con caducidad (D2)**: 30 días, marchitarse en los 3 últimos; test en node con la puesta al día.
- **Camino de piedras ligado a las generaciones** (hoy 5 fijas; usar `piedras(st)` de `koi.js:831`).
- Medir el coste de helada y niebla (pendiente de T1); agujas/helecho en la escarcha si caben.
- Todo esto son **estados largos**: dentro del presupuesto de calma.
- **Hecho:** capturas por estación y banda de temperatura forzadas en la tablet + ABAB.

### F3 — Tiempo real (≈1 h, Sonnet; según D1)
- Ubicación CIUDAD-EJEMPLO y viento en `omamobile-weather`; activar su timer (turno `sistema`); el koi lee viento si está.
- **Hecho:** `weather.json` real en la tablet, el koi en la banda que toca esa noche, cero peticiones propias del koi.

### F4 — Reacciones a la tablet (≈3 h, Opus diseña las fuentes, Sonnet implementa)
- **Notificación** → gota: el widget vigila `~/.local/state/omarchy/notifications/live.json` con FileView (solo lectura).
  Prueba: un ajuste de prueba que simula la llegada (sin `notify-send`).
- **Cargando** → agua cálida + luciérnagas: UPower desde el widget (como `BatteryWidget`). Prueba: ajuste que fuerza el
  estado; si el dueño deja el cargador puesto, también con el real.
- **Música** → nenúfares cabecean, anillo cada ~2 s, cola +30 %: MPRIS desde el widget (como `MediaWidget`). Prueba: ajuste
  forzado (no se reproduce nada).
- **Fechas** → farolillos C2 con luz alrededor en las fechas de D4, fuegos C en Nochevieja; un ajuste de prueba para forzar la fecha.
- **Lápiz cerca**: la shell no da la proximidad del lápiz → se documenta como «no disponible» y no se hace.
- **Hecho:** cada reacción grabada en la tablet con su forzado; luciérnagas y música dentro del presupuesto de calma.

### F5 — Álbum (≈2 h, Sonnet; según D3)
- El álbum dentro del widget con los datos de `album()`: dibujo adulto de cada koi con su variedad, nombre, fechas; raros con marco dorado.
- **Hecho:** álbum visto en la tablet con una historia simulada de 6 meses; test de guardar/cargar; estado guardado medido.

### F6 — aq-keepfb: solo medir (≈30 min, Sonnet, turno `pantalla`)
- Deslizar 1↔2 con Tutor cerrado y tras girar la pantalla (y devolverla); `dri/1` a +30 min.
- Si algo falla: **no** se revierte; se anota para el dueño.

### F7 — Revisión final contra el diseño (≈1,5 h, Fable 5.2 alto + Sonnet para arreglos pequeños)
- Cada fila de DISENO §1–§9 y cada elección de ELECCION-FINAL: hecho / distinto / falta, con captura de la tablet junto a la maqueta.
- Arreglos pequeños en el momento; consumo final (día, noche, evento, estado largo, fuera de la vista, deslizando).
- **Hecho:** `docs/informes/apps-escritorio/KOI-REVISION-FINAL-20261211.md`.

### F8 — Entrega de la mañana (≈30 min, yo)
- Artefacto «Estanque koi: estado final» con los GIF por pieza, la tabla de consumo y lo que queda; README, CICLO.md y NOTAS al día.

## Orden

F0 → F1 → F2 → F3 → F4 → F5 → F6 → F7 → F8 (≈12 h). Si a las 06:00 no ha empezado F7, se salta lo que quede de F3–F5 y se
hace F6, F7 y F8, para que por la mañana haya revisión y entrega.

## Cuándo me paro (y lo dejo anotado)

- La tablet no responde por Tailscale ni por RNDIS → paro todo lo de tablet; no se reinicia.
- Otra sesión tiene el turno más de 45 min → trabajo de PC y retomo.
- Batería < 25 % sin cargador → paro grabaciones y medidas.
- Un permiso denegado → no se rodea; queda para el dueño.
