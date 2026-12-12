# Ronda C — encargo común (léelo entero antes de empezar)

Eres director de arte de pixel-art y vas a rediseñar **un solo elemento** del estanque `uke.koi`, dedicándole todo tu
esfuerzo. El dueño vio dos versiones (A = diseño original, B = revisión) y **ninguna le convenció** para tu elemento.
Tu trabajo es una versión **C** claramente mejor que las dos.

## Qué le faltó al dueño en A y en B (sus palabras, las cuatro a la vez)
1. **Más detalle y riqueza**: se veían pobres o planos; quiere más tonos, más forma, más cuidado.
2. **Más encanto y carácter**: correctos pero sosos.
3. **Que se entiendan mejor**: que se reconozca qué es a primera vista.
4. **Más luz y atmósfera**: brillos, reflejos, sensación de ambiente.

## Contexto (lee y mira antes de dibujar)
- `docs/planes/DISENO-KOI-20261206.md` (diseño completo, §1–§9).
- `deploy/omamobile-tablet/widgets/uke.koi/diseno/maqueta.py`, `maqueta_extras.py` (versión A) y `maqueta_b.py`
  (versión B). Son la referencia ejecutable (Python + PIL).
- `docs/planes/koi-ab/ab.json` y los PNG `docs/planes/koi-ab/<id>-a.png` / `<id>-b.png` de tu elemento: **míralos con
  Read** y entiende por qué fallan. Mira también `conjunto-b.png` para el contexto.
- **Base ya aprobada por el dueño (úsala tal cual, no la rediseñes):** de la versión B — cuerpo, cabeza, aletas y cola
  del koi adulto, koi viejo, joven, alevines, huevos, variedades kohaku/sanke/showa/ogon/tancho/karasu, piedras del
  fondo, libélula, renacuajos, sombra de garza, algas, camino de piedras, hojas de otoño, pétalos, sombra de nube,
  orilla seca, luciérnagas. De la versión A (sin propuesta B): nenúfar, pienso y onda de toque, burbujas, sombra del pez.

## Reglas del medio (no negociables)
- Lienzo de arte 212×80; cada píxel de arte se verá como 10 px físicos. Vista cenital. Luz ambiente arriba-izquierda.
- Pixel-art de verdad: sin contornos negros, sin suavizado, sin transparencias reales (lo translúcido = tramado Bayer
  4×4 fijo en pantalla). Paleta contenida y coherente con la existente; puedes añadir tonos si los justificas.
- Se implementará en un fragment shader: cada forma debe ser una regla geométrica o un sprite pequeño (rejilla ASCII +
  paleta), sin texturas pintadas a mano enormes. Nada que «hierva» al animarse: los tramados no dependen del tiempo.
- Piensa en movimiento: describe (y si ayuda, dibuja 2–4 fotogramas) cómo se anima a 6–12 fps.

## Entregables (SOLO ficheros nuevos; no edites nada existente; no toques la tablet; NO hagas commit ni `git add`)
- `deploy/omamobile-tablet/widgets/uke.koi/diseno/c/<id>.py`: tu versión C como código que importa `maqueta`,
  `maqueta_extras` y `maqueta_b` y genera las imágenes. Ejecutable con `python3 <id>.py` desde esa carpeta (añade
  `sys.path` al directorio padre).
- `docs/planes/koi-ab/c/<id>-c.png`: **mismo encuadre, tamaño y fondo** que `<id>-a.png`/`<id>-b.png` (mira cómo los
  recorta `maqueta_b.py`), para compararlos lado a lado. Si tienes una segunda idea **genuinamente distinta**, entrégala
  también como `<id>-c2.png` (máximo dos candidatas; mejor una excelente que dos tibias).
- Si hay animación o estados, una tira `docs/planes/koi-ab/c/<id>-tira.png` con los fotogramas/estados.
- `docs/planes/koi-ab/c/<id>.json`: `{ "id", "titulo", "c": "<id>-c.png", "c2": "<id>-c2.png" o null, "tira": … o null,
  "cambio": "qué hace C, frase corta y llana", "porque": "por qué supera a A y B", "riesgo": "qué podría no gustar",
  "animacion": "cómo se mueve, 1–2 frases", "shader": "cómo se porta al shader, 1–2 frases" }`. Español, lector no técnico.
- **Itera mirando tu propio resultado** (Read de tus PNG, comparando con A y B) hasta que C gane con claridad en las
  cuatro cosas que pidió el dueño. Dedica el tiempo que haga falta: es lo único que tienes que hacer.

Respuesta final ≤ 120 palabras: qué has hecho, qué te convence y qué duda te queda.
