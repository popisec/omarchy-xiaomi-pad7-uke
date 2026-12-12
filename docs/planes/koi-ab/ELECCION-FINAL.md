# Elección final del diseño de `uke.koi` (6-dic-2026)

Decisión del dueño tras dos rondas de comparación (artefacto «Estanque koi: A o B»). Manda sobre `DISENO-KOI-20261206.md`
en todo lo visual: donde el documento describa A y aquí diga B o C, vale B o C. Las reglas generales del documento
(lienzo 212×80, tramado Bayer fijo, sin contornos negros, luz arriba-izquierda, nada que hierva) siguen vigentes.

- **Ronda B** (revisión de arte): `deploy/omamobile-tablet/widgets/uke.koi/diseno/maqueta_b.py`, imágenes `docs/planes/koi-ab/<id>-b.png`.
- **Ronda C** (un diseñador por elemento): `deploy/omamobile-tablet/widgets/uke.koi/diseno/c/*.py`, imágenes y fichas
  `docs/planes/koi-ab/c/<id>-c.png|-c2.png|-tira.png|.json` (leer el `.json` de cada uno: cómo se anima y cómo se porta al shader).
- **Luz** (farolillos, fuegos, luna, pez fantasma): módulo común `diseno/c/luz.py`, función `iluminar`. Solo las fuentes
  grandes iluminan (decisión del dueño); luciérnagas y estrella fugaz no tiñen alrededor.
- La escena «conjunto» no se votó: se rehace con las piezas elegidas.

| Grupo | Elemento | Versión | Fuente |
|---|---|---|---|
| Peces | Koi adulto: cuerpo, cabeza y aletas | **B** | `maqueta_b.py` |
| Peces | Koi adulto: cola | **B** | `maqueta_b.py` |
| Peces | Koi viejo | **B** | `maqueta_b.py` |
| Peces | Koi joven | **B** | `maqueta_b.py` |
| Peces | Alevines | **B** | `maqueta_b.py` |
| Peces | Huevos | **B** | `maqueta_b.py` |
| Peces | Hundimiento (muerte) | **C** | `diseno/c/hundimiento.py` (o el fichero de su pareja) |
| Variedades | Kohaku | **B** | `maqueta_b.py` |
| Variedades | Sanke | **B** | `maqueta_b.py` |
| Variedades | Showa | **B** | `maqueta_b.py` |
| Variedades | Ogon | **B** | `maqueta_b.py` |
| Variedades | Tancho | **B** | `maqueta_b.py` |
| Variedades | Asagi | **C** | `diseno/c/var-asagi.py` (o el fichero de su pareja) |
| Variedades | Karasu | **B** | `maqueta_b.py` |
| Variedades | Bekko | **C** | `diseno/c/var-bekko.py` (o el fichero de su pareja) |
| Agua y estanque | Agua de día | **C** | `diseno/c/agua-dia.py` (o el fichero de su pareja) |
| Agua y estanque | Agua de tarde | **C** | `diseno/c/agua-tarde.py` (o el fichero de su pareja) |
| Agua y estanque | Agua de noche | **C** | `diseno/c/agua-noche.py` (o el fichero de su pareja) |
| Agua y estanque | Piedras del fondo | **B** | `maqueta_b.py` |
| Agua y estanque | Loto | **C** | `diseno/c/loto.py` (o el fichero de su pareja) |
| Agua y estanque | Luna (reflejo) | **C** | `diseno/c/luna.py` (o el fichero de su pareja) |
| Criaturas | Rana | **C** | `diseno/c/rana.py` (o el fichero de su pareja) |
| Criaturas | Rana croando | **C** | `diseno/c/rana-croa.py` (o el fichero de su pareja) |
| Criaturas | Libélula | **B** | `maqueta_b.py` |
| Criaturas | Renacuajos | **B** | `maqueta_b.py` |
| Criaturas | Sombra de garza | **B** | `maqueta_b.py` |
| Criaturas | Algas | **B** | `maqueta_b.py` |
| Criaturas | Camino de piedras | **B** | `maqueta_b.py` |
| Estaciones y clima | Hojas de otoño | **B** | `maqueta_b.py` |
| Estaciones y clima | Pétalos de primavera | **B** | `maqueta_b.py` |
| Estaciones y clima | Hielo y copos de invierno | **C** | `diseno/c/hielo-copos.py` (o el fichero de su pareja) |
| Estaciones y clima | Niebla | **C** | `diseno/c/niebla.py` (o el fichero de su pareja) |
| Estaciones y clima | Sombra de nube | **B** | `maqueta_b.py` |
| Estaciones y clima | Orilla seca (calor) | **B** | `maqueta_b.py` |
| Reacciones y secretos | Luciérnagas | **B** | `maqueta_b.py` |
| Reacciones y secretos | Farolillos | **C2** | `diseno/c/farolillos.py` (candidata c2) |
| Reacciones y secretos | Fuegos artificiales | **C** | `diseno/c/fuegos.py` (o el fichero de su pareja) |
| Reacciones y secretos | Fases de la luna | **C** | `diseno/c/luna-fases.py` (o el fichero de su pareja) |
| Reacciones y secretos | Estrella fugaz | **C** | `diseno/c/fugaz.py` (o el fichero de su pareja) |
| Reacciones y secretos | Pez fantasma | **C** | `diseno/c/fantasma.py` (o el fichero de su pareja) |
| Conjunto | Escena completa de día | **—** |  |
| — | Nenúfar | **A** | `maqueta.py` / `maqueta_extras.py` |
| — | Pienso y onda de toque | **A** | `maqueta.py` / `maqueta_extras.py` |
| — | Piedrecita que rebota | **A** | `maqueta.py` / `maqueta_extras.py` |
| — | Sombra del pez | **A** | `maqueta.py` / `maqueta_extras.py` |
| — | Burbujas | **A** | `maqueta.py` / `maqueta_extras.py` |

## Notas de integración que dejaron los diseñadores

- El agua C usa una rampa de 8 tonos por momento (abismo, profundo, medio, claro, somero, luz, chispa, fondo); `huevos_b`,
  `niebla`, `nube_b` y demás reconocían solo los tonos de B: hay que darles la rampa nueva.
- Farolillos C2 es el farol «de pie» (rompe un poco la vista cenital: el dueño lo eligió igualmente).
- Hundimiento C dura ~15 s (antes 10) y usa kohaku en la muestra; vale para cualquier variedad.
- Pendiente del dueño: fps por defecto (propuesta: 6 en calma, 12 durante 6 s tras un toque, 4 de noche), recuerdos
  (¿loto por cada koi?) y nombres.
