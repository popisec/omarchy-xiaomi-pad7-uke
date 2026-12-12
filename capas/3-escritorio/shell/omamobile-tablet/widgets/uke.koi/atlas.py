#!/usr/bin/env python3
"""atlas.py — genera atlas.png (sprites de pond.frag) a partir de las rejillas de diseno/ (final.py y sus piezas).
Uso: python3 atlas.py     (escribe atlas.png junto a este fichero e imprime la tabla de constantes para pond.frag)
Convenio: alfa 0 = transparente, 255 = opaco; magenta puro (255,0,255) = «sombra» (el shader pone el tono de fondo del agua).
La estacion «luna disco id» guarda en R el codigo del caracter (L=0, c=1, m=2, s=3; R = codigo*60)."""
import os, sys, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "diseno")); sys.path.insert(0, os.path.join(AQUI, "diseno", "c"))
from PIL import Image
import maqueta as M, maqueta_b as B, loto as CLO, rana as CR, luna as CL
from maqueta import hexc

SOMBRA = (255, 0, 255)
IMG = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
TABLA = []

def pon(nombre, filas, pal, x0, y0, offx=0, offy=0):
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch != ".": IMG.putpixel((x0 + i, y0 + j), tuple(pal[ch]) + (255,))
    w = max(len(f) for f in filas); h = len(filas)
    TABLA.append((nombre, x0, y0, w, h, offx, offy))
    return w, h

hx = lambda d: {k: hexc(v) for k, v in d.items()}
# loto (5 estados, 9x9)
for k, est in enumerate(("capullo", "abre1", "abre2", "abierta", "cerrada")):
    pon("LOTO_" + est.upper(), CLO.FOTOGRAMAS[est], hx(CLO.P_LOTO_C), k * 10, 0)
# rana
pr = hx(CR.P)
pon("RANA_SENTADA", CR.SENTADA, pr, 0, 10, 0, 0)
pon("RANA_PARPADEO", CR.PARPADEO, pr, 10, 10, 0, 0)
pon("RANA_PREPARA", CR.PREPARA, pr, 20, 10, 0, 2)
pon("RANA_CROA1", CR.CROA_1, pr, 30, 10, 0, -1)
pon("RANA_CROA2", CR.CROA_2, pr, 40, 10, 0, -3)
# rana en el aire (9x12) y patas del chapuzon (5x4) — T2
pon("RANA_AIRE", CR.AIRE, pr, 50, 10, 0, 0)
pon("RANA_PATAS", CR.PATAS, pr, 60, 10, 0, 0)
# libelula
pon("LIBELULA", B.LIB_B, hx(B.P_LIB_B), 0, 24)
# disco de la luna: colores reales y mapa de ids (en otra posicion)
pon("LUNA_DISCO", CL.DISCO, {k: v for k, v in CL.P_LUNA.items()}, 12, 24)
idpal = {"L": (0, 0, 0), "c": (60, 0, 0), "m": (120, 0, 0), "s": (180, 0, 0)}
pon("LUNA_ID", CL.DISCO, idpal, 24, 24)
# algas: 4 matas (fase = x), origen (0,0) = base
ALGA_O, ALGA_C, ALGA_P = B.ALGA_O, B.ALGA_C, B.ALGA_P
def alga(fase, alto=7):
    px = {}
    for dx in (-1, 0, 1): px[(dx, 1)] = SOMBRA
    for (bx, a, inc) in [(-1, alto - 2, -.55), (0, alto, .1), (1, alto - 1, .7)]:
        for i in range(a):
            d = round(bx + inc * i * .45 + math.sin(fase + i * .6) * (i / a) * 1.2)
            c = M.mix(ALGA_O, ALGA_C, i / max(1, a - 1)) if i < a - 1 else ALGA_P
            px[(d, -i)] = c
    return px
x0 = 40
for xa in (38, 44, 130, 196):
    px = alga(xa); mnx = min(p[0] for p in px); mny = min(p[1] for p in px); mxx = max(p[0] for p in px); mxy = max(p[1] for p in px)
    for (dx, dy), c in px.items(): IMG.putpixel((x0 + dx - mnx, 24 + dy - mny), tuple(c) + (255,))
    TABLA.append(("ALGA_%d" % xa, x0, 24, mxx - mnx + 1, mxy - mny + 1, mnx, mny)); x0 += mxx - mnx + 2
# camino de piedras: 5 piedras relativas a y0 (=0)
pp = hx(B.P_PIEDRA_B); ox, oy = 0, 4          # desplazamiento para que quepa (y puede ser -1)
cx0, cy0 = 0, 36; sh = []; st = []
for i in range(5):
    s = B.PIEDRAS_B[i % 3]; x = 5 + i * 7 - 5; y = oy - (1 if i % 3 == 1 else 0) + (1 if i % 4 == 3 else 0)
    for j, fila in enumerate(s):
        for ii, ch in enumerate(fila):
            if ch != ".": sh.append((x + ii + 1, y + j + 1))
    st.append((x, y, s, i))
for (a, b) in sh: IMG.putpixel((cx0 + a, cy0 + b), SOMBRA + (255,))
for (x, y, s, i) in st:
    for j, fila in enumerate(s):
        for ii, ch in enumerate(fila):
            if ch != ".": IMG.putpixel((cx0 + x + ii, cy0 + y + j), pp[ch] + (255,))
    if i % 3 == 2: IMG.putpixel((cx0 + x + 1, cy0 + y + 2), hexc("#6f9a5a") + (255,))
TABLA.append(("CAMINO", cx0, cy0, 34, 9, 5, -oy))     # offx: x real = 5 + col ; offy: y real = y0 + (fila - oy)
# fuente 3x5 (T2: burbuja del pez; F5: ficha del album): codigo 0 = espacio, 1-26 = A-Z, 27-36 = 0-9, 37 = guion, 38 = barra. Glifo i en x = (i % 32)*4, y = 47 + (i // 32)*6; alfa 255 = tinta
FUENTE = {
 "A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"], "C": ["011", "100", "100", "100", "011"],
 "D": ["110", "101", "101", "101", "110"], "E": ["111", "100", "110", "100", "111"], "F": ["111", "100", "110", "100", "100"],
 "G": ["011", "100", "101", "101", "011"], "H": ["101", "101", "111", "101", "101"], "I": ["111", "010", "010", "010", "111"],
 "J": ["001", "001", "001", "101", "010"], "K": ["101", "101", "110", "101", "101"], "L": ["100", "100", "100", "100", "111"],
 "M": ["101", "111", "111", "101", "101"], "N": ["110", "101", "101", "101", "101"], "O": ["010", "101", "101", "101", "010"],
 "P": ["110", "101", "110", "100", "100"], "Q": ["010", "101", "101", "110", "011"], "R": ["110", "101", "110", "101", "101"],
 "S": ["011", "100", "010", "001", "110"], "T": ["111", "010", "010", "010", "010"], "U": ["101", "101", "101", "101", "111"],
 "V": ["101", "101", "101", "101", "010"], "W": ["101", "101", "111", "111", "101"], "X": ["101", "101", "010", "101", "101"],
 "Y": ["101", "101", "010", "010", "010"], "Z": ["111", "001", "010", "100", "111"],
 "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"], "2": ["110", "001", "010", "100", "111"],
 "3": ["110", "001", "010", "001", "110"], "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "110", "001", "110"],
 "6": ["011", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"], "8": ["111", "101", "111", "101", "111"],
 "9": ["111", "101", "111", "001", "110"],
 "-": ["000", "000", "111", "000", "000"], "/": ["001", "001", "010", "100", "100"]}
ORDEN = "_" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "0123456789" + "-/"
for i, ch in enumerate(ORDEN):
    if ch == "_": continue
    gx, gy = (i % 32) * 4, 47 + (i // 32) * 6
    for j, fila in enumerate(FUENTE[ch]):
        for k, c in enumerate(fila):
            if c == "1": IMG.putpixel((gx + k, gy + j), (255, 255, 255, 255))
TABLA.append(("FUENTE", 0, 47, 128, 11, 0, 0))
IMG.save(os.path.join(AQUI, "atlas.png"))
for n, x, y, w, h, ox_, oy_ in TABLA:
    print("const vec4 SP_%s = vec4(%d.0, %d.0, %d.0, %d.0);   // off (%d, %d)" % (n, x, y, w, h, ox_, oy_))
