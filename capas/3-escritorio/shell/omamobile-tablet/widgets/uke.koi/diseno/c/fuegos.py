#!/usr/bin/env python3
"""fuegos.py — VERSIÓN C de los fuegos artificiales de Nochevieja de uke.koi (id `fuegos`), ronda C, 6-dic-2026.

El dueño eligió la B (rayos continuos que caen un poco) y pidió que las luces grandes tengan IMPACTO: que iluminen lo
que tienen alrededor. C = la B, con vida (cada estallido nace, se abre, cae y se apaga) y con LUZ DE VERDAD:

  1. Lo que se ve es el REFLEJO en el agua (el cielo no sale): una fila de cada seis se corre 1 px con el reloj del
     agua (4 pasos/s) y los nenúfares y los peces lo tapan.
  2. TRES TIPOS, para que una tanda no sea tres copias de distinto color (la regla de dibujo es la misma: rayos desde
     un centro, con «hasta dónde llegan», «desde dónde están apagados» y «cuánto han caído» según la edad):
       · peonía (rosa)   — 12 rayos, largos y cortos alternos, punta encendida
       · palmera (oro)   — 8 rayos más largos que caen mucho, con una lágrima bajo cada punta y chisporroteo final
       · anillo (azul)   — aro de 12 chispas con una estrellita en el centro
  3. VIDA de un estallido a 8 fotogramas por segundo (edad k):
       0 subida    estela corta y pálida que llega al punto              (sin luz)
       1 fogonazo  estrella casi blanca + arranque de los rayos          LUZ 100 %
       2 se abre   rayos al 90 %, blancos junto al centro (como en B)    LUZ 60 %
       3 pleno     rayos enteros, centro ya hueco                        LUZ 32 %
       4 cae       solo las puntas, caídas                               LUZ 12 %
       5 ascuas    puntos sueltos de color apagado, más abajo            (sin luz)
       6 —         dos o tres ascuas; fin
  4. LUZ (regla común, `luz.py`), AL FINAL sobre lo ya pintado. Cada estallido echa dos luces de su color:
       · cercana  — foco en el estallido, radio 13 × su tamaño: tres escalones planos con frontera tramada
       · ambiente — todo el estanque por igual (radio «infinito»: sin bandas), floja
     De un fotograma a otro solo cambia la `fuerza` (100-60-32-12 %): las bandas no se mueven ni hierven; el estanque
     entero se enciende de rosa, de oro o de azul y se apaga en 4 fotogramas. Sobre el agua oscura, la luz floja
     toma el tono profundo del color (violeta, vino, añil) y solo la fuerte su tono vivo: al apagarse enrojece como
     un ascua en vez de volverse parda. Los peces y las flores (píxeles claros) recogen más luz que el agua.

Uso (desde esta carpeta):  python3 fuegos.py   → docs/planes/koi-ab/c/fuegos-c.png, fuegos-tira.png y fuegos.json
"""
import sys, os, math, json
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
import luz as Z
from maqueta import hexc, mix, bayer

SALIDA = os.path.normpath(os.path.join(AQUI, *[".."] * 6, "docs", "planes", "koi-ab", "c"))
FPS = 8
BLANCO = (255, 255, 255)

# color (el de B), claro (junto al centro), punta, ascua, luz que echa, (escalón 1, escalón 2) de la luz sobre agua
TIPOS = {
    "peonia":  dict(col="#f07fa4", claro="#ffe3ec", punta="#fff6d0", ascua="#a8507a", luz="#ff5c9c", borde=("#6a3aa8", "#c84aa0")),
    "palmera": dict(col="#f4d35e", claro="#fff6cc", punta="#ffffff", ascua="#c8803a", luz="#ffb040", borde=("#a8344a", "#e85a34")),
    "anillo":  dict(col="#6fc6e6", claro="#e2f6ff", punta="#ffffff", ascua="#3f7fb0", luz="#5cc0ff", borde=("#2f5ec8", "#3f96e8")),
}
LUZ_EDAD = {1: 1.0, 2: .60, 3: .32, 4: .12}       # cuánto ilumina en cada fotograma de vida
LUZ_FUERZA, LUZ_RADIO = .95, 13                   # luz cercana: fuerza en el fogonazo y radio = 13 × tamaño del estallido
AMBIENTE = .14                                    # luz de ambiente: todo el estanque, sin bandas (radio «infinito»)
TOPE, TRAMA = .50, .15

def _pon(L, x, y, c, paso, tapa):
    """Pinta un píxel del reflejo: una fila de cada seis se corre 1 px con la onda; lo que flota o nada lo tapa."""
    x, y = int(math.floor(x)), int(math.floor(y))
    if paso is not None and (y + paso) % 6 == 0: x += 1
    if tapa is not None and not tapa(x, y): return
    L.set(x, y, c)

ABRE  = {1: .45, 2: .90, 3: 1.0, 4: 1.06, 5: 1.10, 6: 1.12}        # hasta dónde llegan los rayos (× tamaño)
HUECO = {1: .00, 2: .00, 3: .45, 4: .76, 5: .86, 6: .92}           # desde dónde están ya apagados
CAE   = {1: .0, 2: .4, 3: 1.2, 4: 2.4, 5: 3.6, 6: 4.4}             # px que ha caído la punta (para tamaño 9)

def estallido(L, cx, cy, r, tipo="peonia", edad=3, paso=0, tapa=None):
    """Dibuja el estallido (el emisor) en su fotograma de vida `edad`. No ilumina: eso lo hace `luces_estallido`."""
    if edad < 0 or edad > 6: return
    T = {k: (hexc(v) if isinstance(v, str) else v) for k, v in TIPOS[tipo].items()}
    col, claro, punta, ascua = T["col"], T["claro"], T["punta"], T["ascua"]
    if edad <= 1: paso = None                                      # la subida y el fogonazo no se parten
    pon = lambda x, y, c: _pon(L, x, y, c, paso, tapa)
    sem = int(cx) * 7 + int(cy) * 13
    if edad == 0:                                                  # subida: estela corta que llega desde abajo
        for i in range(5):
            if i < 2 or i % 2 == 0: pon(cx, cy + 1 + i, mix(claro, L.pal[1], i / 6))
        return
    abre, hueco, cae = ABRE[edad], HUECO[edad], CAE[edad] * r / 9.0
    if tipo == "anillo":                                           # aro de chispas + una en el centro
        n = 8 if edad <= 2 else 12; rr = max(2.0, r * abre)
        for i in range(n):
            a = math.radians(i * 360 / n + 15)
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr * .75 + cae * .5
            if edad == 1: pon(cx + math.cos(a) * 1.5, cy + math.sin(a) * 1.5, claro)
            elif edad == 2: pon(x, y, punta)
            elif edad == 3: pon(x, y, claro if i % 3 == 0 else col)
            elif edad == 4 and (i + sem) % 3 != 0: pon(x, y, col if i % 2 else ascua)
            elif edad >= 5 and (i * 5 + sem + edad) % 4 == 0: pon(x, y, ascua)
        fijo = lambda x, y, c: _pon(L, x, y, c, None, tapa)       # el corazón es tan pequeño que la onda no lo parte
        if edad in (2, 3):                                         # corazón: estrellita en cruz
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): fijo(cx + dx, cy + dy, claro if edad == 2 else col)
        if edad <= 3: fijo(cx, cy, BLANCO if edad <= 2 else claro)
        return
    peonia = tipo == "peonia"
    n = 12 if peonia else 8
    for i in range(n):
        a = math.radians(i * 360 / n + (0 if peonia else 22.5))
        corto = peonia and i % 2 == 1                              # peonía: rayos largos y cortos alternos
        tam = r * (.62 if corto else 1.0 if peonia else 1.15)
        tiro = cae * (1.0 if peonia else 1.8)                      # la palmera llora
        h = hueco if (peonia or edad >= 4) else hueco * .45        # la palmera tarda más en vaciarse
        ult = None
        for s in range(1, int(round(tam * abre)) + 1):
            k = s / tam                                            # 0 centro … 1 punta a tamaño pleno
            if k < h: continue
            x = cx + math.cos(a) * s; y = cy + math.sin(a) * s * .75 + tiro * k * k
            if edad <= 3: c = claro if k < (.55 if edad <= 2 else .50 if not peonia else 0) else col
            elif edad == 4: c = col
            else:
                if B.hsh(i, s, sem + edad) > (.50 if edad == 5 else .25): continue
                c = ascua if edad == 5 else mix(ascua, L.pal[1], .4)
            pon(x, y, c); ult = (x, y)
        if not ult: continue
        if edad in (2, 3) and not corto: pon(ult[0], ult[1], punta)                                    # punta encendida
        if edad == 4: pon(ult[0], ult[1], punta if (i + sem) % 3 == 0 else ascua)
        if not peonia and edad in (3, 4): pon(ult[0], ult[1] + 2, col if edad == 3 else ascua)         # lágrima dorada
    if edad == 1:                                                  # fogonazo: estrella casi blanca
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, 1), (1, -1), (-1, -1)): pon(cx + dx, cy + dy, claro)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): pon(cx + dx, cy + dy, BLANCO)
    if edad == 2: pon(cx, cy, BLANCO)
    if edad == 3 and peonia: pon(cx, cy, col)                      # rescoldo en el centro
    if not peonia and edad in (4, 5):                              # chisporroteo de la palmera
        for j in range(5):
            h1, h2 = B.hsh(j, sem, edad), B.hsh(j, sem, edad + 9)
            pon(cx + (h1 - .5) * 2.0 * r, cy + (h2 - .2) * 1.5 * r + cae * .5, punta if j % 2 == 0 else col)

def rampa(tipo, k):
    """Color de la luz sobre AGUA OSCURA en cada escalón, según cuánta luz llega de verdad (m = mezcla sobre el agua):
    poca → tono profundo (violeta, vino, añil); media → tono vivo; mucha → el color de la luz. Así, al apagarse, la
    luz del estallido se enrojece como un ascua en vez de volverse parda o gris."""
    baja, media = TIPOS[tipo]["borde"]; alta = TIPOS[tipo]["luz"]
    m = [LUZ_FUERZA * k * e / 3 * (Z.PESO_BASE + Z.PESO_LUM * .13) for e in (1, 2, 3)]      # .13 = luminancia del agua de noche
    return tuple(baja if x < .22 else media if x < .45 else alta for x in m)

def luces_estallido(cx, cy, r, tipo, edad):
    """Las `Luz` que echa el estallido en ese fotograma: la cercana (3 escalones alrededor del estallido) y la de
    ambiente (todo el estanque por igual). Lista vacía si aún no ha estallado o ya se apagó."""
    k = LUZ_EDAD.get(edad)
    if not k: return []
    T = TIPOS[tipo]; baja = T["borde"][0]
    return [Z.Luz(cx, cy, LUZ_RADIO * r, T["luz"], LUZ_FUERZA * k, borde=rampa(tipo, k), tope=TOPE, trama=TRAMA),
            Z.Luz(cx, cy, 1e6, T["luz"], AMBIENTE * k * r / 9.0, borde=(baja, baja, baja), tope=TOPE)]

def fuegos(L, lista, t=0.0, con_luz=True):
    """lista = [(cx, cy, r, tipo, edad), …]. Orden: 1) la luz de todos sobre lo ya pintado, 2) los estallidos."""
    antes = [fila[:] for fila in L.px]; tonos = set(L.pal); paso = int(math.floor(t * 4))
    tapa = lambda x, y: 0 <= x < L.w and 0 <= y < L.h and antes[y][x] in tonos       # solo se refleja en agua libre
    if con_luz:
        Z.iluminar_varias(L, [l for (cx, cy, r, tp, ed) in lista for l in luces_estallido(cx, cy, r, tp, ed)])
    for (cx, cy, r, tp, ed) in lista: estallido(L, cx, cy, r, tp, ed, paso, tapa)

# =====================================================================================================================
# IMÁGENES
# =====================================================================================================================
SITIOS = [(16, 13, 9, "peonia"), (42, 19, 7, "palmera"), (48, 7, 5, "anillo")]      # los de A y B
NACE = [0, 3, 5]                                                                      # fotograma en que sale cada uno

def escala(L, esc):
    im = B._arte(L); return im.resize((im.width * esc, im.height * esc), Image.NEAREST)

def principal(t=2.0):
    """Mismo recorte y fondo que fuegos-a/b.png (60×30, noche, agua de A en t=2.0, ×8), con los tres abiertos como
    en A y B: la peonía y la palmera recién abiertas (iluminan al 60 %) y el anillo ya pleno (32 %)."""
    L = M.Lienzo(60, 30, "noche", t=t)
    fuegos(L, [(16, 13, 9, "peonia", 2), (42, 19, 7, "palmera", 2), (48, 7, 5, "anillo", 3)], t)
    return escala(L, 8)

def fotograma(K, esc=6):
    """Fotograma K de una tanda: con un koi y un nenúfar para ver cómo se encienden y se apagan."""
    t = 2.0 + K / FPS
    L = M.Lienzo(60, 30, "noche", t=t)
    B.pez_b(L, 22 + K * .5, 25, math.radians(-8), "adulto", "kohaku", 4, curva=.2, fase=1.0 + K * .6)
    M.nenufar(L, 31, 8, 5)
    fuegos(L, [(cx, cy, r, tp, K - NACE[i]) for i, (cx, cy, r, tp) in enumerate(SITIOS)], t)
    return escala(L, esc)

def tira(n=10, esc=5, cols=5):
    w, h, tit = 60 * esc, 30 * esc, 14; filas = (n + cols - 1) // cols
    im = Image.new("RGB", (cols * (w + esc) - esc, filas * (h + tit + esc) - esc), (16, 18, 28)); d = ImageDraw.Draw(im)
    for K in range(n):
        x, y = (K % cols) * (w + esc), (K // cols) * (h + tit + esc)
        d.text((x + 3, y + 1), "%d  %.2f s" % (K + 1, K / FPS), fill=(200, 205, 220)); im.paste(fotograma(K, esc), (x, y + tit))
    return im

TEXTO = {
    "id": "fuegos",
    "titulo": "Fuegos artificiales",
    "c": "fuegos-c.png",
    "c2": None,
    "tira": "fuegos-tira.png",
    "cambio": "Los fuegos de B, pero ahora cada estallido ilumina el estanque con su color (rosa, oro, azul): fuerte "
              "cerca, más flojo lejos, y se apaga en cuatro fotogramas. Además cada uno nace, se abre, cae y deja "
              "ascuas, y hay tres tipos: peonía, palmera y anillo.",
    "porque": "En A y en B los fuegos eran un dibujo pegado sobre agua negra. Aquí el agua, el koi y el nenúfar "
              "cambian de color con cada estallido: se nota que algo ha estallado encima del estanque. Los rayos "
              "siguen siendo los de B (limpios), con puntas encendidas y tres formas distintas.",
    "riesgo": "Es lo más llamativo del estanque: durante medio segundo todo se pone rosa o dorado. Solo ocurre diez "
              "minutos al año; si cansa, se baja la fuerza con un número. La luz dorada sobre el agua azul tira a "
              "teja, no a oro puro.",
    "animacion": "A 8 fotogramas por segundo: sube una estela, fogonazo blanco (el estanque entero se tiñe), se abren "
                 "los rayos, se vacía el centro, caen las puntas y quedan ascuas; un segundo en total. La luz dura "
                 "cuatro fotogramas (100, 60, 32 y 12 %) y los estallidos salen escalonados.",
    "shader": "Cada estallido son rayos desde un centro con tres números que dependen de su edad (alcance, hueco, "
              "caída); nada de texturas. La luz es la función común iluminar() de luz.py: distancia al centro, tres "
              "escalones con tramado fijo y mezcla hacia el color; de un fotograma a otro solo cambia la fuerza.",
}

if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    principal().save(os.path.join(SALIDA, "fuegos-c.png"))
    tira().save(os.path.join(SALIDA, "fuegos-tira.png"))
    with open(os.path.join(SALIDA, "fuegos.json"), "w", encoding="utf-8") as fh:
        json.dump(TEXTO, fh, ensure_ascii=False, indent=1)
    print("fuegos: ok →", SALIDA)
