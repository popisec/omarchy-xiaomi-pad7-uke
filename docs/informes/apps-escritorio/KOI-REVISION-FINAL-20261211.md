# uke.koi — revisión final contra el diseño (F7b, 10-dic-2026, 07:28–08:01, sesión koi-f7b)

Fase F7 (2.ª parte) de `docs/planes/PLAN-KOI-NOCHE-20261210.md`. Se compara lo construido con `docs/planes/DISENO-KOI-20261206.md` §1–§9,
`docs/planes/koi-ab/ELECCION-FINAL.md`, `docs/planes/koi-ab/final/NOTAS.md` y las decisiones D1–D5 del dueño.

## 0. Lo primero: la tablet estuvo suspendida toda la sesión

- **La tablet no respondió** ni por Tailscale (`tailscale status`: `uke … offline, last seen` 07:30) ni por RNDIS (sin interfaz USB en el PC) desde las 07:29 hasta el cierre.
  Sondeo cada 20 s durante toda la sesión, sin respuesta. Según el plan («la tablet no responde → paro todo lo de tablet; no se reinicia»), **en F7b no se hizo nada en la tablet**:
  ni turno, ni capturas, ni toques, ni medidas, ni despliegue.
- **Causa probable [HIPÓTESIS, no comprobable sin la tablet]:** la «cafeína» de la barra (inhibidor `serpbar-cafeina`, activa desde ≥ 4-nov por decisión del dueño, `docs/proyecto/ESTADO-VIVO.md`)
  se perdió con el `omarchy-restart-shell` de F7a (07:15; lo anota su informe: «desapareció con el reinicio de la shell»). Sin ella, hypridle apagó la pantalla a los 180 s
  (07:22, lo que bloqueó el `grim` de F7a) y después suspendió la tablet (~07:30). **Decisión del dueño (10-dic 10:25): no se reactiva; la tablet se suspende sola cuando no la usa (NOTAS).**
- Consecuencias: (1) garza 60 s, nenúfar y besos **siguen sin grabarse en la tablet** (hay render de PC a la resolución real, §4); (2) **no hay consumo nuevo**: la tabla de §6
  es la de F7a (ABAB ×3 de las 06:45–07:13, mismo código que el instalado) más las últimas medidas disponibles de las filas que F7a no midió; (3) los arreglos pequeños de §5
  están en git, con tests, **pero no instalados en la tablet** (lo instalado sigue siendo el commit `c5bd7a15`).
- Estado de cierre que deja esta sesión en la tablet: **nada tocado**. Lo último conocido es el cierre de F7a (07:26): turno `pantalla` soltado, sin inhibidores, audio 0,40 sin
  silenciar, `find /home/omarchy -user root` = 0, m_sessions 11 445, `w7` = `user:uke.koi` con `config` = `{estado}`.

## 1. Resultado en una tabla

234 reglas del diseño revisadas (93 de §1–§7 + peces/variedades/agua; 141 de §8–§9 + criaturas/clima/reacciones + D1–D5 + presupuesto):

| | Hecho | Distinto | Falta | No disponible |
|---|---|---|---|---|
| §1–§7, peces, variedades, agua, D2, D5 | 72 | 17 | 4 | — |
| §8–§9, criaturas, clima, reacciones, secretos, álbum, D1, D3, D4, presupuesto | 122 | 17 | 1 | 1 (lápiz) |
| **Total** | **194** | **34** | **5** | **1** |

(Antes de los arreglos de §5: 190 / 35 / 8 / 1. «Hecho» incluye las piezas que siguen la versión B/C/C2 elegida aunque difieran del texto A del diseño.)

**Lo más importante que falta o no cumple:**
1. **Consumo de noche 8,90 % > 7,5 %** (F7a). Con `fpsNoche: 5` baja a 7,53 (7,37 sin las filas con toques fantasma). Decisión del dueño (hoy 6 por su «~6 de noche»).
2. **GPU de quickshell en calma 8,7 % frente al 6,2 % anterior a F4**: sin resolver (la medida salta entre instancias; hace falta un ABAB largo o contadores de GPU).
3. **Estados largos que usan el shader completo** (contra la regla del presupuesto): farolillos en sus 4 fechas (anotado en F7a) y **renacuajos las 3 primeras semanas de
   primavera** (no estaba anotado: `criaturas.js:pesado()` pide el completo mientras `cr.nr > 0`; la cabecera de `pond.frag` decía lo contrario y se ha corregido).
4. Del hundimiento C faltan detalles finos: la **última burbuja** (10,8→12,2 s) que revienta en la onda final, las burbujas que crecen, los **destellos del loto al brotar**
   y el sol en el lomo / aleta dorsal / agalla del pez tumbado. La secuencia principal sí está (§4, `f7/pc/hundimiento-hoja-pc.png`).
5. **Algas que se mecen 1 px**: los sprites son estáticos. **Pectorales que se abren al frenar**: no hay código.
6. **Piedras del fondo B**: 4 + 2 y un tono más oscuras (casi no se ven); la maqueta tiene ~9 con canto de luz. Fue un «ajuste pedido» en G3: decide el dueño.
7. **Libélula cada 45 s** (el diseño dice cada ~10 min): viene del arreglo del 6-dic a la queja «se mueve lentísimo»; hoy es mucho más presente que en el diseño. Una línea (`pondu.js:22`).
8. Sin ninguna evidencia en la tablet (solo PC o código): **hundimiento**, variedades **asagi, bekko y karasu**, fases de luna distintas de la nueva, libélula como pieza,
   vuelta de los peces tras la garza, nenúfar sin rana, besos a escala real, segunda fila del camino.

## 2. Tabla de §1–§7, peces, variedades y agua

Método: dos auditorías de solo lectura (subagentes) fila a fila contra el código, y comprobación mía de las filas marcadas ✔ (lectura del código o render). Las líneas son las del
commit `c5bd7a15` (antes de los arreglos de §5, que desplazan unas pocas líneas en `criaturas.js` y `koi.js`).
Abreviaturas: `W/` = `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/`; `pf` = `W/pond.frag`, `kj` = `W/koi.js`, `pu` = `W/pondu.js`, `gj` = `W/giro.js`, `rj` = `W/reloj.js`,
`cj` = `W/criaturas.js`, `cl` = `W/clima.js`, `re` = `W/reacciones.js`, `al` = `W/album.js`, `Wq` = `W/Widget.qml`, `at` = `W/atlas.py`; maquetas `mA` = `W/diseno/maqueta.py`,
`mB` = `W/diseno/maqueta_b.py`, `c/` = `W/diseno/c/`, `fin` = `W/diseno/final.py`; `C/` = `archivo/capturas/koi-20261206/`; `M/` = `docs/planes/koi-ab/`;
`P/` = `capas/3-escritorio/shell/omamobile-tablet/paquete/`.

| § | Regla del diseño | Veredicto | Evidencia | Nota |
|---|---|---|---|---|
| §1 | Lienzo `floor(ancho/5) × floor(alto/5)`, escalado sin suavizar | HECHO | `Wq:53-55`; `W/Estanque.qml:28-31` | |
| §1 | Casilla 4x2 = 212×80 | DISTINTO | `KOI-F4-REACCIONES-20261210.md:36` | En la tablet la casilla da **210×74**; las posiciones van por fracción del lienzo |
| §1 | Los peces no escalan con la casilla | HECHO | `kj:9-14`, `kj:254-257` | |
| §1 | Cenital, luz arriba-izquierda, sin contornos, un tono de sombra | HECHO | `pf:673-675` | |
| §1 | Sin transparencias; Bayer 4×4 fijo en pantalla | HECHO | `pf:104-114`; `pf:2351` | Las sombras de contacto del loto son mezclas fijas, como en C |
| §1 | Nada hierve; agua a 4 pasos/s | HECHO | `pf:2220`, `pf:2249`; `Wq:268`; `rj:56` | |
| §1 | Orden de pintado | DISTINTO | `pf:2251-2337` ✔ | Los huevos van antes que las sombras de pez (es el orden de `fin:19`); el resto coincide |
| §1 | Los hundidos se pintan primero | HECHO | `kj:748`; `pu:110` | |
| §2 | Paletas día/tarde/noche (15 colores) | HECHO | `pf:2224-2231` | `C/g3/tablet-demo-dia|tarde|noche.png` |
| §2 / C | Rampa de 8 tonos | HECHO | `pf:2223-2230` = `c/agua.py:71-75` | |
| §2 / C | Campo de profundidad + vetas | HECHO | `pf:170-178`, `pf:276` | Sustituye «3 senos + Bayer» de A |
| §2 / C | Cáusticas cortas, solo en zonas de luz | HECHO | `pf:180-197`, `pf:279-283` | |
| §2 / C | Focos (sol de tarde, claro de luna) | HECHO | `pf:200-207`, `pf:263-269` | |
| §2 / B | ~9 grupos de piedras del fondo, con canto de luz | DISTINTO | `pf:295-305`; `mB:68-86` | 4 + 2 menores, un escalón más oscuras, sin canto. «Ajuste pedido» (G3). `f7/lado-a-lado/01-escena-dia.png` ✔ |
| §2 | Horas: amanecer 7–8, tarde 18–20, noche 21–6 | DISTINTO | `kj:725-736` ✔ | Amanecer 6,5–8; noche 21–6,5. Sin razón escrita |
| §2 / C | Reflejo de luna C (disco 11 px, estela, luz) | HECHO | `pf:1369-1503` | `f7/pc/luna-fases-210x74-pc.png` ✔ (PC) |
| §2 | Luna: se mece 1 px; posición (70,52) | DISTINTO | `pf:1417`; `kj:250` | Vaivén en x (shader) y otro en y (JS); x = 69 a 212 px |
| §2 | Lluvia: anillos radio 2→4, máx. 6 | DISTINTO | `pf:1319-1337` | Rehecha en F7a por diseño del dueño (gotas 1→3 px por celdas, sin tope) |
| §3.1 / B | Huevos (racimo sobre gelatina) | HECHO | `pf:726-749` = `mB:310-320` | |
| §3.1 | Puesta de 3–6 huevos junto a un nenúfar | DISTINTO | `kj:381`; `kj:39`, `kj:387` | 1–3 huevos (tope de población 6); nido 16–20 px a la izquierda del grande (G3) |
| §3.1 / B | Alevín 4 / 0,7 / 1 | HECHO | `kj:10`; `pf:700-724` | |
| §3.1 / B | Joven 11 / 2,0 / 4; 1 mancha; sin ojos | HECHO | `kj:11`; `pu:116`; `pf:623` | |
| §3.1 / B | Adulto 22 / 3,8 / 7; 3 manchas, ojos, pectorales, lomo | HECHO | `kj:12`; `pf:419-430`, `pf:673`, `pf:691` | |
| §3.1 / B | Viejo 25 / 4,1 (B 4,6) / 7 | HECHO | `kj:13`; `pu:117` | |
| §3.1 / B | Viejo: colores hacia gris | HECHO | `pf:682`, `pf:90` | `f7/pc/variedades-8-y-viejos-210x74-pc.png` ✔ (PC) |
| §3.1 / B | Viejo: cola caída y gastada | HECHO | `pf:407`, `pf:412` | |
| §3.1 | Viejo: mitad de ondulación | DISTINTO | `kj:269` (0,6) | Sin razón escrita |
| §3.1 / B | Viejo: dos barbillas | HECHO | `pf:576-585` | ✔ en el render de PC |
| §3.1 / B | Silueta torpedo B | HECHO | `pf:351-356` ≡ `mB:90-96` | |
| §3.1 | Espina: arco + `sin(fase − u·4,2)` | DISTINTO | `gj:20`, `gj:183-192` | Cadena que sigue el camino de la cabeza («giro nuevo», a propósito) |
| §3.1 / B | Cola de dos lóbulos, maciza | HECHO | `pf:401-415`, `pf:615-618` | |
| §3.1 / B | Pectorales a u≈0,27 | HECHO | `pf:419-430`, `pf:604-614` | |
| §3.1 | Pectorales «se abren al frenar» | **FALTA** | no encontrado (`frena`, `pector`, `aleta`) | No hay hueco libre en las uniformes del pez |
| §3.1 / B | Volumen (lomo, borde, luz) | HECHO | `pf:673-675` | |
| §3.1 | Ojos 1 px `#14141c` | HECHO | `pf:91`, `pf:691-695` | |
| §3.1 / A | Sombra del pez tramada (+2,+3) | HECHO | `pf:545-559` | |
| §3.2 | Colores base de las variedades | HECHO | `pf:122-130` | |
| §3.2 / B | Kohaku, sanke, showa, ogon, tancho, karasu | HECHO | `pf:633-667`, `pf:599-606` | ✔ render de PC de las 8 frente a `M/final/variedades.png`; tancho en tablet: `C/f5/album-raro-tancho.png` |
| §3.2 / C | Asagi C | DISTINTO | `pf:517-543`, `pf:668` | Falta la chispa de escama que recorre el lomo; la red puede parpadear 1 px (G3) |
| §3.2 / C | Bekko C | DISTINTO | `pf:460-515`, `pf:669` | Sin las pecas del viejo (G3) |
| §3.2 | Genes → aspecto | DISTINTO | `kj:110-123`; `pu:114,122` | El shader recibe variedad + semilla: un pez de genes mezclados se pinta como la variedad común más parecida (CICLO.md) |
| §3.2 | Manchas en (u,v) que se doblan con el pez | HECHO | `pf:441-458` | |
| §3.2 | Iniciales: kohaku y ogon | HECHO | `kj:179-180` ✔ | |
| §3.2 | Crías: gen al azar, 10 % de mutación | HECHO | `kj:127-128` | |
| §3.2 | Karasu y tancho solo por mutación | HECHO | `kj:116-118`; `W/test.js:186-196` | El hijo de un raro sí puede heredarlo |
| §3.3 | Adulto: cola ~1 ciclo/s | HECHO | `gj:154` | ≈ 0,77 Hz, con planeos |
| §3.3 | Joven más rápido; alevines en banco tras un adulto | HECHO | `kj:11`; `kj:669-678` | |
| §3.3 | Viejo lento, para 3–6 s bajo el nenúfar | HECHO | `kj:13`, `kj:300-301` ✔ | |
| §3.3 | Noche: casi quietos; colores 45 % al azul | HECHO | `kj:605,631,635`; `pf:683` | |
| §3.3 | Cabeza cuantizada a ½ px | HECHO | `kj:739`, `kj:752` | |
| §4 | Puesta: círculo de 12 px, 8 s | HECHO | `kj:26`, `kj:407-417` | El test de 90 días mide 10,4 px de radio medio ✔ |
| §4 | Eclosión al día siguiente con destello | HECHO | `kj:419-426`; `pf:1305-1312` | |
| §4 / C | Hundimiento de ~15 s | HECHO | `kj:494-527` | ✔ `f7/pc/hundimiento-hoja-pc.png` (PC). **Sin captura de la tablet** |
| §4 / C | Quieto → tumbado → encoge, se apaga, la sombra se acerca | HECHO | `kj:511-515`; `pf:551,572,625-631,684-688` | ✔ en el render |
| §4 / C | Burbujas a 2,2 / 5,4 / 6,8 / 8,2 s que crecen | DISTINTO | `pf:1299-1303` ✔ | Tiempos iguales; la burbuja es 1 px fijo |
| §4 / C | Última burbuja 10,8→12,2 s que revienta en la onda | **FALTA** | `pf:1299` ✔ (solo 4) | Arreglo de 2 líneas de shader, no aplicado (§5.2) |
| §4 / C | Anillo de superficie a los 5 s | DISTINTO | `pf:1298` | Tiempo y radio coinciden; forma = anillo tramado de A |
| §4 / C | Onda final doble | HECHO | `kj:522-523`; `pf:1287-1291` | |
| §4 / C | Loto de recuerdo: capullo → abierto | HECHO | `kj:506`; `pf:1237` | ✔ en el render |
| §4 / C | Tres destellos al abrirse; brasa nocturna | **FALTA** | `pf:1233-1247` | La brasa es opcional según `loto.json` |
| §4 / C | Sol en el lomo, dorsal y agalla del pez tumbado | **FALTA** | no encontrado | G3 lo declara |
| §4 / C | Visita del koi más cercano de 13 a 17 s | DISTINTO | `kj:516-520` | Sale a los 10 s |
| §5 / A | Nenúfar (colores, muesca, venas, sombra, se mece) | HECHO | `pf:1183-1199`; `kj:245-246` | |
| §5 / C | Loto C (5 estados, destello de rocío) | HECHO | `pf:1204-1220`; `pu:78-84` | |
| §5 / A | Pienso, onda de toque, burbujas | HECHO | `pf:752-757`, `pf:1279-1294`; `kj:556-558` | |
| §6 | Nenúfares en (158,24) y (22,16) | DISTINTO | `kj:245-246` ✔ | (157,24) a 212×80; (156,22) y (21,14) en la tablet |
| §6 | Huevos junto al grande; viejo bajo el grande; margen de 6 px | HECHO | `kj:747`; `kj:300-301`; `kj:40` | |
| NOTAS 5 | Tercer nenúfar para la rana | HECHO | `pu:70`; `pf:2295` | |
| §7 | Recuerdos, nombres, paletas fijas | HECHO | D2, D5; `pf:2223-2231` | |
| Integr. | Rampa de 8 tonos para huevos, nube, hielo | HECHO | `pf:734`, `pf:764-785` | |
| Integr. | fps por defecto (propuesta 6 / 12 / 4) | DISTINTO | `Wq:58-60`; `rj:42-56` | 8 / 12 / 6 por decisión del dueño (README corregido) |
| NOTAS 6 | Pez pintado antes que la hoja | HECHO | `pf:2272-2297` | |
| D2 | Loto de recuerdo 30 días, se marchita en los 3 últimos, máx. 4 | HECHO | `kj:21,23,431-434`; `W/test-f2.js:14-31` ✔ | Render: `C/f2/pc/lotos-camino-pc.png` (PC) |
| D5 | Nombres automáticos sin repetir | HECHO | `kj:27-28`, `kj:141-151` | 28 nombres |

(Esta tabla agrupa algunas de las 93 reglas contadas en §1 —p. ej. las seis variedades B o los tres objetos A— para caber; ninguna agrupación mezcla veredictos distintos.)

## 3. Tabla de §8–§9, criaturas, clima, reacciones, secretos, álbum y decisiones

| § | Regla | Veredicto | Evidencia | Nota |
|---|---|---|---|---|
| §8 | Como mucho un evento de criatura a la vez | DISTINTO | `cj:285-289`; `pu:104` | **F7b:** rana y garza ya no coinciden (§5). La libélula va por reloj propio y puede coincidir |
| §8 | Ninguno sube los fps del estanque | DISTINTO | `cj:307-311`; `Wq:286-289` | 12 fps en eventos cortos: lo permite el presupuesto del plan |
| §8.1 | Estación por fecha, transición de 7 días | HECHO | `cl:16-37` | |
| §8.1 | Primavera: pétalos, loto abierto, renacuajos 3 semanas | HECHO (B) | `cl:146,155`; `pf:849-871`; `cj:52-59` | `f7/lado-a-lado/12-primavera.png` |
| §8.1 | Verano: 3.er y 4.º nenúfar, dos lotos | HECHO | `kj:247-249`; `pu:86-87` | `f7/lado-a-lado/10-verano.png` |
| §8.1 | Verano: más libélula y rana | DISTINTO | `cj:109`; `pu:105-108` | Rana ×1,5 en verano; la libélula depende de la temperatura (2.ª con ≥ 20 °C) |
| §8.1 | Otoño: 8–10 hojas con sombra; lotos cerrados | HECHO (B) | `pf:795-846`; `cl:146,155` | `f7/lado-a-lado/11-otono.png` |
| §8.1 | Invierno: agua 22 % a `#8fb2c4`; peces al 40 % | DISTINTO | `cl:43-44`; `kj:79,535` | Por temperatura (20 %; 30 % / 60 %), no por calendario: lo manda §9 |
| §8.1 | Hielo en orillas; copos de 1 px | HECHO (C + §9) | `pf:914-1045`, `pf:1087-1112` | Solo con ≤ 2 °C / si nieva. `f7/lado-a-lado/09-helada.png` ✔ |
| §8.1 | Sin puestas en invierno | HECHO | `kj:73-76,372` ✔ | |
| §8.2 | Libélula B: sprite, de día, 3–4 tramos, se posa 20 s, sombra en vuelo | HECHO (B) | `at:40`; `pu:33-44,101-102`; `pf:1270-1277` | 11×7 de B |
| §8.2 | Libélula cada ~10 min | DISTINTO | `pu:22` (`LIB_CICLO = 45`) ✔ | Cada 45 s, visible ~66 % (arreglo del 6-dic a «se mueve lentísimo») |
| §8.2 | Rana C: sprite, nenúfar propio, croa cada 6–10 s, salta a 1–3 min, ×3 con lluvia | HECHO (C) | `at:30-37`; `cj:24,109-138`; `pf:1257-1269,1660-1679` | `C/t2/rana-salta.gif`, `f7/lado-a-lado/05-rana.png` |
| §8.2 | Renacuajos B | HECHO (B) | `pf:1682-1706` | `C/t2/renacuajos.gif`. Solo en el shader completo (ver presupuesto) |
| §8.2 | Garza: solo su sombra, tramada densa | HECHO (B) | `pf:1709-1737` | ✔ `f7/lado-a-lado/04-garza.png`: se reconoce como la B, más densa (F1) |
| §8.2 | Cruza despacio un lateral | DISTINTO | `cj:154,189-192` | Cruza todo el ancho por y = 0,36·H o 0,62·H en 26 s (la maqueta B también la pone en el centro) |
| §8.2 | Una vez al mes como mucho | HECHO | `cj:26,182-186`; `kj:794,818` | |
| §8.2 | Los peces se van bajo los nenúfares y vuelven | HECHO | `cj:156-171` | ✔ PC a 210×74: `f7/pc/garza-62s-210x74-pc.gif` (§4). **La vuelta sigue sin grabarse en la tablet** |
| §8.2 | Algas B bajo los peces | HECHO (B) | `pf:332-346`; `at:45-60` | 4 matas; 10 % hacia el agua (B) |
| §8.2 | Algas se mecen 1 px | **FALTA** | `pf:332-346` ✔ (sin `time`) | Sprites estáticos (§5.2) |
| §8.2 | Camino: una piedra B por generación, segunda fila | HECHO (B) | `kj:850`; `pu:96`; `pf:309-331`; `W/test-f2.js:68-74` | `C/f5/album-raro-tancho.png` (10 piedras) |
| §8.3 | Gota de aviso: píxel + anillos 2 y 4, tercio superior | HECHO | `pf:1509-1521`; `re:35-62`; `Wq:150-167` | `C/f4/gota-aviso.gif` |
| §8.3 | Cargando: 14 % cálido + 2–3 luciérnagas B; se van al desenchufar | HECHO (B) | `re:13,71-72,126-144`; `pf:1525-1547,2237-2244` | `C/f4/cargando-noche.gif` |
| §8.3 | Música: cabeceo 1 px, anillo cada ~2 s, cola +30 %, calma con pausa | HECHO | `re:14,73,150-158`; `kj:752`; `Wq:91-93` | `C/f4/musica.gif` |
| §8.3 | Cumpleaños con fecha en ajustes | DISTINTO | `re:11,28` | Fechas fijas en el código (D4) |
| §8.3 | Farolillos C2 con luz | HECHO (C2) | `pf:1564-1654` | ✔ `f7/lado-a-lado/06-farolillos.png`; con viento: `C/f7/farolillos-deriva.gif` |
| §8.3 | Fuegos C en Nochevieja 00:00–00:10 | HECHO (C) | `re:15,29,108-119`; `pf:2057-2177` | ✔ `f7/lado-a-lado/07-fuegos.png` |
| §8.3 | Luna real por fase; con luna nueva, estrellas | HECHO (C) | `pu:59-63`; `pf:1403-1468` | ✔ PC `f7/pc/luna-fases-210x74-pc.png`; tablet (luna nueva del 9-dic): `f7/lado-a-lado/02-escena-noche-luna-nueva.png` |
| §8.3 | Estrella fugaz 10–14 ago, cada pocos minutos | HECHO (C) | `cj:29,61,229`; `pf:1978-2052` | `C/t2/estrella-fugaz.gif` (forzada) |
| §8.3 | Lápiz cerca | **NO DISPONIBLE** | `KOI-F4-REACCIONES-20261210.md:15,76` | La shell no da la proximidad del lápiz a QML |
| §8.4 | Pez fantasma C: 3 toques en la luna, 10 s, purpurina, se disuelve | HECHO (C) | `cj:28,376-386`; `pf:1814-1934` | `C/t2/pez-fantasma.gif` |
| §8.4 | Piedrecita: 5 toques en una orilla, ondas 6, 4, 3, 2 | HECHO | `cj:30,346,397-400`; `pf:1795-1800` | `C/t2/piedrecita.gif`; la piedra es 2×2 con sombra (en A, 1 px) |
| §8.4 | Tocar un nenúfar: se hunde 1 px, pierde la sombra, anillo; con rana, salta | HECHO | `cj:84-89,372,432-435`; `pf:2288-2290` | ✔ PC `f7/pc/nenufar-hundido-zoom-pc.png` (§4). Tablet solo con rana: `C/t2/nenufar-rana.gif` |
| §8.4 | Lo mismo en los nenúfares de verano | HECHO (F7b) | `cj:hojas/sobreNenufar`; `W/test-f2.js` | Antes echaban pienso y abrían el álbum. Ahora sueltan su anillo (sin hundirse 1 px: el shader no lo tiene). **Sin desplegar** |
| §8.5 | Álbum en los ajustes, una fila por koi | DISTINTO | `Wq:321-359`; `al:26-31,89-103`; `kj:21,843-848` | Dentro del estanque (D3), una ficha cada vez; vivos + los últimos 16 muertos |
| §8.5 | Dibujo adulto, nombre, fechas, variedad; raros con marco dorado | HECHO | `al:92,121-139`; `pf:2209-2215` | ✔ `f7/lado-a-lado/14-album-tancho.png` |
| §9 | Datos del widget del tiempo, sin peticiones propias; sin dato 15 °C | HECHO | `P/plugins/omamobile.home/WidgetHost.qml:54-73`; `cl:168-170` | |
| §9 | Cambios graduales (media de la última hora) | DISTINTO | `Wq:232`; `cl:160-163` | Suavizado exponencial de 30 min |
| §9 | ≤ 2 °C: 34 % a `#a9c4d4`, sin cáusticas, hielo, escarcha en nenúfares | HECHO (C) | `cl:42`; `pf:995-1083` | `C/f2/helada-0.png` |
| §9 | ≤ 2 °C: peces casi quietos en el centro, 30 % | HECHO (F7b) | `kj:79`; `kj:nuevoObjetivo`; `W/test-f2.js` | El 30 % ya estaba; **F7b:** los objetivos caen en la caja central (el viejo sigue bajo su nenúfar). **Sin desplegar** |
| §9 | 3–9 °C: 20 % a `#8fb2c4`, lentos, niebla por la mañana, jirones ralos | HECHO (C) | `cl:43-44,135-137`; `pf:1121-1176` | `f7/lado-a-lado/08-niebla.png`; noche `C/f7/niebla-noche-B.png` |
| §9 | 10–19 °C: paleta base | HECHO | `cl:45-46` | |
| §9 | 20–27 °C: 16 % a turquesa, activos 120 %, más libélulas, más rana | HECHO | `cl:47-48`; `kj:79`; `pu:105-108`; `cj:109` | `C/f2/calido-24-otono.png` |
| §9 | 20–27 °C: más saltos a la superficie | HECHO (F7b) | `cj:pasoCalor` (`CALOR.tibio`); `W/test-f2.js` | El mismo «beso» (burbuja + anillo de calma), cada 30–66 s. **Sin desplegar** |
| §9 | ≥ 28 °C: 26 % a `#5aa37a`, sombra a mediodía, besos, orilla seca, loto cerrado | HECHO | `cl:49,126,146,153`; `cj:241-274`; `pf:900-912`; `pu:83` | `f7/lado-a-lado/13-calor.png`; besos: `C/f2/calor-31-besos.gif` y ✔ PC a escala real `f7/pc/besos-zoom-pc.png` (§4) |
| §9 | Hielo solo con ≤ 2 °C; copos solo si nieva | HECHO | `cl:64,89,131,146` | |
| §9 | Escarcha fina la mañana más fría de cada invierno | DISTINTO | `cl:133`; `pf:1047-1067` | Toda mañana de invierno con ≤ 4 °C (si no baja de 4, nunca); sin agujas ni helecho. `f7/lado-a-lado/20-escarcha-fina.png` |
| §9 | Nubes: menos cáusticas, sombras que cruzan | HECHO (B) | `pf:264,267,874-897` | `f7/lado-a-lado/15-nubes.png` |
| §9 | Viento: hojas y pétalos derivan en la dirección real | HECHO | `cl:113-118`; `pu:127-134` | |
| §9 | Viento: el pienso también | HECHO (F7b) | `kj:step` (granos); `Wq` (`st.viento`); `W/test-f2.js` | La mitad que las hojas, tope 2 px/s, sin salirse del margen. **Sin desplegar** |
| §9 | Crestas con > 40 km/h | HECHO | `cl:126-128`; `pf:1342-1366` | `C/f7/crestas-no.gif` |
| §9 | Tormenta: relámpago | HECHO | `pu:89-93`; `pf:2245-2247` | `C/f2/tormenta-relampago.gif` |
| §9 | Lluvia: más anillos cuanto más llueve | HECHO | `cl:85-90`; `pf:1319-1338` | `C/f7/lluvia-dia.gif` |
| Elección | Hielo y copos C completos | DISTINTO | `pf:914-1119` | Faltan copos que se funden con anillo, agujas y helecho de la escarcha, nieve sobre el camino (T1) |
| Elección | Piedrecita A | DISTINTO | `pf:1801-1809` | Radios iguales; piedra 2×2 con sombra y botes |
| Luz | Solo las fuentes grandes iluminan | DISTINTO | `pf:1990-2006` | La fugaz sube un tono el agua cercana (sigue su ficha C, choca con la nota de ELECCION); luna y farolillos en pasadas sucesivas, no sumadas |
| D1 | `omamobile-weather` con CIUDAD-EJEMPLO y viento | HECHO | `P/bin/omamobile-weather:191-199,383-398`; `KOI-F3-TIEMPO-20261210.md` | CIUDAD-EJEMPLO es configuración de la tablet (una instalación limpia no lo trae). `C/f3/real-vigo-8c.png` |
| D3 | Pulsación larga → álbum; toque para volver | HECHO | `Wq:343-366`; `al:77-85` | `C/f5/album-abrir-pasar-cerrar.gif`. Sin probar con dedo real |
| D4 | `FECHAS_FAROLILLOS` (16-oct, 31-dic, 22-abr, 23-ene), todo el día; fuegos 00:00–00:10 | HECHO | `re:11,27-29`; `Wq:241` | Probado solo con fecha forzada |
| Presup. | Cargando, música, lluvia, niebla y calor en el shader de calma | HECHO | `pf:2237-2244,2285-2287,2312-2315,2337`; `cj:248` | |
| Presup. | Farolillos (todo el día) en el shader completo | DISTINTO | `pf:2338-2343`; `re:124` | Anotado en F7a; 4 días al año; volver a la calma = quitar un `#ifdef` y `|| !!R.far` |
| Presup. | Renacuajos (21 días) en el shader completo | DISTINTO | `cj:304` (`cr.nr > 0`) ✔; `pf:61-62,2260-2262` ✔ | **No estaba anotado.** Del 21-mar al 10-abr el widget usa siempre el completo (≈ +0,4 pt según la fila de farolillos de F7a) |

(Agrupada como la anterior: 141 reglas en 57 filas.)

## 4. Garza, nenúfar y besos (lo que F7a no pudo grabar)

Tampoco se pudieron grabar en la tablet (§0). Para no dejarlo sin nada, se renderizaron **en el PC con el shader real y los ficheros del widget, a 210×74** (el lienzo real de la
casilla; las capturas de PC anteriores eran a 420×148). Herramienta nueva: `W/f7/render-rev.sh` (+ `f7/escenas-rev.js`). **No sustituyen a la tablet** (allí falta ver el tramado
a 10 px físicos por píxel de arte y el coste):

| Pieza | Qué se ve (PC, 210×74) | Fichero (`C/f7/pc/`) |
|---|---|---|
| Garza, 62 s | La sombra entra a los ~5 s y cruza en 26 s; a los 12 s los dos peces ya están bajo un nenúfar; quedan libres a los ~35 s (32 s después de empezar) y a los 38–45 s nadan otra vez por todo el estanque | `garza-62s-210x74-pc.gif`, `garza-62s-hoja-pc.png`, `garza-sombra-zoom-pc.png` |
| Tocar un nenúfar | Durante 0,4 s la hoja baja 1 px y pierde la sombra; el anillo sale de su centro; a los 0,42 s vuelve la sombra | `nenufar-hundido-210x74-pc.gif`, `nenufar-hundido-zoom-pc.png` |
| Besos con calor | Anillo de ~3→5 px en el morro durante 1,2 s y una burbuja; se ve, pero es discreto: **el pez atraviesa su propio anillo** (las ondas se pintan por encima de los peces) | `besos-210x74-pc.gif`, `besos-zoom-pc.png`, `besos-1050x370-pc.png` |
| Hundimiento C (nunca grabado) | Quieto → pálido y tumbado (6 s) → anillo (8 s) → se deshace (10 s) → onda final y brote (14,5–16 s) → loto abierto (18,5 s) | `hundimiento-19s-210x74-pc.gif`, `hundimiento-hoja-pc.png` |
| Las 8 variedades y 4 viejos (asagi, bekko y karasu nunca vistos en la tablet) | Coinciden con `M/final/variedades.png`; viejos con barbillas y color apagado | `variedades-8-y-viejos-210x74-pc.png` |
| Fases de luna (0, 0,25, 0,5, 0,75) | Luna nueva = estrellas; cuartos y llena con su luz | `luna-fases-210x74-pc.png` |

Comparaciones tablet ↔ maqueta (capturas de la tablet de las fases anteriores, montadas al lado de su maqueta): `C/f7/lado-a-lado/01…20-*.png`. Vistas a ojo: escena de día,
noche (luna nueva), garza, farolillos, fuegos, helada y álbum. Diferencias que se ven: las **piedras del fondo** (en la maqueta se ven, en la tablet apenas) y que en la tablet los
fuegos salen de uno en uno (escalonados) sin el tinte morado general de la maqueta.

## 5. Arreglos

### 5.1 Aplicados en F7b (solo JS; **en git, no instalados en la tablet**)

| Arreglo | Dónde | Test (`W/test-f2.js`, 63 → 73 comprobaciones) |
|---|---|---|
| Nenúfares de verano: tocarlos suelta su anillo y ya no echa pienso ni abre el álbum | `criaturas.js` (`hojas`, `sobreNenufar`, `hundirNenufar`, `cr.ver`) | «verano: los dos nenúfares de verano cuentan como hoja», «anillo, sin pienso», «fuera del verano ahí hay agua» |
| Rana y garza no coinciden (un evento de criatura a la vez) | `criaturas.js` (`pasoRana`, `pasoGarza`) | «con la rana sentada la garza no empieza», «con la garza encima la rana no sale» |
| 20–27 °C: saltos a la superficie (el beso, cada 30–66 s; no de noche) | `criaturas.js` (`pasoCalor`, `CALOR.tibio`) | «24 °C: saltos cada 30–66 s, sin sombra», «de noche no hay saltos»; el test antiguo «sin calor ni besos» pasa de 20 a 15 °C |
| El pienso deriva con el viento | `koi.js` (`step`), `Widget.qml` (`st.viento`) | «deriva a sotavento ~1,5 px/s», «con temporal se queda dentro del margen» |
| Helada: los peces se quedan en el centro | `koi.js` (`nuevoObjetivo`) | «helada: en el centro» (frente a 15 °C) |
| Documentación: cabecera de `pond.frag` (renacuajos solo en el completo) y fps reales en `README.md` | `pond.frag` (solo comentario), `README.md` | Los dos `.qsb` recompilados dan los mismos md5 que los de git (`d2c8d189…`, `d4efcdc2…`): no cambian |

Comprobación de que los tests nuevos miden algo: con cada arreglo desactivado en una copia, `test-f2.js` da 4 FALLOS. `node test.js` (con `test-clima`, `test-criaturas`, `test-f2` 73,
`test-f4` 1662, `test-f5` 179), `node test-giro.js` y `node medir/test-reloj.js`: en verde. Tamaño que tendría el widget instalado (suma de los ficheros de `medir/instalar-koi.sh`):
**925 449 B** (< 1 048 576).

**Para instalarlos** (turno `pantalla`, con la tablet despierta y la sesión de avisos sin turno): `W/medir/instalar-koi.sh` y `omarchy-restart-shell` con `W/medir/relanzar-shell.sh`.
Ojo: reiniciar la shell **quita la cafeína** (§0). Ninguno toca el shader, así que no deberían mover el consumo [HIPÓTESIS: no medido]; los saltos de 20–27 °C y la deriva del pienso
no se verán hasta que haga ≥ 20 °C o se eche pienso.

### 5.2 Preparados y **no** aplicados (tocan el shader: sin tablet no se puede medir la GPU de la calma, que ya está en discusión)

1. Última burbuja del hundimiento: en `pond.frag:1299` añadir `vec4 B4 = vec4(10.8, 0.0, 0.0, 1.4);` y su línea como las de `B0…B3`.
2. Burbuja del hundimiento que crece al subir (`c/hundimiento.py:281-293`): con `k > 0.58`, pintar también `cell − (1,0)` y `cell − (0,1)`.
3. Algas que se mecen 1 px: en `pond.frag:335-345`, desplazar 0/1 px la mitad alta de cada mata con `floor(0.5 + 0.5·sin(time·0.5 + k))`.
4. Destello del loto de recuerdo al abrirse: en `pond.frag:1245-1246`, un píxel blanco cuando `l.z` pasa de 0,85.
5. Renacuajos a la calma (sacar `cre` y `renacuajos()` del `#ifdef T2FULL`, quitar `cr.nr > 0 ||` de `pesado`): hay que medir, F7a vio que código apagado en la calma cuesta GPU.
6. Visita del koi a los 13 s (hoy 10 s): mover el bloque `koi.js:516-521` a la rama sin pez, con `h.t >= 13`.

### 5.3 Para el dueño (no son arreglos pequeños o son gusto)

Libélula cada 45 s o cada 10 min (`pondu.js:22`); piedras del fondo B más visibles; amanecer 6,5–8 o 7–8; ondulación del viejo 0,6 o 0,5; doble vaivén de la luna; garza por el
centro o por un lateral; escarcha fina «la mañana más fría» (hoy ≤ 4 °C); álbum con todos los koi (hoy 16 muertos); pectorales al frenar, chispa del asagi, pecas del bekko viejo,
dorsal y agalla del pez tumbado (no caben sin rediseñar las uniformes); pintar por genes en vez de por variedad; `manifest.json` aún describe «dos koi» (texto del selector de widgets).

## 6. Consumo final

**No medido en F7b** (§0). Última medida válida de cada situación; el código instalado es el mismo que midió F7a como «B».

| Situación | quickshell % (mediana) | GPU qs % | Hyprland % | Límite | ¿Cumple? | Origen |
|---|---|---|---|---|---|---|
| Día, calma | **11,63** (A 11,27 → +0,36); sin filas tocadas 11,08 (A 11,06) | 8,70 | 30,5 | A + 0,5 | Sí | F7a, ABAB ×3, 60 s, 06:45–07:13 **(\*)** |
| Noche (6 fps) | **8,90** (sin filas tocadas 8,81) | 6,15 | 24,4 | ≤ 7,5 | **No** | F7a **(\*)** |
| Noche a 5 fps (`fpsNoche: 5`) | 7,53 (sin filas tocadas 7,37) | 5,15 | 21,6 | ≤ 7,5 | Justo | F7a **(\*)** |
| Estado largo: cargando | 11,60 (+0,33) | 8,72 | 31,7 | A + 0,5 | Sí | F7a **(\*)** |
| Estado largo: lluvia | 11,92 (+0,65; +0,29 sobre la B calma) | 8,91 | 32,2 | A + 0,5 | Dudoso (ruido) | F7a **(\*)** |
| Estado largo: farolillos (shader completo, 4 días al año) | 12,03 (+0,76; +0,40 sobre la B calma) | 8,63 | 31,4 | A + 0,5 | **No** | F7a |
| Estado largo: música / niebla / calor / helada | 11,47 / 11,62 / 11,60 / 11,52 | — | — | A + 0,5 | Sí (en su ABAB) | F4 y F2 (ABAB ×3 de las 04:04–05:20, otra A) |
| Evento corto (shader completo, 12 fps) | **sin ABAB**: nunca se midió intercalado | — | — | 12 fps mientras dura | — | `KOI-T2-CRIATURAS-20261206.md:45`; el álbum abierto tampoco (F5) |
| Fuera de la vista (página 1) | 1,1 | — | 1,8 | ~1 % | Sí | F6, 05:3x, 30 s (una medida) |
| Deslizando 1↔2 | 43–44 | — | 92–96 | sin tirón de KMS | ATOMIC 0,07 ms: sí | F6, 05:3x |

**(\*) Filas afectadas por toques.** F7a cruzó el journal de `uke-touchd` con sus filas: A-calma-día-2, B-calma-día-1, A-noche-2, B-noche-1, B-noche5-2, B-cargando-día-1 y 3 y
B-lluvia-día-3 tuvieron un toque fantasma (y, a ratos, el panel de ajustes rápidos abierto tapando media casilla). Por eso se dan las dos medianas. No se pudo repetir el ABAB.

Lo que distorsiona todas las cifras de Hyprland: las **11 445 sesiones de captura** colgadas (78 % del tiempo de Hyprland es recorrerlas, F6); solo se liberan con un relogin
(decisión del dueño). Las de quickshell no dependen de eso.

## 7. Toques fantasma

No se pudo vigilar (tablet suspendida). Queda lo de F7a: diez toques de 2 fotogramas entre las 06:20 y las 07:13 sin nadie delante [HIPÓTESIS: del táctil], que abrieron los
ajustes rápidos y dieron de comer a un pez. A comprobar por el dueño con la tablet despierta: `journalctl -t uke-touchd` (solo lectura) durante un rato sin tocarla.

## 8. Lo que queda para el dueño

1. **Despertar la tablet** (sin cafeína: el dueño no la quiere, 10-dic 10:25).
2. Instalar los arreglos de §5.1 (`instalar-koi.sh` + reinicio de la shell) o dejarlos para la siguiente sesión; hasta entonces la tablet lleva `c5bd7a15`.
3. Decidir `fpsNoche` (6 → 5 o 4) para cumplir el límite de noche.
4. Decidir si farolillos y renacuajos vuelven al shader de calma (regla de estados largos) y aceptar o no la GPU de la calma (8,7 %).
5. Grabar en la tablet lo que sigue sin evidencia real: garza 60 s, nenúfar, besos, hundimiento, asagi/bekko/karasu, álbum con el dedo (antes de grabar: `dpmsStatus` encendida y
   `grim` con timeout).
6. Relogin para liberar las 11 445 sesiones de captura (y repetir entonces el ABAB limpio: día, noche, un evento, fuera de la vista y deslizando).
7. Las decisiones de gusto de §5.3 (la primera, la libélula) y los toques fantasma (§7).
8. De F5: la pulsación larga en el agua del koi ya no entra en modo edición del inicio (sí sobre peces, nenúfares o fuera).

## 9. Medida limpia tras relogin (10-dic, 13:xx)

Sesión `koi-medida`, turno `pantalla` 13:22–13:44. Tras el relogin de ~13:15 (Hyprland 3526701, sesión 7579, `aq-keepfb` cargado): sonda de sesiones de captura = **0** antes y después
(`m_sessions` 0, `m_cursorSessions` 0, clientes wl 0; antes del relogin, 11 445). Instalado: HEAD (F7b); sin ventanas en el espacio de trabajo; pantalla encendida; **batería
(«Discharging», 4,0–4,4 W, 120 Hz)**, no cargador como en F7a: es el único cambio de condiciones además del relogin y de HEAD. «Stay awake» y `fpsNoche` (6) intactos.

Método: `medir/medir-koi.sh` 60 s, **solo B** (HEAD) ×3 intercalado por rondas (día → noche → lluvia → evento, ×3), sin A: pasar a `c5bd7a15` exige reiniciar la shell y se omitió. Estados
forzados con `medir/home-jq.sh` (copia previa, solo `w7`; 12 s de asentamiento antes de cada ventana): día = sin forzados (13:2x, día real), noche = `momento: "noche"`, lluvia =
`cielo: "lluvia"`, evento = `fecha: "16-10"` + `fps: 12` (shader **completo** a 12 fps **sostenido**: cota superior de un evento corto, no un evento real; el ABAB intercalado de un
evento real sigue sin existir). Al final `w7.config` = `{estado}` (verificado, sin forzados). Filas `t13-B-*` en `medir/resultados.csv`.

| Situación | quickshell % (r1 / r2 / r3) | mediana qs | GPU qs % | Hyprland % (mediana) | GPU Hyprland % | W batería | F7a / F6 (antes del relogin) |
|---|---|---|---|---|---|---|---|
| Día, calma | 11,37 / 10,15 / 11,63 | **11,37** | 2,91 | **4,22** | 1,83 | 4,19 | qs 11,63 · GPU 8,70 · Hyprland 30,5 (24,6 en calma, F6) |
| Noche (6 fps) | 8,83 / 8,57 / 8,52 | **8,57** (8,68 sin filas con toque) | 2,18 | **3,17** | 1,37 | 4,15 | qs 8,90 · GPU 6,15 · Hyprland 24,4 |
| Lluvia (estado largo) | 11,87 / 12,05 / 11,57 | **11,87** (+0,50 sobre el día) | 3,11 | **4,33** | 1,92 | 4,18 | qs 11,92 · GPU 8,91 · Hyprland 32,2 |
| Evento: shader completo a 12 fps sostenido | 15,83 / 15,85 / 15,88 | **15,85** (+4,48 sobre el día) | 9,06 | **6,43** | 2,78 | 4,35 | sin medida previa (farolillos a 8 fps: 12,03) |
| Fuera de la vista (página 1), 1 medida | 1,12 | 1,12 | 0,02 | **0,12** | 0,05 | 3,98 | F6: qs 1,1 · Hyprland 1,8 |
| Deslizando 1↔2 (`deslizar-cpu.sh`, 3 pares, 3 pasadas) | 67 / 69 / 71 | **69** | — | **46** (46 / 46 / 49) | — | — | F6: qs 43–44 · Hyprland 92–96 |

Lectura:
- **Hyprland era el culpable de casi todo lo que sobraba**: en calma 24,6–30,5 % → 4,2 %; deslizando 92–96 % → 46 %; fuera de la vista 1,8 → 0,12 %. Coincide con lo que dejó
  `aq-keepfb` el 6-dic (gesto Hyprland ~40 %, calma 4,1 %): el relogin devolvió ese régimen. El deslizar sigue alto en términos absolutos (46 % de un núcleo durante 8 s de gestos).
- **quickshell no cambia**: día 11,37 frente a 11,63 de F7a (mismo código; la diferencia está en el ruido de ±0,5). Sus % de CPU no dependían de las sesiones; el 43–44 % de F6
  al deslizar sube a 69 % [HIPÓTESIS: ahora la composición ya no limita el gesto y quickshell pinta más fotogramas; sin medir por separado].
- **GPU de quickshell baja de 8,7 a 2,9 % en la calma** (y 6,15 → 2,18 de noche): el «GPU de la calma sin recuperar» de F7a resultó dominado por el estado previo al relogin
  (o por el cargador/DVFS; no se separó), no por el shader. [HIPÓTESIS] sin A no se puede atribuir a una causa; se cierra como «ya no se observa». El evento completo cuesta 9,06 % de GPU.
- **Límites**: noche **8,57 > 7,5: sigue sin cumplir** a 6 fps (el dueño acepta su consumo; no se tocó `fpsNoche`). Lluvia: +0,50 sobre el día, justo en el límite A + 0,5 (comparada con
  una A medida hoy, no con la de F7a). Evento completo a 12 fps: +4,5 pt de quickshell, solo mientras dura.
- Toques fantasma: `uke-touchd` (30 s) cuenta frames válidos ≠ «reposo rápido» (+2 fotogramas, = un toque como los de F7a) en tres ventanas: 13:29:24, 13:31:54 y 13:38:24, que tocan
  las filas **evento-1, noche-2 y evento-3**. Sin ellas: noche 8,68, evento 15,85 (las tres filas de evento dan 15,83–15,88, no se nota). Cada fila de día y lluvia, limpia. No había
  nadie usando la tablet (ventanas = 0, ni ajustes rápidos). Mis gestos (deslizar) son posteriores a las medidas de ventana (13:41 en adelante). Comprobar siempre ese recuento en el journal.
