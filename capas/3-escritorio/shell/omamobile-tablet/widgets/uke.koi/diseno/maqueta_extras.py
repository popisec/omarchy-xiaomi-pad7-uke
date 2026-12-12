#!/usr/bin/env python3
"""maqueta_extras.py — referencia visual de los extras de uke.koi (estaciones, criaturas, reacciones, secretos).
Usa maqueta.py. Uso: python3 maqueta_extras.py DIR → estaciones.png, criaturas.png, reacciones.png, secretos.png"""
import math, random, sys, os
from PIL import Image, ImageDraw
import maqueta as M
from maqueta import hexc, mix, bayer, W, H, S

def sprite(L, x, y, filas, pal):
    """Dibuja una rejilla ASCII ('.' = transparente) con su esquina superior izquierda en (x, y)."""
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch != ".": L.set(x + i, y + j, mix(hexc(pal[ch]), L.pal[1], L.noche * .35))

def sombra(L, x, y, filas, dx=2, dy=3):
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch != "." and bayer(x + i + dx, y + j + dy) > .5: L.set(x + i + dx, y + j + dy, L.pal[4])

# ---- criaturas -------------------------------------------------------------------------------------------------
LIBELULA = ["..a.a..", "..aa...", "hcccccc", "..aa...", "..a.a.."]
P_LIB = {"h": "#1d3b3a", "c": "#4fd0c0", "a": "#dff3f0"}
RANA = [".o..o.", "vVvvVv", "vvvvvv", "vVvvVv", "v.vv.v"]
RANA_CROA = [".o..o.", "vVvvVv", "vyyyyv", "vyyyyv", "vVvvVv", "v.vv.v"]
P_RANA = {"v": "#a6d94f", "V": "#2f5e2a", "o": "#fff6c8", "y": "#e9f2a8"}
HOJA_OTONO = [["ab.", ".ba"], [".a", "ab", "b."], ["cc", ".c"]]
P_OTONO = {"a": "#d9822b", "b": "#b5541f", "c": "#e3b23c"}
FAROL = [".f.", "fnf", "fnf", ".d."]
P_FAROL = {"f": "#f4a340", "n": "#fff1b8", "d": "#8a4f1d"}
PIEDRA = ["pPp", "ppp"]
P_PIEDRA = {"p": "#7a8290", "P": "#b3bbc6"}

def libelula(L, x, y): sombra(L, x, y, LIBELULA, 3, 5); sprite(L, x, y, LIBELULA, P_LIB)
def rana(L, x, y, croa=False): sprite(L, x, y, RANA_CROA if croa else RANA, P_RANA)
def renacuajos(L, cx, cy, n=4, semilla=2):
    r = random.Random(semilla)
    for _ in range(n):
        x, y = cx + r.randint(-5, 5), cy + r.randint(-3, 3)
        L.set(x, y, hexc("#1a1a22")); L.set(x + 1, y, hexc("#1a1a22"))
        if bayer(x + 2, y) > .3: L.set(x + 2, y + r.choice((0, 1)), hexc("#2e2e3a"))
def garza(L, x, y):
    """Solo su sombra, grande y tramada: cuerpo, cuello largo y pico. Nunca toca a los peces."""
    def punto(px, py):
        if bayer(px, py) > .2: L.set(px, py, L.pal[4])
    for dy in range(-4, 5):
        for dx in range(-7, 8):
            if dx * dx / 49 + dy * dy / 16 <= 1: punto(x + dx, y + dy)
    for i in range(14):                                     # cuello en S
        cx, cy = x + 6 + i, y - 2 - round(math.sin(i / 13 * math.pi) * 5)
        for k in (0, 1): punto(cx, cy + k)
    for i in range(6): punto(x + 20 + i, y - 2)             # pico
    for i in range(10): punto(x - 7 - i, y + 1); punto(x - 7 - i, y + 3) if i % 2 else None   # patas
def algas(L, x, y, alto=6, fase=0.0):
    for i in range(alto):
        dx = round(math.sin(fase + i * .7) * (i / alto) * 1.5)
        c = hexc("#3a8f5c") if i % 2 else hexc("#58b06f")
        L.set(x + dx, y - i, mix(c, L.pal[0], .2))
        if i > 1 and bayer(x + dx + 1, y - i) > .6: L.set(x + dx + 1, y - i, mix(c, L.pal[0], .45))
def camino(L, n):
    """Una piedra por generación, en fila por la orilla de abajo (de izquierda a derecha)."""
    for i in range(n):
        x, y = 6 + i * 5 + (i % 2), H - 4 + (i % 3 == 1)
        sombra(L, x, y, PIEDRA, 1, 1); sprite(L, x, y, PIEDRA, P_PIEDRA)

# ---- estaciones ------------------------------------------------------------------------------------------------
def hielo(L, semilla=5):
    r = random.Random(semilla); borde = [3 + r.randint(0, 4) for _ in range(W + H)]
    for y in range(H):
        for x in range(W):
            d = min(x, W - 1 - x, y, H - 1 - y); lim = borde[(x + y * 3) // 6 % len(borde)]
            if d < lim:
                c = hexc("#cfe6ee") if d < lim - 2 else hexc("#a8cfdc")
                if d < lim - 1 or bayer(x, y) > .5: L.set(x, y, c)
def frio(L):
    L.pal = [mix(c, hexc("#8fb2c4"), .22) for c in L.pal]; L.px = [[L.agua(x, y) for x in range(L.w)] for y in range(L.h)]
def base(L, momento="dia"):
    L.piedras()
    for x in (38, 44, 130, 196): algas(L, x, 72 if x != 130 else 14, 6, x)
def peces(L, lento=1.0):
    M.pez(L, 60, 26, math.radians(200), "adulto", "kohaku", 4, curva=0.5 * lento, fase=1.0)
    M.pez(L, 120, 56, math.radians(-15), "adulto", "ogon", 2, curva=-0.4 * lento, fase=2.5)

def estacion(nombre):
    L = M.Lienzo(momento="dia", t=3.0); r = random.Random(11)
    if nombre == "invierno": frio(L)
    base(L); peces(L, 0.4 if nombre == "invierno" else 1.0)
    M.nenufar(L, 158, 24, 8, flor=nombre in ("primavera", "verano")); M.nenufar(L, 22, 16, 5)
    if nombre == "primavera":
        for _ in range(16):
            x, y = r.randint(4, W - 4), r.randint(4, H - 4)
            L.set(x, y, hexc("#f6c9d6"));  L.set(x + 1, y, hexc("#eaa3bb")) if r.random() < .5 else None
        renacuajos(L, 186, 68)
    if nombre == "verano":
        M.nenufar(L, 96, 14, 6, flor=True); M.nenufar(L, 190, 62, 6); libelula(L, 150, 12); rana(L, 20, 13)
    if nombre == "otono":
        for i in range(9):
            x, y = r.randint(6, W - 8), r.randint(6, H - 8); s = HOJA_OTONO[i % 3]
            sombra(L, x, y, s, 1, 2); sprite(L, x, y, s, P_OTONO)
    if nombre == "invierno":
        hielo(L)
        for _ in range(26):
            x, y = r.randint(2, W - 2), r.randint(2, H - 2); L.set(x, y, hexc("#eef6f9"))
    camino(L, 5)
    return L.imagen()

# ---- reacciones y secretos ----------------------------------------------------------------------------------------
def luna_fase(L, cx, cy, fase):
    """fase 0 nueva … 0.5 llena … 1 nueva."""
    k = math.cos(fase * 2 * math.pi)                       # 1 nueva, -1 llena
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dx * dx + dy * dy > 16: continue
            lim = k * math.sqrt(max(0, 16 - dy * dy))
            lit = dx > lim if fase < .5 else dx < -lim
            if lit and bayer(cx + dx, cy + dy) > .12 + math.sqrt(dx * dx + dy * dy) / 4 * .5: L.set(cx + dx, cy + dy, hexc("#d8dce6"))
def luciernaga(L, x, y):
    L.set(x, y, hexc("#f6e58d"))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if bayer(x + dx, y + dy) > .5: L.set(x + dx, y + dy, hexc("#a89a4f"))
def farol(L, x, y):
    for dy in range(-4, 8):
        for dx in range(-4, 7):
            if (dx - 1) ** 2 + (dy - 2) ** 2 < 20 and bayer(x + dx, y + dy) > .72: L.set(x + dx, y + dy, hexc("#8a5a2b"))
    sprite(L, x, y, FAROL, P_FAROL)
def fuegos(L, cx, cy, r, col):
    for a in range(0, 360, 30):
        for k in (r * .5, r * .8, r):
            x, y = cx + math.cos(math.radians(a)) * k, cy + math.sin(math.radians(a)) * k * .7
            if bayer(x, y) > .3: L.set(x, y, hexc(col))
def fugaz(L, x, y):
    for i in range(7):
        if bayer(x + i, y + i // 2) > i / 8: L.set(x + i, y + i // 2, hexc("#e8eef7"))
def fantasma(L, x, y):
    L2 = M.Lienzo(60, 30, "noche"); L2.px = [[None] * 60 for _ in range(30)]
    L2.set = lambda px, py, c, _s=L2: _s.px.__getitem__(int(py)).__setitem__(int(px), c) if 0 <= int(px) < 60 and 0 <= int(py) < 30 else None
    M.pez(L2, 40, 14, 0.0, "adulto", "ogon", 1, curva=0.3, fase=1.0)
    for j in range(30):
        for i in range(60):
            c = L2.px[j][i]
            if c is not None and c != L2.pal[4] and bayer(i, j) > .45: L.set(x + i - 40, y + j - 14, hexc("#f7e7a0"))
    r = random.Random(4)
    for i in range(14): L.set(x - 34 - i * 2 + r.randint(-1, 1), y + r.randint(-4, 4) + i // 4, hexc("#fff6c8"))

def panel(titulos, dibuja, momento="dia", ancho=70, alto=40):
    im = Image.new("RGB", (len(titulos) * ancho * S, alto * S + 16), (16, 18, 28)); d = ImageDraw.Draw(im)
    for i, t in enumerate(titulos):
        L = M.Lienzo(ancho, alto, momento[i] if isinstance(momento, list) else momento, t=2.0 + i); L.piedras(3 + i, 3)
        dibuja(L, t); im.paste(L.imagen(), (i * ancho * S, 16)); d.text((i * ancho * S + 4, 2), t, fill=(200, 205, 220))
    return im

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."; os.makedirs(out, exist_ok=True)
    nombres = ["primavera", "verano", "otono", "invierno"]
    im = Image.new("RGB", (W * S, (H * S + 18) * 4), (16, 18, 28)); d = ImageDraw.Draw(im)
    for i, n in enumerate(nombres):
        im.paste(estacion(n), (0, i * (H * S + 18) + 16)); d.text((4, i * (H * S + 18) + 2), n, fill=(200, 205, 220))
    im.save(os.path.join(out, "estaciones.png"))

    def cri(L, t):
        if t == "libelula": M.nenufar(L, 24, 22, 7); libelula(L, 20, 18); libelula(L, 46, 8)
        if t == "rana": M.nenufar(L, 20, 20, 8); rana(L, 17, 17); M.nenufar(L, 52, 22, 8); rana(L, 49, 18, croa=True)
        if t == "renacuajos": renacuajos(L, 30, 22, 5); renacuajos(L, 46, 14, 3, 5)
        if t == "garza (sombra)": M.pez(L, 22, 30, 3.4, "adulto", "kohaku", 4, curva=.4); garza(L, 28, 16)
        if t == "algas": [algas(L, x, 34, 5 + x % 3, x) for x in (14, 18, 40, 44, 49)]
        if t == "camino de piedras": [(sombra(L, 6 + i * 6, 34 - (i % 2), PIEDRA, 1, 1), sprite(L, 6 + i * 6, 34 - (i % 2), PIEDRA, P_PIEDRA)) for i in range(8)]
    panel(["libelula", "rana", "renacuajos", "garza (sombra)", "algas", "camino de piedras"], cri).save(os.path.join(out, "criaturas.png"))

    def rea(L, t):
        if t == "notificacion: gota": M.onda(L, 56, 10, 4, .9); M.onda(L, 56, 10, 2, .6); L.set(56, 10, hexc("#eaf6fa"))
        if t == "cargando: calido":
            L.pal = [mix(c, hexc("#e3a36f"), .14) for c in L.pal]; L.px = [[L.agua(x, y) for x in range(L.w)] for y in range(L.h)]
            M.pez(L, 40, 20, .2, "adulto", "ogon", 2, curva=.3); luciernaga(L, 14, 10); luciernaga(L, 58, 30)
        if t == "musica: vaiven": M.nenufar(L, 26, 20, 7, flor=True); M.onda(L, 26, 20, 11, .45); M.onda(L, 26, 20, 15, .25)
        if t == "cumple: farolillos": [farol(L, x, y) for x, y in ((14, 10), (36, 22), (54, 8))]
        if t == "nochevieja": fuegos(L, 22, 16, 9, "#e58fa8"); fuegos(L, 50, 24, 7, "#f4d35e"); fuegos(L, 46, 9, 5, "#6fb3c2")
        if t == "luna real + fugaz":
            for i, f in enumerate((.15, .32, .5, .72)): luna_fase(L, 10 + i * 16, 26, f)
            fugaz(L, 40, 6)
    panel(["notificacion: gota", "cargando: calido", "musica: vaiven", "cumple: farolillos", "nochevieja", "luna real + fugaz"], rea,
          momento=["dia", "tarde", "dia", "noche", "noche", "noche"]).save(os.path.join(out, "reacciones.png"))

    def sec(L, t):
        if t == "pez fantasma": M.luna(L, 10, 8); fantasma(L, 52, 24)
        if t == "piedrecita":
            for i, (x, r) in enumerate(((14, 6), (34, 4), (48, 3), (58, 2))): M.onda(L, x, 22 - i, r, .9 - i * .15)
            L.set(62, 18, hexc("#8a93a0"))
        if t == "tocar nenufar": M.nenufar(L, 22, 20, 8); M.nenufar(L, 52, 21, 8); M.onda(L, 52, 21, 11, .6); rana(L, 19, 17)
        if t == "lapiz cerca":
            L.set(40, 18, hexc("#eaf6fa")); M.onda(L, 40, 18, 3, .35)
            M.pez(L, 26, 26, math.radians(-30), "adulto", "kohaku", 4, curva=.2); M.pez(L, 56, 10, math.radians(150), "joven", "sanke", 5, curva=.3)
    panel(["pez fantasma", "piedrecita", "tocar nenufar", "lapiz cerca"], sec, momento=["noche", "dia", "dia", "dia"]).save(os.path.join(out, "secretos.png"))

# ---- temperatura y cielo reales (añadido 6-dic): python3 maqueta_extras.py DIR clima → clima.png
TEMP = [  # (hasta °C, tinte, cuánto, cáusticas, nombre)
    (2,  "#a9c4d4", .34, 0.0, "helada <=2"), (9, "#8fb2c4", .20, .4, "frio 3-9"), (19, None, 0, 1.0, "templado 10-19"),
    (27, "#2f9a9a", .16, 1.4, "calido 20-27"), (99, "#5aa37a", .26, 2.0, "calor >=28")]
def tintar(L, col, k):
    if col: L.pal = [mix(c, hexc(col), k) for c in L.pal]
    L.px = [[L.agua(x, y) for x in range(L.w)] for y in range(L.h)]
def niebla(L, semilla=1):
    for y in range(L.h):
        for x in range(L.w):
            v = math.sin(x * .09 + semilla) + math.sin(y * .21 + x * .03) + math.sin((x - y) * .05)
            if v > 1.1 and bayer(x, y) > .55: L.set(x, y, hexc("#dfe9ee"))
def nube(L, cx, cy, rx, ry):
    for y in range(L.h):
        for x in range(L.w):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1 + .25 * math.sin(x * .4) and bayer(x, y) > .5: L.set(x, y, L.pal[4])
def orilla_seca(L):
    r = random.Random(8)
    for x in range(L.w):
        for y in (L.h - 1, L.h - 2, L.h - 3):
            if y >= L.h - 1 - (x * 7 % 3) and r.random() < .8: L.set(x, y, hexc("#8a7f6a") if r.random() < .6 else hexc("#b3a78c"))
def clima(L, t):
    i = [n for *_, n in TEMP].index(t); _, col, k, _, _ = TEMP[i]
    tintar(L, col, k); L.piedras(4, 4)
    if i == 0: hielo(L); M.pez(L, 44, 22, .2, "adulto", "kohaku", 4, curva=.1)
    if i == 1: M.pez(L, 44, 24, .2, "adulto", "kohaku", 4, curva=.2); niebla(L)
    if i == 2: M.pez(L, 44, 22, .2, "adulto", "kohaku", 4, curva=.35, fase=1); nube(L, 20, 30, 18, 8)
    if i == 3: M.pez(L, 46, 24, -.3, "adulto", "kohaku", 4, curva=.5, fase=2); libelula(L, 12, 8)
    if i == 4:
        M.pez(L, 38, 18, 2.6, "adulto", "kohaku", 4, curva=.2); M.nenufar(L, 30, 16, 9); orilla_seca(L)
        M.onda(L, 58, 28, 3, .8); L.set(58, 28, M.BURBUJA)
if __name__ == "__main__":
    panel([n for *_, n in TEMP], clima).save(os.path.join(sys.argv[1] if len(sys.argv) > 1 else ".", "clima.png"))
