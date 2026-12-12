#version 440
// uke.koi — salida del estanque en su subsuperficie: escala sin suavizado la textura de arte (pond.frag, ShaderEffectSource con
// smooth: false) a la casilla y deja alfa 0 fuera del rectangulo redondeado (lo que en la escena del inicio hace la mascara de Home.qml).
// qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o esquinas.frag.qsb esquinas.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 tam;      // tamano de la casilla (px logicos)
    vec2 cubre;    // fraccion de la casilla que cubre el arte escalado (artW*escala/ancho, artH*escala/alto)
    float radio;   // radio de las esquinas (px logicos, Style.cornerRadius)
    float dpr;     // px fisicos por px logico (antialias de 1 px fisico)
};
layout(binding = 1) uniform sampler2D fuente;
void main() {
    vec2 uv = qt_TexCoord0 / cubre;
    vec2 p = qt_TexCoord0 * tam - tam * 0.5;
    vec2 q = abs(p) - (tam * 0.5 - vec2(radio));
    float d = length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - radio;
    float a = clamp(0.5 - d * dpr, 0.0, 1.0);
    if (uv.x > 1.0 || uv.y > 1.0) a = 0.0;
    fragColor = texture(fuente, min(uv, vec2(1.0))) * (a * qt_Opacity);
}
