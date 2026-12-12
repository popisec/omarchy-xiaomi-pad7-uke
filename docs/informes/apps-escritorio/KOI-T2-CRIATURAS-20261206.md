# uke.koi T2: criaturas, toques y secretos (6-dic-2026; cierre F0/F1 el 10-dic-2026)

Widget `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/`. Diseño: `docs/planes/DISENO-KOI-20261206.md` §8.2 y §8.4 y `docs/planes/koi-ab/ELECCION-FINAL.md`.
Código: `criaturas.js` (lógica pura, `node test-criaturas.js`), final de `pond.frag` (uniformes `ra nen cre gar bur bur2 tx0..tx3 pie gha..ghd gpa gpb gpc fug`),
`atlas.png` (rana en el aire, patas, fuente 3x5), `t2/` (herramientas). Dos shaders: `pond.base.frag.qsb` (calma, sin garza/burbuja/piedra/fantasma/fugaz) y
`pond.frag.qsb` (`-DT2FULL`, solo mientras dura una animación corta, 12 fps).

## Qué hay en T2
- **Rana C**: sale de día, croa cada 6–10 s, salta a los 1–3 min (3x con lluvia, no sale con <8 °C). Sobre el tercer nenúfar.
- **Renacuajos B**: 21-mar a 10-abr (forzable). **Sombra de garza B**: como mucho una al mes (`st.garzaMs`, guardado como `gz`); los peces se esconden bajo los nenúfares.
- **Toques**: nenúfar (se hunde, anillo y, si lleva la rana, salta), pez (burbuja con nombre y edad), piedrecita (5 toques en una orilla), pez fantasma (3 toques en la luna de noche), si no pienso.
- **Estrella fugaz C**: 10–14 de agosto, de noche.
- Ajustes para forzar: `garza`, `fugaz` (true | "siempre"), `rana` (true | s), `renacuajos` (true | n).

## Grabado en la tablet (turno `pantalla`, salida entera + recorte, nunca `-g`)
Todo en `archivo/capturas/koi-20261206/t2/`. Geometría del recorte con la pantalla a escala 2: `"541,256 1050x370"` (físico 1082,512 2100x740).
| GIF | Qué se ve |
|---|---|
| `garza-f1.gif` (10-dic, con el contraste nuevo) | Sombra cruzando de derecha a izquierda; reconocible a simple vista (alas abiertas, cuello, pico y patas); koi dorado y kohaku se quedan bajo los nenúfares mientras pasa |
| `estrella-fugaz.gif` | Trazo blanco con destello en cruz, sin teñir el agua (decisión de luz del dueño) |
| `renacuajos.gif` | Cuatro renacuajos (primavera forzada) |
| `nenufar-rana.gif` | Toques a los 3 s y 8 s en el nenúfar de la rana: se hunde, anillo; el primer toque hace saltar a la rana al agua |
| `garza.gif`, `garza-1..3.png` (6-dic, sombra antigua) | Referencia anterior: la sombra no se distinguía en `garza-2.png` |
| `rana-salta.gif`, `pez-burbuja.gif`, `piedrecita.gif`, `pez-fantasma.gif` | de la primera tanda (6-dic) |

## Garza: cambio de shader (10-dic)
En la tablet la sombra con el tono «fondo» (`FON`) se perdía sobre las manchas oscuras del agua. Solo en `garza()` de `pond.frag`: el núcleo y las partes llenas van a `FON*0.52`
y el tramado de borde a `FON*0.78`. Silueta y tamaño no cambian (la forma ya era la de la versión B). Compilado con `qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 [-DT2FULL]`; el `pond.base.frag.qsb`
sale **byte a byte igual** (sha256 `7fd4626d…43f1`) porque la garza no está en el shader de calma; solo cambia `pond.frag.qsb`. `node test.js`, `test-clima.js`, `test-criaturas.js` y `test-giro.js` en verde.

## Consumo (60 s a la vista, página 2, con cargador «Full»; filas `f0-*` y `f1-*` de `medir/resultados.csv`)
| Situación | qs % (3 filas) | mediana qs | mediana Hyprland |
|---|---|---|---|
| A: día, calma, T2 anterior (`f0-ref-T2-dia`) | 11,35 / 11,07 / 10,67 | **11,07** | 6,83 |
| Noche simulada (`f0-ref-T2-noche`, `momento: noche`) | 8,23 / 8,23 / 8,47 | **8,23** | 5,12 |
| B: día, calma, shader con garza nueva (`f1-B-…`) | 11,85 / 11,60 / 11,25 | **11,60** | 20,83 (*) |
- No es un ABAB intercalado: el cambio solo afecta a `pond.frag.qsb` (animaciones) y el shader de calma es idéntico, así que B (+0,5 pt de qs, dentro del ruido de ±1) mide la misma pieza.
- (*) **Hyprland se infló de 6,8 a ~21 % entre las filas A y B**, con quickshell igual: coincide con las ~9 grabaciones `wf-recorder` de salida entera y ~8 `grim` hechas en medio
  (sesiones de captura de Hyprland que no se liberan, ver `docs/informes/pantalla-gpu/CAPTURA-HYPRLAND-20261206.md`). Medir Hyprland tras grabar no vale; hay que medirlo antes, y liberar requiere relogin (prohibido sin el dueño). Pendiente para F6/F7.
- **Noche: 8,2 % > 7,5 % del presupuesto** (con `fpsNoche` 6, cargador, perfil actual). Sin diagnosticar; anotado para F7.

## Qué difiere del diseño / pendiente
- La vuelta de los peces tras la garza (`huida` 32 s) no se llegó a ver en el vídeo de 42 s (la sombra empieza ~6 s tras el ajuste); está cubierta por `test-criaturas.js`, falta grabarla con 60 s.
- El hundimiento de «1 px» del nenúfar se aprecia como hundimiento + anillo en el GIF, pero no se midió el píxel exacto.
- No se grabó un ABAB intercalado de T2 completo (ver arriba).
