#!/usr/bin/env python3
"""agua.py — VERSIÓN C del AGUA del estanque uke.koi (día, tarde y noche). Ronda C, 6-dic-2026.

Importa las versiones A (maqueta, maqueta_extras) y B (maqueta_b) y redefine SOLO el agua. Todo lo demás (peces,
nenúfar, piedras…) se pinta encima con las funciones ya aprobadas, sin tocarlas.

Idea: el agua son TRES CAPAS que se leen por separado, cada una con su regla geométrica (nada pintado a mano):
  1. FONDO — profundidad en 5 tonos LISOS (abismo, profundo, medio, claro, somero). Los bordes entre tonos no son
     damero Bayer: son «vetas» horizontales (ruido estirado, FIJO en pantalla) que dejan lengüetas de 2–6 px, como
     el agua dibujada a mano. El agua C no usa ni un píxel de tramado: el Bayer queda para lo translúcido de encima
     (sombras de pez, aletas), que así se lee mejor.
  2. LUZ — red de cáusticas (bordes de celdas de Worley de 9 px, retorcidas para que los hilos salgan curvos) SOLO en
     el agua somera, un tono por encima del agua de debajo, con nudos de «destello» donde se juntan tres celdas.
     Un hilo mide 4–8 px y cambia de dirección en cada nudo: no puede salir una diagonal larga. Solo de día.
  3. SUPERFICIE — rayitas horizontales en filas alternas, al tresbolillo: «ondas tenues» (un tono más que el agua)
     por todas partes, reflejos sueltos en las pozas, y un FOCO donde las rayas se alargan y se juntan: de tarde el
     sol bajo, roto en oro, arriba-izquierda; de noche el claro de luna alrededor de su reflejo. De día, además,
     chispas de sol (1 px → rayita → crucecita → se apaga).
Los tres momentos son EL MISMO sistema con otros números (tabla MODO) y otra paleta (los 5 tonos aprobados + 4
nuevos, tabla EXTRA): la transición por hora es una mezcla lineal de números y de paletas.

Qué se mueve (el agua avanza a 4 pasos por segundo; nada depende del tiempo salvo lo que se dice aquí):
  · las pozas derivan ~1 px por segundo: en cada paso cambian unos pocos píxeles sueltos de sus orillas, y cada píxel
    cambia una sola vez cuando le pasa la orilla por encima (no va y viene);
  · los nudos de la red giran en un circulito de 1,3 px cada 10–16 s: los hilos se mecen 1 px;
  · cada rayita tiene su reloj: nace corta, crece, dura 2–5 s y se apaga; las del foco «respiran» ±1 px;
  · cada chispa dura 7 pasos (1,75 s) y la siguiente de su casilla sale en otro sitio.
  Medido con hervor(): de un paso al siguiente cambia el 3,6 % de los píxeles de día (A 8,1 %, B 7,6 %).

Uso:  python3 agua.py [DIR]     (DIR por defecto: docs/planes/koi-ab/c del repositorio)
      → agua-dia-c.png, agua-tarde-c.png, agua-noche-c.png (80×40 ×8, mismo encuadre que A/B), agua-tira.png,
        agua-con-peces.png, agua-dia.json, agua-tarde.json, agua-noche.json
"""
import sys, os, math, json
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer
from maqueta_b import hsh

REF_W, REF_H = M.W, M.H            # el estanque de referencia (212×80); los recortes son ventanas de él

# ---------------------------------------------------------------------------------------------------------------------
# Números de cada momento (lo ÚNICO que cambia entre día, tarde y noche, además de la paleta)
#   red      fuerza de la red de cáusticas (0 = sin red)
#   ondas    densidad de ondas tenues (rayitas un tono más claras que el agua)
#   rayas    densidad de reflejos sueltos (rayitas de color «destello») en las pozas
#   chispas  probabilidad de chispa de sol por casilla de 14×10
#   calma    divisor de velocidad del fondo y de la red (la noche va a la mitad)
#   casilla  ancho de la casilla de las rayas (13 de noche: rayas más largas y más separadas)
#   reloj    pasos que dura cada «tic» de una raya (4 de noche: cada raya vive el doble)
#   foco     (x, y, radio x, radio y, fuerza, mínimo sobre agua honda) en fracciones del estanque, o None
# ---------------------------------------------------------------------------------------------------------------------
MODO = {
    "dia":   dict(red=1.00, ondas=0.30, rayas=0.10, chispas=0.85, calma=1.0, casilla=9,  reloj=2, foco=None),
    "tarde": dict(red=0.00, ondas=0.30, rayas=0.16, chispas=0.25, calma=1.3, casilla=9,  reloj=2, foco=(.26, .30, .36, .58, 1.0, 0.0)),
    "noche": dict(red=0.00, ondas=0.24, rayas=0.50, chispas=0.00, calma=2.0, casilla=13, reloj=4, foco=None),
}
LUNA = lambda x, y: (x / REF_W, y / REF_H, .17, .24, .70, .55)    # foco de noche alrededor del reflejo de la luna, si la hay
UMBRAL = (.27, .44, .60, .76)       # cortes de profundidad: abismo | profundo | medio | claro | somero
VETA = .050                         # cuánto empujan las vetas el borde de cada tono (≈ ±3 px de lengüeta)

# Tonos NUEVOS de cada momento (los cinco aprobados no se tocan): abismo, somero, luz, chispa.
#   abismo  un paso por debajo de «profundo» (hacia «fondo»): da hondura sin ensuciar
#   somero  un paso por encima de «claro»: el agua baja donde entra el sol
#   luz     el hilo de la cáustica sobre agua somera (a medio camino del destello)
#   chispa  el corazón de una chispa o de una raya de sol; es el único tono casi blanco y ocupa 1 px
EXTRA = {
    "dia":   [hexc(c) for c in ("#0f2b42", "#37859a", "#52a0b2", "#d2f0ee")],
    "tarde": [hexc(c) for c in ("#222640", "#8f6480", "#c07f78", "#ffe2a6")],
    "noche": [hexc(c) for c in ("#08141f", "#21465f", "#30597a", "#8fb0cc")],
}

def rampa(pal, extra):
    """Los 8 tonos del agua C, de hondo a brillante."""
    prof, med, cla, des, fon = pal; abi, som, luz, chi = extra
    return [abi, prof, med, cla, som, luz, des, chi]

def suave(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a))); return k * k * (3 - 2 * k)

def ruido(x, y, s):
    """Ruido de valor bilineal sobre rejilla entera (4 hashes). 0..1."""
    xi, yi = math.floor(x), math.floor(y); fx, fy = x - xi, y - yi
    fx = fx * fx * (3 - 2 * fx)
    a, b = hsh(xi, yi, s), hsh(xi + 1, yi, s); c, d = hsh(xi, yi + 1, s), hsh(xi + 1, yi + 1, s)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy

def profundidad(x, y, t):
    """Campo lento 0..1 (0 hondo, 1 somero): tres ondas sobre coordenadas retorcidas (pozas alargadas en horizontal,
    con orillas onduladas) más un ruido muy ancho que las hace desiguales: unas grandes, otras pequeñas, alguna se
    junta con la vecina. Sin el ruido salía un «cartón de huevos» regular. Deriva ~1 px/s."""
    xw = x + 6.0 * math.sin(y * .085 + t * .07) + 3.0 * math.sin(y * .21 + 1.3)
    yw = y + 3.0 * math.sin(x * .060 - t * .055)
    s = math.sin(xw * .085 + t * .12) + math.sin(yw * .21 - t * .10 + xw * .035) + .7 * math.sin((xw * .6 + yw) * .10 + t * .06)
    n = ruido((x + t * .55) / 46.0, (y - t * .2) / 26.0, 66)
    return .5 + s * .135 + (n - .5) * .32

def veta(x, y):
    """Ruido estirado en horizontal (rejilla 7×1,6 px), FIJO en pantalla: es el «tramado» del agua C. −1..1."""
    return ruido(x / 7.0 + hsh(0, math.floor(y / 1.6), 7) * 5, y / 1.6, 21) * 2 - 1

def red(x, y, t, cel=9.0):
    """Celdas de Worley: devuelve (F2−F1, F3−F1). Cada punto gira despacio en un circulito de 1,3 px."""
    x, y = x + 1.6 * math.sin(y * .55 + x * .13), y + 1.6 * math.sin(x * .50 - y * .11)   # hilos curvos, no panal
    gx, gy = math.floor(x / cel), math.floor(y / cel); d = []
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            cx, cy = gx + i, gy + j
            hx, hy, hp = hsh(cx, cy, 31), hsh(cx, cy, 32), hsh(cx, cy, 33)
            w = (.40 + .25 * hp) * t + hp * 6.283
            px = (cx + .18 + .64 * hx) * cel + math.cos(w) * 1.3
            py = (cy + .18 + .64 * hy) * cel + math.sin(w) * 1.3
            d.append(math.hypot(x - px, y - py))
    d.sort(); return d[1] - d[0], d[2] - d[0]

class LienzoC(B.LienzoB):
    """Lienzo con el agua C. Mantiene self.pal (los 5 tonos aprobados) para todo lo que se pinta encima."""
    def __init__(self, w=M.W, h=M.H, momento="dia", t=0.0, modo=None):
        self.modo = dict(MODO[momento]); self.modo.update(modo or {})
        self.pal0 = list(M.AGUA[momento]); self.extra = list(EXTRA[momento])
        self.paso = math.floor(t * 4)             # el agua avanza a 4 pasos por segundo
        super().__init__(w, h, momento, t)
    def tonos(self):
        """Rampa de 8 tonos. Si alguien tiñó self.pal (frío, calor, cargando: mix(c, col, k) igual para todos), los
        tonos nuevos reciben el mismo tinte; en el shader es una sola mezcla sobre la rampa entera."""
        if self.pal == self.pal0: return rampa(self.pal, self.extra)
        ex = []
        for c in self.extra:
            o = []
            for ch in range(3):
                a0, a1, b0, b1 = self.pal0[0][ch], self.pal0[2][ch], self.pal[0][ch], self.pal[2][ch]
                g = (b1 - b0) / (a1 - a0) if a1 != a0 else 1.0
                o.append(max(0, min(255, round(b0 + (c[ch] - a0) * g))))
            ex.append(tuple(o))
        return rampa(self.pal, ex)
    def es_agua(self, c): return c in self.tonos()

    def agua(self, x, y):
        m = self.modo; p = self.tonos(); n = self.paso
        t = n * .25 / m["calma"]
        # ---- 1. FONDO: profundidad en 5 tonos con bordes de veta ----
        v = profundidad(x, y, t) + .09 * self.sol(x, y)
        vv = v + veta(x, y) * VETA
        i = sum(1 for u in UMBRAL if vv > u)       # 0 abismo … 4 somero
        c = p[i]
        # ---- 2. LUZ: red de cáusticas en el agua somera ----
        if m["red"] > 0 and i >= 3:
            s = suave(UMBRAL[2], UMBRAL[3] + .06, v) * m["red"]
            d21, d31 = red(x + .5, y + .5, t)
            if d21 < .95 * s:
                c = p[i + 1]
                if d31 < 1.15 * s: c = p[6]                       # nudo: se juntan tres celdas
        # ---- 3. SUPERFICIE: ondas tenues, rayas de reflejo y chispas ----
        k = self.raya(x, y, n, v)
        if k == 1: c = p[min(i + 1, 5)]            # onda tenue: un tono más que el agua de debajo
        elif k == 4: c = p[5]
        elif k: c = p[6] if k == 2 else p[7]
        k = self.chispa(x, y, n, v)
        if k: c = p[6] if k == 1 else p[7]
        return c

    def sol(self, x, y):
        """Foco de luz sobre la superficie: de tarde, el sol bajo (óvalo grande arriba-izquierda, de donde viene la
        luz); de noche, el claro de luna alrededor de su reflejo (si hay luna). 0..1."""
        f = self.modo["foco"]
        if not f: return 0.0
        d = math.hypot((x - REF_W * f[0]) / (REF_W * f[2]), (y - REF_H * f[1]) / (REF_H * f[3]))
        return f[4] * (1 - suave(.15, 1.0, d))

    def raya(self, x, y, n, v):
        """Rayita horizontal en filas alternas, al tresbolillo (casillas de 9 px; 13 de noche: rayas más largas).
        0 nada · 1 onda tenue (un tono más que el agua) · 2 reflejo (destello) · 3 corazón (chispa) · 4 orla (luz)."""
        if y % 2: return 0
        m = self.modo; W = m["casilla"]; esc = W / 9.0
        xx = x + (W // 2) * ((y // 2) % 2); cx = xx // W; u = xx % W
        h = hsh(cx, y, 41); f = ((n + int(hsh(cx, y, 44) * 20 * m["reloj"])) // m["reloj"]) % 20   # reloj propio de cada raya
        luz = suave(UMBRAL[1], UMBRAL[3] + .10, v)
        # -- foco (sol bajo o luna): la raya es más larga cuanta más luz hay; el conjunto dibuja el camino de luz --
        b = self.sol(x, y) * suave(UMBRAL[1], UMBRAL[3], v)
        if m["foco"]: b = max(b, self.sol(x, y) * m["foco"][5])       # la luna brilla también sobre agua honda
        if b > .12 and h > .46 - .20 * b:                         # en el borde faltan más rayas que en el corazón
            largo = round(b * 5.0 * esc + (-1, 0, 1, 0)[(f // 2) % 4])   # respira ±1 px, cada raya a su compás
            c0 = int(W * .25 + hsh(cx, y, 43) * W * .5); x0 = c0 - largo // 2
            if largo >= 2 and x0 <= u < x0 + largo:
                if b < .60: return 4                              # orla del reflejo (tono «luz»)
                return 3 if (u == c0 and largo >= 4 and (f // 2) % 5 < 3) else 2
            return 0
        # -- reflejos sueltos y ondas tenues: nacen cortos, crecen y se apagan --
        brillo = m["rayas"] * luz
        if h < brillo: tipo = 2
        elif h < brillo + m["ondas"]: tipo = 1
        else: return 0
        vez = (n + int(hsh(cx, y, 44) * 20 * m["reloj"])) // (20 * m["reloj"])   # cada vida, en otro sitio de su casilla
        largo = int((2 + hsh(cx + 31 * vez, y, 42) * 3.99) * esc); x0 = int(hsh(cx + 31 * vez, y, 43) * (W - largo))
        vida = 8 if tipo == 2 else 10
        if f >= vida: return 0
        if f in (0, vida - 1): x0 += 1; largo -= 2                # nace y muere corta
        if not (x0 <= u < x0 + largo): return 0
        if tipo == 2 and largo >= 4 and u == x0 + largo // 2 and 2 <= f <= 5: return 3
        return tipo

    def chispa(self, x, y, n, v):
        """Chispa de sol: 1 px → rayita de 3 → crucecita con corazón claro → rayita → 1 px (7 pasos de cada 28).
        Como mucho una por casilla de 14×10, y solo sobre agua con luz. 0 nada · 1 destello · 2 corazón (chispa)."""
        prob = self.modo["chispas"]
        if prob <= 0: return 0
        cx, cy = x // 14, y // 10
        if hsh(cx, cy, 51) > prob: return 0
        ciclo = 28; k = n + 23 + int(hsh(cx, cy, 54) * ciclo); f = k % ciclo; vez = k // ciclo
        sx = cx * 14 + 1 + int(hsh(cx + 31 * vez, cy, 52) * 12); sy = cy * 10 + 1 + int(hsh(cx + 31 * vez, cy, 53) * 8)
        if profundidad(sx, sy, n * .25 / self.modo["calma"]) < UMBRAL[2]: return 0   # solo sobre agua con luz
        if f >= 7: return 0
        dx, dy = abs(x - sx), abs(y - sy)
        tam = (0, 1, 1, 2, 1, 1, 0)[f]
        if tam == 0: return 1 if dx + dy == 0 else 0
        if tam == 1: return (2 if dx == 0 else 1) if dy == 0 and dx <= 1 else 0
        return (2 if dx + dy == 0 else 1) if dx + dy <= 1 else 0

# ---------------------------------------------------------------------------------------------------------------------
# Imágenes
# ---------------------------------------------------------------------------------------------------------------------
def arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

def escala(im, k): return im.resize((im.width * k, im.height * k), Image.NEAREST)

def ficha(momento, t=2.0):
    """Mismo encuadre, tamaño y tiempo que maqueta_b.par() para agua-*: 80×40 px de arte ×8."""
    return escala(arte(LienzoC(80, 40, momento, t=t)), 8)

def tira(momento="dia", t0=2.0):
    """Arriba: 4 pasos SEGUIDOS (0,25 s cada uno) del mismo trozo de agua: deben parecerse mucho (movimiento suave).
    Abajo: el mismo trozo cada 2 s, para ver hacia dónde va (las pozas derivan, la red se mece, las chispas cambian)."""
    k, wv, hv, sep, rot = 4, 80, 40, 4, 14
    im = Image.new("RGB", (4 * wv * k + 3 * sep, 2 * (hv * k + rot) + sep), (16, 18, 28)); d = ImageDraw.Draw(im)
    for fila, (dt, txt) in enumerate(((.25, "paso %d  (+%s s)"), (2.0, "a los %d s%s"))):
        for i in range(4):
            x0, y0 = i * (wv * k + sep), fila * (hv * k + rot + sep)
            d.text((x0 + 3, y0 + 1), txt % ((i, ("%.2f" % (i * .25)).replace(".", ",")) if fila == 0 else (i * 2, "")), fill=(200, 205, 220))
            im.paste(escala(arte(LienzoC(wv, hv, momento, t=t0 + i * dt)), k), (x0, y0 + rot))
    return im

def huevos_sobre_c(L, cx, cy):
    """huevos_b solo pinta gelatina sobre los 4 tonos de agua de B: aquí se le dice cuáles son los de C."""
    p = L.tonos(); antes = {}
    for dy in range(-3, 6):
        for dx in range(-4, 7):
            c = L.get(cx + dx, cy + dy)
            if c in p and c not in L.pal[:4]: antes[(cx + dx, cy + dy)] = c; L.set(cx + dx, cy + dy, L.pal[2])
    B.huevos_b(L, cx, cy)
    for (x, y), c in antes.items():
        if L.get(x, y) == L.pal[2]: L.set(x, y, c)

def escena_c(momento="dia", t=3.0, w=M.W, h=M.H):
    """La escena completa de maqueta_b.escena('b') con el agua C debajo."""
    L = LienzoC(w, h, momento, t=t, modo=dict(foco=LUNA(70, 52)) if momento == "noche" else None); L.piedras()
    for xa in (38, 44, 130, 196): B.algas_b(L, xa, 72 if xa != 130 else 14, 7, xa)
    huevos_sobre_c(L, 143, 29)
    lento = .3 if momento == "noche" else 1.0
    B.pez_b(L, 60, 26, math.radians(200), "adulto", "kohaku", 4, curva=.5 * lento, fase=1.0)
    B.pez_b(L, 120, 56, math.radians(-15), "adulto", "ogon", 2, curva=-.4 * lento, fase=2.5)
    B.pez_b(L, 176, 44, math.radians(120), "viejo", "showa", 9, curva=.25, fase=.5)
    B.pez_b(L, 88, 66, math.radians(160), "joven", "sanke", 5, curva=.6, fase=2.0)
    for i, (dx, dy) in enumerate([(0, 0), (5, 3), (-3, 5), (7, -2)]):
        B.pez_b(L, 28 + dx, 58 + dy, math.radians(30 + i * 9), "alevin", ["kohaku", "ogon", "bekko", "kohaku"][i], i, fase=i)
    B.nenufar_b(L, 158, 24, 8, flor=True); M.nenufar(L, 22, 16, 5)
    if momento != "noche":
        M.pienso(L, [(96, 30), (99, 33), (93, 34), (101, 29)]); M.onda(L, 97, 31, 9, .8); M.onda(L, 97, 31, 5, .5)
    else:
        B.luna_b(L, 70, 52)
    L.set(184, 34, M.BURBUJA); L.set(183, 31, M.BURBUJA)
    B.camino_b(L, 5)
    return L

def con_peces():
    """Las tres aguas con la escena B encima (koi, nenúfar, piedras, algas…), una debajo de otra, ×5."""
    im = Image.new("RGB", (M.W * 5, M.H * 5 * 3 + 8), (16, 18, 28))
    for k, m in enumerate(("dia", "tarde", "noche")):
        im.paste(escala(arte(escena_c(m)), 5), (0, k * (M.H * 5 + 4)))
    return im

def hervor(clase, momento="dia", pasos=8, **kw):
    """Medida de «hervor»: % de píxeles de arte que cambian de color de un paso al siguiente (media)."""
    ant = None; tot = 0
    for k in range(pasos + 1):
        px = clase(80, 40, momento, t=2.0 + k * .25, **kw).px
        if ant is not None: tot += sum(1 for y in range(40) for x in range(80) if px[y][x] != ant[y][x])
        ant = px
    return 100.0 * tot / (pasos * 80 * 40)

FICHAS = {
 "agua-dia": dict(titulo="Agua de día", tira="agua-tira.png",
  cambio="El agua pasa a tener cinco tonos lisos, de un hondo casi negro a pozas turquesa, con las orillas rotas en "
         "vetas horizontales en vez de cuadritos. En las pozas claras se ve una red fina de luz de sol y, de vez en "
         "cuando, una chispa blanca.",
  porque="A era arenosa y con rayas; B, limpia pero plana. C tiene fondo (zonas hondas, oscuras y quietas) y tiene luz "
         "(pozas que brillan con la red del sol y chispas), así que se reconoce como agua de estanque al primer "
         "vistazo. Y como ya no hay cuadritos debajo, los peces y sus sombras se ven más nítidos.",
  riesgo="Las pozas claras son más llamativas que antes: si un pez blanco pasa justo por encima de una, contrasta algo "
         "menos que sobre el agua honda. Las vetas horizontales pueden recordar a un degradado «a capas».",
  animacion="Todo va despacio y a 4 pasos por segundo: las pozas derivan más o menos 1 píxel por segundo, los hilos de "
            "la red se mecen 1 píxel y cada chispa nace, crece a una crucecita y se apaga en menos de 2 segundos. De un "
            "paso al siguiente cambia el 3,6 % de los píxeles (en A el 8,1 % y en B el 7,6 %).",
  shader="Tres reglas por píxel: una suma de ondas más un ruido ancho da la profundidad (5 tonos); un ruido estirado y "
         "fijo en pantalla rompe las orillas; la red son bordes de celdas (9 vecinas) y solo se calcula en el agua "
         "somera. Rayitas y chispas salen de una tabla de casillas con un número al azar por casilla: sin texturas."),
 "agua-tarde": dict(titulo="Agua de tarde", tira=None,
  cambio="El mismo agua en añil y malva, con pozas rosadas, y el sol bajo reflejado arriba a la izquierda: un camino de "
         "rayitas doradas, más largas y juntas en el centro y sueltas y de color salmón en los bordes.",
  porque="En A y en B la tarde era el agua de día pintada de morado con cuatro motas naranjas. En C se nota la hora: "
         "hay un lado por donde entra la luz, el oro se concentra allí y el resto del estanque queda en sombra fresca. "
         "Es la más distinta de las tres y la que más ambiente da.",
  riesgo="El camino dorado es lo más vistoso de toda el agua: un koi naranja o dorado que lo cruce compite con él un "
         "momento. Si resulta demasiado, se baja su fuerza con un solo número (o se deja solo en las pozas).",
  animacion="Cada rayita dorada «respira»: se alarga y se acorta 1 píxel cada segundo, cada una a su compás, y el corazón "
            "claro se enciende y se apaga. El conjunto titila sin moverse de sitio; las pozas derivan aún más despacio "
            "que de día.",
  shader="El mismo código que de día con otros números: sin red, y un «foco» (un óvalo fijo arriba-izquierda) que alarga "
         "las rayitas según la luz. El paso de día a tarde es una mezcla lineal de la paleta y de esos números."),
 "agua-noche": dict(titulo="Agua de noche", tira=None,
  cambio="Agua azul muy oscura en cinco tonos, casi negra en lo hondo, sin red de sol; solo unas pocas rayas largas de "
         "plata que aparecen y se van despacio en las pozas. Si hay luna, las rayas se juntan alrededor de su reflejo.",
  porque="A tenía de noche los mismos brillos que de día (sin sentido) y B se quedó vacía. C es tranquila pero no "
         "muerta: se nota la hondura y hay un brillo frío y lento que dice «noche con algo de luz». Con la luna "
         "encima forma un claro de luna de verdad.",
  riesgo="Sigue siendo la más sobria de las tres, a propósito. En una noche sin luna puede saber a poco; se podría "
         "añadir el reflejo de alguna estrella, pero el diseño lo reserva para la luna nueva.",
  animacion="Todo a la mitad de velocidad que de día: las pozas casi no se mueven y cada raya de plata dura unos 8 "
            "segundos (nace corta, se estira, se apaga). De un paso al siguiente cambia el 1,4 % de los píxeles.",
  shader="El mismo código con la red apagada, rayas más largas (casillas de 13 en vez de 9) y reloj más lento. El claro "
         "de luna es el mismo «foco» de la tarde, pequeño y centrado donde el shader ya pinta el reflejo de la luna."),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(AQUI, "../../../../../../../../docs/planes/koi-ab/c"))
    os.makedirs(out, exist_ok=True)
    for m in ("dia", "tarde", "noche"): ficha(m).save(os.path.join(out, "agua-%s-c.png" % m))
    tira().save(os.path.join(out, "agua-tira.png"))
    con_peces().save(os.path.join(out, "agua-con-peces.png"))
    for ident, f in FICHAS.items():
        datos = {"id": ident, "titulo": f["titulo"], "c": ident + "-c.png", "c2": None, "tira": f["tira"],
                 "cambio": f["cambio"], "porque": f["porque"], "riesgo": f["riesgo"], "animacion": f["animacion"], "shader": f["shader"]}
        with open(os.path.join(out, ident + ".json"), "w", encoding="utf-8") as fh:
            json.dump(datos, fh, ensure_ascii=False, indent=1); fh.write("\n")
    for m in ("dia", "tarde", "noche"):
        print("hervor %-5s  A %.1f %%  B %.1f %%  C %.1f %%" % (m, hervor(M.Lienzo, m), hervor(B.LienzoB, m), hervor(LienzoC, m)))
