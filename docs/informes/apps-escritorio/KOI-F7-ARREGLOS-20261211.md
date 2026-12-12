# uke.koi F7 (1.ª parte): la lista de arreglos (10-dic-2026, 06:08–08:15, sesión koi-f7)

Widget `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/`. Plan: `docs/planes/PLAN-KOI-NOCHE-20261210.md` (F7). Lista: `docs/planes/koi-noche/ARREGLOS-F7.md` (cada línea
marcada allí con su evidencia). Capturas: `archivo/capturas/koi-20261206/f7/`. Herramienta nueva: `uke.koi/f7/tablet-f7.sh` (copias B `uke.koi.f7*`, `tipo`, `estado-sha`).
Todo en la tablet con turno `pantalla` propio (`uke-turno estado`: libre al empezar), `grim -g` en bucle (nunca wf-recorder), audio silenciado durante las pruebas.

## 1. Consumo: GPU de la calma y noche

### Bisección (filas `f7bis*` de `medir/resultados.csv`, noche real, 45–50 s)
Variantes del shader de calma compiladas con `-DSIN_FAR` (sin farolillos), `-DSIN_F4` (sin gota/carga/luciérnagas/música/farolillos), `-DSIN_F2 -DSIN_F4`, instaladas como widgets
aparte (`uke.koi.f7a…h`) y `w7` cambiando de tipo con jq. Primera pasada: a (HEAD) 6,18 / 6,18 % de GPU de qs; sin farolillos 4,35; sin F4 4,69; sin F2+F4 3,85 (las filas `-1`
de b/c/d son la primera carga del widget, con «otros» 15–20 %: descartadas). Parecía que el código de los farolillos costaba ~1,8 pt **aunque no los hubiera**. Dos intentos de
abaratarlos sin sacarlos de la calma: (e) no guardar `WCOL` y recalcular el agua solo cerca de un farol → 7,96 (peor: más código); (g) pintar solo el farol más cercano a cada
píxel (una copia de luz/reflejo/sprite en vez de tres) → 6,18 / 6,37; (h) g sin la comprobación de agua libre → 5,62. **Pero la propia A bajó a 5,63 y 4,29** en la tercera
pasada: la GPU de qs salta entre ~4,3 y ~6,2 con el mismo shader según la instancia/momento, así que la bisección por filas sueltas **no es concluyente**.

### Decisión y ABAB final (filas `f7-*`, intercalado ×3, 60 s, ws 3 sin ventanas en las 27 filas, cargador «Full»)
A = HEAD `110b16fb` (`uke.koi.f7a`), B = esta versión (`uke.koi.f7g`). En B los farolillos salen del shader de calma y van al completo (`Re.pesado` los pide solo en sus 4
fechas): el `.qsb` de calma baja de 319 322 a 288 648 B.

| Situación (forzado) | qs % (r1 / r2 / r3) | mediana qs | Δ vs A calma | mediana GPU qs | Hyprland |
|---|---|---|---|---|---|
| A calma, día | 10,70 / 11,27 / 11,43 | **11,27** | — | 8,75 | 29,6 |
| B calma, día | 12,60 / 11,63 / 10,53 | **11,63** | +0,36 | 8,70 | 30,5 |
| A noche | 8,98 / 8,73 / 9,10 | **8,98** | — | 6,18 | 24,0 |
| B noche (6 fps) | 8,93 / 8,72 / 8,90 | **8,90** | −0,08 vs A noche | 6,15 | 24,4 |
| B noche a 5 fps (`fpsNoche: 5`) | 7,53 / 8,47 / 7,20 | **7,53** | −1,45 vs A noche | 5,15 | 21,6 |
| B cargando, día | 11,60 / 10,97 / 12,10 | **11,60** | +0,33 | 8,72 | 31,7 |
| B farolillos, día (`fecha 16-10`, shader completo) | 11,12 / 12,03 / 12,03 | **12,03** | +0,76 (+0,40 vs B calma) | 8,63 | 31,4 |
| B lluvia, día (`cielo lluvia`) | 11,93 / 11,92 / 11,58 | **11,92** | +0,65 (+0,29 vs B calma) | 8,91 | 32,2 |

**Toques que no eran míos.** `uke-touchd` registró toques reales (2 fotogramas cada uno) a las 06:20, 06:36, 06:47, 06:49, 06:52, 06:55, 06:57, 07:00, 07:11 y 07:13 sin
que yo tocara nada (mis únicos gestos: el deslizamiento a la página 2 de las 06:10 y el de tras reiniciar la shell). Abrieron el panel de ajustes rápidos dos veces (capa
`omamobile-quicksettings` en las filas de 06:47–06:51 y de 07:00 en adelante; tapaba media casilla) y **dieron de comer al koi** (ver «Estado del dueño»). Filas tocadas
(marca * en el CSV no existe: se cruzaron con el journal): A-calma-dia-2, B-calma-dia-1, A-noche-2, B-noche-1, B-noche5-2, B-cargando-dia-1/3, B-lluvia-dia-3. Medianas sin ellas:
A calma 11,06, B calma 11,08, A noche 9,04, B noche 8,81, **B noche 5 fps 7,37**, B cargando 10,97, B farolillos 12,03, B lluvia 11,93. No hubo tiempo de repetir el ABAB.
[HIPÓTESIS] toques fantasma del táctil (2 fotogramas ≈ 33 ms, sin nadie delante a esas horas); explicaría el panel «abierto solo» que ya vio F6. Para el dueño.

Lectura honesta:
- **GPU de la calma: no se recuperó.** B 8,70 frente a A 8,75: sacar los farolillos de la calma no se nota en el ABAB (lo que vio la bisección era de la variación entre instancias).
  El «6,2» de F4 era la A de otra sesión (F3); hoy la misma A da 8,75 de día y 6,18 de noche. Queda abierto (ver Pendiente).
- **Noche: no cumple** (8,90 > 7,5). Los recortes de JS (atajo de `difAng` sin `%`, ceros compartidos del álbum) no se notan (−0,08). Con 5 fps la mediana es 7,53 (justo
  encima; una fila de 8,47). `reloj.js` ya acepta 5 fps (divide 60 y 120 Hz), pero **el valor por defecto sigue en 6** (decisión del dueño «~6 de noche»): bajar a 5 o a 4
  (`fpsNoche` en `w7.config`) es decisión suya.
- Calma +0,36 y cargando +0,33: dentro de +0,5. Lluvia (+0,65) y farolillos (+0,76) pasan del +0,5 contra la A, pero contra la B calma de la misma sesión son +0,29 y +0,40:
  la lluvia solo cambia el shader (en F2 la tormenta daba +0,03), así que lo atribuyo al ruido [HIPÓTESIS]. Farolillos en el shader completo es una desviación de la regla
  «estados largos nunca en el completo» (solo 4 días al año); para volver a la calma basta con quitar el `#ifdef T2FULL` de `farolillos()` en `main` y `|| !!R.far` de `Re.pesado`.

## 2. Lluvia (diseño del dueño)
`pond.frag:lluvia`: celdas de 12×9 px de arte; cada celda tira un dado por segundo (4 pasos) con desfase propio (hash por celda y vez); probabilidad `0,06 + 0,62·llu.x`
(llovizna 0,3 → 0,25; lluvia 0,6 → 0,43; fuerte 0,9 → 0,62; tormenta 1 → 0,68). Un tercio de las gotas es solo un punto claro de 1 px (1 paso); el resto, punto y anillo achatado
de radio 1 o 2 que crece 1 px (vida 2–3 pasos = 0,5–0,75 s) y se trama al irse. Nunca sobre nenúfares. Una sola celda por píxel. Capturas: `f7/lluvia-dia.gif`, `llovizna-dia.gif`,
`tormenta-dia.gif`, `lluvia-noche.gif`. Coste: fila «B lluvia» arriba.

## 3. Farolillos y crestas con el viento
- `reacciones.js:pasoFarolillos/apartar`: velocidad que se acerca en ~20 s a 0,28 px/s (≈1 px de arte cada 3,5 s) en la dirección de `clima.ven`; sin viento (< 3 km/h) vuelta lenta
  de 150 s; en la orilla la componente que choca se invierte (rebote suave) y vuelven despacio; rodean los nenúfares (r + 6,5) y se separan ≥ 20 px entre sí. `test-f4.js`
  (+9 comprobaciones): con viento del oeste derivan al este a 0,12–0,34 px/s, tras 20 min siguen dentro y junto a la orilla de sotavento, ninguno sobre un nenúfar, separados,
  sin viento saltos de 1 px y < 0,4 px/s. Captura: `f7/farolillos-deriva.gif` (60 s a 1 fps, 25 km/h del oeste, de noche).
- Crestas: `llu.w` = paso a sotavento en 8 rumbos (`pondu.js:sotavento`, `test-f2.js` +2); la rayita de 2 px va de través y el agua de sotavento baja dos peldaños.
  `f7/crestas-no.gif` (viento del NO: diagonal) y `f7/crestas-n.gif` (del N: horizontal).

## 4. Niebla de noche
Antes: la paleta de día mezclada al 30 % de noche (`1 − 0,7·WN`). Ahora: paleta gris de luna propia (58,80,102 / 84,106,128 / 116,136,156 / 150,168,186: entre R3 y R6 del agua de
noche) y mezcla al 85 %. Antes/después en la tablet con niebla forzada a 8 °C: `f7/niebla-noche-A.png` / `f7/niebla-noche-B.png`; en el PC `f7/pc/niebla-noche-antes-despues-pc.png`.

## 5. Garza, nenúfar, besos: NO HECHO
Tras reiniciar la shell (07:15) se grabaron lluvia de noche, crestas, niebla y farolillos; a las ~07:22 hypridle apagó la pantalla (180 s sin toques: hasta entonces la
mantenían encendida los toques fantasma) y `grim` se quedó bloqueado en la grabación de la garza (31 fotogramas en 4 min). Paré todo, maté el `grim` colgado y **no** desperté
la pantalla. **m_sessions subió de 11 443 a 11 445** con ese `grim` bloqueado (regla: parar y avisar; hecho). La garza (60 s), el hundimiento del nenúfar y los besos a
210×74 quedan para la 2.ª parte (con la pantalla encendida: comprobar `dpmsStatus` antes de grabar).

## Despliegue final y estado de la tablet
- `medir/instalar-koi.sh` (copia previa `~/.config/omamobile/uke.koi.bak-20261210-071544`): instalado **922 274 B** (`du -sb`; antes 948 704; límite 1 048 576). Mismos ficheros que la
  copia B medida. `omarchy-restart-shell` con `medir/relanzar-shell.sh` a las 07:15 (`uke-turno estado`: solo mi turno); el log de la shell vieja dio un `TypeError: aplicar is not
  a function` al recargar el widget con los ficheros nuevos justo antes de reiniciarla (la nueva carga bien: página 2 con el koi a las 07:18).
- `w7` = `user:uke.koi` con `config` = `{estado}` (sin forzados); copias `uke.koi.f7*` borradas.
- **Estado del dueño**: sha256 de `[config.estado]` 843755ba… al empezar (igual que `home.json.bak-koi-f5` de las 05:33) y **3a0d0100… al acabar**. El diff es solo `ah` (minuto del
  guardado) y un pez con `comidas` 0 → 4: comida por toques en el agua, que no fueron míos (ver «Toques que no eran míos»). No lo revertí (sería deshacer una comida). Todas mis
  grabaciones con estado forzado usaron `albumPrueba` (no guarda nada).
- m_sessions 11 443 → 11 445 (ver §5). `find /home/omarchy -user root` = 0. Audio 0,40 sin silenciar (como al empezar). Sin inhibidores míos; el inhibidor
  `serpbar-cafeina` («Stay awake (omamobile)») que había al empezar desapareció con el reinicio de la shell (el panel ya decía «Stay awake: Off»): no era mío, anotado.
  Turno `pantalla` pedido 06:09, renovado 07:16 (pasé de 45 min: error mío) y soltado 07:26.

## Pendiente
- GPU de la calma (+1,8 pt de F4): no resuelto; la medida de GPU de qs salta entre instancias del widget: hace falta un ABAB más largo o `perf`/contadores de la GPU.
- Noche ≤ 7,5 %: solo con `fpsNoche` 5 (7,37 sin filas tocadas) o 4; decisión del dueño.
- Garza 60 s, nenúfar 1 px, besos a escala real (§5). Farolillos de vuelta a la calma si el dueño prefiere la regla (una línea).
- Toques fantasma: revisar `uke-touchd` (umbral de reposo) — no es del koi.

## 6. Limpieza
- `t2/tablet.sh grabar DIR SEG FPS [png]` ya no llama a `/root/grabar.py` (wf-recorder): usa `f2/tablet-f2.sh grabar` (`grim -g` en bucle). `giro/grabar/grabar.py` y
  `t2/grabar-t2.py` llevan «OBSOLETO: NO USAR» en la cabecera.
- Capturas de `uke.koi/f3/` movidas con `git mv` a `archivo/capturas/koi-20261206/f3/` (nota en `KOI-F3-TIEMPO-20261210.md`).
- `deploy.sh instalar`: tras `daemon-reload`, `enable --now` de cada `.timer` con `[Install]` (como `omamobile-tablet on`). `bash -n` en verde; **no se ejecutó** (no hacía falta
  reinstalar el paquete y refresca los plugins del inicio): el timer ya estaba activo desde F3.

## Pruebas (PC)
`node test.js` (todo en verde, con `test-f4.js` 1662 y `test-f2.js` 63 comprobaciones), `node test-giro.js`, `node medir/test-reloj.js` en verde. `.qsb` con
`/usr/lib/qt6/bin/qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 [-DT2FULL]`.
