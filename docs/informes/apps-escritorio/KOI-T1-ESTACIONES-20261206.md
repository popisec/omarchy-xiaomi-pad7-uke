# uke.koi T1: estaciones y clima (6-dic-2026)

Tanda T1 del widget `uke.koi` (`capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/`, instalado en `w7`, página 2). Referencia: `diseno/final.py`,
`docs/planes/koi-ab/final/estaciones.png` y `clima.png`, `ELECCION-FINAL.md`, `DISENO-KOI-20261206.md` §8.1 y §9. Capturas: `archivo/capturas/koi-20261206/t1/`.

## Qué se hizo
- **`clima.js`** (nuevo, lógica pura, 40 comprobaciones en `test-clima.js`, que `node test.js` también ejecuta):
  - *Estación por fecha real* (21-mar, 21-jun, 23-sep, 21-dic) con transición de 7 días: pesos que suman 1 (la entrante sube 1/7 por día, la saliente baja).
    Otoño = hasta 10 hojas, primavera = hasta 16 pétalos (llegan de uno en uno con el peso); verano e invierno no ponen decorado (ver «Diferencias»).
  - *Agua por banda de temperatura* (≤2, 3–9, 10–19, 20–27, ≥28 °C): tinte y fuerza de la tabla de §9 (`#a9c4d4` 34 %, `#8fb2c4` 20 %, base, `#2f9a9a` 16 %, `#5aa37a` 26 %)
    y escala de la red de cáusticas (0, 0,4, 1, 1,4, 2). Bordes de 1 °C, sin saltos. La temperatura es la «media de la última hora» (suavizado exponencial, τ = 30 min).
  - *Hielo C* solo si de verdad ≤2 °C (grado 2 a 1 °C, grado 3 desde −1 °C, interpolado); *escarcha fina* (grado 1, esquinas) las mañanas (<10 h) del invierno de calendario con ≤4 °C
    sin helada; copos si el cielo es nieve. *Niebla C* de 3 a 9 °C hasta las 10 h (se levanta de 8,5 a 10 h) y la niebla real del cielo (código 45/48).
  - *Cielo*: código WMO o texto de `weather.json` → cubierto 0..1 (menos cáusticas, 1–2 sombras de nube B), nieva, niebla. *Viento* (km/h + dirección de dónde viene) → deriva de hojas, pétalos, nubes y copos.
  - *Orilla seca B* con ≥28 °C (1 a 3 px según suba).
- **`pond.frag`** (final): hojas B (arce, nervio, ginkgo, con sombra), pétalos B (dos balsas + sueltos), nube B (baja un peldaño de la rampa de 8 tonos, borde tramado), orilla seca B, **hielo C**
  (campo `G·alcance + base − d_orilla`, placas de Voronoi de 6,5 px, hielo fino que deja ver los peces borrosos, hielo azul con grietas y brillos, hielo viejo con nieve, cantos cálidos a la luz),
  escarcha de nenúfares, escarcha fina de esquinas, copos, nieve posada y **niebla C** (5 jirones, 4 mezclas fijas, tramado fijo, luz melocotón al amanecer). Uniformes nuevas `hie`, `est`, `ven` (+ `amb`/`amb2`).
  Todo se evalúa tras una comprobación de uniforme: fuera de su estación o clima no cuesta nada.
- **Ajustes para forzar** (`config` de `w7`): `estacion` (`primavera|verano|otono|invierno|ninguna`), `temp` (°C), `cielo` (`despejado|nublado|cubierto|niebla|lluvia|nieve` o 0..1),
  `viento` (km/h), `vientoDir` (grados), `hora` (0..24, para la niebla). Sin ninguno: fecha y tiempo reales; sin dato de tiempo, 15 °C y despejado. `demo` usa «ninguna».
- Los peces ya iban a la velocidad de `factorTemp` (30 % con helada, 60 % con frío, 120 % con calor); ahora `st.temp` es la temperatura real suavizada.

## De dónde salen los datos del tiempo
- El widget del tiempo del inicio (`WeatherWidget.qml`) pide a Open-Meteo cada 30 min (temperatura redondeada y código WMO) y guarda la respuesta **solo en memoria** del inicio
  (`home.widgetCache(entry.id)`), que `WidgetHost` no exponía a los widgets de usuario. No hay fichero en caché de ese widget. La alternativa es `~/.local/state/omamobile/weather.json`
  (`{at, temperature, unit, text}`), que escribe `omamobile-weather` (temporizador de la pantalla de bloqueo, usa GeoClue o un lugar configurado).
- **Cambio mínimo en el host** (comentado `omamobile-tablet:` en `paquete/plugins/omamobile.home/WidgetHost.qml`): función `host.weather()` que devuelve un objeto plano o `null`
  (nunca el inicio): la lectura más reciente entre la caché en memoria del widget del tiempo y `weather.json` (un `FileView` que se crea la primera vez que se llama y vigila el fichero).
  Sin capacidad nueva, sin red del widget. Instalado en `~/.config/omarchy/plugins/omamobile.home/WidgetHost.qml` (copia previa `.bak-koi-t1`).
- **Estado real en la tablet hoy: no hay dato.** La tablet no tiene widget del tiempo en ninguna página y `omamobile-weather` está instalado pero sin temporizador ni lugar configurado
  (no existe `weather.json`), así que `uke.koi` va con 15 °C y despejado hasta que el dueño ponga el widget del tiempo en el inicio (basta en cualquier página) o active el temporizador.
  Ninguna de las dos cosas se hizo (serían peticiones de red nuevas).
- El tiempo que ya obtiene el inicio **no trae viento**: sin ajuste, viento base de 6 km/h del oeste (0,9 px de arte/s). Añadir `wind_speed_10m,wind_direction_10m` a `forecastUrl`/`parseForecast` lo daría; no se tocó el widget del tiempo.

## Capturas y parecido con la referencia
Todas con `grim` de la pantalla entera y recorte en el PC; ajustes forzados por `home.json` (solo `w7`, sin perder `estado`), estanque a 420×148 px de arte (la referencia es 212×80: mismo diseño al doble de resolución).

| Captura | Ajustes | Parecido |
|---|---|---|
| `primavera-14.png` | estacion primavera, 14 °C | Pétalos de B (balsa + sueltos) y agua base, rana y loto abierto. Muy parecido; la referencia tiene renacuajos (no hechos). |
| `verano-24.png` | verano, 24 °C | Agua turquesa y más cáusticas, libélula; igual que la referencia salvo el 3.er y 4.º nenúfar y el 2.º loto (no hechos). |
| `otono-13.png` | otoño, 13 °C (y es lo que se ve hoy, 6-dic) | Hojas de las tres formas con sombra; casi idéntico. Los lotos no se cierran en otoño (no hecho). |
| `invierno-6-niebla.png`, `banda-frio-6-niebla.png` | 6 °C, 7,5 h | Jirones largos con corazón claro y velo azul, peces apagados bajo la niebla. La referencia tiene más vetas cálidas (crema); aquí se ven menos, aun tras bajar el umbral. |
| `banda-helada-0.png` | 0,5 °C | Hielo de placas en orillas, agua gris sin cáusticas, escarcha en las hojas. Muy parecido a `clima.png` (helada). |
| `helada-fuerte-nieve.png` | −1 °C, nieve | Hielo grande con cantos cálidos, hielo azul agrietado, nieve vieja, copos. Parecido a la fila «helada fuerte» (más hielo azul y menos hielo blanco liso que la referencia; sin nieve en el camino). |
| `banda-templado-15-nube.png` | 15 °C, cubierto | Sombras de nube tramadas que bajan un peldaño. La referencia usa una sola nube; aquí hasta dos, discretas. |
| `banda-calido-24.png` | 24 °C | Como `clima.png` (cálido). |
| `banda-calor-31.png` | 31 °C | Agua verdosa, cáusticas al doble, franja de orilla seca de 3 px abajo. Sin peces bajo el nenúfar ni «besos» a la superficie (no hecho). |
| `escarcha-fina-invierno-4.png` | invierno, 4 °C, 8,5 h | Escarcha fina de las esquinas (costra sin agujas ni helecho) + niebla. |

Errores encontrados y corregidos en las pruebas: (1) las sombras de nube se pintaban en todo el estanque (`f` iniciado a 0 en vez de −9); se vio en las capturas con cielo cubierto y se corrigió y volvió a capturar;
(2) hubo capturas sin valor porque otra sesión o la app Tutor cubría la página del koi: ahora el script de captura va al espacio de trabajo 3 y desliza a la página 2 antes de cada `grim`.

## Consumo (`medir/medir-koi.sh -s 60`, a la vista, día, 8 fps)
| Medida | quickshell | Hyprland | Condiciones |
|---|---|---|---|
| `t1-antes-vista-dia8` (widget anterior) | 8,88 % | 7,17 % | sesión anterior al relogin, cargador (Full), pantalla a 120 Hz |
| `t1-A/B-widget-ANTIGUO-misma-sesion-60Hz` | 9,53 % | 7,38 % | misma sesión, batería (3,2 W), pantalla a 60 Hz |
| `t1-despues-estacion-ninguna` (T1 sin decorado) | 9,53 % | 7,13 % | ídem |
| `t1-despues-vista-dia8-otono-sin-dato` (T1, hoy: 10 hojas, 15 °C) | 9,75 % | 7,48 % | ídem |

La diferencia entre las dos primeras filas es solo de condiciones (el panel pasó a 60 Hz al descargar); la comparación válida es la A/B del mismo estado: T1 cuesta +0,0 pt (sin decorado) y +0,2 pt (10 hojas)
sobre el widget anterior, dentro del ruido (±1 pt). Clima y estación llegan como uniformes recalculadas cada ~20 s; solo `ven.xy` (deriva del viento) cambia con el reloj lento del agua (cada 0,25 s, a la vez que `time`),
sin pedir más fps. **No medido:** helada, niebla, nieve y calor (el coste del hielo C, con 5 evaluaciones de Voronoi por píxel, sí será mayor que el del resto, pero solo existe con ≤2 °C; no se midió porque no se puede forzar sin tocar
otra vez el estanque durante minutos) ni con la sesión nueva tras el relogin de `aq-keepfb` (Hyprland bajará).

## Diferencias con la referencia y pendiente
- No hecho: renacuajos de primavera, 3.er/4.º nenúfar y 2.º loto de verano, lotos cerrados en otoño y a mediodía con calor, peces a la sombra de los nenúfares y «besos» a la superficie con calor, crestas de viento >40 km/h,
  relámpago de tormenta, anillos de lluvia, copos que se funden con anillo en el agua (los posados son puntos fijos), agujas y helecho de la escarcha de esquinas, nieve sobre el camino con helada fuerte.
- «Mañana más fría del invierno» se aproxima por «mañana de invierno con ≤4 °C» (no hay histórico de temperaturas).
- Sombras de nube: hasta 2 (el diseño usa 1 por escena); sin dato de viento se usa una brisa base.
- La niebla pierde algo de la luz cálida de la referencia; el resto de colores son los de la maqueta.
- Hielo: el campo se calcula por píxel en cada fotograma (la maqueta sugiere calcularlo una vez y guardarlo en textura); solo existe con helada.
