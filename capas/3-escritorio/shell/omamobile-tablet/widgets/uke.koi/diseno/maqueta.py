#!/usr/bin/env python3
"""maqueta.py — render de REFERENCIA del diseño de uke.koi (pixel-art, lienzo de arte 212x80, escala x5).
No es el widget: es la especificación visual ejecutable. El shader (pond.frag) debe reproducir estas reglas.
Uso: python3 maqueta.py DIR_SALIDA   → escena-dia.png, escena-noche.png, etapas.png, variedades.png, hundimiento.png"""
import math, random, sys, os
from PIL import Image, ImageDraw

W, H, S = 212, 80, 5
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
def bayer(x, y): return (BAYER[int(y) % 4][int(x) % 4] + 0.5) / 16.0
def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def mix(a, b, k): return tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))

# ---- paletas (agua: profundo, medio, claro, destello, sombra/fondo)
AGUA = {
    "dia":   [hexc(c) for c in ("#12324a", "#1b4a66", "#2a6a86", "#6fb3c2", "#0c2236")],
    "tarde": [hexc(c) for c in ("#2a2f4a", "#3d4466", "#66587a", "#e3a36f", "#1b1e33")],
    "noche": [hexc(c) for c in ("#0a1826", "#10263a", "#183650", "#3f6688", "#060f19")],
}
COLOR = {"blanco": "#f1ebe0", "naranja": "#f08a3c", "rojo": "#d9432f", "oro": "#f2c14e",
         "negro": "#2b2b33", "azul": "#7d9bb5", "crema": "#f4e3b5"}
COLOR = {k: hexc(v) for k, v in COLOR.items()}
OJO = hexc("#14141c")
HOJA, HOJA_OSC, HOJA_CLARA = hexc("#4f8a4a"), hexc("#35643a"), hexc("#7fb86a")
LOTO, LOTO_OSC, LOTO_CENTRO = hexc("#f2c4d0"), hexc("#e58fa8"), hexc("#f4d35e")
PIENSO, HUEVO, BURBUJA = hexc("#e9c46a"), hexc("#f4d9a0"), hexc("#cfe8ef")
VIEJO_GRIS = hexc("#b9b4a8")

# ---- variedades: base, color de mancha 1, color de mancha 2, patrón
VARIEDADES = {
    "kohaku": ("blanco", "rojo", None, "sillas"),
    "sanke":  ("blanco", "rojo", "negro", "sillas+motas"),
    "showa":  ("negro", "rojo", "blanco", "sillas+motas"),
    "ogon":   ("oro", None, None, "liso"),
    "tancho": ("blanco", "rojo", None, "luna"),
    "asagi":  ("azul", "naranja", None, "flancos"),
    "karasu": ("negro", None, None, "liso"),
    "bekko":  ("crema", "negro", None, "motas"),
}
# ---- etapas: largo del cuerpo (px de arte), medio ancho máximo, largo de cola, ¿ojos?, ¿aletas?, nº de sillas
ETAPAS = {
    "alevin": dict(L=4,  w=0.7, cola=1, ojos=False, aletas=False, sillas=0),
    "joven":  dict(L=11, w=2.0, cola=4, ojos=False, aletas=False, sillas=1),
    "adulto": dict(L=22, w=3.8, cola=7, ojos=True,  aletas=True,  sillas=3),
    "viejo":  dict(L=25, w=4.1, cola=7, ojos=True,  aletas=True,  sillas=3),
}

def perfil(u, w):
    """Medio ancho a lo largo del cuerpo (u=0 morro, 1 base de la cola)."""
    if u < 0.14: return w * math.sqrt(u / 0.14) * 0.92 + 0.35
    if u < 0.45: return w
    return w * (1 - 0.80 * (u - 0.45) / 0.55)

def manchas(variedad, semilla, n):
    base, c1, c2, patron = VARIEDADES[variedad]
    r = random.Random(semilla); out = []
    if patron == "luna": out.append((0.17, 0.0, 0.07, 0.6, c1))
    if "sillas" in patron:
        for i in range(n):
            out.append(((i + 0.5 + r.uniform(-.2, .2)) / max(n, 1) * 0.72 + 0.10, r.uniform(-.5, .5), r.uniform(.07, .13), r.uniform(.6, 1.2), c1))
    if "motas" in patron:
        for i in range(n + 1):
            out.append((r.uniform(.15, .9), r.uniform(-.8, .8), r.uniform(.045, .07), r.uniform(.3, .5), c2 or c1))
    if patron == "flancos": out += [(0.5, 1.0, 0.42, 0.45, c1), (0.5, -1.0, 0.42, 0.45, c1)]
    return out

class Lienzo:
    def __init__(self, w=W, h=H, momento="dia", t=0.0):
        self.w, self.h, self.pal, self.t = w, h, AGUA[momento], t
        self.noche = {"dia": 0.0, "tarde": 0.25, "noche": 0.55}[momento]
        self.px = [[self.agua(x, y) for x in range(w)] for y in range(h)]
    def agua(self, x, y):
        t = math.floor(self.t * 4) / 4          # el agua avanza a 4 pasos/s: no «hierve»
        v = math.sin(x * .11 + t * .7) + math.sin(y * .23 - t * .5 + x * .04) + math.sin((x + y) * .07 + t * .3)
        v = .5 + v * .16 + (bayer(x, y) - .5) * .30
        c = self.pal[0] if v < .42 else self.pal[1] if v < .66 else self.pal[2]
        # cáusticas: red fina de destellos donde dos ondas se cruzan
        k = abs(math.sin(x * .19 + y * .07 + t * .9) + math.sin(y * .31 - x * .05 - t * .6))
        zona = math.sin(x * .045 - t * .2) + math.sin(y * .09 + x * .02 + t * .15)   # solo en manchas de luz
        if k < .05 and zona > 1.15 and bayer(x + 1, y) > .5: c = self.pal[3]
        return c
    def set(self, x, y, c):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < self.w and 0 <= y < self.h: self.px[y][x] = c
    def get(self, x, y):
        x, y = int(math.floor(x)), int(math.floor(y))
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else self.pal[0]
    def piedras(self, semilla=7, n=9):
        r = random.Random(semilla)
        for _ in range(n):
            cx, cy = r.uniform(4, self.w - 4), r.uniform(4, self.h - 4)
            for dx in range(-2, 3):
                for dy in range(-1, 2):
                    if dx * dx / 5.0 + dy * dy / 1.6 < 1 and bayer(cx + dx, cy + dy) > .3: self.set(cx + dx, cy + dy, self.pal[4])
    def imagen(self):
        im = Image.new("RGB", (self.w, self.h))
        im.putdata([c for fila in self.px for c in fila])
        return im.resize((self.w * S, self.h * S), Image.NEAREST)

def pez(L, x, y, rumbo, etapa="adulto", variedad="kohaku", semilla=1, curva=0.0, fase=0.0, z=0.0, tumbado=0.0):
    """z: 0 en la superficie … 1 en el fondo (hundimiento). tumbado: 0…1 giro de costado al morir."""
    e = ETAPAS[etapa]; base_n, _, _, _ = VARIEDADES[variedad]
    esc = 1 - 0.30 * z
    largo, w, cola = e["L"] * esc, e["w"] * esc * (1 - 0.35 * tumbado), e["cola"] * esc
    def tinte(c):
        if etapa == "viejo": c = mix(c, VIEJO_GRIS, .35)
        if etapa == "alevin": c = mix(c, COLOR["crema"], .5)
        c = mix(c, L.pal[1], L.noche * .45)             # de noche tiran al azul del agua
        return mix(c, L.pal[4], min(1, z ** 1.5) * .85)  # al hundirse se funden con el fondo
    base = COLOR[base_n]; ms = manchas(variedad, semilla, e["sillas"])
    # espina: arco con ondulación que crece hacia la cola
    n = max(6, int(largo * 3)); pts = []; px_, py_, a = x, y, rumbo + math.pi
    for i in range(n + 1):
        u = i / n
        pts.append((px_, py_, a))
        a += curva / n + math.sin(fase - u * 4.2) * 0.9 * u / n * (0 if z > .2 else 1) * (0.5 if etapa == "viejo" else 1)
        px_ += math.cos(a) * largo / n; py_ += math.sin(a) * largo / n
    cx, cy, ca = pts[-1]
    def silueta(ox, oy, pintar):
        r = int(largo + cola + 6)
        for iy in range(int(y) - r, int(y) + r + 1):
            for ix in range(int(x) - r, int(x) + r + 1):
                qx, qy = ix + .5 - ox, iy + .5 - oy
                best = None
                for i, (sx, sy, sa) in enumerate(pts):
                    d = (qx - sx) ** 2 + (qy - sy) ** 2
                    if best is None or d < best[0]: best = (d, i, sx, sy, sa)
                d, i, sx, sy, sa = best; d = math.sqrt(d); u = i / n; rr = perfil(u, w)
                lado = (qx - sx) * -math.sin(sa) + (qy - sy) * math.cos(sa)
                v = lado / max(rr, .01)
                dentro = d <= rr
                # cola: dos lóbulos que se abren, tramados (aleta translúcida)
                tx, ty = (qx - cx) * math.cos(ca) + (qy - cy) * math.sin(ca), -(qx - cx) * math.sin(ca) + (qy - cy) * math.cos(ca)
                caida = 0.25 * tx if etapa == "viejo" else 0.0
                en_cola = 0 < tx <= cola and abs(ty - caida) < 0.6 + tx * 0.52 and not (tx > cola * .45 and abs(ty - caida) < (tx - cola * .45) * .55)
                # pectorales: a u≈0.28, hacia fuera y hacia atrás
                en_aleta = False
                if e["aletas"]:
                    fx, fy, fa = pts[int(n * .28)]
                    lx, ly = (qx - fx) * math.cos(fa) + (qy - fy) * math.sin(fa), -(qx - fx) * math.sin(fa) + (qy - fy) * math.cos(fa)
                    en_aleta = 0 <= lx <= 3.2 * esc and w * .7 < abs(ly) - lx * 0.35 < w + 2.2 * esc
                if dentro or en_cola or en_aleta: pintar(ix, iy, u, v, d, rr, dentro, qx - sx, qy - sy)
    if z < 0.98:  # sombra en el fondo: se acerca al pez según se hunde
        k = (1 - z)
        silueta(2.0 * k, 3.0 * k, lambda ix, iy, u, v, d, rr, dentro, nx, ny:
                L.set(ix, iy, L.pal[4]) if bayer(ix, iy) > .5 else None)
    def cuerpo(ix, iy, u, v, d, rr, dentro, nx, ny):
        if z > .55 and bayer(ix, iy) < (z - .55) / .45: return           # se deshace con tramado al final
        if not dentro:                                                   # aletas: tramado 50 %
            if bayer(ix, iy) > .45: L.set(ix, iy, tinte(mix(base, L.pal[2], .45)))
            return
        c = base
        for (mu, mv, ru, rv, col) in ms:
            if ((u - mu) / ru) ** 2 + ((v - mv) / rv) ** 2 < 1: c = COLOR[col]
        if etapa != "alevin":
            if rr > 1.4 and abs(v) < .22 and .22 < u < .78: c = mix(c, (0, 0, 0), .16)      # lomo
            if rr > 1.2 and d > rr - .9 and (nx + ny) > 0: c = mix(c, (0, 0, 0), .22)       # volumen: luz arriba-izquierda
        c = tinte(c)
        if e["ojos"] and tumbado < .5 and .07 < u < .15 and .55 < abs(v) < 1.0: c = tinte(OJO)
        L.set(ix, iy, c)
    silueta(0, 0, cuerpo)
    if etapa == "viejo" and z < .1:                                       # barbillas del viejo
        for s in (-1, 1):
            L.set(x + math.cos(rumbo) * 1.6 - math.sin(rumbo) * s * 1.6, y + math.sin(rumbo) * 1.6 + math.cos(rumbo) * s * 1.6, tinte(mix(base, (255, 255, 255), .3)))

def nenufar(L, cx, cy, r=7, flor=False):
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1 and bayer(cx + dx + 2, cy + dy + 3) > .4: L.set(cx + dx + 2, cy + dy + 3, L.pal[4])
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d2 = dx * dx + dy * dy
            if d2 > r * r + 1: continue
            if dx > 0 and dy > 0 and abs(dy - dx * 0.8) < 0.5 + dx * 0.12: continue            # muesca
            c = HOJA
            if d2 > (r - 1) ** 2 and dy + dx > 0: c = HOJA_OSC
            if d2 > (r - 2) ** 2 and d2 <= (r - 1) ** 2 and dx + dy < -r * .6: c = HOJA_CLARA
            if (dx == 0 and dy < -1) or (dy == 0 and dx < -1) or (dx == -dy and dx > 1): c = mix(HOJA, HOJA_OSC, .5)
            L.set(cx + dx, cy + dy, mix(c, L.pal[1], L.noche * .4))
    if flor: loto(L, cx - 2, cy - 2)

def loto(L, cx, cy):
    for dx, dy, c in [(0, -2, LOTO), (-2, 0, LOTO), (2, 0, LOTO_OSC), (0, 2, LOTO_OSC), (-1, -1, LOTO), (1, -1, LOTO), (-1, 1, LOTO_OSC), (1, 1, LOTO_OSC),
                      (0, -1, LOTO), (-1, 0, LOTO), (1, 0, LOTO), (0, 1, LOTO), (0, 0, LOTO_CENTRO)]:
        L.set(cx + dx, cy + dy, mix(c, L.pal[1], L.noche * .3))

def onda(L, cx, cy, r, fuerza=1.0):
    for a in range(0, 360, 3):
        x, y = cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r * .8
        if bayer(x, y) < fuerza: L.set(x, y, L.pal[3])

def huevos(L, cx, cy, n=5, semilla=3):
    r = random.Random(semilla)
    for _ in range(n):
        x, y = cx + r.randint(-3, 3), cy + r.randint(-2, 2)
        L.set(x, y, HUEVO); L.set(x + 1, y + 1, L.pal[4])

def pienso(L, pts):
    for x, y in pts: L.set(x + 1, y + 1, L.pal[4]); L.set(x, y, PIENSO)

def luna(L, cx, cy):
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dx * dx + dy * dy <= 16 and bayer(cx + dx, cy + dy) > .15 + math.sqrt(dx * dx + dy * dy) / 4 * .55: L.set(cx + dx, cy + dy, hexc("#d8dce6"))

def escena(momento, t=3.0):
    L = Lienzo(momento=momento, t=t); L.piedras()
    huevos(L, 150, 20)
    lento = 0.3 if momento == "noche" else 1.0
    pez(L, 60, 26, math.radians(200), "adulto", "kohaku", 4, curva=0.5 * lento, fase=1.0)
    pez(L, 120, 56, math.radians(-15), "adulto", "ogon", 2, curva=-0.4 * lento, fase=2.5)
    pez(L, 176, 44, math.radians(120), "viejo", "showa", 9, curva=0.25, fase=0.5)
    pez(L, 88, 66, math.radians(160), "joven", "sanke", 5, curva=0.6, fase=2.0)
    for i, (dx, dy) in enumerate([(0, 0), (5, 3), (-3, 5), (7, -2)]):
        pez(L, 28 + dx, 58 + dy, math.radians(30 + i * 9), "alevin", ["kohaku", "ogon", "bekko", "kohaku"][i], i, fase=i)
    nenufar(L, 158, 24, 8, flor=True); nenufar(L, 22, 16, 5)
    if momento != "noche":
        pienso(L, [(96, 30), (99, 33), (93, 34), (101, 29)]); onda(L, 97, 31, 9, .8); onda(L, 97, 31, 5, .5)
    else:
        luna(L, 70, 52)
    L.set(184, 34, BURBUJA); L.set(183, 31, BURBUJA)
    return L.imagen()

def hoja(titulo_items, ancho, alto, dibuja):
    cols = len(titulo_items); im = Image.new("RGB", (cols * ancho * S, alto * S + 16), (16, 18, 28))
    d = ImageDraw.Draw(im)
    for i, tit in enumerate(titulo_items):
        L = Lienzo(ancho, alto, t=1.0 + i); dibuja(L, i, tit)
        im.paste(L.imagen(), (i * ancho * S, 16)); d.text((i * ancho * S + 4, 2), tit, fill=(200, 205, 220))
    return im

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for m in ("dia", "tarde", "noche"): escena(m).save(os.path.join(out, "escena-%s.png" % m))
    def et(L, i, tit):
        if tit == "huevos": huevos(L, 20, 15, 6)
        elif tit == "alevines":
            for k in range(4): pez(L, 14 + k * 5, 12 + (k % 2) * 5, 0.3, "alevin", "kohaku", k, fase=k)
        else: pez(L, 38 if tit != "joven" else 28, 15, 0.0, tit, "kohaku", 4, curva=0.25, fase=1.2)
    hoja(["huevos", "alevines", "joven", "adulto", "viejo"], 46, 30, et).save(os.path.join(out, "etapas.png"))
    hoja(list(VARIEDADES), 44, 30, lambda L, i, v: pez(L, 37, 15, 0.0, "adulto", v, 4 + i, curva=0.3, fase=1.0)).save(os.path.join(out, "variedades.png"))
    zs = [(0, 0), (0, .5), (.15, 1), (.4, 1), (.65, 1), (.85, 1), (1, 1)]
    def hu(L, i, tit):
        z, tum = zs[i]
        if z < 1: pez(L, 38, 14, 0.0, "viejo", "showa", 9, curva=0.15, z=z, tumbado=tum)
        if .3 < z < 1: L.set(20 + i, 14 - i * 2, BURBUJA); L.set(26, 20 - i * 2, BURBUJA)
        if z >= 1: onda(L, 22, 15, 6, .7); loto(L, 22, 15)
    hoja(["0 quieto", "1 de lado", "2", "3 se hunde", "4", "5", "6 onda y loto"], 46, 30, hu).save(os.path.join(out, "hundimiento.png"))
