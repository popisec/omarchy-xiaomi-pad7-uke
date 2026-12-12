# Koi: consumo mínimo sin perder el diseño (6-dic-2026, 13:08–14:00) — medido en la tablet

Sesión `koi-opt` (turno `pantalla`, dos tandas: 13:19–13:36 y 13:41–13:57; audio silenciado durante las pruebas y restaurado a `0.40` sin mute).
Widget: `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/` (antes `deploy/omamobile-tablet/…`). Commits `5d676a4f` (nido) y
`30518a35` (subsuperficie, fps, libélula, parche del inicio) + el de este informe. Medidor: `medir/medir-koi.sh` (60 s o 45 s, solo
lectura); todas las filas en `medir/resultados.csv`. **Con cargador todo el rato** (`Charging`, 95→99 %): no hay vatios válidos, solo
CPU (% de un núcleo) y GPU (`drm-engine` por fdinfo).

## Resultado

| | antes (G3, en la escena del inicio) | ahora (subsuperficie) |
|---|---|---|
| A la vista, día | 6 fps: qs **10,3 %**, Hypr 7,1 %, GPU qs 2,4 % / Hypr 6,0 % | 8 fps (decisión del dueño): qs **8,6–9,8 %** (media 9,1), Hypr 6,7 %*, GPU qs 1,3 % / Hypr 1,9 % |
| Igual fps (8), A/B intercalado | qs **11,2–11,6 %** (media 11,5), GPU qs 2,9 % / Hypr 5,1 % | qs **8,6–9,8 %** (media 9,1): **−21 % CPU de quickshell, −57 % GPU de quickshell, −62 % GPU de Hyprland** |
| A la vista, noche | 4 fps (G3): 6,5 % | 6 fps (dueño): qs **7,2 %**, Hypr 5,2 %, GPU 0,9 / 1,5 % |
| Comiendo (12 fps, 20 s tras un toque) | (G3: 12 fps 6 s) | qs 11,5 % |
| Fuera de vista (página 1) | qs 0,7 %, Hypr 0,3 % | qs 1,0 %, Hypr 1,5 %* |
| App delante | qs 0,7 %, Hypr 1,4 % | qs 0,6 %, Hypr 0,7 % |
| Pantalla apagada (DPMS off) | qs 0,7 %, Hypr 0,3 %, `msm-kms` 0 irq/s | qs 0,8 %, Hypr 0,7 % |

\* Desde las 13:41 Hyprland gastó ~14 % en **todas** las medidas con el estanque animado, con las dos variantes por igual (A/B 14,2/14,7/14,3/14,9)
y con su GPU sin cambiar (1,9 % sub, 5,1 % escena): en esa franja `claude-desktop` estaba al ~480 % de CPU en el workspace 1 (`top`, 13:51).
No es del koi (no cambia entre variantes), pero esas cifras de Hyprland no valen para comparar. Las limpias (13:19–13:36): escena 8 fps 7,5 % →
subsuperficie 6,7 %.

**¿< 8 % a la vista?** De noche sí (7,2 % a 6 fps). De día a 8 fps **no** (8,6–9,8 %): el dueño subió los fps de día de 6 a 8 y la
subsuperficie compensa casi exactamente esa subida (G3 a 6 fps 10,3 % → ahora a 8 fps 9,1 %). Para bajar de 8 % de día a 8 fps hace
falta atacar el coste fijo por fotograma de Qt (ver «Qué queda»).

## Qué se hizo y por qué

1. **Pantalla apagada (punto 1):** con `hl.dsp.dpms({action="off"})` el driver pone `bl_power=4` (leído en `/sys/class/backlight/*/bl_power`),
   así que el sondeo de 2 s de Home.qml (`owlPanelOff`) ya para todos los widgets: qs 0,7 % y 0 interrupciones de `msm-kms`. **El koi no anima
   con DPMS off; no había nada que arreglar.** (Hipótesis de OPTIMIZAR.md §c.1 refutada.)
2. **Subsuperficie (E3 de KOI-REPINTADO):** `Widget.qml` pinta el estanque en `WindowContainer { window: Window { flags: FramelessWindowHint |
   WindowTransparentForInput } }` (wl_subsurface desync del inicio). El dibujo vive en `Estanque.qml` (las 64 uniformes de `pond.frag`), que se
   instancia en la subsuperficie o dentro de la escena. Pegas resueltas:
   - **Lo que el inicio pinta encima** (modo edición, hojas, aviso con «Deshacer»): parche mínimo en `WidgetHost.qml` → `host.covered`
     (`home.editing || home.sheet !== "" || home.notice !== ""`). Cubierto → la subsuperficie se oculta y un `Loader` pone el estanque en la escena,
     quieto (el `Timer` se para), con todas las uniformes copiadas: en edición se ve igual que antes y las «x» y bordes quedan encima
     (`archivo/capturas/koi-20261206/opt/sub-modo-edicion.png`).
   - **Esquinas:** la subsuperficie no pasa por la máscara `MultiEffect` de Home.qml: `esquinas.frag` escala la textura de arte sin suavizado y
     deja alfa 0 fuera del rectángulo redondeado (antialias de 1 px físico). Radio = `Style.cornerRadius` (nuevo `host.cornerRadius`; ajuste `radio`).
   - **Toques:** la ventana no tiene entrada; el `TapHandler` sigue en la escena del inicio. Probado con `mt-inject.py tap1:0.62,0.42`: cae pienso y
     los koi van (`sub-toque-pienso.png`).
   - **Deslizar páginas, cajón, apps, lanzador:** la subsuperficie se mueve con el commit del inicio y queda por debajo de las capas *top*/ventanas.
     Deslizar con `mt-inject` (`path:`) entre página 1 y 2 varias veces: sin restos visibles en la página 1 (captura de la página 1 limpia).
   - `settings.sub: false` vuelve al dibujo en la escena (como G3), para comparar.
3. **fps (decisión del dueño, 13:2x):** 8 de día en calma, **12** al tocar/comer/cortejo y durante un hundimiento, **6** de noche. Calendario en
   `reloj.js: plan()` (movido junto a `koi.js`; `medir/test-reloj.js` en verde). Siesta (2 fps y agua a 2 pasos/s tras 90 s sin tocar el inicio)
   **implementada pero apagada** (`settings.siesta: true` para probarla; pendiente de que el dueño decida). Para la siesta el inicio da
   `host.lastTouch` (un `PointHandler` pasivo en Home.qml + `sawTouch()` del deslizador).
4. **Libélula (queja del dueño «se mueve lentísimo»):** antes era un seno lento de `t`. Ahora (`pondu.js: libelula`) es función del tiempo
   real (`st.t`), no de los fps: entra por un borde en 3–4 tramos rectos a 90 px de arte/s con pausas de 1,2–2,6 s, se posa 20 s en el nenúfar
   pequeño **sin sombra** (`lib.w`, cambio de una línea en `pond.frag`) y se va; ciclo de 45 s, visible ~66 %. Salto máximo por fotograma a 8 fps:
   17,5 px (comprobado en node con 900 s simulados).
5. **Nido:** `koi.js` coloca los huevos con `dx ≤ −16` respecto al centro del nenúfar grande (radio 8): el nido entero (huevos dx−2…dx+4 con la
   gelatina) queda ≥ 12 px a su izquierda y fuera de la hoja. Los nidos guardados antes (dx −9…−5) se desplazan al cargar. Test nuevo en `test.js`
   (81 casos, peor borde −12 px); `node test.js` → TODO EN VERDE. No se tocó rumbo/curvatura (lo rediseña la sesión del giro).

## Descartado

- **Quitar el `layer`/`MultiEffect` de esquinas para este widget (E2):** con la subsuperficie la escena del inicio ya no se repinta por fotograma
  (render de quickshell 1,2–1,4 % frente a 1,9–2,3 % en escena; GPU de quickshell −57 %), así que la máscara solo se evalúa cuando el estanque está
  cubierto y quieto. No compensa tocar Home.qml.
- **Deduplicar fotogramas** (OPTIMIZAR §a): ya se vio en simulación que con peces nadando no hay fotogramas iguales.
- **Bajar fps:** el dueño lo descartó.

## Dónde se va el coste ahora (8 fps, subsuperficie; modos `settings.prueba`, solo para medir)

| modo (45 s) | quickshell | hilo principal |
|---|---|---|
| `vacio` (el Timer salta sin hacer nada) | 1,6 % | 1,3 |
| `sinPintar` (step + uniformes, sin tocar el shader) | 3,7 % | 3,4 |
| `soloTiempo` (pinta cada fotograma cambiando solo `time`) | 8,5 % | 5,1 |
| normal | 8,6–9,8 % | 5,0–6,6 |

- La lógica JS (koi.js + pondu.js + comparación) es ~2 puntos a 8 fps (~2,5 ms por fotograma en la tablet; en un banco de `qml6` offscreen en la
  misma tablet sale 0,35 ms: el resto es el coste de QML de despertar, bindings y propiedades).
- Pintar un fotograma de la subsuperficie cuesta ~5 puntos a 8 fps **aunque cambie una sola uniforme**: es el coste fijo de Qt (polish/sync/render
  de la ventana hija, ~6 ms por fotograma). El número de uniformes cambiadas no importa.
- Con el estanque parado a 2 fps: 3,2 %; pendiente ≈ 0,7 puntos por fps.

## Qué queda (no hecho)

1. Siesta: decisión del dueño (−60 % del coste a la vista cuando nadie toca).
2. JS: generar menos objetos por fotograma en `koi.js/uniformes` y `pondu.js/ajustar` (~1 punto); esperar a que se integre el nuevo giro.
3. Coste fijo de Qt por fotograma: probar `QSG_RENDER_LOOP` solo para la ventana hija no es posible; quedaría reducir trabajo del hilo principal
   (p. ej. `momento`/fase de luna una vez por minuto en vez de por fotograma).
4. Vatios con batería: todo se midió con cargador.
5. `render:cm_enabled = false` (E6) sigue pendiente de decisión del dueño.

## Estado en la tablet (13:57)
`w7` = `user:uke.koi`, `config` = solo `estado` (subsuperficie, 8/12/6 fps, siesta apagada). Copias: `~/.config/omamobile/uke.koi.bak-20261206-133007`
(G3) y `home.json.bak-koi-opt`. Paquete del inicio con el parche (`deploy.sh instalar`, backup `~/backups/omamobile-20261206-132938`, `comprobar` OK).
`find /home/omarchy -user root` = 0. Turno `pantalla` soltado.

## Capturas
`archivo/capturas/koi-20261206/opt/`: `opt-demo-{dia,tarde,noche}.png` (demo con `momento`), `comparar-g3-izq-opt-der.png` (G3 a la izquierda,
ahora a la derecha: mismo agua, nenúfares, rana, loto, luna y peces; esquinas redondeadas; cambian solo las posiciones),
`sub-toque-pienso.png`, `sub-modo-edicion.png`.
