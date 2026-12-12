#!/usr/bin/env python3
"""fantasma.py — VERSIÓN C del PEZ FANTASMA de uke.koi (ronda C, 6-dic-2026).

Qué es (DISENO §8.4): tres toques seguidos en la luna → un koi dorado espectral sale del reflejo, cruza el estanque
de noche durante 10 s dejando una estela de purpurina y se disuelve. A era una rejilla (todo tramado al 50 %) y B una
radiografía (borde claro, interior vacío): las dos estaban hechas de agujeros. C es lo contrario: un koi MACIZO DE LUZ.

Reglas (todas por píxel de arte, portables al shader):
  · SILUETA   la del koi B aprobado, tal cual: se le pide a `maqueta_b.pez_b` (variedad ogon) con `capa=` y aquí solo
              se decide el color. Sin sombra: no está en el agua.
  · CUERPO    una rampa de 5 oros (blanco cálido → crema → dorado pálido → oro → oro apagado). Mismo reparto que el
              brillo del ogon B, pero al revés que un pez vivo: aquí lo normal es la luz. Franja crema arriba-izquierda,
              canto de abajo-derecha en oro (para que tenga bulto), cabeza encendida, ojos ámbar, la «marca de luna»
              (disco blanco en la frente, como un tancho de luz) y el «latido»: trazos blancos por la espina que
              RECORREN el cuerpo de cabeza a cola.
  · ALETAS    macizas, sin tramar (la lección de B): oro junto al cuerpo, oro velado en las puntas; las puntas de la
              cola llevan 2–3 píxeles blancos (por ahí se le va la purpurina).
  · LUZ       el pez ILUMINA. Es la regla común de la ronda (`c/luz.py`: 3 escalones planos con frontera tramada
              Bayer fija), con dos cambios: la distancia se mide a la SILUETA, no a un punto (el charco de luz tiene
              forma de pez), y el AGUA no se mezcla con un solo color sino con uno por escalón (azul claro → verde
              salvia → oro viejo), porque azul noche + amarillo a secas da un caqui sucio. Las COSAS (piedras, otros
              koi, nenúfares, la luna) sí se mezclan hacia dorado pálido. Los destellos del agua se doran. Fuera del
              charco, unos pocos trazos de 2–3 px un tono más claros: la luz rompiéndose en las ondas.
  · ESTELA    chispas que nacen en la punta de la cola, una cada 1,6 px de camino. Cada una tiene un sitio FIJO (hash
              de su número) y una edad: blanca → crema → dorada → oro → apagada (~3,4 s). Titila: un hash de (número,
              tic de 6 por segundo) decide si es punto o cruz; 1 de cada 7 es una «estrella» de brazos largos y 1 de
              cada 5 es de plata (polvo de luna). Las recién nacidas dan su propio charquito de luz.
  · APARECE   la luna se entibia (cambio de paleta plata → oro, conserva su cara), suelta un anillo dorado y un
              corro de chispas; el pez sale del disco como de una puerta (lo que aún está «dentro» no se pinta).
  · SE VA     vuelve a ser lo que era, un REFLEJO: de la cola a la cabeza las filas se corren a un lado y a otro (como
              las de la luna cuando pasa la onda), se parten en trazos de 3 px que se apagan y se enfrían rampa abajo;
              el charco de luz encoge hacia el pez. La marca de luna es lo último en irse.

Uso (desde esta carpeta):  python3 fantasma.py [DIR]
  → docs/planes/koi-ab/c/fantasma-c.png (mismo encuadre que fantasma-a/-b: 70×34 ×8, noche, luna B en (10, 8)),
    fantasma-tira.png (4 momentos de arriba abajo: sale de la luna · cruza · cruza · se disuelve) y fantasma.json
"""
import math, os, sys, json
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image
import maqueta as M
import maqueta_extras as X          # noqa: F401  (misma base que A; se importa por contrato del encargo)
import maqueta_b as B
from maqueta import hexc, mix, bayer
from maqueta_b import hsh

# ---- paleta del fantasma: una sola rampa de oro (los dos tonos centrales son los del diseño §8.4) -------------------
G0 = hexc("#fffdf0")   # blanco cálido: marca de luna, latido, chispa recién nacida
G1 = hexc("#fff6c8")   # crema («purpurina» del diseño)
G2 = hexc("#f7e7a0")   # dorado pálido (el color del fantasma en el diseño)
G3 = hexc("#e6c66c")   # oro: canto en sombra, chispa que se enfría
G4 = hexc("#b8a05a")   # oro apagado: brazos lejanos de las estrellas, última vida de la chispa
OJO = hexc("#a9843a")      # ámbar: ojos (oscuros no: sería un pez vivo; vacíos tampoco: sería la radiografía de B)
ALETA_P = hexc("#d2b668")  # oro velado: puntas de aleta y de cola
PLATA, PLATA2, PLATA3 = hexc("#eef1f6"), hexc("#b9c6d8"), hexc("#7f96b4")   # 1 de cada 5 chispas es polvo de luna

# ---- la regla común de luz de la ronda C (la cuantización es copia de c/luz.py, para no depender de un fichero ajeno) -
ESCALONES, TRAMA = 3, .40
def luminancia(c): return (.30 * c[0] + .59 * c[1] + .11 * c[2]) / 255.0
def escalon(d, radio, x, y, curva=2):
    """Escalón 0…3 a distancia d de una luz de radio `radio`, para el píxel de pantalla (x, y). curva=2 es la caída
    de luz.py (foco puntual); el pez usa curva=1 (bandas igual de anchas alrededor de la silueta)."""
    if d >= radio: return 0
    n = ESCALONES * (1 - d / radio) ** curva
    return max(0, min(ESCALONES, math.ceil(n - TRAMA * (1 - bayer(x, y)))))

RADIO_PEZ, RADIO_CHISPA, CURVA_PEZ = 8.0, 3.4, 1
# AGUA iluminada: cada escalón tiene SU color y su fuerza. Es una rampa con giro de tono (azul noche → azul claro →
# verde salvia → oro viejo): mezclar el azul noche directamente con amarillo da un gris caqui sucio. Como el agua solo
# tiene 3 tonos, esto son 9 colores fijos: una «paleta de agua iluminada» por escalón.
PASOS_AGUA = [None, (hexc("#3f6688"), .38), (hexc("#8aa07a"), .50), (hexc("#f0c860"), .52)]
# COSAS iluminadas (piedras, otros koi, nenúfares, la luna): mezcla hacia dorado pálido, 24 % por escalón.
LUZ, FUERZA_COSAS = G2, .72
DESTELLO_ORO = (.30, .55, .80)      # los destellos del agua (cáusticas, brillos) que caen en el charco se doran

def iluminar(L, fuentes, puntos, fuerza=1.0):
    """fuentes: conjunto de píxeles de la silueta (la distancia se mide al más cercano).
    puntos: [(x, y, radio, tope)] luces pequeñas (chispas jóvenes, luna): como mucho llegan al escalón `tope`.
    Gana el escalón más alto (no se suman)."""
    fl = list(fuentes); tope_pez = 3 if fuerza > .3 else 2 if fuerza > .15 else 1
    radio = RADIO_PEZ * (.35 + .65 * max(0.0, fuerza))                 # al apagarse, el charco encoge hacia el pez
    agua = set(L.pal); mapa = {}
    for y in range(L.h):
        for x in range(L.w):
            e = 0
            if fl:
                d2 = min((x - fx) ** 2 + (y - fy) ** 2 for (fx, fy) in fl)
                if d2 < radio ** 2: e = min(tope_pez, escalon(math.sqrt(d2), radio, x, y, CURVA_PEZ))
            for (px_, py_, r, tope) in puntos:
                d = math.hypot(x - px_, y - py_)
                if d < r: e = max(e, min(tope, escalon(d, r, x, y)))
            if not e: continue
            mapa[(x, y)] = e
            c = L.px[y][x]
            if c == L.pal[3]: L.px[y][x] = mix(c, G2, DESTELLO_ORO[e - 1])
            elif c in agua: L.px[y][x] = mix(c, *PASOS_AGUA[e])
            else: L.px[y][x] = mix(c, LUZ, FUERZA_COSAS * e / ESCALONES)
    return mapa

def reflejos(L, mapa, fuentes, paso_agua, k=1.0):
    """La luz del pez se rompe en las ondas: fuera del charco, en una corona de 5 px, trazos horizontales de 2–3 px
    en el color del escalón 1 (el mismo recurso que los destellos bajo la luna B). Su reparto es un hash de (celda de
    4×1, paso lento del agua): cambian con el agua (4 veces por segundo), no con el pez."""
    agua = set(L.pal); fl = list(fuentes)
    if not fl: return
    for y in range(L.h):
        for x in range(L.w):
            if (x, y) in mapa or L.px[y][x] not in agua: continue
            xx = x + (y * 2) % 4; celda = xx // 4
            if xx % 4 >= (3 if hsh(celda, y, 52) < .5 else 2) or hsh(celda, y, 51 + paso_agua) >= .11 * k: continue
            cxc = celda * 4 + 1 - (y * 2) % 4                           # centro de la celda: todo el trazo entra o no entra
            if min((cxc - fx) ** 2 + (y - fy) ** 2 for (fx, fy) in fl) < (RADIO_PEZ + 5) ** 2:
                L.px[y][x] = mix(L.px[y][x], *PASOS_AGUA[1])

# ---- camino: curva suave por unos puntos de paso, recorrida por longitud --------------------------------------------
class Camino:
    def __init__(self, pts):
        p = [pts[0]] + list(pts) + [pts[-1]]; self.xy = []
        for i in range(1, len(p) - 2):
            p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
            for k in range(40):
                t = k / 40.0
                self.xy.append(tuple(.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                           + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
        self.xy.append(tuple(pts[-1]))
        self.s = [0.0]
        for a, b in zip(self.xy, self.xy[1:]): self.s.append(self.s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.largo = self.s[-1]
    def s_de_x(self, x):
        """Distancia a la que el camino cruza por primera vez la columna x."""
        return next((self.s[i] for i, p in enumerate(self.xy) if p[0] >= x), self.largo)
    def en(self, s):
        """(x, y, rumbo) a la distancia s del principio."""
        s = max(0.0, min(self.largo - .01, s)); lo, hi = 0, len(self.s) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.s[m] <= s: lo = m
            else: hi = m
        a, b = self.xy[lo], self.xy[hi]; k = (s - self.s[lo]) / max(1e-6, self.s[hi] - self.s[lo])
        return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, math.atan2(b[1] - a[1], b[0] - a[0])

# ---- el pez ---------------------------------------------------------------------------------------------------------
LARGO, ANCHO, COLA = M.ETAPAS["adulto"]["L"], M.ETAPAS["adulto"]["w"], M.ETAPAS["adulto"]["cola"]

def _espina(x, y, rumbo, curva, fase):
    """La misma espina que pez_b (adulto): se recalcula aquí solo para saber (u, v) de cada píxel de SU silueta."""
    n = max(6, int(LARGO * 3)); pts = []; px_, py_, a = x, y, rumbo + math.pi
    for i in range(n + 1):
        u = i / n; pts.append((px_, py_, a))
        a += curva / n + math.sin(fase - u * 4.2) * .9 * u / n
        px_ += math.cos(a) * LARGO / n; py_ += math.sin(a) * LARGO / n
    return pts

def koi_de_luz(L, x, y, rumbo, curva=.3, fase=1.0, latido=.5):
    """Devuelve {(ix, iy): (color, u)} con el pez ya coloreado (no pinta). u = 0 morro … 1 pedúnculo, > 1 cola."""
    sil = {}
    B.pez_b(L, x, y, rumbo, "adulto", "ogon", 1, curva=curva, fase=fase, capa=lambda ix, iy, tipo, c: sil.__setitem__((ix, iy), tipo))
    pts = _espina(x, y, rumbo, curva, fase); n = len(pts) - 1
    cx, cy, ca = pts[-1]
    out = {}
    for (ix, iy), tipo in sil.items():
        qx, qy = ix + .5, iy + .5
        d, i = min(((qx - sx) ** 2 + (qy - sy) ** 2, i) for i, (sx, sy, sa) in enumerate(pts))
        d = math.sqrt(d); u = i / n; sx, sy, sa = pts[i]; rr = B.perfil_b(u, ANCHO)
        v = ((qx - sx) * -math.sin(sa) + (qy - sy) * math.cos(sa)) / max(rr, .01)
        nx, ny = qx - sx, qy - sy
        borde = any((ix + a, iy + b) not in sil for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if tipo == "cuerpo":
            c = G2                                                               # dorado pálido: el color del fantasma
            if (nx + ny) < -.2 and rr * .22 < d < rr - .55: c = G1               # franja de luz (como el brillo del ogon B)
            if u < .30 and d < rr - .9: c = G1                                   # cabeza encendida
            if d > rr - 1.0 and (nx + ny) > .2 and u > .10: c = G3               # bulto: el canto de abajo-derecha en oro
            if .07 < u < .15 and .55 < abs(v) < 1.0: c = OJO                     # ojos (misma regla que pez_b)
            if ((u - .215) * LARGO) ** 2 + (v * rr) ** 2 < 1.45 ** 2: c = G0     # marca de luna en la cabeza
            if abs(v) < .16 and u > .36:                                         # latido: trazos blancos por la espina
                k = (u * 7.0 - latido * 7.0) % 2.3                               # … que viajan de cabeza a cola
                if k < 1.0 and u < .93: c = G0
            uu = u
        elif tipo == "cola_s":
            c = G2; uu = 1.08
            tx = (qx - cx) * math.cos(ca) + (qy - cy) * math.sin(ca)
            ty = -(qx - cx) * math.sin(ca) + (qy - cy) * math.cos(ca)
            if abs(ty) < .55: c = G1                                             # el radio central de la cola, más vivo
        elif tipo == "cola_p":
            c = ALETA_P; uu = 1.22
            if borde and hsh(ix, iy, 11) < .30: c = G0                           # puntas que sueltan purpurina
        elif tipo == "aleta_s": c = G3; uu = u
        else: c = ALETA_P; uu = u                                                # aleta_p / tramados
        out[(ix, iy)] = (c, uu)
    return out

# ---- chispas --------------------------------------------------------------------------------------------------------
CADA, VIDA = 1.6, 30            # una chispa cada 1,6 px de camino; viven 30 «turnos» (≈ 48 px ≈ 3,4 s a 14 px/s)

def chispas(L, camino, s_cola, tic=0, evita=None, n_vivas=VIDA):
    """Estela: devuelve (pintar, luces). pintar = [(x, y, color)] ya ordenado de vieja a joven."""
    pintar, luces = [], []
    ultima = int(math.floor(s_cola / CADA))
    for num in range(ultima - n_vivas, ultima + 1):
        if num < 1: continue
        edad = (s_cola - num * CADA) / (n_vivas * CADA)                 # 0 recién nacida … 1 se apaga
        if not 0 <= edad <= 1: continue
        bx, by, rb = camino.en(num * CADA)
        lado = (hsh(num, 1, 21) - .5) * 2; lado = math.copysign(abs(lado) ** .7, lado)
        ancho = 2.2 + 3.8 * min(1, edad * 1.5)                          # la purpurina se abre al quedarse atrás
        px_ = int(math.floor(bx - math.sin(rb) * lado * ancho + (hsh(num, 2, 21) - .5) * 2.0))
        py_ = int(math.floor(by + math.cos(rb) * lado * ancho + edad * 1.2))
        if evita and evita(px_, py_): continue
        tw = hsh(num, tic, 33)                                          # titileo: cambia 6 veces por segundo
        estrella = num % 7 == 3
        agua = L.get(px_, py_)
        r0, r1, r2, r3, r4 = (PLATA, PLATA, PLATA2, PLATA2, PLATA3) if hsh(num, 6, 21) < .20 else (G0, G1, G2, G3, G4)
        brazos = None
        if edad < .10:   c, brazos = r0, ((r1,) if tw < .65 and num % 3 == 0 else None)
        elif edad < .32: c, brazos = (r0 if tw < .55 else r1), ((r3,) if tw < .50 and num % 2 == 0 else None)
        elif edad < .56: c = r1 if tw < .40 else r2
        elif edad < .80: c = r2 if tw < .30 else r3
        else:
            if tw < .35: continue                                       # las últimas parpadean y se van
            c = r4 if tw < .7 else mix(r4, agua, .45)
        if estrella and edad < .60 and tw < .70: brazos = (r1, r4) if edad < .32 else (r3,)
        if brazos:
            for k, cb in enumerate(brazos, 1):
                for ddx, ddy in ((k, 0), (-k, 0), (0, k), (0, -k)): pintar.append((px_ + ddx, py_ + ddy, cb))
        pintar.append((px_, py_, c))
        if edad < .32: luces.append((px_, py_, RADIO_CHISPA + (1.4 if estrella else 0), 2 if edad < .12 else 1))
    return pintar, luces

# ---- la luna cuando la tocan ----------------------------------------------------------------------------------------
def luna_dorada(L, mx, my, k):
    """El reflejo de luna B se tiñe de oro (k 0…1) mientras el fantasma sale y vuelve a plata después. Es un cambio
    de paleta (plata → crema, mares → oro, canto → dorado pálido): la luna conserva su cara."""
    if k <= 0: return
    oro = {B.LUNA_C: G1, B.LUNA_M: G3, B.LUNA_B: G2}
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            c = L.get(mx + dx, my + dy)
            if c in oro: L.set(mx + dx, my + dy, mix(c, oro[c], k))
            elif luminancia(c) > .30: L.set(mx + dx, my + dy, mix(c, G3, k * .8))      # halo y destellos de la luna

def anillo(L, cx, cy, r, color, fuerza=1.0, k=.55):
    """Anillo de 1 px achatado (×0,8), como la onda de toque aprobada, en dorado."""
    for a in range(0, 360, 2):
        x_, y_ = cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r * .8
        if bayer(x_, y_) < fuerza: L.set(x_, y_, mix(L.get(x_, y_), color, k))

# ---- un fotograma completo ------------------------------------------------------------------------------------------
def fantasma_c(L, camino, s, fase=1.0, tic=0, latido=.5, luna=None, nace=0.0, disuelve=0.0, luna_oro=0.0, anillo_r=None):
    """Pinta el fantasma con la cabeza a distancia s por el camino.
    nace > 0: está saliendo de la luna (lo que queda dentro del disco no se pinta). disuelve 0…1: cuánto se ha deshecho."""
    x, y, rumbo = camino.en(s)
    _, _, r_cola = camino.en(s - LARGO)
    curva = (r_cola - rumbo + math.pi) % (2 * math.pi) - math.pi
    pez = koi_de_luz(L, round(x * 2) / 2, round(y * 2) / 2, rumbo, curva, fase, latido)
    en_luna = (lambda px_, py_: math.hypot(px_ - luna[0], py_ - luna[1]) < 4.9) if (luna and nace) else (lambda px_, py_: False)
    # disolverse: el fantasma vuelve a ser lo que era, un REFLEJO en el agua. De la cola (u > 1) a la cabeza (u = 0),
    # (1) las filas se corren a un lado y a otro como las de la luna B cuando pasa la onda, cada vez más;
    # (2) cada fila se parte en trazos de 3 px y los trazos se van apagando (hash FIJO de trazo y fila);
    # (3) lo que queda se enfría bajando por la rampa de oros, con algún guiño blanco. La marca de luna es lo último.
    rampa = [G0, G1, G2, G3, G4]; nivel = {G0: 0, G1: 1, G2: 2, G3: 3, OJO: 3, ALETA_P: 4}
    vivos, caidos, focos = {}, [], set()
    for (ix, iy), (c, u) in sorted(pez.items(), key=lambda kv: -kv[1][1]):
        if en_luna(ix, iy): continue
        if disuelve > 0:
            pr = max(0.0, min(1.0, disuelve * 2.0 - (1.22 - u) * .9 - (.3 if (c == G0 and u < .4) else 0)))
            corre = int(round(math.sin(iy * 2.4 + 1.3) * 3.2 * pr))
            ix2 = ix + corre; trazo = (ix2 + iy) // 3
            if hsh(trazo, iy, 61) < pr * .62:
                caidos.append((ix2, iy, u, pr)); continue
            if pr > .05:
                if hsh(ix2, iy, 8) < .06: c = G0                                        # un guiño
                else: c = rampa[min(4, nivel[c] + int(pr * 2.2))]
            if pr < .40: focos.add((ix2, iy))
            ix = ix2
        else: focos.add((ix, iy))
        vivos[(ix, iy)] = c
    # estela
    s_cola = s - LARGO - COLA + 1
    pint, luces = chispas(L, camino, s_cola, tic, evita=(lambda px_, py_: math.hypot(px_ - luna[0], py_ - luna[1]) < 5.6) if luna else None)
    if luna and luna_oro > 0:
        luna_dorada(L, luna[0], luna[1], luna_oro)
        luces.append((luna[0], luna[1], 7 + 7 * luna_oro, 3 if luna_oro > .8 else 2 if luna_oro > .4 else 1))
    if anillo_r: anillo(L, luna[0], luna[1], anillo_r, G2, 1.0, .60)
    if luna and nace:                                            # al salir: un corro de 7 chispas alrededor de la luna
        for i in range(7):
            ang = (i + hsh(i, 1, 41) * .7) / 7 * 6.283; r = 9.5 + hsh(i, 2, 41) * 4.0
            px_, py_ = int(luna[0] + math.cos(ang) * r), int(luna[1] + math.sin(ang) * r * .8)
            pl = hsh(i, 3, 41) < .3; c0, c1 = (PLATA, PLATA2) if pl else (G0, G3)
            if hsh(i, 4, 41) < .35:
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)): pint.append((px_ + ddx, py_ + ddy, c1))
            pint.append((px_, py_, c0 if r < 11.5 else (PLATA2 if pl else G2)))
    for (ix, iy, u, pr) in caidos:                               # de los trazos apagados, 1 de cada 7 px sube como chispa
        h = hsh(ix, iy, 9)
        if h > .14: continue
        sube = hsh(ix, iy, 10) * pr
        px_, py_ = ix + int(round((hsh(ix, iy, 11) - .5) * 4 * sube)), iy - 1 - int(sube * 5)
        pl = hsh(ix, iy, 12) < .25
        if sube < .3 and h < .04:
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)): pint.append((px_ + ddx, py_ + ddy, PLATA2 if pl else G3))
        pint.append((px_, py_, (PLATA if pl else G1) if sube < .3 else (PLATA2 if pl else G2) if sube < .6 else (PLATA3 if pl else G3)))
    # 1) luz sobre todo lo ya pintado  2) reflejos en las ondas  3) chispas  4) el pez encima (sin sombra)
    mapa = iluminar(L, focos, luces, fuerza=1.0 - 1.2 * disuelve)
    reflejos(L, mapa, focos, int(math.floor(L.t * 4)), 1.0 - disuelve)
    for (px_, py_, c) in pint:
        if (px_, py_) not in vivos: L.set(px_, py_, c)
    for (ix, iy), c in vivos.items(): L.set(ix, iy, c)
    return vivos

# ---- imágenes -------------------------------------------------------------------------------------------------------
def _arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

def comparador():
    """Mismo encuadre, tamaño y fondo que fantasma-a/-b: Lienzo 70×34 de noche (t=2), luna B en (10, 8), escala 8."""
    L = M.Lienzo(70, 34, "noche", t=2.0)
    B.luna_b(L, 10, 8)
    cam = Camino([(10, 8), (12, 16), (20, 21), (34, 21), (48, 19.5), (58, 18.5), (80, 16)])   # sale de la luna, baja y cruza
    fantasma_c(L, cam, cam.s_de_x(58), fase=1.0, tic=7, latido=.45, luna=(10, 8), luna_oro=.30)
    return _arte(L).resize((70 * 8, 34 * 8), Image.NEAREST)

TW, TH = 106, 42
class _Trozo:
    """Ventana de 11×11 sobre un lienzo: para pedirle a `piedras_b` (aprobada) UN grupo de piedras donde se quiere."""
    def __init__(self, L, cx, cy): self.L, self.ox, self.oy, self.w, self.h, self.pal = L, cx - 5, cy - 5, 11, 11, L.pal
    def set(self, x, y, c): self.L.set(x + self.ox, y + self.oy, c)

def _escena_tira(t):
    """Trozo del estanque de noche con cosas cerca del camino, para ver cómo las ilumina."""
    L = M.Lienzo(TW, TH, "noche", t=t)
    for i, (px_, py_) in enumerate(((50, 6), (67, 32), (98, 37), (8, 35))): B.piedras_b(_Trozo(L, px_, py_), 3 + i, 1)
    B.pez_b(L, 30, 35, math.radians(175), "adulto", "kohaku", 4, curva=.10, fase=.4)      # un koi dormido
    M.nenufar(L, 75, 7, 6)
    B.luna_b(L, 17, 15, t=t)
    return L

def tira():
    luna = (17, 15)
    cam = Camino([luna, (29, 20), (44, 21.5), (60, 18), (78, 20), (95, 22.5), (130, 18)])
    X_ = cam.s_de_x          # cada cuadro: (s de la cabeza, fase de cola, tic de titileo, latido, nace, disuelve, luna_oro, anillo)
    cuadros = [(X_(37), 0.4, 0, .15, 1.0, 0.0, .25, 8.0),      # 1 sale de la luna
               (X_(58), 1.9, 5, .40, 0.0, 0.0, .45, None),     # 2 cruzando
               (X_(80), 3.3, 11, .75, 0.0, 0.0, .12, None),    # 3 cruzando (otra fase de cola, chispas en otro titileo)
               (X_(93), 4.4, 17, .95, 0.0, .42, 0.0, None)]    # 4 se disuelve
    im = Image.new("RGB", (TW, len(cuadros) * TH + len(cuadros) - 1), (16, 18, 28))
    for i, (s, fase, tic, lat, nace, dis, oro, an) in enumerate(cuadros):
        L = _escena_tira((7.5, 8.75, 10.0, 11.25)[i])
        fantasma_c(L, cam, s, fase=fase, tic=tic, latido=lat, luna=luna, nace=nace, disuelve=dis, luna_oro=oro, anillo_r=an)
        im.paste(_arte(L), (0, i * (TH + 1)))
    return im.resize((im.width * 6, im.height * 6), Image.NEAREST)

TEXTO = {
    "id": "fantasma",
    "titulo": "Pez fantasma",
    "c": "fantasma-c.png",
    "c2": None,
    "tira": "fantasma-tira.png",
    "cambio": "Un koi macizo hecho de luz: cabeza casi blanca, cuerpo crema y dorado pálido, canto y aletas en oro, ojos "
              "ámbar y una «marca de luna» blanca en la frente. No tiene sombra y da luz: el agua de alrededor se aclara "
              "y se dora en tres escalones con forma de pez. Detrás deja chispas doradas (y alguna de plata) que titilan "
              "y se apagan. La luna se queda tibia mientras él anda fuera.",
    "porque": "A y B estaban hechos de agujeros: A era un pez de rejilla y B un contorno vacío, una radiografía. C es lo "
              "contrario: la silueta ya aprobada del koi, rellena de luz, con cinco tonos de oro en vez de uno. Se "
              "reconoce al instante como koi y como aparición, tiene cara y carácter (los ojos, la marca de luna, el "
              "latido que le recorre el lomo) y es lo único del estanque que alumbra: el agua, las piedras, el nenúfar y "
              "los peces dormidos se doran a su paso. Y cuenta una historia: sale de la luna y vuelve a ser reflejo.",
    "riesgo": "Ya no es un fantasma tenue: es una presencia brillante que durante 10 s se lleva toda la atención de la "
              "noche. El charco de luz tira a verde salvia antes de llegar al oro (el azul noche con amarillo da ese "
              "tono) y puede parecer grande. Y quizá se prefiera la luna siempre plateada, sin entibiarse.",
    "animacion": "Dura 10 s: la luna se dora y suelta un anillo, el koi sale de ella como de una puerta y cruza nadando "
                 "con la ondulación de un koi normal, mientras un brillo blanco le recorre el lomo de cabeza a cola. Cada "
                 "chispa se queda donde nació, parpadea entre punto y cruz unas 6 veces por segundo y se enfría hasta "
                 "apagarse en unos 3 s. Al final frena y se deshace de la cola a la cabeza en trazos horizontales, como un "
                 "reflejo que la onda rompe; la marca de luna es lo último en irse.",
    "shader": "Es el koi ogon que ya existe con otra tabla de colores y sin sombra. La luz usa la regla común de la ronda "
              "(tres escalones con borde tramado fijo), midiendo la distancia al cuerpo del pez con la misma cuenta que "
              "ya lo dibuja; el agua iluminada son 9 colores fijos. Las chispas son un bucle de 30 puntos cuyo sitio y "
              "parpadeo salen de un número fijo por chispa, y la disolución corre filas y apaga trazos con otro número "
              "fijo: nada depende del azar ni hierve.",
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(AQUI, *[".."] * 6, "docs", "planes", "koi-ab", "c"))
    os.makedirs(out, exist_ok=True)
    comparador().save(os.path.join(out, "fantasma-c.png"))
    tira().save(os.path.join(out, "fantasma-tira.png"))
    with open(os.path.join(out, "fantasma.json"), "w", encoding="utf-8") as fh:
        json.dump(TEXTO, fh, ensure_ascii=False, indent=1)
    print("fantasma: c, tira y json en", out)
