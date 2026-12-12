#!/usr/bin/env python3
"""rana.py — VERSIÓN C de la rana de uke.koi (ids «rana» y «rana-croa»), ronda C, 6-dic-2026.

Importa las versiones A y B (maqueta.py, maqueta_extras.py, maqueta_b.py) y solo añade la rana. Mismo método que A/B:
sprites pequeños en rejilla ASCII + paleta, sombras por regla (la máscara del sprite desplazada), nada translúcido de
verdad (tramado Bayer 4×4 fijo en pantalla). El nenúfar es el de A (aprobado) y no se toca.

Uso:   python3 rana.py [DIR]      (por defecto DIR = docs/planes/koi-ab/c del repo)
Salen: rana-c.png, rana-croa-c.png  (mismo encuadre que rana-a/b: recorte 30×26, ×8, agua de día, t = 2.0)
       rana-tira.png                (sentada · parpadeo · croa 1 · croa 2 · prepara · en el aire · onda, y dos
                                     extras opcionales: asoma los ojos · lengüetazo)
       rana.json, rana-croa.json
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer

# =====================================================================================================================
# PALETA (11 tonos + la sombra sobre la hoja). Verde LIMA con amarillo: dos pasos más claro y más cálido que la hoja
# (#4f8a4a), para que no se confunda con ella. Oro y amarillo ya existían en el estanque (koi ogon, centro del loto).
# =====================================================================================================================
P = {
    "w": "#fffbe0",   # brillo: destello del ojo, lomo mojado, luz del saco
    "h": "#e4f58a",   # verde luz (arriba-izquierda)
    "g": "#a9d94a",   # verde base
    "s": "#72b038",   # verde sombra (abajo-derecha)
    "S": "#2c5632",   # pliegue entre anca y cuerpo, párpado cerrado (más oscuro que la hoja)
    "o": "#f2c14e",   # iris dorado (= «oro» de los koi)
    "k": "#151a12",   # pupila
    "t": "#f4d35e",   # dedos amarillos (= centro del loto)
    "c": "#f6f3c4",   # saco de croar, crema
    "p": "#ee7f96",   # lengua (rosa, entre los dos rosas del loto)
    "C": "#cfd98a",   # saco, lado en sombra (tira a verde: piel fina, se trasluce la hoja)
}
SOMBRA_HOJA = hexc("#2a5230")      # sombra de la rana SOBRE la hoja: verde hoja oscurecido, color fijo

# =====================================================================================================================
# SPRITES. Todos en la misma caja de 9 de ancho; el ancla es la esquina superior izquierda de la rana SENTADA.
# La rana mira hacia ARRIBA (vista cenital: cabeza arriba, ancas abajo).
# =====================================================================================================================
SENTADA = [".wo...wo.",      # ojos saltones: sobresalen de la cabeza; destello arriba-izquierda
           ".okhggko.",      # iris dorado, pupila hacia el centro
           "..hhggs..",      # lomo: luz a la izquierda, sombra a la derecha
           ".thwggst.",      # manos amarillas asomando; brillo de mojado en mitad del lomo
           "hhgggsggs",      # rodillas hacia fuera: el cuerpo se ensancha (rana rechoncha)
           "hgSggsSgs",      # ancas plegadas, separadas del cuerpo por un pliegue oscuro
           "gs.gss.ss",
           "tt.....tt"]      # pies amarillos
PARPADEO = [".hg...hg.",     # párpados: el bulto del ojo sigue ahí, en verde
            ".SShggSS.",     # la raya del ojo cerrado
            ] + SENTADA[2:]
# croar: el saco sale por delante del morro (en la imagen, encima de la cabeza). Filas extra POR ENCIMA del ancla.
CROA_1 = ["...wcC...",     # el saco asoma por delante del morro; la cabeza se adelanta 1 px (fila verde entre los ojos)
          ".wohggwo.",
          ] + SENTADA[1:]
CROA_2 = ["...wcc...",     # saco hinchado: una burbuja crema casi tan grande como la cabeza, con su brillo
          "..wcccC..",
          "..cccCC..",
          ".wohggwo.",
          ] + SENTADA[1:]
PREPARA = [".wo...wo.",     # agachada: una fila menos de cuerpo, ancas más anchas, todo 1 px hacia atrás
           ".okhggko.",
           "thhwggsst",
           "hhgggsggs",
           "hgSgssSgs",
           "tgs...sst",
           "tt.....tt"]
AIRE = [".wo...wo.",        # estirada: brazos abiertos, patas largas en V, pies al final
        ".okhggko.",
        "..hwggs..",
        "thhgggsst",
        "..hgggs..",
        "..hgsgs..",
        ".hg.S.gs.",
        ".hg...gs.",
        "hg.....gs",
        "g.......s",
        "tt.....tt",
        "t.......t"]
LENGUA = ["...wkw...",     # extra: lengüetazo a un mosquito que pasa por delante (lengua recta de 1 px)
          "....p....",
          "....p....",
          "....p....",
          "....p....",
          ".wo.p.wo.",
          ] + SENTADA[1:]
OJOS = ["wo...wo",          # extra: solo los ojos fuera del agua (los mismos de la rana sentada)
        "ok...ko"]

# =====================================================================================================================
# REGLAS
# =====================================================================================================================
def en_hoja(dx, dy, r):
    """La misma regla del nenúfar A: disco con muesca abajo-derecha."""
    if dx * dx + dy * dy > r * r + 1: return False
    return not (dx > 0 and dy > 0 and abs(dy - dx * 0.8) < 0.5 + dx * 0.12)

def sombra_rana(L, x, y, filas, hoja=None, dx=1, dy=1):
    """Sombra corta (+1,+1): sobre la hoja es un verde oscuro FIJO; si cae al agua, el tono «fondo» tramado."""
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch == ".": continue
            jj, ii = j + dy, i + dx
            if 0 <= jj < len(filas) and 0 <= ii < len(filas[jj]) and filas[jj][ii] != ".": continue
            px, py = x + ii, y + jj
            if hoja and en_hoja(px - hoja[0], py - hoja[1], hoja[2]): L.set(px, py, mix(SOMBRA_HOJA, L.pal[1], L.noche * .4))
            elif bayer(px, py) > .5: L.set(px, py, L.pal[4])

def sombra_vuelo(L, x, y, filas, dx=3, dy=5):
    """En el aire la sombra se separa (+3,+5), tramada al 50 % en tono «fondo», como la de la libélula."""
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            if ch != "." and bayer(x + i + dx, y + j + dy) > .5: L.set(x + i + dx, y + j + dy, L.pal[4])

def nenufar_sin_sombra(L, cx, cy, r):
    """El nenúfar A, hundido un instante (pierde la sombra): se pinta y se restaura el agua de fuera del disco."""
    antes = [fila[:] for fila in L.px]
    M.nenufar(L, cx, cy, r)
    for yy in range(L.h):
        for xx in range(L.w):
            if not en_hoja(xx - cx, yy - cy, r): L.px[yy][xx] = antes[yy][xx]

ASIENTO = (-6, -4)      # esquina de la rana sentada respecto al centro del nenúfar: a la izquierda de la muesca, así
                        # las cuatro patas pisan hoja y la muesca (lo que hace reconocible al nenúfar) sigue a la vista
POSES = {"sentada": (SENTADA, 0), "parpadeo": (PARPADEO, 0), "croa1": (CROA_1, -1), "croa2": (CROA_2, -3),
         "prepara": (PREPARA, 2), "lengua": (LENGUA, -5)}      # (rejilla, desplazamiento vertical respecto al ancla)

def rana_c(L, x, y, pose="sentada", hoja=None):
    """Rana C sobre un nenúfar. (x, y) = esquina superior izquierda de la rana sentada; hoja = (cx, cy, r)."""
    filas, oy = POSES[pose]
    sombra_rana(L, x, y + oy, filas, hoja)
    X.sprite(L, x, y + oy, filas, P)

def rana_aire(L, x, y):
    sombra_vuelo(L, x, y, AIRE); X.sprite(L, x, y, AIRE, P)

PATAS = [".www.",          # lo último que se ve: las patas entrando en el agua, con su espuma
         "wg.sw",
         ".g.s.",
         "t...t"]
def chapuzon(L, cx, cy, patas=True):
    """Entrada en el agua: los dos anillos de la onda A (aprobada, mismos radios y fuerza) y, en el primer instante,
    las patas todavía fuera; el cuerpo ya sumergido se adivina tramado por delante."""
    M.onda(L, cx, cy, 9, .8); M.onda(L, cx, cy, 5, .5)
    if not patas:
        L.set(cx, cy, hexc(P["w"])); return
    sumergida = mix(hexc(P["s"]), L.pal[1], .55)
    for dx, dy in ((-1, -2), (0, -2), (1, -2), (-1, -3), (0, -3), (1, -3), (0, -4)):
        if bayer(cx + dx, cy + dy) > .5: L.set(cx + dx, cy + dy, sumergida)
    X.sprite(L, cx - 2, cy - 1, PATAS, P)

def asoma(L, cx, cy):
    """Extra: la rana flota con solo los ojos fuera. El cuerpo, bajo el agua, es la silueta SENTADA tramada al 50 %."""
    x, y = cx - 4, cy - 1
    M.onda(L, cx, cy + 1, 7, .35)
    sumergida = mix(hexc(P["s"]), L.pal[1], .55)
    for j, fila in enumerate(SENTADA):
        for i, ch in enumerate(fila):
            if ch != "." and j >= 1 and bayer(x + i, y + j) > .5: L.set(x + i, y + j, sumergida)
    X.sprite(L, x + 1, y, OJOS, P)

class Ventana(M.Lienzo):
    """Un Lienzo A que mira otra zona del mismo estanque (solo para la tira: agua clara donde vuela la rana)."""
    def __init__(self, w, h, ox, oy, momento="dia", t=0.0):
        self.ox, self.oy = ox, oy; super().__init__(w, h, momento, t)
    def agua(self, x, y): return super().agua(x + self.ox, y + self.oy)

def onda_hoja(L, cx, cy, r, fuerza=.35):
    """Anillo tenue alrededor del nenúfar (la hoja tiembla al croar o al saltar). Se pinta ANTES que la hoja."""
    M.onda(L, cx, cy, r + 3, fuerza)

# =====================================================================================================================
# SALIDAS
# =====================================================================================================================
def recorte(pose, croa_onda=False):
    """Mismo encuadre que rana-a/b en maqueta_b.py: Lienzo A de 30×26, día, t = 2.0, nenúfar en (15, 13) r = 8, ×8."""
    L = M.Lienzo(30, 26, "dia", t=2.0)
    if croa_onda: onda_hoja(L, 15, 13, 8)
    M.nenufar(L, 15, 13, 8)
    rana_c(L, 15 + ASIENTO[0], 13 + ASIENTO[1], pose, hoja=(15, 13, 8))
    im = B._arte(L); return im.resize((im.width * 8, im.height * 8), Image.NEAREST)

TIRA = ["sentada", "parpadeo", "croa 1", "croa 2", "prepara el salto", "en el aire", "onda",
        "(extra) asoma los ojos", "(extra) lengua"]
def tira(esc=8, w=26, h=42):
    hx, hy, r = 13, 30, 8                       # nenúfar abajo; el salto va hacia arriba
    rx, ry = hx + ASIENTO[0], hy + ASIENTO[1]   # misma colocación que en el recorte
    alto_txt = 14
    im = Image.new("RGB", (len(TIRA) * w * esc + (len(TIRA) - 1) * esc, h * esc + alto_txt), (16, 18, 28))
    d = ImageDraw.Draw(im)
    for i, tit in enumerate(TIRA):
        L = Ventana(w, h, 158, -2, "dia", t=2.0)  # el mismo agua en todas: solo cambia la rana
        if tit == "croa 2": onda_hoja(L, hx, hy, r)
        if tit == "en el aire":
            onda_hoja(L, hx, hy + 1, r, .6); nenufar_sin_sombra(L, hx, hy + 1, r)      # la hoja recibe la patada
            rana_aire(L, rx, 6)
        elif tit == "onda":
            M.nenufar(L, hx, hy, r); chapuzon(L, rx + 4, 10)
        elif tit == "(extra) asoma los ojos":
            M.nenufar(L, hx, hy, r); asoma(L, rx + 4, 12)
        else:
            M.nenufar(L, hx, hy, r)
            pose = {"sentada": "sentada", "parpadeo": "parpadeo", "croa 1": "croa1", "croa 2": "croa2",
                    "prepara el salto": "prepara", "(extra) lengua": "lengua"}[tit]
            rana_c(L, rx, ry, pose, hoja=(hx, hy, r))
        a = B._arte(L)
        im.paste(a.resize((w * esc, h * esc), Image.NEAREST), (i * (w + 1) * esc, alto_txt))
        d.text((i * (w + 1) * esc + 4, 1), "%d  %s" % (i + 1, tit), fill=(200, 205, 220))
    return im

FICHAS = [
 {"id": "rana", "titulo": "Rana", "c": "rana-c.png", "c2": None, "tira": "rana-tira.png",
  "cambio": "Rana rechoncha vista desde arriba: ojos dorados saltones con su brillo, lomo verde lima con luz a un lado "
            "y sombra al otro, ancas plegadas y cuatro patitas amarillas. Se sienta junto a la muesca del nenúfar y "
            "le hace sombra a la hoja.",
  "porque": "A era un bloque verde sobre verde y B se leía como una carita (dos ojos y un hocico), no como un animal entero. C tiene silueta de rana (ojos que "
            "sobresalen, cuerpo que se ensancha en las ancas, pies), cinco verdes en vez de dos, y el dorado de los "
            "ojos y el amarillo de los dedos la despegan de la hoja a cualquier tamaño. Y tiene vida: parpadea, se "
            "agacha, salta estirada con su sombra y deja las patas asomando en el chapuzón.",
  "riesgo": "Mide 9×8 (antes 6×5): cabe en los nenúfares de radio 7 u 8, no en el pequeño. Los dedos amarillos son "
            "una licencia de rana de árbol; si se quieren discretos, pasan a crema. Los dos extras de la tira (asomar "
            "los ojos y el lengüetazo) son opcionales.",
  "animacion": "Quieta casi siempre; parpadea un fotograma cada 3–6 s. Al cabo de 1–3 min (o al tocar su nenúfar) se "
               "agacha, salta estirada unos 18 px en 4 fotogramas con la sombra separada, y entra al agua: patas "
               "fuera un instante y dos anillos que crecen. La hoja se hunde 1 px con la patada y suelta su anillo.",
  "shader": "Rejillas pequeñas (la mayor, 9×12) con 11 colores, elegidas por un número de estado. La sombra es la "
            "misma rejilla desplazada: (+1,+1) en un verde oscuro fijo sobre la hoja y (+3,+5) tramada en el aire. "
            "Los anillos son la onda que ya existe."},
 {"id": "rana-croa", "titulo": "Rana croando", "c": "rana-croa-c.png", "c2": None, "tira": "rana-tira.png",
  "cambio": "Al croar adelanta la cabeza y le sale por delante un saco crema casi tan grande como ella, con su "
            "brillo, en dos pasos (pequeño y grande); el nenúfar tiembla y suelta un anillo tenue en el agua.",
  "porque": "En A el cuerpo crecía 1 px y no se notaba; en B los dos saquitos blancos parecían bigotes. Una burbuja "
            "grande cambia la silueta y se ve hasta de lejos, y el anillo en el agua hace «visible» el sonido.",
  "riesgo": "En imagen fija la burbuja puede parecer un huevo sobre la cabeza; en movimiento (se hincha y deshincha "
            "dos veces) se entiende. El anillo es el mismo de los toques: si confunde, se quita.",
  "animacion": "Cada 6–10 s: saco pequeño, grande, pequeño, grande y fuera («cro-ac, cro-ac»), a unos 8 fotogramas "
               "por segundo. Con cada hinchada grande sale un anillo tramado alrededor de la hoja.",
  "shader": "Son tres filas extra encima de la rejilla de la rana sentada y una fila de cabeza que cambia. El anillo "
            "es la onda existente con el radio de la hoja + 3, pintada por debajo de la hoja."},
]

if __name__ == "__main__":
    aqui = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(aqui, "..", "..", "..", "..", "..", "..", "docs", "planes", "koi-ab", "c"))
    os.makedirs(out, exist_ok=True)
    recorte("sentada").save(os.path.join(out, "rana-c.png"))
    recorte("croa2", croa_onda=True).save(os.path.join(out, "rana-croa-c.png"))
    tira().save(os.path.join(out, "rana-tira.png"))
    for f in FICHAS:
        with open(os.path.join(out, f["id"] + ".json"), "w") as fh: json.dump(f, fh, ensure_ascii=False, indent=1); fh.write("\n")
    print("escrito en", out)
