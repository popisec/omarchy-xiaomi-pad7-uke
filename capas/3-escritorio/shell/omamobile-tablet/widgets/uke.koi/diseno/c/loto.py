#!/usr/bin/env python3
"""loto.py — VERSIÓN C de la flor de loto de uke.koi (ronda C, 6-dic-2026).

Importa las versiones A y B (maqueta.py, maqueta_extras.py, maqueta_b.py) y define SOLO la flor: el nenúfar es el A
aprobado y no se toca. Misma filosofía: sprites pequeños (rejilla ASCII 9×9 + paleta), sombras como mezcla con un color
fijo o tramado Bayer 4×4 fijo en pantalla; nada depende del tiempo salvo el fotograma elegido.

Uso (desde esta carpeta):  python3 loto.py [DIR_SALIDA]
  → DIR/loto-c.png (mismo encuadre que loto-a/b.png), DIR/loto-tira.png (estados y animación), DIR/loto.json
  DIR por defecto: docs/planes/koi-ab/c/ del repo.
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw, ImageFont
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer

NEGRO = (0, 0, 0)

# =====================================================================================================================
# PALETA. Cuatro rosas y el amarillo ya existían (A y B); se añaden dos extremos para dar volumen de verdad:
# un casi-blanco cálido (la cara del pétalo que mira a la luz) y un magenta (el fondo de los pétalos en sombra), más un
# amarillo claro y un ocre para que el corazón tenga luz y sombra, y un verde tierno para el cáliz del capullo.
# =====================================================================================================================
P_LOTO_C = {
    "w": "#fff6f4",   # nuevo: brillo (pétalos interiores, cara a la luz)
    "l": "#fbe6ec",   # B
    "L": "#f2c4d0",   # A (LOTO)
    "p": "#e58fa8",   # A (LOTO_OSC)
    "P": "#d4708f",   # B
    "m": "#a84a78",   # nuevo: magenta de sombra (puntas y pétalos traseros del lado oscuro)
    "Y": "#fff2a8",   # nuevo: luz del corazón
    "y": "#f4d35e",   # A (LOTO_CENTRO)
    "o": "#dc9a2e",   # nuevo: ocre, lado en sombra del corazón
    "g": "#8ccf6a",   # nuevo: verde tierno del cáliz
    "G": "#35643a",   # A (HOJA_OSC)
}
BRASA = hexc("#f4d35e")

# =====================================================================================================================
# FOTOGRAMAS (todos 9×9, centro en la casilla [4][4]). Vista cenital, luz arriba-izquierda.
# La flor abierta tiene TRES CAPAS que se distinguen por el tono, no por contornos:
#   1) seis pétalos traseros oscuros que solo asoman una punta en las muescas (P/m),
#   2) la estrella de seis pétalos rosas (claros arriba-izquierda, oscuros abajo-derecha, punta más subida de color),
#   3) la estrella interior casi blanca, girada 30°, y en medio el corazón amarillo (luz · amarillo · ocre).
# =====================================================================================================================
_ = "........."
ABIERTA = ["....p....",
           "..PlLpP..",
           "pl.wLw.LP",
           ".lLwywLp.",
           ".PwyYolm.",
           ".LpwolpP.",
           "Pp.lpl.Pm",
           "..PpPPm..",
           "....m...."]
# casi abierta: la estrella rosa ya está fuera; la corona blanca aún hace copa y solo deja ver 1 px de amarillo
ABRE2 = ["....p....",
         "..PlLpP..",
         "pl.wLw.LP",
         ".lLwlLLp.",
         ".PwlyLlm.",
         ".LpLLlpP.",
         "Pp.lpl.Pm",
         "..PpPPm..",
         "....m...."]
# abriéndose: estrella rosa pequeña (7×7) con el corazón todavía hecho una bola clara
ABRE1 = [_,
         "....p....",
         ".p.LLp.P.",
         "..LwlLp..",
         "...lLp...",
         "..pLpPP..",
         ".P.pPP.m.",
         "....m....",
         _]
# capullo: almendra inclinada (cabecea en su tallo) con el cáliz verde en la base
CAPULLO = [_, _,
           "......p..",
           "....wL...",
           "...lLp...",
           "..gpP....",
           "..Gg.....",
           _, _]
# cerrada (noche / mediodía de calor): los pétalos laterales se pliegan y queda un bulbo apuntado, sin amarillo a la
# vista; conserva las puntas de arriba y de abajo de la estrella, así abrir y cerrar es el mismo gesto
CERRADA = [_,
           "....p....",
           "...lLp...",
           "..lwLpP..",
           "..LLLPP..",
           "..LpPPm..",
           "...PPm...",
           "....m....",
           _]
FOTOGRAMAS = {"capullo": CAPULLO, "abre1": ABRE1, "abre2": ABRE2, "abierta": ABIERTA, "cerrada": CERRADA}

# Destello de rocío sobre la flor abierta (cada ~8 s): 1 px blanco → crucecita de 3×3 → 1 px, en el pétalo que mira a
# la luz. Casillas (col, fila) del fotograma que pasan a blanco en cada paso.
DESTELLO = [(), ((1, 2),), ((1, 2), (1, 1), (0, 2), (2, 2), (1, 3)), ((1, 2),)]
BLANCO_ROCIO = hexc("#ffffff")

def _tono(L, c):
    """De noche la flor tira al azul del agua (la misma regla que A)."""
    return mix(c, L.pal[1], L.noche * .3)

def _celdas(filas):
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch != ".": yield i, j, ch

def _lleno(filas, i, j):
    return 0 <= j < len(filas) and 0 <= i < len(filas[j]) and filas[j][i] != "."

def sombra_contacto(L, x0, y0, filas, k=.42, solo_hoja=False):
    """Sombra corta (+1,+1) que OSCURECE lo que haya debajo con un factor fijo. Sobre el nenúfar solo cae en la hoja
    (no en el agua que asoma por la muesca: saldría una casilla casi negra)."""
    for i, j, ch in _celdas(filas):
        if not _lleno(filas, i + 1, j + 1):
            c = L.get(x0 + i + 1, y0 + j + 1)
            if solo_hoja and c in L.pal: continue
            L.set(x0 + i + 1, y0 + j + 1, mix(c, NEGRO, k))

def sombra_fondo(L, x0, y0, filas, dx=2, dy=3):
    """Sombra en el fondo del estanque, tramada (la misma regla que el nenúfar y los peces): es lo que la hace flotar."""
    for i, j, ch in _celdas(filas):
        if bayer(x0 + i + dx, y0 + j + dy) > .5 and L.get(x0 + i + dx, y0 + j + dy) in L.pal:
            L.set(x0 + i + dx, y0 + j + dy, L.pal[4])

def reflejo(L, x0, y0, filas, brasa=False):
    """Reflejo en el agua: la casilla de agua que queda justo DEBAJO de cada casilla de flor toma un rosa hundido en el
    tono profundo del agua (color fijo). Es una regla de vecindad, no una textura: el shader mira la casilla de arriba."""
    col = mix(_tono(L, hexc(P_LOTO_C["P"])), BRASA, .45) if brasa else _tono(L, hexc(P_LOTO_C["P"]))
    for i, j, ch in _celdas(filas):
        if not _lleno(filas, i, j + 1): L.set(x0 + i, y0 + j + 1, mix(L.pal[0], col, .40))

def dibuja(L, x0, y0, filas):
    for i, j, ch in _celdas(filas):
        L.set(x0 + i, y0 + j, _tono(L, hexc(P_LOTO_C[ch])))

def loto_c(L, cx, cy, estado="abierta", sobre="hoja", destello=0, brasa=0):
    """Flor de loto C centrada en (cx, cy). sobre='hoja' (encima del nenúfar) o 'agua' (sola, como recuerdo).
    destello: paso 0–3 del destello de rocío. brasa: 0 nada, 1 tenue, 2 viva (solo el recuerdo cerrado, de noche)."""
    filas = FOTOGRAMAS[estado]; x0, y0 = cx - 4, cy - 4
    if sobre == "agua":
        sombra_fondo(L, x0, y0, filas)
        sombra_contacto(L, x0, y0, filas, .42)
        reflejo(L, x0, y0, filas, brasa > 0)
    else:
        sombra_contacto(L, x0, y0, filas, .38, solo_hoja=True)
    dibuja(L, x0, y0, filas)
    if estado == "abierta":
        for n, (i, j) in enumerate(DESTELLO[destello % len(DESTELLO)]):
            # el centro del destello es blanco puro; los cuatro brazos aclaran lo que haya debajo (pétalo, hoja o agua)
            L.set(x0 + i, y0 + j, BLANCO_ROCIO if n == 0 else mix(L.get(x0 + i, y0 + j), BLANCO_ROCIO, .6))
    if brasa and estado == "cerrada":
        # recuerdo de noche: una brasa en el corazón del bulbo que late despacio; calienta los pétalos vecinos
        L.set(cx, cy, hexc(P_LOTO_C["Y"]) if brasa > 1 else BRASA)
        for (dx, dy) in ((-1, 0), (0, -1), (1, 0), (0, 1)):
            L.set(cx + dx, cy + dy, mix(L.get(cx + dx, cy + dy), BRASA, .45 if brasa > 1 else .22))

DX_HOJA, DY_HOJA = -1, -2
def nenufar_c(L, cx, cy, r=8, estado="abierta", destello=0):
    """Nenúfar A (aprobado, sin tocar) con el loto C. A y B ponían la flor en (cx−2, cy−2); C mide 9 px de punta a
    punta y va en (cx−1, cy−2): así no toca el borde izquierdo de la hoja ni pisa la muesca."""
    M.nenufar(L, cx, cy, r, flor=False)
    loto_c(L, cx + DX_HOJA, cy + DY_HOJA, estado, "hoja", destello)

# =====================================================================================================================
# SALIDAS
# =====================================================================================================================
ESC = 8
def _escala(im, e=ESC): return im.resize((im.width * e, im.height * e), Image.NEAREST)

def par_c():
    """Mismo encuadre, tamaño y fondo que loto-a.png / loto-b.png (ver ELEMENTOS «loto» y par() en maqueta_b.py)."""
    L = M.Lienzo(30, 26, "dia", t=2.0)
    nenufar_c(L, 15, 13, 8)
    return _escala(B._arte(L))

def _vineta(momento, fn, calor=False, w=30, h=26, t=2.0):
    L = M.Lienzo(w, h, momento, t=t)
    if calor: X.tintar(L, "#5aa37a", .26)
    fn(L); return _escala(B._arte(L))

def _fuente(tam):
    for ruta in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"):
        if os.path.exists(ruta): return ImageFont.truetype(ruta, tam)
    return ImageFont.load_default()

def conjunto():
    """La escena B completa (lo aprobado) con el loto C en el nenúfar grande y un loto de recuerdo solo en el agua.
    No se edita maqueta_b: se sustituyen dos funciones solo dentro de este proceso."""
    nen0, cam0 = B.nenufar_b, B.camino_b
    def camino_y_recuerdo(L, n, *a):
        loto_c(L, 104, 15, "abierta", "agua"); cam0(L, n, *a)
    B.nenufar_b = lambda L, cx, cy, r=7, flor=False: (M.nenufar(L, cx, cy, r, flor=False), flor and loto_c(L, cx + DX_HOJA, cy + DY_HOJA))
    B.camino_b = camino_y_recuerdo
    try: return B.escena("b")
    finally: B.nenufar_b, B.camino_b = nen0, cam0

def tira():
    hoja = lambda est, **k: (lambda L: nenufar_c(L, 15, 13, 8, est, **k))
    def agua(est, onda=None, **k):
        def f(L):
            if onda: M.onda(L, 15, 13, onda, .7)
            loto_c(L, 15, 13, est, "agua", **k)
        return f
    filas = [
        ("SOBRE EL NENÚFAR — estados", [
            ("capullo", "dia", hoja("capullo"), False), ("abriéndose 1", "dia", hoja("abre1"), False),
            ("abriéndose 2", "dia", hoja("abre2"), False), ("abierta", "dia", hoja("abierta"), False),
            ("cerrada · mediodía de calor", "dia", hoja("cerrada"), True), ("cerrada · noche", "noche", hoja("cerrada"), False)]),
        ("SOLA EN EL AGUA — el recuerdo de un koi (sombra en el fondo + reflejo rosa)", [
            ("brota: onda y capullo", "dia", agua("capullo", onda=6), False), ("abriéndose 1", "dia", agua("abre1"), False),
            ("abriéndose 2", "dia", agua("abre2"), False), ("abierta", "dia", agua("abierta"), False),
            ("abierta · tarde", "tarde", agua("abierta"), False), ("cerrada · noche", "noche", agua("cerrada"), False)]),
        ("ANIMACIÓN — destello de rocío (cada ~8 s) y brasa del recuerdo (de noche, late cada ~4 s)", [
            ("destello 1", "dia", hoja("abierta", destello=1), False), ("destello 2", "dia", hoja("abierta", destello=2), False),
            ("destello 3", "dia", hoja("abierta", destello=3), False), ("destello en el agua", "tarde", agua("abierta", destello=2), False),
            ("brasa tenue", "noche", agua("cerrada", brasa=1), False), ("brasa viva", "noche", agua("cerrada", brasa=2), False)]),
    ]
    pw, ph, rot, sep = 30 * ESC, 26 * ESC, 34, 4
    ancho = 6 * pw + 5 * sep; esc = conjunto()
    alto = len(filas) * (ph + rot) + rot + esc.height
    im = Image.new("RGB", (ancho, alto), (16, 18, 28)); d = ImageDraw.Draw(im)
    f1, f2 = _fuente(13), _fuente(11)
    for r, (titulo, vs) in enumerate(filas):
        y = r * (ph + rot)
        d.text((4, y + 3), titulo, fill=(240, 200, 215), font=f1)
        for i, (rotulo, momento, fn, calor) in enumerate(vs):
            x = i * (pw + sep)
            d.text((x + 4, y + 19), rotulo, fill=(200, 205, 220), font=f2)
            im.paste(_vineta(momento, fn, calor), (x, y + rot))
    y = len(filas) * (ph + rot)
    d.text((4, y + 3), "EN EL ESTANQUE — escena B aprobada con el loto C (en el nenúfar grande y uno de recuerdo, solo, arriba en el centro)",
           fill=(240, 200, 215), font=f1)
    im.paste(esc, ((ancho - esc.width) // 2, y + rot))
    return im

FICHA = {
    "id": "loto",
    "titulo": "Loto",
    "c": "loto-c.png",
    "c2": None,
    "tira": "loto-tira.png",
    "cambio": "Flor de 9 px en tres capas: seis pétalos rosas en estrella con la punta más subida de color, otros seis "
              "más oscuros que asoman por detrás, una corona interior casi blanca y un corazón amarillo con su luz y su "
              "sombra. Tiene capullo, dos pasos de apertura, flor abierta y bulbo cerrado.",
    "porque": "A era una cruz y B una mancha rosa redonda de tonos casi iguales: en ninguna se podían contar los "
              "pétalos. En C se ven las puntas una a una, hay seis rosas del casi blanco al magenta (A tenía dos y B "
              "cuatro), el amarillo ocupa 5 píxeles en vez de 1 y la flor da sombra sobre la hoja. Sola en el agua lleva "
              "su sombra en el fondo y un reflejo rosa pegado debajo.",
    "riesgo": "Mide 9 px de punta a punta (B medía 7) y tapa más hoja; por eso va 1 px más hacia el centro que en A y "
              "B. El capullo está dibujado algo inclinado, no justo desde arriba, para que se reconozca. La brasa que "
              "late de noche en el loto de recuerdo es un añadido mío: se puede quitar sin tocar nada más.",
    "animacion": "Se abre al amanecer en cuatro dibujos (capullo, estrella pequeña, casi abierta, abierta), uno cada "
                 "1–2 s, y se cierra al revés hasta el bulbo al anochecer o a mediodía si hace calor. Abierta, se mece "
                 "con la hoja y cada ~8 s le cruza un destello de rocío de 3 fotogramas; el loto de recuerdo, cerrado "
                 "de noche, late con una brasa de dos tonos cada ~4 s.",
    "shader": "Cinco sprites de 9×9 con una paleta de 11 colores (las rejillas están en loto.py); de noche, la misma "
              "mezcla fija hacia el azul del agua que ya usa A. La sombra es la silueta corrida (+1,+1) que oscurece la "
              "hoja con un factor fijo; en el agua, la sombra del fondo usa el tramado Bayer de siempre y el reflejo "
              "es una regla de vecindad (¿la casilla de arriba es flor?).",
}

def generar(out):
    os.makedirs(out, exist_ok=True)
    par_c().save(os.path.join(out, "loto-c.png"))
    tira().save(os.path.join(out, "loto-tira.png"))
    with open(os.path.join(out, "loto.json"), "w", encoding="utf-8") as fh:
        json.dump(FICHA, fh, ensure_ascii=False, indent=1); fh.write("\n")

if __name__ == "__main__":
    aqui = os.path.dirname(os.path.abspath(__file__))
    por_defecto = os.path.normpath(os.path.join(aqui, "..", "..", "..", "..", "..", "..", "docs", "planes", "koi-ab", "c"))
    generar(sys.argv[1] if len(sys.argv) > 1 else por_defecto)
