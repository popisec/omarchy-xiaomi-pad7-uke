# `uke.koi` — diseño final unificado (6-dic-2026)

Referencia ejecutable única: `deploy/omamobile-tablet/widgets/uke.koi/diseno/final.py` (`python3 final.py DIR` genera las
imágenes de esta carpeta). Importa `maqueta*.py` y `c/*.py`; no copia código. Manda `ELECCION-FINAL.md` en lo visual y
`DISENO-KOI-20261206.md` en las reglas generales (lienzo 212×80, Bayer 4×4 fijo, sin contornos negros, luz arriba-izquierda).

Imágenes: `escena-dia|tarde|noche.png`, `escena-noche-cumple.png` (luna + 3 farolillos C2), `escena-nochevieja.png` (luna + 3
fuegos), `estaciones.png` (4 estaciones + helada fuerte), `clima.png` (5 bandas), `variedades.png`, `etapas.png`,
`hundimiento.png`, y extras de comprobación: `secretos.png` (fases de luna, fugaz), `fantasma.png`.

## Elemento → función de `final.py` → origen

`Estanque(momento, t, estacion, temp, cielo, luna, w, h)`; todo pinta en el orden de las llamadas salvo las luces (ver abajo).

| Elemento | Función | Origen (versión) |
|---|---|---|
| Agua día/tarde/noche + clima | `Estanque()` / `.agua()` (clase `LienzoF`) | `c/agua.py` `LienzoC` (C) + tinte de `maqueta_extras.TEMP` |
| Piedras del fondo, algas, camino | `.fondo(piedras, algas, camino)` | `maqueta_b.py` `piedras_b`, `algas_b`, `camino_b` (B) |
| Koi adulto, viejo, joven (cuerpo, cabeza, aletas, cola) | `.pez(x,y,rumbo,etapa,variedad,…)` | `maqueta_b.py` `pez_b` (B) |
| Alevines | `.alevines(x,y,n)` | `maqueta_b.py` `alevin_b` (B) |
| Huevos | `.huevos(cx,cy,n,semilla)` | `maqueta_b.py` `huevos_b` (B) sobre la rampa C |
| Variedades kohaku, sanke, showa, ogon, tancho, karasu | `.pez(..., variedad=…)` | `maqueta_b.py` (B) |
| Asagi | `.pez(..., variedad="asagi")` | `c/var-asagi.py` `pez_c` (C) |
| Bekko | `.pez(..., variedad="bekko")` | `c/var-bekko.py` `bekko_c` (C) |
| Hundimiento (pez con `z`/`tumbado`) | `.pez(..., etapa="viejo", z=, tumbado=)` | `c/hundimiento.py` `koi_c` (C) |
| Hundimiento (secuencia de ~15 s, burbujas, onda, loto de recuerdo, visita) | `.hundimiento(t, x, y, variedad)` | `c/hundimiento.py` `fotograma` (C) |
| Nenúfar | `.nenufar(cx,cy,r,loto=None)` | `maqueta.py` `nenufar` (A) |
| Loto (5 estados, destello, brasa) | `.nenufar(..., loto=estado)`, `.loto(cx,cy,estado,sobre)` | `c/loto.py` (C) |
| Rana (sentada, parpadeo, croa1/2, prepara, lengua, aire, chapuzón, asoma) | `.rana(cx,cy,r,pose)` | `c/rana.py`, `c/rana.py` croa (C) |
| Libélula | `.libelula(x,y,volando)` | `maqueta_b.py` (B) |
| Renacuajos | `.renacuajos(cx,cy,n)` | `maqueta_b.py` (B) |
| Sombra de garza | `.garza(x,y)` | `maqueta_b.py` (B) |
| Hojas de otoño / pétalos | `.hojas(pos|n)` / `.petalos()` | `maqueta_b.py` (B) |
| Hielo, escarcha, copos | `.hielo(grado 1|2|3, nieva)` | `c/hielo-copos.py` (C) |
| Niebla | `.niebla(fuerza, amanecer)` | `c/niebla.py` (C) |
| Sombra de nube | `.nube(cx,cy,rx,ry)` | `maqueta_b.py` `nube_b` (B), tabla reescrita a la rampa |
| Orilla seca | `.orilla_seca(alto)` | `maqueta_b.py` (B) |
| Luciérnagas | `.luciernagas(pts)` | `maqueta_b.py` (B) |
| Luna + fases + estrellas (+ su luz) | `.luna(fase, pos)` | `c/luna.py`, `c/luna-fases` (C) |
| Estrella fugaz | `.fugaz(fotograma 0…11)` | `c/fugaz.py` (C) |
| Pez fantasma | `.fantasma(fotograma 0…119)` | `c/fantasma.py` (C) |
| Farolillo (C2, «de pie») | `.farolillo(x,y,papel,modelo="de-pie")` | `c/farolillos.py` (C2) |
| Fuegos | `.fuegos(cx,cy,r,tipo,edad)` | `c/fuegos.py` (C) |
| Luz común | `.iluminar()` | `c/luz.py` `Luz`, `iluminar_varias` (C) |
| Onda de toque, pienso, burbujas | `.onda`, `.pienso`, `.burbujas` | `maqueta.py` (A) |
| Sombra del pez | dentro de `.pez` | `maqueta.py` / `maqueta_b.py` (A/B) |

## Conflictos de integración y cómo se resolvieron

1. **Rampa de agua C (8 tonos) frente a piezas que solo conocían 4 o 5 tonos.** `LienzoF` mantiene `pal` de 5 tonos (`pal[3]` = destello,
   `pal[4]` = fondo, valen como antes) pero `x in pal` y `set(pal)` reconocen también la rampa (`PalAmplia`): con eso funcionan sin tocar
   loto (sombra en el agua), fantasma (su charco de luz), farolillos y fuegos (reflejo solo en agua libre). Casos que no bastaba con eso:
   - `huevos_b`: la gelatina solo se ponía sobre 4 tonos → `.huevos` presta temporalmente la rampa como `pal[2]` (idea de `agua.huevos_sobre_c`, con `n` y semilla).
   - `nube_b`: su tabla «baja un peldaño» era la de B → `.nube` usa la misma regla con la rampa de 8 (abismo→más hondo, profundo→abismo, …).
   - `niebla` C: mezcla colores fijos, no hizo falta cambio. `niebla_b` ya no se usa.
   - hielo C: sus tablas `baja`/`sube`/`bajo_hielo` solo conocen 5 tonos → `_sobre_base` reduce la rampa a 5 tonos, aplica el hielo y devuelve el agua C donde el hielo no tocó.
   - fugaz: `luz_agua` solo subía profundo→medio→claro → sustituida por la misma regla sobre la rampa (abismo→profundo→medio→claro).
2. **Tinte del clima.** Los `tintar`/`_frio` repintaban el agua después de crearla; `LienzoF` aplica el tinte antes (un solo cálculo) y
   `LienzoC.tonos()` reescala los 4 tonos nuevos con el mismo tinte (ya lo hacía). Cáusticas por banda (`red`) y por cielo cubierto.
3. **Luces que se pisaban.** Luna, farolillos y fuegos aplicaban su luz cada uno sobre el resultado del anterior. Ahora `luna`, `farolillo` y
   `fuegos` solo anotan sus `Luz`; `.iluminar()` las aplica todas a la vez (`iluminar_varias`: se suman como pantallas, donde se pisan sube un
   escalón) y después pinta los emisores (reflejo de luna, reflejo y sprite del farol, estallido). Resultado: noche con luna + 3 farolillos
   sin parches ni halos pardos. El fantasma pinta su propia luz (distancia a la silueta) y va después de `iluminar()`.
4. **Fantasma y luna C.** `luna_dorada` buscaba los colores de la luna B; se sustituye por la misma regla con la paleta de `c/luna.py`.
5. **Rana y loto en la misma hoja.** La rana (9 px) y el loto C (9 px) se pisan en el nenúfar grande. La escena por defecto pone la rana en un
   tercer nenúfar (104, 14, r 8); el diseño §6 solo hablaba de dos, pero la rana lo exigía.
6. **Peces bajo el nenúfar con calor**: hay que pintar el pez antes que la hoja (la hoja le da sombra); en `clima()` estaba al revés.
7. **Fuegos sobre cosas**: se colocaron fuera de la hoja de la rana y de la cabeza del kohaku (solo posición de la escena de ejemplo).
8. Las etiquetas de las hojas de imágenes van sin tildes (la fuente por defecto de PIL no las tiene).

Dudas abiertas: (a) las piedras del fondo B (gris-azul) sobre el agua C se leen algo más oscuras en las pozas hondas; no se cambió (es la elección B);
(b) `koi_c` (hundimiento) pinta el patrón B de la variedad: un viejo asagi/bekko se hunde con el patrón B, no con el C; (c) el hielo C se
diseñó sobre agua de A: en `estaciones.png` la helada fuerte queda muy blanca (es la pieza elegida); (d) el pez fantasma y la rana
usan fotogramas y no tiempos continuos: la API los toma por fotograma/pose y la lógica de reloj queda para el widget.

## Para el shader (uniformes y parámetros por elemento)

Comunes: `hora` (mezcla de paletas día/tarde/noche), `paso_agua = floor(t·4)` (todo lo del agua), `banda`/`temp` (tinte `mix(rampa, color, k)`
sobre la rampa de 8 tonos y fuerza de la red), `cielo`, `fps` del widget. Los tramados dependen solo de (x, y) de pantalla.
- **Agua**: rampa de 8 tonos por momento (abismo, profundo, medio, claro, somero, luz, chispa y destello) + `red` (0 noche/helada … 2 calor),
  `ondas`, `rayas`, `chispas`, `calma`, `casilla`, `reloj` y `foco` (tarde: óvalo fijo arriba-izquierda; noche: centro = luna). Ruido de
  profundidad + ruido estirado fijo en pantalla + celdas de Worley de 9 px solo en agua somera + tabla de casillas con hash.
- **Peces (B)**: espina con `rumbo`, `curva`, `fase`; `etapa`, `variedad` (genes base/mancha1/mancha2/patrón/semilla), `z`, `tumbado`; sombra
  (+2,+3) tramada. Asagi: 5 zonas, ~15 tonos fijos y malla de 6 vecinos; chispa de escama (`chispa` = nº de escama). Bekko: 3–4 óvalos por
  semilla y 3 tonos de piel.
- **Hundimiento**: uniforme `t` (0…15 s): `vuelco` = `asin(v) − ángulo`, `z` en 5 escalones, `apagado`, anillos (distancia a elipse + regla angular),
  burbujas y capullo/loto = sprites de 1 a 7 px; el koi más cercano `visita` desde 13 s.
- **Loto**: 5 sprites 9×9 de 11 colores (`estado`, `destello` 0–3, `brasa` 0–2); sombra (+1,+1) y reflejo = vecindad.
- **Rana**: sprites ≤ 9×12 de 11 colores elegidos por `pose`; sombra (+1,+1) en hoja y (+3,+5) tramada en el aire; anillos = onda A.
- **Luna**: sprite 11×11 de 5 colores, `fase`, `paso_agua` (corte de onda = paso/2 mod 4), balanceo 1 px; luz = `Luz(radio, fuerza)` según la fase;
  7 estrellas fijas en luna nueva. **Fugaz**: `fotograma` 0…11, distancia a la cabeza sobre la línea en escalera; 6 sprites ≤ 9×9.
- **Fantasma**: silueta del ogon con otra tabla de 5 oros, sin sombra; `camino` (spline de 6–7 puntos), `s`, `nace`, `disuelve`, `luna_oro`;
  luz = distancia a la silueta, 9 colores fijos; ~30 chispas con hash fijo.
- **Luces (`iluminar`)**: lista de ≤ 4 luces `(cx, cy, radio, color, fuerza, borde, tope, trama, realce)`; por píxel: distancia → 3 escalones con Bayer
  fijo → mezcla; se suman como pantallas. Farolillo: sprite 7×7 + 2 luces (vela, charco) + 6 guiones de reflejo; fuegos: 3 números por edad
  (alcance, hueco, caída) + luz cercana y ambiente.
- **Hielo**: `G` (grado) y `base` en un uniforme; zona = ruido lento + celdas de 6,5 px; se calcula una vez y se guarda. Copos/escarcha: sprites 1–9 px.
- **Niebla**: ≤ 5 jirones `(cx, cy, ½largo, ½alto, px/s, semilla)`, `fuerza`, `amanecer`; última pasada sobre el color ya pintado, 4 colores fijos.
- **Nube, orilla seca, hojas, pétalos, luciérnagas, renacuajos, garza, algas, camino, libélula, huevos (B), nenúfar/pienso/onda/burbujas (A)**:
  sprites o reglas geométricas de una pasada; la nube solo baja un peldaño de la rampa de 8 tonos; la orilla seca es una franja con borde
  ondulado y hash.
