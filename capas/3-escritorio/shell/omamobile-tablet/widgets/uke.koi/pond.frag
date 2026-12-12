#version 440
// uke.koi G3 — estanque pixel-art por ShaderEffect. Porta el diseno final (diseno/final.py) a una sola pasada:
// agua C (rampa de 8 tonos), fondo B (piedras, algas, camino), peces B (+ asagi/bekko C, hundimiento C), alevines y huevos B,
// nenufar A + loto C, rana C, libelula B, pienso/ondas/burbujas A, luna C con su luz.
// Todo se evalua en el pixel de arte (cell = floor(uv * artSize)); sin arrays de uniformes (GLSL ES 100).
// qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -DT2FULL -o pond.frag.qsb pond.frag        (completo: T2 con garza, burbuja, piedra, fantasma, fugaz, rana en el aire)
// qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o pond.base.frag.qsb pond.frag            (calma: lo de T1 + nenufares hundidos y rana sobre la hoja; los renacuajos van SOLO en el completo: criaturas.js pesado() lo pide mientras cr.nr > 0)
// Biseccion de coste (F7): -DSIN_F2 (lluvia/crestas), -DSIN_F4 (gota, carga, luciernagas, musica) quitan piezas de la calma para medir su GPU
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;      // pasos del agua / 4 (cuantizado por la CPU)
    vec2 artSize;
    vec4 mom;        // x peso tarde, y peso noche, z factor de noche (tinte), w libre
    vec4 lily;       // nenufar grande (x,y), pequeno (x,y)
    vec4 lil3;       // nenufar de la rana (x,y), pose (0 sentada 1 parpadeo 2 croa1 3 croa2 4 prepara), anillo de croar
    vec4 loto;       // estado del loto de la hoja (0 capullo 1 abre1 2 abre2 3 abierta 4 cerrada), destello 0..3
    vec4 luna;       // x, y (reflejo, sin vaiven), peso noche, fase (0 nueva .5 llena)
    vec4 lib;        // libelula x, y, visible, posada (sin sombra)
    vec4 egg;        // cx, cy, n, semilla
    // pez: a = p0 p1 · b = p2 p3 · c = largo, ancho, cola, z · d = p4 (base de la cola), angulo de la aleta, etapa*16+variedad
    //      e = apagado, ojo cerrado, semilla, tumbado.  Espina de 5 puntos (4 tramos): p0 cabeza ... p4 base de la cola
    vec4 f0a, f0b, f0c, f0d, f0e;
    vec4 f1a, f1b, f1c, f1d, f1e;
    vec4 f2a, f2b, f2c, f2d, f2e;
    vec4 f3a, f3b, f3c, f3d, f3e;
    vec4 f4a, f4b, f4c, f4d, f4e;
    vec4 f5a, f5b, f5c, f5d, f5e;
    vec4 al0, al1, al2, al3, al4, al5, al6, al7;
    vec4 pi0, pi1, pi2;
    vec4 on0, on1, on2, on3;
    vec4 bu0, bu1, bu2;
    vec4 hun;        // x, y, t (-1 = no hay hundimiento)
    vec4 lo0, lo1, lo2, lo3;   // lotos de recuerdo: x, y, brote (-1 vacio), tono
    vec4 bri0, bri1;           // destellos de eclosion: x, y, edad
    vec4 amb;        // tinte de clima (banda de temperatura): rgb, fuerza
    vec4 amb2;       // cielo cubierto 0..1, fuerza de la niebla, G del hielo, escala de la red de caustica (0 helada .. 2 calor)
    vec4 hie;        // hielo: G, base, escarcha de las hojas, modo (0 nada, 1 escarcha fina en las esquinas, 2 hielo en las orillas)
    vec4 est;        // estaciones y clima: n de hojas de otono (0..10), n de petalos (0..16), alto de la orilla seca (0..3), nieva (0/1)
    vec4 ven;        // viento: deriva acumulada x, y (px de arte, a pasos del agua), amanecer 0..1, velocidad x (px/s)
    // F2 (agua y estaciones, KOI-F2-AGUA-20261210): estados largos, todos en el shader de calma
    vec4 ver;        // nenufares de verano: (x, y) del que lleva el 2.o loto y (x, y) del otro; x = 0 -> no estan
    vec4 llu;        // lluvia 0..1 (anillos de gotas), relampago (1 = este fotograma), crestas 0..1 (viento > 40 km/h), F7: rumbo a sotavento (dx + 1 + 3 (dy + 1), 4 = sin viento)
    vec4 lib2;       // segunda libelula (calor >= 20 °C): x, y, visible, posada
    vec4 cam;        // camino de piedras: n de piedras (una por generacion), libre x3
    // F4 (reacciones a la tablet, KOI-F4-REACCIONES-20261210; reacciones.js): gota (evento corto), carga, musica y farolillos (estados largos)
    vec4 got;        // gota de un aviso: x, y, edad (s; -1 = nada)
    vec4 car;        // cargando: tinte calido 0..0.14 (hacia #e3a36f), n de luciernagas, brillos (b0 + 3 b1 + 9 b2: 0 apagada 1 tenue 2 encendida)
    vec4 lu0, lu1;   // luciernagas: x0 y0 x1 y1 | x2 y2
    vec4 mus;        // musica: anillo bajo el nenufar grande x, y, radio, fuerza (0 = nada)
    vec4 far;        // farolillos C2: n (0 / 3)
    vec4 fa0, fa1;   // esquina de cada farol (sprite 7x7): x0 y0 x1 y1 | x2 y2
    // T2 (criaturas, toques y secretos)
#ifdef T2FULL
    vec4 ra;         // rana en el aire (x, y de su centro, altura, modo 1) o chapuzon (x, y, t, modo 2); modo 0 = nada
#endif
    vec4 nen;        // nenufares hundidos 1 px tras un toque: grande, pequeno, el de la rana (sin sombra)
#ifdef T2FULL
    vec4 cre;        // renacuajos: cuantos (0..5), x, y de su orilla
    vec4 gar;        // sombra de la garza: x, y, sentido (+1 / -1), activa
    vec4 bur, bur2;  // burbuja de un pez: x, y (esquina), edad (-1 = nada), n de letras | boca arriba(0)/abajo(1), x de la cola, largo de las dos lineas
    vec4 tx0, tx1, tx2, tx3;   // texto de la burbuja: codigos 0 espacio, 1-26 A-Z, 27-36 0-9 (linea 1 = tx0 tx1, linea 2 = tx2 tx3)
    vec4 pie;        // piedrecita: x, y, t (-1 = nada), rumbo
    vec4 gha, ghb, ghc, ghd;   // pez fantasma: espina (como f0a..f0d)
    vec4 gpa, gpb, gpc;        // fantasma: camino (x0, y0, amplitud, frecuencia) | recorrido, disolucion, luna dorada, t (-1 = nada) | nace, luna x, y
    vec4 fug;        // estrella fugaz: x, y de la pista, t (-1 = nada)
    vec4 fu0, fu1, fu2;   // F4, fuegos de Nochevieja: cx, cy, r + 16 tipo (0 peonia 1 palmera 2 anillo), fotograma de vida 0..6 (-1 = nada)
    // F5 (album, KOI-F5-ALBUM-20261210; album.js): solo en el shader completo (el album abierto lo pide)
    vec4 alb;        // oscurecido 0..1 (0 = cerrado), raro (marco dorado), n de puntos (0 = texto «i/n»), ficha actual
    vec4 alc;        // caja de la ficha: x0, y0, ancho, alto
    vec4 alx;        // x de las lineas 1, 2, 3; y de la linea 1 (las demas cada 6 px)
    vec4 alp;        // puntos de pagina (o texto «i/n»): x, y, hay texto, libre
    vec4 at0, at1, at2, at3, at4, at5;   // lineas: nombre (at0), fechas (at1 at2), variedad y generacion (at3 at4), «i/n» (at5); 2 letras por componente (c0 + 40 c1)
    vec4 apa, apb, apc, apd, ape;        // pez de la ficha (como f0a..f0e): adulto, de lado, solo ondula la cola
#endif
};
layout(binding = 1) uniform sampler2D atlas;

// ------------------------------------------------------------------ paleta (dia/tarde/noche mezclados)
vec3 R0, R1, R2, R3, R4, R5, R6, R7, FON;
float NF, WT, WN;
bool FLOTA;
bool CAMINO;    // pixel del camino de piedras u orilla seca (el hielo los respeta)
vec3 WCOL;      // color del agua en el pixel (antes de sprites)
float W_I;

const vec3 VG = vec3(0.725, 0.706, 0.659);
const vec3 OJO = vec3(0.078, 0.078, 0.110);
const vec3 BLANCO = vec3(1.0);
const vec3 VIENTRE = vec3(0.937, 0.902, 0.824);
const vec3 BARBA = vec3(0.914, 0.863, 0.769);

vec3 hx(float r, float g, float b) { return vec3(r, g, b) / 255.0; }

vec3 rampa(float i) {
    i = clamp(floor(i + 0.5), 0.0, 7.0);
    if (i < 0.5) return R0; if (i < 1.5) return R1; if (i < 2.5) return R2; if (i < 3.5) return R3;
    if (i < 4.5) return R4; if (i < 5.5) return R5; if (i < 6.5) return R6; return R7;
}

float bay(vec2 c) {
    float x = mod(c.x, 4.0);
    float y = mod(c.y, 4.0);
    float i = y * 4.0 + x;
    float v = 0.0;
    if (i < 0.5) v = 0.0; else if (i < 1.5) v = 8.0; else if (i < 2.5) v = 2.0; else if (i < 3.5) v = 10.0;
    else if (i < 4.5) v = 12.0; else if (i < 5.5) v = 4.0; else if (i < 6.5) v = 14.0; else if (i < 7.5) v = 6.0;
    else if (i < 8.5) v = 3.0; else if (i < 9.5) v = 11.0; else if (i < 10.5) v = 1.0; else if (i < 11.5) v = 9.0;
    else if (i < 12.5) v = 15.0; else if (i < 13.5) v = 7.0; else if (i < 14.5) v = 13.0; else v = 5.0;
    return (v + 0.5) / 16.0;
}

float hs(float a, float b) { return fract(sin(a * 12.9898 + b * 78.233 + 1.7) * 43758.5453); }
float hw(float x, float y, float s) { return fract(sin(x * 12.9898 + y * 78.233 + s * 37.719) * 43758.5453); }
float suave(float a, float b, float x) { float k = clamp((x - a) / (b - a), 0.0, 1.0); return k * k * (3.0 - 2.0 * k); }
float lum(vec3 c) { return 0.30 * c.r + 0.59 * c.g + 0.11 * c.b; }
vec3 gris(vec3 c, float k) { return mix(c, vec3(lum(c)), k); }

vec3 colIdx(float k) {
    if (k < 0.5) return vec3(0.945, 0.922, 0.878);      // blanco
    if (k < 1.5) return vec3(0.941, 0.541, 0.235);      // naranja
    if (k < 2.5) return vec3(0.851, 0.263, 0.184);      // rojo
    if (k < 3.5) return vec3(0.949, 0.757, 0.306);      // oro
    if (k < 4.5) return vec3(0.169, 0.169, 0.200);      // negro
    if (k < 5.5) return vec3(0.490, 0.608, 0.710);      // azul
    return vec3(0.957, 0.890, 0.710);                   // crema
}

// ------------------------------------------------------------------ sprites del atlas (128x64)
const vec4 SP_LOTO_CAPULLO = vec4(0.0, 0.0, 9.0, 9.0);
const vec4 SP_LOTO_ABRE1 = vec4(10.0, 0.0, 9.0, 9.0);
const vec4 SP_LOTO_ABRE2 = vec4(20.0, 0.0, 9.0, 9.0);
const vec4 SP_LOTO_ABIERTA = vec4(30.0, 0.0, 9.0, 9.0);
const vec4 SP_LOTO_CERRADA = vec4(40.0, 0.0, 9.0, 9.0);
const vec4 SP_RANA_SENTADA = vec4(0.0, 10.0, 9.0, 8.0);
const vec4 SP_RANA_PARPADEO = vec4(10.0, 10.0, 9.0, 8.0);
const vec4 SP_RANA_PREPARA = vec4(20.0, 10.0, 9.0, 7.0);
const vec4 SP_RANA_CROA1 = vec4(30.0, 10.0, 9.0, 9.0);
const vec4 SP_RANA_CROA2 = vec4(40.0, 10.0, 9.0, 11.0);
const vec4 SP_RANA_AIRE = vec4(50.0, 10.0, 9.0, 12.0);
const vec4 SP_RANA_PATAS = vec4(60.0, 10.0, 5.0, 4.0);
const vec4 SP_LIBELULA = vec4(0.0, 24.0, 11.0, 7.0);
const vec4 SP_LUNA_DISCO = vec4(12.0, 24.0, 11.0, 11.0);
const vec4 SP_LUNA_ID = vec4(24.0, 24.0, 11.0, 11.0);
const vec4 SP_ALGA_38 = vec4(40.0, 24.0, 6.0, 8.0);
const vec4 SP_ALGA_44 = vec4(47.0, 24.0, 5.0, 8.0);
const vec4 SP_ALGA_130 = vec4(53.0, 24.0, 6.0, 8.0);
const vec4 SP_ALGA_196 = vec4(60.0, 24.0, 5.0, 8.0);
const vec4 SP_CAMINO = vec4(0.0, 36.0, 34.0, 9.0);

vec4 spr(vec4 sp, vec2 pos, vec2 cell) {
    vec2 o = cell - pos;
    if (o.x < 0.0 || o.y < 0.0 || o.x >= sp.z || o.y >= sp.w) return vec4(0.0);
    return texture(atlas, (sp.xy + o + 0.5) / vec2(128.0, 64.0));
}
float sa(vec4 sp, vec2 pos, vec2 cell) { return spr(sp, pos, cell).a; }
bool esSombra(vec3 c) { return c.r > 0.98 && c.g < 0.02 && c.b > 0.98; }
vec3 sprT(vec3 c, float k) { return mix(c, R2, NF * k); }

// ------------------------------------------------------------------ agua C
float ruido(float x, float y, float s) {
    float xi = floor(x); float yi = floor(y); float fx = x - xi; float fy = y - yi;
    fx = fx * fx * (3.0 - 2.0 * fx);
    float a = hw(xi, yi, s); float b = hw(xi + 1.0, yi, s); float c = hw(xi, yi + 1.0, s); float d = hw(xi + 1.0, yi + 1.0, s);
    return (a + (b - a) * fx) * (1.0 - fy) + (c + (d - c) * fx) * fy;
}
float profundidad(float x, float y, float t) {
    float xw = x + 6.0 * sin(y * 0.085 + t * 0.07) + 3.0 * sin(y * 0.21 + 1.3);
    float yw = y + 3.0 * sin(x * 0.060 - t * 0.055);
    float s = sin(xw * 0.085 + t * 0.12) + sin(yw * 0.21 - t * 0.10 + xw * 0.035) + 0.7 * sin((xw * 0.6 + yw) * 0.10 + t * 0.06);
    float n = ruido((x + t * 0.55) / 46.0, (y - t * 0.2) / 26.0, 66.0);
    return 0.5 + s * 0.135 + (n - 0.5) * 0.32;
}
float veta(float x, float y) {
    return ruido(x / 7.0 + hw(0.0, floor(y / 1.6), 7.0) * 5.0, y / 1.6, 21.0) * 2.0 - 1.0;
}
vec2 red(vec2 p, float t) {
    float cel = 9.0;
    float x = p.x + 1.6 * sin(p.y * 0.55 + p.x * 0.13);
    float y = p.y + 1.6 * sin(p.x * 0.50 - p.y * 0.11);
    float gx = floor(x / cel); float gy = floor(y / cel);
    float d1 = 1.0e9; float d2 = 1.0e9; float d3 = 1.0e9;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            float cx = gx + float(i); float cy = gy + float(j);
            float hx_ = hw(cx, cy, 31.0); float hy_ = hw(cx, cy, 32.0); float hp = hw(cx, cy, 33.0);
            float w = (0.40 + 0.25 * hp) * t + hp * 6.283;
            vec2 pp = vec2((cx + 0.18 + 0.64 * hx_) * cel + cos(w) * 1.3, (cy + 0.18 + 0.64 * hy_) * cel + sin(w) * 1.3);
            float d = length(vec2(x, y) - pp);
            if (d < d1) { d3 = d2; d2 = d1; d1 = d; } else if (d < d2) { d3 = d2; d2 = d; } else if (d < d3) { d3 = d; }
        }
    }
    return vec2(d2 - d1, d3 - d1);
}

// foco de luz: tarde = sol bajo arriba-izquierda; noche = claro de luna sobre el reflejo
float solT(vec2 p) {
    float d = length(vec2((p.x - artSize.x * 0.26) / (artSize.x * 0.36), (p.y - artSize.y * 0.30) / (artSize.y * 0.58)));
    return 1.0 - suave(0.15, 1.0, d);
}
float solN(vec2 p) {
    float d = length(vec2((p.x - luna.x) / (artSize.x * 0.17), (p.y - luna.y) / (artSize.y * 0.24)));
    return 0.70 * (1.0 - suave(0.15, 1.0, d));
}

float raya(vec2 p, float n, float v, float sl, float slN, float Wc, float RL, float ondas, float rayas) {
    if (mod(p.y, 2.0) > 0.5) return 0.0;
    float esc = Wc / 9.0;
    float xx = p.x + floor(Wc / 2.0) * mod(floor(p.y / 2.0), 2.0);
    float cx = floor(xx / Wc); float u = xx - cx * Wc;
    float h = hw(cx, p.y, 41.0);
    float f = mod(floor((n + floor(hw(cx, p.y, 44.0) * 20.0 * RL)) / RL), 20.0);
    float b = max(sl * suave(0.44, 0.76, v), slN * 0.55);
    if (b > 0.12 && h > 0.46 - 0.20 * b) {
        float q = mod(floor(f / 2.0), 4.0);
        float osc = q < 0.5 ? -1.0 : (q < 1.5 ? 0.0 : (q < 2.5 ? 1.0 : 0.0));
        float largo = floor(b * 5.0 * esc + osc + 0.5);
        float c0 = floor(Wc * 0.25 + hw(cx, p.y, 43.0) * Wc * 0.5);
        float x0 = c0 - floor(largo / 2.0);
        if (largo >= 2.0 && u >= x0 && u < x0 + largo) {
            if (b < 0.60) return 4.0;
            return (u == c0 && largo >= 4.0 && mod(floor(f / 2.0), 5.0) < 3.0) ? 3.0 : 2.0;
        }
        return 0.0;
    }
    float luzv = suave(0.44, 0.86, v);
    float brillo = rayas * luzv;
    float tipo = 0.0;
    if (h < brillo) tipo = 2.0; else if (h < brillo + ondas) tipo = 1.0; else return 0.0;
    float vez = floor((n + floor(hw(cx, p.y, 44.0) * 20.0 * RL)) / (20.0 * RL));
    float largo2 = floor((2.0 + hw(cx + 31.0 * vez, p.y, 42.0) * 3.99) * esc);
    float x1 = floor(hw(cx + 31.0 * vez, p.y, 43.0) * (Wc - largo2));
    float vida = tipo > 1.5 ? 8.0 : 10.0;
    if (f >= vida) return 0.0;
    if (f < 0.5 || abs(f - (vida - 1.0)) < 0.5) { x1 += 1.0; largo2 -= 2.0; }
    if (!(u >= x1 && u < x1 + largo2)) return 0.0;
    if (tipo > 1.5 && largo2 >= 4.0 && u == x1 + floor(largo2 / 2.0) && f >= 2.0 && f <= 5.0) return 3.0;
    return tipo;
}

float chispa(vec2 p, float n, float prob, float calma) {
    if (prob <= 0.0) return 0.0;
    float cx = floor(p.x / 14.0); float cy = floor(p.y / 10.0);
    if (hw(cx, cy, 51.0) > prob) return 0.0;
    float k = n + 23.0 + floor(hw(cx, cy, 54.0) * 28.0);
    float f = mod(k, 28.0); float vez = floor(k / 28.0);
    if (f >= 7.0) return 0.0;
    float sx = cx * 14.0 + 1.0 + floor(hw(cx + 31.0 * vez, cy, 52.0) * 12.0);
    float sy = cy * 10.0 + 1.0 + floor(hw(cx + 31.0 * vez, cy, 53.0) * 8.0);
    if (profundidad(sx, sy, n * 0.25 / calma) < 0.60) return 0.0;
    float dx = abs(p.x - sx); float dy = abs(p.y - sy);
    float tam = f < 0.5 ? 0.0 : (f < 2.5 ? 1.0 : (f < 3.5 ? 2.0 : (f < 5.5 ? 1.0 : 0.0)));
    if (tam < 0.5) return (dx + dy < 0.5) ? 1.0 : 0.0;
    if (tam < 1.5) return (dy < 0.5 && dx <= 1.0) ? (dx < 0.5 ? 2.0 : 1.0) : 0.0;
    return (dx + dy <= 1.0) ? (dx + dy < 0.5 ? 2.0 : 1.0) : 0.0;
}

vec3 water(vec2 p, float n) {
    float wd = 1.0 - WT - WN;
    float calma = wd + WT * 1.3 + WN * 2.0;
    float redK = wd * amb2.w * (1.0 - 0.6 * amb2.x);
    float ondas = wd * 0.30 + WT * 0.30 + WN * 0.24;
    float rayas = wd * 0.10 + WT * 0.16 + WN * 0.50;
    float chis = (wd * 0.85 + WT * 0.25) * (1.0 - 0.8 * amb2.x);
    float Wc = WN > 0.5 ? 13.0 : 9.0;
    float RL = WN > 0.5 ? 4.0 : 2.0;
    float t = n * 0.25 / calma;
    float slT = WT > 0.0 ? WT * solT(p) : 0.0;
    float slN = WN > 0.0 ? WN * solN(p) : 0.0;
    float sl = slT + slN;
    float v = profundidad(p.x, p.y, t) + 0.09 * sl;
    float vv = v + veta(p.x, p.y) * 0.050;
    float i = step(0.27, vv) + step(0.44, vv) + step(0.60, vv) + step(0.76, vv);
    W_I = i;
    vec3 c = rampa(i);
    if (redK > 0.0 && i > 2.5) {
        float s = suave(0.60, 0.82, v) * redK;
        vec2 d = red(p + 0.5, t);
        if (d.x < 0.95 * s) { c = rampa(i + 1.0); if (d.y < 1.15 * s) c = R6; }
    }
    float k = raya(p, n, v, sl, slN, Wc, RL, ondas, rayas);
    if (k > 0.5 && k < 1.5) c = rampa(min(i + 1.0, 5.0));
    else if (k > 3.5) c = R5;
    else if (k > 1.5 && k < 2.5) c = R6;
    else if (k > 2.5) c = R7;
    float kc = chispa(p, n, chis, calma);
    if (kc > 0.5 && kc < 1.5) c = R6; else if (kc > 1.5) c = R7;
    return c;
}

// ------------------------------------------------------------------ fondo: piedras pequenas (un escalon mas oscuras), algas, camino
void rocks(inout vec3 col, vec2 cell) {
    vec3 oscuro = W_I < 0.5 ? mix(R0, FON, 0.5) : rampa(W_I - 1.0);
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        vec2 cc = floor(vec2(6.0 + hs(7.0, fi * 2.0) * (artSize.x - 12.0), 6.0 + hs(7.0, fi * 2.0 + 1.0) * (artSize.y - 12.0)));
        vec2 d = cell - cc;
        if (d.x * d.x / 3.2 + d.y * d.y / 1.6 <= 1.0) col = oscuro;
        vec2 e = cell - cc - vec2(3.0, 1.0);
        if (mod(fi, 2.0) < 0.5 && e.x * e.x / 1.6 + e.y * e.y / 0.9 <= 1.0) col = oscuro;
    }
}
// camino de piedras B (DISENO §8.2, F2): una piedra por generacion (cam.x), de izquierda a derecha por la orilla de abajo cada 7 px; pasadas
// 30 (o lo que quepa) sigue una segunda fila 5 px mas arriba. Cada piedra es una de las tres formas de SP_CAMINO (las tres primeras del
// sprite, ventanas de 7 px) y baja 1 px una de cada cuatro (la misma ondulacion que camino_b de maqueta_b.py).
void camino(inout vec3 col, vec2 cell) {
    float n = cam.x;
    if (n < 0.5) return;
    float y0 = artSize.y - 9.0;
    if (cell.y < y0 - 6.0) return;
    float porFila = min(30.0, floor((artSize.x - 10.0) / 7.0));
    for (int fi = 1; fi >= 0; fi--) {
        float ff = float(fi);
        float nf = min(porFila, n - ff * porFila);
        if (nf < 0.5) continue;
        float x0 = 5.0 + 3.0 * ff;
        float i = floor((cell.x - x0) / 7.0);
        if (i < 0.0 || i >= nf) continue;
        float gi = i + ff * porFila;
        float forma = mod(gi, 3.0);
        float dy = mod(gi, 4.0) > 2.5 ? 1.0 : 0.0;
        vec4 t = spr(vec4(SP_CAMINO.x + forma * 7.0, SP_CAMINO.y, 7.0, 9.0), vec2(x0 + i * 7.0, y0 - 5.0 * ff + dy), cell);
        if (t.a > 0.5) {
            if (esSombra(t.rgb)) { if (bay(cell) > 0.5) col = FON; }
            else { col = sprT(t.rgb, 0.35); CAMINO = true; }
        }
    }
}
void fondoSprites(inout vec3 col, vec2 cell) {
    float sx = artSize.x / 212.0; float sy = artSize.y / 80.0;
    // algas: base en (xa, y)
    vec2 pa = vec2(floor(38.0 * sx), floor(72.0 * sy)) + vec2(-2.0, -6.0);
    vec4 t = spr(SP_ALGA_38, pa, cell);
    if (t.a > 0.5) col = esSombra(t.rgb) ? FON : mix(t.rgb, R1, 0.10);
    pa = vec2(floor(44.0 * sx), floor(72.0 * sy)) + vec2(-1.0, -6.0);
    t = spr(SP_ALGA_44, pa, cell);
    if (t.a > 0.5) col = esSombra(t.rgb) ? FON : mix(t.rgb, R1, 0.10);
    pa = vec2(floor(130.0 * sx), floor(14.0 * sy)) + vec2(-2.0, -6.0);
    t = spr(SP_ALGA_130, pa, cell);
    if (t.a > 0.5) col = esSombra(t.rgb) ? FON : mix(t.rgb, R1, 0.10);
    pa = vec2(floor(196.0 * sx), floor(72.0 * sy)) + vec2(-2.0, -6.0);
    t = spr(SP_ALGA_196, pa, cell);
    if (t.a > 0.5) col = esSombra(t.rgb) ? FON : mix(t.rgb, R1, 0.10);
    camino(col, cell);
}

// ------------------------------------------------------------------ koi
float perfB(float u, float w) {
    if (u < 0.18) { float a = (0.18 - u) / 0.18; return w * 0.95 * sqrt(max(0.0, 1.0 - a * a)) + 0.35; }
    if (u < 0.40) return w;
    float t = (u - 0.40) / 0.60;
    return w * (0.22 + 0.78 * (0.5 + 0.5 * cos(3.14159265 * t)));
}

void seg(vec2 q, vec2 a, vec2 b, float i, inout float bd, inout float bu, inout vec2 bsp, inout vec2 bdir) {
    vec2 ba = b - a;
    float l2 = dot(ba, ba);
    float h = 0.0;
    if (l2 > 0.0001) h = clamp(dot(q - a, ba) / l2, 0.0, 1.0);
    vec2 sp = a + ba * h;
    vec2 dv = q - sp;
    float d2 = dot(dv, dv);
    if (d2 < bd) {
        bd = d2; bu = (i + h) / 8.0; bsp = sp;
        bdir = l2 > 0.0001 ? ba * inversesqrt(l2) : vec2(1.0, 0.0);
    }
}

// 0 nada, 1 cuerpo, 2 cola solida, 3 cola punta, 4 aleta solida, 5 aleta punta, 6 aleta joven (tramada)
// inf = (u, v, d, rr); aux = (nx, ny) desde la espina (cuerpo) o (tx/cola, ty) (cola)
// gn = (etapa*16+variedad, semilla, tumbado, angulo de la aleta); p4 = base de la cola
float shape(vec2 q, vec4 s0, vec4 s1, vec2 p4, vec4 pr, vec4 gn, out vec4 inf, out vec2 aux) {
    vec2 p0 = s0.xy; vec2 p1 = s0.zw; vec2 p2 = s1.xy; vec2 p3 = s1.zw;
    float et = floor(gn.x / 16.0);
    float w = pr.y; float z = pr.w; float esc = 1.0 - 0.30 * z; float tumb = gn.z;
    float bd = 1.0e9; float bu = 0.0; vec2 bsp = p0; vec2 bdir = vec2(1.0, 0.0);
    // la espina llega en 5 puntos; aqui se le intercalan los 4 puntos medios de la curva que pasa por ellos (Catmull-Rom; en los
    // extremos, la parabola por los tres primeros/ultimos): 8 tramos, asi un cuerpo plegado se ve curvo y no quebrado.
    vec2 m0 = (3.0 * p0 + 6.0 * p1 - p2) * 0.125;
    vec2 m1 = (9.0 * (p1 + p2) - p0 - p3) * 0.0625;
    vec2 m2 = (9.0 * (p2 + p3) - p1 - p4) * 0.0625;
    vec2 m3 = (3.0 * p4 + 6.0 * p3 - p2) * 0.125;
    seg(q, p0, m0, 0.0, bd, bu, bsp, bdir);
    seg(q, m0, p1, 1.0, bd, bu, bsp, bdir);
    seg(q, p1, m1, 2.0, bd, bu, bsp, bdir);
    seg(q, m1, p2, 3.0, bd, bu, bsp, bdir);
    seg(q, p2, m2, 4.0, bd, bu, bsp, bdir);
    seg(q, m2, p3, 5.0, bd, bu, bsp, bdir);
    seg(q, p3, m3, 6.0, bd, bu, bsp, bdir);
    seg(q, m3, p4, 7.0, bd, bu, bsp, bdir);
    float d = sqrt(bd);
    float rr = perfB(bu, w);
    vec2 rel = q - bsp;
    float lado = dot(rel, vec2(-bdir.y, bdir.x));
    inf = vec4(bu, lado / max(rr, 0.01), d, rr);
    aux = rel;
    if (d <= rr) return 1.0;
    // cola B: abanico de dos lobulos
    float ca = gn.w;
    vec2 td = vec2(cos(ca), sin(ca));
    vec2 r3 = q - p4;
    float tx = dot(r3, td);
    float ty = dot(r3, vec2(-td.y, td.x));
    ty -= (et > 2.5 ? 0.25 * tx * (1.0 - 0.6 * tumb) : 0.0);
    float cola = pr.z;
    float hwid = (0.75 + tx * 0.62) * (1.0 + 0.25 * tumb);
    if (tx > 0.0 && tx <= cola * (0.78 + 0.22 * min(1.0, abs(ty) / max(hwid, 0.01))) && abs(ty) < hwid
        && !(tx > cola * 0.52 && abs(ty) < (tx - cola * 0.52))) {
        if (et > 2.5 && tx > cola * 0.62 && hs(floor(tx * 2.0 + 0.5), floor(ty * 2.0 + 0.5) + 3.0) < 0.35 * (1.0 - tumb)) return 0.0;
        aux = vec2(tx / max(cola, 0.01), ty);
        return tx < cola * 0.62 ? 2.0 : 3.0;
    }
    vec2 fd = p1 - p0;
    float fl = length(fd);
    fd = fl > 0.0001 ? fd / fl : vec2(1.0, 0.0);
    if (et > 1.5) {          // pectorales B: elipse a u ~ .27
        float k = 1.0 - clamp(tumb / 0.55, 0.0, 1.0);
        vec2 r2 = q - mix(p1, m1, 0.16);
        float lx = dot(r2, fd);
        float ly = dot(r2, vec2(-fd.y, fd.x));
        float sc = esc * (et > 2.5 ? 1.3 : 1.0);
        float rf = perfB(0.27, w);
        if (k > 0.0 && !(tumb > 0.5 && ly > 0.0)) {
            float a = (lx - 1.7 * sc) / (2.3 * sc);
            float b = (abs(ly) - (rf + 1.1 * sc * k)) / (1.6 * sc * k);
            if (a * a + b * b < 1.0 && abs(ly) > rf - 0.3) return abs(ly) < rf + 1.1 * sc * k ? 4.0 : 5.0;
        }
    } else if (et > 0.5) {   // joven: aletita
        vec2 r2 = q - mix(p1, m1, 0.40);
        float lx = dot(r2, fd);
        float ly = dot(r2, vec2(-fd.y, fd.x));
        float rf = perfB(0.3, w);
        if (lx >= 0.0 && lx < 1.2 && abs(ly) > rf && abs(ly) < rf + 1.0) return 6.0;
    }
    return 0.0;
}

float sillas(float seed, float nc, float ancho, float u, float v) {
    float res = 0.0;
    for (int i = 0; i < 3; i++) {
        float fi = float(i);
        if (fi < nc) {
            float u0 = nc < 1.5 ? 0.36 : (nc < 2.5 ? (fi < 0.5 ? 0.24 : 0.58) : (fi < 0.5 ? 0.20 : (fi < 1.5 ? 0.45 : 0.69)));
            float mu = u0 + (hs(seed, fi * 7.0) - 0.5) * 0.06;
            float mv = (hs(seed, fi * 7.0 + 1.0) - 0.5) * 0.44;
            float ru = (0.085 + 0.025 * hs(seed, fi * 7.0 + 2.0)) * (fi < 0.5 ? 1.3 : 1.0);
            float rv = (0.85 + 0.30 * hs(seed, fi * 7.0 + 3.0)) * ancho;
            float ph = hs(seed, fi * 7.0 + 4.0) * 6.28;
            float wob = 0.22 * sin(v * 4.5 + ph) + 0.15 * sin(u * 14.0 + ph * 2.0);
            float a = (u - mu) / ru; float b = (v - mv) / rv;
            if (a * a + b * b < 1.0 + wob) res = 1.0;
        }
    }
    return res;
}

// bekko C: tobi-ishi (piedras de paso) sobre piel de porcelana
vec3 bekkoPiel(float u, float v, float Lg, float w, float rr, float et, float seed, vec2 aux, out vec3 base) {
    vec3 luz = hx(251.0, 243.0, 220.0); vec3 sombra = hx(244.0, 227.0, 181.0); vec3 nacar = hx(255.0, 253.0, 246.0);
    base = luz;
    float nx = aux.x + aux.y;
    if (u > 0.235) {
        float lado = hs(seed, 0.0) < 0.5 ? 1.0 : -1.0;
        float madre = (hs(seed, 1.0) < 0.55 && et > 1.5) ? 0.0 : 1.0;
        float rm = et > 2.5 ? 2.35 : (et > 1.5 ? 2.05 : 1.05);
        float g = et < 1.5 ? 0.55 : 1.0;
        float ufin = et > 2.5 ? 0.86 : (et > 1.5 ? 0.82 : 0.80);
        float nst = et > 2.5 ? 4.0 : 3.0;
        float uu0 = 0.0; float rant = 0.0; float ucur = 0.0;
        for (int i = 0; i < 4; i++) {
            float fi = float(i);
            if (fi < nst) {
                float k = 10.0 + fi * 6.0;
                float r;
                if (abs(fi - madre) < 0.5) r = rm;
                else {
                    float idx = fi > madre ? fi - 1.0 : fi;
                    float r0 = et > 2.5 ? (idx < 0.5 ? 1.65 : (idx < 1.5 ? 1.45 : 1.25)) : (et > 1.5 ? (idx < 0.5 ? 1.50 : 1.32) : (idx < 0.5 ? 0.72 : 0.66));
                    r = r0 + 0.2 * (hs(seed, k + 3.0) - 0.5) * (r0 / 1.3);
                }
                if (fi < 0.5) ucur = (abs(fi - madre) < 0.5 ? 0.29 : 0.235) + r / Lg;
                else ucur += (0.85 * (rant + r) + ((abs(fi - madre) < 0.5 || abs(fi - 1.0 - madre) < 0.5) ? 1.6 : 1.0) * g) / Lg;
                if (ucur <= ufin) {
                    float uu = ucur + (hs(seed, k) - 0.5) * 0.5 / Lg;
                    float sv;
                    if (abs(fi - madre) < 0.5) sv = lado * (0.05 + 0.15 * hs(seed, k + 1.0));
                    else {
                        float rrp = perfB(uu, w);
                        r = min(r, 0.62 * rrp + 0.35);
                        sv = lado * min(0.46 + 0.20 * hs(seed, k + 1.0), 1.0 - 0.78 * r / rrp);
                    }
                    float tipo = (et < 1.5 && abs(fi - madre) > 0.5) ? 1.0 : 0.0;
                    float al = abs(fi - madre) < 0.5 ? 0.13 * hs(seed, k + 4.0) : (hs(seed, k + 4.0) - 0.5) * 0.22;
                    float ra = r * (1.0 + al); float rb = r * (1.0 - al);
                    float ph = hs(seed, k + 5.0) * 6.283;
                    float a = (u - uu) * Lg; float b = (v - sv) * rr;
                    float th = atan(b, a);
                    float qq = (a / ra) * (a / ra) + (b / rb) * (b / rb) - 0.11 * sin(3.0 * th + ph) - 0.05 * sin(5.0 * th + 2.0 * ph);
                    if (qq < 1.0) {
                        if (tipo > 0.5) return hx(128.0, 136.0, 160.0);
                        if (rr > 1.6 && nx < -1.0) return hx(74.0, 80.0, 104.0);
                        return hx(43.0, 43.0, 51.0);
                    }
                }
                lado = -lado; rant = r;
            }
        }
    }
    if (rr > 1.6 && nx < -1.0 && u > 0.10) return nacar;
    if (nx > 0.9 && u > 0.14) return sombra;
    return luz;
}

// asagi C: cabeza de hielo, mofletes rojos, lomo azul con red de escamas, llamas naranjas
vec3 asagiPiel(float u, float v, float lat, float Lg, float rr, float d, float et, vec2 aux) {
    float at = abs(lat); float borde = rr - at; float av = at / max(rr, 0.01);
    bool luzL = (aux.x + aux.y) < 0.0;
    float u0 = et < 1.5 ? 0.56 : (et < 2.5 ? 0.42 : 0.34);
    float k0 = et < 1.5 ? 0.80 : (et < 2.5 ? 0.60 : 1.0);
    float k1 = et < 1.5 ? 0.0 : 1.3;
    vec3 c;
    bool lomo = false; bool flanco = false;
    if (u > 0.14 && u < 0.26 && av > 0.5 && borde < 2.0) c = hx(242.0, 98.0, 60.0);
    else if (u < 0.16 + 0.06 * av * av) {
        c = (et > 2.5) ? hx(233.0, 220.0, 196.0) : hx(220.0, 231.0, 238.0);
        if (luzL && u > 0.05 && u < 0.13 && av > 0.15 && av < 0.62) c = hx(251.0, 253.0, 254.0);
    } else if (u > u0 && u < 0.84 && borde < k0 + (u < 0.5 ? 0.0 : (u - 0.5) / 0.3 * k1)) { c = hx(240.0, 138.0, 60.0); flanco = true; }
    else {
        lomo = true;
        c = luzL ? hx(166.0, 198.0, 226.0) : (et > 2.5 ? hx(108.0, 147.0, 191.0) : hx(132.0, 169.0, 207.0));
        if (et < 1.5) c = mix(c, hx(220.0, 231.0, 238.0), 0.30);
    }
    if (lomo || flanco) {
        float s = u * Lg; float fila = floor(lat);
        float kk = mod(floor(s) - mod(fila, 2.0) * 2.0, 4.0);
        if (kk < 0.5) { if (flanco) { if (k1 > 0.0) c = hx(201.0, 80.0, 43.0); } else c = luzL ? hx(79.0, 118.0, 171.0) : hx(54.0, 86.0, 140.0); }
        else if (abs(kk - 2.0) < 0.5 && lomo && luzL) c = hx(198.0, 220.0, 238.0);
    }
    return c;
}

void fishShadow(inout vec3 col, vec2 cell, vec4 s0, vec4 s1, vec4 pr, vec4 dd, vec4 ex) {
    if (pr.x <= 0.0 || pr.w >= 0.98 || ex.x >= 0.99) return;
    vec2 p4 = dd.xy; vec4 gn = vec4(dd.w, ex.z, ex.w, dd.z);
    float et = floor(gn.x / 16.0);
    bool hund = (pr.w > 0.0 || gn.z > 0.0) && et > 2.5;
    float k = 1.0 - pr.w;
    vec2 off = hund ? vec2(1.0 + k, 1.0 + 2.0 * k) : vec2(2.0, 3.0) * k;
    vec2 q = cell + 0.5 - off;
    vec2 dq = q - s1.xy;
    float R = pr.x * 0.6 + pr.z + 9.0;
    if (dot(dq, dq) > R * R) return;
    vec4 inf; vec2 aux;
    float dens = hund ? 0.5 + ex.x * 0.5 : 0.5;
    if (shape(q, s0, s1, p4, pr, gn, inf, aux) > 0.5 && bay(cell) > dens) col = FON;
}

void fishBody(inout vec3 col, vec2 cell, vec4 s0, vec4 s1, vec4 pr, vec4 dd, vec4 ex) {
    if (pr.x <= 0.0) return;
    vec2 p4 = dd.xy; vec4 gn = vec4(dd.w, ex.z, ex.w, dd.z);
    vec2 q = cell + 0.5;
    vec2 dq = q - s1.xy;
    float R = pr.x * 0.6 + pr.z + 9.0;
    if (dot(dq, dq) > R * R) return;
    float et = floor(gn.x / 16.0);
    float vr = gn.x - et * 16.0;
    float seed = gn.y; float tumb = gn.z; float z = pr.w;
    bool hund = (z > 0.0 || tumb > 0.0) && et > 2.5;
    float qd = floor(z * 5.0 + 0.5) / 5.0;
    float apag = ex.x;
    vec3 loc = col;
    // barbillas del viejo
    if (et > 2.5 && z < 0.1) {
        vec2 fw = normalize(s0.xy - s0.zw);
        vec2 pp = vec2(-fw.y, fw.x);
        for (int i = 0; i < 4; i++) {
            float fi = float(i);
            float sg = mod(fi, 2.0) < 0.5 ? -1.0 : 1.0;
            float kk = fi < 1.5 ? 1.6 : 2.4;
            vec2 bpos = s0.xy + fw * kk - pp * sg * kk;
            if (cell == floor(bpos)) { col = mix(mix(gris(BARBA, 0.0), R2, NF * 0.45), FON, 0.0); return; }
        }
    }
    vec4 inf; vec2 aux;
    float s = shape(q, s0, s1, p4, pr, gn, inf, aux);
    if (s < 0.5) return;
    float b = bay(cell);
    if (!hund && z > 0.55 && b < (z - 0.55) / 0.45) return;
    // color base, aletas
    vec3 base = colIdx(0.0);
    vec3 aSol; vec3 aTra;
    vec3 baseA = base;
    if (vr < 0.5 || vr > 3.5 && vr < 4.5) base = colIdx(0.0);
    else if (vr < 1.5) base = colIdx(0.0);
    if (vr > 0.5 && vr < 1.5) base = colIdx(0.0);
    if (vr > 1.5 && vr < 2.5) base = colIdx(4.0);       // showa
    if (vr > 2.5 && vr < 3.5) base = colIdx(3.0);       // ogon
    if (vr > 4.5 && vr < 5.5) base = hx(106.0, 137.0, 164.0);   // asagi
    if (vr > 5.5 && vr < 6.5) base = hx(38.0, 39.0, 47.0);      // karasu
    if (vr > 6.5) base = hx(251.0, 243.0, 220.0);               // bekko
    aSol = mix(base, R3, 0.30); aTra = mix(base, R3, 0.58);
    if (vr > 1.5 && vr < 2.5) { aSol = colIdx(4.0); aTra = mix(BLANCO, R3, 0.40); }
    else if (vr > 5.5 && vr < 6.5) { aSol = hx(52.0, 54.0, 63.0); aTra = hx(217.0, 214.0, 207.0); }
    else if (vr > 4.5 && vr < 5.5) { aSol = mix(colIdx(1.0), R3, 0.25); aTra = mix(colIdx(1.0), R3, 0.55); }
    else if (vr > 2.5 && vr < 3.5) { aSol = mix(base, R3, 0.16); aTra = mix(base, R3, 0.42); }
    else if (vr > 6.5) { aSol = mix(base, R3, 0.12); aTra = mix(base, R3, 0.42); }
    // tinte de edad, noche y profundidad
    vec3 c;
    if (s > 3.5) {                                      // aletas
        if (s > 5.5) { if (b <= 0.45) return; c = aTra; }
        else c = s < 4.5 ? aSol : aTra;
    } else if (s > 1.5) {                               // cola
        float k = inf.x;
        c = s < 2.5 ? mix(mix(base, BLANCO, 0.10), R3, 0.30) : mix(base, R3, 0.58);
        if (vr > 4.5 && vr < 5.5) c = s < 2.5 ? mix(colIdx(1.0), R3, 0.25) : mix(hx(233.0, 238.0, 240.0), R3, 0.45);
        if (hund && s > 2.5 && qd >= 0.8) return;
    } else {
        float u = inf.x; float v = inf.y; float d = inf.z; float rr = inf.w;
        float Lg = pr.x; float lat = v * rr;
        float nc = et < 1.5 ? 1.0 : 3.0;
        float vm = v; bool panza = false;
        if (tumb > 0.0) {
            float phi = 0.9599 * tumb;
            float alfa = asin(clamp(v, -1.0, 1.0)) - phi;
            panza = alfa < -1.5708;
            vm = panza ? -0.99 : sin(alfa);
            if (panza && alfa < -1.5708 - 0.22) vm = 5.0;
        }
        c = base;
        if (vr < 0.5) { if (u > 0.07 && u < 0.86 && sillas(seed, nc, 1.0, u, vm) > 0.5) c = colIdx(2.0); }
        else if (vr < 1.5) {
            float sumi = 0.0;
            for (int i = 0; i < 3; i++) {
                float fi = float(i);
                if (fi < nc) {
                    float su = 0.40 + 0.14 * fi + (hs(seed, 50.0 + fi) - 0.5) * 0.06;
                    float sv = (hs(seed, 60.0 + fi) - 0.5) * 0.9;
                    float a = (u - su) * Lg; float bb = (vm - sv) * rr;
                    if (a * a + bb * bb < 1.1) sumi = 1.0;
                }
            }
            if (sumi > 0.5) c = colIdx(4.0);
            else if (u > 0.07 && u < 0.86 && sillas(seed, nc, 0.72, u, vm) > 0.5) c = colIdx(2.0);
        } else if (vr < 2.5) {
            if (u >= 0.07) {
                if (sillas(seed, nc, 0.62, u, vm) > 0.5) c = colIdx(2.0);
                else {
                    for (int i = 0; i < 2; i++) {
                        float fi = float(i);
                        if (fi < max(1.0, nc - 1.0)) {
                            float bu = fi < 0.5 ? 0.30 + (hs(seed, 70.0) - 0.5) * 0.06 : 0.66;
                            float bv = fi < 0.5 ? 0.62 : -0.6;
                            float a = (u - bu) / 0.09; float bb = (vm - bv) / 0.55;
                            if (a * a + bb * bb < 1.0 + 0.2 * sin(u * 20.0)) c = BLANCO;
                        }
                    }
                }
            }
        } else if (vr < 3.5) {
            if ((aux.x + aux.y) < -0.2 && d > rr * 0.30 && d < rr - 0.55) c = mix(c, hx(255.0, 242.0, 184.0), 0.55);
            if (u < 0.16) c = mix(c, hx(251.0, 224.0, 138.0), 0.35);
        } else if (vr < 4.5) {
            float a = (u - 0.19) * Lg; float bb = vm * rr;
            if (a * a + bb * bb < 5.76) c = colIdx(2.0);
        } else if (vr < 5.5) c = asagiPiel(u, vm, lat, Lg, rr, d, et, aux);
        else if (vr > 6.5) { vec3 bb0; c = bekkoPiel(u, vm, Lg, pr.y, rr, et, seed, aux, bb0); }
        // volumen
        bool asag = vr > 4.5 && vr < 5.5;
        if (et > 0.5) {
            if (!asag && rr > 1.4 && abs(v) < 0.14 && u > 0.30 && u < 0.70) c = mix(c, vec3(0.0), 0.13);
            if (rr > 1.2 && d > rr - 0.9 && (aux.x + aux.y) > 0.0) c = mix(c, vec3(0.0), 0.22);
            if (rr > 1.2 && d > rr - 0.9 && (aux.x + aux.y) < -0.3) c = mix(c, (vr > 5.5 && vr < 6.5) ? hx(93.0, 100.0, 118.0) : (asag ? c : BLANCO), (vr > 5.5 && vr < 6.5) ? 0.30 : (asag ? 0.0 : 0.20));
        }
        if (asag && rr > 1.2 && d > rr - 0.9 && (aux.x + aux.y) < -0.3) c = mix(c, BLANCO, 0.20);
        if (panza) c = vm > 4.0 ? VIENTRE : mix(c, VIENTRE, 0.55);
        else if (tumb > 0.0 && v > 0.30) c = mix(c, VIENTRE, 0.75 * min(1.0, tumb * 1.5));
    }
    // tinte
    if (et > 2.5) c = mix(gris(c, 0.40), VG, 0.10);
    c = mix(c, R2, NF * 0.45);
    if (hund) {
        vec3 a = vec3(c.r * (1.0 - 0.72 * qd), c.g * (1.0 - 0.26 * qd), c.b * (1.0 - 0.08 * qd));
        a = mix(a, R2, 0.42 * qd);
        a = mix(a, loc, 0.22 * qd * qd);
        c = mix(a, loc, apag);
    } else c = mix(c, FON, min(1.0, z * sqrt(z)) * 0.85);
    // ojo (adulto y viejo, no de costado)
    if (s < 1.5 && et > 1.5 && tumb < 0.5 && inf.x > 0.07 && inf.x < 0.15 && abs(inf.y) > 0.55 && abs(inf.y) < 1.0) {
        vec3 oj = OJO;
        if (ex.y > 0.5) oj = lum(c) > 0.35 ? OJO : BARBA;
        c = mix(oj, R2, NF * 0.45);
    }
    col = c;
}

// ------------------------------------------------------------------ alevines B
vec2 alePt(vec4 a, float i) {
    float fase = a.w - floor(a.w / 8.0) * 8.0;
    vec2 dir = vec2(cos(a.z), sin(a.z));
    float sw = sin(fase) * 0.7;
    return a.xy - dir * i + vec2(-dir.y, dir.x) * (i > 3.5 ? sw : 0.0);
}
void aleShadow(inout vec3 col, vec2 cell, vec4 a) {
    if (a.x < -50.0) return;
    if (abs(cell.x - a.x) > 8.0 || abs(cell.y - a.y) > 8.0) return;
    if (bay(cell) <= 0.4) return;
    for (int i = 0; i < 4; i++) {
        if (cell == floor(alePt(a, float(i)) + vec2(1.0, 2.0))) col = FON;
    }
}
void aleBody(inout vec3 col, vec2 cell, vec4 a) {
    if (a.x < -50.0) return;
    if (abs(cell.x - a.x) > 8.0 || abs(cell.y - a.y) > 8.0) return;
    float bi = floor(a.w / 8.0);
    vec3 base = mix(mix(colIdx(bi), colIdx(6.0), 0.5), R2, NF * 0.45);
    if (cell == floor(alePt(a, 0.0))) col = mix(OJO, base, 0.45);
    else if (cell == floor(alePt(a, 1.0))) col = mix(base, BLANCO, 0.25);
    else if (cell == floor(alePt(a, 2.0))) col = base;
    else if (cell == floor(alePt(a, 3.0))) col = mix(base, R3, 0.2);
    else if (cell == floor(alePt(a, 4.0)) && bay(cell) > 0.35) col = mix(base, R3, 0.5);
}

vec2 site(float i) {
    if (i < 0.5) return vec2(0.0, 0.0); if (i < 1.5) return vec2(2.0, 0.0); if (i < 2.5) return vec2(1.0, 1.0);
    if (i < 3.5) return vec2(-1.0, 1.0); if (i < 4.5) return vec2(3.0, 1.0); if (i < 5.5) return vec2(0.0, 2.0);
    if (i < 6.5) return vec2(2.0, 2.0); if (i < 7.5) return vec2(-2.0, 0.0); return vec2(1.0, -1.0);
}
void eggs(inout vec3 col, vec2 cell) {
    if (egg.z < 0.5) return;
    vec3 cg = hx(207.0, 227.0, 192.0);
    vec3 gel = mix(R3, cg, 0.30); vec3 gelo = mix(R2, cg, 0.18);
    vec2 c0 = floor(egg.xy);
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        if (fi < egg.z) {
            vec2 e = c0 + site(fi);
            vec2 d = cell - e;
            if (d == vec2(0.0, 0.0) || d == vec2(-1.0, 0.0) || d == vec2(0.0, -1.0)) col = gel;
            else if (d == vec2(1.0, 0.0) || d == vec2(0.0, 1.0) || d == vec2(1.0, 1.0)) col = gelo;
        }
    }
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        if (fi < egg.z && cell == c0 + site(fi)) col = hx(247.0, 236.0, 200.0);
    }
}

// ------------------------------------------------------------------ pienso, nenufares, ondas, burbujas
void grains(inout vec3 col, vec2 cell, vec4 g) {
    if (cell == floor(g.xy) + vec2(1.0, 1.0) || cell == floor(g.zw) + vec2(1.0, 1.0)) col = FON;
}
void grains2(inout vec3 col, vec2 cell, vec4 g) {
    if (cell == floor(g.xy) || cell == floor(g.zw)) col = vec3(0.914, 0.769, 0.416);
}

// ================================================================== ESTACIONES Y CLIMA (KOI-T1-ESTACIONES-20261206)
// Todo va por uniformes que cambian muy rara vez (hie, est, amb, amb2) y por la deriva acumulada del viento (ven.xy, a pasos del agua);
// nada pide mas fps. Cada pieza empieza con una comprobacion de uniforme: fuera de su estacion/clima no cuesta nada.
bool eqc(vec3 a, vec3 b) { return abs(a.r - b.r) + abs(a.g - b.g) + abs(a.b - b.b) < 0.004; }
// indice del color en la rampa del agua: 0..7, -1 = fondo, -2 = no es agua (pez, hoja, sprite)
float idxAgua(vec3 c) {
    if (eqc(c, R0)) return 0.0; if (eqc(c, R1)) return 1.0; if (eqc(c, R2)) return 2.0; if (eqc(c, R3)) return 3.0;
    if (eqc(c, R4)) return 4.0; if (eqc(c, R5)) return 5.0; if (eqc(c, R6)) return 6.0; if (eqc(c, R7)) return 7.0;
    if (eqc(c, FON)) return -1.0;
    return -2.0;
}
// baja un peldano la rampa de 8 tonos (nube_b / hielo: la tabla `baja` de final.py)
vec3 bajaPaso(vec3 c) {
    float i = idxAgua(c);
    if (i < -1.5) return c;
    if (i < -0.5) return FON;
    if (i < 0.5) return mix(R0, FON, 0.5); if (i < 1.5) return R0; if (i < 2.5) return R1; if (i < 3.5) return R2;
    if (i < 4.5) return R3; if (i < 5.5) return R3; if (i < 6.5) return R2; return R4;
}
vec3 subePaso(vec3 c, vec3 miga) {
    float i = idxAgua(c);
    if (i < -1.5) return c;
    if (i < -0.5) return R1;
    if (i < 1.5) return R2; if (i < 2.5) return miga;
    return c;
}

// deriva del viento de una pieza (v = factor de velocidad), envuelta en la caja (ancho + 2m, alto + 2m)
vec2 deriva(vec2 base, float v, float m) {
    vec2 caja = artSize + vec2(2.0 * m);
    vec2 p = base + ven.xy * v + vec2(m);
    return mod(p, caja) - vec2(m);
}

// ---- hojas de otono (B): arce, hoja con nervio, ginkgo; 4-5 px con su sombra (+1,+2). est.x = cuantas (0..10)
// devuelve 0 = nada, 1 = a, 2 = b, 3 = s (de la propia hoja)
float hojaIdx(float forma, vec2 o) {
    if (o.x < -0.5 || o.y < -0.5) return 0.0;
    float x = floor(o.x + 0.5), y = floor(o.y + 0.5);
    if (forma < 0.5) {              // arce 5x5
        if (y < 0.5) return x == 2.0 ? 1.0 : 0.0;
        if (y < 1.5) return x <= 4.0 ? 1.0 : 0.0;
        if (y < 2.5) return (x == 1.0 || x == 3.0) ? 1.0 : (x == 2.0 ? 2.0 : 0.0);
        if (y < 3.5) return (x == 0.0 || x == 4.0) ? 1.0 : (x == 2.0 ? 2.0 : 0.0);
        if (y < 4.5) return x == 2.0 ? 3.0 : 0.0;
        return 0.0;
    }
    if (forma < 1.5) {              // alargada con nervio 5x5
        if (y < 0.5) return (x == 3.0 || x == 4.0) ? 1.0 : 0.0;
        if (y < 1.5) return (x == 2.0 || x == 4.0) ? 1.0 : (x == 3.0 ? 2.0 : 0.0);
        if (y < 2.5) return (x == 1.0 || x == 3.0) ? 1.0 : (x == 2.0 ? 2.0 : 0.0);
        if (y < 3.5) return (x == 0.0 || x == 2.0) ? 1.0 : (x == 1.0 ? 2.0 : 0.0);
        if (y < 4.5) return x == 0.0 ? 3.0 : 0.0;
        return 0.0;
    }
    if (y < 0.5) return x <= 3.0 ? 1.0 : 0.0;   // ginkgo 4x3
    if (y < 1.5) return (x == 1.0 || x == 2.0) ? 1.0 : 0.0;
    if (y < 2.5) return x == 2.0 ? 3.0 : 0.0;
    return 0.0;
}
vec3 hojaCol(float forma, float k) {
    if (forma < 0.5) return k < 1.5 ? hx(217.0, 130.0, 43.0) : (k < 2.5 ? hx(168.0, 76.0, 28.0) : hx(122.0, 58.0, 22.0));
    if (forma < 1.5) return k < 1.5 ? hx(181.0, 84.0, 31.0) : (k < 2.5 ? hx(224.0, 138.0, 58.0) : hx(110.0, 50.0, 20.0));
    return k < 1.5 ? hx(227.0, 178.0, 60.0) : hx(154.0, 116.0, 36.0);
}
void hojasOtono(inout vec3 col, vec2 cell) {
    if (est.x < 0.5 || FLOTA) return;
    // primero las sombras de todas, luego las hojas (como hojas_otono_b por orden)
    for (int i = 0; i < 10; i++) {
        float fi = float(i);
        if (fi >= est.x - 0.5) break;
        vec2 base = vec2(6.0 + hw(fi, 1.0, 71.0) * (artSize.x - 14.0), 6.0 + hw(fi, 2.0, 71.0) * (artSize.y - 14.0));
        vec2 p = floor(deriva(base, 0.55 + 0.7 * hw(fi, 3.0, 71.0), 8.0));
        float forma = mod(fi, 3.0);
        vec2 o = cell - p;
        if (o.x > -2.0 && o.x < 8.0 && o.y > -3.0 && o.y < 9.0) {
            if (hojaIdx(forma, o - vec2(1.0, 2.0)) > 0.5 && hojaIdx(forma, o) < 0.5 && bay(cell) > 0.35) col = FON;
        }
    }
    for (int i = 0; i < 10; i++) {
        float fi = float(i);
        if (fi >= est.x - 0.5) break;
        vec2 base = vec2(6.0 + hw(fi, 1.0, 71.0) * (artSize.x - 14.0), 6.0 + hw(fi, 2.0, 71.0) * (artSize.y - 14.0));
        vec2 p = floor(deriva(base, 0.55 + 0.7 * hw(fi, 3.0, 71.0), 8.0));
        float k = hojaIdx(mod(fi, 3.0), cell - p);
        if (k > 0.5) col = sprT(hojaCol(mod(fi, 3.0), k), 0.35);
    }
}

// ---- petales de primavera (B): la mitad en dos «balsas», el resto sueltos; 2 px claro+oscuro con sombra (+1,+1). est.y = cuantos (0..16)
void petalos(inout vec3 col, vec2 cell) {
    if (est.y < 0.5 || FLOTA) return;
    vec3 claro = hx(248.0, 212.0, 222.0), oscuro = hx(229.0, 151.0, 176.0);
    for (int i = 0; i < 16; i++) {
        float fi = float(i);
        if (fi >= est.y - 0.5) break;
        vec2 base; vec2 off = vec2(0.0);
        float v = 0.45 + 0.5 * hw(fi, 3.0, 72.0);
        if (i < 10) {      // balsas: dos centros; el desplazamiento propio es fijo (no se separan)
            float b = floor(fi / 5.0);
            base = vec2(20.0 + hw(b, 1.0, 72.0) * (artSize.x - 40.0), 8.0 + hw(b, 2.0, 72.0) * (artSize.y - 18.0));
            off = floor(vec2(hw(fi, 4.0, 72.0) * 7.0 - 3.0, hw(fi, 5.0, 72.0) * 3.0 - 1.0) + 0.5);
            v = 0.55 + 0.25 * hw(b, 3.0, 72.0);
        } else base = vec2(4.0 + hw(fi, 1.0, 72.0) * (artSize.x - 9.0), 4.0 + hw(fi, 2.0, 72.0) * (artSize.y - 9.0));
        vec2 p = floor(deriva(base, v, 6.0)) + off;
        vec2 d = cell - p;
        float horiz = mod(p.x + p.y, 2.0);
        vec2 s2 = horiz > 0.5 ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
        if (d == vec2(0.0)) col = sprT(claro, 0.3);
        else if (d == s2) col = sprT(oscuro, 0.3);
        else if (d == vec2(1.0, 1.0) && bay(cell) > 0.3) col = FON;
    }
}

// ---- sombra de nube (B): lobulos que bajan un peldano la rampa; 2 px de borde tramado. amb2.x = cielo cubierto (0..1) -> 0..3 nubes
void nubes(inout vec3 col, vec2 cell) {
    if (amb2.x < 0.15) return;
    float n = amb2.x < 0.8 ? 1.0 : 2.0;
    float f = -9.0;
    for (int i = 0; i < 3; i++) {
        float fi = float(i);
        if (fi >= n) break;
        float rx = (24.0 + 8.0 * hw(fi, 1.0, 73.0)) * artSize.x / 212.0, ry = (9.0 + 3.0 * hw(fi, 2.0, 73.0)) * artSize.y / 80.0;
        vec2 base = vec2(hw(fi, 3.0, 73.0) * artSize.x, 8.0 + hw(fi, 4.0, 73.0) * (artSize.y - 16.0));
        vec2 c = deriva(base, 0.30 + 0.15 * fi, 40.0);
        float v1 = 1.0 - length(vec2((cell.x - c.x) / rx, (cell.y - c.y) / ry));
        float v3 = 1.0 - length(vec2((cell.x - (c.x + rx * 0.5)) / (rx * 0.75), (cell.y - (c.y + ry * 0.15)) / (ry * 0.75)));
        float v4 = 1.0 - length(vec2((cell.x - (c.x + rx * 0.1)) / (rx * 0.6), (cell.y - (c.y - ry * 0.5)) / (ry * 0.6)));
        float v2 = 1.0 - length(vec2((cell.x - (c.x - rx * 0.55)) / (rx * 0.7), (cell.y - (c.y + ry * 0.25)) / (ry * 0.7)));
        f = max(f, max(max(v1, v2), max(v3, v4)));
    }
    // F2: en la tablet un solo peldano no se veia; el corazon de la nube baja dos (el borde sigue tramado a un peldano)
    float e = f + (bay(cell) - 0.5) * 0.25;
    if (e > 0.0) {
        vec3 c1 = bajaPaso(col);
        if (e > 0.20) c1 = bajaPaso(c1);
        col = mix(col, c1, 1.0 - 0.6 * WN);
    }
}

// ---- orilla seca (B): franja de arena con borde ondulado, barro donde toca el agua, guijarros. est.z = alto (0..3)
void orillaSeca(inout vec3 col, vec2 cell) {
    float alto = floor(est.z + 0.5);
    if (alto < 0.5) return;
    float top = artSize.y - alto - floor(sin(cell.x * 0.15) * 0.9 + sin(cell.x * 0.37 + 1.0) * 0.6 + 0.5);
    if (cell.y < top - 1.5) return;
    vec3 arena = hx(179.0, 167.0, 140.0), arenaO = hx(138.0, 127.0, 106.0), arenaC = hx(210.0, 199.0, 168.0), barro = hx(97.0, 86.0, 69.0);
    if (cell.y < top - 0.5) { if (bay(cell) > 0.5) col = FON; return; }
    vec3 c = cell.y < top + 0.5 ? barro : arena;
    float hh = hw(cell.x, cell.y, 8.0);
    if (cell.y > top + 0.5 && hh < 0.22) c = arenaO; else if (cell.y > top + 0.5 && hh < 0.30) c = arenaC;
    col = sprT(c, 0.25);
    CAMINO = true;
}

// ---- hielo C: campo s = G*alcance + base - d_orilla; placas = celdas de Voronoi de 6,5 px; finas -> azules -> viejas con nieve
const vec3 NIEVE = vec3(0.941, 0.973, 0.984);
const vec3 HIELO_G = vec3(0.839, 0.922, 0.945);
const vec3 HIELO_F = vec3(0.659, 0.812, 0.863);
const vec3 HIELO_S = vec3(0.498, 0.671, 0.761);
const vec3 BRAZO = vec3(0.737, 0.839, 0.878);
const vec3 CANTO = vec3(1.0, 0.949, 0.878);
const float SEMH = 11.0;
float dOrilla(vec2 p) {
    float dx = min(p.x, artSize.x - p.x), dy = min(p.y, artSize.y - p.y);
    if (dx < 9.0 && dy < 9.0) return 9.0 - length(vec2(9.0 - dx, 9.0 - dy));
    return min(dx, dy);
}
float alcance(vec2 p) {
    return 20.0 * pow(ruido(p.x / 22.0 + 3.1, p.y / 22.0 + 7.7, SEMH), 1.5) + 3.0 * ruido(p.x / 7.0, p.y / 7.0, SEMH + 9.0) - 5.0;
}
float campoH(vec2 p) { return hie.x * alcance(p) + hie.y - dOrilla(p); }
// las dos celdas mas cercanas: d1, d2, y de la 1.a (cx, cy, px, py) y de la 2.a (cx, cy)
void celdas(vec2 q, float s, float cel, out float d1, out float d2, out vec4 c1, out vec2 c2) {
    float gx = floor(q.x / cel), gy = floor(q.y / cel);
    d1 = 1.0e9; d2 = 1.0e9; c1 = vec4(0.0); c2 = vec2(0.0);
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            float cx = gx + float(i), cy = gy + float(j);
            vec2 pp = vec2((cx + 0.08 + 0.84 * hw(cx, cy, s + 1.0)) * cel, (cy + 0.08 + 0.84 * hw(cx, cy, s + 2.0)) * cel);
            float d = length(q - pp);
            if (d < d1) { d2 = d1; c2 = c1.xy; d1 = d; c1 = vec4(cx, cy, pp); }
            else if (d < d2) { d2 = d; c2 = vec2(cx, cy); }
        }
    }
}
// zona: 0 agua, 1 fino, 2 hielo, 3 grueso. tipo: 0 nada, 1 canal, 2 brillo, 3 grieta, 4 tempano
float zonaH(vec2 pix, bool conTipo, out float tipo) {
    pix = clamp(pix, vec2(0.0), artSize - 1.0);
    vec2 q = pix + 0.5;
    float d1, d2; vec4 c1; vec2 c2;
    celdas(q, SEMH, 6.5, d1, d2, c1, c2);
    vec2 p2 = vec2((c2.x + 0.08 + 0.84 * hw(c2.x, c2.y, SEMH + 1.0)) * 6.5, (c2.y + 0.08 + 0.84 * hw(c2.x, c2.y, SEMH + 2.0)) * 6.5);
    float s1 = campoH(c1.zw), s2 = campoH(p2);
    tipo = 0.0;
    float z = 0.0;
    float junta = d2 - d1;
    if (s1 > 0.0) {
        if (s1 <= 3.0) z = 1.0;
        else {
            float sp = campoH(q);
            z = (sp + 1.2 * ruido(q.x / 3.5, q.y / 3.5, SEMH + 5.0) > 12.0) ? 3.0 : 2.0;
        }
        if (z < 1.5 && junta < 0.75) {
            if (s2 <= 0.0 && junta < 0.35) z = 0.0;
            else if (s2 > 0.0 && s2 <= 3.0 && hw(min(c1.x * 131.0 + c1.y, c2.x * 131.0 + c2.y), max(c1.x * 131.0 + c1.y, c2.x * 131.0 + c2.y), 4.0) < 0.5) tipo = 1.0;
        }
        if (z > 0.5 && z < 1.5 && tipo < 0.5 && conTipo) {
            float ux = floor(q.x - c1.z), uy = floor(q.y - c1.w);
            if (ux + uy == -2.0 && ux >= -2.0 && ux <= 0.0 && hw(c1.x, c1.y, SEMH + 15.0) < 0.7) tipo = 2.0;
        }
        if (z > 1.5 && conTipo) {
            float e1, e2; vec4 g1; vec2 g2;
            celdas(q, SEMH + 40.0, 13.0, e1, e2, g1, g2);
            float j1 = g1.x * 131.0 + g1.y, j2 = g2.x * 131.0 + g2.y;
            if (e2 - e1 < 0.62 && hw(min(j1, j2), max(j1, j2), 6.0) < 0.62) tipo = 3.0;
        }
    } else if (s1 > -5.0 && s1 < -1.5 && hw(c1.x, c1.y, SEMH + 7.0) < 0.22) {
        if (d2 - d1 > 2.8 && d1 < 6.5 * 0.40) { z = 1.0; tipo = 4.0; }
    }
    return z;
}
float zH(vec2 p) { float t; return zonaH(p, false, t); }

// lo que se ve A TRAVES del hielo: mezclas fijas + tramado Bayer fijo (sin transparencia)
vec3 bajoHielo(vec3 c, vec2 cell, float zona, vec3 base) {
    float i = idxAgua(c);
    if (zona < 1.5) {
        if (i > -0.5 && i < 2.5) return base;
        if (i > 2.5) return mix(mix(R2, HIELO_F, 0.45), HIELO_F, 0.30);
        if (i < -0.5 && i > -1.5) return mix(mix(R2, HIELO_F, 0.45), R0, 0.30);
        return bay(cell) > 0.5 ? mix(c, base, 0.30) : mix(c, base, 0.62);
    }
    if (zona < 2.5 && i < -1.5) return bay(cell) > 0.5 ? mix(c, base, 0.60) : mix(c, base, 0.85);
    return base;
}
void hieloC(inout vec3 col, vec2 cell) {
    if (hie.w < 1.5 || FLOTA || CAMINO) return;
    float tipo;
    float z = zonaH(cell, true, tipo);
    float zl = zH(cell - vec2(1.0, 0.0)), zu = zH(cell - vec2(0.0, 1.0)), zr = zH(cell + vec2(1.0, 0.0)), zd = zH(cell + vec2(0.0, 1.0));
    float luz = min(zl, zu), som = min(zr, zd);
    vec3 c0 = col;
    float ia = idxAgua(c0);
    bool esAgua = ia > -1.5;
    vec3 fino = mix(R2, HIELO_F, 0.45);
    vec3 fsom = mix(fino, R0, 0.30);
    vec3 miga = mix(R4, HIELO_F, 0.55);
    if (z < 0.5) {
        if (max(zl, zu) > 0.5) col = bajaPaso(c0);
        else if (max(zr, zd) > 1.5) col = subePaso(c0, miga);
        return;
    }
    if (z < 1.5) {
        vec3 base = tipo > 3.5 ? mix(R2, HIELO_F, 0.61) : fino;
        vec3 c = bajoHielo(c0, cell, 1.0, base);
        if (tipo > 0.5 && tipo < 1.5) { if (esAgua) c = mix(R0, HIELO_F, 0.12); }
        else if (luz < 0.5 && (esAgua || bay(cell) < 0.5)) c = HIELO_G;
        else if (tipo > 1.5 && tipo < 2.5 && esAgua && som > 0.5) c = HIELO_F;
        else if (max(zl, zu) > 1.5 && esAgua) c = fsom;
        col = c;
        return;
    }
    if (z < 2.5) {
        vec3 c = bajoHielo(c0, cell, 2.0, HIELO_F);
        if (tipo > 2.5) c = mix(R2, HIELO_F, 0.50);
        else if (luz < 1.5) c = CANTO;
        else if (som < 0.5) c = HIELO_S;
        else if (!esAgua) { }
        else {
            if (mod(cell.x + cell.y + 5.0 * ruido(cell.x / 9.0, cell.y / 9.0, SEMH + 50.0), 16.0) < 4.2) c = mix(HIELO_F, HIELO_G, 0.45);
            float bx = floor(cell.x / 17.0), by = floor(cell.y / 11.0);
            float gx = bx * 17.0 + 4.0 + floor(hw(bx, by, SEMH + 21.0) * 9.0), gy = by * 11.0 + 3.0 + floor(hw(bx, by, SEMH + 22.0) * 5.0);
            if (cell.x + cell.y == gx + gy && abs(cell.x - gx) <= 2.0) c = NIEVE;
            else if (cell.x + cell.y == gx + gy + 3.0 && cell.x - gx >= 1.0 && cell.x - gx <= 2.0) c = NIEVE;
            else if (hw(cell.x, cell.y, SEMH + 12.0) < 0.012) c = NIEVE;
        }
        col = c;
        return;
    }
    vec3 c = HIELO_G;
    if (luz < 2.5) c = CANTO;
    else if (som < 2.5) c = HIELO_F;
    else if (ruido(cell.x / 6.0 + cell.y / 11.0, cell.y / 4.0, SEMH + 31.0) > 0.47) c = NIEVE;
    else if (tipo > 2.5) c = HIELO_F;
    col = c;
}

// grado 1: escarcha fina en las cuatro esquinas (costra blanca que se afila hasta puntos sueltos; sin las agujas ni el helecho de la maqueta)
void escarchaEsquinas(inout vec3 col, vec2 cell) {
    if (hie.w < 0.5 || hie.w > 1.5 || FLOTA || CAMINO) return;
    for (int q = 0; q < 4; q++) {
        float fq = float(q);
        float der = mod(fq, 2.0), aba = floor(fq / 2.0);
        float k = fq < 0.5 ? 1.0 : (fq < 1.5 ? 0.7 : (fq < 2.5 ? 0.85 : 1.1));
        float Lh = 34.0 * k, Lv = 20.0 * k;
        float i = der > 0.5 ? artSize.x - 1.0 - cell.x : cell.x;
        float j = aba > 0.5 ? artSize.y - 1.0 - cell.y : cell.y;
        if (i > Lh + 2.0 || j > Lv + 2.0) continue;
        float gh = 4.4 * k * pow(max(0.0, 1.0 - i / Lh), 1.5);
        float gv = 4.4 * k * pow(max(0.0, 1.0 - j / Lv), 1.5);
        float r1 = 0.8 * (ruido(i / 2.5, fq * 9.1, 2.0) - 0.5), r2 = 0.8 * (ruido(fq * 7.7, j / 2.5, 3.0) - 0.5);
        float red = (i < 7.0 * k && j < 7.0 * k) ? length(vec2(7.0 * k - i - 0.5, 7.0 * k - j - 0.5)) - 5.6 * k : -9.0;
        float e = max(max(gh + r1 - j - 0.5, gv + r2 - i - 0.5), red);
        if (e > 1.9) col = hw(i, j, 2.0 + fq) < 0.8 ? NIEVE : HIELO_G;
        else if (e > 0.9) col = mod(i + j, 2.0) < 0.5 ? HIELO_G : HIELO_F;
        else if (e > 0.0) col = bajoHielo(col, cell, 1.0, mix(R2, HIELO_F, 0.45));
    }
}

// escarcha sobre un nenufar (escarcha_hoja): costra continua en el borde que mira a la luz, velo menta, venas y cristales
void escarchaHoja(inout vec3 col, vec2 d, float r) {
    if (hie.w < 0.5) return;
    float f = hie.z;
    vec3 menta = mix(vec3(0.310, 0.541, 0.290), HIELO_G, 0.55);
    float d2 = dot(d, d);
    float cara = -(d.x + d.y) / (r * 1.4142);
    float lim = 0.62 - 0.62 * f;
    vec3 c = mix(col, hx(159.0, 196.0, 207.0), min(0.26, 0.16 * f));
    if (d2 > (r - 1.0) * (r - 1.0) + 1.0 && cara > lim) c = mod(d.x - d.y, 2.0) < 0.5 ? NIEVE : HIELO_G;
    else if (d2 > (r - 2.0) * (r - 2.0) && cara > lim + 0.12 && (mod(d.x + 2.0 * d.y, 3.0) > 0.5 || f > 1.3)) c = menta;
    else if ((d.x == 0.0 && d.y < -1.0) || (d.y == 0.0 && d.x < -1.0)) c = menta;
    else if (d2 <= (r - 3.0) * (r - 3.0) && hw(d.x, d.y, 3.0) < 0.05 * f) c = NIEVE;
    col = c;
}

// copos (nieva): 3-4 s de caida a tres alturas (cruz de 5 px / 2 px / 1 px, con su sombra que se acerca); se posan en hielo y hojas.
// Con el reloj lento del agua: cada copo tiene su fase; los posados son fijos (hash) sobre lo que ya es hielo o hoja.
void copos(inout vec3 col, vec2 cell) {
    if (est.w < 0.5) return;
    for (int i = 0; i < 28; i++) {
        float fi = float(i);
        float ciclo = 3.5 + 1.0 * hw(fi, 1.0, 81.0);
        float ph = fract((time + hw(fi, 2.0, 81.0) * ciclo) / ciclo);          // 0 = recien entra (alto) .. 1 = a punto de posarse
        float vez = floor((time + hw(fi, 2.0, 81.0) * ciclo) / ciclo);
        vec2 b0 = vec2(hw(fi, vez, 82.0) * artSize.x, hw(fi, vez, 83.0) * (artSize.y - 6.0));
        vec2 p = floor(b0 + vec2((ven.w + 0.5) * ph * ciclo, ph * 6.0));
        float alt = 1.0 - ph;
        vec2 d = cell - p;
        if (abs(d.x) > 6.0 || abs(d.y) > 7.0) continue;
        if (alt > 0.66) {
            if (d == vec2(3.0, 5.0) || d == vec2(4.0, 5.0)) col = bajaPaso(col);
            else if (d == vec2(0.0)) col = NIEVE;
            else if (abs(d.x) + abs(d.y) == 1.0) col = BRAZO;
        } else if (alt > 0.33) {
            if (d == vec2(2.0, 3.0)) col = bajaPaso(col);
            else if (d == vec2(0.0)) col = NIEVE;
            else if (d == vec2(1.0, 0.0)) col = BRAZO;
        } else {
            if (d == vec2(1.0, 1.0)) col = bajaPaso(col);
            else if (d == vec2(0.0)) col = NIEVE;
        }
    }
}
// copos ya posados: puntos de nieve fijos sobre hielo o escarcha (hash por celda de 11x7)
void nieveQuieta(inout vec3 col, vec2 cell) {
    if (est.w < 0.5 || hie.w < 1.5) return;
    vec2 g = floor(cell / vec2(11.0, 7.0));
    vec2 q = g * vec2(11.0, 7.0) + floor(vec2(hw(g.x, g.y, 84.0) * 11.0, hw(g.x, g.y, 85.0) * 7.0));
    if (cell == q && hw(g.x, g.y, 86.0) < 0.55 && zH(cell) > 1.5) col = NIEVE;
}

// ---- niebla C: ultima pasada, 5 jirones (lente alargada + lobulo + hilacha, hebras muy estiradas); 4 mezclas fijas con tramado Bayer fijo
float lenteN(float dx, float dy, float lh, float hh) {
    float u = dx / lh, w = dy / hh;
    return 1.0 - pow(abs(u), u < 0.0 ? 1.4 : 2.6) - w * w;
}
float espesorN(vec2 p, float i, float fuerza) {
    // jiron i: (cx, cy, medio largo, medio alto, px/s, semilla) de J_ESCENA, escalados al lienzo
    float sx = artSize.x / 212.0, sy = artSize.y / 80.0;
    float cx0, cy0, lh, hh, vel, sem;
    if (i < 0.5) { cx0 = 40.0; cy0 = 14.0; lh = 44.0; hh = 6.0; vel = 0.66; sem = 1.0; }
    else if (i < 1.5) { cx0 = 150.0; cy0 = 22.0; lh = 52.0; hh = 7.0; vel = 0.5; sem = 2.0; }
    else if (i < 2.5) { cx0 = 70.0; cy0 = 50.0; lh = 38.0; hh = 5.0; vel = 0.8; sem = 3.0; }
    else if (i < 3.5) { cx0 = 170.0; cy0 = 66.0; lh = 46.0; hh = 6.0; vel = 0.6; sem = 4.0; }
    else { cx0 = 10.0; cy0 = 70.0; lh = 30.0; hh = 4.5; vel = 0.7; sem = 5.0; }
    // F2 (DISENO §9 «mas ralos y alargados»): cada jiron 1,4 veces mas largo y 0,65 veces mas bajo que en la maqueta C
    cx0 *= sx; cy0 *= sy; lh *= sx * 1.4; hh *= sy * 0.65;
    float lim = lh * 1.6;
    float cx = mod(cx0 + floor(time * vel) + lim, artSize.x + 2.0 * lim) - lim;
    float dx = p.x - cx;
    if (abs(dx) > lim) return -9.0;
    if (abs(p.y - cy0) > hh * 3.0) return -9.0;
    hh = hh * (0.40 + 0.60 * fuerza);
    float dy = p.y - cy0 - (ruido(dx / 22.0, sem * 3.1, sem + 40.0) - 0.5) * hh * 1.2;
    float h1 = hw(sem, 1.0, 91.0), h2 = hw(sem, 2.0, 91.0), h3 = hw(sem, 3.0, 91.0);
    float lado = h1 < 0.5 ? 1.0 : -1.0;
    float e = lenteN(dx, dy, lh, hh);
    e = max(e, lenteN(dx + (0.30 + 0.25 * h2) * lh, dy - lado * hh * (0.85 + 0.3 * h3), lh * 0.62, hh * 0.60) * 0.80);
    e = max(e, lenteN(dx - (0.35 + 0.30 * h3) * lh, dy + lado * hh * (1.05 + 0.3 * h2), lh * 0.48, hh * 0.40) * 0.62);
    float hebra = ruido((dx - floor(time * 0.35)) / 12.0, p.y / 2.0, sem + 7.0);
    float cola = max(0.0, -dx / lh);
    return e + (hebra - 0.5) * 0.70 * (1.25 - 0.5 * max(e, 0.0)) * (1.0 + 0.8 * cola) - pow(1.0 - fuerza, 1.5) * 1.5 - 0.14;   // F2: hebras mas marcadas y menos velo (ralo)
}
float campoN(vec2 p, float fuerza) {
    float m = -9.0;
    for (int i = 0; i < 5; i++) m = max(m, espesorN(p, float(i), fuerza));
    return m;
}
void niebla(inout vec3 col, vec2 cell) {
    float fuerza = amb2.y;
    if (fuerza < 0.02) return;
    vec2 p = cell + 0.5;
    float v = campoN(p, fuerza);
    float b = bay(cell) - 0.5;
    if (v + b * 0.22 < 0.0) return;
    float vb = v + b * 0.12;
    float n = vb < 0.30 ? 0.0 : (vb < 0.60 ? 1.0 : 2.0);
    if (n > 1.5) {
        float veta = ruido((cell.x - floor(time * 0.66)) / 9.0, cell.y / 1.15, 77.0);
        if (v + (v - campoN(p + vec2(1.0, 2.0), fuerza)) * 0.6 + (veta - 0.5) * 1.3 > 0.78) n = 3.0;
    }
    vec3 nc = n < 0.5 ? hx(143.0, 170.0, 187.0) : (n < 1.5 ? hx(191.0, 209.0, 218.0) : (n < 2.5 ? hx(223.0, 233.0, 236.0) : mix(hx(251.0, 240.0, 216.0), R6, 0.45 * ven.z)));
    // F7: de noche la niebla es gris de luna (entre R3 y R6 del agua de noche) y casi entera: antes era la de dia al 30 % y no se leia
    vec3 nn = n < 0.5 ? hx(58.0, 80.0, 102.0) : (n < 1.5 ? hx(84.0, 106.0, 128.0) : (n < 2.5 ? hx(116.0, 136.0, 156.0) : hx(150.0, 168.0, 186.0)));
    float mz = n < 0.5 ? 0.32 : (n < 1.5 ? 0.50 : (n < 2.5 ? 0.66 : 0.80));
    col = mix(col, mix(nc, nn, WN), mz * (1.0 - 0.15 * WN));
}


bool enHoja(vec2 d, float r) {
    if (dot(d, d) > r * r + 1.0) return false;
    return !(d.x > 0.5 && d.y > 0.5 && abs(d.y - d.x * 0.8) < 0.5 + d.x * 0.12);
}
void lilyShadow(inout vec3 col, vec2 cell, vec2 c, float r) {
    vec2 d = cell - c - vec2(2.0, 3.0);
    if (dot(d, d) <= r * r + 1.0 && bay(cell) > 0.4) col = FON;
}
void lilyLeaf(inout vec3 col, vec2 cell, vec2 c, float r) {
    vec2 d = cell - c;
    float d2 = dot(d, d);
    float dx = d.x; float dy = d.y;
    if (d2 > r * r + 1.0) return;
    if (dx > 0.5 && dy > 0.5 && abs(dy - dx * 0.8) < 0.5 + dx * 0.12) return;
    vec3 hoja = vec3(0.310, 0.541, 0.290);
    vec3 osc = vec3(0.208, 0.392, 0.227);
    vec3 cl = hoja;
    if (d2 > (r - 1.0) * (r - 1.0) && dy + dx > 0.0) cl = osc;
    if (d2 > (r - 2.0) * (r - 2.0) && d2 <= (r - 1.0) * (r - 1.0) && dx + dy < -r * 0.6) cl = vec3(0.498, 0.722, 0.416);
    if ((abs(dx) < 0.5 && dy < -1.5) || (abs(dy) < 0.5 && dx < -1.5) || (abs(dx + dy) < 0.5 && dx > 1.5)) cl = mix(hoja, osc, 0.5);
    col = mix(cl, R2, NF * 0.4);
    FLOTA = true;
    if (hie.w > 0.5) escarchaHoja(col, d, r);
}

vec4 lotoSp(float e) {
    if (e < 0.5) return SP_LOTO_CAPULLO; if (e < 1.5) return SP_LOTO_ABRE1; if (e < 2.5) return SP_LOTO_ABRE2;
    if (e < 3.5) return SP_LOTO_ABIERTA; return SP_LOTO_CERRADA;
}
// loto sobre la hoja: sombra de contacto solo en la hoja + sprite + destello
void lotoHoja(inout vec3 col, vec2 cell, vec2 centro, float e, float dest) {
    vec4 sp = lotoSp(e);
    vec2 pos = centro - vec2(4.0, 4.0);
    if (FLOTA && sa(sp, pos, cell - vec2(1.0)) > 0.5 && sa(sp, pos, cell) < 0.5) col = mix(col, vec3(0.0), 0.38);
    vec4 t = spr(sp, pos, cell);
    if (t.a > 0.5) col = sprT(t.rgb, 0.3);
    if (e > 2.5 && e < 3.5 && dest > 0.5) {
        vec2 o = cell - pos;
        if (o == vec2(1.0, 2.0)) col = BLANCO;
        else if (dest > 1.5 && dest < 2.5 && (o == vec2(1.0, 1.0) || o == vec2(0.0, 2.0) || o == vec2(2.0, 2.0) || o == vec2(1.0, 3.0))) col = mix(col, BLANCO, 0.6);
    }
}
// hoja que queda del loto de recuerdo los dos ultimos dias (F2, D2): disco que amarillea y encoge (r 3 -> 1), sombra tramada en el fondo
void hojaMarchita(inout vec3 col, vec2 cell, vec2 c, float r) {
    if (r < 0.75) return;
    vec2 d = cell - c;
    float d2 = dot(d, d), rr = r * r + 0.5;
    vec2 ds = d - vec2(1.0, 2.0);
    if (d2 > rr) { if (!FLOTA && dot(ds, ds) <= rr && bay(cell) > 0.4) col = FON; return; }
    vec3 hoja = mix(vec3(0.310, 0.541, 0.290), hx(184.0, 164.0, 82.0), 0.55);
    vec3 osc = mix(vec3(0.208, 0.392, 0.227), hx(122.0, 98.0, 48.0), 0.55);
    col = sprT((d.x + d.y > 0.0 && d2 > (r - 1.0) * (r - 1.0)) ? osc : hoja, 0.4);
}
// loto de recuerdo, solo en el agua. l.w = marchito (koi.js, D2): 0 fresco; 0-1 la flor se cierra y se apaga; 1-3 sin flor, la hoja encoge
void lotoAgua(inout vec3 col, vec2 cell, vec4 l) {
    if (l.z < -0.5) return;
    if (abs(cell.x - l.x) > 9.0 || abs(cell.y - l.y) > 9.0) return;
    if (l.w >= 1.0) { hojaMarchita(col, cell, floor(l.xy), 3.0 - (l.w - 1.0)); return; }
    float e = l.z < 0.34 ? 0.0 : (l.z < 0.6 ? 1.0 : (l.z < 0.85 ? 2.0 : 3.0));
    if (WN > 0.6 || l.w > 0.0) e = 4.0;
    vec4 sp = lotoSp(e);
    vec2 pos = floor(l.xy) - vec2(4.0, 4.0);
    float a0 = sa(sp, pos, cell);
    if (!FLOTA && a0 < 0.5 && bay(cell) > 0.5 && sa(sp, pos, cell - vec2(2.0, 3.0)) > 0.5) col = FON;
    if (a0 < 0.5 && sa(sp, pos, cell - vec2(1.0)) > 0.5) col = mix(col, vec3(0.0), 0.42);
    if (a0 < 0.5 && sa(sp, pos, cell - vec2(0.0, 1.0)) > 0.5) col = mix(R1, mix(hx(212.0, 112.0, 143.0), R2, NF * 0.3), 0.40);
    vec4 t = spr(sp, pos, cell);
    if (t.a > 0.5) col = sprT(l.w > 0.0 ? mix(gris(t.rgb, 0.5 * l.w), hx(146.0, 108.0, 74.0), 0.55 * l.w) : t.rgb, 0.3);
}

vec4 ranaSp(float p, out float oy) {
    oy = 0.0;
    if (p < 0.5) return SP_RANA_SENTADA;
    if (p < 1.5) return SP_RANA_PARPADEO;
    if (p < 2.5) { oy = -1.0; return SP_RANA_CROA1; }
    if (p < 3.5) { oy = -3.0; return SP_RANA_CROA2; }
    oy = 2.0; return SP_RANA_PREPARA;
}
void rana(inout vec3 col, vec2 cell) {
    if (lil3.z > 4.5) return;      // T2: pose 5 = no hay rana en la hoja (ausente, en el aire o en el agua)
    float oy;
    vec4 sp = ranaSp(lil3.z, oy);
    vec2 pos = lil3.xy + vec2(-6.0, -4.0 + oy);
    if (abs(cell.x - lil3.x) > 14.0 || abs(cell.y - lil3.y) > 14.0) return;
    if (sa(sp, pos, cell - vec2(1.0)) > 0.5 && sa(sp, pos, cell) < 0.5) {
        if (enHoja(cell - lil3.xy, 8.0)) col = mix(vec3(0.165, 0.322, 0.188), R2, NF * 0.4);
        else if (bay(cell) > 0.5) col = FON;
    }
    vec4 t = spr(sp, pos, cell);
    if (t.a > 0.5) col = sprT(t.rgb, 0.35);
}
void libelula(inout vec3 col, vec2 cell, vec4 lib) {
    if (lib.z < 0.5) return;
    vec2 pos = floor(lib.xy);
    if (abs(cell.x - pos.x) > 16.0 || abs(cell.y - pos.y) > 16.0) return;
    if (lib.w < 0.5 && bay(cell) > 0.5 && sa(SP_LIBELULA, pos + vec2(3.0, 5.0), cell) > 0.5) col = FON;
    vec4 t = spr(SP_LIBELULA, pos, cell);
    if (t.a > 0.5) col = sprT(t.rgb, 0.35);
}

void ring(inout vec3 col, vec2 cell, vec2 c, float r, float f) {
    vec2 d = vec2(cell.x + 0.5 - c.x, cell.y + 0.5 - c.y);
    float e = length(vec2(d.x, d.y / 0.8));
    if (e < 0.01) return;
    vec2 g = vec2(d.x, d.y / 0.64) / e;
    float hx_ = 0.5 * (abs(g.x) + abs(g.y));
    if (abs(e - r) < hx_ && bay(cell) < f) col = R6;
}
void wave(inout vec3 col, vec2 cell, vec4 o) {
    if (o.w <= 0.0) return;
    ring(col, cell, o.xy, o.z, o.w);
    if (o.z > 5.0) ring(col, cell, o.xy, o.z - 4.0, o.w * 0.7);
}
void bubble(inout vec3 col, vec2 cell, vec4 b) {
    if (b.z > 0.5 && cell == floor(b.xy)) col = vec3(0.812, 0.910, 0.937);
}
void hundimiento(inout vec3 col, vec2 cell) {
    float t = hun.z;
    if (t < 0.0) return;
    if (t >= 5.0 && t < 8.6) { float k = (t - 5.0) / 3.6; ring(col, cell, hun.xy, 9.5 + 10.0 * k, 1.15 * (1.0 - k * k)); }
    vec4 B0 = vec4(2.2, 4.0, -2.0, 1.0); vec4 B1 = vec4(5.4, -4.0, -3.0, 1.6); vec4 B2 = vec4(6.8, -9.0, 3.0, 1.6); vec4 B3 = vec4(8.2, -3.0, 2.0, 1.6);
    float k = (t - B0.x) / B0.w; if (k >= 0.0 && k < 1.0 && cell == floor(hun.xy + B0.yz + vec2(0.0, -6.0 * k))) col = vec3(0.812, 0.910, 0.937);
    k = (t - B1.x) / B1.w; if (k >= 0.0 && k < 1.0 && cell == floor(hun.xy + B1.yz + vec2(0.0, -6.0 * k))) col = vec3(0.812, 0.910, 0.937);
    k = (t - B2.x) / B2.w; if (k >= 0.0 && k < 1.0 && cell == floor(hun.xy + B2.yz + vec2(0.0, -6.0 * k))) col = vec3(0.812, 0.910, 0.937);
    k = (t - B3.x) / B3.w; if (k >= 0.0 && k < 1.0 && cell == floor(hun.xy + B3.yz + vec2(0.0, -6.0 * k))) col = vec3(0.812, 0.910, 0.937);
}
void brillo(inout vec3 col, vec2 cell, vec4 b) {
    if (b.w < 0.5) return;
    float e = b.z;
    if (e > 1.2) return;
    vec2 d = abs(cell - floor(b.xy));
    float cruz = (e > 0.3 && e < 0.9) ? 1.0 : 0.0;
    if ((d.x + d.y < 0.5) || (cruz > 0.5 && d.x + d.y < 1.5)) col = mix(col, hx(255.0, 244.0, 200.0), d.x + d.y < 0.5 ? 1.0 : 0.6);
}

// ------------------------------------------------------------------ F2: lluvia (anillos de gotas) y crestas de viento, en la superficie
// lluvia (DISENO §2 y §9; F7, diseno del dueno): muchas gotas pequenas y al azar. Celdas de 12x9 px; cada celda tira un dado por ciclo de
// 4 pasos del agua (1 s) con un desfase propio, asi que no laten juntas. Una gota vive 2 o 3 pasos (0,5-0,75 s): un punto claro y luego un
// anillo achatado de radio 1 -> 2 (o 2 -> 3) que se trama al irse; un tercio son solo el punto (1 px). Densidad: llu.x (llovizna 0,3 <
// lluvia 0,6 < fuerte 0,9 < tormenta 1). Nunca sobre los nenufares (FLOTA). Una sola celda por pixel: cabe en la calma.
void lluvia(inout vec3 col, vec2 cell) {
    if (llu.x < 0.01 || FLOTA) return;
    vec2 tam = vec2(12.0, 9.0);
    vec2 g = floor(cell / tam);
    float k = floor(time * 4.0 + 0.5) + floor(hw(g.x, g.y, 61.0) * 4.0);
    float vez = floor(k / 4.0), f = mod(k, 4.0);
    float h = hw(g.x + 17.0 * vez, g.y - 5.0 * vez, 62.0);
    float p = 0.06 + 0.62 * llu.x;
    if (h > p) return;
    float hv = h / p;                                         // 0..1 dentro de la gota: tipo, vida y radio
    float vida = hv < 0.33 ? 1.0 : (hv < 0.66 ? 2.0 : 3.0);   // solo punto / anillo corto / anillo largo
    if (f > vida - 0.5) return;
    vec2 c = g * tam + vec2(3.0, 3.0) + floor(vec2(hw(g.x + 31.0 * vez, g.y, 63.0) * (tam.x - 6.0), hw(g.x + 31.0 * vez, g.y, 64.0) * (tam.y - 6.0)));
    vec2 d = cell - c;
    if (abs(d.x) > 3.5 || abs(d.y) > 3.5) return;
    if (f < 0.5) { if (d == vec2(0.0)) col = R7; return; }   // el punto claro de la gota (1 px)
    float r0 = mod(floor(hv * 7.0), 2.0) + 1.0;               // radio 1 o 2 al primer paso, +1 al segundo (max 3)
    float r = r0 + (f - 1.0);
    ring(col, cell, c + 0.5, r, f < 1.5 ? 0.9 : 0.45);
}
// crestas (DISENO §9, viento > 40 km/h): rayitas claras de 2 px que salen, brillan y se deshacen en 1,5 s, en celdas de 16x9 px que derivan
// con el viento (ven.xy); llu.z = cuantas (0,3 a 40 km/h .. 1 a 70 km/h). F7: la rayita va de traves al viento (perpendicular a donde
// sopla, 8 rumbos: llu.w = dx + 1 + 3 (dy + 1) del paso a sotavento) y el agua de sotavento baja dos peldanos (se lee como ola).
void crestas(inout vec3 col, vec2 cell) {
    if (llu.z < 0.01 || FLOTA) return;
    vec2 tam = vec2(16.0, 9.0);
    vec2 q = cell - floor(ven.xy * 1.3);
    vec2 g = floor(q / tam);
    float k = floor(time * 4.0 + 0.5) + floor(hw(g.x, g.y, 66.0) * 12.0);
    float vez = floor(k / 12.0), f = mod(k, 12.0);
    if (f > 5.5) return;
    if (hw(g.x + 7.0 * vez, g.y, 67.0) > 0.12 + 0.43 * llu.z) return;
    vec2 c = g * tam + vec2(3.0) + floor(vec2(hw(g.x + 7.0 * vez, g.y, 68.0) * (tam.x - 6.0), hw(g.x + 7.0 * vez, g.y, 69.0) * (tam.y - 6.0)));
    vec2 dn = vec2(mod(llu.w, 3.0) - 1.0, floor(llu.w / 3.0) - 1.0);      // un paso a sotavento
    if (dn == vec2(0.0)) dn = vec2(0.0, 1.0);
    vec2 pp = vec2(-dn.y, dn.x);                                       // de traves al viento
    vec2 d = q - c;
    bool c0 = d == vec2(0.0), c1 = d == pp;
    if (!(c0 || c1)) {
        vec2 e = d - dn;
        if ((e == vec2(0.0) || e == pp) && f > 0.5 && f < 4.5) col = bajaPaso(bajaPaso(col));
        return;
    }
    if (f < 0.5) { if (c0) col = R6; }
    else if (f < 3.5) col = R7;
    else if (f < 4.5) col = c0 ? R7 : R6;
    else if (bay(cell) > 0.5) col = R6;
}

// ------------------------------------------------------------------ luna C: su luz sobre lo cercano y su reflejo
const float R_DISCO = 5.0;
float lunaIlum() { return (1.0 - cos(6.28318 * luna.w)) * 0.5; }
float centroLuz() {
    if (abs(luna.w - 0.5) < 0.01) return 0.0;
    return (luna.w < 0.5 ? 1.0 : -1.0) * R_DISCO * (1.0 + cos(6.28318 * luna.w)) * 0.5 * 0.85;
}
vec3 lunaLuz(vec3 c, vec2 cell) {
    float f = lunaIlum();
    if (f < 0.04 || luna.z <= 0.01) return c;
    float R = 11.0 + 19.0 * f; float fuerza = (0.30 + 0.48 * f) * luna.z;
    vec2 ctr = vec2(luna.x + floor(sin(time * 0.5) + 0.5) + centroLuz(), luna.y + 1.0);
    float d = length(cell - ctr);
    if (d >= R) return c;
    float k = (1.0 - d / R); k = k * k;
    float n = clamp(floor(3.0 * k + 0.5 + (bay(cell) - 0.5) * 0.55), 0.0, 3.0);
    if (n < 0.5) return c;
    vec3 color = hx(220.0, 233.0, 255.0); vec3 borde = hx(116.0, 169.0, 242.0);
    vec3 ramp = n < 1.5 ? borde : (n < 2.5 ? mix(borde, color, 0.5) : color);
    float l = lum(c);
    float claro = clamp((l - 0.20) / 0.15, 0.0, 1.0);
    float m = min(1.0, fuerza * n / 3.0 * (0.40 + 1.25 * l));
    return mix(c, mix(ramp, color, claro), m);
}
float tajada(float dy, float paso, out float tramo, out float r) {
    float q = dy - floor(paso / 2.0);
    tramo = floor(q / 4.0); r = mod(q, 4.0);
    return r < 0.5 ? 1.0 : 0.0;
}
float discoW(float dy) {
    float i = dy + 5.0;
    return (i < 0.5 || i > 9.5) ? 5.0 : ((i < 2.5 || i > 7.5) ? 9.0 : 11.0);
}
vec3 estelaC(float i) { if (i < 0.5) return hx(211.0, 222.0, 238.0); if (i < 1.5) return hx(163.0, 185.0, 216.0); if (i < 2.5) return hx(111.0, 143.0, 184.0); return hx(74.0, 108.0, 156.0); }
vec3 lunaCol(float id) { if (id < 0.5) return hx(247.0, 249.0, 253.0); if (id < 1.5) return hx(227.0, 233.0, 242.0); if (id < 2.5) return hx(183.0, 195.0, 215.0); return hx(203.0, 212.0, 227.0); }
vec3 estrella(float i) {
    if (i < 0.5) return vec3(-7.0, -3.0, 2.0); if (i < 1.5) return vec3(-4.0, 0.0, 1.0); if (i < 2.5) return vec3(-1.0, -2.0, 2.0);
    if (i < 3.5) return vec3(2.0, 1.0, 1.0); if (i < 4.5) return vec3(6.0, -2.0, 2.0); if (i < 5.5) return vec3(4.0, 6.0, 0.0);
    return vec3(-6.0, 5.0, 1.0);
}
vec3 estrellaFina(float i) { if (i < 0.5) return vec3(6.0, -3.0, 2.0); if (i < 1.5) return vec3(7.0, 4.0, 1.0); return vec3(3.0, 8.0, 0.0); }
vec3 ecol(float m) { if (m < 0.5) return hx(95.0, 126.0, 166.0); if (m < 1.5) return hx(169.0, 190.0, 219.0); return hx(241.0, 245.0, 251.0); }

void lunaRef(inout vec3 col, vec2 cell) {
    float wn = luna.z;
    if (wn <= 0.01 || FLOTA) return;
    if (bay(cell) > wn * 1.15) return;
    float fase = luna.w;
    float paso = floor(time * 4.0 + 0.5);
    vec2 c = vec2(luna.x + floor(sin(time * 0.5) + 0.5), luna.y);
    float f = lunaIlum(); float k = cos(6.28318 * fase);
    float tr; float rq;
    if (f < 0.30) {
        float fina = f < 0.04 ? 0.0 : (fase < 0.5 ? -1.0 : 1.0);
        for (int i = 0; i < 7; i++) {
            float fi = float(i);
            vec3 s = estrella(fi);
            if (fina != 0.0) { if (fi > 2.5) continue; s = estrellaFina(fi); s.x *= fina; }
            float tit = mod(paso + fi * 3.0, 8.0);
            float on = tajada(s.y, paso, tr, rq);
            vec2 sp = vec2(c.x + s.x + on, c.y + s.y);
            if (s.z > 1.5 && tit < 3.0) {
                vec2 dd = abs(cell - sp);
                if (dd.x + dd.y > 0.5 && dd.x + dd.y < 1.5) col = hx(111.0, 141.0, 180.0);
            }
            float on2 = tajada(s.y + 2.0, paso, tr, rq);
            if (s.z > 0.5 && on2 < 0.5 && cell == vec2(c.x + s.x, sp.y + 2.0)) col = ecol(0.0);
            if (cell == sp) col = ecol(s.z < 0.5 ? 0.0 : (tit > 4.5 && tit < 5.5 ? max(0.0, s.z - 1.0) : s.z));
        }
    }
    if (f < 0.04) return;
    float engorde = 0.9 * max(0.0, 1.0 - 2.0 * f);
    float corte = mod(floor(paso / 2.0), 4.0);
    float lado = mod(floor(paso / 8.0), 2.0) > 0.5 ? 1.0 : -1.0;
    if (corte > 2.5) corte = 99.0;
    float dy = cell.y - c.y;
    if (abs(dy) <= R_DISCO + 0.1) {
        float corre = (dy > corte && corte <= 1.0) ? lado : 0.0;
        float sx = cell.x - c.x - corre;
        if (abs(dy - corte) < 0.5) sx = cell.x - c.x;
        if (abs(sx) <= R_DISCO + 0.1) {
            vec2 o = vec2(sx + 5.0, dy + 5.0);
            vec4 id = spr(SP_LUNA_ID, vec2(0.0), o + vec2(0.0));
            vec4 idt = texture(atlas, (SP_LUNA_ID.xy + o + 0.5) / vec2(128.0, 64.0));
            if (idt.a > 0.5) {
                float ch = floor(idt.r * 255.0 / 60.0 + 0.5);
                float hw_ = discoW(dy) / 2.0 - 0.1;
                float lim = k * hw_ - engorde;
                bool lit; float borde;
                if (abs(fase - 0.5) < 0.01) { lit = true; borde = 9.0; }
                else if (fase < 0.5) { lit = sx > lim; borde = sx - lim; }
                else { lit = sx < -lim; borde = -lim - sx; }
                if (lit) {
                    vec3 cc = lunaCol(ch);
                    if (f > 0.3) { if (borde < 1.0) cc = hx(169.0, 183.0, 206.0); else if (borde < 2.0 && ch < 1.5 || borde < 2.0 && ch > 2.5) cc = lunaCol(3.0); }
                    if (abs(dy - corte) < 0.5) { if (abs(sx - lado) <= 2.0) col = hx(164.0, 186.0, 217.0); }
                    else col = cc;
                }
            }
        }
    }
    // estela
    float largo = floor(3.0 + 9.0 * f + 0.5);
    float i = dy - R_DISCO;
    if (i >= 2.0 && i <= largo) {
        float tramo; float r;
        float onda = tajada(dy, paso, tramo, r);
        if (onda < 0.5) {
            float x0 = centroLuz(); float ancho0 = 1.0 + 3.4 * f;
            float u = (i - 1.0) / largo; float hwi = ancho0 * pow(1.0 - u, 0.7);
            float ld = mod(tramo, 2.0) > 0.5 ? 1.0 : -1.0;
            float n; float dx;
            if (r < 1.5) { n = floor(hwi + 0.5); dx = 0.0; }
            else if (r < 2.5) { n = floor(hwi * 0.6 - 0.2 + 0.5); dx = ld * (floor(hwi * 0.5 + 0.5) + mod(paso, 2.0)); }
            else { n = floor(hwi * 0.35 - 0.3 + 0.5); dx = -ld * floor(hwi * 0.5 + 0.5); }
            if (n >= 0.0) {
                float cor = mod(tramo, 4.0);
                float corr = cor < 0.5 ? 1.0 : (cor < 1.5 ? -1.0 : (cor < 2.5 ? 2.0 : -2.0));
                float xc = floor(x0 * (1.0 - 0.5 * u) + corr * (i > 3.0 ? f : 0.0) + 0.5) + dx;
                float sx = cell.x - c.x - xc;
                if (abs(sx) <= n + 0.1) {
                    float tono = min(3.0, floor(u * 4.6));
                    col = estelaC(min(3.0, tono + ((n >= 2.0 && abs(abs(sx) - n) < 0.5) ? 1.0 : 0.0)));
                }
            }
        }
    }
    if (f > 0.6) {
        for (int j = 0; j < 3; j++) {
            float fj = float(j);
            vec2 g = fj < 0.5 ? vec2(-7.0, 3.0) : (fj < 1.5 ? vec2(7.0, 6.0) : vec2(-5.0, 9.0));
            if (mod(paso + fj * 3.0, 8.0) < 5.0 && cell == vec2(c.x + g.x + mod(floor(paso / 2.0) + fj, 2.0), c.y + R_DISCO + g.y))
                col = estelaC(fj < 0.5 ? 2.0 : 3.0);
        }
    }
}

// ================================================================== F4: REACCIONES A LA TABLET (KOI-F4-REACCIONES-20261210)
// gota, luciernagas, anillo de la musica y farolillos C2 van en los DOS shaders (la carga, la musica y los farolillos son estados largos:
// shader de calma); los fuegos C, solo en el completo. (Una tercera variante solo para los farolillos no cabe: el widget pasaria de 1024 KiB.) Cada pieza empieza con una comprobacion de uniforme: apagada no cuesta nada.
// ---- gota de un aviso (DISENO §8.3): pixel claro, salpicadura en cruz y dos anillos pequenos (radio 2 y 4) que se apagan tramados
void gota(inout vec3 col, vec2 cell) {
    float e = got.z;
    if (e < 0.0 || abs(cell.x - got.x) > 6.0 || abs(cell.y - got.y) > 6.0) return;
    vec2 c = got.xy + 0.5;
    if (e < 0.5) {
        if (cell == got.xy) { col = hx(234.0, 246.0, 250.0); return; }
        if (e > 0.12 && e < 0.38 && abs(cell.x - got.x) + abs(cell.y - got.y) < 1.5 && bay(cell) < 0.6) col = R6;
    }
    float a = (e - 0.25) / 1.0;
    if (a >= 0.0 && a < 1.0) ring(col, cell, c, 2.0, 0.9 * (1.0 - a));
    float b = (e - 0.55) / 1.1;
    if (b >= 0.0 && b < 1.0) ring(col, cell, c, 4.0, 0.6 * (1.0 - b));
}

// ---- luciernagas B (maqueta_b.luciernaga_b): centro casi blanco, cruz amarilla, diagonales tramadas y reflejo tenue (+1, +3).
// b = 2 encendida, 1 tenue (solo el punto y media cruz tramada), 0 apagada. No tinen alrededor (ELECCION-FINAL: solo las fuentes grandes).
void luciernaga(inout vec3 col, vec2 cell, vec2 p, float b) {
    if (b < 0.5) return;
    vec2 d = cell - p;
    if (abs(d.x) > 1.5 || d.y < -1.5 || d.y > 3.5) return;
    vec3 L = hx(246.0, 229.0, 141.0);
    if (d.x > 0.5 && d.y > 2.5) { col = mix(L, R1, b > 1.5 ? 0.45 : 0.70); return; }
    float ad = abs(d.x) + abs(d.y);
    if (b > 1.5) {
        if (ad < 0.5) col = hx(255.0, 251.0, 224.0);
        else if (ad < 1.5) col = hx(230.0, 207.0, 92.0);
        else if (ad < 2.5 && abs(d.x) > 0.5 && abs(d.y) > 0.5 && bay(cell) > 0.5) col = mix(L, R1, 0.55);
    } else {
        if (ad < 0.5) col = L;
        else if (ad < 1.5 && bay(cell) > 0.5) col = mix(L, R1, 0.55);
    }
}
void luciernagas(inout vec3 col, vec2 cell) {
    if (car.y < 0.5) return;
    float c = car.z;
    luciernaga(col, cell, lu0.xy, mod(c, 3.0));
    if (car.y > 1.5) luciernaga(col, cell, lu0.zw, mod(floor(c / 3.0), 3.0));
    if (car.y > 2.5) luciernaga(col, cell, lu1.xy, floor(c / 9.0));
}

// ---- luz comun (diseno/c/luz.py: Luz.sobre + iluminar_varias). d = distancia al foco; b1, b2, b3 = color sobre agua oscura en los escalones
// 1, 2, 3; topeL = mezcla maxima sobre lo claro; realce > 0 = sobre lo claro la luz MULTIPLICA (conserva manchas). Acumula para varias luces.
void luzSobre(vec3 c0, float lm, float claro, vec2 cell, float d, float r, float fuerza, vec3 color, vec3 b1, vec3 b2, vec3 b3,
              float trama, float topeL, float realce, inout float resto, inout float suma, inout vec3 acum, inout float tope) {
    if (fuerza <= 0.0 || d >= r) return;
    float k = 1.0 - d / r; k *= k;
    float e = clamp(floor(k * 3.0 + 0.5 + (bay(cell) - 0.5) * trama), 0.0, 3.0);
    if (e < 0.5) return;
    float tp = 1.0 + (topeL - 1.0) * claro;
    float m = min(fuerza * e / 3.0 * (0.40 + 1.25 * lm), tp);
    vec3 dest = realce > 0.0 ? mix(min(vec3(1.0), c0 * color * realce), color, 0.30) : color;
    vec3 ramp = e < 1.5 ? b1 : (e < 2.5 ? b2 : b3);
    acum += mix(ramp, dest, claro) * m; suma += m; resto *= 1.0 - m; tope = max(tope, tp);
}

// ---- farolillos C2 (diseno/c/farolillos.py, modelo «de pie»): 3 faroles de papel (naranja, coral, crema) con su luz (vela r18 + charco r26,
// regla de luz.py), reflejo tembloroso bajo la balsa y llama que cambia ~3 veces por segundo (la luz respira 1 px con ella).
// De dia alumbran al 20 %, al atardecer al 50 %, de noche entero (DE_DIA). Todo sale de far/fa0/fa1 y del reloj del agua (time).
float velaE(float s) { return floor(hs(floor(time * 3.0), s * 7.0 + 11.0) * 3.0); }          // postura de la llama 0, 1, 2
float farCab(float s) { return floor(0.5 + 0.5 * sin(time * 0.6 + s * 2.1) + 0.5); }        // cabeceo 0 / 1 px
vec3 papelC(float pa, float k) {      // k: 0 papel, 1 papel en sombra, 2 resplandor, 3 llama
    if (pa < 0.5) return k < 0.5 ? hx(246.0, 160.0, 58.0) : (k < 1.5 ? hx(217.0, 112.0, 42.0) : (k < 2.5 ? hx(255.0, 223.0, 138.0) : hx(255.0, 251.0, 230.0)));
    if (pa < 1.5) return k < 0.5 ? hx(244.0, 122.0, 106.0) : (k < 1.5 ? hx(207.0, 74.0, 86.0) : (k < 2.5 ? hx(255.0, 208.0, 160.0) : hx(255.0, 246.0, 230.0)));
    return k < 0.5 ? hx(248.0, 220.0, 150.0) : (k < 1.5 ? hx(224.0, 168.0, 80.0) : (k < 2.5 ? hx(255.0, 244.0, 196.0) : BLANCO));
}
// colores de la luz: vela (color, escalon 1, escalon 2) y charco (color, escalon 1, escalon 2) de cada papel (LUCES)
vec3 farLuzC(float pa, float ch, float k) {
    if (pa < 0.5) {
        if (ch < 0.5) return k < 0.5 ? hx(255.0, 220.0, 128.0) : (k < 1.5 ? hx(232.0, 120.0, 42.0) : hx(255.0, 184.0, 64.0));
        return k < 0.5 ? hx(255.0, 207.0, 106.0) : (k < 1.5 ? hx(168.0, 52.0, 74.0) : hx(200.0, 80.0, 58.0));
    }
    if (pa < 1.5) {
        if (ch < 0.5) return k < 0.5 ? hx(255.0, 210.0, 150.0) : (k < 1.5 ? hx(232.0, 104.0, 58.0) : hx(255.0, 168.0, 88.0));
        return k < 0.5 ? hx(255.0, 192.0, 122.0) : (k < 1.5 ? hx(160.0, 48.0, 96.0) : hx(200.0, 72.0, 88.0));
    }
    if (ch < 0.5) return k < 0.5 ? hx(255.0, 233.0, 168.0) : (k < 1.5 ? hx(232.0, 134.0, 42.0) : hx(255.0, 196.0, 80.0));
    return k < 0.5 ? hx(255.0, 224.0, 138.0) : (k < 1.5 ? hx(168.0, 60.0, 64.0) : hx(204.0, 96.0, 52.0));
}
void farLuz(vec3 c0, float lm, float claro, vec2 cell, vec2 o, float pa, float luz, inout float resto, inout float suma, inout vec3 acum, inout float tope) {
    float d = length(cell - (o + vec2(3.0, 3.0 + farCab(pa))));
    if (d >= 27.0) return;
    float e = velaE(pa), resp = e < 0.5 ? 0.0 : (e < 1.5 ? -1.0 : 1.0);
    vec3 cv = farLuzC(pa, 0.0, 0.0);
    luzSobre(c0, lm, claro, cell, d, 18.0 + resp, 1.6 * luz, cv, farLuzC(pa, 0.0, 1.0), farLuzC(pa, 0.0, 2.0), cv, 0.35, 0.80, 1.5, resto, suma, acum, tope);
    vec3 cc = farLuzC(pa, 1.0, 0.0);
    luzSobre(c0, lm, claro, cell, d, 26.0 + resp, 1.3 * max(0.0, (luz - 0.3) / 0.7), cc, farLuzC(pa, 1.0, 1.0), farLuzC(pa, 1.0, 2.0), cc, 0.35, 0.80, 1.5, resto, suma, acum, tope);
}
vec3 reflejoC(float t) { return t < 0.5 ? hx(255.0, 233.0, 160.0) : (t < 1.5 ? hx(255.0, 194.0, 90.0) : (t < 2.5 ? hx(240.0, 138.0, 52.0) : hx(200.0, 84.0, 58.0))); }
// estela bajo la balsa: guiones (fila, x0, largo, tono) (2,-2,5,0) (4,-1,3,1) (5,1,2,1) (7,-2,3,2) (9,0,2,3) (11,-1,1,3), corridos ±1 px por
// filas con el reloj del agua; las puntas se encienden y apagan; tres chispas sueltas. Solo sobre agua libre.
void farReflejo(inout vec3 col, vec2 cell, vec2 o, float s) {
    float paso = floor(time * 4.0 + 0.5);
    float cx = o.x + 3.0, y0 = o.y + farCab(s) + 6.0, fila = cell.y - y0;
    if (fila < 1.5 || fila > 11.5 || abs(cell.x - cx) > 6.5) return;
    vec4 E = vec4(0.0, -1.0, 0.0, 0.0);     // x0, largo, tono, n
    if (fila < 2.5) E = vec4(-2.0, 5.0, 0.0, 0.0); else if (fila > 3.5 && fila < 4.5) E = vec4(-1.0, 3.0, 1.0, 1.0);
    else if (fila > 4.5 && fila < 5.5) E = vec4(1.0, 2.0, 1.0, 2.0); else if (fila > 6.5 && fila < 7.5) E = vec4(-2.0, 3.0, 2.0, 3.0);
    else if (fila > 8.5 && fila < 9.5) E = vec4(0.0, 2.0, 3.0, 4.0); else if (fila > 10.5) E = vec4(-1.0, 1.0, 3.0, 5.0);
    if (E.y > 0.0) {
        float k = mod(fila + paso + s, 4.0), corre = k < 0.5 ? 1.0 : (k > 1.5 && k < 2.5 ? -1.0 : 0.0);
        float dx = cell.x - (cx + E.x + corre);
        if (!(fila > 6.5 && mod(paso + E.w + s, 3.0) < 0.5) && dx >= 0.0 && dx < E.y) { col = reflejoC(E.z); return; }
    }
    for (int j = 0; j < 3; j++) {
        float n = float(j), h = hs(floor(paso / 2.0), n + s * 7.0);
        vec2 q = vec2(cx + (n < 0.5 ? -4.0 : (n < 1.5 ? 4.0 : -3.0)) + floor(h * 3.0) - 1.0, y0 + 3.0 + n * 2.0 + mod(floor(h * 7.0), 2.0));
        if (cell == q) col = reflejoC(2.0 + mod(n, 2.0));
    }
}
// sprite C2 7x7, una fila por numero en base 8: 0 nada 1 tejadillo 2 poste 3 papel 4 resplandor 5 papel en sombra 6 balsa 7 canto
float farFila(float j) { return j < 0.5 ? 37448.0 : (j < 1.5 ? 9344.0 : (j < 4.5 ? 117032.0 : (j < 5.5 ? 88912.0 : 1835006.0))); }
void farSprite(inout vec3 col, vec2 cell, vec2 o, float pa) {
    vec2 q = cell - (o + vec2(0.0, farCab(pa)));
    if (q.x < -0.5 || q.y < -0.5 || q.x > 6.5 || q.y > 6.5) return;
    float e = velaE(pa);
    bool llama = e < 0.5 ? (q.x == 3.0 && (q.y == 2.0 || q.y == 3.0)) : (e < 1.5 ? (q.y == 3.0 && (q.x == 2.0 || q.x == 3.0)) : (q.x == 3.0 && (q.y == 3.0 || q.y == 4.0)));
    if (llama) { col = papelC(pa, 3.0); return; }
    float g = mod(floor(farFila(q.y) / exp2(3.0 * (6.0 - q.x)) + 0.001), 8.0);
    if (g < 0.5) return;
    if (g < 1.5) col = hx(138.0, 79.0, 36.0);
    else if (g < 2.5) col = hx(46.0, 26.0, 18.0);
    else if (g < 3.5) col = papelC(pa, 0.0);
    else if (g < 4.5) col = papelC(pa, 2.0);
    else if (g < 5.5) col = papelC(pa, 1.0);
    else if (g < 6.5) col = hx(74.0, 44.0, 28.0);
    else col = hx(122.0, 74.0, 38.0);
}
// F7: solo el farol MAS CERCANO pinta en cada pixel (luz, reflejo y sprite: una copia de cada funcion en vez de tres). Con los tres en linea
// el shader de calma costaba ~1,9 pt de GPU aunque no hubiera farolillos (codigo muerto: medido en la biseccion de F7). reacciones.js los
// mantiene a >= 20 px entre centros, asi que sprite y reflejo nunca se cruzan; la luz de dos faroles cercanos se reparte por cercania.
void farolillos(inout vec3 col, vec2 cell, bool agua) {
    if (far.x < 0.5) return;
    float d0 = length(cell - fa0.xy - 3.0), d1 = length(cell - fa0.zw - 3.0), d2 = length(cell - fa1.xy - 3.0);
    vec2 o = fa0.xy; float pa = 0.0, d = d0;
    if (d1 < d) { o = fa0.zw; pa = 1.0; d = d1; }
    if (d2 < d) { o = fa1.xy; pa = 2.0; d = d2; }
    if (d >= 28.0) return;
    float luz = 0.20 * (1.0 - WT - WN) + 0.50 * WT + 1.0 * WN;
    float lm = lum(col), claro = clamp((lm - 0.20) / 0.15, 0.0, 1.0);
    float resto = 1.0, suma = 0.0, tope = 0.0;
    vec3 acum = vec3(0.0);
    farLuz(col, lm, claro, cell, o, pa, luz, resto, suma, acum, tope);
    if (suma > 0.0) col = mix(col, acum / suma, min(1.0 - resto, tope));
    if (agua) farReflejo(col, cell, o, pa);
    farSprite(col, cell, o, pa);
}

// ================================================================== T2: CRIATURAS, TOQUES Y SECRETOS (KOI-T2-CRIATURAS-20261206)
// Cada pieza empieza con una comprobacion de uniforme: sin su criatura o secreto activos no cuesta nada.
#ifdef T2FULL
// ---- rana C en el aire (sombra +3,+5 tramada en el suelo) y chapuzon (dos anillos que crecen, patas fuera un instante). ra = x, y (centro), altura | t, modo
void ranaAire(inout vec3 col, vec2 cell) {
    if (ra.w < 0.5) return;
    if (abs(cell.x - ra.x) > 18.0 || abs(cell.y - ra.y) > 22.0) return;
    if (ra.w < 1.5) {
        vec2 gpos = vec2(ra.x - 4.0, ra.y - 6.0);
        if (bay(cell) > 0.5 && sa(SP_RANA_AIRE, gpos + vec2(3.0, 5.0), cell) > 0.5) col = FON;
        vec4 t = spr(SP_RANA_AIRE, gpos - vec2(0.0, ra.z), cell);
        if (t.a > 0.5) col = sprT(t.rgb, 0.35);
        return;
    }
    float t = ra.z, k = clamp(t / 1.5, 0.0, 1.0);
    ring(col, cell, ra.xy, 1.0 + 9.0 * k, 0.80 * (1.0 - k * k));
    if (t > 0.15) { float k2 = clamp((t - 0.15) / 1.35, 0.0, 1.0); ring(col, cell, ra.xy, 1.0 + 5.0 * k2, 0.50 * (1.0 - k2)); }
    if (t < 0.4) {
        vec2 d = cell - ra.xy;
        if (d.x > -1.5 && d.x < 1.5 && d.y > -4.5 && d.y < -1.5 && bay(cell) > 0.5) col = mix(vec3(0.447, 0.690, 0.220), R1, 0.55);
        vec4 p = spr(SP_RANA_PATAS, ra.xy + vec2(-2.0, -1.0), cell);
        if (p.a > 0.5) col = p.rgb;
    }
}

// ---- renacuajos B (primavera): cabeza 2x2 con brillo y cola de 3 px que se trama; quietos, con un tiron cada 2-4 s. cre = n, x, y
void renacuajos(inout vec3 col, vec2 cell) {
    if (cre.x < 0.5) return;
    if (abs(cell.x - cre.y) > 14.0 || abs(cell.y - cre.z) > 9.0) return;
    for (int i = 0; i < 5; i++) {
        float fi = float(i);
        if (fi < cre.x) {
            float per = 8.0 + floor(hs(fi, 9.3) * 8.0);
            float k = floor((time * 4.0 + fi * 5.0) / per);
            float an = hs(fi, k * 3.0 + 17.0) * 6.2832;
            vec2 dir = vec2(cos(an), sin(an));
            vec2 b = vec2(cre.y + floor((hs(fi, 3.1) - 0.5) * 12.0 + 0.5), cre.z + floor((hs(fi, 4.7) - 0.5) * 6.0 + 0.5));
            b += floor(vec2(hs(fi, k + 5.0) - 0.5, hs(fi, k + 6.0) - 0.5) * 2.4 + 0.5);
            vec2 o = cell - b;
            if (o.x > -0.5 && o.x < 1.5 && o.y > -0.5 && o.y < 1.5) {
                col = (o.x < 0.5 && o.y < 0.5) ? hx(93.0, 93.0, 74.0) : ((o.x > 0.5 && o.y > 0.5) ? hx(28.0, 29.0, 24.0) : hx(36.0, 37.0, 31.0));
            }
            float ph = hs(fi, 7.7) * 6.28;
            for (int j = 1; j < 4; j++) {
                float fj = float(j);
                vec2 tp = floor(b + 0.5 - dir * (1.2 + fj) + vec2(-dir.y, dir.x) * sin(ph + fj) * 0.7);
                if (cell == tp && (j == 1 || bay(cell) > 0.2 + fj * 0.12)) col = hx(42.0, 44.0, 38.0);
            }
        }
    }
}

// ---- garza B: su sombra (alas abiertas, cuello recogido, pico y patas por detras), tramada densa en tono «fondo». gar = x, y, dir, activa
void garza(inout vec3 col, vec2 cell) {
    if (gar.w < 0.5) return;
    vec2 d = cell - gar.xy;
    d.x *= gar.z;
    if (abs(d.x) > 24.0 || abs(d.y) > 20.0) return;
    bool on = false; bool full = false;
    float bx = d.x / 7.5; float by = d.y / 2.6;
    if (bx * bx + by * by <= 1.0) on = true;
    vec2 h = d - vec2(8.0, 0.0);
    if (dot(h, h) <= 2.5) on = true;
    if (d.y == 0.0 && d.x >= 10.0 && d.x <= 15.0) full = true;
    if (d.x <= -7.0 && d.x >= -16.0) { if (d.y == -1.0) full = true; if (d.y == 1.0 && d.x <= -9.0) full = true; }
    if (d.x == -17.0 && (d.y == -1.0 || d.y == 1.0)) full = true;
    if (d.x == -18.0 && (d.y == -2.0 || d.y == 2.0)) full = true;
    float k = abs(d.y);
    if (k >= 2.0 && k <= 18.0) {
        float lead = k < 7.0 ? 2.0 + 0.5 * k : 5.5 - 0.7 * (k - 7.0);
        float cuerda = 11.0 - 0.36 * k;
        if (k > 14.0) cuerda *= (19.0 - k) / 4.5 + 0.15;
        float x0 = lead - cuerda; x0 = sign(x0) * floor(abs(x0));
        float x1 = sign(lead) * floor(abs(lead));
        if (d.x >= x0 && d.x <= x1) {
            bool salta = k > 13.0 && mod(k, 2.0) > 0.5 && d.x < lead - cuerda + 3.0;
            if (!salta) on = true;
        }
    }
    // contraste (F1, 10-dic): sobre las manchas oscuras del agua el tono «fondo» no se distinguia en la tablet; el nucleo va mas oscuro que el fondo
    if (full || (on && bay(cell) > 0.08)) col = FON * ((full || bay(cell) > 0.45) ? 0.52 : 0.78);
}

// ---- burbuja de un pez: caja de 1 px con esquinas cortadas, cola hacia el pez, dos lineas de texto 3x5 (fuente del atlas, y = 47)
float glifo(float code, vec2 g) {
    if (code < 0.5 || g.x < -0.5 || g.x > 2.5 || g.y < -0.5 || g.y > 4.5) return 0.0;
    vec2 o = vec2(mod(code, 32.0) * 4.0, 47.0 + floor(code / 32.0) * 6.0);
    return texture(atlas, (o + floor(g + 0.5) + 0.5) / vec2(128.0, 64.0)).a;
}
float charAt(float linea, float i) {
    vec4 v = linea < 0.5 ? (i < 3.5 ? tx0 : tx1) : (i < 3.5 ? tx2 : tx3);
    float j = mod(i, 4.0);
    return j < 0.5 ? v.x : (j < 1.5 ? v.y : (j < 2.5 ? v.z : v.w));
}
void burbujaPez(inout vec3 col, vec2 cell) {
    if (bur.z < 0.0) return;
    float n = bur.w; float bw = 4.0 * n + 5.0; float bh = 15.0;
    vec2 r = cell - bur.xy;
    if (r.x < -0.5 || r.x > bw + 0.5 || r.y < -3.5 || r.y > bh + 3.5) return;
    if (bur.z > 2.3 && bay(cell) < (bur.z - 2.3) / 0.3) return;
    float ry = bur2.x < 0.5 ? r.y : bh - 1.0 - r.y;
    float tx = bur2.y;
    vec3 tinta = hx(23.0, 52.0, 72.0); vec3 papel = hx(236.0, 246.0, 248.0);
    bool borde = false; bool papelOn = false;
    if (r.x > -0.5 && r.x < bw && ry > -0.5 && ry < bh) {
        bool esq = (r.x < 0.5 || r.x > bw - 1.5) && (ry < 0.5 || ry > bh - 1.5);
        if (!esq) {
            if (r.x < 0.5 || r.x > bw - 1.5 || ry < 0.5 || ry > bh - 1.5) borde = true; else papelOn = true;
        }
    }
    float dx = r.x - tx;
    if (ry > bh - 1.5 && ry < bh - 0.5 && abs(dx) < 1.5) { papelOn = true; borde = false; }
    if (ry > bh - 0.5 && ry < bh + 0.5) { if (abs(dx) < 0.5) papelOn = true; else if (abs(abs(dx) - 1.0) < 0.5) borde = true; }
    if (ry > bh + 0.5 && ry < bh + 1.5 && abs(dx) < 0.5) borde = true;
    if (borde) col = tinta;
    else if (papelOn) {
        col = papel;
        float l1 = bur2.z; float l2 = bur2.w;
        vec2 tp = r - vec2(3.0, 2.0);
        float lin = tp.y < 5.5 ? 0.0 : 1.0;
        float ty = tp.y - lin * 6.0;
        float off = lin < 0.5 ? floor((n - l1) * 2.0 + 0.5) : floor((n - l2) * 2.0 + 0.5);
        float cx = tp.x - off;
        if (cx > -0.5 && ty > -0.5 && ty < 4.5) {
            float ci = floor(cx / 4.0);
            float gx = cx - ci * 4.0;
            if (ci > -0.5 && ci < 7.5 && gx < 2.5 && glifo(charAt(lin, ci), vec2(gx, ty)) > 0.5) col = tinta;
        }
    }
}

// ---- piedrecita: rebota en 4 puntos cada vez mas juntos; anillos de radio 6, 4, 3, 2. pie = x, y, t, rumbo
void piedra(inout vec3 col, vec2 cell) {
    if (pie.z < 0.0) return;
    float t = pie.z;
    vec2 dir = vec2(cos(pie.w), sin(pie.w));
    vec2 A = pie.xy; float Ta = 0.0;
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        float T = fi < 0.5 ? 0.3 : (fi < 1.5 ? 0.8 : (fi < 2.5 ? 1.2 : 1.5));
        float S = fi < 0.5 ? 8.0 : (fi < 1.5 ? 17.0 : (fi < 2.5 ? 24.0 : 29.0));
        float R = fi < 0.5 ? 6.0 : (fi < 1.5 ? 4.0 : (fi < 2.5 ? 3.0 : 2.0));
        vec2 B = pie.xy + dir * S;
        float k = t - T;
        if (k >= 0.0 && k < 1.0) ring(col, cell, B, 1.0 + (R - 1.0) * min(1.0, k * 1.8), 0.9 * (1.0 - k));
        if (t >= Ta && t < T) {
            float u = (t - Ta) / (T - Ta);
            float h = (4.5 - fi) * 0.9 * sin(3.14159 * u);
            vec2 g = floor(mix(A, B, u) + 0.5);
            vec2 sp = g - vec2(0.0, floor(h + 0.5));
            if (h > 0.5 && bay(cell) > 0.5 && cell == g + vec2(1.0, 1.0)) col = FON;
            vec2 o = cell - sp;
            if (o.x > -0.5 && o.x < 1.5 && o.y > -0.5 && o.y < 1.5) col = (o.x < 0.5 && o.y < 0.5) ? hx(179.0, 187.0, 198.0) : hx(122.0, 130.0, 144.0);
        }
        A = B; Ta = T;
    }
}

// ---- pez fantasma C: koi de luz (shape() de los peces con otra tabla de colores), sin sombra; ilumina lo cercano (regla `iluminar`);
// estela de purpurina (31 chispas con sitio fijo); se disuelve de la cola a la cabeza; la luna se entibia. gha..ghd = espina, gpa = camino,
// gpb = distancia recorrida, disolucion 0..1, luna dorada 0..1, t | gpc = nace 0..1, luna x, y, t
const vec3 G0 = vec3(1.000, 0.992, 0.941);
const vec3 G1 = vec3(1.000, 0.965, 0.784);
const vec3 G2 = vec3(0.969, 0.906, 0.627);
const vec3 G3 = vec3(0.902, 0.776, 0.424);
const vec3 G4 = vec3(0.722, 0.627, 0.353);
float dSeg(vec2 p, vec2 a, vec2 b) {
    vec2 ba = b - a; float l2 = dot(ba, ba);
    float h = l2 > 0.0001 ? clamp(dot(p - a, ba) / l2, 0.0, 1.0) : 0.0;
    return length(p - a - ba * h);
}
float fanDist(vec2 q) {
    return min(min(dSeg(q, gha.xy, gha.zw), dSeg(q, gha.zw, ghb.xy)), min(dSeg(q, ghb.xy, ghb.zw), dSeg(q, ghb.zw, ghd.xy)));
}
void fanLuz(inout vec3 col, vec2 cell) {
    if (gpb.w < 0.0) return;
    vec2 q = cell + 0.5;
    if (abs(q.x - ghb.x) > 34.0 || abs(q.y - ghb.y) > 30.0) return;
    float fuerza = 1.0 - gpb.y;
    float R = 8.0 * (0.35 + 0.65 * fuerza);
    float d = max(fanDist(q) - 2.0, 0.0);
    if (d >= R) return;
    float e = clamp(ceil(3.0 * (1.0 - d / R) - 0.40 * (1.0 - bay(cell))), 0.0, 3.0);
    float tope = fuerza > 0.3 ? 3.0 : (fuerza > 0.15 ? 2.0 : 1.0);
    e = min(e, tope);
    if (e < 0.5) return;
    if (eqc(col, WCOL)) {
        vec3 pc = e < 1.5 ? hx(63.0, 102.0, 136.0) : (e < 2.5 ? hx(138.0, 160.0, 122.0) : hx(240.0, 200.0, 96.0));
        col = mix(col, pc, e < 1.5 ? 0.38 : (e < 2.5 ? 0.50 : 0.52));
    } else col = mix(col, G2, 0.72 * e / 3.0);
}
void fanChispas(inout vec3 col, vec2 cell) {
    if (gpb.w < 0.0) return;
    float sCola = gpb.x - 22.0;
    if (sCola < 1.6) return;
    if (cell.x < gpa.x - 6.0 || cell.x > gpa.x + gpb.x || abs(cell.y - gpa.y) > gpa.z + 14.0) return;
    float last = floor(sCola / 1.6);
    float tic = floor(gpb.w * 6.0);
    for (int i = 0; i < 31; i++) {
        float num = last - float(i);
        if (num >= 1.0) {
            float edad = (sCola - num * 1.6) / 48.0;
            if (edad >= 0.0 && edad <= 1.0) {
                float s = num * 1.6;
                float rampa_ = min(1.0, s / 25.0);
                vec2 b = vec2(gpa.x + s, gpa.y + gpa.z * sin(s * gpa.w) * rampa_);
                float rb = atan(gpa.z * gpa.w * cos(s * gpa.w) * rampa_, 1.0);
                float lado = (hs(num, 1.0) - 0.5) * 2.0; lado = sign(lado) * pow(abs(lado), 0.7);
                float ancho = 2.2 + 3.8 * min(1.0, edad * 1.5);
                vec2 p = floor(vec2(b.x - sin(rb) * lado * ancho + (hs(num, 2.0) - 0.5) * 2.0, b.y + cos(rb) * lado * ancho + edad * 1.2));
                vec2 d = cell - p;
                if (abs(d.x) < 2.5 && abs(d.y) < 2.5) {
                    float tw = hw(num, tic, 33.0);
                    bool plata = hs(num, 6.0) < 0.20;
                    vec3 r0 = plata ? vec3(0.933, 0.945, 0.965) : G0; vec3 r1 = plata ? vec3(0.933, 0.945, 0.965) : G1;
                    vec3 r2 = plata ? vec3(0.725, 0.776, 0.847) : G2; vec3 r3 = plata ? vec3(0.725, 0.776, 0.847) : G3;
                    vec3 r4 = plata ? vec3(0.498, 0.588, 0.706) : G4;
                    bool estrella = mod(num, 7.0) > 2.5 && mod(num, 7.0) < 3.5;
                    vec3 c = r0; float na = 0.0; vec3 a1 = r1; vec3 a2 = r4; bool pinta = true;
                    if (edad < 0.10) { c = r0; if (tw < 0.65 && mod(num, 3.0) < 0.5) na = 1.0; }
                    else if (edad < 0.32) { c = tw < 0.55 ? r0 : r1; a1 = r3; if (tw < 0.50 && mod(num, 2.0) < 0.5) na = 1.0; }
                    else if (edad < 0.56) c = tw < 0.40 ? r1 : r2;
                    else if (edad < 0.80) c = tw < 0.30 ? r2 : r3;
                    else { if (tw < 0.35) pinta = false; c = tw < 0.7 ? r4 : mix(r4, WCOL, 0.45); }
                    if (estrella && edad < 0.60 && tw < 0.70) { if (edad < 0.32) { na = 2.0; a1 = r1; a2 = r4; } else { na = 1.0; a1 = r3; } }
                    if (pinta) {
                        if (d.x == 0.0 && d.y == 0.0) col = c;
                        else if (na > 0.5 && abs(d.x) + abs(d.y) == 1.0) col = a1;
                        else if (na > 1.5 && (d.x == 0.0 || d.y == 0.0) && abs(d.x) + abs(d.y) == 2.0) col = a2;
                    }
                }
            }
        }
    }
}
void fanCuerpo(inout vec3 col, vec2 cell) {
    if (gpb.w < 0.0) return;
    vec2 q = cell + 0.5;
    vec2 dq = q - ghb.xy;
    if (dot(dq, dq) > 900.0) return;
    if (gpc.x > 0.0 && length(cell - gpc.yz) < 5.4) return;      // lo que aun esta dentro del disco de la luna no se pinta
    vec4 inf; vec2 aux;
    float s = shape(q, gha, ghb, ghd.xy, ghc, vec4(ghd.w, 5.0, 0.0, ghd.z), inf, aux);
    if (s < 0.5) return;
    float u = inf.x; float v = inf.y; float d = inf.z; float rr = inf.w;
    vec3 c = G2; float uu = u;
    if (s < 1.5) {
        if ((aux.x + aux.y) < -0.2 && d > rr * 0.22 && d < rr - 0.55) c = G1;
        if (u < 0.30 && d < rr - 0.9) c = G1;
        if (d > rr - 1.0 && (aux.x + aux.y) > 0.2 && u > 0.10) c = G3;
        if (u > 0.07 && u < 0.15 && abs(v) > 0.55 && abs(v) < 1.0) c = hx(169.0, 132.0, 58.0);
        float a = (u - 0.215) * 22.0; float bb = v * rr;
        if (a * a + bb * bb < 2.1) c = G0;
        float lat = fract(gpb.w * 0.6);
        if (abs(v) < 0.16 && u > 0.36 && u < 0.93 && mod(u * 7.0 - lat * 7.0, 2.3) < 1.0) c = G0;
    } else if (s < 2.5) { c = abs(aux.y) < 0.55 ? G1 : G2; uu = 1.08; }
    else if (s < 3.5) { c = hx(210.0, 182.0, 104.0); uu = 1.22; if (hs(cell.x, cell.y) < 0.30) c = G0; }
    else if (s < 4.5) c = G3;
    else c = hx(210.0, 182.0, 104.0);
    float dis = gpb.y;
    if (dis > 0.0) {
        float lim = 1.25 - 1.35 * dis;
        if (uu > lim) return;
        float zona = (lim - uu) / 0.20;
        if (zona < 1.0) {
            float hh = hs(floor((cell.x + mod(cell.y, 2.0) * 1.5) / 3.0), cell.y + 31.0);
            if (hh < 0.65 * (1.0 - zona) + 0.05) return;
            c = mix(c, WCOL, 0.45 * (1.0 - zona));
        }
    }
    col = c;
}
void lunaTibia(inout vec3 col, vec2 cell) {
    if (gpb.w < 0.0 || gpb.z <= 0.0) return;
    vec2 d = cell - gpc.yz;
    if (abs(d.x) > 7.0 || abs(d.y) > 7.0) return;
    float l = lum(col);
    if (l > 0.30) col = mix(col, l > 0.70 ? G1 : G3, gpb.z * 0.75);
}

// ---- estrella fugaz C (fugaz.py): pista en escalera 1:3 de 24 px, cabeza que late, estela que se parte en guiones, destello final y chispas.
// Un segundo a 12 fotogramas: K = floor(t*12). fug = x, y (inicio de pista), t (s; -1 = nada)
vec3 fugFrio(float r) { if (r < 1.5) return hx(232.0, 238.0, 247.0); if (r < 3.5) return hx(196.0, 210.0, 230.0); if (r < 5.5) return hx(159.0, 179.0, 208.0); return hx(125.0, 150.0, 184.0); }
vec3 fugChispa(float q) { vec3 crema = hx(255.0, 246.0, 200.0); vec3 oro = hx(246.0, 229.0, 141.0); return q < 0.2 ? crema : (q < 0.5 ? oro : (q < 0.8 ? mix(oro, R1, 0.45) : mix(oro, R1, 0.70))); }
float fugCab(float K) { return K < 7.5 ? 3.0 * (K + 1.0) : 24.0 + 6.0 * (K - 7.0); }
// sprite de la cabeza/destello: 0 nada, 1 blanco, 2 a, 3 b, 4 c, 5 resplandor, 6 crema. o = pixel relativo al centro
float fugSp(float forma, vec2 o) {
    float x = o.x; float y = o.y; float ax = abs(x); float ay = abs(y);
    if (forma < 0.5) {                                   // cabeza recogida 3x3
        if (ax < 0.5 && ay < 0.5) return 1.0; if (ax + ay < 1.5 && (ax < 0.5 || ay < 0.5)) return 2.0; return 0.0;
    }
    if (forma < 1.5) {                                   // cabeza abierta 5x5
        if (ax < 0.5 && ay < 0.5) return 1.0;
        if ((ax < 0.5 && ay < 1.5) || (ay < 0.5 && ax < 1.5)) return 1.0;
        if (ax < 1.5 && ay < 1.5) return 5.0;
        if ((ax < 0.5 && ay > 1.5 && ay < 2.5) ) return 3.0;
        if (ay < 0.5 && ax > 1.5 && ax < 2.5) return 2.0;
        return 0.0;
    }
    if (forma < 2.5) {                                   // destello 9x9
        if (ay < 0.5) { if (ax < 1.5) return 1.0; if (ax < 2.5) return 2.0; if (ax < 3.5) return 3.0; if (ax < 4.5) return 4.0; return 0.0; }
        if (ax < 0.5) { if (ay < 1.5) return 1.0; if (ay < 2.5) return 2.0; if (ay < 3.5) return 3.0; if (ay < 4.5) return 4.0; return 0.0; }
        if (ax < 1.5 && ay < 1.5) return 5.0;
        if (ax > 1.5 && ax < 2.5 && ay > 1.5 && ay < 2.5) return 4.0;
        return 0.0;
    }
    if (forma < 3.5) {                                   // destello 5x5
        if (ax < 0.5 && ay < 0.5) return 6.0;
        if (ay < 0.5) { if (ax < 1.5) return 2.0; if (ax < 2.5) return 3.0; return 0.0; }
        if (ax < 0.5) { if (ay < 1.5) return 2.0; if (ay < 2.5) return 3.0; return 0.0; }
        return 0.0;
    }
    if (forma < 4.5) {                                   // destello 3x3
        if (ax < 0.5 && ay < 0.5) return 2.0;
        if (ax + ay < 1.5 && (ax < 0.5 || ay < 0.5)) return 4.0; return 0.0;
    }
    return (ax < 0.5 && ay < 0.5) ? 4.0 : 0.0;           // 1x1
}
vec3 fugCol(float c) {
    if (c < 1.5) return vec3(1.0); if (c < 2.5) return hx(232.0, 238.0, 247.0); if (c < 3.5) return hx(196.0, 210.0, 230.0);
    if (c < 4.5) return hx(159.0, 179.0, 208.0); if (c < 5.5) return R5; return hx(255.0, 246.0, 200.0);
}
void fugaz(inout vec3 col, vec2 cell) {
    if (fug.z < 0.0) return;
    float K = floor(fug.z * 12.0 + 0.001);
    if (K > 11.5) return;
    vec2 o = cell - fug.xy;
    if (o.x < -10.0 || o.x > 42.0 || o.y < -10.0 || o.y > 20.0) return;
    bool vuela = K < 7.5;
    float e = K - 8.0;
    float h = fugCab(K);
    float pasoA = floor(time * 4.0 + 0.5);
    vec2 head = vec2(min(h, 24.0), floor((min(h, 24.0) + 2.0) / 3.0));
    vec2 fin = vec2(24.0, 8.0);
    // 1) luz: el agua junto a la cabeza o al destello sube un tono (borde tramado fijo)
    float rl = vuela ? 3.4 : (e < 0.5 ? 5.6 : (e < 1.5 ? 3.2 : 0.0));
    if (rl > 0.0) {
        vec2 dd = o - (vuela ? head : fin);
        if (length(vec2(dd.x, dd.y / 0.8)) + (bay(cell) - 0.5) * 1.6 < rl) col = subePaso(col, R3);
    }
    // crestas de onda que enciende al pasar
    if (vuela || e < 0.5) {
        for (int j = 0; j < 7; j++) {
            float fj = float(j);
            float ic = fj < 0.5 ? 2.0 : (fj < 1.5 ? 6.0 : (fj < 2.5 ? 10.0 : (fj < 3.5 ? 13.0 : (fj < 4.5 ? 17.0 : (fj < 5.5 ? 20.0 : 23.0)))));
            float dy = fj < 0.5 ? 3.0 : (fj < 1.5 ? -3.0 : (fj < 2.5 ? 2.0 : (fj < 3.5 ? -3.0 : (fj < 4.5 ? 3.0 : (fj < 5.5 ? -3.0 : 2.0)))));
            float lg = fj < 0.5 ? 3.0 : (fj < 1.5 ? 2.0 : (fj < 2.5 ? 2.0 : (fj < 3.5 ? 3.0 : (fj < 4.5 ? 3.0 : (fj < 5.5 ? 2.0 : 2.0)))));
            float d = h - ic;
            if (d >= 3.0 && d <= 12.0 && o.y == floor((ic + 2.0) / 3.0) + dy && o.x <= ic && o.x > ic - lg) col = R5;
        }
    }
    // 2) estela: guiones desde el cuarto peldano; cada uno se apaga a su distancia fija; la onda corre algunos una fila
    float i = o.x;
    if (i >= 0.0 && i <= min(h, 24.0)) {
        float d = h - i; float r = floor(d / 3.0); float fila = floor((i + 2.0) / 3.0);
        bool vive = d >= 1.0 && !(!vuela && i >= 23.0);
        float sh = 0.0;
        if (vive && r >= 3.0) {
            if (mod(d, 3.0) > 1.5 || d > 16.0 + floor(hs(fila, 3.7) * 10.0)) vive = false;
            float onda = sin(fila * 2.4 + pasoA * 1.9);
            sh = onda > 0.5 ? 1.0 : (onda < -0.8 ? -1.0 : 0.0);
        }
        if (vive && o.y == fila + sh) col = fugFrio(r);
    }
    // 3) chispas que suelta la estela rota
    for (int j = 0; j < 6; j++) {
        float fj = float(j);
        float ic = fj < 0.5 ? 1.0 : (fj < 1.5 ? 4.0 : (fj < 2.5 ? 7.0 : (fj < 3.5 ? 10.0 : (fj < 4.5 ? 13.0 : 19.0))));
        float lado = (mod(fj, 2.0) < 0.5) ? 1.0 : -1.0;
        float vida = fj < 0.5 ? 5.0 : (fj < 1.5 ? 5.0 : (fj < 2.5 ? 4.0 : (fj < 3.5 ? 5.0 : (fj < 4.5 ? 5.0 : 3.0))));
        float nace = 0.0;
        for (int k = 0; k < 20; k++) { float kk = float(k); if (nace < 0.5 && fugCab(kk) - ic >= 11.0) nace = kk + 1.0; }
        float edad = K - (nace - 1.0);
        if (nace > 0.5 && edad >= 0.0 && edad < vida) {
            vec2 p = vec2(ic - floor(edad / 2.0), floor((ic + 2.0) / 3.0) + lado * (1.0 + floor(edad / 2.0)));
            if (o == p) col = fugChispa(edad / vida);
        }
    }
    // 4) cabeza (vuelo) o destello (final) y el abanico de chispas
    if (vuela) {
        float c = fugSp(mod(K, 2.0) < 0.5 ? 0.0 : 1.0, o - head);
        if (c > 0.5) col = fugCol(c);
    } else {
        if (e < 3.5) { float c = fugSp(2.0 + e, o - fin); if (c > 0.5) col = fugCol(c); }
        vec2 q = o - fin;
        if (e > 0.5 && e < 3.5) {
            for (int j = 0; j < 5; j++) {
                float fj = float(j);
                vec3 a = vec3(0.0);
                if (e < 1.5) a = fj < 0.5 ? vec3(4.0, 1.0, 0.0) : (fj < 1.5 ? vec3(3.0, -3.0, 1.0) : (fj < 2.5 ? vec3(2.0, 3.0, 0.0) : (fj < 3.5 ? vec3(4.0, -1.0, 1.0) : vec3(-2.0, 3.0, 1.0))));
                else if (e < 2.5) a = fj < 0.5 ? vec3(5.0, 2.0, 1.0) : (fj < 1.5 ? vec3(4.0, -4.0, 2.0) : (fj < 2.5 ? vec3(3.0, 4.0, 1.0) : (fj < 3.5 ? vec3(-2.0, 4.0, 2.0) : vec3(99.0, 99.0, 0.0))));
                else a = fj < 0.5 ? vec3(6.0, 2.0, 2.0) : (fj < 1.5 ? vec3(3.0, 5.0, 3.0) : vec3(99.0, 99.0, 0.0));
                if (q == a.xy) col = fugChispa(a.z < 0.5 ? 0.1 : (a.z < 1.5 ? 0.3 : (a.z < 2.5 ? 0.6 : 0.9)));
            }
        }
    }
}

// ---- F4: fuegos C de Nochevieja (diseno/c/fuegos.py): reflejo de estallidos peonia (rosa), palmera (oro) y anillo (azul) que nacen, se abren,
// caen y dejan ascuas (7 fotogramas a 8 fps: fu.w), con su luz (cercana 13·r con 3 escalones + ambiente en todo el estanque, regla de luz.py).
// Solo sobre agua libre; una fila de cada seis se corre 1 px con el reloj del agua. fu = cx, cy, r + 16·tipo, fotograma (-1 nada).
vec3 fueC(float tp, float k) {     // k: 0 color, 1 claro, 2 punta, 3 ascua, 4 luz, 5 escalon bajo, 6 medio
    if (tp < 0.5) return k < 0.5 ? hx(240.0, 127.0, 164.0) : (k < 1.5 ? hx(255.0, 227.0, 236.0) : (k < 2.5 ? hx(255.0, 246.0, 208.0) : (k < 3.5 ? hx(168.0, 80.0, 122.0) :
                         (k < 4.5 ? hx(255.0, 92.0, 156.0) : (k < 5.5 ? hx(106.0, 58.0, 168.0) : hx(200.0, 74.0, 160.0))))));
    if (tp < 1.5) return k < 0.5 ? hx(244.0, 211.0, 94.0) : (k < 1.5 ? hx(255.0, 246.0, 204.0) : (k < 2.5 ? BLANCO : (k < 3.5 ? hx(200.0, 128.0, 58.0) :
                         (k < 4.5 ? hx(255.0, 176.0, 64.0) : (k < 5.5 ? hx(168.0, 52.0, 74.0) : hx(232.0, 90.0, 52.0))))));
    return k < 0.5 ? hx(111.0, 198.0, 230.0) : (k < 1.5 ? hx(226.0, 246.0, 255.0) : (k < 2.5 ? BLANCO : (k < 3.5 ? hx(63.0, 127.0, 176.0) :
                    (k < 4.5 ? hx(92.0, 192.0, 255.0) : (k < 5.5 ? hx(47.0, 94.0, 200.0) : hx(63.0, 150.0, 232.0))))));
}
float fueLuzE(float ed) { return ed > 0.5 && ed < 1.5 ? 1.0 : (ed < 2.5 ? 0.60 : (ed < 3.5 ? 0.32 : (ed < 4.5 ? 0.12 : 0.0))); }
void fueLuz(vec3 c0, float lm, float claro, vec2 cell, vec4 f, inout float resto, inout float suma, inout vec3 acum, inout float tope) {
    if (f.w < 0.5) return;
    float k = fueLuzE(f.w);
    if (k <= 0.0) return;
    float tp = floor(f.z / 16.0), r = f.z - 16.0 * tp;
    vec3 lz = fueC(tp, 4.0), baja = fueC(tp, 5.0), media = fueC(tp, 6.0);
    // rampa(): sobre agua oscura (luminancia ~ .13) el tono depende de cuanta luz llega de verdad en cada escalon
    float q = 0.95 * k / 3.0 * 0.5625;
    vec3 e1 = q < 0.22 ? baja : (q < 0.45 ? media : lz), e2 = 2.0 * q < 0.22 ? baja : (2.0 * q < 0.45 ? media : lz), e3 = 3.0 * q < 0.22 ? baja : (3.0 * q < 0.45 ? media : lz);
    luzSobre(c0, lm, claro, cell, length(cell - f.xy), 13.0 * r, 0.95 * k, lz, e1, e2, e3, 0.15, 0.50, 0.0, resto, suma, acum, tope);
    luzSobre(c0, lm, claro, cell, 0.0, 1e6, 0.14 * k * r / 9.0, lz, baja, baja, baja, 0.55, 0.50, 0.0, resto, suma, acum, tope);
}
// el pixel (x, y) del reflejo; parte = la fila se corre con la onda
bool fueEn(vec2 cell, vec2 p, float paso, bool parte) {
    vec2 q = floor(p);
    if (parte && mod(q.y + paso, 6.0) < 0.5) q.x += 1.0;
    return cell == q;
}
float fueAbre(float e) { return e < 1.5 ? 0.45 : (e < 2.5 ? 0.90 : (e < 3.5 ? 1.0 : (e < 4.5 ? 1.06 : (e < 5.5 ? 1.10 : 1.12)))); }
float fueHueco(float e) { return e < 2.5 ? 0.0 : (e < 3.5 ? 0.45 : (e < 4.5 ? 0.76 : (e < 5.5 ? 0.86 : 0.92))); }
float fueCae(float e) { return e < 1.5 ? 0.0 : (e < 2.5 ? 0.4 : (e < 3.5 ? 1.2 : (e < 4.5 ? 2.4 : (e < 5.5 ? 3.6 : 4.4)))); }
void estallido(inout vec3 col, vec2 cell, vec4 f, float paso) {
    float ed = f.w;
    if (ed < -0.5) return;
    float tp = floor(f.z / 16.0), r = f.z - 16.0 * tp;
    vec2 d = cell - f.xy;
    if (abs(d.x) > 1.4 * r + 3.0 || d.y < -1.1 * r - 3.0 || d.y > 1.1 * r + 9.0) return;
    vec3 C = fueC(tp, 0.0), CL = fueC(tp, 1.0), PU = fueC(tp, 2.0), AS = fueC(tp, 3.0);
    float cx = f.x, cy = f.y, sem = floor(cx) * 7.0 + floor(cy) * 13.0;
    bool parte = ed > 1.5;
    if (ed < 0.5) {     // subida: estela corta que llega desde abajo
        for (int i = 0; i < 5; i++) { float fi = float(i); if ((fi < 1.5 || mod(fi, 2.0) < 0.5) && fueEn(cell, vec2(cx, cy + 1.0 + fi), paso, false)) col = mix(CL, R1, fi / 6.0); }
        return;
    }
    float abre = fueAbre(ed), hueco = fueHueco(ed), cae = fueCae(ed) * r / 9.0;
    if (tp > 1.5) {     // anillo: aro de chispas + estrellita en el centro
        float n = ed < 2.5 ? 8.0 : 12.0, rr = max(2.0, r * abre);
        for (int i = 0; i < 12; i++) {
            float fi = float(i);
            if (fi >= n) break;
            float a = radians(fi * 360.0 / n + 15.0);
            vec2 p = vec2(cx + cos(a) * rr, cy + sin(a) * rr * 0.75 + cae * 0.5);
            if (ed < 1.5) { if (fueEn(cell, vec2(cx + cos(a) * 1.5, cy + sin(a) * 1.5), paso, false)) col = CL; }
            else if (ed < 2.5) { if (fueEn(cell, p, paso, parte)) col = PU; }
            else if (ed < 3.5) { if (fueEn(cell, p, paso, parte)) col = mod(fi, 3.0) < 0.5 ? CL : C; }
            else if (ed < 4.5) { if (mod(fi + sem, 3.0) > 0.5 && fueEn(cell, p, paso, parte)) col = mod(fi, 2.0) > 0.5 ? C : AS; }
            else if (mod(fi * 5.0 + sem + ed, 4.0) < 0.5 && fueEn(cell, p, paso, parte)) col = AS;
        }
        if (ed > 1.5 && ed < 3.5 && abs(d.x) + abs(d.y) > 0.5 && abs(d.x) + abs(d.y) < 1.5) col = ed < 2.5 ? CL : C;
        if (ed < 3.5 && d == vec2(0.0)) col = ed < 2.5 ? BLANCO : CL;
        return;
    }
    bool peonia = tp < 0.5;
    float n = peonia ? 12.0 : 8.0;
    for (int i = 0; i < 12; i++) {
        float fi = float(i);
        if (fi >= n) break;
        float a = radians(fi * 360.0 / n + (peonia ? 0.0 : 22.5));
        bool corto = peonia && mod(fi, 2.0) > 0.5;
        float tam = r * (corto ? 0.62 : (peonia ? 1.0 : 1.15)), tiro = cae * (peonia ? 1.0 : 1.8);
        float h = (peonia || ed > 3.5) ? hueco : hueco * 0.45;
        float smax = floor(tam * abre + 0.5);
        vec2 ult = vec2(-99.0);
        for (int j = 1; j <= 14; j++) {
            float s = float(j);
            if (s > smax) break;
            float k = s / tam;
            if (k < h) continue;
            vec2 p = vec2(cx + cos(a) * s, cy + sin(a) * s * 0.75 + tiro * k * k);
            vec3 c = C;
            if (ed < 3.5) c = k < (ed < 2.5 ? 0.55 : (peonia ? 0.0 : 0.50)) ? CL : C;
            else if (ed > 4.5) {
                if (hw(fi, s, sem + ed) > (ed < 5.5 ? 0.50 : 0.25)) continue;
                c = ed < 5.5 ? AS : mix(AS, R1, 0.4);
            }
            if (fueEn(cell, p, paso, parte)) col = c;
            ult = p;
        }
        if (ult.x < -90.0) continue;
        if (ed > 1.5 && ed < 3.5 && !corto && fueEn(cell, ult, paso, parte)) col = PU;
        if (ed > 3.5 && ed < 4.5 && fueEn(cell, ult, paso, parte)) col = mod(fi + sem, 3.0) < 0.5 ? PU : AS;
        if (!peonia && ed > 2.5 && ed < 4.5 && fueEn(cell, ult + vec2(0.0, 2.0), paso, parte)) col = ed < 3.5 ? C : AS;
    }
    if (ed < 1.5) {     // fogonazo: estrella casi blanca
        float m = abs(d.x) + abs(d.y);
        if ((m > 1.5 && m < 2.5 && (d.x == 0.0 || d.y == 0.0 || abs(d.x) == 1.0)) || (abs(d.x) == 1.0 && abs(d.y) == 1.0)) col = CL;
        if (m < 1.5) col = BLANCO;
    }
    if (ed > 1.5 && ed < 2.5 && fueEn(cell, vec2(cx, cy), paso, parte)) col = BLANCO;
    if (ed > 2.5 && ed < 3.5 && peonia && fueEn(cell, vec2(cx, cy), paso, parte)) col = C;
    if (!peonia && ed > 3.5 && ed < 5.5) {     // chisporroteo de la palmera
        for (int j = 0; j < 5; j++) {
            float fj = float(j), h1 = hw(fj, sem, ed), h2 = hw(fj, sem, ed + 9.0);
            if (fueEn(cell, vec2(cx + (h1 - 0.5) * 2.0 * r, cy + (h2 - 0.2) * 1.5 * r + cae * 0.5), paso, parte)) col = mod(fj, 2.0) < 0.5 ? PU : C;
        }
    }
}
void fuegos(inout vec3 col, vec2 cell, bool agua) {
    if (fu0.w < -0.5 && fu1.w < -0.5 && fu2.w < -0.5) return;
    float lm = lum(col), claro = clamp((lm - 0.20) / 0.15, 0.0, 1.0);
    float resto = 1.0, suma = 0.0, tope = 0.0;
    vec3 acum = vec3(0.0);
    fueLuz(col, lm, claro, cell, fu0, resto, suma, acum, tope);
    fueLuz(col, lm, claro, cell, fu1, resto, suma, acum, tope);
    fueLuz(col, lm, claro, cell, fu2, resto, suma, acum, tope);
    if (suma > 0.0) col = mix(col, acum / suma, min(1.0 - resto, tope));
    if (!agua) return;
    float paso = floor(time * 4.0 + 0.5);
    estallido(col, cell, fu0, paso);
    estallido(col, cell, fu1, paso);
    estallido(col, cell, fu2, paso);
}

// ---- F5: album (album.js). El agua baja al 55 %; la ficha aparece/se va tramada (Bayer) con el oscurecido; pez real (fishBody) y fuente 3x5
float codAt(vec4 a, vec4 b, float i) {
    vec4 v = i < 7.5 ? a : b;
    float j = mod(i, 8.0); float k = floor(j / 2.0);
    float p = k < 0.5 ? v.x : (k < 1.5 ? v.y : (k < 2.5 ? v.z : v.w));
    float hi = floor((p + 0.5) / 40.0);
    return mod(j, 2.0) < 0.5 ? p - 40.0 * hi : hi;
}
bool letra(vec2 r, vec4 a, vec4 b) {
    if (r.y < -0.5 || r.y > 4.5 || r.x < -0.5 || r.x > 63.5) return false;
    float ci = floor(r.x / 4.0); float gx = r.x - ci * 4.0;
    if (gx > 2.5) return false;
    return glifo(codAt(a, b, ci), vec2(gx, r.y)) > 0.5;
}
void album(inout vec3 col, vec2 cell) {
    col *= 1.0 - 0.45 * alb.x;
    if (bay(cell) >= alb.x) return;
    vec3 papel = mix(hx(236.0, 246.0, 248.0), R7, NF * 0.5);
    vec3 oro = hx(236.0, 198.0, 104.0); vec3 oro2 = hx(166.0, 124.0, 48.0);
    // puntos de pagina (2x2 cada 4 px) o «i/n»
    vec2 rp = cell - alp.xy;
    if (alp.z > 0.5) { if (letra(rp, at5, vec4(0.0))) { col = R5; return; } }
    else if (alb.z > 1.5 && rp.y > -0.5 && rp.y < 1.5 && rp.x > -0.5 && rp.x < alb.z * 4.0 - 2.5 && mod(rp.x, 4.0) < 1.5) {
        col = abs(floor(rp.x / 4.0) - alb.w) < 0.5 ? R7 : R3; return;
    }
    vec2 r = cell - alc.xy;
    float w = alc.z; float h = alc.w;
    if (r.x < -0.5 || r.y < -0.5 || r.x > w - 0.5 || r.y > h - 0.5) return;
    bool bx = r.x < 0.5 || r.x > w - 1.5; bool by = r.y < 0.5 || r.y > h - 1.5;
    if (bx && by) return;                                     // esquinas cortadas
    if (bx || by) { col = alb.y > 0.5 ? (mod(cell.x + cell.y, 2.0) < 0.5 ? oro : oro2) : R3; return; }
    col = bay(cell) > 0.9 ? R0 : FON;                         // fondo: agua honda con alguna mota
    fishShadow(col, cell, apa, apb, apc, apd, ape);
    fishBody(col, cell, apa, apb, apc, apd, ape);
    if (letra(cell - vec2(alx.x, alx.w), at0, vec4(0.0))) col = alb.y > 0.5 ? oro : papel;
    else if (letra(cell - vec2(alx.y, alx.w + 6.0), at1, at2)) col = R6;
    else if (letra(cell - vec2(alx.z, alx.w + 12.0), at3, at4)) col = R5;
}

#endif
void main() {
    vec2 cell = min(floor(qt_TexCoord0 * artSize), artSize - 1.0);
    WT = mom.x; WN = mom.y; NF = mom.z;
    float wd = 1.0 - WT - WN;
    R0 = vec3(0.059, 0.169, 0.259) * wd + vec3(0.133, 0.149, 0.251) * WT + vec3(0.031, 0.078, 0.122) * WN;
    R1 = vec3(0.071, 0.196, 0.290) * wd + vec3(0.165, 0.184, 0.290) * WT + vec3(0.039, 0.094, 0.149) * WN;
    R2 = vec3(0.106, 0.290, 0.400) * wd + vec3(0.239, 0.267, 0.400) * WT + vec3(0.063, 0.149, 0.227) * WN;
    R3 = vec3(0.165, 0.416, 0.525) * wd + vec3(0.400, 0.345, 0.478) * WT + vec3(0.094, 0.212, 0.314) * WN;
    R4 = vec3(0.216, 0.522, 0.604) * wd + vec3(0.561, 0.392, 0.502) * WT + vec3(0.129, 0.275, 0.373) * WN;
    R5 = vec3(0.322, 0.627, 0.698) * wd + vec3(0.753, 0.498, 0.471) * WT + vec3(0.188, 0.349, 0.478) * WN;
    R6 = vec3(0.435, 0.702, 0.761) * wd + vec3(0.890, 0.639, 0.435) * WT + vec3(0.247, 0.400, 0.533) * WN;
    R7 = vec3(0.824, 0.941, 0.933) * wd + vec3(1.000, 0.886, 0.651) * WT + vec3(0.561, 0.690, 0.800) * WN;
    FON = vec3(0.047, 0.133, 0.212) * wd + vec3(0.106, 0.118, 0.200) * WT + vec3(0.024, 0.059, 0.098) * WN;
    if (amb.w > 0.0) {
        R0 = mix(R0, amb.rgb, amb.w); R1 = mix(R1, amb.rgb, amb.w); R2 = mix(R2, amb.rgb, amb.w); R3 = mix(R3, amb.rgb, amb.w);
        R4 = mix(R4, amb.rgb, amb.w); R5 = mix(R5, amb.rgb, amb.w); R6 = mix(R6, amb.rgb, amb.w); R7 = mix(R7, amb.rgb, amb.w);
        FON = mix(FON, amb.rgb, amb.w);
    }
#ifndef SIN_F4
    if (car.x > 0.0) {      // F4, cargando: el agua 14 % hacia el calido #e3a36f
        vec3 cal = hx(227.0, 163.0, 111.0);
        R0 = mix(R0, cal, car.x); R1 = mix(R1, cal, car.x); R2 = mix(R2, cal, car.x); R3 = mix(R3, cal, car.x);
        R4 = mix(R4, cal, car.x); R5 = mix(R5, cal, car.x); R6 = mix(R6, cal, car.x); R7 = mix(R7, cal, car.x);
        FON = mix(FON, cal, car.x);
    }
#endif
    if (llu.y > 0.5) {      // F2, tormenta: un fotograma de relampago = toda la rampa un tono mas clara
        FON = R0; R0 = R1; R1 = R2; R2 = R3; R3 = R4; R4 = R5; R5 = R6; R6 = R7; R7 = mix(R7, BLANCO, 0.35);
    }
    FLOTA = false; CAMINO = false;
    float n = floor(time * 4.0 + 0.5);

    vec3 col = water(cell, n);
    WCOL = col;
    nubes(col, cell);
#ifdef T2FULL
    garza(col, cell);
#endif
    rocks(col, cell);
    fondoSprites(col, cell);
    orillaSeca(col, cell);
#ifdef T2FULL
    renacuajos(col, cell);
#endif
    eggs(col, cell);
    fishShadow(col, cell, f0a, f0b, f0c, f0d, f0e);
    fishShadow(col, cell, f1a, f1b, f1c, f1d, f1e);
    fishShadow(col, cell, f2a, f2b, f2c, f2d, f2e);
    fishShadow(col, cell, f3a, f3b, f3c, f3d, f3e);
    fishShadow(col, cell, f4a, f4b, f4c, f4d, f4e);
    fishShadow(col, cell, f5a, f5b, f5c, f5d, f5e);
    aleShadow(col, cell, al0); aleShadow(col, cell, al1); aleShadow(col, cell, al2); aleShadow(col, cell, al3);
    aleShadow(col, cell, al4); aleShadow(col, cell, al5); aleShadow(col, cell, al6); aleShadow(col, cell, al7);
    fishBody(col, cell, f0a, f0b, f0c, f0d, f0e);
    fishBody(col, cell, f1a, f1b, f1c, f1d, f1e);
    fishBody(col, cell, f2a, f2b, f2c, f2d, f2e);
    fishBody(col, cell, f3a, f3b, f3c, f3d, f3e);
    fishBody(col, cell, f4a, f4b, f4c, f4d, f4e);
    fishBody(col, cell, f5a, f5b, f5c, f5d, f5e);
    aleBody(col, cell, al0); aleBody(col, cell, al1); aleBody(col, cell, al2); aleBody(col, cell, al3);
    aleBody(col, cell, al4); aleBody(col, cell, al5); aleBody(col, cell, al6); aleBody(col, cell, al7);
    grains(col, cell, pi0); grains(col, cell, pi1); grains(col, cell, pi2);
    grains2(col, cell, pi0); grains2(col, cell, pi1); grains2(col, cell, pi2);
    hojasOtono(col, cell);
    petalos(col, cell);
    if (lil3.w > 0.5) ring(col, cell, lil3.xy, 11.0, 0.35);
#ifndef SIN_F4
    if (mus.w > 0.0) ring(col, cell, mus.xy, mus.z, mus.w);     // F4, musica: anillo suave que sale de debajo del nenufar grande
#endif
    if (nen.x < 0.5) lilyShadow(col, cell, lily.xy, 8.0);
    if (nen.y < 0.5) lilyShadow(col, cell, lily.zw, 5.0);
    if (nen.z < 0.5) lilyShadow(col, cell, lil3.xy, 8.0);
    if (ver.x > 0.5) lilyShadow(col, cell, ver.xy, 6.0);
    if (ver.z > 0.5) lilyShadow(col, cell, ver.zw, 6.0);
    lilyLeaf(col, cell, lily.xy, 8.0);
    lilyLeaf(col, cell, lily.zw, 5.0);
    lilyLeaf(col, cell, lil3.xy, 8.0);
    if (ver.x > 0.5) lilyLeaf(col, cell, ver.xy, 6.0);
    if (ver.z > 0.5) lilyLeaf(col, cell, ver.zw, 6.0);
    hieloC(col, cell);
    escarchaEsquinas(col, cell);
    nieveQuieta(col, cell);
    copos(col, cell);
    lotoHoja(col, cell, lily.xy + vec2(-1.0, -2.0), loto.x, loto.y);
    if (ver.x > 0.5) lotoHoja(col, cell, ver.xy + vec2(-1.0, -2.0), loto.x, 0.0);
    rana(col, cell);
#ifdef T2FULL
    ranaAire(col, cell);
#endif
    libelula(col, cell, lib);
    libelula(col, cell, lib2);
    lotoAgua(col, cell, lo0); lotoAgua(col, cell, lo1); lotoAgua(col, cell, lo2); lotoAgua(col, cell, lo3);
    wave(col, cell, on0); wave(col, cell, on1); wave(col, cell, on2); wave(col, cell, on3);
#ifndef SIN_F2
    lluvia(col, cell);
    crestas(col, cell);
#endif
#ifndef SIN_F4
    gota(col, cell);
#endif
    hundimiento(col, cell);
    bubble(col, cell, bu0); bubble(col, cell, bu1); bubble(col, cell, bu2);
    brillo(col, cell, bri0); brillo(col, cell, bri1);
#ifdef T2FULL
    fanLuz(col, cell);
    fanChispas(col, cell);
    fanCuerpo(col, cell);
    piedra(col, cell);
#endif
#ifdef T2FULL
    bool agua = eqc(col, WCOL);     // F4: agua libre (los reflejos de farolillos y fuegos no pisan peces, nenufares ni sprites)
#endif
    col = lunaLuz(col, cell);
    lunaRef(col, cell);
#ifdef T2FULL
    lunaTibia(col, cell);
    fugaz(col, cell);
#endif
    niebla(col, cell);
#ifdef T2FULL
    // F7: los farolillos salen del shader de calma y van al completo (Re.pesado los pide en sus 4 fechas): en la calma costaban 1,3-1,9 pt de
    // GPU TODOS los dias aunque no los hubiera (biseccion de F7, filas f7bis* de medir/resultados.csv); dos intentos de abaratarlos no bajaron
    farolillos(col, cell, agua);
    fuegos(col, cell, agua);
#endif
#ifndef SIN_F4
    luciernagas(col, cell);
#endif
#ifdef T2FULL
    burbujaPez(col, cell);
    if (alb.x > 0.0) album(col, cell);
#endif
    fragColor = vec4(col, 1.0) * qt_Opacity;
}
