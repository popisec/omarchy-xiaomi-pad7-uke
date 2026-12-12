#!/usr/bin/env python3
"""niebla.py — VERSIÓN C de la niebla de las mañanas frías de uke.koi (ronda C, 6-dic-2026).

Qué es: jirones de bruma que flotan sobre el estanque (3–9 °C, hasta las 10 h; DISENO §9) y derivan con el viento.
A = damero blanco al 50 % (duro). B = sube un peldaño la paleta del agua (se confunde con agua clara, no vela nada).
C = pocos jirones GRANDES y sueltos, cada uno en capas, con agua libre entre ellos:

  1. Forma. Un jirón es una regla geométrica, no una textura: una lente alargada (cabeza roma a favor del viento,
     cola larga y afilada) + un lóbulo retrasado + una hilacha adelantada; el eje ondula y un ruido de «hebras» muy
     estirado (6:1) le deshilacha los bordes, sobre todo hacia la cola. Sale un «espesor» e: 1 en el centro, 0 en
     el borde.
  2. Capas. Cuatro escalones de espesor, cada uno una MEZCLA FIJA con un color de paleta (lo mismo que hará el
     shader; nunca transparencia real):
        velo    32 % hacia gris-azul frío    → apaga un poco lo de debajo
        bruma   50 % hacia blanco azulado    → el rojo del koi pasa a rosa, el nenúfar a verde salvia
        corazón 66 % hacia blanco            → lo de debajo es un fantasma
        luz     86 % hacia blanco cálido     → las hebras más espesas, encendidas por el sol bajo de la mañana
     Entre escalones vecinos, tramado Bayer FIJO en una franja: como los dos tonos se parecen, el tramado se lee
     como difuminado y no como damero (el damero de A era blanco puro sobre azul oscuro).
  3. Luz. El escalón «luz» se corre hacia arriba-izquierda (de donde viene la luz) y es cálido frente al velo frío:
     ese contraste frío/cálido es la atmósfera. Al amanecer se tiñe del «destello» del agua de esa hora.
  4. Movimiento. Cada jirón deriva a PASOS de 1 px de arte y a su propia velocidad (0,5–0,9 px/s); las hebras
     se le adelantan 1 px cada ~3 s, así el borde se deshace y se rehace solo. El tramado no se mueve nunca.
  5. Vida. `fuerza` 1→0 adelgaza los jirones hasta dejarlos en hilos y luego nada (se levanta hacia las 10 h).

Uso: python3 niebla.py [DIR_SALIDA] [escena]
     (por defecto escribe en docs/planes/koi-ab/c) → niebla-c.png, niebla-tira.png (+ niebla-escena.png si se pide)
"""
import math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw, ImageFont
import maqueta as M
import maqueta_extras as X          # noqa: F401  (misma base que A)
import maqueta_b as B
from maqueta import hexc, mix, bayer
from maqueta_b import hsh

# ---- paleta de la niebla (4 tonos; fría en el velo, cálida donde es más espesa y le da el primer sol) ----------------
N_VELO = hexc("#8faabb")       # velo: gris-azul del agua fría
N_BRUMA = hexc("#bfd1da")      # cuerpo del jirón
N_CORAZON = hexc("#dfe9ec")    # corazón denso
N_LUZ = hexc("#fbf0d8")        # hebras más espesas, encendidas por el sol bajo (blanco cálido)
COLORES = (N_VELO, N_BRUMA, N_CORAZON, N_LUZ)
MEZCLA = (.32, .50, .66, .86)  # cuánto tapa cada escalón (mezcla FIJA con su color: nunca transparencia real)

# ---- escalones de espesor (0 = borde del jirón, 1 = su centro) -------------------------------------------------------
ESCALON = (0.0, .30, .60, .95) # velo, bruma, corazón, luz
HEBRAS = .55                   # cuánto deshilachan las hebras al jirón (0 = lente lisa)
TRAMA_BORDE, TRAMA_CAPAS = .22, .12   # ancho de las franjas de tramado Bayer (borde con el agua / entre escalones)
LUZ_LADO = .6                  # cuánto se corre la luz hacia arriba-izquierda
NUCLEO = .5                    # cuánto se calman las hebras en el centro (0 = igual de rayado que el borde)
COLA = .8                      # deshilachado extra hacia la cola del jirón
VETAS = 1.3                    # cuánto se parte la luz en vetas finas (0 = mancha de luz lisa)
V_VETA = .66                   # px/s de las vetas de luz (van con el viento)
V_HEBRA = .35                  # px/s que las hebras se adelantan al jirón (lo deshacen y rehacen despacio)


def ruido(x, y, s):
    """Ruido de valor (rejilla de hash + interpolación suave). El shader usa el mismo hash entero."""
    ix, iy = math.floor(x), math.floor(y); fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b_ = hsh(ix, iy, s), hsh(ix + 1, iy, s); c, d = hsh(ix, iy + 1, s), hsh(ix + 1, iy + 1, s)
    return (a + (b_ - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def lente(dx, dy, lh, hh):
    """Espesor de una lente alargada: 1 en el centro, 0 en el borde, negativo fuera. Cabeza roma (a favor del viento)
    y cola larga y afilada (por donde se deshace)."""
    u = dx / lh; w = dy / hh
    return 1 - abs(u) ** (1.4 if u < 0 else 2.6) - w * w


def espesor(x, y, j, t, fuerza=1.0):
    """Un jirón j = (cx, cy, medio largo, medio alto, px/s, semilla): cuerpo + un lóbulo retrasado + una hilacha
    adelantada, con el eje ondulado y los bordes deshilachados por un ruido de hebras muy estirado (6:1)."""
    cx, cy, lh, hh, vel, sem = j
    cx = cx + math.floor(t * vel)                           # deriva a pasos enteros de 1 px
    dx = x - cx
    if abs(dx) > lh * 1.6: return -9.0
    hh = hh * (.40 + .60 * fuerza)                          # al levantarse, los jirones adelgazan
    dy = y - cy - (ruido(dx / 22.0, sem * 3.1, sem + 40) - .5) * hh * 1.2
    h1, h2, h3 = hsh(sem, 1, 91), hsh(sem, 2, 91), hsh(sem, 3, 91)
    lado = 1 if h1 < .5 else -1
    e = lente(dx, dy, lh, hh)
    e = max(e, lente(dx + (.30 + .25 * h2) * lh, dy - lado * hh * (.85 + .3 * h3), lh * .62, hh * .60) * .80)
    e = max(e, lente(dx - (.35 + .30 * h3) * lh, dy + lado * hh * (1.05 + .3 * h2), lh * .48, hh * .40) * .62)
    hebra = ruido((dx - math.floor(t * V_HEBRA)) / 12.0, y / 2.0, sem + 7)
    cola = max(0.0, -dx / lh)                               # hacia la cola las hebras mandan más: se deshilacha
    return e + (hebra - .5) * HEBRAS * (1.25 - NUCLEO * max(e, 0.0)) * (1 + COLA * cola) - (1 - fuerza) ** 1.5 * 1.5


def campo(x, y, jirones, t, fuerza=1.0):
    return max(espesor(x, y, j, t, fuerza) for j in jirones)


def niebla_c(L, jirones, t=0.0, fuerza=1.0, amanecer=0.0):
    """Pinta la niebla C sobre lo que ya haya en el lienzo. fuerza 0..1: cuánta hay (sube al amanecer, se va a las 10).
    amanecer 0..1: la luz de las hebras espesas se tiñe del «destello» del agua de esa hora (melocotón a las 7–8 h)."""
    col = COLORES[:3] + (mix(N_LUZ, L.pal[3], .45 * amanecer),)
    nuevo = [fila[:] for fila in L.px]
    for y in range(L.h):
        for x in range(L.w):
            v = campo(x + .5, y + .5, jirones, t, fuerza)
            b = bayer(x, y) - .5
            if v + b * TRAMA_BORDE < ESCALON[0]: continue          # agua libre
            vb = v + b * TRAMA_CAPAS
            n = 0 if vb < ESCALON[1] else 1 if vb < ESCALON[2] else 2
            if n == 2:
                # luz: vetas finas (1–2 px de alto) dentro del corazón, corridas hacia arriba-izquierda
                veta = ruido((x - math.floor(t * V_VETA)) / 9.0, y / 1.15, 77)
                if v + (v - campo(x + 1.5, y + 2.5, jirones, t, fuerza)) * LUZ_LADO + (veta - .5) * VETAS > ESCALON[3]: n = 3
            nuevo[y][x] = mix(L.px[y][x], col[n], MEZCLA[n])
    L.px = nuevo


# ---- composiciones ---------------------------------------------------------------------------------------------------
#            cx   cy  ½largo ½alto px/s semilla
J_RECORTE = [(15, 9, 30, 6.2, .66, 1), (72, 33, 20, 5.0, .90, 9), (62, 5, 18, 3.0, .50, 3)]
J_ESCENA = [(40, 14, 44, 6, .66, 1), (150, 22, 52, 7, .5, 2), (70, 50, 38, 5, .8, 3), (170, 66, 46, 6, .6, 4),
            (10, 70, 30, 4.5, .7, 5)]


# ---- viñetas -------------------------------------------------------------------------------------------------------
REC_W, REC_H, ESC = 80, 40, 8          # mismo recorte y escala que niebla-a.png / niebla-b.png (maqueta_b.ELEMENTOS)

def recorte(t=0.0, momento="dia", fuerza=1.0, amanecer=0.0):
    """Mismo fondo que A y B: agua A en t=2 enfriada (B._frio) + koi kohaku en (46, 20) con el mismo rumbo. C usa el
    koi B (base aprobada) y añade un nenúfar pequeño para ver cómo la bruma apaga cada color."""
    L = M.Lienzo(REC_W, REC_H, momento, t=2.0); B._frio(L)
    M.nenufar(L, 66, 29, 5)
    B.pez_b(L, 46, 20, .2, "adulto", "kohaku", 4, curva=.2)
    niebla_c(L, J_RECORTE, t, fuerza, amanecer)
    return L

def arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

def escala(im, e): return im.resize((im.width * e, im.height * e), Image.NEAREST)

FONDO, TINTA = (16, 18, 28), (201, 216, 223)
def _letra(tam=15):
    """Una fuente del sistema con tildes; si no hay ninguna, la de PIL (los rótulos son solo para la tira)."""
    for ruta in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(ruta): return ImageFont.truetype(ruta, tam)
    return ImageFont.load_default(size=tam)
def fila(vinetas, e=6, hueco=12, pie=26):
    """Una fila de viñetas [(Lienzo, rótulo)] ×e con su rótulo debajo."""
    ims = [escala(arte(L), e) for L, _ in vinetas]
    out = Image.new("RGB", (sum(i.width for i in ims) + hueco * (len(ims) - 1), ims[0].height + pie), FONDO)
    d = ImageDraw.Draw(out); f = _letra(); x = 0
    for im, (_, txt) in zip(ims, vinetas):
        out.paste(im, (x, 0)); d.text((x + 4, im.height + 4), txt, fill=TINTA, font=f); x += im.width + hueco
    return out

def tira():
    """Arriba: 4 pasos de deriva (uno cada 8 s). Abajo: estados, del amanecer a cuando se levanta."""
    deriva = fila([(recorte(t), "deriva · %d s" % t) for t in (0, 8, 16, 24)])
    estados = fila([(recorte(0, "tarde", 1.0, 1.0), "amanecer (7–8 h): luz melocotón"),
                    (recorte(0, "dia", .80), "9 h: empieza a clarear"),
                    (recorte(0, "dia", .60), "9:30 h: se queda en hilos"),
                    (recorte(0, "dia", .40), "casi las 10 h: se levanta")])
    out = Image.new("RGB", (deriva.width, deriva.height + estados.height + 6), FONDO)
    out.paste(deriva, (0, 0)); out.paste(estados, (0, deriva.height + 6))
    return out

def escena_completa(t=0.0, fuerza=1.0):
    """Lienzo entero 212×80 (escena B fría) con niebla: para juzgarla en contexto, no es un entregable."""
    L = B.LienzoB(momento="dia", t=3.0, causticas=.4); B._frio(L); L.piedras()
    for xa in (38, 44, 130, 196): B.algas_b(L, xa, 72 if xa != 130 else 14, 7, xa)
    B.pez_b(L, 60, 26, math.radians(200), "adulto", "kohaku", 4, curva=.3, fase=1.0)
    B.pez_b(L, 120, 56, math.radians(-15), "adulto", "ogon", 2, curva=-.25, fase=2.5)
    B.pez_b(L, 176, 44, math.radians(120), "viejo", "showa", 9, curva=.2, fase=.5)
    M.nenufar(L, 158, 24, 8); M.nenufar(L, 22, 16, 5)
    B.camino_b(L, 5)
    niebla_c(L, J_ESCENA, t, fuerza)
    return L


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(AQUI, "../../../../../../../../docs/planes/koi-ab/c"))
    os.makedirs(out, exist_ok=True)
    escala(arte(recorte(0.0)), ESC).save(os.path.join(out, "niebla-c.png"))
    tira().save(os.path.join(out, "niebla-tira.png"))
    if len(sys.argv) > 2 and sys.argv[2] == "escena":
        escala(arte(escena_completa()), 5).save(os.path.join(out, "niebla-escena.png"))
    print("niebla C →", out)
