#!/usr/bin/env python3
"""fugaz.py — VERSIÓN C de la estrella fugaz de uke.koi (ronda C, 6-dic-2026).

Qué es: el REFLEJO de una estrella fugaz que cruza la superficie del estanque en las noches del 10 al 14 de agosto.
Dura 1 s a 12 fps (12 fotogramas, K = 0…11):
  K 0–7    vuelo: la cabeza (una estrellita de cuatro puntas que late: abierta 5×5 / recogida 3×3) avanza 3 px por
           fotograma sobre una pista en escalera 1:3 (24 px de largo, 8 de caída);
  K 8–10   destello final: la estrella se abre de golpe (9×9), se recoge y suelta un abanico de chispas hacia delante;
  K 8–11   lo que queda de estela se apaga y las chispas doradas se enfrían hasta fundirse con el agua.
Tamaño: 27 px de punta a punta en vuelo; 29 con el destello; las últimas ascuas llegan a 31.

Todo es una regla por píxel (portable al shader), función solo de (píxel, K) y del reloj lento del agua:
  · PISTA     i = 0…24 → (x0 + i, y0 + (i + 2) // 3). La cabeza va en h = 3·(K + 1) y siempre cierra un peldaño;
              d = h − i es «cuántos px hace que pasó la cabeza por ahí» y r = d // 3 el peldaño contado desde ella.
  · ESTELA    el tono sale del peldaño (rampa blanco→azul de la versión B, 2 peldaños por tono). Los 3 primeros son
              línea limpia. Desde el cuarto se nota que es un REFLEJO: cada peldaño queda en un guion de 2 px con
              1 px de agua entre medias, la onda corre algunos guiones una fila (cambian con el reloj lento del agua,
              4 pasos/s) y cada guion se apaga cuando d supera su «aguante», un número FIJO de cada guion: se deshace
              a trozos, nunca hierve.
  · CHISPAS   algunos huecos de la estela rota sueltan una mota dorada que se aparta 1–3 filas y se enfría en 4 tonos
              (crema → oro → oro apagado → casi agua). Posiciones fijas en el estanque: no bailan.
  · LUZ       el agua junto a la cabeza y al destello sube un tono (borde tramado Bayer fijo), la estrella lleva
              cuatro píxeles de resplandor en las diagonales y las crestas de onda cercanas se encienden con el color
              «destello» del agua cuando pasa: la estrella ILUMINA el estanque.
Paleta: blanco + la rampa fría de fugaz_b (#e8eef7 #c4d2e6 #9fb3d0 #7d96b8) + dos oros que ya existen (#fff6c8 de la
purpurina del fantasma, #f6e58d de la luciérnaga) + el «destello» del agua de noche. Ningún color nuevo.

Uso (desde esta carpeta):  python3 fugaz.py   → docs/planes/koi-ab/c/fugaz-c.png, fugaz-tira.png y fugaz.json
"""
import math, os, sys, json
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer
from maqueta_b import hsh

SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "..", "..", "..", "docs", "planes", "koi-ab", "c"))

# ---- paleta: la rampa fría es la de B (fugaz_b); los oros son los de la purpurina del fantasma y la luciérnaga ----
BLANCO = hexc("#ffffff")
FRIO = [hexc(c) for c in ("#e8eef7", "#c4d2e6", "#9fb3d0", "#7d96b8")]
CREMA, ORO = hexc("#fff6c8"), hexc("#f6e58d")

FPS, NK = 12, 12              # 12 fotogramas a 12 fps = 1 s
N, PASO = 24, 3               # largo de la pista (px) y avance de la cabeza por fotograma
K_FIN = N // PASO - 1         # último fotograma de vuelo (7); el destello empieza en K_FIN + 1
ROTO = 3                      # a partir de este peldaño (contando desde la cabeza) la onda parte la estela
PRINCIPAL = 7                 # fotograma más representativo (la imagen fugaz-c.png)

def pista(x0, y0, i): return x0 + i, y0 + (i + 2) // 3

def cabeza(K):
    """Píxel de pista donde va la cabeza en el fotograma K. Tras el final sigue una cabeza «virtual» (y más deprisa):
    así la estela que queda se apaga de atrás adelante con la misma regla."""
    return PASO * (K + 1) if K <= K_FIN else N + 2 * PASO * (K - K_FIN)

def aguante(fila):
    """Cuántos px de distancia a la cabeza aguanta encendido cada guion de la estela (fijo por guion: 16…25)."""
    return 16 + int(hsh(fila, 3, 41) * 10)

TONOS = [FRIO[0], FRIO[0], FRIO[1], FRIO[1], FRIO[2], FRIO[2], FRIO[3], FRIO[3]]   # tono de cada peldaño de la estela

def tono_chispa(L, q):
    return CREMA if q < .2 else ORO if q < .5 else mix(ORO, L.pal[1], .45) if q < .8 else mix(ORO, L.pal[1], .7)

def luz_agua(L, cx, cy, r, achatado=.8):
    """El agua sube un tono cerca de la luz (solo píxeles de agua; borde tramado fijo)."""
    sube = {L.pal[0]: L.pal[1], L.pal[1]: L.pal[2]}
    R = int(r) + 2
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            x, y = cx + dx, cy + dy
            if math.hypot(dx, dy / achatado) + (bayer(x, y) - .5) * 1.6 < r:
                c = L.get(x, y)
                if c in sube: L.set(x, y, sube[c])

# cabeza: estrella de cuatro puntas que late (abierta en los fotogramas impares, recogida en los pares)
CABEZA = [
    [".a.",
     "aWa",
     ".a."],
    ["..b..",
     ".~W~.",
     "aWWWa",
     ".~W~.",
     "..b.."],
]
# destello final: la estrella se abre de golpe y se recoge (W blanco, a/b/c rampa fría, o crema)
DESTELLO = [
    ["....c....",
     "....b....",
     "..c.a.c..",
     "...~W~...",
     "cbaWWWabc",
     "...~W~...",
     "..c.a.c..",
     "....b....",
     "....c...."],
    ["..b..",
     "..a..",
     "baoab",
     "..a..",
     "..b.."],
    [".c.",
     "cac",
     ".c."],
    ["c"],
]
P_DEST = {"W": BLANCO, "a": FRIO[0], "b": FRIO[1], "c": FRIO[2], "d": FRIO[3], "o": CREMA}

def sprite_c(L, cx, cy, filas, pal):
    """Sprite centrado. «~» es resplandor: el color «destello» del agua, y solo se pinta sobre agua."""
    h, w = len(filas), len(filas[0])
    for j, fila in enumerate(filas):
        for i, ch in enumerate(fila):
            x, y = cx - w // 2 + i, cy - h // 2 + j
            if ch == "~":
                if L.get(x, y) in L.pal: L.set(x, y, L.pal[3])
            elif ch != ".": L.set(x, y, pal[ch])

# chispas de la estela: (píxel de la pista —siempre un hueco entre guiones—, lado: +1 abajo / −1 arriba, vida)
SUELTA = [(1, 1, 5), (4, -1, 5), (7, 1, 4), (10, -1, 5), (13, 1, 5), (19, -1, 3)]
# crestas de onda que la estrella enciende al pasar: (índice de pista, filas respecto a la pista, largo)
CRESTAS = [(2, 3, 3), (6, -3, 2), (10, 2, 2), (13, -3, 3), (17, 3, 3), (20, -3, 2), (23, 2, 2)]
# chispas del destello final: salen en abanico HACIA DELANTE (la estrella llevaba ese rumbo) y frenan.
# Por fotograma tras el estallido (1, 2, 3): lista de (dx, dy, tono 0 crema … 3 casi agua) respecto al centro.
ABANICO = [
    [(4, 1, 0), (3, -3, 1), (2, 3, 0), (4, -1, 1), (-2, 3, 1)],
    [(5, 2, 1), (4, -4, 2), (3, 4, 1), (-2, 4, 2)],
    [(6, 2, 2), (3, 5, 3)],
]

def fugaz_c(L, x0, y0, K, paso_agua=None):
    """Dibuja el fotograma K (0…11) de la estrella fugaz C; (x0, y0) es donde nace la pista."""
    vuela = K <= K_FIN
    e = K - K_FIN - 1                        # fotogramas desde el destello (0 = estallido)
    h = cabeza(K)
    if paso_agua is None: paso_agua = int(math.floor(L.t * 4))   # reloj lento del agua (4 pasos/s): mueve el reflejo
    xf, yf = pista(x0, y0, N)
    hx, hy = pista(x0, y0, min(h, N))

    # 1) LUZ en el agua (debajo de todo): halo de la cabeza, del tramo vivo de la estela y del destello,
    #    y las crestas de onda cercanas, que se encienden al pasar la estrella y se apagan detrás
    if vuela:
        luz_agua(L, hx, hy, 3.4)
        for i in range(max(0, h - 6), h):
            x, y = pista(x0, y0, i); luz_agua(L, x, y, 1.7)
    elif e == 0: luz_agua(L, xf, yf, 5.6)
    elif e == 1: luz_agua(L, xf, yf, 3.2)
    for (ic, dy, largo) in CRESTAS:
        d = h - ic
        if 3 <= d <= 12 and (vuela or e == 0):
            x, y = pista(x0, y0, ic)
            for k in range(largo): L.set(x - k, y + dy, L.pal[3])

    # 2) ESTELA: por peldaños (r = d // 3; la cabeza siempre cierra un peldaño). Los tres primeros son línea limpia;
    #    desde el cuarto, guion de 2 px + 1 px de agua, corrido una fila si la onda pasa por él, y apagado si d > aguante
    for i in range(0, min(h, N) + 1):
        d = h - i; r = d // 3; fila = (i + 2) // 3
        if d < 1 or (not vuela and i >= N - 1): continue
        x, y = pista(x0, y0, i)
        if r >= ROTO:
            if d % 3 == 2 or d > aguante(fila): continue
            onda = math.sin(fila * 2.4 + paso_agua * 1.9)
            if onda > .5: y += 1
            elif onda < -.8: y -= 1
        L.set(x, y, TONOS[min(r, len(TONOS) - 1)])

    # 3) CHISPAS de la estela: nacen en el hueco del primer peldaño roto y se quedan atrás, apartándose y enfriándose
    for (i, lado, vida) in SUELTA:
        nace = next(k for k in range(NK + 8) if cabeza(k) - i >= 3 * ROTO + 2)
        edad = K - nace
        if edad < 0 or edad >= vida: continue
        x, y = pista(x0, y0, i)
        L.set(x - edad // 2, y + lado * (1 + edad // 2), tono_chispa(L, edad / vida))

    # 4) CABEZA (vuelo) o DESTELLO (final) + el abanico de chispas que suelta el destello
    if vuela:
        sprite_c(L, hx, hy, CABEZA[K % 2], P_DEST)
    else:
        if e < len(DESTELLO): sprite_c(L, xf, yf, DESTELLO[e], P_DEST)
        if 1 <= e <= len(ABANICO):
            for (dx, dy, tono) in ABANICO[e - 1]: L.set(xf + dx, yf + dy, tono_chispa(L, (.1, .3, .6, .9)[tono]))

# ---- imágenes --------------------------------------------------------------------------------------------------
DIMS, ESC, ORIGEN = (40, 20), 8, (5, 3)

def fotograma(K, reloj=True):
    """Mismo recorte y mismo fondo que el par A/B (40×20, noche, agua de A en t=2.0). El fondo se deja quieto para
    comparar; con reloj=True el reflejo sí sigue el reloj lento del agua (4 pasos/s) durante el segundo que dura."""
    L = M.Lienzo(DIMS[0], DIMS[1], "noche", t=2.0)
    fugaz_c(L, ORIGEN[0], ORIGEN[1], K, int(math.floor((2.0 + K / FPS) * 4)) if reloj else None)
    return B._arte(L)

def principal():
    im = fotograma(PRINCIPAL)
    return im.resize((im.width * ESC, im.height * ESC), Image.NEAREST)

def tira(esc=6, cols=6):
    filas = (NK + cols - 1) // cols; w, h = DIMS; alto_tit = 14
    im = Image.new("RGB", (cols * (w * esc + esc) - esc, filas * (h * esc + alto_tit + esc) - esc), (16, 18, 28))
    d = ImageDraw.Draw(im)
    for K in range(NK):
        f = fotograma(K).resize((w * esc, h * esc), Image.NEAREST)
        x, y = (K % cols) * (w * esc + esc), (K // cols) * (h * esc + alto_tit + esc)
        fase = "vuelo" if K <= K_FIN else "destello" if K <= K_FIN + 3 else "ascuas"
        d.text((x + 3, y + 1), "%d   %.2f s   %s" % (K + 1, K / FPS, fase), fill=(200, 205, 220))
        im.paste(f, (x, y + alto_tit))
    return im

TEXTO = {
    "id": "fugaz",
    "titulo": "Estrella fugaz",
    "c": "fugaz-c.png",
    "c2": None,
    "tira": "fugaz-tira.png",
    "cambio": "La cabeza es una estrellita blanca de cuatro puntas con resplandor; detrás deja una estela que empieza "
              "limpia y se va partiendo en guiones, como cualquier reflejo en agua que se mueve, hasta deshacerse en "
              "chispas doradas. Al llegar al final estalla en un destello y se apaga. Mide unos 27 px.",
    "porque": "A eran cuatro puntos sueltos y B una rayita gris: ninguna decía «estrella». C se reconoce al instante "
              "por la cabeza en forma de estrella, cuenta una pequeña historia (cruza, estalla, quedan ascuas), mezcla "
              "blanco frío con oro cálido y además da luz: el agua de alrededor se aclara y las ondas cercanas brillan "
              "a su paso.",
    "riesgo": "Es más vistosa: quien prefiera una estrella fugaz casi subliminal puede verla recargada. Las chispas "
              "doradas recuerdan a la purpurina del pez fantasma. Y como dura un segundo, parte del detalle se "
              "percibirá como brillo más que como dibujo.",
    "animacion": "Un segundo a 12 fotogramas: en ocho cruza 24 px en diagonal suave (la cabeza alterna estrella abierta "
                 "y recogida, como un parpadeo), después un destello grande que se encoge en tres fotogramas soltando "
                 "un abanico de chispas hacia delante, y las últimas ascuas se apagan. La estela rota tiembla al ritmo "
                 "lento del agua, no más deprisa.",
    "shader": "Todo sale de la distancia de cada píxel a la cabeza a lo largo de una línea en escalera: el tono, dónde "
              "se parte y cuándo se apaga (un número fijo por tramo, sin azar en el tiempo). La cabeza y el destello "
              "son seis sprites pequeños (el mayor, 9×9), las chispas dos tablas cortas de posiciones, y el resplandor "
              "solo sube un tono el agua que ya hay.",
}

if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    principal().save(os.path.join(SALIDA, "fugaz-c.png"))
    tira().save(os.path.join(SALIDA, "fugaz-tira.png"))
    with open(os.path.join(SALIDA, "fugaz.json"), "w", encoding="utf-8") as fh:
        json.dump(TEXTO, fh, ensure_ascii=False, indent=1)
    print("fugaz C:", SALIDA)
