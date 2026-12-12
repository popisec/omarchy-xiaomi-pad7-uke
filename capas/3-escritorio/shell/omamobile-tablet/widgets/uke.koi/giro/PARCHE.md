# Parche de giro para `uke.koi` (6-dic-2026)

Queja del dueño (visto en la tablet): «el giro de los peces no me gusta: cómo giran de lado a lado».
Este directorio trae el arreglo **sin tocar el widget**: `giro.js` (módulo nuevo), `giro.patch` (cambios a `koi.js`, `pondu.js`,
`pond.frag`, `reloj.js`, `test.js`, `medir/simular.js`, `medir/instalar-koi.sh`), `test-giro.js` y las herramientas para grabar y comparar.
Base del parche: commit `30518a35` (estanque en subsuperficie, fps 8/12/6). `Widget.qml` y `Estanque.qml` **no cambian**.

## 0. Dónde está la prueba (todo grabado en la tablet, `archivo/capturas/koi-20261206/giro/`)

- **Antes y después a la vez** (toma del 6-dic 14:25, 82 s, 5 toques iguales en los dos): el koi real arriba y el widget de prueba
  `uke.koi-giro` debajo, misma pantalla y mismo estado inicial → `tablet-antes-arriba-despues-abajo-completo.mp4`.
- Por tipo de movimiento, GIF a velocidad real y tira (antes arriba, después abajo): `tablet-{recto,giro,vuelta,cerrado,comer}-antes.gif`,
  `…-despues.gif`, `…-tira.png`.
- Primera toma, solo el koi real (13:39, 78 s): `antes-tablet-{recto,giro,vuelta,comer,comer2}.gif` y sus tiras.

## 1. Qué estaba mal

Grabación de la casilla real (wf-recorder; 8 fps en calma y 12 comiendo, medido en el vídeo).

| Lo que se ve | Por qué (código de antes) | Medida |
|---|---|---|
| **El cuerpo es un palo que pivota sobre la cabeza**: en `antes-tablet-vuelta` y `tablet-vuelta-antes` el ogon da media vuelta en 2,5 s casi sin moverse del sitio y la cola barre un arco de ~30 px como la aguja de un reloj | `pasoPez` gira la cabeza a velocidad angular fija (1,1 rad/s; 1,65 comiendo) y `espina()` cuelga el cuerpo recto detrás del rumbo: radio de giro de la cabeza 7,7 px con un cuerpo de 29 px | la punta de la cola va **7,8 veces más rápida que la cabeza**; el cuerpo solo se dobla **27°** (`node test-giro.js`, última línea) |
| La poca curva que hay va **al revés**: la cola se abre hacia fuera del giro en vez de quedarse donde pasó la cabeza | `a += f.curva / n` con `curva = +0,35·giro`: seguir el camino pide el signo contrario y ~8 veces más doblez (largo/radio = 2,9 rad) | — |
| **Latigazos**: entra y sale del giro de golpe; con el objetivo justo detrás cabecea a un lado y a otro | giro «todo o nada» (`clamp(d, ±omega·dt)`) sin aceleración angular; el error salta entre +π y −π | velocidad angular 0 → 1,1 rad/s en un fotograma |
| **Aleteo fuera de ritmo**: la cola bate igual parado que nadando, y medio cuerpo se balancea con ella | fase `5,0 + 0,25·vel` (0,8 Hz a velocidad 0) y amplitud fija `0,9·u` que arranca en la cabeza | 1,13 Hz a 8,5 px/s, ±4 px en la punta |
| **Pivote parado en la orilla**: si el paso no cabe, gira sin avanzar | rama `valido(st, f, f.x, f.y, nAng…)` | — |
| Cuerpo quebrado | espina de 3 tramos | — |

## 2. Qué cambia (el movimiento, como lo haría un animador)

1. **El cuerpo sigue el camino de la cabeza** (`Giro.seguir`): cadena de 12 tramos + 4 de aleta que avanza por su propio rastro
   («follow the leader» remuestreado por distancia, así da lo mismo a 6, 8 o 12 fps). En un giro el cuerpo queda en **C** sobre la
   trayectoria y la cola pasa por donde pasó la cabeza. Un empujón lateral (otro pez) traslada el cuerpo, no lo gira. Parado se
   endereza despacio (0,9/s). La orilla no se atraviesa: la cola resbala a lo largo (`Giro.contener`).
2. **Timón** (`Giro.timon`): velocidad angular con aceleración limitada (3 rad/s² en calma, 8 comiendo) y frenada proporcional (no se
   pasa del rumbo); **nunca gira parado** (ω ≤ v·curvatura); la curvatura la limita lo que el cuerpo puede doblarse: un latigazo corto de
   cabeza (radio ≥ 0,36 largos en calma, 0,28 comiendo) y luego giro sostenido con el cuerpo plegado como mucho 1,9 rad (2,1 comiendo).
   Media vuelta: elige una vez el lado con más sitio y lo mantiene.
3. **Coletazos y planeo** (`Giro.nado`): la onda nace detrás de la cabeza (u > 0,24: ojos y morro quietos) y crece hacia la cola;
   frecuencia `0,42 + 0,9·(largos/s)` Hz (0,67 Hz de crucero, 0,94 comiendo), amplitud con el esfuerzo (base de la cola ±1,5 px, punta de
   la aleta ±3,5 px en un adulto), tope de 1,7 rad de fase por fotograma. En calma bate 2–4 veces y planea 0,7–1,6 s (25 % del tiempo);
   comiendo o girando no planea. La aleta caudal va con retraso de fase (látigo).
4. **Orilla y comida**: previsión de pared con histéresis de 0,6 s (sin vaivén) y cabeza que resbala en vez de clavarse; llega al
   grano frenando; prefiere el grano que tiene delante; si el grano cae dentro de su círculo de giro sigue recto y vuelve (no orbita);
   los granos ya no caen a menos de 11 px del borde (antes 3: inalcanzables).
5. **Dibujo**: espina de **5 puntos** (4 tramos) en vez de 4, y el shader le intercala los 4 puntos medios de la curva que pasa por
   ellos (Catmull-Rom) → **8 tramos**: el cuerpo plegado se ve curvo, no quebrado.

Resultado medido (`node test-giro.js` con el `koi.js` parcheado): media vuelta en 2,8 s (antes 2,3 s), la punta de la cola va 2,2 veces
más rápida que la cabeza (antes 7,8; lo que queda es el coletazo) y el cuerpo se dobla hasta 111° (antes 27°).

## 3. Puntos de espina y coste

- **5 puntos, 0 uniformes nuevas.** Se reempaqueta lo que ya había, y por pez siguen cambiando **3 `vec4` por fotograma** (`a`, `b`, `d`),
  los mismos que hoy (hoy `d` cambia por el ángulo de la cola):

  | uniforme | antes | después |
  |---|---|---|
  | `fNa` | p0, p1 | p0, p1 |
  | `fNb` | p2, p3 (base de cola) | p2, p3 |
  | `fNc` | largo, ancho, cola, z | igual |
  | `fNd` | etapa·16+variedad, semilla, tumbado, **ángulo de cola** | **p4 (base de cola) x, y**, **ángulo de cola**, etapa·16+variedad |
  | `fNe` | apagado, ojo cerrado, (edad), (muriendo) — las dos últimas no las leía el shader | apagado, ojo cerrado, **semilla**, **tumbado** |

  ¿6–7 puntos? Harían falta un `vec4` más por pez y fotograma (+33 % de asignaciones de pez); no hace falta: la curva la pone el shader.
- **ALU**: `shape()` pasa de 3 a 8 llamadas a `seg()` (~+75 ALU) más 4 puntos medios (~16 ALU), solo en los píxeles dentro del círculo
  de cada pez (212×80 de arte; el informe G3 ya midió que el coste es de Qt, no de la GPU). El `.qsb` pasa de 185 556 a 189 174 B.
- **CPU (JS)**: `step + uniformes` en node: 62 → 98 µs por fotograma con 2 peces (119 → 183 µs con 4 + 4 alevines); a 8–12 fps son
  < 2 ms por segundo en el PC. **Hay que volver a medir el consumo en la tablet** con `medir/medir-koi.sh` tras aplicarlo.
- Fotogramas idénticos (`medir/simular.js`): igual que antes en calma (ya cambiaban todos; el pez no se queda nunca clavado).

## 4. Cómo aplicarlo

```bash
cd capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi
giro/aplicar.sh          # git apply --check + git apply giro.patch, copia giro.js y test-giro.js, recompila pond.frag.qsb, pasa los tests
medir/instalar-koi.sh    # ya incluye giro.js en la lista de ficheros; después omarchy-restart-shell (turno pantalla)
```

`giro/aplicar.sh --en DIR` deja una copia parcheada en `DIR` sin tocar el repo (así se montó el widget de prueba). Si el parche no
encaja porque el widget ha cambiado, este es el cambio exacto, fichero a fichero (el diff completo es `giro.patch`):

### `koi.js`
```diff
 .pragma library
+.import "giro.js" as Giro
…
+var GIRO = { calma: { rmin: 0.36, bmax: 1.9, acel: 3.0 }, agil: { rmin: 0.28, bmax: 2.1, acel: 8.0 } };
+var HOLGURA = 2.5;
 darMovimiento():   + m.cu = null; m.evita = 0; m.lado = 0;
 redimensionar():   + f.cu = null (los peces se recolocan con el cuerpo recto)
-function espina(f, x, y) { …12 pasos con f.curva y sin(f.fase - u*4.2)… }          // 4 puntos
+function cuerpo(f) { if (!f.cu) { f.cu = Giro.crear(f.x, f.y, f.ang, dims(f).largo, f.curva || 0, f.id || 1); f.cu.fase = f.fase || 0; } return f.cu; }
+function espina(f, x, y) { Giro.ajustarLargo(c, largo); … Giro.puntos(cuerpo(f), largo, cola, 4, amp) … }   // 5 puntos + .tip + .ca
+function margenCabeza(f) / dentro(st, m, x, y)
-function valido(st, f, x, y, ang, curva, fase)      +function valido(st, f, x, y)   // solo al crear/redimensionar (acomodar)
 nuevoObjetivo():   m = MARGEN + 8 (antes + 6)
 granoMasCercano(): + 7·(1 − cos(ángulo)) px de ventaja a los granos de delante
+function centroGiro(st, f, s, r, m)                  // sitio libre a cada lado, para elegir hacia dónde dar la media vuelta
 pasoPez():
-  if (f.muriendo) return;
+  if (f.muriendo) { Giro.rigido(cuerpo(f), f.x, f.y, f.ang); …; return; }
   (la elección de objetivo —cortejo, grano, visita, onda, paseo— no cambia)
-  var omega … hasta el bloque «sin salida» (giro todo o nada, curva = giro*0.35, fase 5.0 + vel*0.25, valido/rechazos)
+  orilla (f.evita 0,6 s) → err → lado de la media vuelta (f.lado) → zona muerta del círculo de giro
+  → vObj (frena al llegar al grano) → Giro.nado → f.vel → f.ang += Giro.timon(…) → avanza con la cabeza dentro de margenCabeza
+  → Giro.seguir(c, f.x, f.y, f.ang, L, dt, 0.9·lento²) → Giro.contener(c, …)
-  if (grano && dist < 2.5)      +  if (grano && dist < 3.2)
 separar():         valido(…) → dentro(st, margenCabeza(pez), …)
 tocar():           granos a ≥ 11 px del borde (antes 3)
 uniformes():
-  u[s+"d"] = [g.base + 8*g.mancha1 + 64*g.mancha2, g.patron + 8*cod, g.semilla % 97, f.tumbado];
-  u[s+"e"] = [f.apagado, f.ojoCerrado, min(edad, 99), f.muriendo ? 1 : 0];
+  u[s+"d"] = [p[4][0], p[4][1], p.ca, 8*cod];
+  u[s+"e"] = [f.apagado, f.ojoCerrado, g.semilla % 97, f.tumbado];
```
Campos nuevos por pez, **no se guardan** (el estado guardado no cambia): `f.cu` (cadena y ritmo de nado), `f.evita`, `f.lado`.
`f.curva` solo se usa ya como pose inicial (la demo); `f.giro` y `f.fase` se siguen rellenando (= `cu.w`, `cu.fase`).

### `pondu.js`
```diff
-function angCola(f, d) { … }                         // el ángulo de la aleta lo da ya Giro.puntos (p.ca)
 ajustar(), por pez:
+    var d0 = u[s + "d"];
     u[s + "c"] = [dm.largo, w, cola, f.z];
-    u[s + "d"] = [et * 16 + vr, semilla % 97, f.tumbado || 0, angCola(f, dm)];
-    if (!u[s + "e"]) u[s + "e"] = [f.apagado || 0, f.ojoCerrado || 0, 0, 0];
+    u[s + "d"] = [d0[0], d0[1], d0[2], et * 16 + vr];
+    u[s + "e"] = [f.apagado || 0, f.ojoCerrado || 0, semilla % 97, f.tumbado || 0];
```

### `pond.frag` (y recompilar `pond.frag.qsb`)
```diff
 seg():      bu = (i + h) / 3.0;  →  bu = (i + h) / 8.0;
-float shape(vec2 q, vec4 s0, vec4 s1, vec4 pr, vec4 gn, out vec4 inf, out vec2 aux) {
+float shape(vec2 q, vec4 s0, vec4 s1, vec2 p4, vec4 pr, vec4 gn, out vec4 inf, out vec2 aux) {
-    seg(q, p0, p1, 0.0, …); seg(q, p1, p2, 1.0, …); seg(q, p2, p3, 2.0, …);
+    vec2 m0 = (3.0 * p0 + 6.0 * p1 - p2) * 0.125;
+    vec2 m1 = (9.0 * (p1 + p2) - p0 - p3) * 0.0625;
+    vec2 m2 = (9.0 * (p2 + p3) - p1 - p4) * 0.0625;
+    vec2 m3 = (3.0 * p4 + 6.0 * p3 - p2) * 0.125;
+    seg(q, p0, m0, 0.0, …); seg(q, m0, p1, 1.0, …); seg(q, p1, m1, 2.0, …); seg(q, m1, p2, 3.0, …);
+    seg(q, p2, m2, 4.0, …); seg(q, m2, p3, 5.0, …); seg(q, p3, m3, 6.0, …); seg(q, m3, p4, 7.0, …);
     cola:        vec2 r3 = q - p3;  →  q - p4;
     pectorales:  q - mix(p0, p1, 0.81)  →  q - mix(p1, m1, 0.16)      (misma u = 0,27)
     aleta joven: q - mix(p0, p1, 0.9)   →  q - mix(p1, m1, 0.40)      (misma u = 0,30)
-void fishShadow(…, vec4 gn, vec4 ex) {            +void fishShadow(…, vec4 dd, vec4 ex) {
-void fishBody(…, vec4 gn, vec4 ex) {              +void fishBody(…, vec4 dd, vec4 ex) {
+    vec2 p4 = dd.xy; vec4 gn = vec4(dd.w, ex.z, ex.w, dd.z);      // el resto de cada función sigue leyendo gn.x/.y/.z/.w como antes
     círculo de descarte: centro (s0.zw + s1.xy) * 0.5 → s1.xy (p2, mitad del cuerpo); R = pr.x * 0.8 + … → pr.x * 0.6 + pr.z + 9.0
     shape(q, s0, s1, pr, gn, …) → shape(q, s0, s1, p4, pr, gn, …)   (2 llamadas)
```

### `Widget.qml` / `Estanque.qml`
Nada: no hay propiedades nuevas (`f0d`…`f5e` ya existen) y `import "koi.js"` arrastra `giro.js` (probado en la tablet: el widget de
prueba usa los `Widget.qml` y `Estanque.qml` de `30518a35` sin cambios). Solo hay que **desplegar `giro.js`** junto a `koi.js`.

### Lo demás
- `test.js` y `medir/simular.js`: cargan `giro.js` antes que `koi.js` y quitan también la línea `.import` (node no la entiende).
- `reloj.js` (`cuantiza`, solo lo usa `simular.js`): `fNd` = punto + ángulo + código; `fNe` = apagado, ojo, semilla, tumbado.
- `medir/instalar-koi.sh`: `giro.js` en la lista `F`.
- `CICLO.md` cita `curva, fase` como campos de movimiento: ahora mandan `f.cu.*` (texto no tocado).

## 5. Cómo probarlo

- PC: `node test-giro.js` (cadena, timón, ondulación, orilla y medida antes/después de la media vuelta) y `node test.js` (los de
  siempre: márgenes, comida, cortejo de ~12 px, 90 días en vivo sin un punto fuera; comprobado además con 10 semillas).
- PC, para iterar mirando (no es la prueba que vale): `giro/render/render.sh DIR_WIDGET ESCENA DIR_SALIDA` pinta con el shader de
  verdad (Xvfb + llvmpipe) las escenas de `render/escenas.js` (recto, suave, vuelta, cerrado, comer, libre, demo) y
  `render/comparar.py` monta tiras y GIF de dos series.
- **Tablet** (turno `pantalla`): `giro/grabar/probar-en-tablet.sh poner` monta el widget de prueba `uke.koi-giro` debajo del koi real
  (página 2, hueco x2 y3 4x2, con una copia del estado de `w7`), `grabar/grabar.py` (se copia a `/root/`) graba la casilla con
  `wf-recorder` mientras da toques con `mt-inject.py` (comprueba antes de cada toque que no hay app delante), `grabar/video.py` convierte
  el vídeo a resolución de arte y saca tiras y GIF a velocidad real, y `probar-en-tablet.sh quitar` deja `home.json` como estaba.
- Qué mirar con el dedo: tocar a un lado y detrás de un pez (giro cerrado: se pliega y la cola le sigue), dejarlo en calma un minuto
  (coletazos y planeo; medias vueltas anchas), tocar junto a la orilla (los granos caen alcanzables), noche (6 fps: más lento, igual de suave).

## 6. Pendiente / dudas

- Medir consumo en la tablet con el parche (el subagente de consumo): se espera igual (mismas uniformes por fotograma).
- Los alevines (4 px) no se han tocado: siguen girando a ±3 rad/s; a ese tamaño no se nota el cuerpo.
- En la primera toma de la tablet el kohaku pequeño se plegaba casi en U al ir a por un grano (`bmax` 2,4): se bajó a 2,1 antes de la
  toma que queda en las capturas.
- La otra sesión cambió `koi.js` (`offTz` memorizado) sin commit mientras tanto: el parche encaja igual (`git apply --check` en verde a las 14:25).
- Gusto del dueño: si quiere las medias vueltas en calma más cerradas o más rápidas, es `GIRO.calma` (`bmax` ↑ = más plegado y más
  cerrado; `rmin` ↓ = latigazo de cabeza más brusco); la amplitud de la cola es `AMP` en `giro.js`.
