#!/usr/bin/env python3
"""maqueta_b.py — VERSIÓN B del diseño de uke.koi (propuesta del director de arte, 6-dic-2026).

Importa la versión A (maqueta.py, maqueta_extras.py) y redefine SOLO lo que cambia. Misma filosofía que A: reglas
geométricas evaluadas en el centro del píxel de arte + sprites ASCII con paleta; sin transparencias reales (lo
translúcido es tramado Bayer 4x4 fijo o una mezcla con un color FIJO de paleta, que el shader hace igual).

Uso:
  python3 maqueta_b.py DIR            → DIR/<id>-a.png, DIR/<id>-b.png (pares A/B ×8), conjunto-a/b.png (×5), ab.json
  python3 maqueta_b.py DIR escenas    → solo DIR/escena-dia-a.png y DIR/escena-dia-b.png
"""
import math, random, sys, os, json
from PIL import Image
import maqueta as M
import maqueta_extras as X
from maqueta import hexc, mix, bayer, COLOR

def gris(c, k):
    """Desatura (conserva el tono mejor que mezclar con un gris fijo)."""
    l = round(.30 * c[0] + .59 * c[1] + .11 * c[2]); return mix(c, (l, l, l), k)

def hsh(x, y, s=0):
    """Hash entero → 0..1 (fijo en coordenadas de cuerpo o de lienzo; el shader usa el mismo)."""
    n = (int(x) * 374761393 + int(y) * 668265263 + s * 982451653) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0

BLANCO = (255, 255, 255); NEGRO = (0, 0, 0)

# =====================================================================================================================
# AGUA B: tramado solo en franjas estrechas + cáusticas como motas en los CRUCES de dos familias de ondas curvadas
# (cada mota mide 1–3 px por construcción: no puede salir una diagonal larga). De noche no hay cáusticas (no hay sol).
# =====================================================================================================================
def worley(x, y, t, cel=7.0):
    """Distancias al 1.º y 2.º punto más cercano; un punto por celda, desplazado por hash y por un vaivén lento."""
    gx, gy = math.floor(x / cel), math.floor(y / cel); d = []
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            cx, cy = gx + i, gy + j
            hx, hy = hsh(cx, cy, 1), hsh(cx, cy, 2)
            px = (cx + .15 + .7 * hx) * cel + math.sin(t * .6 + hx * 6.28) * 1.2
            py = (cy + .15 + .7 * hy) * cel + math.cos(t * .5 + hy * 6.28) * 1.2
            d.append((math.hypot(x - px, y - py), cx * 131 + cy))
    d.sort(); return d[0][0], d[1][0], min(d[0][1], d[1][1]) * 7919 + max(d[0][1], d[1][1])

class LienzoB(M.Lienzo):
    trama = .16            # A: .30 → todo el agua quedaba «arenosa»; B: bandas limpias con bordes tramados de 1–2 px
    def __init__(self, w=M.W, h=M.H, momento="dia", t=0.0, causticas=None):
        self.k_caus = (0.0 if momento == "noche" else 1.0) if causticas is None else causticas
        super().__init__(w, h, momento, t)
    def agua(self, x, y):
        t = math.floor(self.t * 4) / 4
        v = math.sin(x * .11 + t * .7) + math.sin(y * .23 - t * .5 + x * .04) + math.sin((x + y) * .07 + t * .3)
        v = .5 + v * .16 + (bayer(x, y) - .5) * self.trama
        c = self.pal[0] if v < .42 else self.pal[1] if v < .66 else self.pal[2]
        if self.k_caus > 0 and v > .40:
            # cáusticas B: bordes de celdas de Worley (celda de 7 px, puntos que derivan despacio). Un borde de celda
            # mide 3–5 px y cambia de dirección en cada vértice: imposible una diagonal larga. Solo en manchas de luz.
            zona = math.sin(x * .045 - t * .2) + math.sin(y * .09 + x * .02 + t * .15)
            if zona > 1.0 - .35 * (self.k_caus - 1):
                d1, d2, borde = worley(x + .5, y + .5, t)
                # solo 2 de cada 5 bordes se encienden → trazos sueltos de 3–5 px, no una telaraña
                if d2 - d1 < .5 and hsh(borde, 0, 5) < .40 + .15 * (self.k_caus - 1): c = self.pal[3]
        return c
    def piedras(self, semilla=7, n=9): piedras_b(self, semilla, n)

PIEDRA_FONDO, PIEDRA_LUZ = hexc("#9a9784"), hexc("#c4c0a8")
def piedras_b(L, semilla=7, n=9):
    """Guijarros del fondo vistos A TRAVÉS del agua: un poco MÁS CLAROS que el agua (piedra gris-arena teñida de azul),
    canto iluminado arriba-izquierda y sombra abajo-derecha; grupos de 1–3. A: manchas oscuras tramadas que parecían
    agujeros o bichos."""
    r = random.Random(semilla)
    cuerpo, luz = mix(L.pal[1], PIEDRA_FONDO, .16), mix(L.pal[1], PIEDRA_LUZ, .28)
    for _ in range(n):
        cx, cy = r.uniform(5, L.w - 5), r.uniform(5, L.h - 5)
        for k in range(r.choice((1, 1, 2, 3))):
            px, py = round(cx + (k and r.randint(-5, 5))), round(cy + (k and r.randint(-3, 3)))
            rx = r.choice((1.5, 1.9, 2.3)) if k else 2.8; ry = rx * .75
            dentro = lambda a, b: (a / rx) ** 2 + (b / ry) ** 2 <= 1
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    if dentro(dx, dy):
                        L.set(px + dx, py + dy, luz if not dentro(dx - 1, dy - 1) else cuerpo)
                    elif dentro(dx - 1, dy - 1):
                        L.set(px + dx, py + dy, L.pal[4])

# =====================================================================================================================
# KOI B
# =====================================================================================================================
def perfil_b(u, w):
    """Torpedo: cabeza en semielipse (no punta), máximo entre u .18 y .40, afinado en coseno hasta un pedúnculo del
    22 %. A ensanchaba de golpe tras la cabeza y afinaba en línea recta: parecía una zanahoria."""
    if u < .18: return w * .95 * math.sqrt(max(0.0, 1 - ((.18 - u) / .18) ** 2)) + .35
    if u < .40: return w
    t = (u - .40) / .60
    return w * (.22 + .78 * (.5 + .5 * math.cos(math.pi * t)))

FEAT = {"cuerpo", "cola", "aletas", "volumen", "manchas", "viejo", "joven", "alevin", "costado"}   # «sombra» B probada y descartada
VIENTRE = hexc("#ece6da")
C = lambda n: COLOR[n]
ROJO, NEGRO_K, BLANCO_K, NARANJA = C("rojo"), C("negro"), C("blanco"), C("naranja")

def patron_a(variedad, semilla, n):
    ms = M.manchas(variedad, semilla, n)
    def f(u, v, Lg, rr):
        c = None
        for (mu, mv, ru, rv, col) in ms:
            if ((u - mu) / ru) ** 2 + ((v - mv) / rv) ** 2 < 1: c = C(col)
        return c
    return f, C(M.VARIEDADES[variedad][0])

def _sillas(r, n, grande=False, ancho=1.0):
    pos = {0: [], 1: [.36], 2: [.24, .58], 3: [.20, .45, .69]}[min(n, 3)]
    out = []
    for i, u0 in enumerate(pos):
        out.append((u0 + r.uniform(-.03, .03), r.uniform(-.22, .22), r.uniform(.085, .11) * (1.3 if i == 0 else 1) * (1.15 if grande else 1),
                    r.uniform(.85, 1.15) * ancho, r.uniform(0, 6.28)))
    return out
def _en_silla(s, u, v):
    for (mu, mv, ru, rv, ph) in s:
        wob = .22 * math.sin(v * 4.5 + ph) + .15 * math.sin(u * 14 + ph * 2)        # bordes irregulares, no elipses
        if ((u - mu) / ru) ** 2 + ((v - mv) / rv) ** 2 < 1 + wob: return True
    return False

def patron_b(variedad, semilla, n):
    """Manchas B: cada variedad con su rasgo de identificación (lo que un aficionado mira primero)."""
    r = random.Random(semilla)
    if variedad == "kohaku":      # sillas rojas por el lomo; morro y pedúnculo blancos (el «corte» limpio)
        s = _sillas(r, n)
        return (lambda u, v, Lg, rr: ROJO if .07 < u < .86 and _en_silla(s, u, v) else None), BLANCO_K
    if variedad == "sanke":       # kohaku + sumi (negro) pequeño SOLO en el lomo, nunca en la cabeza
        s = _sillas(r, n, ancho=.72); sumi = [(.40 + .14 * i + r.uniform(-.03, .03), r.uniform(-.45, .45)) for i in range(max(1, n))]
        def f(u, v, Lg, rr):
            for (su, sv) in sumi:
                if ((u - su) * Lg) ** 2 + ((v - sv) * rr) ** 2 < 1.1: return NEGRO_K
            return ROJO if .07 < u < .86 and _en_silla(s, u, v) else None
        return f, BLANCO_K
    if variedad == "showa":       # fondo negro, sillas rojas grandes, dos ventanas blancas; morro negro
        s = _sillas(r, n, ancho=.62); bl = [(.30 + r.uniform(-.03, .03), .62), (.66, -.6)]
        def f(u, v, Lg, rr):
            if u < .07: return None
            if _en_silla(s, u, v): return ROJO
            for (bu, bv) in bl[:max(1, n - 1)]:
                if ((u - bu) / .09) ** 2 + ((v - bv) / .55) ** 2 < 1 + .2 * math.sin(u * 20): return BLANCO_K
            return None
        return f, NEGRO_K
    if variedad == "tancho":      # un círculo rojo en la cabeza, entre y detrás de los ojos; el resto blanco puro
        return (lambda u, v, Lg, rr: ROJO if ((u - .19) * Lg) ** 2 + (v * rr) ** 2 < 2.4 ** 2 else None), BLANCO_K
    if variedad == "asagi":       # cabeza clara, lomo azul con escamas (damero sutil de dos azules), naranja en
        def f(u, v, Lg, rr):      # mejillas y flancos traseros
            if (abs(v) > .70 and u > .42) or (.06 < u < .17 and abs(v) > .55): return NARANJA
            if u < .18: return hexc("#c3d2dc")
            if abs(v) < .72 and (math.floor(u * Lg) + math.floor(v * rr + 9)) % 2 == 0: return hexc("#86a3bc")
            return None
        return f, hexc("#6a89a4")
    if variedad == "karasu":      # negro azulado
        return (lambda u, v, Lg, rr: None), hexc("#26272f")
    if variedad == "bekko":       # sumi pequeño en fila por el lomo (piedras de un camino), base crema
        sumi = [(.32, -.22), (.46, .26), (.60, -.18), (.74, .22)][:max(1, n + 1)]
        def f(u, v, Lg, rr):
            for (su, sv) in sumi:
                if ((u - su) * Lg) ** 2 + ((v - sv) * rr) ** 2 < 1.25: return NEGRO_K
            return None
        return f, C("crema")
    if variedad == "ogon": return (lambda u, v, Lg, rr: None), C("oro")
    return patron_a(variedad, semilla, n)

def aletas_color(variedad, base, L, b):
    """(color sólido junto al cuerpo, color tramado de la punta)."""
    if not b: return mix(base, L.pal[2], .45), mix(base, L.pal[2], .45)
    if variedad == "showa": return NEGRO_K, mix(BLANCO_K, L.pal[2], .40)            # motoguro: base negra
    if variedad == "karasu": return hexc("#34363f"), hexc("#d9d6cf")                 # puntas blancas (hajiro)
    if variedad == "asagi": return mix(NARANJA, L.pal[2], .25), mix(NARANJA, L.pal[2], .55)
    if variedad in ("ogon", "bekko"): return mix(base, L.pal[2], .16), mix(base, L.pal[2], .42)   # oro: sin verdear
    return mix(base, L.pal[2], .30), mix(base, L.pal[2], .58)

def pez_b(L, x, y, rumbo, etapa="adulto", variedad="kohaku", semilla=1, curva=0.0, fase=0.0, z=0.0, tumbado=0.0,
          f=FEAT, capa=None):
    """Como M.pez pero con cada mejora activable (f = conjunto de rasgos B). capa(ix, iy, tipo, color) permite al
    pez fantasma recoger la silueta sin pintarla."""
    if etapa == "alevin" and "alevin" in f: return alevin_b(L, x, y, rumbo, variedad, fase)
    e = dict(M.ETAPAS[etapa])
    viejoB = etapa == "viejo" and "viejo" in f
    jovenB = etapa == "joven" and "joven" in f
    if viejoB: e.update(w=4.6)
    if jovenB: e.update(w=2.2, cola=4.5)
    esc = 1 - .30 * z
    largo, w, cola = e["L"] * esc, e["w"] * esc * (1 - .35 * tumbado), e["cola"] * esc
    def tinte(c):
        if etapa == "viejo": c = mix(gris(c, .40), M.VIEJO_GRIS, .10) if viejoB else mix(c, M.VIEJO_GRIS, .35)
        if etapa == "alevin": c = mix(c, C("crema"), .5)
        c = mix(c, L.pal[1], L.noche * .45)
        return mix(c, L.pal[4], min(1, z ** 1.5) * .85)
    pat, base = (patron_b if "manchas" in f else patron_a)(variedad, semilla, e["sillas"])
    a_sol, a_tra = aletas_color(variedad, base, L, "manchas" in f)
    perf = perfil_b if "cuerpo" in f else M.perfil
    n = max(6, int(largo * 3)); pts = []; px_, py_, a = x, y, rumbo + math.pi
    for i in range(n + 1):
        u = i / n; pts.append((px_, py_, a))
        a += curva / n + math.sin(fase - u * 4.2) * .9 * u / n * (0 if z > .2 else 1) * (.5 if etapa == "viejo" else 1)
        px_ += math.cos(a) * largo / n; py_ += math.sin(a) * largo / n
    cx, cy, ca = pts[-1]
    if "cola" in f and z < .2: ca += math.sin(fase - 4.6) * .30                # la cola sigue la onda un poco más
    colaB, aletasB = "cola" in f, "aletas" in f
    def zona(qx, qy):
        best = None
        for i, (sx, sy, sa) in enumerate(pts):
            d = (qx - sx) ** 2 + (qy - sy) ** 2
            if best is None or d < best[0]: best = (d, i, sx, sy, sa)
        d, i, sx, sy, sa = best; d = math.sqrt(d); u = i / n; rr = perf(u, w)
        lado = (qx - sx) * -math.sin(sa) + (qy - sy) * math.cos(sa); v = lado / max(rr, .01)
        info = (u, v, d, rr, qx - sx, qy - sy)
        if d <= rr: return "cuerpo", info
        tx = (qx - cx) * math.cos(ca) + (qy - cy) * math.sin(ca)
        ty = -(qx - cx) * math.sin(ca) + (qy - cy) * math.cos(ca)
        caida = .25 * tx if etapa == "viejo" else 0.0
        ty -= caida
        if colaB:
            # abanico de dos lóbulos anchos y redondeados; macizo el primer 45 %, tramado en las puntas
            hw = .75 + tx * .62
            if 0 < tx <= cola * (.78 + .22 * min(1, abs(ty) / max(hw, .01))) and abs(ty) < hw \
                    and not (tx > cola * .52 and abs(ty) < (tx - cola * .52) * 1.0):
                if viejoB and tx > cola * .62 and hsh(round(tx * 2), round(ty * 2), 3) < .35: return None, info   # cola gastada
                return ("cola_s" if tx < cola * .62 else "cola_p"), info
        else:
            if 0 < tx <= cola and abs(ty) < .6 + tx * .52 and not (tx > cola * .45 and abs(ty) < (tx - cola * .45) * .55):
                return "cola_t", info
        if e["aletas"]:
            fi = int(n * (.27 if aletasB else .28)); fx, fy, fa = pts[fi]
            lx = (qx - fx) * math.cos(fa) + (qy - fy) * math.sin(fa)
            ly = -(qx - fx) * math.sin(fa) + (qy - fy) * math.cos(fa)
            if aletasB:
                sc = esc * (1.3 if viejoB else 1.0); rf = perf(fi / n, w)
                if tumbado > .5 and ly > 0: return None, info                   # de costado: una aleta queda debajo
                q = ((lx - 1.7 * sc) / (2.3 * sc)) ** 2 + ((abs(ly) - (rf + 1.1 * sc)) / (1.6 * sc)) ** 2
                if q < 1 and abs(ly) > rf - .3: return ("aleta_s" if abs(ly) < rf + 1.1 * sc else "aleta_p"), info
            else:
                if 0 <= lx <= 3.2 * esc and w * .7 < abs(ly) - lx * .35 < w + 2.2 * esc: return "aleta_t", info
        elif jovenB:
            fi = int(n * .3); fx, fy, fa = pts[fi]
            lx = (qx - fx) * math.cos(fa) + (qy - fy) * math.sin(fa)
            ly = -(qx - fx) * math.sin(fa) + (qy - fy) * math.cos(fa); rf = perf(.3, w)
            if 0 <= lx < 1.2 and rf < abs(ly) < rf + 1.0: return "aleta_t", info
        return None, info
    R = int(largo + cola + 7)
    def recorrer(ox, oy, pintar):
        for iy in range(int(y) - R, int(y) + R + 1):
            for ix in range(int(x) - R, int(x) + R + 1):
                tipo, info = zona(ix + .5 - ox, iy + .5 - oy)
                if tipo: pintar(ix, iy, tipo, info)
    if z < .98 and capa is None:
        k = 1 - z
        if "sombra" in f:   # sombra: solo cuerpo + cola maciza, más densa (75 %) → una mancha limpia bajo el pez
            recorrer(2.0 * k, 3.0 * k, lambda ix, iy, tipo, info: L.set(ix, iy, L.pal[4])
                     if tipo in ("cuerpo", "cola_s") and bayer(ix, iy) > .25 else None)
        else:
            recorrer(2.0 * k, 3.0 * k, lambda ix, iy, tipo, info: L.set(ix, iy, L.pal[4]) if bayer(ix, iy) > .5 else None)
    def cuerpo(ix, iy, tipo, info):
        u, v, d, rr, nx, ny = info
        if z > .55 and bayer(ix, iy) < (z - .55) / .45: return
        if tipo == "cola_t" or tipo == "aleta_t":
            if bayer(ix, iy) > .45: put(ix, iy, tinte(a_tra if aletasB or colaB else mix(base, L.pal[2], .45)), tipo)
            return
        # cola y aletas B: macizas (sin tramar: el tramado de 50 % en piezas de 1–2 px es lo que las hacía «hilos»);
        # su translucidez es una mezcla FIJA con el tono claro del agua: más agua en la punta que en la base.
        if tipo == "cola_s": put(ix, iy, tinte(mix(mix(base, BLANCO, .10), L.pal[2], .30)), tipo); return
        if tipo == "cola_p": put(ix, iy, tinte(mix(base, L.pal[2], .58)), tipo); return
        if tipo == "aleta_s": put(ix, iy, tinte(a_sol), tipo); return
        if tipo == "aleta_p": put(ix, iy, tinte(a_tra), tipo); return
        c = pat(u, v, largo, rr) or base
        if variedad == "ogon" and "manchas" in f:                   # brillo metálico: franja clara en el lado de la luz
            if (nx + ny) < -.2 and rr * .30 < d < rr - .55: c = mix(c, hexc("#fff2b8"), .55)
            if u < .16: c = mix(c, hexc("#fbe08a"), .35)
        if etapa != "alevin":
            vol = "volumen" in f
            if rr > 1.4 and ((abs(v) < .14 and .30 < u < .70) if vol else (abs(v) < .22 and .22 < u < .78)): c = mix(c, NEGRO, .16 if not vol else .13)
            if rr > 1.2 and d > rr - .9 and (nx + ny) > 0: c = mix(c, NEGRO, .22)
            if vol and rr > 1.2 and d > rr - .9 and (nx + ny) < -.3:
                c = mix(c, hexc("#5d6476") if variedad == "karasu" and "manchas" in f else BLANCO, .30 if variedad == "karasu" else .20)
        if "costado" in f and tumbado > 0 and v > .30: c = mix(c, VIENTRE, .75 * min(1, tumbado * 1.5))   # vientre claro
        c = tinte(c)
        if e["ojos"] and tumbado < .5 and .07 < u < .15 and .55 < abs(v) < 1.0: c = tinte(M.OJO)
        put(ix, iy, c, tipo)
    def put(ix, iy, c, tipo):
        if capa: capa(ix, iy, tipo, c)
        else: L.set(ix, iy, c)
    recorrer(0, 0, cuerpo)
    if etapa == "viejo" and z < .1:                                   # barbillas
        for s in (-1, 1):
            for k in ((1.6, 1.6), (2.4, 2.4)) if viejoB else ((1.6, 1.6),):
                bx = x + math.cos(rumbo) * k[0] - math.sin(rumbo) * s * k[1]
                by = y + math.sin(rumbo) * k[0] + math.cos(rumbo) * s * k[1]
                if capa is None: L.set(bx, by, tinte(mix(base, BLANCO, .3)) if not viejoB else tinte(hexc("#e9dcc4")))

def alevin_b(L, x, y, rumbo, variedad="kohaku", fase=0.0):
    """Alevín B: astilla RECTA de 4 px (ojo oscuro delante, 2 px de cuerpo pálido, punta de cola tramada que se mece)
    con 1 px de sombra. A: el cuerpo de 4 px se curvaba con la onda y salían gusanitos en zigzag."""
    base = mix(mix(C(M.VARIEDADES[variedad][0]), C("crema"), .5), L.pal[1], L.noche * .45)
    dx, dy = math.cos(rumbo), math.sin(rumbo); sw = math.sin(fase) * .7
    pts = [(x - dx * i - dy * (sw if i == 4 else 0), y - dy * i + dx * (sw if i == 4 else 0)) for i in range(5)]
    for (px_, py_) in pts[:4]:
        if bayer(px_ + 1, py_ + 2) > .4: L.set(px_ + 1, py_ + 2, L.pal[4])
    L.set(*pts[0], mix(M.OJO, base, .45))
    L.set(*pts[1], mix(base, BLANCO, .25)); L.set(*pts[2], base); L.set(*pts[3], mix(base, L.pal[2], .2))
    if bayer(*pts[4]) > .35: L.set(*pts[4], mix(base, L.pal[2], .5))

# =====================================================================================================================
# HUEVOS, LOTO, LUNA
# =====================================================================================================================
def huevos_b(L, cx, cy, n=6, semilla=3):
    """Puesta B: racimo apretado sobre una mancha de «gelatina» verdosa (paleta fija), huevos en rejilla de 2 px con
    1 px de sombra. A: granos sueltos del mismo amarillo que el pienso."""
    gel = mix(L.pal[2], hexc("#cfe3c0"), .30); gel_o = mix(L.pal[1], hexc("#cfe3c0"), .18)
    r = random.Random(semilla)
    sitios = [(0, 0), (2, 0), (1, 1), (-1, 1), (3, 1), (0, 2), (2, 2), (-2, 0), (1, -1)][:n]
    for (ex, ey) in sitios:
        for ddx, ddy in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            if L.get(cx + ex + ddx, cy + ey + ddy) in L.pal[:4]: L.set(cx + ex + ddx, cy + ey + ddy, gel if ddx + ddy <= 0 else gel_o)
    for (ex, ey) in sitios:
        L.set(cx + ex, cy + ey, hexc("#f7ecc8"))

LOTO_B = ["..P.P..",
          ".PLLLP.",
          "PLlLlpP",
          ".LLyLp.",
          "PLlLpPP",
          ".PLpPP.",
          "..P.P.."]
P_LOTO_B = {"L": "#f2c4d0", "l": "#fbe6ec", "p": "#e58fa8", "P": "#d4708f", "y": "#f4d35e"}
def loto_b(L, cx, cy):
    """Rosa de pétalos puntiagudos 7×7, claro arriba-izquierda, oscuro abajo-derecha, con su sombra en la hoja.
    A: una cruz de 5 px (se leía como un «+» rosa)."""
    x0, y0 = cx - 3, cy - 3
    for j, fila in enumerate(LOTO_B):
        for i, ch in enumerate(fila):
            if ch != "." and (j + 1 >= len(LOTO_B) or i + 1 >= len(fila) or LOTO_B[j + 1][i + 1] == "."):
                L.set(x0 + i + 1, y0 + j + 1, mix(M.HOJA_OSC, NEGRO, .25))
    X.sprite(L, x0, y0, LOTO_B, P_LOTO_B)

def nenufar_b(L, cx, cy, r=7, flor=False):
    M.nenufar(L, cx, cy, r, flor=False)
    if flor: loto_b(L, cx - 2, cy - 2)

LUNA_C, LUNA_M, LUNA_B = hexc("#e9ecf2"), hexc("#b9c1cf"), hexc("#cfd5e0")
def luna_b(L, cx, cy, fase=.5, t=0.0):
    """Reflejo de luna B: disco macizo con mares, borde inferior-derecho sombreado, filas partidas por la onda
    (se corren 1 px), halo tramado y destellos cortos. La parte oscura de la fase se insinúa (luz cenicienta).
    A: disco tramado plano, «un cuadrado de ajedrez»."""
    rr = 4.3; k = math.cos(fase * 2 * math.pi); paso = int(math.floor(t * 2))
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            d = math.hypot(dx, dy)
            if 5.0 < d < 6.2 and bayer(cx + dx, cy + dy) > .82: L.set(cx + dx, cy + dy, mix(L.pal[2], LUNA_C, .35))
    for dy in range(-5, 6):
        corre = 1 if (dy + paso) % 5 == 0 else 0                     # filas que la onda desplaza
        for dx in range(-5, 6):
            sx = dx - corre; d2 = sx * sx + dy * dy
            if d2 > rr * rr: continue
            lim = k * math.sqrt(max(0, rr * rr - dy * dy))
            lit = (sx > lim) if fase < .5 else (sx < -lim)
            if abs(fase - .5) < .01: lit = True
            if not lit:
                L.set(cx + dx, cy + dy, mix(L.pal[1], LUNA_C, .16)); continue
            c = LUNA_C
            if (sx, dy) in ((-1, -1), (0, -1), (-2, 0), (1, 1), (1, 2), (2, 1)): c = LUNA_M       # mares
            if d2 > (rr - 1.1) ** 2 and sx + dy > 0: c = LUNA_B
            L.set(cx + dx, cy + dy, c)
    if fase > .2 and fase < .8:
        for (gx, gy, n) in ((-3, 7, 3), (2, 8, 2), (-1, 10, 2), (4, -7, 2)):              # destellos de la estela
            for i in range(n): L.set(cx + gx + i, cy + gy, mix(LUNA_C, L.pal[3], .45))

# =====================================================================================================================
# CRIATURAS B
# =====================================================================================================================
def sombra_suelo(L, x, y, filas, dx=1, dy=1, k=.35):
    """Sombra que OSCURECE lo que haya debajo (hoja o agua) en vez de pintar el tono «fondo» del agua."""
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch == ".": continue
            jj, ii = j + dy, i + dx
            if 0 <= jj < len(filas) and 0 <= ii < len(filas[jj]) and filas[jj][ii] != ".": continue
            L.set(x + ii, y + jj, mix(L.get(x + ii, y + jj), NEGRO, k))

RANA_B = [".gk...kg.",
          ".ggg.ggg.",
          "..ggggg..",
          ".lgyyygl.",
          "l.gyGyg.l",
          "ll.ggg.ll",
          ".ll...ll."]
RANA_B_CROA = [".gk...kg.",
               "bggg.gggb",
               "bbggggbbb",
               ".lgyyygl.",
               "l.gyGyg.l",
               "ll.ggg.ll",
               ".ll...ll."]
P_RANA_B = {"g": "#b4dc4c", "y": "#eef4a8", "G": "#4a7a2a", "l": "#94c23a", "k": "#141810", "b": "#f4f7e4"}
def rana_b(L, x, y, croa=False):
    """Rana B: verde-amarillo claro (no el verde de la hoja), raya dorsal clara, ojos saltones con pupila, patas
    traseras dobladas a los lados y sombra sobre la hoja. Al croar le salen DOS SACOS blancos a los lados de la
    cabeza (como la rana verde europea). A: bloque verde sobre verde, parecía un dibujo de la hoja."""
    s = RANA_B_CROA if croa else RANA_B
    sombra_suelo(L, x, y, s)
    X.sprite(L, x, y, s, P_RANA_B)

LIB_B = ["...ww.ww...",
         "....ww.ww..",
         ".....wwwp..",
         "cCcCcCcttee",
         ".....wwwp..",
         "....ww.ww..",
         "...ww.ww..."]
P_LIB_B = {"c": "#3fb8aa", "C": "#246e68", "t": "#4fd0c0", "e": "#2f6f9f", "w": "#d6eeea", "p": "#6a5a3a"}
def libelula_b(L, x, y, volando=True):
    """Libélula B: abdomen largo y anillado, ojos grandes, CUATRO alas largas con su mancha oscura en la punta.
    A: 7×5, se leía como un avioncito o una cruz."""
    if volando: X.sombra(L, x, y, LIB_B, 3, 5)
    X.sprite(L, x, y, LIB_B, P_LIB_B)

def renacuajos_b(L, cx, cy, n=4, semilla=2):
    """Renacuajos B: cabeza redonda de 2×2 con brillo + cola de 3 px que ondula y se trama. A: guiones de 2 px."""
    r = random.Random(semilla)
    for _ in range(n):
        x, y = cx + r.randint(-6, 6), cy + r.randint(-3, 3); ang = r.uniform(0, 6.28); ph = r.uniform(0, 6.28)
        dx, dy = math.cos(ang), math.sin(ang)
        for i in range(1, 4):
            tx = x + .5 - dx * (1.2 + i) - dy * math.sin(ph + i) * .7; ty = y + .5 - dy * (1.2 + i) + dx * math.sin(ph + i) * .7
            if i == 1 or bayer(tx, ty) > .2 + i * .12: L.set(tx, ty, hexc("#2a2c26"))
        for (a, b, c) in ((0, 0, "#3a3a2e"), (1, 0, "#24251f"), (0, 1, "#24251f"), (1, 1, "#1c1d18")):
            L.set(x + a, y + b, hexc(c))
        L.set(x, y, hexc("#5d5d4a"))

def garza_b(L, x, y):
    """Garza B: la sombra de la garza VOLANDO (alas abiertas de ~34 px con los dedos de las primarias, cuello
    recogido, pico y patas que asoman por detrás). Es la silueta de pájaro que todo el mundo reconoce.
    A: óvalo + cuello en S + palitos: no se reconocía."""
    def p(px, py, dens=.08):
        if bayer(px, py) > dens: L.set(px, py, L.pal[4])
    for dy in range(-3, 4):                                            # cuerpo
        for dx in range(-8, 8):
            if (dx / 7.5) ** 2 + (dy / 2.6) ** 2 <= 1: p(x + dx, y + dy)
    for dy in range(-2, 3):                                            # cabeza (cuello recogido)
        for dx in range(-2, 3):
            if dx * dx + dy * dy <= 2.5: p(x + 8 + dx, y + dy)
    for i in range(6): p(x + 10 + i, y, -1)                            # pico
    for i in range(10): p(x - 7 - i, y - 1, -1); p(x - 7 - i, y + 1, -1) if i > 1 else None  # patas que asoman
    for i in range(2): p(x - 17, y - 1 + 2 * i, -1); p(x - 18, y - 2 + 4 * i, -1)              # dedos
    for s in (-1, 1):                                                  # alas: brazo hacia delante, mano barrida atrás
        for k in range(2, 19):
            lead = x + 2 + .5 * k if k < 7 else x + 5.5 - .7 * (k - 7)
            cuerda = 11.0 - .36 * k
            if k > 14: cuerda *= (19 - k) / 4.5 + .15
            for xx in range(int(lead - cuerda), int(lead) + 1):
                if k > 13 and (k % 2 == 1) and xx < lead - cuerda + 3: continue        # dedos de las primarias
                p(xx, y + s * k)

ALGA_O, ALGA_C, ALGA_P = hexc("#2c6a46"), hexc("#5fb873"), hexc("#7fd08a")
def algas_b(L, x, y, alto=7, fase=0.0):
    """Algas B: mata de 3 hojas en abanico (oscura en la base, clara en la punta) con su sombrita. A: un hilo de 1 px."""
    hojas = [(-1, alto - 2, -.55), (0, alto, .1), (1, alto - 1, .7)]
    L.set(x - 1, y + 1, L.pal[4]); L.set(x, y + 1, L.pal[4]); L.set(x + 1, y + 1, L.pal[4])
    for (bx, a, inc) in hojas:
        for i in range(a):
            dx = round(bx + inc * i * .45 + math.sin(fase + i * .6) * (i / a) * 1.2)
            c = mix(ALGA_O, ALGA_C, i / max(1, a - 1)) if i < a - 1 else ALGA_P
            L.set(x + dx, y - i, mix(c, L.pal[0], .10))

PIEDRAS_B = [[".pPP.", "pppPp", ".ddd."], [".pP.", "ppPp", "pppd", ".dd."], ["..pP.", ".ppPp", "ppppd", ".ddd."]]
P_PIEDRA_B = {"p": "#8d929b", "P": "#c9cdd3", "d": "#5c616b", "m": "#6f9a5a"}
def camino_b(L, n, y0=None):
    """Camino B: piedras planas de 4–5 px (tres formas) con luz arriba-izquierda, canto oscuro, algún musgo y sombra,
    en línea algo ondulada. A: ladrillos grises de 3×2 en fila, apenas se veían."""
    y0 = L.h - 5 if y0 is None else y0
    for i in range(n):
        s = PIEDRAS_B[i % 3]; x, y = 5 + i * 7, y0 - (1 if i % 3 == 1 else 0) + (1 if i % 4 == 3 else 0)
        X.sombra(L, x, y, s, 1, 1); X.sprite(L, x, y, s, P_PIEDRA_B)
        if i % 3 == 2: L.set(x + 1, y + 2, hexc("#6f9a5a"))

# =====================================================================================================================
# ESTACIONES Y CLIMA B
# =====================================================================================================================
HOJAS_B = [["..a..", "aaaaa", ".aba.", "a.b.a", "..s.."],         # arce
           ["...aa", "..aba", ".aba.", "aba..", "s...."],         # alargada con nervio
           ["cccc", ".cc.", "..s."]]                              # ginkgo (abanico)
P_HOJAS_B = [{"a": "#d9822b", "b": "#a84c1c", "s": "#7a3a16"}, {"a": "#b5541f", "b": "#e08a3a", "s": "#6e3214"},
             {"c": "#e3b23c", "s": "#9a7424"}]
def hojas_otono_b(L, pos):
    """Hojas B: tres formas que se reconocen (arce, hoja con nervio, ginkgo) de 4–5 px con su sombra. A: motas de 2–3 px."""
    for i, (x, y) in enumerate(pos):
        s = HOJAS_B[i % 3]; X.sombra(L, x, y, s, 1, 2); X.sprite(L, x, y, s, P_HOJAS_B[i % 3])

def petalos_b(L, semilla=11, n=16):
    """Pétalos B: la mitad se juntan en 2 «balsas» (hanaikada) y el resto sueltos; cada uno de 2 px (claro+oscuro)
    con 1 px de sombra. A: puntos rosas sueltos que se confundían con ruido."""
    r = random.Random(semilla); pts = []
    for (bx, by) in ((r.randint(20, L.w - 20), r.randint(8, L.h - 10)), (r.randint(20, L.w - 20), r.randint(8, L.h - 10))):
        for _ in range(n // 3): pts.append((bx + r.randint(-3, 3), by + r.randint(-1, 1)))
    for _ in range(n - len(pts)): pts.append((r.randint(4, L.w - 5), r.randint(4, L.h - 5)))
    for (x, y) in pts:
        if bayer(x + 1, y + 1) > .3: L.set(x + 1, y + 1, L.pal[4])
    for (x, y) in pts:
        L.set(x, y, hexc("#f8d4de")); L.set(x + (1 if (x + y) % 2 else 0), y + (0 if (x + y) % 2 else 1), hexc("#e597b0"))

HIELO_G, HIELO_F, HIELO_R = hexc("#d6ebf1"), hexc("#a8cfdc"), hexc("#f0f8fb")
def hielo_b(L, semilla=5, grueso=1.0):
    """Hielo B: borde ondulado y suave (ruido lento, no dientes de sierra), capa gruesa blanca junto a la orilla,
    capa fina azulada hacia el agua con la orilla tramada, y burbujas atrapadas. A: banda dentada, parecía un
    marco roto."""
    s = semilla
    for y in range(L.h):
        for x in range(L.w):
            d = min(x, L.w - 1 - x, y, L.h - 1 - y)
            lim = grueso * (5.0 + 1.8 * math.sin(x * .07 + s) + 1.2 * math.sin(y * .19 + x * .023 + s * 2) + .8 * math.sin((x - y) * .11 + s))
            lim = max(2.0, lim)
            if d >= lim + 1.0: continue
            if d >= lim:                                         # orilla del hielo: tramada (se adelgaza)
                if bayer(x, y) > .55: L.set(x, y, HIELO_F)
                continue
            c = HIELO_G if d < lim - 2.2 else HIELO_F
            if c == HIELO_G and hsh(x, y, s) < .035: c = HIELO_R             # burbujas atrapadas
            if c == HIELO_G and abs(d - (lim - 2.2)) < .5 and (x + 2 * y) % 7 == 0: c = HIELO_R
            L.set(x, y, c)

def copos_b(L, semilla=11, n=26):
    """Copos B: 1 px blanco con 1 px de sombra (están en el aire) y uno de cada cuatro en cruz de brazos tenues."""
    r = random.Random(semilla)
    for i in range(n):
        x, y = r.randint(3, L.w - 4), r.randint(3, L.h - 4)
        if bayer(x + 2, y + 3) > .3: L.set(x + 2, y + 3, L.pal[4])
        if i % 4 == 0:
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(x + ddx, y + ddy, hexc("#bcd6e0"))
        L.set(x, y, hexc("#f4fafc"))

NIEBLA_C = hexc("#c9d8df")
def niebla_b(L, semilla=1):
    """Niebla B: jirones alargados en horizontal que SUBEN UN PELDAÑO la paleta del agua (profundo→medio, medio→claro,
    claro→lechoso) y velan un 30 % lo que haya encima (peces, hojas), con 1–2 px de borde tramado; en el corazón del
    jirón, un segundo peldaño. Es el mismo truco que la sombra de nube pero hacia el blanco: sin damero.
    A: manchas blancas al 45 % con borde duro."""
    p = L.pal; lech = mix(p[2], NIEBLA_C, .45)
    sube = {p[0]: p[1], p[1]: p[2], p[2]: lech, p[3]: mix(p[3], NIEBLA_C, .4), p[4]: p[0]}
    for y in range(L.h):
        for x in range(L.w):
            v = math.sin(x * .045 + semilla) + .9 * math.sin(x * .021 - y * .16 + semilla * 2) + .7 * math.sin(y * .29 + x * .013)
            v += (bayer(x, y) - .5) * .45
            if v < .95: continue
            c = L.px[y][x]
            c = sube.get(c, mix(c, NIEBLA_C, .30))
            if v > 1.7: c = sube.get(c, mix(c, NIEBLA_C, .25))
            L.px[y][x] = c

def nube_b(L, cx, cy, rx, ry):
    """Sombra de nube B: no pinta encima; BAJA UN PELDAÑO la paleta del agua (claro→medio, medio→profundo,
    destello→medio) dentro de una forma de nube de varios lóbulos, con 2 px de borde tramado. A: elipse en damero."""
    lob = [(cx, cy, 1.0), (cx - rx * .55, cy + ry * .25, .7), (cx + rx * .5, cy + ry * .15, .75), (cx + rx * .1, cy - ry * .5, .6)]
    p = L.pal; baja = {p[2]: p[1], p[1]: p[0], p[0]: mix(p[0], p[4], .5), p[3]: p[1]}
    for y in range(L.h):
        for x in range(L.w):
            fv = max(1 - math.hypot((x - lx) / (rx * s), (y - ly) / (ry * s)) for (lx, ly, s) in lob)
            if fv + (bayer(x, y) - .5) * .25 > 0:
                c = L.px[y][x]
                if c in baja: L.px[y][x] = baja[c]

ARENA, ARENA_O, ARENA_C, BARRO = hexc("#b3a78c"), hexc("#8a7f6a"), hexc("#d2c7a8"), hexc("#615645")
def orilla_seca_b(L, alto=3):
    """Orilla seca B: franja de arena con borde ondulado, línea de barro húmedo oscuro donde toca el agua, guijarros
    con brillo y una franja de agua somera tramada delante. A: ruido marrón de 1–3 filas."""
    for x in range(L.w):
        top = L.h - alto - round(math.sin(x * .15) * .9 + math.sin(x * .37 + 1) * .6)
        if bayer(x, top - 1) > .5: L.set(x, top - 1, L.pal[4])
        for y in range(top, L.h):
            c = BARRO if y == top else ARENA
            hh = hsh(x, y, 8)
            if y > top and hh < .22: c = ARENA_O
            elif y > top and hh < .30: c = ARENA_C
            L.set(x, y, c)

# =====================================================================================================================
# REACCIONES Y SECRETOS B
# =====================================================================================================================
def luciernaga_b(L, x, y):
    """Luciérnaga B: centro casi blanco, cruz amarilla maciza, diagonales tramadas y su REFLEJO tenue en el agua.
    A: punto amarillo con un halo verde oliva que parecía suciedad."""
    L.set(x + 1, y + 3, mix(hexc("#f6e58d"), L.pal[1], .45))
    for ddx, ddy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        if bayer(x + ddx, y + ddy) > .5: L.set(x + ddx, y + ddy, mix(hexc("#f6e58d"), L.pal[1], .55))
    for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(x + ddx, y + ddy, hexc("#e6cf5c"))
    L.set(x, y, hexc("#fffbe0"))

FAROL_B = ["dffd", "fnnf", "fnNf", "dffd"]
P_FAROL_B = {"d": "#7a4218", "f": "#f4a340", "n": "#ffe9a8", "N": "#fff8dc"}
def farol_b(L, x, y):
    """Farolillo B (flotante, visto desde arriba): caja de papel 4×4 con la luz dentro y un CHARCO DE LUZ cálida en el
    agua alrededor (un disco ámbar y un aro tramado, colores fijos). A: halo marrón tramado, parecía tierra."""
    cx, cy = x + 1.5, y + 1.5
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            d = math.hypot(dx, dy) + (bayer(cx + dx, cy + dy) - .5) * 1.2
            px_, py_ = cx + dx, cy + dy
            c = L.get(px_, py_)
            if c not in L.pal: continue
            if d < 3.4: L.set(px_, py_, mix(L.pal[2], hexc("#ffb050"), .50))
            elif d < 5.4 and bayer(px_, py_) > .45: L.set(px_, py_, mix(L.pal[1], hexc("#ffb050"), .38))
    sombra_suelo(L, x, y, FAROL_B, 1, 1, .4)
    X.sprite(L, x, y, FAROL_B, P_FAROL_B)

def fuegos_b(L, cx, cy, r, col):
    """Fuegos B: 12 rayos continuos que pasan de casi blanco al color y CAEN un poco al final, con la
    punta tramada. A: puntos sueltos en anillos."""
    cc = hexc(col); clar = mix(cc, BLANCO, .6)
    for a in range(0, 360, 30):
        ra = math.radians(a + 15 * (a // 30 % 2) * 0)
        L.set(cx, cy, clar)
        for i in range(1, int(r) + 1):
            k = i / r
            x_ = cx + math.cos(ra) * i; y_ = cy + math.sin(ra) * i * .75 + 1.6 * k * k
            if i == int(r) and bayer(x_, y_) < .5: continue
            L.set(x_, y_, clar if k < .5 else cc)

def fugaz_b(L, x, y):
    """Estrella fugaz B: cabeza blanca con brillo y estela de 9 px en escalera 1:3 que se apaga en 4 peldaños de color
    (sin tramado). A: puntos tramados que no se leían como trazo."""
    cols = ["#ffffff", "#e8eef7", "#e8eef7", "#c4d2e6", "#c4d2e6", "#9fb3d0", "#9fb3d0", "#7d96b8", "#7d96b8"]
    for i, c in enumerate(cols): L.set(x - i, y - i // 3, hexc(c))
    L.set(x + 1, y, hexc("#c4d2e6")); L.set(x, y + 1, hexc("#9fb3d0"))

def fantasma_b(L, x, y):
    """Pez fantasma B: SILUETA definida (borde macizo de 1 px dorado pálido) con el interior tramado al 25 % y la
    estela de purpurina con destellos en cruz. A: todo tramado al 50 %: un pez de ajedrez."""
    pix = {}
    pez_b(L, x, y, 0.0, "adulto", "ogon", 1, curva=.3, fase=1.0, capa=lambda ix, iy, tipo, c: pix.__setitem__((ix, iy), tipo))
    for (ix, iy), tipo in pix.items():
        borde = any((ix + a, iy + b) not in pix for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if borde and tipo in ("cuerpo", "cola_s", "aleta_s"): L.set(ix, iy, hexc("#f7e7a0"))
        elif tipo.endswith("_t") or tipo.endswith("_p"):
            if bayer(ix, iy) > .6: L.set(ix, iy, hexc("#f7e7a0"))
        elif bayer(ix, iy) > .78: L.set(ix, iy, hexc("#fff6c8"))
    r = random.Random(4)
    for i in range(12):
        px_, py_ = x - 34 - i * 2 + r.randint(-1, 1), y + r.randint(-3, 3) + i // 4
        L.set(px_, py_, hexc("#fff6c8"))
        if i % 4 == 0:
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(px_ + ddx, py_ + ddy, hexc("#b9a860"))

# =====================================================================================================================
# HUNDIMIENTO B (lo hace pez_b con «costado»: al tumbarse enseña el vientre claro y esconde una aleta)
# =====================================================================================================================
HUNDE = [(0, 0), (0, .6), (.15, 1), (.45, 1), (.75, 1), (1, 1)]
def hundimiento(L, i, b):
    z, tum = HUNDE[i]
    if z < 1:
        if b: pez_b(L, 34, 13, 0.0, "viejo", "showa", 9, curva=.15, z=z, tumbado=tum)
        else: M.pez(L, 34, 13, 0.0, "viejo", "showa", 9, curva=.15, z=z, tumbado=tum)
    if .3 < z < 1: L.set(16 + i, 10 - i, M.BURBUJA); L.set(20, 16 - i, M.BURBUJA)
    if z >= 1:
        M.onda(L, 22, 13, 6, .7)
        (loto_b if b else M.loto)(L, 22, 13)

# =====================================================================================================================
# ESCENA COMPLETA (misma composición que maqueta.escena + algas y camino) en A o en B
# =====================================================================================================================
def escena(version="b", momento="dia", t=3.0):
    b = version == "b"
    L = (LienzoB if b else M.Lienzo)(momento=momento, t=t); L.piedras()
    for xa in (38, 44, 130, 196):
        (algas_b if b else X.algas)(L, xa, 72 if xa != 130 else 14, 6 if not b else 7, xa)
    if b: huevos_b(L, 143, 29)          # B: junto al nenúfar pero a la vista (en A quedaban tapados por la hoja)
    else: M.huevos(L, 150, 20)
    lento = .3 if momento == "noche" else 1.0
    P = pez_b if b else M.pez
    P(L, 60, 26, math.radians(200), "adulto", "kohaku", 4, curva=.5 * lento, fase=1.0)
    P(L, 120, 56, math.radians(-15), "adulto", "ogon", 2, curva=-.4 * lento, fase=2.5)
    P(L, 176, 44, math.radians(120), "viejo", "showa", 9, curva=.25, fase=.5)
    P(L, 88, 66, math.radians(160), "joven", "sanke", 5, curva=.6, fase=2.0)
    for i, (dx, dy) in enumerate([(0, 0), (5, 3), (-3, 5), (7, -2)]):
        P(L, 28 + dx, 58 + dy, math.radians(30 + i * 9), "alevin", ["kohaku", "ogon", "bekko", "kohaku"][i], i, fase=i)
    (nenufar_b if b else M.nenufar)(L, 158, 24, 8, flor=True); M.nenufar(L, 22, 16, 5)
    if momento != "noche":
        M.pienso(L, [(96, 30), (99, 33), (93, 34), (101, 29)]); M.onda(L, 97, 31, 9, .8); M.onda(L, 97, 31, 5, .5)
    else:
        (luna_b if b else M.luna)(L, 70, 52)
    L.set(184, 34, M.BURBUJA); L.set(183, 31, M.BURBUJA)
    (camino_b if b else (lambda L, n: X.camino(L, n)))(L, 5)
    return L.imagen()

# =====================================================================================================================
# PARES A/B
# =====================================================================================================================
def _con_lienzo_global(L, fn):
    """X.hielo usa W/H globales: en recortes pequeños se le dan las medidas del recorte."""
    W0, H0 = X.W, X.H; X.W, X.H = L.w, L.h
    try: fn()
    finally: X.W, X.H = W0, H0

def _frio(L, k=.22, col="#8fb2c4"):
    L.pal = [mix(c, hexc(col), k) for c in L.pal]; L.px = [[L.agua(x, y) for x in range(L.w)] for y in range(L.h)]

def _tiras(n, w, h, dib, b, momento="dia", t=1.0):
    """Varias viñetas en fila (para secuencias): devuelve una imagen de arte (sin escalar)."""
    im = Image.new("RGB", (n * w + (n - 1), h), (16, 18, 28))
    for i in range(n):
        L = M.Lienzo(w, h, momento, t=t + i); dib(L, i, b)
        im.paste(_arte(L), (i * (w + 1), 0))
    return im

def _arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

# Cada elemento: id, (ancho, alto) del recorte en px de arte, escala, momento, función(L, b) que dibuja A (b=False) o B.
def _pez(b, *a, **k): return (pez_b if b else M.pez)(*a, **k)
def _variedad(v, sem):
    return lambda L, b: _pez(b, L, 32, 15, 0.0, "adulto", v, sem, curva=.3, fase=1.0)

ELEMENTOS = [
    ("koi-cuerpo", (48, 30), 8, "dia", lambda L, b: (pez_b(L, 32, 15, 0.0, "adulto", "kohaku", 4, curva=.3, fase=1.0, f={"cuerpo", "aletas", "volumen"})
                                                    if b else M.pez(L, 32, 15, 0.0, "adulto", "kohaku", 4, curva=.3, fase=1.0))),
    ("koi-cola", (48, 30), 8, "dia", lambda L, b: (pez_b(L, 32, 15, 0.0, "adulto", "kohaku", 4, curva=.3, fase=1.0, f={"cola"})
                                                  if b else M.pez(L, 32, 15, 0.0, "adulto", "kohaku", 4, curva=.3, fase=1.0))),
    ("koi-viejo", (50, 30), 8, "dia", lambda L, b: _pez(b, L, 34, 15, 0.0, "viejo", "kohaku", 4, curva=.25, fase=1.2)),
    ("koi-joven", (36, 22), 8, "dia", lambda L, b: _pez(b, L, 24, 11, 0.0, "joven", "kohaku", 4, curva=.25, fase=1.2)),
    ("koi-alevin", (36, 22), 8, "dia", lambda L, b: [_pez(b, L, 12 + k * 5, 7 + (k % 2) * 5 + k, .3, "alevin", "kohaku", k, fase=k) for k in range(4)]),
    ("huevos", (36, 26), 8, "dia", lambda L, b: (M.nenufar(L, 24, 12, 7), (huevos_b(L, 9, 17) if b else M.huevos(L, 10, 17, 6)),
                                                 M.pienso(L, [(22, 23), (26, 21), (30, 24)]))),
] + [("var-" + v, (48, 30), 8, "dia", _variedad(v, 4 + i)) for i, v in enumerate(M.VARIEDADES)] + [
    ("agua-dia", (80, 40), 8, "dia", None),
    ("agua-tarde", (80, 40), 8, "tarde", None),
    ("agua-noche", (80, 40), 8, "noche", None),
    ("piedras", (60, 30), 8, "dia", lambda L, b: (piedras_b(L, 7, 5) if b else M.Lienzo.piedras(L, 7, 5))),
    ("loto", (30, 26), 8, "dia", lambda L, b: (nenufar_b if b else M.nenufar)(L, 15, 13, 8, flor=True)),
    ("luna", (30, 26), 8, "noche", lambda L, b: (luna_b(L, 15, 12) if b else M.luna(L, 15, 12))),
    ("hundimiento", None, 6, "dia", None),
    ("rana", (30, 26), 8, "dia", lambda L, b: (M.nenufar(L, 15, 13, 8), (rana_b(L, 10, 9) if b else X.rana(L, 12, 10)))),
    ("rana-croa", (30, 26), 8, "dia", lambda L, b: (M.nenufar(L, 15, 13, 8), (rana_b(L, 10, 9, True) if b else X.rana(L, 12, 9, True)))),
    ("libelula", (44, 28), 8, "dia", lambda L, b: (M.nenufar(L, 13, 17, 7), (libelula_b(L, 8, 14, False) if b else X.sprite(L, 9, 15, X.LIBELULA, X.P_LIB)),
                                                   (libelula_b(L, 27, 4) if b else X.libelula(L, 30, 5)))),
    ("renacuajos", (40, 24), 8, "dia", lambda L, b: (renacuajos_b if b else X.renacuajos)(L, 20, 12, 5)),
    ("garza", (72, 48), 6, "dia", lambda L, b: (M.pez(L, 22, 40, 3.4, "adulto", "kohaku", 4, curva=.4), (garza_b(L, 36, 22) if b else X.garza(L, 28, 22)))),
    ("algas", (50, 26), 8, "dia", lambda L, b: [(algas_b if b else X.algas)(L, x, 22, 6 + x % 3, x) for x in (10, 16, 32, 38)]),
    ("camino", (64, 18), 8, "dia", lambda L, b: (camino_b(L, 8, 9) if b else [(X.sombra(L, 6 + i * 6, 10 - (i % 2), X.PIEDRA, 1, 1), X.sprite(L, 6 + i * 6, 10 - (i % 2), X.PIEDRA, X.P_PIEDRA)) for i in range(8)])),
    ("hojas-otono", (60, 30), 8, "dia", lambda L, b: (hojas_otono_b(L, [(8, 6), (26, 14), (44, 5), (14, 21), (36, 22), (50, 17)]) if b else
                                                     [(X.sombra(L, x, y, X.HOJA_OTONO[i % 3], 1, 2), X.sprite(L, x, y, X.HOJA_OTONO[i % 3], X.P_OTONO)) for i, (x, y) in enumerate([(8, 6), (26, 14), (44, 5), (14, 21), (36, 22), (50, 17)])])),
    ("petalos", (80, 40), 8, "dia", lambda L, b: (petalos_b(L, 11, 16) if b else _petalos_a(L))),
    ("hielo-copos", (80, 40), 8, "dia", lambda L, b: (_frio(L), _pez(b, L, 46, 20, .2, "adulto", "kohaku", 4, curva=.1),
                                                      _con_lienzo_global(L, lambda: hielo_b(L) if b else X.hielo(L)), (copos_b(L) if b else _copos_a(L)))),
    ("niebla", (80, 40), 8, "dia", lambda L, b: (_frio(L), M.pez(L, 46, 20, .2, "adulto", "kohaku", 4, curva=.2), (niebla_b if b else X.niebla)(L))),
    ("nube", (80, 40), 8, "dia", lambda L, b: ((nube_b if b else X.nube)(L, 30, 20, 22, 10), M.pez(L, 56, 22, .2, "adulto", "kohaku", 4, curva=.35, fase=1))),
    ("orilla-seca", (70, 30), 8, "dia", lambda L, b: (X.tintar(L, "#5aa37a", .26), M.pez(L, 40, 12, 2.6, "adulto", "kohaku", 4, curva=.2), (orilla_seca_b if b else X.orilla_seca)(L))),
    ("luciernagas", (60, 30), 8, "tarde", lambda L, b: (X.tintar(L, "#e3a36f", .14), M.pez(L, 34, 16, .2, "adulto", "ogon", 2, curva=.3),
                                                        [(luciernaga_b if b else X.luciernaga)(L, x, y) for x, y in ((10, 7), (50, 22), (24, 25))])),
    ("farolillos", (60, 30), 8, "noche", lambda L, b: [(farol_b if b else X.farol)(L, x, y) for x, y in ((10, 6), (30, 17), (48, 5))]),
    ("fuegos", (60, 30), 8, "noche", lambda L, b: [(fuegos_b if b else X.fuegos)(L, x, y, r, c)
                                                   for x, y, r, c in ((16, 13, 9, "#e58fa8"), (42, 19, 7, "#f4d35e"), (48, 7, 5, "#6fb3c2"))]),
    ("luna-fases", (72, 20), 8, "noche", lambda L, b: [(luna_b(L, 9 + i * 18, 10, f) if b else X.luna_fase(L, 9 + i * 18, 10, f)) for i, f in enumerate((.15, .32, .5, .72))]),
    ("fugaz", (40, 20), 8, "noche", lambda L, b: (fugaz_b(L, 26, 9) if b else X.fugaz(L, 16, 6))),
    ("fantasma", (70, 34), 8, "noche", lambda L, b: ((luna_b(L, 10, 8) if b else M.luna(L, 10, 8)), (fantasma_b if b else X.fantasma)(L, 50, 18))),
]

def _petalos_a(L):
    r = random.Random(11)
    for _ in range(16):
        x, y = r.randint(4, L.w - 4), r.randint(4, L.h - 4)
        L.set(x, y, hexc("#f6c9d6")); L.set(x + 1, y, hexc("#eaa3bb")) if r.random() < .5 else None
def _copos_a(L):
    r = random.Random(11)
    for _ in range(26):
        x, y = r.randint(2, L.w - 2), r.randint(2, L.h - 2); L.set(x, y, hexc("#eef6f9"))

def par(ident, dims, esc, momento, fn, t=2.0):
    """Devuelve (imagen A, imagen B) ya escaladas, mismo encuadre y mismo agua (salvo en los elementos de agua)."""
    out = []
    for b in (False, True):
        if ident == "hundimiento":
            im = _tiras(len(HUNDE), 44, 26, hundimiento, b)
        elif ident.startswith("agua-"):
            L = (LienzoB if b else M.Lienzo)(dims[0], dims[1], momento, t=t); im = _arte(L)
        else:
            L = M.Lienzo(dims[0], dims[1], momento, t=t); fn(L, b); im = _arte(L)
        out.append(im.resize((im.width * esc, im.height * esc), Image.NEAREST))
    return out

# =====================================================================================================================
# TEXTOS PARA EL COMPARADOR (ab.json)
# =====================================================================================================================
TEXTOS = {
 "koi-cuerpo": ("Koi adulto: cuerpo, cabeza y aletas", "Peces",
   "Cuerpo en forma de torpedo con la cabeza redondeada, aletas pectorales como palas macizas y un filo de luz arriba-izquierda.",
   "A parecía una zanahoria con pinchos; B se lee como un pez gordito que flota, con las aletas a la vista.",
   "Pierde algo de finura: el pez se ve más rechoncho."),
 "koi-cola": ("Koi adulto: cola", "Peces",
   "La cola es un abanico de dos lóbulos macizo, más claro en la base y más transparente en las puntas, sin tramado.",
   "A salía como hilos sueltos en forma de X; B es una cola que se reconoce y sigue la onda del cuerpo.",
   "Al ser maciza, se ve algo más pesada que una aleta de verdad."),
 "koi-viejo": ("Koi viejo", "Peces",
   "Más ancho y pesado, aletas más largas, colores apagados (desaturados en vez de grises), cola algo gastada y barbillas de 2 px.",
   "Se nota que es grande y viejo sin perder su variedad; A solo parecía un koi descolorido.",
   "La cola gastada puede leerse como «enfermo» en vez de «viejo»."),
 "koi-joven": ("Koi joven", "Peces",
   "Cuerpo de torpedo algo más ancho, cola maciza más larga y dos aletitas tramadas.",
   "A era una cápsula blanca con una raya; B ya es un koi pequeño.",
   ""),
 "koi-alevin": ("Alevines", "Peces",
   "Cada alevín es una astilla recta de 5 px con un ojo oscuro delante, cuerpo pálido, punta de cola que se mece y 1 px de sombra.",
   "A eran gusanitos en zigzag; B se lee como un banco de pececillos alineados.",
   "Son más discretos: a distancia se ven menos que los de A."),
 "huevos": ("Huevos", "Peces",
   "La puesta es un racimo apretado de huevos claros sobre una mancha de «gelatina» verdosa, junto al nenúfar y a la vista.",
   "En A los huevos eran granos sueltos del mismo amarillo que el pienso (y en la escena quedaban tapados por la hoja).",
   "La gelatina añade un color nuevo a la paleta."),
 "var-kohaku": ("Kohaku", "Variedades",
   "Sillas rojas de borde irregular solo sobre el lomo, con el morro y el arranque de la cola blancos.",
   "Es el dibujo clásico del kohaku: el blanco limpio en los extremos es lo que lo hace elegante.",
   "Incluye el cuerpo nuevo (ver «Koi adulto»)."),
 "var-sanke": ("Sanke", "Variedades",
   "Kohaku con menos rojo más un par de manchitas negras redondas solo en el lomo, nunca en la cabeza.",
   "La regla de «negro solo en el lomo» es la que distingue al sanke del showa.",
   "Incluye el cuerpo nuevo; el negro es pequeño y puede pasar desapercibido."),
 "var-showa": ("Showa", "Variedades",
   "Fondo negro con sillas rojas y dos ventanas blancas, morro negro y aletas negras en la base (rasgo típico del showa).",
   "A era casi todo rojo-negro sin orden; B tiene los tres colores repartidos y las aletas lo delatan.",
   "Incluye el cuerpo nuevo."),
 "var-ogon": ("Ogon", "Variedades",
   "Brillo metálico: una franja clara en el lado de la luz, la cabeza más dorada y aletas doradas (no verdosas).",
   "El ogon es un pez «de metal»; sin brillo parecía un pez amarillo plano.",
   "Incluye el cuerpo nuevo."),
 "var-tancho": ("Tancho", "Variedades",
   "El círculo rojo va en la cabeza, redondo, entre y detrás de los ojos, con blanco alrededor.",
   "En A el rojo quedaba en la punta del morro y parecía una nariz roja.",
   "Incluye el cuerpo nuevo."),
 "var-asagi": ("Asagi", "Variedades",
   "Cabeza clara, lomo azul con escamas (damero sutil de dos azules), naranja solo en mejillas, flancos traseros y aletas.",
   "A tenía dos rayas naranjas de punta a punta que parecían un contorno; B se parece a un asagi de verdad.",
   "El damero de escamas podría titilar un poco cuando el pez se dobla."),
 "var-karasu": ("Karasu", "Variedades",
   "Negro azulado con un filo de luz gris arriba-izquierda y las puntas de las aletas blancas.",
   "Un pez negro en agua oscura desaparecía; el filo y las puntas blancas lo dibujan.",
   "Las puntas blancas son de un karasu concreto (hajiro), no de todos."),
 "var-bekko": ("Bekko", "Variedades",
   "Manchitas negras redondas en fila por el lomo, como un camino de piedras.",
   "Así es el bekko; las manchas grandes de A parecían agujeros.",
   "Incluye el cuerpo nuevo; cambio pequeño."),
 "agua-dia": ("Agua de día", "Agua y estanque",
   "Menos tramado (bandas de agua limpias con bordes de 1–2 px) y cáusticas como trazos sueltos de 3–5 px de una red de celdas.",
   "El agua de A era arenosa y dejaba diagonales largas; B es más tranquila y los brillos parecen luz del sol en el fondo.",
   "El agua de B tiene menos «textura» y puede parecer más plana."),
 "agua-tarde": ("Agua de tarde", "Agua y estanque",
   "El mismo agua más limpia y los mismos brillos cortos, en naranja.",
   "Mismo motivo que de día: menos ruido y sin rayas largas.",
   ""),
 "agua-noche": ("Agua de noche", "Agua y estanque",
   "Sin cáusticas de noche (no hay sol) y menos tramado.",
   "Los brillos de A de noche no tenían sentido y ensuciaban el agua oscura; la luna queda como única luz.",
   "La noche queda más quieta; puede parecer vacía sin luna."),
 "piedras": ("Piedras del fondo", "Agua y estanque",
   "Guijarros algo más claros que el agua, con canto iluminado y sombrita, en grupos de 1 a 3.",
   "Las manchas oscuras de A parecían agujeros o bichos; B se lee como piedras en el fondo.",
   "Se ven más: si hay muchas, compiten un poco con los peces."),
 "loto": ("Loto", "Agua y estanque",
   "Flor de pétalos puntiagudos de 7×7, clara arriba-izquierda y oscura abajo-derecha, con su sombra en la hoja.",
   "La cruz rosa de A parecía un «+»; B es una flor.",
   "Es más grande y tapa más hoja."),
 "luna": ("Luna (reflejo)", "Agua y estanque",
   "Disco macizo y más blanco con mares, borde sombreado, una fila que la onda desplaza, halo y destellos cortos.",
   "La luna de A era un damero plano; B tiene cara de luna y se nota que es un reflejo en el agua.",
   "Brilla más y llama más la atención de noche."),
 "hundimiento": ("Hundimiento (muerte)", "Peces",
   "Al tumbarse de costado enseña el vientre claro y esconde una aleta; el resto de la secuencia igual (con el pez y el loto nuevos).",
   "En A el paso «de costado» no se distinguía de «quieto»; el vientre claro lo cuenta sin palabras.",
   "Es algo más explícito; puede resultar triste."),
 "rana": ("Rana", "Criaturas",
   "Rana verde-lima más clara que la hoja, con ojos saltones, raya dorsal clara, patas traseras dobladas y sombra.",
   "En A era verde sobre verde y se confundía con el nenúfar; B se reconoce al momento.",
   "Es un poco más grande (9 px de ancho)."),
 "rana-croa": ("Rana croando", "Criaturas",
   "Al croar le salen dos sacos blancos a los lados de la cabeza.",
   "Hinchar el cuerpo 1 px no se veía; los sacos son el gesto de la rana verde de verdad.",
   ""),
 "libelula": ("Libélula", "Criaturas",
   "Abdomen largo y anillado, ojos grandes y cuatro alas largas con su manchita oscura en la punta.",
   "A parecía un avioncito o una cruz; B es una libélula.",
   "Es más grande y más llamativa."),
 "renacuajos": ("Renacuajos", "Criaturas",
   "Cabeza redonda de 2×2 con brillo y cola de 3 px que ondula y se difumina.",
   "Los guiones de A no tenían forma de nada.",
   "Cambio pequeño."),
 "garza": ("Sombra de garza", "Criaturas",
   "Sombra de la garza volando: alas abiertas y curvadas con las plumas de la punta, pico delante y patas que asoman por detrás.",
   "La garza posada vista desde arriba no se reconocía; un pájaro grande con las alas abiertas se entiende al instante.",
   "Es grande (~36 px) y más dramática al pasar."),
 "algas": ("Algas", "Criaturas",
   "Matas de tres hojas en abanico, oscuras en la base y claras en la punta, con sombrita.",
   "Los hilos de 1 px de A casi no se veían.",
   "Se ven más: menos «fondo» y más protagonistas."),
 "camino": ("Camino de piedras", "Criaturas",
   "Piedras planas de 4–5 px con tres formas, luz, canto oscuro, algo de musgo y sombra, en línea ondulada.",
   "Los ladrillos grises de A apenas se veían ni parecían piedras.",
   "Ocupan algo más: caben unas 29 por fila en vez de ~35."),
 "hojas-otono": ("Hojas de otoño", "Estaciones y clima",
   "Tres formas que se reconocen (arce, hoja alargada con nervio, ginkgo) de 4–5 px con sombra.",
   "Las motas de A parecían restos naranjas; B son hojas.",
   "Más grandes: con 10 hojas el agua se llena más."),
 "petalos": ("Pétalos de primavera", "Estaciones y clima",
   "Pétalos de 2 px con sombra; parte de ellos se juntan en dos pequeñas balsas.",
   "Las balsas de pétalos son la imagen típica del cerezo sobre el agua; sueltos parecían ruido.",
   "Cambio pequeño."),
 "hielo-copos": ("Hielo y copos de invierno", "Estaciones y clima",
   "Borde de hielo ondulado y suave en dos capas (blanca junto a la orilla, azulada hacia el agua) con burbujas atrapadas; algunos copos en cruz y con sombra.",
   "El borde dentado de A parecía un marco roto.",
   "El hielo de A tenía un aire más «escarchado»."),
 "niebla": ("Niebla", "Estaciones y clima",
   "Jirones alargados que aclaran el agua un tono y velan un poco lo que hay encima, con bordes difuminados.",
   "El damero blanco de A era muy duro; B parece bruma.",
   "Es más sutil: en pantalla pequeña puede pasar desapercibida."),
 "nube": ("Sombra de nube", "Estaciones y clima",
   "La nube no pinta encima: oscurece el agua un tono dentro de una forma con varios lóbulos y borde suave.",
   "El damero de A parecía una mancha sucia; B es sombra de verdad.",
   ""),
 "orilla-seca": ("Orilla seca (calor)", "Estaciones y clima",
   "Franja de arena con borde ondulado, línea de barro húmedo donde toca el agua y guijarros con brillo.",
   "El ruido marrón de A no se leía como orilla.",
   "El borde escalonado puede parecer un muro."),
 "luciernagas": ("Luciérnagas", "Reacciones y secretos",
   "Centro casi blanco, cruz amarilla, halo tenue y su reflejo en el agua.",
   "El halo verde oliva de A parecía suciedad; B brilla.",
   ""),
 "farolillos": ("Farolillos", "Reacciones y secretos",
   "Farolillo flotante visto desde arriba (caja de papel con la luz dentro) con un charco de luz ámbar en el agua.",
   "El halo marrón de A parecía tierra; B ilumina el agua.",
   "De noche el charco de luz sale algo pardo."),
 "fuegos": ("Fuegos artificiales", "Reacciones y secretos",
   "Rayos continuos que pasan de casi blanco al color y caen un poco al final.",
   "Los puntos sueltos de A no parecían una explosión.",
   "Más llamativos; tapan más agua."),
 "luna-fases": ("Fases de la luna", "Reacciones y secretos",
   "La parte oscura de la luna se insinúa con un disco tenue, así la fase siempre se lee.",
   "En A la luna creciente eran tres píxeles sueltos.",
   ""),
 "fugaz": ("Estrella fugaz", "Reacciones y secretos",
   "Cabeza blanca con brillo y estela de 9 px que se apaga en cuatro tonos, sin tramado.",
   "En A eran puntos sueltos que no se leían como un trazo.",
   ""),
 "fantasma": ("Pez fantasma", "Reacciones y secretos",
   "Silueta con borde dorado pálido macizo e interior casi vacío, y estela de purpurina con destellos en cruz.",
   "En A era un pez de ajedrez; B se lee como un pez de luz.",
   "Puede parecer un dibujo de contorno (radiografía) más que un fantasma."),
}

SIN_CAMBIOS = [
 {"titulo": "Nenúfar", "motivo": "Se lee bien: disco con muesca, luz arriba-izquierda, venas y sombra. Lo que fallaba era la rana encima (ver «Rana»)."},
 {"titulo": "Pienso y onda de toque", "motivo": "Los granos con sombra y los anillos achatados funcionan; con los huevos nuevos ya no se confunden."},
 {"titulo": "Piedrecita que rebota", "motivo": "Los cuatro anillos que encogen y se juntan cuentan el rebote; la piedra es un instante y no necesita más."},
 {"titulo": "Sombra del pez", "motivo": "Probé una sombra más densa y sin aletas: sobre agua oscura apenas cambia. Con la cola nueva maciza la sombra de A ya sale limpia."},
 {"titulo": "Burbujas", "motivo": "1 px claro que sube: a este tamaño no hay nada mejor."},
]

def generar(out):
    os.makedirs(out, exist_ok=True); lista = []
    for (ident, dims, esc, momento, fn) in ELEMENTOS:
        a, b = par(ident, dims, esc, momento, fn)
        a.save(os.path.join(out, ident + "-a.png")); b.save(os.path.join(out, ident + "-b.png"))
        tit, grupo, cambio, porque, riesgo = TEXTOS[ident]
        lista.append({"id": ident, "titulo": tit, "grupo": grupo, "a": ident + "-a.png", "b": ident + "-b.png",
                      "cambio": cambio, "porque": porque, "riesgo": riesgo})
    escena("a").save(os.path.join(out, "conjunto-a.png")); escena("b").save(os.path.join(out, "conjunto-b.png"))
    lista.append({"id": "conjunto", "titulo": "Escena completa de día", "grupo": "Conjunto", "a": "conjunto-a.png", "b": "conjunto-b.png",
                  "cambio": "Todas las propuestas B juntas en la misma escena (con algas y camino de piedras en las dos).",
                  "porque": "Para ver si el conjunto es coherente y no solo cada pieza suelta.",
                  "riesgo": "Si se eligen B sueltas, el resultado será una mezcla de esta escena y la A."})
    orden = ["Peces", "Variedades", "Agua y estanque", "Criaturas", "Estaciones y clima", "Reacciones y secretos", "Conjunto"]
    lista.sort(key=lambda e: orden.index(e["grupo"]))
    datos = {"elementos": lista, "sin_cambios": SIN_CAMBIOS}
    with open(os.path.join(out, "ab.json"), "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
    return lista

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    if len(sys.argv) > 2 and sys.argv[2] == "escenas":
        os.makedirs(out, exist_ok=True)
        escena("a").save(os.path.join(out, "escena-dia-a.png")); escena("b").save(os.path.join(out, "escena-dia-b.png"))
    else:
        print(len(generar(out)), "pares")
