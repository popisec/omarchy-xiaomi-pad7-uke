#!/usr/bin/env python3
"""var-asagi.py — RONDA C del estanque uke.koi: la variedad ASAGI (6-dic-2026).

Sobre el cuerpo, la cabeza, las aletas y la cola B ya aprobados (`maqueta_b.pez_b`, que aquí se llama tal cual para
pintar la sombra y fijar la silueta) se repinta SOLO el color: cada píxel de la silueta B recibe su color de una regla
escrita en coordenadas del cuerpo (s = px desde el morro a lo largo de la espina, t = px a un lado de la espina,
u = s / largo, v = |t| / medio ancho, borde = px que faltan hasta el borde del cuerpo).

Qué hace el asagi C (todo son reglas; no hay ninguna textura pintada):
  cabeza     u < 0,16 + 0,06·v² → «hielo» (acaba en arco, no en línea recta); 1–2 px de «nieve» en la frente, del
             lado de la luz
  mofletes   0,14 < u < 0,26 y v > 0,5 → rojo vivo justo detrás de los ojos (es lo que le da cara)
  lomo       azul claro en dos mitades (la de la luz y la de sombra) + RED DE ESCAMAS: puntos fijos del cuerpo en
             malla hexagonal (un corazón añil cada 4 px en cada fila, filas cada 1 px, alternadas 2 px, y un punto
             claro entre cada dos corazones en la mitad de la luz). Cada punto se lleva a la pantalla y ocupa
             exactamente un píxel: al doblarse el pez los puntos se desplazan con él, no se encienden ni se apagan
  flancos    «llamas» naranjas que nacen a media espalda (u > 0,42) y engordan hacia la cola: con las mejillas, las
             aletas y el arranque de la cola son cuatro acentos cálidos, no un cerco de punta a punta como en A
  pedúnculo  azul; la cola nace naranja (primer 30 %) y se aclara hasta un velo que deja ver el agua
  pectorales base naranja (motoaka) y punta de velo claro
  edad       joven: celeste (30 % hacia el hielo) y el rojo solo apunta; viejo: el rojo trepa, la sombra del lomo es
             más honda, cabeza marfil con pecas (más el desteñido y las barbillas del viejo B)
  C2         el mismo pez en oscuro («konjo»): lomo añil y la red en claro

Uso:  python3 var-asagi.py            → docs/planes/koi-ab/c/var-asagi-c.png, -c2.png, -tira.png y var-asagi.json
      python3 var-asagi.py DIR        → lo mismo en DIR
      python3 var-asagi.py --parpadeo → mide cuánto cambia el cuerpo por fotograma al nadar (B frente a C)
"""
import sys, os, math, json
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw, ImageFont
import maqueta as M
import maqueta_extras as X          # noqa: F401  (misma base que A/B; este elemento no usa nada suyo)
import maqueta_b as B
from maqueta import hexc, mix

ID = "var-asagi"

# =====================================================================================================================
# PALETA (* = ya existía en A/B)
# =====================================================================================================================
# Lomo: dos azules de base (mitad de la luz / mitad de sombra; el viejo tiene la sombra más honda), el corazón de la
# escama (dos tonos) y el punto claro entre escamas, que es el «hilo» de la red.
LOMO = {
    # C: asagi claro (narumi). Más azul y más claro que el #6a89a4 de B, que se fundía con el agua.
    "claro": dict(luz="#a6c6e2", sombra="#84a9cf", viejo="#6c93bf", ojo_luz="#4f76ab", ojo="#36568c", hilo="#c6dcee"),
    # C2: asagi oscuro (konjo). Lo mismo en negativo: lomo añil y la red en claro, como perlas.
    "konjo": dict(luz="#5a82b6", sombra="#44689e", viejo="#3d5c8e", ojo_luz="#cfe2f1", ojo="#9dbcdb", hilo="#7aa0cc"),
}
LOMO = {n: {k: hexc(v) for k, v in d.items()} for n, d in LOMO.items()}
P = {k: hexc(v) for k, v in {
    # cabeza
    "hielo":    "#dce7ee",   # cabeza clara (más limpia que el #c3d2dc de B, que se veía gris)
    "nieve":    "#fbfdfe",   # destellos: frente y chispa del lomo
    "marfil":   "#e9dcc4",   # * (barbillas del viejo B) cabeza del asagi viejo
    "peca":     "#b9ad98",   # pecas de la cabeza del viejo (un marfil más oscuro)
    # rojo-anaranjado («hi»)
    "hi":       "#f08a3c",   # * «naranja» de A: flancos, base de las pectorales, arranque de la cola
    "hi_osc":   "#c9502b",   # corazón de escama roja (entre el naranja y el * rojo #d9432f)
    "moflete":  "#f2623c",   # mejillas: un punto más rojas que el flanco
    "vientre":  "#f4cfa6",   # vientre (solo se ve cuando el pez se tumba de costado al morir)
    # aletas y cola
    "velo":     "#e9eef0",   # punta de aletas y cola antes de mezclarse con el agua
}.items()}

# Cómo cambia con la edad: de joven es celeste y el rojo solo apunta; de viejo el rojo ha trepado por los flancos.
#   u0, k0, k1: la llama del flanco empieza en u0 con k0 px de grosor y engorda k1 px más hacia la cola
#   palido: mezcla del lomo con el hielo de la cabeza
EDAD = {
    "joven":  dict(u0=.56, k0=.80, k1=0.0, palido=.30, pecas=False),
    "adulto": dict(u0=.42, k0=.60, k1=1.3, palido=0.0, pecas=False),
    "viejo":  dict(u0=.34, k0=1.0, k1=1.3, palido=0.0, pecas=True),
}
PASO = 4            # px de cuerpo entre dos escamas de la misma fila
MARGEN = .75        # px: ninguna escama tan cerca del borde del cuerpo

# =====================================================================================================================
# GEOMETRÍA: la misma espina que pez_b (se recalcula aquí solo para conocer s, t y el lado de la luz de cada píxel;
# la silueta la decide pez_b, y se comprueba que las dos coinciden).
# =====================================================================================================================
class Espina:
    def __init__(self, x, y, rumbo, etapa, curva, fase, z, tumbado):
        e = dict(M.ETAPAS[etapa])
        if etapa == "viejo": e.update(w=4.6)
        if etapa == "joven": e.update(w=2.2, cola=4.5)
        self.e, self.etapa = e, etapa
        esc = 1 - .30 * z
        self.largo, self.w, self.cola = e["L"] * esc, e["w"] * esc * (1 - .35 * tumbado), e["cola"] * esc
        self.n = n = max(6, int(self.largo * 3)); self.pts = []
        px_, py_, a = x, y, rumbo + math.pi
        for i in range(n + 1):
            u = i / n; self.pts.append((px_, py_, a))
            a += curva / n + math.sin(fase - u * 4.2) * .9 * u / n * (0 if z > .2 else 1) * (.5 if etapa == "viejo" else 1)
            px_ += math.cos(a) * self.largo / n; py_ += math.sin(a) * self.largo / n
        self.cx, self.cy, self.ca = self.pts[-1]
        if z < .2: self.ca += math.sin(fase - 4.6) * .30

    def en(self, qx, qy):
        """Coordenadas de cuerpo del punto (qx, qy) del lienzo."""
        best = None
        for i, (sx, sy, sa) in enumerate(self.pts):
            d = (qx - sx) ** 2 + (qy - sy) ** 2
            if best is None or d < best[0]: best = (d, i, sx, sy, sa)
        d, i, sx, sy, sa = best; d = math.sqrt(d); u = i / self.n; rr = B.perfil_b(u, self.w)
        t = (qx - sx) * -math.sin(sa) + (qy - sy) * math.cos(sa)
        tx = (qx - self.cx) * math.cos(self.ca) + (qy - self.cy) * math.sin(self.ca)
        ty = -(qx - self.cx) * math.sin(self.ca) + (qy - self.cy) * math.cos(self.ca)
        if self.etapa == "viejo": ty -= .25 * tx
        # luz > 0: el píxel queda arriba-izquierda de la espina (de donde viene la luz)
        return dict(u=u, s=u * self.largo, t=t, d=d, rr=rr, luz=-((qx - sx) + (qy - sy)), tx=tx, ty=ty,
                    luz_cola=ty * (math.sin(self.ca) - math.cos(self.ca)))

# =====================================================================================================================
# RED DE ESCAMAS
# =====================================================================================================================
def escamas(sp, ed):
    """Cada escama es UN punto fijo del cuerpo (s, t). Malla hexagonal: filas a t = ±0,5, ±1,5, ±2,5… px de la espina;
    en cada fila un corazón oscuro cada PASO px y, a medio camino entre dos corazones, un punto claro (el hilo de la
    red); cada fila va desplazada medio paso respecto de su vecina. Mapa DIRECTO: el punto se lleva a la pantalla y
    ocupa el píxel en el que cae. Todo lo que define al punto (zona, lado de la luz) se decide con SUS coordenadas de
    cuerpo, no con las del píxel, y no hay puntos a menos de MARGEN px del borde (ahí un punto entraría y saldría de
    la silueta). Devuelve {(ix, iy): (clase, zona, luz, fila, orden)}."""
    out = {}
    for fila in range(-int(sp.w) - 1, int(sp.w) + 1):                  # fila -1 → t = -0,5; fila 0 → t = +0,5 …
        t = fila + .5
        for clase, desfase in (("hilo", PASO / 2), ("ojo", 0.0)):      # los corazones se pintan los últimos: mandan
            s = (fila % 2) * PASO / 2 + desfase + .5; k = -1
            while s < sp.largo - PASO:
                s += PASO; k += 1
                i = min(sp.n, int(round(s / sp.largo * sp.n))); sx, sy, sa = sp.pts[i]; u = i / sp.n
                rr = B.perfil_b(u, sp.w)
                if rr - abs(t) < MARGEN: continue
                nx, ny = -math.sin(sa), math.cos(sa); luz = -(nx + ny) * t
                zn = zona(dict(u=u, t=t, rr=rr, luz=luz), ed)
                if zn in ("lomo", "flanco"):
                    out[(math.floor(sx + nx * t + 1e-4), math.floor(sy + ny * t + 1e-4))] = (clase, zn, luz > 0, fila, k)
    return out

def escamas_inverso(g, zn):
    """La MISMA malla muestreada al revés (píxel → cuerpo). Solo para medir el parpadeo: es lo que hacía B."""
    fila = math.floor(g["t"]); k = (math.floor(g["s"]) - (fila % 2) * (PASO // 2)) % PASO
    return ("ojo", zn, g["luz"] > 0, fila, 0) if k == 0 else ("hilo", zn, g["luz"] > 0, fila, 0) if k == PASO // 2 else None

def zona(g, ed):
    """Zona de un píxel del cuerpo: cabeza | destello | moflete | flanco | lomo."""
    u, rr = g["u"], g["rr"]; at = abs(g["t"]); borde = rr - at; v = at / max(rr, .01)
    if .14 < u < .26 and v > .5 and borde < 2.0: return "moflete"
    if u < .16 + .06 * v * v:                                         # la cabeza clara acaba en arco
        return "destello" if g["luz"] > 0 and .05 < u < .13 and .15 < v < .62 else "cabeza"
    if ed["u0"] < u < .84 and borde < ed["k0"] + (0 if u < .5 else (u - .5) / .3 * ed["k1"]): return "flanco"
    return "lomo"

# =====================================================================================================================
# ASAGI C
# =====================================================================================================================
def pez_c(L, x, y, rumbo, etapa="adulto", semilla=9, curva=0.0, fase=0.0, z=0.0, tumbado=0.0, chispa=None,
          tono="claro", metodo="directo", pintar=True):
    """Asagi C. 1) pez_b pinta sombra + pez B (así queda fijada la silueta aprobada). 2) cada píxel de esa silueta se
    repinta con la regla de color C. chispa: n.º de orden de la escama del lomo que destella (None = ninguna).
    tono: «claro» (C) o «konjo» (C2).
    Devuelve {(ix, iy): (tipo, color)}."""
    if pintar: B.pez_b(L, x, y, rumbo, etapa, "asagi", semilla, curva, fase, z, tumbado)
    mask = {}
    B.pez_b(L, x, y, rumbo, etapa, "asagi", semilla, curva, fase, z, tumbado,
            capa=lambda ix, iy, tipo, c: mask.__setitem__((ix, iy), tipo))
    sp = Espina(x, y, rumbo, etapa, curva, fase, z, tumbado); ed = EDAD[etapa]
    viejo = etapa == "viejo"; lomo = LOMO[tono]
    def tinte(c):                                                     # edad, noche y hundimiento: igual que pez_b
        if viejo: c = mix(B.gris(c, .40), M.VIEJO_GRIS, .10)
        c = mix(c, L.pal[1], L.noche * .45)
        return mix(c, L.pal[4], min(1, z ** 1.5) * .85)
    agua = L.pal[2]; red = escamas(sp, ed); out = {}
    for (ix, iy), tipo in mask.items():
        g = sp.en(ix + .5, iy + .5)
        if tipo == "cuerpo":
            assert g["d"] <= g["rr"] + 1e-6, "la espina recalculada no coincide con pez_b"
            u, v, d, rr = g["u"], g["t"] / max(g["rr"], .01), g["d"], g["rr"]
            zn = zona(g, ed); luz = g["luz"] > 0
            e = red.get((ix, iy)) if metodo == "directo" else escamas_inverso(g, zn)
            if zn == "cabeza":
                c = P["marfil"] if viejo else P["hielo"]
                if ed["pecas"] and B.hsh(math.floor(g["s"] * 2), math.floor(g["t"] * 2), 7) < .16 and .04 < u < .15 and abs(v) < .5: c = P["peca"]
            elif zn == "destello": c = P["nieve"]
            elif zn == "moflete": c = P["moflete"]
            else:
                if zn == "flanco": c = P["hi"]
                else:
                    c = lomo["luz"] if luz else lomo["viejo" if viejo else "sombra"]
                    if ed["palido"]: c = mix(c, P["hielo"], ed["palido"])
                if e:                                                   # una escama cae en este píxel
                    clase, ze, luz_e, fila, k = e
                    if ze == "flanco":
                        if clase == "ojo" and ed["k1"]: c = P["hi_osc"]    # también las escamas rojas tienen corazón
                    elif clase == "ojo": c = lomo["ojo_luz" if luz_e else "ojo"]
                    elif luz_e: c = P["nieve"] if (chispa is not None and k == chispa and fila in (-2, 1)) else lomo["hilo"]
            # volumen B, tal cual (borde de sombra, borde de luz). La franja oscura del lomo de B no se aplica: aquí
            # el lomo ya lo dibujan los corazones de las escamas y la franja los emborronaba.
            if rr > 1.2 and d > rr - .9 and g["luz"] < 0: c = mix(c, B.NEGRO, .22)
            if rr > 1.2 and d > rr - .9 and g["luz"] > .3: c = mix(c, B.BLANCO, .20)
            if tumbado > 0 and v > .30: c = mix(c, P["vientre"], .75 * min(1, tumbado * 1.5))
            c = tinte(c)
            if sp.e["ojos"] and tumbado < .5 and .07 < u < .15 and .55 < abs(v) < 1.0: c = tinte(M.OJO)
        elif tipo in ("cola_s", "cola_p"):
            f = g["tx"] / sp.cola
            if f < .30: c = mix(P["hi"], agua, .10)                       # la cola nace naranja…
            elif tipo == "cola_s": c = mix(LOMO["claro"]["hilo" if g["luz_cola"] > 0 else "luz"], agua, .20)
            else: c = mix(P["velo"], agua, .50)                           # …y acaba en un velo que deja ver el agua
            c = tinte(c)
        elif tipo == "aleta_s": c = tinte(P["hi"])                        # motoaka: la base de la pectoral, roja
        elif tipo == "aleta_p": c = tinte(mix(P["velo"], agua, .25 if g["luz"] > 0 else .40))   # la de la sombra, más agua
        else: c = tinte(mix(P["hi"], agua, .30))                          # muñón de aleta del joven
        out[(ix, iy)] = (tipo, c)
        if pintar: L.set(ix, iy, c)
    if viejo and z < .1 and pintar:                                       # barbillas (las de B, repintadas encima)
        for sg in (-1, 1):
            for k in ((1.6, 1.6), (2.4, 2.4)):
                L.set(x + math.cos(rumbo) * k[0] - math.sin(rumbo) * sg * k[1],
                      y + math.sin(rumbo) * k[0] + math.cos(rumbo) * sg * k[1], tinte(P["marfil"]))
    return out

# =====================================================================================================================
# SALIDAS
# =====================================================================================================================
def arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

def ficha(tono="claro", esc=8):
    """Mismo encuadre, tamaño y fondo que var-asagi-a/b.png (maqueta_b.par: Lienzo A 48×30, día, t=2, ×8)."""
    L = M.Lienzo(48, 30, "dia", t=2.0)
    pez_c(L, 32, 15, 0.0, "adulto", 9, curva=.3, fase=1.0, chispa=1, tono=tono)
    im = arte(L); return im.resize((im.width * esc, im.height * esc), Image.NEAREST)

def _vineta(etapa="adulto", pose=(32, 15, 0.0, .3, 1.0), momento="dia", chispa=None, tono="claro"):
    L = M.Lienzo(48, 30, momento, t=2.0); x, y, rumbo, curva, fase = pose
    px = pez_c(L, x, y, rumbo, etapa, 9, curva=curva, fase=fase, chispa=chispa, tono=tono)
    assert all(0 <= ix < 48 and 0 <= iy < 30 for ix, iy in px), "pez cortado en la viñeta"
    return arte(L)

def _estanque():
    """Los tres a tamaño de estanque (viñeta de 144×90 px de arte vista a ×2), con un kohaku B al lado para comparar."""
    L = M.Lienzo(144, 90, "dia", t=2.0)
    pez_c(L, 26, 24, math.radians(200), "joven", 9, curva=.5, fase=2.0)
    pez_c(L, 86, 30, math.radians(10), "adulto", 9, curva=-.35, fase=1.0, chispa=2)
    pez_c(L, 60, 66, math.radians(160), "viejo", 9, curva=.25, fase=.5)
    B.pez_b(L, 122, 62, math.radians(-40), "adulto", "kohaku", 4, curva=.4, fase=2.5)
    pez_c(L, 118, 16, math.radians(170), "adulto", 9, curva=.2, fase=3.0, tono="konjo")
    return arte(L)

def tira(esc=6):
    """Fila 1: edades. Fila 2: cuatro fotogramas de nado (la red no cambia de n.º de puntos; la chispa recorre el
    lomo). Fila 3: giros, atardecer y noche."""
    g = math.radians; q = math.pi / 2
    filas = [
        [("Joven (11 px): celeste, el rojo solo apunta", _vineta("joven", (30, 15, 0.0, .25, 1.2))),
         ("Adulto (22 px)", _vineta(chispa=1)),
         ("Viejo (25 px): más rojo, cabeza marfil", _vineta("viejo", (36, 15, 0.0, .25, 1.2))),
         ("A tamaño de estanque (con C2 y un kohaku B)", _estanque())],
        [("Nado %d/4%s" % (i + 1, " (la chispa avanza por el lomo)" if i == 0 else ""),
          _vineta(pose=(32, 15, 0.0, .3, 1.0 + i * q), chispa=i)) for i in range(4)],
        [("Girando (rumbo 40°)", _vineta(pose=(30, 22, g(40), -.5, 2.5), chispa=0)),
         ("Girando (rumbo 200°)", _vineta(pose=(12, 9, g(200), .5, .3), chispa=2)),
         ("Al atardecer", _vineta(momento="tarde", chispa=1)),
         ("De noche (casi quieto)", _vineta(pose=(32, 15, 0.0, .1, 1.0), momento="noche"))],
    ]
    tw, th, banda, sep = 48 * esc, 30 * esc, 18, 6
    im = Image.new("RGB", (4 * tw + 3 * sep, 3 * (th + banda) + 2 * sep), (16, 18, 28)); d = ImageDraw.Draw(im)
    fuente = ImageFont.load_default()
    for ruta in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/noto/NotoSans-Regular.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):      # la fuente por defecto de PIL no tiene á ni ñ
        if os.path.exists(ruta): fuente = ImageFont.truetype(ruta, 12); break
    for j, fila in enumerate(filas):
        for i, (titulo, t) in enumerate(fila):
            x0, y0 = i * (tw + sep), j * (th + banda + sep)
            im.paste(t.resize((tw, th), Image.NEAREST), (x0, y0 + banda)); d.text((x0 + 3, y0 + 2), titulo, fill=(205, 210, 225), font=fuente)
    return im

def parpadeo(n=12):
    """Cuánto «hierve» el cuerpo al nadar en el sitio (un ciclo de cola en n fotogramas, 3 rumbos). Compara el damero
    de B, la malla C muestreada al revés (píxel → cuerpo, como B) y la malla C con mapa directo (la que se entrega)."""
    def lum(c): return .30 * c[0] + .59 * c[1] + .11 * c[2]
    oscuros = set()
    for c in (LOMO["claro"]["ojo"], LOMO["claro"]["ojo_luz"], P["hi_osc"]): oscuros |= {c, mix(c, B.NEGRO, .22), mix(c, B.BLANCO, .20)}
    for rumbo in (0, 25, 45, 70):
        print("rumbo %d°" % rumbo); r = math.radians(rumbo); x, y = 24 + 10 * math.cos(r), 15 + 10 * math.sin(r)
        for metodo in ("B", "inverso", "directo"):
            fr = []
            for f in range(n + 1):
                L = M.Lienzo(48, 30, "dia", t=2.0); fase = 1.0 + 2 * math.pi * f / n
                if metodo == "B":
                    d = {}; B.pez_b(L, x, y, r, "adulto", "asagi", 9, curva=.3, fase=fase,
                                    capa=lambda ix, iy, tipo, c: d.__setitem__((ix, iy), (tipo, c)))
                else: d = pez_c(L, x, y, r, "adulto", 9, curva=.3, fase=fase, metodo=metodo, pintar=False)
                fr.append({k: v[1] for k, v in d.items() if v[0] == "cuerpo"})
            en = tot = 0
            for a, b in zip(fr, fr[1:]):
                com = [k for k in a if k in b]; en += sum(abs(lum(a[k]) - lum(b[k])) for k in com); tot += len(com)
            msg = "  %-8s cambio medio de luz por píxel y fotograma: %.1f" % (metodo, en / tot)
            if metodo != "B":
                pts = [{k for k, c in d.items() if c in oscuros} for d in fr]; saltos = 0
                for a, b in zip(pts, pts[1:]):
                    for u, w in ((a, b), (b, a)):
                        saltos += sum(1 for (px_, py_) in w if not any((px_ + i, py_ + j) in u for i in (-1, 0, 1) for j in (-1, 0, 1)))
                msg += " | escamas por fotograma: %d–%d | aparecen/desaparecen sin vecina: %.2f por fotograma" % (
                    min(map(len, pts)), max(map(len, pts)), saltos / n)
            print(msg)

FICHA_JSON = {
    "id": ID,
    "titulo": "Asagi",
    "c": ID + "-c.png",
    "c2": ID + "-c2.png",
    "tira": ID + "-tira.png",
    "cambio": "Lomo azul claro con las escamas ordenadas en panal (un punto añil por escama), cabeza blanca de hielo "
              "con mofletes rojos, aletas de base naranja y «llamas» naranjas que engordan hacia la cola; la cola nace "
              "naranja y acaba en velo. De joven es celeste y el rojo solo apunta; de viejo el rojo ha trepado y la "
              "cabeza es marfil con pecas (ver la tira). C2 es el mismo pez en oscuro: lomo añil con la red clara.",
    "porque": "A era un pez gris con dos rayas de contorno y B un damero apagado con la cabeza cuadrada. C usa azules "
              "limpios que se despegan del agua, las escamas se leen como escamas a tamaño real, el rojo va en cuatro "
              "acentos (mejillas, aletas, flancos traseros y arranque de la cola) en vez de un cerco, los mofletes le "
              "dan cara, y tiene luz propia: media espalda iluminada, destello en la frente y una chispa en el lomo.",
    "riesgo": "Tiene más contraste que B, así que cuando la cola se dobla se ve cómo las escamas se desplazan con el "
              "cuerpo (se mueven, no parpadean: medido, siempre hay entre 15 y 17 puntos y casi ninguno aparece o "
              "desaparece). Lleva bastante naranja: si se quiere más sobrio, la llama del flanco se adelgaza cambiando "
              "un número. A 11 px el joven es casi solo color: la red son 2 o 3 puntos.",
    "animacion": "Nada igual que el koi B. Las escamas son puntos pegados al cuerpo: acompañan la ondulación sin "
                 "encenderse ni apagarse. Cada pocos segundos una chispa blanca salta de escama en escama de la cabeza "
                 "a la cola (2 saltos por segundo), y al girar la mitad clara del lomo queda siempre hacia la luz.",
    "shader": "Todo son reglas sobre las coordenadas de cuerpo que el shader ya calcula para B (a lo largo, a lo ancho "
              "y distancia al borde): 5 zonas de color y unos 15 tonos fijos, sin texturas. La red es una malla fija "
              "de puntos del cuerpo que se llevan a la pantalla; para cada píxel basta comprobar los 6 puntos vecinos.",
}

if __name__ == "__main__":
    if "--parpadeo" in sys.argv: parpadeo(); sys.exit(0)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(AQUI, "../../../../../../../../docs/planes/koi-ab/c"))
    os.makedirs(out, exist_ok=True)
    ficha("claro").save(os.path.join(out, ID + "-c.png"))
    ficha("konjo").save(os.path.join(out, ID + "-c2.png"))
    tira().save(os.path.join(out, ID + "-tira.png"))
    with open(os.path.join(out, ID + ".json"), "w", encoding="utf-8") as fh:
        json.dump(FICHA_JSON, fh, ensure_ascii=False, indent=1); fh.write("\n")
    print("ok →", out)
