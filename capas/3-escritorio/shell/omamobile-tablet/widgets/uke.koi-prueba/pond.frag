#version 440
// Prueba G0: agua pixel-art (3 tonos, tramado Bayer 4x4 fijo, ondulacion lenta) y un pez naranja que da vueltas.
// Todo se evalua en coordenadas enteras de pixel de arte: floor(uv * artSize).
// qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o pond.frag.qsb pond.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;
    vec2 artSize;
};

float bayer4(vec2 p) {
    int x = int(mod(p.x, 4.0));
    int y = int(mod(p.y, 4.0));
    int i = y * 4 + x;
    // matriz de Bayer 4x4 (0..15) sin arrays (compatible con GLSL ES 100)
    float v = 0.0;
    if (i == 0) v = 0.0; else if (i == 1) v = 8.0; else if (i == 2) v = 2.0; else if (i == 3) v = 10.0;
    else if (i == 4) v = 12.0; else if (i == 5) v = 4.0; else if (i == 6) v = 14.0; else if (i == 7) v = 6.0;
    else if (i == 8) v = 3.0; else if (i == 9) v = 11.0; else if (i == 10) v = 1.0; else if (i == 11) v = 9.0;
    else if (i == 12) v = 15.0; else if (i == 13) v = 7.0; else if (i == 14) v = 13.0; else v = 5.0;
    return (v + 0.5) / 16.0;
}

float segDist(vec2 p, vec2 a, vec2 b, out float h) {
    vec2 pa = p - a, ba = b - a;
    h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h);
}

void main() {
    vec2 p = floor(qt_TexCoord0 * artSize) + 0.5;
    float t = time;

    // agua: dos ondas lentas y tramado
    float w = sin(p.x * 0.11 + t * 0.7) + sin(p.y * 0.23 - t * 0.5 + p.x * 0.04) + sin((p.x + p.y) * 0.07 + t * 0.3);
    float v = 0.5 + w * 0.16 + (bayer4(p) - 0.5) * 0.30;
    vec3 c0 = vec3(0.07, 0.17, 0.27);
    vec3 c1 = vec3(0.10, 0.25, 0.37);
    vec3 c2 = vec3(0.16, 0.36, 0.50);
    vec3 col = v < 0.42 ? c0 : (v < 0.66 ? c1 : c2);

    // pez: la cabeza recorre una elipse, el cuerpo la sigue por la cola de la curva
    vec2 ctr = artSize * 0.5;
    vec2 rad = artSize * vec2(0.32, 0.27);
    float a = t * 0.55;
    vec2 head = ctr + rad * vec2(cos(a), sin(a));
    vec2 dir = normalize(vec2(-sin(a) * rad.x, cos(a) * rad.y));
    vec2 tail = head - dir * 16.0;
    float h;
    float d = segDist(p, tail, head, h);
    float r = mix(1.8, 4.6, smoothstep(0.0, 0.7, h)) * (1.0 - 0.25 * smoothstep(0.7, 1.0, h));
    if (d < r) {
        col = vec3(0.95, 0.52, 0.28);
        if (bayer4(p) > 0.62 && d > r - 1.5) col = vec3(0.80, 0.38, 0.22);
        if (length(p - (head - dir * 1.0 + vec2(-dir.y, dir.x) * 2.2)) < 0.9) col = vec3(0.05, 0.05, 0.08);
    }
    // cola
    if (h < 0.02 && length(p - (tail - dir * 2.0)) < 3.2) col = vec3(0.85, 0.42, 0.24);

    fragColor = vec4(col, 1.0) * qt_Opacity;
}
