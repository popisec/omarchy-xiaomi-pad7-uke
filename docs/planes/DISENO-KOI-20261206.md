# Diseño visual de `uke.koi` — estanque vivo en pixel-art (6-dic-2026)

> Diseño (qué se ve y cómo), no implementación. Acompaña a `PLAN-KOI-20261206.md` §8. La **referencia ejecutable** es
> `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/diseno/maqueta.py` (Python + PIL): cada regla de aquí está escrita allí como
> código, y sus imágenes están en `archivo/capturas/koi-20261206/diseno/` (`escena-dia|tarde|noche.png`, `etapas.png`,
> `variedades.png`, `hundimiento.png`). Si este texto y la maqueta discrepan, **manda la maqueta** salvo en los puntos
> marcados «mejorar sobre la maqueta».

## 1. Lienzo y principios

- Lienzo de arte **212×80** (casilla 4x2), cada píxel de arte = 5 px lógicos = 10 físicos. Para otros tamaños:
  `floor(ancho/5) × floor(alto/5)`; los tamaños de los peces **no** escalan con la casilla (una casilla mayor = más estanque).
- Vista cenital. Luz desde arriba-izquierda. Sin contornos negros: el volumen se da con **un tono de sombra** por color.
- Sin transparencias: todo lo «translúcido» (aletas, sombras, desvanecimientos) es **tramado Bayer 4×4 fijo en pantalla**.
- Nada «hierve»: todo se evalúa en el centro del píxel de arte; el agua avanza a **4 pasos por segundo** aunque los
  peces vayan a más fotogramas.
- Orden de pintado (de abajo arriba): agua → piedras del fondo → sombras de peces → huevos → peces (los hundidos primero)
  → pienso → sombra de nenúfar → nenúfar y loto → ondas, burbujas, lluvia, reflejo de luna.

## 2. Agua

| Momento | profundo | medio | claro | destello | fondo/sombra |
|---|---|---|---|---|---|
| día | `#12324a` | `#1b4a66` | `#2a6a86` | `#6fb3c2` | `#0c2236` |
| tarde | `#2a2f4a` | `#3d4466` | `#66587a` | `#e3a36f` | `#1b1e33` |
| noche | `#0a1826` | `#10263a` | `#183650` | `#3f6688` | `#060f19` |

- Tres tonos elegidos por un campo de ondas lento (suma de 3 senos) + tramado Bayer en las fronteras (`Lienzo.agua`).
- **Cáusticas**: motas cortas de color «destello» donde se cruzan dos ondas, solo dentro de «manchas de luz» que derivan
  despacio; nunca líneas largas (*mejorar sobre la maqueta*: aún salen algunas diagonales largas; cortar a ≤ 4 px).
- **Fondo**: ~9 grupos de piedras de 3–5 px en el tono «fondo», tramadas, fijas (semilla): dan profundidad gratis.
- Transición día↔tarde↔noche: mezcla lineal de paletas con una uniforme `hora` (amanecer 7–8 h, tarde 18–20 h, noche
  21–6 h). De noche: reflejo de **luna** (disco de radio 4 tramado, más denso en el centro, `#d8dce6`, se mece 1 px).
- Lluvia (más adelante): anillos pequeños (radio 2→4) de color «destello», máx. 6 a la vez.

## 3. Koi

### 3.1 Etapas (px de arte)

| Etapa | Largo cuerpo | Medio ancho máx. | Cola | Detalle |
|---|---|---|---|---|
| Huevo | 1 | — | — | 1 px `#f4d9a0` + 1 px de sombra abajo-derecha; puesta de 3–6 en un radio de 3 px, junto a un nenúfar |
| Alevín | 4 | 0,7 | 1 | un solo color = base mezclada 50 % con crema `#f4e3b5`; sin ojos, manchas ni aletas; el último píxel colea |
| Joven | 11 | 2,0 | 4 | 1 mancha; sin ojos ni pectorales |
| Adulto | 22 | 3,8 | 7 | 3 manchas, ojos, pectorales, lomo |
| Viejo | 25 | 4,1 | 7 | como el adulto pero colores 35 % hacia `#b9b4a8`, cola caída hacia un lado, mitad de ondulación, **dos barbillas** claras de 1 px junto al morro |

- **Silueta** (`perfil`): morro redondeado (crece como raíz hasta u=0,14), ancho máximo hasta u=0,45 y luego se afina
  linealmente hasta el 20 % en la base de la cola. La espina es un arco (curvatura = giro) con una ondulación que crece
  hacia la cola (`sin(fase − u·4,2)`), más amplia cuanto más rápido nada.
- **Cola**: abanico de dos lóbulos con muesca central. *Mejorar sobre la maqueta*: sólida en el primer tercio (color
  base aclarado) y tramada al 50 % en las puntas; en la maqueta sale demasiado filamentosa.
- **Pectorales** (adulto/viejo): a u≈0,28, 3 px hacia fuera y atrás, tramadas 50 %; se abren al frenar.
- **Volumen**: lomo = franja central 16 % más oscura entre u 0,22–0,78; borde abajo-derecha 22 % más oscuro.
- **Ojos**: 1 px `#14141c` a cada lado en u≈0,1 (solo adulto y viejo).
- **Sombra**: la misma silueta en tono «fondo», tramada 50 %, desplazada (+2, +3). Es lo que hace que el pez «flote».

### 3.2 Variedades (genes → aspecto)

| Variedad | Base | Mancha 1 | Mancha 2 | Patrón |
|---|---|---|---|---|
| Kohaku | blanco `#f1ebe0` | rojo `#d9432f` | — | sillas (parches que cruzan el lomo) |
| Sanke | blanco | rojo | negro `#2b2b33` | sillas + motas pequeñas |
| Showa | negro | rojo | blanco | sillas + motas |
| Ogon | oro `#f2c14e` | — | — | liso |
| Tancho | blanco | rojo | — | una «luna» redonda en la cabeza (u≈0,17) |
| Asagi | azul gris `#7d9bb5` | naranja `#f08a3c` | — | flancos (bandas naranjas a los lados) |
| Karasu | negro | — | — | liso (raro) |
| Bekko | crema `#f4e3b5` | negro | — | motas |

Genes por pez: `base`, `mancha1`, `mancha2`, `patrón`, `semilla` (posición de los parches). Las manchas son elipses en
coordenadas del cuerpo (u a lo largo, v a lo ancho), así se doblan con el pez. Los dos koi iniciales: un **kohaku** y un
**ogon** (los del estanque original: blanco con rojo y naranja). Crías: cada gen de un progenitor al azar, 10 % de mutación;
karasu y tancho solo por mutación.

### 3.3 Movimiento visible

- Adulto: nado amplio y continuo, ondulación de cola ~1 ciclo/s. Joven: más rápido, giros bruscos. Alevines: banco
  apretado (radio 6 px) que va detrás de un adulto. Viejo: lento, se para 3–6 s a la sombra del nenúfar.
- De noche: casi quietos, ondulación mínima, colores 45 % hacia el azul del agua.
- Las posiciones de cabeza se cuantizan a medio píxel de arte como mucho, para que los bordes no parpadeen.

## 4. Vida y muerte

- **Puesta**: dos adultos giran en círculo (radio 12 px, 8 s) y dejan los huevos junto al nenúfar. Al día siguiente cada
  huevo «se abre» con un destello de 1 px y sale un alevín.
- **Hundimiento** (`hundimiento.png`, ~10 s, variable `z` 0→1):
  1. 0–3 s: se queda quieto; la cola deja de ondular.
  2. 3–5 s: **se tumba de costado** (el ancho baja un 35 %, desaparecen los ojos).
  3. 5–10 s: `z` sube: encoge hasta el 70 %, el color se funde con el tono «fondo» (`z^1.5·0,85`), la **sombra se le
     acerca** hasta quedar debajo, y desde z=0,55 la silueta se deshace con tramado. Suben 2–3 burbujas `#cfe8ef` de 1 px.
  4. 10 s: onda final de color «destello» donde estaba y, si el dueño quiere recuerdos, brota un **loto**.
- Los dos peces más cercanos viran hacia el punto durante 4 s y siguen su camino.

## 5. Objetos del estanque

- **Nenúfar**: disco verde `#4f8a4a` (radio 8 el grande, 5 el pequeño) con muesca hacia abajo-derecha, borde oscuro
  `#35643a` en la mitad inferior-derecha, brillo `#7fb86a` arriba-izquierda, tres venas; sombra tramada (+2, +3). Se mece
  1 px muy despacio. El grande lleva un **loto** (cruz de 5 px rosa `#f2c4d0`/`#e58fa8`, centro `#f4d35e`).
- **Pienso**: granos de 1 px `#e9c46a` con 1 px de sombra; derivan despacio; desaparecen cuando una cabeza los toca.
- **Onda de toque**: 2 anillos de 1 px en color «destello», ligeramente achatados (×0,8 en vertical), que crecen a pasos de
  1 px y se apagan con tramado.
- **Burbujas**: 1 px `#cfe8ef`, suben 6 px con vaivén de 1 px.

## 6. Composición por defecto (casilla 4x2)

Nenúfar grande con loto arriba-derecha (158, 24), pequeño arriba-izquierda (22, 16); los huevos siempre junto al grande;
el viejo descansa bajo el grande. Márgenes: ninguna cabeza a menos de 6 px del borde (ningún pez cortado).

## 7. Pendiente de decidir (dueño)

- Recuerdos: ¿loto por cada koi que vivió? Nombres: ¿automáticos, editables o ninguno?
- ¿El agua sigue el tema de Omarchy (tinte con el color de acento) o se queda con estas tres paletas fijas?

## 8. Extras aprobados por el dueño (6-dic: «me gustan todas») 

Referencia ejecutable: `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/diseno/maqueta_extras.py` → `estaciones.png`,
`criaturas.png`, `reacciones.png`, `secretos.png` (en `archivo/capturas/koi-20261206/diseno/`). Los sprites están como
rejillas ASCII con su paleta en ese fichero. Regla común: **todo es ambiente, nada exige atención ni castiga**; como mucho
un «evento» de criatura a la vez; ninguno sube los fps por encima de los del estanque.

### 8.1 Estaciones (por fecha real; transición gradual de 7 días)

| Estación | Qué cambia |
|---|---|
| Primavera (21-mar → 20-jun) | 12–16 pétalos de cerezo `#f6c9d6`/`#eaa3bb` de 1–2 px que derivan; loto abierto; **renacuajos** en una orilla durante las 3 primeras semanas |
| Verano (21-jun → 22-sep) | un tercer y cuarto nenúfar, dos lotos; es cuando más salen **libélula** y **rana** |
| Otoño (23-sep → 20-dic) | 8–10 hojas caídas (3 formas, `#d9822b` `#b5541f` `#e3b23c`) con sombra, que derivan despacio; lotos cerrados (sin flor) |
| Invierno (21-dic → 20-mar) | agua 22 % hacia `#8fb2c4`; **hielo** en las orillas (banda irregular de 3–7 px, `#cfe6ee` y `#a8cfdc` tramado); copos de 1 px; peces al 40 % de velocidad; no hay puestas |

### 8.2 Criaturas y plantas

- **Libélula** (7×5, cuerpo turquesa `#4fd0c0`, alas `#dff3f0`): de día, cada ~10 min entra por un borde en 3–4 tramos
  rectos con pausas, se posa 20 s en un nenúfar (sin sombra al posarse; con sombra lejana (+3,+5) en vuelo) y se va.
- **Rana** (6×5, `#a6d94f` con manchas `#2f5e2a`, ojos claros): aparece sobre un nenúfar; croa hinchando el cuerpo 1 px
  (2 fotogramas) cada 6–10 s; a los 1–3 min salta al agua (onda) y desaparece. Tres veces más frecuente con lluvia.
- **Renacuajos**: puntos oscuros de 2 px con colita tramada, en grupo de 3–5, quietos con pequeños tirones.
- **Garza**: solo su **sombra** (cuerpo ovalado 15×9, cuello en S de 14 px, pico, patas), tramada densa en tono «fondo»,
  que cruza despacio un lateral una vez al mes como mucho. Los peces se van bajo los nenúfares y vuelven al irse. Nunca
  pasa nada más. *Mejorar sobre la maqueta*: silueta más reconocible (alas plegadas, cabeza).
- **Algas**: 4–5 matas de 5–7 px junto a las piedras del fondo (`#3a8f5c`/`#58b06f`, 20 % hacia el agua), se mecen
  1 px con el reloj lento del agua. Van por debajo de los peces.
- **Camino de piedras**: una piedra 3×2 (`#7a8290`, brillo `#b3bbc6`) por cada generación nacida, en fila por la orilla
  inferior de izquierda a derecha (máx. ~30; después se apilan en una segunda fila).

### 8.3 Reacciones a la tablet

- **Notificación**: una gota — píxel claro + dos anillos pequeños (radio 2 y 4) — en un punto al azar del tercio superior.
- **Cargando**: paleta del agua 14 % hacia `#e3a36f` (cálida) y 2–3 **luciérnagas** (`#f6e58d` con halo tramado en cruz)
  que parpadean despacio; se van al desenchufar.
- **Música sonando**: sin compás falso — los nenúfares cabecean 1 px y cada ~2 s sale un anillo suave de debajo del
  grande; la cola de los peces ondula un 30 % más. Con pausa, calma.
- **Fechas**: cumpleaños (fecha en ajustes) → 3 **farolillos** de papel (3×4, `#f4a340`, luz `#fff1b8`, halo tramado)
  flotando todo el día; Nochevieja 00:00–00:10 → reflejos de **fuegos** (estallidos radiales tramados rosa, amarillo y azul).
- **Luna real**: el reflejo sigue la fase lunar (disco de radio 4 enmascarado); con luna nueva, 6–8 estrellas de 1 px
  reflejadas; del 10 al 14 de agosto, una **estrella fugaz** (trazo de 7 px que se apaga) cada pocos minutos.
- **Lápiz cerca** (si el sistema da el «hover» del lápiz): punto claro con un anillo tenue bajo la punta; los peces
  curiosos (jóvenes primero) se acercan a 10 px y lo siguen.

### 8.4 Toques y secretos

- **Pez fantasma**: tres toques seguidos en la luna → un koi dorado pálido `#f7e7a0` hecho solo de tramado (sin sombra)
  cruza el estanque 10 s dejando una estela de purpurina `#fff6c8`, y se disuelve.
- **Piedrecita**: cinco toques en el mismo punto de una orilla → una piedra rebota en 4 ondas cada vez más pequeñas y
  juntas (radios 6, 4, 3, 2).
- **Tocar un nenúfar**: se hunde 1 px (pierde la sombra un instante) y suelta un anillo; si lleva la rana, salta.

### 8.5 Memoria

- **Álbum** (en los ajustes del widget, no sobre el estanque): una fila por koi que ha vivido — su dibujo a tamaño
  adulto con su variedad y sus manchas, nombre, fechas y variedad; los raros (karasu, tancho) con marco dorado.

### 8.6 Orden sugerido de construcción

G2 ciclo de vida → G3a estaciones + algas + camino + luna real → G3b libélula, rana, renacuajos, tocar nenúfar →
G3c reacciones (notificación, cargando, música, fechas) → G3d secretos, garza, lápiz, álbum.

## 9. Temperatura y cielo reales (idea del dueño, 6-dic)

Reparto: **la estación pone el decorado** (pétalos, hojas, lotos) y **el tiempo real pone el estado del agua y el ánimo de
los peces**. Datos: la temperatura, el estado del cielo y el viento del lugar donde está la tablet, los mismos que ya usa
el widget del tiempo del inicio (sin peticiones propias; sin dato → 15 °C, cielo despejado). Referencia: `clima.png`
(`maqueta_extras.py`, tabla `TEMP` y funciones `niebla`, `nube`, `orilla_seca`). Los cambios son graduales (media de la
última hora), nunca saltos.

| Temperatura | Agua | Peces | Detalles |
|---|---|---|---|
| ≤ 2 °C (helada; rara en CIUDAD-EJEMPLO) | 34 % hacia `#a9c4d4`, sin cáusticas | casi quietos en el centro, 30 % de velocidad | **hielo en las orillas** (el de invierno), escarcha en los nenúfares (3–4 px blancos) |
| 3–9 °C (frío) | 20 % hacia `#8fb2c4`, pocas cáusticas | lentos (60 %) | por la mañana (hasta las 10 h) **niebla**: jirones blancos tramados que derivan (*mejorar sobre la maqueta*: más ralos y alargados) |
| 10–19 °C (templado) | paleta base | normales | — |
| 20–27 °C (cálido) | 16 % hacia turquesa `#2f9a9a`, más cáusticas | activos (120 %), más saltos a la superficie | más libélulas; la rana sale más |
| ≥ 28 °C (calor) | 26 % hacia verde cálido `#5aa37a`, cáusticas al doble | a mediodía se quedan **a la sombra de los nenúfares**; suben a «besar» la superficie (burbuja + anillo) | **orilla seca**: franja de 1–3 px de guijarros `#8a7f6a`/`#b3a78c` en el borde inferior (baja el nivel); el loto se cierra a mediodía |

El hielo del invierno de calendario (§8.1) pasa a depender de esto: **solo hay hielo si de verdad hace ≤ 2 °C**; un
invierno suave de CIUDAD-EJEMPLO se ve como «frío» (agua gris, niebla por la mañana, peces lentos) y los copos solo si nieva.
Para que el hielo no sea imposible de ver en CIUDAD-EJEMPLO: también aparece una **escarcha fina** (banda de 1–2 px solo en las
esquinas) la mañana más fría de cada invierno, sea cual sea su temperatura.

Cielo y viento:
- **Nubes**: con cielo cubierto, menos cáusticas y **sombras de nube** (manchas grandes tramadas en tono «fondo») que
  cruzan despacio; con sol, cáusticas plenas.
- **Viento**: las hojas, pétalos y el pienso derivan en la dirección real del viento, más rápido cuanto más sopla; con
  viento fuerte (> 40 km/h) pequeñas crestas claras de 2 px en el agua.
- **Tormenta**: además de la lluvia, un fotograma de «relámpago» (toda la paleta un tono más clara) de vez en cuando.
- **Lluvia** ya estaba (§2): más anillos cuanto más llueve.
