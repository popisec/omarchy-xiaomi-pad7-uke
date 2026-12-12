# uke.koi-prueba (prueba G0, 6-dic-2026)

Widget de usuario desechable: agua pixel-art y un pez por `ShaderEffect` (`pond.frag` -> `pond.frag.qsb`,
compilado con `qsb --glsl "100 es,120,150" --hlsl 50 --msl 12`). `config.variant` = `"a"` (lienzo pequeno con
`layer.textureSize`, escalado sin suavizado) o `"b"` (tamano completo, cuantiza en el shader). Resultados en
`docs/informes/apps-escritorio/KOI-MEDIDAS-20261206.md`. No dejar instalado en la tablet.
