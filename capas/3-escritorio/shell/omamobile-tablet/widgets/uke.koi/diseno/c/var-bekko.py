#!/usr/bin/env python3
"""var-bekko.py — VERSIÓN C de la variedad BEKKO de uke.koi (ronda C, 6-dic-2026).

Idea: «tobi-ishi», piedras de paso. Sobre una piel de PORCELANA (nácar en el flanco que mira a la luz, marfil en el
lomo, crema en el flanco de sombra) van tres piedras negras bien separadas: una «piedra madre» grande en los hombros
y otras dos menores que alternan de lado; el pedúnculo queda limpio, igual que la cabeza. El negro también recibe
la luz: azulea en el flanco iluminado, como laca. Al joven las piedras aún le están saliendo (una negra y el resto
gris-azul, «bajo la piel»); el viejo tiene más, más grandes, y pecas de 1 px.

Cuerpo, cabeza, aletas, cola, volumen y sombra son los de la versión B aprobada: este fichero llama a
`maqueta_b.pez_b` TAL CUAL y solo le cambia, mientras dura la llamada, el patrón de la variedad (`patron_b`) y el
color de las aletas (`aletas_color`). Todo el dibujo está en coordenadas del cuerpo (u a lo largo, v a lo ancho):
se dobla con el pez. Lo único que mira a la pantalla es la luz (arriba-izquierda), como en el volumen de B.

Probado y descartado (para no repetirlo): motas pequeñas en fila (B: parecen botones); 5–6 piedras grandes (se funden
en una banda en zigzag: «vaca»); rayas negras en las pectorales (tejima: a 4 px parecen una muesca en la aleta);
borde de aguada gris-azul en cada piedra (emborrona y cierra los huecos); rubor rosa en las mejillas (2 px que se
leen como un píxel suelto); destello de 1–2 px dentro de la piedra madre (una mancha negra con un punto claro detrás
de la cabeza se lee como un ojo enorme).

Uso:  python3 var-bekko.py            → docs/planes/koi-ab/c/var-bekko-c.png, var-bekko-tira.png y var-bekko.json
      python3 var-bekko.py DIR        → lo mismo en DIR
"""
import sys, os, math, json
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw, ImageFont
import maqueta as M
import maqueta_extras as X          # noqa: F401  (misma base que A/B; aquí no hace falta ninguno de sus sprites)
import maqueta_b as B
from maqueta import hexc, mix, bayer

ID = "var-bekko"
SEMILLA = 11                                  # la misma que usaron A y B para el bekko (4 + su puesto en la lista)

# ---------------------------------------------------------------------------------------------------------------------
# PALETA. El negro y el crema son los de la paleta de siempre. Tonos nuevos y por qué:
#   marfil (luz)  — el crema #f4e3b5, con el volumen de B encima, daba un pez color arena. Ahora el crema es solo la
#                   SOMBRA del flanco y el lomo es marfil: la piel tiene 3 tonos propios + filo claro y canto oscuro
#                   de B (5 escalones donde había 1) y el pez es el objeto más luminoso del estanque.
#   nácar         — el flanco que mira a la luz (2 filas): casi blanco, piel mojada.
#   SUMI_LUZ      — laca: el negro que cae en el flanco de la luz (las mismas 2 filas del nácar) azulea. Con el filo
#                   de B encima, cada piedra tiene hasta 3 tonos y se curva con el lomo.
#   SUMI_HONDO    — negro «bajo la piel» (gris-azul): las piedras que al joven todavía no le han salido.
# Las tres bases son el mismo dibujo con otro gen de color de base (blanco, crema u oro de la tabla de genes).
# ---------------------------------------------------------------------------------------------------------------------
SUMI = M.COLOR["negro"]                       # #2b2b33
SUMI_LUZ = hexc("#4a5068")
SUMI_HONDO = hexc("#8088a0")
BASES = {   # nombre: (marfil = lomo, sombra de flanco, nácar)
    "crema":    (hexc("#fbf3dc"), M.COLOR["crema"], hexc("#fffdf6")),
    "blanca":   (hexc("#f8f5ee"), hexc("#e6e1d8"), hexc("#ffffff")),
    "amarilla": (hexc("#f8e58c"), hexc("#efcf5e"), hexc("#fff6c4")),
}

def h(semilla, k):
    """Hash 0..1 de (semilla, k): el shader usa su hs(seed, k)."""
    return B.hsh(semilla, k, 7)

def medidas(etapa):
    e = M.ETAPAS[etapa]
    return e["L"], {"joven": 2.2, "viejo": 4.6}.get(etapa, e["w"])

TALLAS = {   # radios en px de arte, de los hombros a la cola, SIN la piedra madre (que se intercala en el hueco 0 o 1)
    "joven":  (1.05, (.72, .66)),
    "adulto": (2.05, (1.50, 1.32)),
    "viejo":  (2.35, (1.65, 1.45, 1.25)),
}
U_FIN = {"joven": .80, "adulto": .82, "viejo": .86}
def piedras(semilla, etapa):
    """Lista de piedras (u, v, radio a lo largo en px, radio a lo ancho en px, tipo, fase de forma).
    tipo: 0 negra, 1 hundida (gris-azul). Regla (solo hashes de la semilla y una suma corrida):
      · una «piedra madre» grande casi sobre el lomo, en el 1.er o 2.º puesto, y detrás piedras cada vez menores
        pegadas al flanco, alternando SIEMPRE de lado (camino de piedras de paso);
      · el paso entre dos piedras seguidas es .85·(r1+r2)+1 px (+1,6 si una es la madre): como además van a lados
        distintos, queda ≥ 1 px de piel clara entre ellas por construcción y nunca se funden en una mancha;
      · la primera arranca detrás de la cabeza (u ≥ .235; si es la madre, un píxel más atrás para que no parezca un
        ojo); la que no cabe antes del pedúnculo no se pone, así el arranque de la cola queda limpio.
    Salen 3 piedras en el joven y el adulto, y 3 o 4 en el viejo."""
    Lg, w = medidas(etapa); r_madre, resto = TALLAS[etapa]; out = []
    lado = 1 if h(semilla, 0) < .5 else -1
    madre = 0 if h(semilla, 1) < .55 and etapa != "joven" else 1   # joven: la negra en medio (delante parecería un ojo)
    radios = list(resto); radios.insert(madre, r_madre)
    u = None
    for i, r in enumerate(radios):
        k = 10 + i * 6
        if i != madre: r += .2 * (h(semilla, k + 3) - .5) * (r / 1.3)
        g = .55 if etapa == "joven" else 1.0                   # el joven mide la mitad: huecos a escala
        if u is None: u = (.29 if i == madre else .235) + r / Lg
        else: u += (.85 * (r_ant + r) + (1.6 if madre in (i - 1, i) else 1.0) * g) / Lg
        if u > U_FIN[etapa]: break                             # no cabe antes del pedúnculo: no se pone
        uu = u + (h(semilla, k) - .5) * .5 / Lg
        if i == madre: v = lado * (.05 + .15 * h(semilla, k + 1))
        else:
            rr = B.perfil_b(uu, w); r = min(r, .62 * rr + .35)
            v = lado * min(.46 + .20 * h(semilla, k + 1), 1 - .78 * r / rr)   # nunca una astilla en el canto
        tipo = 1 if etapa == "joven" and i != madre else 0
        al = .13 * h(semilla, k + 4) if i == madre else (h(semilla, k + 4) - .5) * .22   # alargada (+) o ancha (−)
        out.append((uu, v, r * (1 + al), r * (1 - al), tipo, h(semilla, k + 5) * 6.283))
        lado = -lado; r_ant = r
    return out

def pecas(semilla):
    """Viejo: 3 pecas de 1 px (shimi, las motas negras que salen con la edad), fijas en el cuerpo."""
    return [(.27 + .58 * h(semilla, 60 + i * 2), (.5 + .35 * h(semilla, 61 + i * 2)) * (1 if i % 2 else -1)) for i in range(3)]

def patron_bekko(semilla, etapa, tono, pts):
    """Devuelve (f(u, v, largo, rr) → color, color base). pts[i] = (x, y, dirección) de la espina en u=i/n (el
    shader ya lo tiene): sirve para saber, en cada punto del cuerpo, hacia dónde cae la luz de arriba-izquierda."""
    luz, sombra, nacar = BASES[tono]
    ps = piedras(semilla, etapa); pk = pecas(semilla) if etapa == "viejo" else []
    n = len(pts) - 1
    def f(u, v, Lg, rr):
        i = min(n, max(0, int(round(u * n)))); sa = pts[i][2]
        nx, ny = v * rr * -math.sin(sa), v * rr * math.cos(sa)  # desplazamiento desde la espina, en pantalla
        # --- piedras (sumi): solo de los hombros hacia atrás; la cabeza, limpia
        if u > .235:
            for (su, sv, ra, rb, tipo, ph) in ps:
                a, b = (u - su) * Lg, (v - sv) * rr            # px de arte, en ejes del cuerpo
                th = math.atan2(b, a)                          # canto irregular: ±11 % y ±5 % del radio
                q = (a / ra) ** 2 + (b / rb) ** 2 - .11 * math.sin(3 * th + ph) - .05 * math.sin(5 * th + 2 * ph)
                if q < 1:
                    if tipo == 1: return SUMI_HONDO
                    if rr > 1.6 and (nx + ny) < -1.0: return SUMI_LUZ      # laca: el negro del flanco de la luz azulea
                    return SUMI
            for (su, sv) in pk:
                if abs((u - su) * Lg) < .5 and abs((v - sv) * rr) < .5: return SUMI
        # --- piel de porcelana: flanco a la luz (nácar), lomo (marfil), flanco a la sombra (crema)
        if rr > 1.6 and (nx + ny) < -1.0 and u > .10: return nacar
        if (nx + ny) > .9 and u > .14: return sombra
        return luz
    return f, luz

def espina(x, y, rumbo, etapa, curva, fase, z):
    """Puntos y direcciones de la espina, con la MISMA fórmula que pez_b (no dibuja nada)."""
    largo = M.ETAPAS[etapa]["L"] * (1 - .30 * z)
    n = max(6, int(largo * 3)); a = rumbo + math.pi; px_, py_ = x, y; out = []
    for i in range(n + 1):
        u = i / n; out.append((px_, py_, a))
        a += curva / n + math.sin(fase - u * 4.2) * .9 * u / n * (0 if z > .2 else 1) * (.5 if etapa == "viejo" else 1)
        px_ += math.cos(a) * largo / n; py_ += math.sin(a) * largo / n
    return out

def bekko_c(L, x, y, rumbo, etapa="adulto", semilla=11, curva=0.0, fase=0.0, z=0.0, tumbado=0.0, tono="crema"):
    """Pinta un bekko C en el lienzo L usando el pez B aprobado (cuerpo, cola, aletas, volumen, sombra)."""
    if etapa == "alevin": return B.pez_b(L, x, y, rumbo, "alevin", "bekko", semilla, curva, fase, z, tumbado)
    pat0, ale0 = B.patron_b, B.aletas_color
    pts = espina(x, y, rumbo, etapa, curva, fase, z)
    luz, sombra, _ = BASES[tono]
    def patron(variedad, sem, n):
        return patron_bekko(sem, etapa, tono, pts) if variedad == "bekko" else pat0(variedad, sem, n)
    def aletas(variedad, base, LL, b):
        if variedad != "bekko": return ale0(variedad, base, LL, b)
        return mix(luz, LL.pal[2], .12), mix(luz, LL.pal[2], .42)       # aletas claras, sin verdear
    B.patron_b, B.aletas_color = patron, aletas
    try: B.pez_b(L, x, y, rumbo, etapa, "bekko", semilla, curva, fase, z, tumbado)
    finally: B.patron_b, B.aletas_color = pat0, ale0

# ---------------------------------------------------------------------------------------------------------------------
# IMÁGENES
# ---------------------------------------------------------------------------------------------------------------------
def arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

def principal(tono="crema", semilla=SEMILLA):
    """Mismo encuadre que var-bekko-a/b.png: lienzo 48×30 de día (agua A, t=2), adulto en (32,15), ×8."""
    L = M.Lienzo(48, 30, "dia", t=2.0)
    bekko_c(L, 32, 15, 0.0, "adulto", semilla, curva=.3, fase=1.0, tono=tono)
    im = arte(L); return im.resize((im.width * 8, im.height * 8), Image.NEAREST)

def tira(esc=6):
    cw, ch, rot = 48, 30, 13
    def celda(fn, momento="dia", w=cw):
        L = M.Lienzo(w, ch, momento, t=2.0); fn(L); return arte(L)
    F = lambda **k: (lambda L: bekko_c(L, k.pop("x", 32), 15, 0.0, k.pop("etapa", "adulto"), k.pop("semilla", 11),
                                       curva=k.pop("curva", .3), fase=k.pop("fase", 1.0), **k))
    filas = [
        [("joven: las piedras aún le están saliendo", celda(F(etapa="joven", x=26))),
         ("adulto", celda(F())),
         ("viejo: piedras más grandes y pecas", celda(F(etapa="viejo", x=34, curva=.25, fase=1.2))),
         ("adulto de noche", celda(F(), "noche"))],
        [("otro pez (semilla 3)", celda(F(semilla=3))),
         ("otro (semilla 7)", celda(F(semilla=7))),
         ("otro (semilla 42)", celda(F(semilla=42))),
         ("otro (semilla 6)", celda(F(semilla=6)))],
        [("base crema (la de siempre)", celda(F())),
         ("base blanca", celda(F(tono="blanca"))),
         ("base amarilla", celda(F(tono="amarilla"))),
         ("amarilla, por la tarde", celda(F(tono="amarilla"), "tarde"))],
        [("nadando 1", celda(F(curva=.55, fase=0.0))),
         ("nadando 2", celda(F(curva=.55, fase=1.6))),
         ("nadando 3", celda(F(curva=.55, fase=3.2))),
         ("nadando 4", celda(F(curva=-.5, fase=4.8)))],
        [("bekko C", celda(F())),
         ("sanke (B)", celda(lambda L: B.pez_b(L, 32, 15, 0.0, "adulto", "sanke", 5, curva=.3, fase=1.0))),
         ("showa (B)", celda(lambda L: B.pez_b(L, 32, 15, 0.0, "adulto", "showa", 6, curva=.3, fase=1.0))),
         ("ogon (B)", celda(lambda L: B.pez_b(L, 32, 15, 0.0, "adulto", "ogon", 7, curva=.3, fase=1.0)))],
    ]
    cols = 4
    W_, H_ = cols * cw * esc + (cols - 1) * 2, len(filas) * (ch * esc + rot) + (len(filas) - 1) * 2
    im = Image.new("RGB", (W_, H_), (16, 18, 28)); d = ImageDraw.Draw(im)
    try: fnt = ImageFont.truetype("DejaVuSans.ttf", 10)
    except OSError: fnt = ImageFont.load_default()
    for j, fila in enumerate(filas):
        for i, (tit, a) in enumerate(fila):
            x0, y0 = i * (cw * esc + 2), j * (ch * esc + rot + 2)
            d.text((x0 + 4, y0 + 1), tit, fill=(200, 205, 220), font=fnt)
            im.paste(a.resize((a.width * esc, a.height * esc), Image.NEAREST), (x0, y0 + rot))
    return im

DATOS = {
    "id": ID,
    "titulo": "Bekko",
    "c": ID + "-c.png",
    "c2": None,
    "tira": ID + "-tira.png",
    "cambio": "Piel de porcelana (casi blanca donde le da la luz, crema en la sombra) con tres piedras negras bien "
              "separadas: una grande en el lomo y dos más pequeñas, una a cada lado, como piedras de paso. La cabeza "
              "y el arranque de la cola quedan limpios.",
    "porque": "A eran dos manchones que parecían agujeros y B cuatro puntitos en fila sobre un pez color arena. C es "
              "el pez más luminoso del estanque y sus piedras, de tamaños distintos, se ven de lejos: no tiene rojo "
              "como el sanke, no es oscuro como el showa y no es liso como el ogon. El negro azulea donde le da la "
              "luz, al joven las piedras aún le están saliendo (grises) y el viejo tiene más, más grandes, y pecas.",
    "riesgo": "A alguien puede recordarle a una vaca o a un dálmata. La base crema se ve ahora casi blanca (el crema "
              "queda solo en la sombra). Todos los bekko llevan una piedra grande y dos pequeñas: entre sí se "
              "distinguen menos que dos kohaku.",
    "animacion": "Las piedras van pintadas en el cuerpo y se doblan con él: la grande apenas se mueve y las de atrás "
                 "siguen el coleteo. La luz no gira con el pez: cuando vira, el brillo azulado pasa de unas piedras a otras.",
    "shader": "Es el mismo cálculo de manchas que ya existe: tres o cuatro óvalos de borde irregular por pez, sacados "
              "de su semilla, y una regla de tres tonos de piel según el lado de la luz. Sin texturas ni tramados; "
              "cuatro colores nuevos.",
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(AQUI, "../../../../../../../../docs/planes/koi-ab/c"))
    os.makedirs(out, exist_ok=True)
    principal().save(os.path.join(out, ID + "-c.png"))
    tira().save(os.path.join(out, ID + "-tira.png"))
    with open(os.path.join(out, ID + ".json"), "w", encoding="utf-8") as fh:
        json.dump(DATOS, fh, ensure_ascii=False, indent=1); fh.write("\n")
    print("ok →", out)
