# Lista de arreglos de diseño para F7 (la voy llenando al revisar cada fase)

Estado tras la 1.ª parte de F7 (sesión koi-f7, 10-dic 06:08–08:15): **HECHO** / **NO HECHO** / **PARCIAL**, con su evidencia.
Informe: `docs/informes/apps-escritorio/KOI-F7-ARREGLOS-20261211.md`; capturas: `archivo/capturas/koi-20261206/f7/`; filas `f7bis*` y `f7-*` de `uke.koi/medir/resultados.csv`.

- **F1**: grabar 60 s de la garza para ver el regreso de los peces; medir el hundimiento de 1 px del nenúfar.
  → **NO HECHO**: la pantalla se apagó (hypridle) y `grim` se bloqueó en la garza (m_sessions 11 443 → 11 445); parado. Para la 2.ª parte (informe §5).
- **F1**: consumo de noche 8,2 % > 7,5 %: diagnosticar.
  → **NO HECHO (diagnosticado)**: el coste de noche es el hilo principal (JS a 6 fps: ~6 de 8,9 %); el perfil en node da `Koi.step` 57 % (`Giro.seguir` + `difAng` ~36 %),
  uniformes ~35 %. Recortes de JS sin efecto medible (B noche 8,90 vs A 8,98). Con `fpsNoche: 5` (ahora admitido) 7,53 de mediana, 7,37 sin las filas con toques: decisión del dueño
  (sigue en 6 por su decisión «~6 de noche»).
- **F1**: `t2/tablet.sh grabar` llama a `/root/grabar.py` (wf-recorder): cambiarlo a grim en bucle.
  → **HECHO**: `t2/tablet.sh grabar DIR SEG FPS [png]` usa `f2/tablet-f2.sh grabar` (grim -g); `grabar.py` y `grabar-t2.py` marcados OBSOLETO.
- **F2 lluvia** (`f2/lluvia-13.png`): pocos anillos, grandes (radio ~4–5 px de arte) y demasiado regulares. Debe ser lluvia:
  muchos anillos pequeños (radio 1–3), vida corta (0,4–0,8 s), aparición aleatoria, algunos solo un punto claro; densidad según
  la intensidad. Con tormenta, más densos.
  → **HECHO**: celdas 12×9, dado por celda y segundo con desfase, vida 0,5–0,75 s, radio 1→2 / 2→3, un tercio solo punto, densidad 0,06 + 0,62·intensidad.
  `f7/lluvia-dia.gif`, `llovizna-dia.gif`, `tormenta-dia.gif`, `lluvia-noche.gif`; PC `f7/pc/lluvia-crestas-pc.png`. Coste: B lluvia 11,92 (B calma 11,63).
- **F2 besos**: comprobar que se ven a 210×74.
  → **NO HECHO** (mismo motivo; informe §5).
- **F2 crestas**: horizontales; mejor que sigan la dirección del viento (cuando F3 traiga `windDir`).
  → **HECHO**: `llu.w` = rumbo a sotavento (8 pasos, `pondu.js:sotavento`, `test-f2.js`); rayita de través. `f7/crestas-no.gif`, `f7/crestas-n.gif`.
- **F3**: capturas guardadas en `uke.koi/f3/` (dentro del widget): moverlas a `archivo/capturas/koi-20261206/f3/` para no desplegarlas.
  → **HECHO** (`git mv`; nota en KOI-F3).
- **F3**: `deploy.sh instalar` copia el timer pero no lo activa: que lo active (o documentarlo en el README del paquete).
  → **HECHO** (código; `bash -n`): `enable --now` de cada `.timer` con `[Install]` tras `daemon-reload`. No ejecutado (el timer ya estaba activo).
- **F3**: niebla real a 8 °C de noche apenas se distingue: revisar contraste de noche.
  → **HECHO**: paleta gris de luna de noche y mezcla al 85 % (antes la de día al 30 %). `f7/niebla-noche-B.png`, PC `f7/pc/niebla-noche-antes-despues-pc.png`.
- **F4**: la GPU de qs sube ~1,8 pt también en calma (6,2 → 8,0): buscar qué rama del shader de calma la cuesta y recortarla.
  → **NO HECHO**: la bisección por filas sueltas apuntó a los farolillos (sin ellos 4,3 frente a 6,2), pero la misma A dio luego 5,6 y 4,3: la GPU de qs salta entre instancias.
  En el ABAB ×3 final, B (farolillos fuera de la calma, al shader completo) 8,70 frente a A 8,75: sin ganancia medible. Queda abierto; el `.qsb` de calma sí bajó 30 KB.
- **F4**: farolillos fijos: que deriven muy despacio con el viento (`windDir`) y reboten en la orilla; el cabeceo con música es un pulso fijo de 1 s (aceptable).
  → **HECHO**: 0,28 px/s con el viento, vuelta lenta sin viento, rebote suave, rodean nenúfares, ≥ 20 px entre sí (`test-f4.js`). `f7/farolillos-deriva.gif`.
  Ojo: ahora van en el shader **completo** en sus 4 fechas (desviación de la regla de estados largos; B farolillos 12,03 vs B calma 11,63).
- **F4**: el widget instalado ocupa 917 KB de 1024 KiB: vigilar el límite en F5/F7.
  → instalado tras F7: **922 274 B** (`du -sb`; antes 948 704).
- **F5**: parche `claimHold` en omamobile: la pulsación larga en el agua del koi ya no entra en modo edición (sí sobre peces/nenúfares/fuera). Contárselo al dueño.
  → pendiente de contar (en la entrega F8).
- **F5**: sin probar con dedo real ni el cierre con pantalla apagada.
  → NO HECHO (fuera del alcance de esta parte).
- **Nuevo (F7)**: la tablet registra **toques reales de 2 fotogramas** cada pocos minutos sin nadie tocando (uke-touchd: 06:20, 06:36, 06:47, 06:49, 06:52, 06:55, 06:57, 07:00,
  07:11, 07:13): abrieron el panel de ajustes rápidos dos veces y **dieron de comer al koi** (un pez `comidas` 0 → 4 en `config.estado`). ¿Toques fantasma del táctil? Para el dueño.

## Estado tras la 2.ª parte de F7 (sesión koi-f7b, 10-dic 07:28–08:01)

Informe: `docs/informes/apps-escritorio/KOI-REVISION-FINAL-20261211.md`. **La tablet estuvo suspendida toda la sesión** (sin respuesta por Tailscale ni RNDIS desde las 07:29;
[HIPÓTESIS] la cafeína de la barra se perdió con el reinicio de la shell de las 07:15 y hypridle la suspendió): nada de lo que pedía la tablet se pudo hacer.

- **Garza 60 s, hundimiento del nenúfar, besos a 210×74** → **NO HECHO en la tablet**; hecho en el PC a la resolución real (`f7/render-rev.sh`): `archivo/capturas/koi-20261206/f7/pc/`
  (`garza-62s-210x74-pc.gif`, `nenufar-hundido-zoom-pc.png`, `besos-zoom-pc.png`). En el PC: los peces vuelven ~35 s después de entrar la garza; la hoja baja 1 px y pierde la sombra
  0,4 s; el beso se ve pero el pez atraviesa su propio anillo.
- **Consumo de noche y GPU de la calma** → sin medida nueva; siguen como los dejó F7a (noche 8,90 % > 7,5; GPU 8,70).
- **Nuevo (F7b), hecho en git y sin instalar**: nenúfares de verano tocables, rana y garza no coinciden, saltos a la superficie a 20–27 °C, pienso con el viento, peces al centro
  con helada (todo JS, `test-f2.js` 73 comprobaciones).
- **Nuevo (F7b), anotado**: los renacuajos (3 semanas de primavera) piden el shader completo (`criaturas.js:pesado`): otra desviación de la regla de estados largos, como los farolillos.
- **Nuevo (F7b), preparado y no aplicado** (shader, sin tablet para medir): última burbuja del hundimiento, burbuja que crece, algas que se mecen, destello del loto de recuerdo,
  renacuajos a la calma, visita a los 13 s (informe §5.2).
- **F5: `claimHold`** → sigue pendiente de contar al dueño (está en el informe §8).
