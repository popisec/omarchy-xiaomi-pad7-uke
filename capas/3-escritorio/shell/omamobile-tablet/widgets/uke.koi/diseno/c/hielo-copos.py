#!/usr/bin/env python3
"""hielo-copos.py — VERSIÓN C del estanque helado de uke.koi (ronda C, 6-dic-2026).

Qué define (DISENO §8.1 y §9, helada ≤ 2 °C):
  · HIELO en tres grados: 1 = escarcha fina en las esquinas (la «mañana más fría» de CIUDAD-EJEMPLO), 2 = hielo en las orillas,
    3 = helada fuerte. Los grados 2 y 3 son el MISMO campo con un número G mayor (el hielo crece, no se cambia de dibujo).
  · ESCARCHA sobre los nenúfares (el nenúfar es el de A, intacto debajo).
  · COPOS: cómo caen (tamaño y sombra según la altura) y cómo se posan (en el agua se funden con un anillo; en el
    hielo y en las hojas se quedan).
  · Peces vistos BORROSOS bajo el hielo (mezcla fija con el color del hielo + tramado Bayer fijo).

Reglas (todas portables al shader, evaluadas en el centro del píxel de arte; nada depende del tiempo salvo los copos):
  campo   s(x,y) = G·alcance(x,y) + base − d_orilla(x,y)   (alcance = ruido de valor lento, negativo en parte de la
          orilla → ahí el agua toca el borde y el hielo NO hace marco; d con las esquinas redondeadas)
  placas  = celdas de Voronoi de 6,5 px: una celda ENTERA se hiela si s(su punto) > 0 → frente anguloso, de placas;
          alguna celda suelta delante del frente es un témpano
  capas   = hielo fino (deja ver el agua y, borroso, el pez) → hielo azul con lustre en diagonal, grietas (los bordes
          de una segunda red de celdas de 13 px), brillos «/» y burbujas → hielo viejo con ventisqueros de nieve
  luz     = arriba-izquierda, mirando la zona de los 4 vecinos: canto casi blanco (cálido: sol bajo de la mañana) donde
          el hielo mira a la luz y 1 px de reflejo claro en el agua; canto azul y 1 px de sombra en el agua donde no.

Animación (6–8 fps para los copos; el resto, casi quieto):
  · el hielo no se mueve; G sube o baja despacio (horas) y cada placa que entra aparece tramada 25→50→75→100 %;
  · los témpanos sueltos se mecen 1 px con el reloj lento del agua; una chispa (punto→cruz→punto) cada 1–2 s;
  · cada copo: 3–4 s de caída derivando con el viento; altura alta = cruz de 5 px con la sombra a (+3,+5), media =
    2 px con sombra a (+2,+3), baja = 1 px con sombra a (+1,+1); al tocar AGUA: punto → anillo de 4 px → anillo
    abierto tramado → nada; al tocar HIELO, hoja o piedra: se queda (máx. ~40; el más viejo se apaga);
  · los peces van al 30 % y se ven a través del hielo fino; bajo el azul solo queda su fantasma.

Al shader: zona(x,y) son 2 búsquedas de Voronoi (3×3 celdas) y 3 lecturas de ruido; como el hielo es estático conviene
calcularla una vez por cambio de G en una textura de 212×80 (zona + tipo) y que pond.frag solo la lea.

Uso:  python3 hielo-copos.py [DIR_SALIDA]   (por defecto docs/planes/koi-ab/c/ del repo)
      → hielo-copos-c.png (mismo encuadre que -a/-b: 80×40 ×8), hielo-copos-tira.png, hielo-copos.json
"""
import math, os, sys, json, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer
from maqueta_b import hsh

ID = "hielo-copos"

# ---- paleta del hielo. Reutiliza los tonos que ya tenían A y B y añade DOS (sombra del hielo y canto al sol). Lo demás
# (hielo fino, grietas, lustre, migas) son mezclas FIJAS de estos con la paleta del agua del momento: ver tonos().
NIEVE   = hexc("#f0f8fb")   # (B: HIELO_R) nieve, cantos iluminados, copos, brillos
HIELO_G = hexc("#d6ebf1")   # (B: HIELO_G) hielo viejo de la orilla
HIELO_F = hexc("#a8cfdc")   # (A y B)     hielo azul
HIELO_S = hexc("#7fabc2")   # NUEVO: el tono de sombra del hielo (canto que no mira a la luz, sombra de un copo)
BRAZO   = hexc("#bcd6e0")   # (B) brazos tenues del copo
CANTO   = hexc("#fff2e0")   # NUEVO: el canto del hielo que mira al sol bajo de la mañana (blanco apenas cálido; a
                            # mediodía sería NIEVE y por la tarde tiraría al «destello» de la tarde): es lo que da la hora
AGUA, FINO, HIELO, GRUESO = 0, 1, 2, 3     # zonas, de la más baja a la más alta
T_FINO = 3.0        # una placa cuyo punto está a menos de esto del frente es hielo fino
T_GRUESO = 12.0     # a más de esto del frente, hielo viejo con nieve
CEL = 6.5           # tamaño de las placas
CEL_G = 13.0        # tamaño de la red de grietas del hielo macizo
K_FINO = .45        # cuánto azul de hielo lleva el hielo fino (el resto es el agua de debajo)


def vn(x, y, s):
    """Ruido de valor (rejilla de hashes, interpolación suave). El shader: mismo hash, mismo smoothstep."""
    x0, y0 = math.floor(x), math.floor(y); fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hsh(x0, y0, s), hsh(x0 + 1, y0, s); c, d = hsh(x0, y0 + 1, s), hsh(x0 + 1, y0 + 1, s)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def celdas(x, y, s, cel=CEL):
    """Las dos celdas de Voronoi más cercanas: (d1, d2, (cx, cy, px, py) de la 1.ª, ídem de la 2.ª). Puntos FIJOS."""
    gx, gy = math.floor(x / cel), math.floor(y / cel); out = []
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            cx, cy = gx + i, gy + j
            px = (cx + .08 + .84 * hsh(cx, cy, s + 1)) * cel; py = (cy + .08 + .84 * hsh(cx, cy, s + 2)) * cel
            out.append((math.hypot(x - px, y - py), cx, cy, px, py))
    out.sort()
    return out[0][0], out[1][0], out[0][1:], out[1][1:]


class Helada:
    """El campo de hielo de un lienzo. G: 1 = hielo en las orillas … 2,3 = helada fuerte. `base` suma píxeles de
    alcance por igual en toda la orilla (en la helada fuerte no queda orilla sin hielo)."""
    def __init__(self, w, h, G, sem=5, base=0.0, escala=22.0):
        self.w, self.h, self.G, self.sem, self.base, self.escala = w, h, G, sem, base, escala
        self._z = {}

    def d_orilla(self, x, y):
        """Distancia a la orilla, con las esquinas redondeadas (radio 9): el hielo no dibuja un rectángulo."""
        dx, dy = min(x, self.w - x), min(y, self.h - y); R0 = 9.0
        if dx < R0 and dy < R0: return R0 - math.hypot(R0 - dx, R0 - dy)
        return min(dx, dy)

    def alcance(self, x, y):
        """Hasta dónde llega el hielo desde la orilla más cercana (px). Negativo = esa orilla no se hiela: el agua
        toca el borde y el hielo NO hace marco."""
        e = self.escala
        return 20.0 * vn(x / e + 3.1, y / e + 7.7, self.sem) ** 1.5 + 3.0 * vn(x / 7.0, y / 7.0, self.sem + 9) - 5.0

    def s(self, x, y):
        return self.G * self.alcance(x, y) + self.base - self.d_orilla(x, y)

    def zona(self, x, y):
        """→ (zona, tipo). Es LA regla: el shader la evalúa en el píxel y en sus 4 vecinos (para los cantos)."""
        k = (x, y)
        if k in self._z: return self._z[k]
        x, y = min(max(x, 0), self.w - 1), min(max(y, 0), self.h - 1)              # fuera del lienzo: como el borde
        k = (x, y)
        if k in self._z: return self._z[k]
        qx, qy = x + .5, y + .5
        d1, d2, c1, c2 = celdas(qx, qy, self.sem)
        s1, s2, sp = self.s(c1[2], c1[3]), self.s(c2[2], c2[3]), self.s(qx, qy)
        junta = d2 - d1 < .75
        i1, i2 = c1[0] * 131 + c1[1], c2[0] * 131 + c2[1]
        z = AGUA; tipo = None
        if s1 > 0:
            if s1 <= T_FINO: z = FINO
            elif sp + 1.2 * vn(qx / 3.5, qy / 3.5, self.sem + 5) > T_GRUESO: z = GRUESO
            else: z = HIELO
            if z == FINO and junta:
                if s2 <= 0 and d2 - d1 < .35: z = AGUA                             # el canto de la placa, algo roído
                elif 0 < s2 <= T_FINO and hsh(min(i1, i2), max(i1, i2), 4) < .50: tipo = "canal"   # asoma el agua
            if z == FINO and tipo is None:
                # cada placa fina lleva su brillo: un trazo «/» de 3 px arriba-izquierda de su punto (cristal)
                ux, uy = math.floor(qx - c1[2]), math.floor(qy - c1[3])
                if ux + uy == -2 and -2 <= ux <= 0 and hsh(c1[0], c1[1], self.sem + 15) < .7: tipo = "brillo"
            if z in (HIELO, GRUESO):
                # grietas: los bordes de una SEGUNDA red de celdas, grande (13 px): líneas largas que se juntan en Y
                e1, e2, g1, g2 = celdas(qx, qy, self.sem + 40, CEL_G)
                j1, j2 = g1[0] * 131 + g1[1], g2[0] * 131 + g2[1]
                if e2 - e1 < .62 and hsh(min(j1, j2), max(j1, j2), 6) < .62: tipo = "grieta"
        elif -5.0 < s1 < -1.5 and hsh(c1[0], c1[1], self.sem + 7) < .22:
            # témpanos sueltos delante del frente: la misma celda, encogida (queda un canal de agua alrededor)
            if d2 - d1 > 2.8 and d1 < CEL * .40: z = FINO; tipo = "tempano"
        r = (z, tipo); self._z[k] = r
        return r


def tonos(L):
    """Los colores derivados: mezclas FIJAS de la paleta del agua del momento con el hielo (el shader las precalcula)."""
    p = L.pal; fino = mix(p[1], HIELO_F, K_FINO)
    return dict(fino=fino, fino_claro=mix(fino, HIELO_F, .30), fino_sombra=mix(fino, p[0], .30),
                tempano=mix(p[1], HIELO_F, K_FINO + .16), canal=mix(p[0], HIELO_F, .12), grieta=mix(p[1], HIELO_F, .50),
                lustre=mix(HIELO_F, HIELO_G, .45), miga=mix(p[2], HIELO_F, .55))


def bajo_hielo(L, c, x, y, zona, base, T):
    """Lo que se ve A TRAVÉS del hielo (sin transparencia real: mezclas fijas + tramado Bayer fijo en pantalla).
    Fino:  el dibujo del agua sigue, reducido a dos tonos; un pez se ve BORROSO: sus colores mezclados con el hielo
           al 30 % en un píxel y al 62 % en el siguiente (damero suave de dos mezclas; se le reconoce la forma).
    Azul:  queda su fantasma: mezclas al 60 % y al 85 %.
    Viejo: no se ve nada."""
    p = L.pal
    if zona == FINO:
        if c in p[:2]: return base
        if c in p[2:4]: return T["fino_claro"]
        if c == p[4]: return T["fino_sombra"]                        # sombras (de pez, de hoja): apenas
        return mix(c, base, .30) if bayer(x, y) > .5 else mix(c, base, .62)
    if zona == HIELO and c not in p:
        return mix(c, base, .60) if bayer(x, y) > .5 else mix(c, base, .85)
    return base


def hielo_c(L, hel, protegidos=()):
    """Pinta el hielo sobre lo que ya hay en el lienzo (agua, piedras, algas, peces). `protegidos`: píxeles que quedan
    por encima del hielo (hojas de nenúfar, piedras del camino)."""
    p = L.pal; baja = {p[2]: p[1], p[1]: p[0], p[0]: p[4], p[3]: p[1]}; T = tonos(L)
    sube = {p[4]: p[1], p[0]: p[2], p[1]: p[2], p[2]: T["miga"]}
    orig = [fila[:] for fila in L.px]
    Z = lambda a, b: hel.zona(a, b)[0]
    for y in range(L.h):
        for x in range(L.w):
            if (x, y) in protegidos: continue
            z, tipo = hel.zona(x, y)
            luz = min(Z(x - 1, y), Z(x, y - 1))        # la zona más baja del lado de la luz (arriba-izquierda)
            som = min(Z(x + 1, y), Z(x, y + 1))        # ídem del lado de la sombra
            c0 = orig[y][x]; es_agua = c0 in p
            if z == AGUA:
                if max(Z(x - 1, y), Z(x, y - 1)) != AGUA:            # sombra del hielo sobre el agua (1 px)
                    if c0 in baja: L.px[y][x] = baja[c0]
                elif max(Z(x + 1, y), Z(x, y + 1)) >= HIELO:         # y al otro lado, su reflejo claro (1 px)
                    if c0 in sube: L.px[y][x] = sube[c0]
                elif c0 in p[:4] and hsh(x, y, hel.sem + 3) < .045 and any(   # aguanieve: migas junto al frente
                        Z(x + a, y + b) != AGUA for a, b in ((-2, 0), (2, 0), (0, -2), (0, 2))):
                    L.px[y][x] = T["miga"]
                continue
            if z == FINO:
                base = T["tempano"] if tipo == "tempano" else T["fino"]
                c = bajo_hielo(L, c0, x, y, FINO, base, T)
                if tipo == "canal": c = T["canal"] if es_agua else c
                elif luz == AGUA and (es_agua or bayer(x, y) < .5): c = HIELO_G          # canto que mira a la luz
                elif tipo == "brillo" and es_agua and som != AGUA: c = HIELO_F
                elif max(Z(x - 1, y), Z(x, y - 1)) > FINO and es_agua: c = T["fino_sombra"]  # sombra del escalón
                L.px[y][x] = c; continue
            if z == HIELO:
                c = bajo_hielo(L, c0, x, y, HIELO, HIELO_F, T)
                if tipo == "grieta": c = T["grieta"]
                elif luz < HIELO: c = CANTO                          # canto iluminado (el hielo azul es un escalón)
                elif som == AGUA: c = HIELO_S                        # canto en sombra: el grosor del hielo
                elif c == HIELO_F:
                    # lustre: bandas anchas en diagonal un punto más claras (el cielo reflejado), fijas en el hielo
                    if (x + y + 5.0 * vn(x / 9.0, y / 9.0, hel.sem + 50)) % 16.0 < 4.2: c = T["lustre"]
                    # brillos fríos: dos trazos «/» por bloque de 17×11 (el signo de «esto brilla»)
                    bx, by = x // 17, y // 11
                    gx = bx * 17 + 4 + int(hsh(bx, by, hel.sem + 21) * 9); gy = by * 11 + 3 + int(hsh(bx, by, hel.sem + 22) * 5)
                    if x + y == gx + gy and abs(x - gx) <= 2: c = NIEVE
                    elif x + y == gx + gy + 3 and 1 <= x - gx <= 2: c = NIEVE
                    elif hsh(x, y, hel.sem + 12) < .012: c = NIEVE                # burbujas atrapadas
                L.px[y][x] = c; continue
            # hielo viejo de la orilla, con ventisqueros de nieve encima
            c = HIELO_G
            if luz < GRUESO: c = CANTO
            elif som < GRUESO: c = HIELO_F
            elif vn(x / 6.0 + y / 11.0, y / 4.0, hel.sem + 31) > .47: c = NIEVE
            elif tipo == "grieta": c = HIELO_F
            L.px[y][x] = c


# ---- grado 1: escarcha fina en las esquinas ------------------------------------------------------------------------
HELECHO = ["N........",         # cristal en helecho: nace en la esquina y crece en diagonal, con barbas hacia delante
           ".N.......",
           "..Naa....",
           "..aN.....",
           "..a.Naa..",
           "....aa...",
           "....a.aa.",
           "......aa.",
           "........a"]
AGUJAS = [["N.", "Na", "a.", "a."],      # agujas que crecen del borde hacia dentro (se dibujan giradas según el lado)
          ["N", "a", "a"],
          [".N", "aN", ".a", ".a", ".a"],
          ["N", "a"]]
ESQUINAS = [(0, 0, 1.0), (1, 0, .7), (0, 1, .85), (1, 1, 1.1)]     # (¿derecha?, ¿abajo?, tamaño): no son iguales


def escarcha_esquinas(L, sem=2, protegidos=()):
    """Grado 1. SOLO en las cuatro esquinas (cada una de un tamaño): una costra blanca de 1–3 px que se afila por
    los dos lados hasta quedarse en puntos sueltos (~34 px por el lado largo, ~20 por el corto), con 1 px lechoso
    delante que deja ver el agua; agujas de 2–5 px que crecen hacia dentro, cada vez más cortas, y un cristal en
    helecho en la diagonal. Es el mismo lenguaje del hielo (blanco a la luz, azul, velo), en miniatura."""
    w, h = L.w, L.h; T = tonos(L); p = L.pal
    orig = [fila[:] for fila in L.px]
    blancos = (NIEVE, HIELO_G, HIELO_F)
    def put(x, y, c, solo_agua=True):
        if not (0 <= x < w and 0 <= y < h) or (x, y) in protegidos: return
        if solo_agua and orig[y][x] not in p and L.px[y][x] not in blancos: return
        L.px[y][x] = c
    pal = {"N": NIEVE, "a": HIELO_F}
    for (der, aba, k) in ESQUINAS:
        q = der + 2 * aba; Lh, Lv = 34.0 * k, 20.0 * k
        loc = lambda i, j: ((w - 1 - i) if der else i, (h - 1 - j) if aba else j)
        gh = lambda i: 4.4 * k * max(0.0, 1 - i / Lh) ** 1.5          # grosor de la película junto al borde horizontal
        gv = lambda j: 4.4 * k * max(0.0, 1 - j / Lv) ** 1.5          # ídem junto al vertical
        for j in range(int(Lv) + 2):
            for i in range(int(Lh) + 2):
                r1 = .8 * (vn(i / 2.5, q * 9.1, sem) - .5); r2 = .8 * (vn(q * 7.7, j / 2.5, sem + 1) - .5)
                red = (math.hypot(7 * k - i - .5, 7 * k - j - .5) - 5.6 * k) if (i < 7 * k and j < 7 * k) else -9
                e = max(gh(i) + r1 - j - .5, gv(j) + r2 - i - .5, red)
                x, y = loc(i, j)
                if e > 1.9: put(x, y, NIEVE if hsh(i, j, sem + q) < .8 else HIELO_G, False)
                elif e > .9: put(x, y, HIELO_G if (i + j) % 2 == 0 else HIELO_F, False)
                elif e > 0 and 0 <= x < w and 0 <= y < h and (x, y) not in protegidos:
                    L.px[y][x] = bajo_hielo(L, orig[y][x], x, y, FINO, T["fino"], T)
        for eje, largo, g in ((0, Lh, gh), (1, Lv, gv)):              # agujas por los dos lados
            a = 9.0 * k; n = 0
            while a < largo - 2:
                sp = AGUJAS[(n + q) % 3] if largo - a > 9 else AGUJAS[3]
                b0 = int(g(a) + .3)
                for jj, fila in enumerate(sp):
                    for ii, ch in enumerate(fila):
                        if ch == ".": continue
                        i, j = (int(a) + ii, b0 + jj) if eje == 0 else (b0 + jj, int(a) + ii)
                        put(*loc(i, j), pal[ch])
                a += 3 + int(hsh(n, q * 2 + eje, sem + 5) * 3); n += 1
            for d in (1, 3, 6):                                        # la película acaba en puntos sueltos
                i, j = (int(largo) + d, 0) if eje == 0 else (0, int(largo) + d)
                put(*loc(i, j), HIELO_F)
        o = int(5.0 * k)
        for jj, fila in enumerate(HELECHO):
            for ii, ch in enumerate(fila):
                if ch != ".": put(*loc(o + ii, o + jj), pal[ch])


# ---- nenúfar con escarcha -------------------------------------------------------------------------------------------
def encima(L, dibuja):
    """Dibuja algo con las funciones aprobadas (nenúfar de A, piedras del camino de B) y devuelve sus píxeles, sin
    contar la sombra: el hielo los respeta (quedan por encima) y la sombra queda debajo del hielo."""
    antes = [fila[:] for fila in L.px]; dibuja()
    return {(x, y) for y in range(L.h) for x in range(L.w) if L.px[y][x] != antes[y][x] and L.px[y][x] != L.pal[4]}


def escarcha_hoja(L, cx, cy, r, hoja, fuerza=1.0, sem=3):
    """El nenúfar de A, intacto, y encima: el verde un punto más frío; una COSTRA continua de cristales en el medio
    borde que mira a la luz (blanco y azul claro alternos); por dentro de la costra, un velo de escarcha (verde
    menta) a puntos; las venas espolvoreadas y un par de cristales sueltos. fuerza .6 = mañana fría (costra corta),
    1 = helada, 1.5 = helada fuerte (la costra da casi toda la vuelta y el velo se cierra)."""
    menta = mix(M.HOJA, HIELO_G, .55)
    for (x, y) in hoja:
        dx, dy = x - cx, y - cy; d2 = dx * dx + dy * dy; hh = hsh(x, y, sem)
        c = mix(L.px[y][x], hexc("#9fc4cf"), min(.26, .16 * fuerza))
        cara = -(dx + dy) / (r * 1.4142)                               # 1 = mira a la luz, −1 = a la sombra
        lim = .62 - .62 * fuerza                                        # hasta dónde da la vuelta la costra
        if d2 > (r - 1) ** 2 + 1 and cara > lim: c = NIEVE if (dx - dy) % 2 == 0 else HIELO_G
        elif d2 > (r - 2) ** 2 and cara > lim + .12 and ((dx + 2 * dy) % 3 != 0 or fuerza > 1.3): c = menta
        elif (dx == 0 and dy < -1) or (dy == 0 and dx < -1): c = menta
        elif d2 <= (r - 3) ** 2 and hh < .05 * fuerza: c = NIEVE
        L.px[y][x] = c


# ---- copos ---------------------------------------------------------------------------------------------------------
def _sombra_copo(L, hel, x, y, protegidos=()):
    if not (0 <= x < L.w and 0 <= y < L.h) or (x, y) in protegidos: return
    z = hel.zona(x, y)[0] if hel else AGUA
    if z == GRUESO: L.px[y][x] = HIELO_F
    elif z == HIELO: L.px[y][x] = HIELO_S
    elif z == FINO: L.px[y][x] = tonos(L)["fino_sombra"]
    elif L.px[y][x] in L.pal: L.px[y][x] = L.pal[4]


def copo(L, hel, x, y, alt, protegidos=()):
    """Un copo en el aire. alt 1 = recién entra (alto, cerca del ojo: cruz de 5 px y sombra lejos) … 0 = a punto de
    posarse (1 px, sombra pegada). La sombra se le acerca al bajar, igual que la del pez que se hunde."""
    if alt > .66:
        _sombra_copo(L, hel, x + 3, y + 5, protegidos); _sombra_copo(L, hel, x + 4, y + 5, protegidos)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(x + a, y + b, BRAZO)
        L.set(x, y, NIEVE)
    elif alt > .33:
        _sombra_copo(L, hel, x + 2, y + 3, protegidos)
        L.set(x, y, NIEVE); L.set(x + 1, y, BRAZO)
    else:
        _sombra_copo(L, hel, x + 1, y + 1, protegidos)
        L.set(x, y, NIEVE)


def copo_posado(L, hel, x, y, paso=9, protegidos=()):
    """paso 0, 1, 2… tras tocar. En el AGUA se funde: destello de 1 px → anillo de 4 px → anillo abierto tramado →
    nada. En el HIELO o en una hoja SE QUEDA: 1 px blanco (sobre hielo azul, con 1 px de sombra: un montoncito)."""
    z = hel.zona(x, y)[0] if hel else AGUA
    if (x, y) in protegidos: L.set(x, y, NIEVE); return
    if z == AGUA:
        d = L.pal[3]
        if paso == 0: L.set(x, y, NIEVE)
        elif paso == 1:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(x + a, y + b, d)
        elif paso == 2:
            for a, b in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                if bayer(x + a, y + b) > .45: L.set(x + a, y + b, d)
        return
    L.set(x, y, NIEVE)
    if paso >= 1 and z in (HIELO, FINO) and hel.zona(x + 1, y + 1)[0] == z:
        L.set(x + 1, y + 1, HIELO_S if z == HIELO else tonos(L)["fino_sombra"])


def destello(L, x, y, paso=1):
    """Chispa de escarcha sobre el hielo: punto → cruz → punto (3 fotogramas), una cada 1–2 s en un sitio distinto."""
    if paso == 1:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(x + a, y + b, HIELO_G)
    L.set(x, y, NIEVE)


# ---- escenas -------------------------------------------------------------------------------------------------------
def _arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im


COPOS_C = dict(   # el recorte de comparación: copos colocados a mano (en el widget salen de un hash por copo)
    altos=[(41, 6), (55, 25), (5, 23)], medios=[(31, 10), (75, 17), (47, 31), (21, 23)], bajos=[(36, 29), (56, 12), (13, 8), (70, 27)],
    posados=[(8, 5), (18, 3), (22, 12), (20, 33), (30, 36), (62, 34), (72, 37), (66, 29), (77, 32)], funde1=[(44, 35)], funde2=[(51, 8)],
    chispa=[(60, 31), (10, 13)])


def recorte(G=1.25, sem=229, copos=COPOS_C):
    """El encuadre del par A/B: 80×40, mismo agua (M.Lienzo día, t = 2, frío 22 %) y el mismo koi (el de B, aprobado)
    en el mismo sitio. Se añade un nenúfar pequeño (el de A) para enseñar la escarcha. G = 1,25: entre «hielo en las
    orillas» y «helada fuerte», con la semilla elegida para que la cola del koi quede bajo el hielo fino."""
    L = M.Lienzo(80, 40, "dia", t=2.0); B._frio(L)
    B.pez_b(L, 46, 20, .2, "adulto", "kohaku", 4, curva=.1)
    hoja = encima(L, lambda: M.nenufar(L, 66, 10, 6))
    hel = Helada(80, 40, G, sem)
    hielo_c(L, hel, hoja)
    escarcha_hoja(L, 66, 10, 6, hoja, 1.2)
    if copos:
        for (x, y) in copos["posados"]: copo_posado(L, hel, x, y, 9, hoja)
        for (x, y) in copos["funde1"]: copo_posado(L, hel, x, y, 1)
        for (x, y) in copos["funde2"]: copo_posado(L, hel, x, y, 2)
        for (x, y) in copos["chispa"]: destello(L, x, y)
        for (x, y) in copos["bajos"]: copo(L, hel, x, y, .2, hoja)
        for (x, y) in copos["medios"]: copo(L, hel, x, y, .5, hoja)
        for (x, y) in copos["altos"]: copo(L, hel, x, y, .9, hoja)
    return L, hel, hoja


# ---- el estanque entero (212×80) en cada grado ----------------------------------------------------------------------
def agua_fria(L, tinte, k):
    """El agua de A, teñida de gris frío y SIN cáusticas (§9: con helada no hay destellos de sol en el fondo)."""
    L.pal = [mix(c, hexc(tinte), k) for c in M.AGUA["dia"]]
    def agua(x, y):
        t = math.floor(L.t * 4) / 4
        v = math.sin(x * .11 + t * .7) + math.sin(y * .23 - t * .5 + x * .04) + math.sin((x + y) * .07 + t * .3)
        v = .5 + v * .16 + (bayer(x, y) - .5) * .30
        return L.pal[0] if v < .42 else L.pal[1] if v < .66 else L.pal[2]
    L.px = [[agua(x, y) for x in range(L.w)] for y in range(L.h)]


GRADOS = {   # grado: (tinte del agua, cuánto, G, base, fuerza de la escarcha en las hojas, velocidad de los peces)
    1: ("#8fb2c4", .20, 0.0, 0.0, 0.6, .6),
    2: ("#a9c4d4", .28, 1.15, 0.0, 1.0, .3),
    3: ("#a9c4d4", .34, 2.4, 5.0, 1.5, .3),
}
PECES = {    # dónde están los peces: con frío, lentos; con helada, casi quietos y hacia el centro; alguno bajo el hielo
    1: [(60, 28, 200, "adulto", "kohaku", 4, .5), (122, 54, -15, "adulto", "ogon", 2, -.4), (176, 46, 120, "viejo", "showa", 9, .25),
        (90, 64, 160, "joven", "sanke", 5, .6)],
    2: [(84, 34, 195, "adulto", "kohaku", 4, .2), (128, 50, -10, "adulto", "ogon", 2, -.15), (166, 50, 150, "viejo", "showa", 9, .1),
        (66, 56, 20, "joven", "sanke", 5, .25)],
    3: [(96, 36, 190, "adulto", "kohaku", 4, .12), (132, 48, -8, "adulto", "ogon", 2, -.1), (150, 56, 165, "viejo", "showa", 9, .08),
        (48, 42, 100, "joven", "sanke", 5, .15)],
}
SEM_ESTANQUE = 11


def nevada(L, hel, prot, sem=11, aire=24, posados=46, fundiendo=3):
    """Una nevada en un instante: copos posados (en hielo, hojas y piedras se quedan), dos o tres fundiéndose en el
    agua, y los del aire a tres alturas."""
    r = random.Random(sem)
    for _ in range(posados * 3):
        x, y = r.randint(1, L.w - 2), r.randint(1, L.h - 2)
        if (x, y) in prot or hel.zona(x, y)[0] != AGUA:
            copo_posado(L, hel, x, y, 9, prot); posados -= 1
            if posados <= 0: break
    n = 0
    while n < fundiendo:
        x, y = r.randint(8, L.w - 9), r.randint(8, L.h - 9)
        if hel.zona(x, y)[0] == AGUA and L.px[y][x] in L.pal: copo_posado(L, hel, x, y, 1 + n % 2); n += 1
    pts = sorted(((r.random(), r.randint(3, L.w - 6), r.randint(3, L.h - 7)) for _ in range(aire)))
    for alt, x, y in pts:
        if L.px[y][x] in L.pal or hel.zona(x, y)[0] != AGUA: copo(L, hel, x, y, alt, prot)


def estanque(grado, nieva=False, t=3.0, sem=SEM_ESTANQUE):
    tinte, k, G, base, fuerza, vel = GRADOS[grado]
    L = M.Lienzo(212, 80, "dia", t=t); agua_fria(L, tinte, k)
    B.piedras_b(L, 7, 9)
    for xa in (38, 44, 130, 196): B.algas_b(L, xa, 72 if xa != 130 else 14, 7, xa)
    for (x, y, ang, etapa, var, s_, curva) in PECES[grado]:
        B.pez_b(L, x, y, math.radians(ang), etapa, var, s_, curva=curva, fase=1.0 + x * .1)
    h1 = encima(L, lambda: M.nenufar(L, 158, 24, 8)); h2 = encima(L, lambda: M.nenufar(L, 22, 16, 5))
    piedras = encima(L, lambda: B.camino_b(L, 5))
    prot = h1 | h2 | piedras
    hel = Helada(212, 80, G, sem, base)
    if grado == 1: escarcha_esquinas(L, protegidos=prot); hel = None
    else: hielo_c(L, hel, prot)
    escarcha_hoja(L, 158, 24, 8, h1, fuerza); escarcha_hoja(L, 22, 16, 5, h2, fuerza)
    if grado == 3:                                             # la nieve cuaja también en las piedras del camino
        for (x, y) in piedras:
            if (x, y - 1) not in piedras and hsh(x, y, 3) < .8: L.px[y][x] = NIEVE
    if hel:                                                    # dos o tres chispas de escarcha sobre el hielo azul
        n = 0
        for i in range(400):
            x, y = int(hsh(i, 1, sem) * (L.w - 4)) + 2, int(hsh(i, 2, sem) * (L.h - 4)) + 2
            if all(hel.zona(x + a, y + b) == (HIELO, None) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) and L.px[y][x] == HIELO_F:
                destello(L, x, y, n % 2); n += 1
                if n >= 4: break
    if nieva and hel: nevada(L, hel, prot)
    return L


# ---- viñetas explicativas ------------------------------------------------------------------------------------------
class Franjas:
    """Un «campo» de juguete para las viñetas: zonas en franjas verticales con el frente algo quebrado."""
    def __init__(self, cortes, sem=1): self.cortes, self.sem = cortes, sem      # [(x desde, zona), …]
    def zona(self, x, y):
        y = max(0, y)
        if x < 0: return (AGUA, None)
        xx = x - (0, 0, 1, 1, 1, 2, 2, 1, 1, 0, 0, -1, -1, 0)[y % 14]; z = AGUA
        for (x0, zz) in self.cortes:
            if xx >= x0: z = zz
        return (z, None)


def vineta_copo(i):
    """Fotograma i (0–5) de un copo sobre el agua (izquierda) y otro sobre el hielo (derecha), con algo de viento."""
    L = M.Lienzo(24, 18, "dia", t=2.0); B._frio(L)
    hel = Franjas([(14, HIELO)]); hielo_c(L, hel)
    for (x0, y0) in ((3, 6), (16, 5)):
        x, y = x0 + min(i, 3), y0 + (min(i, 3) + 1) // 2
        if i < 3: copo(L, hel, x, y, (.9, .5, .2)[i])
        else: copo_posado(L, hel, x, y, i - 3)
    return L


def vineta_hojas():
    L = M.Lienzo(92, 22, "dia", t=2.0); B._frio(L)
    for (cx, f) in ((11, 0), (34, .6), (57, 1.0), (80, 1.5)):
        hoja = encima(L, lambda: M.nenufar(L, cx, 10, 8))
        if f: escarcha_hoja(L, cx, 10, 8, hoja, f)
    return L


def vineta_pez():
    """El mismo koi pasando bajo las tres capas: se ve borroso bajo el hielo fino, un fantasma bajo el azul, nada
    bajo el viejo."""
    L = M.Lienzo(48, 22, "dia", t=2.0); B._frio(L)
    B.pez_b(L, 11, 13, math.radians(172), "adulto", "kohaku", 4, curva=.15, fase=1.0)
    hielo_c(L, Franjas([(13, FINO), (25, HIELO), (39, GRUESO)]))
    return L


def _fuente(n):
    from PIL import ImageFont
    for ruta in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"):
        if os.path.exists(ruta): return ImageFont.truetype(ruta, n)
    return ImageFont.load_default(n)


def tira():
    """Los tres grados en el estanque entero + cómo cae y se posa un copo + la escarcha en la hoja + el pez bajo el hielo."""
    f = _fuente(13); k = 4; W = 212 * k; alto_e = 80 * k
    filas = [("1 · Escarcha fina en las esquinas — la mañana más fría del invierno, aunque no hiele", estanque(1)),
             ("2 · Hielo en las orillas — helada (≤ 2 °C): placas desde las orillas, peces casi quietos", estanque(2)),
             ("3 · Helada fuerte y nieva — el hielo cierra el estanque salvo un claro; la nieve cuaja encima", estanque(3, nieva=True))]
    H = 3 * (alto_e + 22) + (18 * 6 + 40) + (22 * 6 + 24) + 4
    im = Image.new("RGB", (W, H), (16, 18, 28)); d = ImageDraw.Draw(im); y = 0
    for tit, L in filas:
        d.text((4, y + 3), tit, fill=(200, 205, 220), font=f)
        im.paste(_arte(L).resize((W, alto_e), Image.NEAREST), (0, y + 22)); y += alto_e + 22
    d.text((4, y + 3), "Un copo: cae (más pequeño y con la sombra más cerca), y se posa — en el agua se funde, en el hielo se queda", fill=(200, 205, 220), font=f)
    rot = ["1 · alto", "2 · baja", "3 · a ras", "4 · toca", "5 · anillo", "6 · se abre y se va"]
    for i in range(6):
        x = i * (24 * 6 - 3)
        im.paste(_arte(vineta_copo(i)).resize((24 * 6, 18 * 6), Image.NEAREST), (x, y + 22))
        d.rectangle((x + 24 * 6 - 3, y + 22, x + 24 * 6, y + 22 + 18 * 6), fill=(16, 18, 28))
        d.text((x + 3, y + 22 + 18 * 6 + 2), rot[i], fill=(150, 158, 178), font=f)
    y += 18 * 6 + 40
    d.text((4, y + 3), "Escarcha en el nenúfar: sin frío · mañana fría · helada · helada fuerte", fill=(200, 205, 220), font=f)
    d.text((92 * 6 + 12, y + 3), "El koi bajo hielo fino · azul · viejo", fill=(200, 205, 220), font=f)
    im.paste(_arte(vineta_hojas()).resize((92 * 6, 22 * 6), Image.NEAREST), (0, y + 22))
    im.paste(_arte(vineta_pez()).resize((48 * 6, 22 * 6), Image.NEAREST), (92 * 6 + 8, y + 22))
    return im


TEXTO = {
    "id": ID, "titulo": "Hielo y copos de invierno", "c": ID + "-c.png", "c2": None, "tira": ID + "-tira.png",
    "cambio": "El hielo deja de ser una banda alrededor: son placas de borde quebrado que crecen desde unas orillas sí "
              "y otras no, con hielo fino que deja ver el agua (y la cola del pez), hielo azul con grietas y brillos, y "
              "nieve junto a la orilla. Los copos caen a tres alturas con su sombra y el nenúfar lleva escarcha.",
    "porque": "A y B eran un marco claro; aquí el agua oscura llega al borde y se cuela en canales, así que se lee como "
              "hielo de verdad sobre un estanque. Hay más tonos y más que mirar (témpanos, burbujas, el pez borroso "
              "debajo), y la luz se nota: canto casi dorado donde da el sol de la mañana y sombra en el agua donde no.",
    "riesgo": "Es mucho más protagonista: con helada fuerte tapa medio estanque y esconde peces. Las placas pueden "
              "recordar a hielo roto más que a una lámina lisa, y la escarcha del grado 1 es discreta a propósito.",
    "animacion": "El hielo está quieto y crece placa a placa durante horas; solo se mecen 1 px los témpanos sueltos y "
                 "salta alguna chispa. Los copos bajan en 3–4 s, encogen y su sombra se les acerca: en el agua se "
                 "funden con un anillo, en el hielo y en las hojas se quedan. Los peces pasan lentos por debajo.",
    "shader": "Una función dice en qué zona cae cada píxel: un ruido lento marca hasta dónde llega el hielo y una "
              "rejilla de celdas (como la de las cáusticas de B) lo corta en placas; un solo número lo hace crecer. "
              "Como el hielo no se mueve, se calcula una vez y se guarda; copos, chispas y escarcha son sprites de 1 a 9 px.",
}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[6] / "docs/planes/koi-ab/c")
    os.makedirs(out, exist_ok=True)
    L, hel, hoja = recorte()
    _arte(L).resize((640, 320), Image.NEAREST).save(os.path.join(out, ID + "-c.png"))      # como -a/-b: 80×40 ×8
    tira().save(os.path.join(out, ID + "-tira.png"))
    with open(os.path.join(out, ID + ".json"), "w", encoding="utf-8") as fh:
        json.dump(TEXTO, fh, ensure_ascii=False, indent=1)
    print("hecho:", out)
