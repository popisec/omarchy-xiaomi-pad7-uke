#!/usr/bin/env python3
"""luna.py — VERSIÓN C del reflejo de la luna de uke.koi (fichas `luna` y `luna-fases`), ronda C, 6-dic-2026.

Qué es: la luna REFLEJADA en el agua de noche, no una luna pegada encima. Reglas (todas geométricas o sprite pequeño):
  1. DISCO de 11 px = sprite ASCII de 11×11 con 5 tonos (luz, cuerpo, mares, limbo en sombra, terminador).
  2. FASE = máscara (terminador elíptico) sobre ese sprite; el borde de la sombra baja dos tonos (da bulto) y la
     luna fina se dibuja un pelo más gorda para que se lea. La parte oscura no se pinta: es agua.
  3. ONDA: cada 2 s una onda entra por el centro del disco y baja una fila cada ½ s. La fila por la que pasa es
     agua (queda un hilo de reflejo en el centro) y lo que hay debajo se corre 1 px. El casquete de arriba nunca
     se rompe —es lo que dice «luna»— y ½ s de cada 2 la luna se recompone entera.
  4. ESTELA: debajo, guiones horizontales cada vez más cortos y apagados (4 tonos), con una fila de agua por onda.
  5. LUZ QUE IMPACTA: `iluminar()` (regla común de `luz.py`, la misma de farolillos y fuegos) tiñe el agua en 3
     escalones tramados y aclara y enfría todo lo que pase cerca. Llena: radio 30, fuerza .78; cuarto: 20, .54;
     nueva: nada. Se aplica sobre lo ya pintado y DESPUÉS se pinta el reflejo; donde flota un nenúfar no hay reflejo.
  6. LUNA NUEVA: ni disco ni luz; se reflejan siete estrellas (la W de Casiopea y dos sueltas) que titilan.
Nada hierve: todo va con el reloj del agua (4 pasos/s) y los tramados son Bayer fijo en pantalla.

Uso (desde esta carpeta):  python3 luna.py   → docs/planes/koi-ab/c/{luna,luna-fases}-c.png, …-tira.png,
                                                luna-con-koi.png, luna.json, luna-fases.json
"""
import sys, os, math, json
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X          # (la versión A de la luna vive ahí: X.luna_fase)
import maqueta_b as B
from maqueta import hexc, mix, bayer

SALIDA = os.path.normpath(os.path.join(AQUI, *[".."] * 6, "docs", "planes", "koi-ab", "c"))

# =====================================================================================================================
# REGLA COMÚN DE LUZ: la de `luz.py` (módulo compartido de la ronda C; lo usan también farolillos y fuegos).
# Si `luz.py` no estuviera, vale esta copia de la misma regla (mismas constantes: trama .55, pesos .40 / 1.25).
# =====================================================================================================================
PESO_BASE, PESO_LUM = .40, 1.25
def luminancia(c): return (.30 * c[0] + .59 * c[1] + .11 * c[2]) / 255.0
try:
    from luz import iluminar
except ImportError:
    def iluminar(L, cx, cy, radio, color, fuerza, borde=None):
        """d < radio → k = (1−d/radio)²; escalón n = floor(3k + ½ + (bayer−½)·.55) ∈ 0…3;
        píxel = mix(píxel, color, fuerza·n/3·(.40 + 1.25·luminancia)). `borde`: color del escalón 1 sobre el agua
        oscura (el 2 es la mezcla de borde y color); los píxeles claros toman siempre `color`."""
        if radio <= 0 or fuerza <= 0: return
        rampa = (borde or color, mix(borde or color, color, .5), color)
        r = int(math.ceil(radio))
        for y in range(max(0, int(cy) - r - 1), min(L.h, int(cy) + r + 2)):
            for x in range(max(0, int(cx) - r - 1), min(L.w, int(cx) + r + 2)):
                d = math.hypot(x - cx, y - cy)
                if d >= radio: continue
                n = max(0, min(3, int(math.floor(3 * (1 - d / radio) ** 2 + .5 + (bayer(x, y) - .5) * .55))))
                if n == 0: continue
                c = L.px[y][x]; lum = luminancia(c); claro = min(1.0, max(0.0, (lum - .20) / .15))
                L.px[y][x] = mix(c, mix(rampa[n - 1], color, claro), min(1.0, fuerza * n / 3 * (PESO_BASE + PESO_LUM * lum)))

# =====================================================================================================================
# LA LUNA REFLEJADA
# =====================================================================================================================
LUZ_LUNA, LUZ_BORDE = hexc("#dce9ff"), hexc("#74a9f2")   # luz fría: casi blanca sobre las cosas, azul sobre el agua
P_LUNA = {"L": "#f7f9fd",         # luz (arriba-izquierda)
          "c": "#e3e9f2",         # cuerpo
          "m": "#b7c3d7",         # mares
          "s": "#cbd4e3"}         # limbo en sombra (abajo-derecha)
P_LUNA = {k: hexc(v) for k, v in P_LUNA.items()}
TERMINADOR = hexc("#a9b7ce")      # el borde de la sombra en cuartos y gibosas
RIZO = hexc("#a4bad9")            # hilo de reflejo que queda en la fila que la onda abre
ESTELA = [hexc(c) for c in ("#d3deee", "#a3b9d8", "#6f8fb8", "#4a6c9c")]   # de junto al disco a la punta

# Sprite del disco (11×11): un mar grande arriba-izquierda y uno suelto a la derecha, como la luna de verdad
# (dos manchas iguales parecían ojos); la mitad de abajo va lisa porque ahí manda la onda.
DISCO = ["...LLLcc...",
         ".LLLmLcccc.",
         ".LmmmLccms.",
         "LLmmmmccccs",
         "LmmLmmLcccs",
         "LcmLLcccccs",
         "ccccccccccs",
         "cccccccccss",
         ".ccccccsss.",
         ".cccccssss.",
         "...ccsss..."]
R_DISCO = 5
PERIODO = 4                       # filas entre onda y onda (y pasos de la animación del disco: corte en 0, 1, 2, entera)
CORRE_ESTELA = (1, -1, 2, -2)     # px que se corre cada tramo de la estela (con luna llena; menos con luna fina)

ESTRELLAS = [(-7, -3, 2), (-4, 0, 1), (-1, -2, 2), (2, 1, 1), (6, -2, 2),      # Casiopea (W); magnitud 2 = brillante
             (4, 6, 0), (-6, 5, 1)]                                               # dos sueltas
FINA = [(6, -3, 2), (7, 4, 1), (3, 8, 0)]     # con luna fina quedan tres, del lado oscuro (x se multiplica por el lado)
E_COL = [hexc("#5f7ea6"), hexc("#a9bedb"), hexc("#f1f5fb")]                      # magnitudes 0, 1, 2
E_BRAZO = hexc("#6f8db4")                                                        # cruz tenue al titilar

def iluminada(fase): return (1 - math.cos(fase * 2 * math.pi)) / 2          # 0 nueva … 1 llena (fase 0…1, .5 = llena)

def tajada(dy, paso):
    """La onda baja 1 fila cada 2 pasos del reloj del agua (2 filas/s). → (¿pasa la onda por esta fila?, tramo, fila en él)."""
    q = dy - paso // 2
    return q % PERIODO == 0, q // PERIODO, q % PERIODO

def luz_de_luna(fase):
    """(radio, fuerza) de la luz que echa la luna según la fase. Llena: más y más lejos; nueva: nada."""
    f = iluminada(fase)
    if f < .04: return 0, 0
    return 11 + 19 * f, .30 + .48 * f

def centro_luz(fase):
    """Desplazamiento horizontal del centro de la parte iluminada (para la estela y para el foco de la luz)."""
    if abs(fase - .5) < .01: return 0.0
    return (1 if fase < .5 else -1) * R_DISCO * (1 + math.cos(fase * 2 * math.pi)) / 2 * .85

def vaiven(t): return int(round(math.sin(t * .5)))                           # todo el reflejo se mece 1 px, despacio

def luz(L, cx, cy, fase=.5, t=0.0):
    """La luna ilumina lo ya pintado. Llamar ANTES de `reflejo`."""
    radio, fuerza = luz_de_luna(fase)
    iluminar(L, cx + vaiven(t) + centro_luz(fase), cy + 1, radio, LUZ_LUNA, fuerza, LUZ_BORDE)

def reflejo(L, cx, cy, fase=.5, t=0.0, tapa=None):
    """Pinta el reflejo (disco roto + estela, o estrellas). `tapa`: conjunto de (x, y) de lo que flota en la superficie
    (nenúfares, hojas): ahí no hay agua y por tanto no hay reflejo. Los peces van por debajo: el reflejo los tapa."""
    paso = int(math.floor(t * 4)); cx += vaiven(t)
    f = iluminada(fase); k = math.cos(fase * 2 * math.pi)
    def pon(x, y, c):
        if tapa and (int(x), int(y)) in tapa: return
        L.set(x, y, c)
    if f < .30: estrellas(cx, cy, paso, pon, fina=0 if f < .04 else (-1 if fase < .5 else 1))
    if f < .04: return
    engorde = .9 * max(0.0, 1 - 2 * f)                      # la luna fina se dibuja un pelo más gorda: se lee mejor
    # ---- disco: sprite × fase × onda (por filas)
    corte = (paso // 2) % PERIODO                           # fila por la que pasa ahora la onda: un solo corte (0, 1, 2)
    lado = 1 if (paso // 2 // PERIODO) % 2 else -1          # cada onda corre la mitad de abajo hacia un lado distinto
    if corte == PERIODO - 1: corte = 99                     # …y ½ s de cada 2 la luna se recompone entera
    for dy in range(-R_DISCO, R_DISCO + 1):
        fila = DISCO[dy + R_DISCO]
        corre = lado if dy > corte and corte <= 1 else 0    # con el corte ya muy abajo no se corre: colgaría un «pico»
        hw = len(fila.strip(".")) / 2.0 - .1; lim = k * hw - engorde
        for sx in range(-R_DISCO, R_DISCO + 1):
            ch = fila[sx + R_DISCO]
            if ch == ".": continue
            if abs(fase - .5) < .01: lit, borde = True, 9.0
            elif fase < .5: lit, borde = sx > lim, sx - lim          # creciente: iluminada a la derecha
            else: lit, borde = sx < -lim, -lim - sx                  # menguante: a la izquierda
            if not lit: continue
            c = P_LUNA[ch]
            if f > .3:                                               # terminador en dos tonos: da bulto
                if borde < 1.0: c = TERMINADOR
                elif borde < 2.0 and ch != "m": c = P_LUNA["s"]
            if dy == corte:
                # la onda parte el disco: fila de agua (se ve el agua iluminada); en el centro queda un hilo de
                # reflejo para que las dos mitades no parezcan piezas sueltas
                if abs(sx - lado) <= 2: pon(cx + sx, cy + dy, RIZO)
                continue
            pon(cx + sx + corre, cy + dy, c)
    # ---- estela: guiones finos que se acortan y se apagan hacia abajo (siempre separada del disco por 1 fila de agua)
    largo = int(round(3 + 9 * f)); x0 = centro_luz(fase); ancho0 = 1.0 + 3.4 * f
    for i in range(2, largo + 1):
        dy = R_DISCO + i; onda, tramo, r = tajada(dy, paso)
        if onda: continue                                            # agua entre guion y guion
        u = (i - 1) / float(largo); hwi = ancho0 * (1 - u) ** .7; ld = 1 if tramo % 2 else -1
        if r == 1: n, dx = int(round(hwi)), 0                                             # guion largo
        elif r == 2: n, dx = int(round(hwi * .6 - .2)), ld * (int(round(hwi * .5)) + paso % 2)   # medio, a un lado
        else: n, dx = int(round(hwi * .35 - .3)), -ld * int(round(hwi * .5))              # corto, al otro
        if n < 0: continue
        xc = int(round(x0 * (1 - .5 * u) + CORRE_ESTELA[tramo % 4] * (f if i > 3 else 0))) + dx
        tono = min(3, int(u * 4.6))
        for sx in range(-n, n + 1):
            pon(cx + xc + sx, cy + dy, ESTELA[min(3, tono + (1 if n >= 2 and abs(sx) == n else 0))])   # puntas un tono menos
    # ---- destellos sueltos a los lados de la estela (solo con bastante luna)
    if f > .6:
        for j, (gx, gy) in enumerate(((-7, 3), (7, 6), (-5, 9))):
            if (paso + j * 3) % 8 < 5: pon(cx + gx + (paso // 2 + j) % 2, cy + R_DISCO + gy, ESTELA[3 if j else 2])

def estrellas(cx, cy, paso, pon, fina=0):
    """Estrellas reflejadas: 1 px en 3 magnitudes; la onda las corre 1 px al pasar, las brillantes titilan con una
    cruz tenue y dejan un eco apagado 2 px más abajo (el reflejo estirado). fina: 0 = luna nueva (todas);
    ∓1 = luna fina, solo tres y del lado oscuro del disco."""
    lista = ESTRELLAS if not fina else [(ex * fina, ey, m) for ex, ey, m in FINA]
    for i, (ex, ey, mag) in enumerate(lista):
        x = cx + ex + (1 if tajada(ey, paso)[0] else 0); y = cy + ey
        tit = (paso + i * 3) % 8
        if mag == 2 and tit < 3:
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)): pon(x + ddx, y + ddy, E_BRAZO)
        if mag >= 1 and not tajada(ey + 2, paso)[0]: pon(cx + ex, y + 2, E_COL[0])
        pon(x, y, E_COL[mag if tit != 5 else max(0, mag - 1)])                     # un parpadeo corto

CANTO = .60
def canto(L, cosas, cx, cy, fase=.5, t=0.0):
    """EXTRA OPCIONAL (no es parte de la regla común): el CANTO de las cosas que mira a la luna se enciende un poco
    más. `cosas` = píxeles que son «cosa» (pez, hoja, piedra; no agua ni sombra); es canto el píxel de cosa cuyo vecino
    hacia la luna es agua, dentro del escalón 1 macizo (d < .59·radio).
    En el shader no hace falta mirar vecinos: cada forma ya calcula su borde del lado de la luz ambiente (la regla de
    «volumen»); es esa misma prueba con la dirección de la luna."""
    radio, fuerza = luz_de_luna(fase)
    if radio <= 0: return
    cx = cx + vaiven(t) + centro_luz(fase); cy = cy + 1
    for (x, y) in cosas:
        d = math.hypot(x - cx, y - cy)
        if d < 1 or d >= radio * .59: continue
        if (x + int(round((cx - x) / d)), y + int(round((cy - y) / d))) in cosas: continue
        c = L.px[y][x]
        L.px[y][x] = mix(c, LUZ_LUNA, min(.9, fuerza * CANTO * (PESO_BASE + PESO_LUM * luminancia(c))))

def luna_c(L, cx, cy, fase=.5, t=0.0, tapa=None):
    """Orden de pintado: (todo lo demás ya pintado) → luz → reflejo."""
    luz(L, cx, cy, fase, t); reflejo(L, cx, cy, fase, t, tapa)

# =====================================================================================================================
# IMÁGENES
# =====================================================================================================================
def arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

def ampliar(im, esc): return im.resize((im.width * esc, im.height * esc), Image.NEAREST)

def tira(titulos, w, h, esc, dibuja, sep=1):
    """Viñetas en fila con rótulo (como maqueta.hoja)."""
    n = len(titulos); im = Image.new("RGB", (n * w * esc + (n - 1) * sep * esc, h * esc + 16), (16, 18, 28))
    d = ImageDraw.Draw(im)
    for i, tit in enumerate(titulos):
        x = i * (w + sep) * esc
        im.paste(ampliar(arte(dibuja(i)), esc), (x, 16)); d.text((x + 4, 2), tit, fill=(200, 205, 220))
    return im

FASES6 = [("nueva", 0.0), ("creciente", .15), ("cuarto", .25), ("gibosa", .37), ("llena", .5), ("menguante", .78)]

def img_luna(t=2.5):
    """Mismo encuadre, tamaño y fondo que luna-a/b.png (maqueta_b.ELEMENTOS): recorte 30×26 ×8, agua A de noche, t=2."""
    L = M.Lienzo(30, 26, "noche", t=2.0); luna_c(L, 15, 10, .5, t); return L

def img_fases(t=2.5):
    """Mismo encuadre que luna-fases-a/b.png: 72×20 ×8, las mismas cuatro fases (.15 .32 .5 .72) cada 18 px."""
    L = M.Lienzo(72, 20, "noche", t=2.0)
    fs = list(enumerate((.15, .32, .5, .72)))
    for i, f in fs:
        # cada casilla de 18 px es una noche distinta: la luz de una luna no se deja pasar a la casilla de al lado
        # (en el estanque solo hay una luna; sin esto los cuatro halos se pisan y la tira entera queda velada)
        antes = [fila[:] for fila in L.px]
        luz(L, 9 + i * 18, 7, f, t)
        for y in range(L.h):
            for x in range(L.w):
                if not (i * 18 <= x < i * 18 + 18): L.px[y][x] = antes[y][x]
    for i, f in fs: reflejo(L, 9 + i * 18, 7, f, t)
    return L

def escena_koi(modo=1, t=2.5, fase=.5):
    """Un koi B, un nenúfar y unas piedras pasando junto al reflejo. modo 0: sin luz · 1: regla común · 2: + canto."""
    L = B.LienzoB(64, 44, "noche", t=2.0)
    agua = [fila[:] for fila in L.px]
    B.piedras_b(L, 7, 4)
    B.pez_b(L, 41, 8, math.radians(252), "adulto", "kohaku", 4, curva=.3, fase=1.0)
    B.pez_b(L, 21, 39, math.radians(170), "joven", "ogon", 2, curva=.3, fase=2.0)
    previo = [fila[:] for fila in L.px]
    M.nenufar(L, 11, 23, 7)
    es = lambda x, y, ref: L.px[y][x] != ref[y][x] and L.px[y][x] != L.pal[4]
    tapa = {(x, y) for y in range(L.h) for x in range(L.w) if es(x, y, previo)}       # el nenúfar flota: tapa el reflejo
    cosas = {(x, y) for y in range(L.h) for x in range(L.w) if es(x, y, agua)}
    if modo >= 1: luz(L, 26, 14, fase, t)
    if modo >= 2: canto(L, cosas, 26, 14, fase, t)
    reflejo(L, 26, 14, fase, t, tapa)
    return L

FICHAS = [
    {"id": "luna", "titulo": "Luna (reflejo)", "c": "luna-c.png", "c2": None, "tira": "luna-tira.png",
     "extra": "luna-con-koi.png",
     "cambio": "La luna deja de ser un disco pegado y pasa a ser su reflejo: un disco de 11 px con mares y volumen que una "
               "onda corta y desplaza, un camino de guiones de luz debajo y un halo azul que ilumina el agua y lo que pase cerca.",
     "porque": "A era un damero y B una bola blanca con cuatro rayitas: ninguna parecía estar en el agua ni daba luz. C se "
               "reconoce a la primera (redonda arriba, rota abajo, con su camino de luz), usa cinco tonos de luna y cuatro de "
               "estela en vez de uno o tres, y es la primera que ilumina: el agua se aclara en tres anillos y el koi, el "
               "nenúfar y las piedras se vuelven más claros y fríos por el lado de la luna (luna-con-koi.png).",
     "riesgo": "Es más grande (11 px en vez de 9) y con la estela y el halo es la protagonista de la noche. Muy cerca, la "
               "luz destiñe el rojo de los koi hacia rosa. El «canto» iluminado de la tercera viñeta de luna-con-koi.png es un "
               "extra opcional mío, fuera de la regla común de luz: si no gusta, se quita y queda la viñeta del centro.",
     "animacion": "Cada 2 segundos una onda entra por el centro del disco y baja una fila cada medio segundo: lo corta, corre "
                  "1 px la mitad de abajo y sigue por la estela moviendo los guiones; medio segundo de cada dos la luna se "
                  "recompone entera. Todo el reflejo se mece 1 px muy despacio; nada parpadea.",
     "shader": "Un sprite de 11×11 con 5 colores y reglas por fila (fila de corte = paso/2 mod 4, corrimiento de 1 px bajo "
               "el corte, guiones cuya anchura y tono dependen solo de la fila). La luz es la función común iluminar() —una "
               "distancia, un Bayer y una mezcla por píxel— aplicada antes de pintar el disco; donde flota un nenúfar no se "
               "pinta reflejo."},
    {"id": "luna-fases", "titulo": "Fases de la luna", "c": "luna-fases-c.png", "c2": None, "tira": "luna-fases-tira.png",
     "cambio": "El mismo reflejo siguiendo la luna real: la fase recorta el disco (con el borde de la sombra en dos tonos, "
               "que le da bulto), la estela y la luz encogen con la fase, la luna fina se dibuja un pelo más gorda y con luna "
               "nueva no hay disco ni luz: se reflejan siete estrellas (la W de Casiopea) que titilan.",
     "porque": "En A la creciente eran tres píxeles sueltos y en B un disco gris con un filo: se leía «bola». En C cada fase "
               "se distingue de un vistazo (creciente, cuarto, gibosa, llena, menguante), sigue siendo un reflejo roto por el "
               "agua y la noche cambia de verdad con la luna: la llena alumbra a 30 px, el cuarto a 20, la nueva nada y a "
               "cambio salen las estrellas.",
     "riesgo": "La parte oscura de la luna no se dibuja (en B era un disco gris): la gibosa se distingue de la llena menos "
               "que el cuarto o la creciente. En la imagen comparativa las cuatro lunas quedan apretadas (cada una alumbra "
               "solo su casilla); se ven mejor en la tira de seis.",
     "animacion": "Igual que la luna llena: la onda corta y desplaza la parte iluminada y mueve la estela. Las estrellas de "
                  "la luna nueva titilan (cruz tenue de vez en cuando) y la onda las corre 1 px al pasar.",
     "shader": "Sobre el sprite de la luna, una comparación por píxel con el terminador (x frente a cos(fase)·ancho de la "
               "fila); radio y fuerza de la luz, largo y ancho de la estela son rectas en función de la parte iluminada. Las "
               "estrellas son una lista fija de 7 puntos."},
]

def generar():
    os.makedirs(SALIDA, exist_ok=True)
    g = lambda nombre: os.path.join(SALIDA, nombre)
    ampliar(arte(img_luna()), 8).save(g("luna-c.png"))
    ampliar(arte(img_fases()), 8).save(g("luna-fases-c.png"))
    # animación: una onda completa (2 s) en 4 fotogramas de ½ s
    ts = [2.0, 2.5, 3.0, 3.5]
    tira(["la onda entra", "+0,5 s: baja", "+1 s: baja", "+1,5 s: luna entera"], 30, 26, 8,
         lambda i: img_luna(ts[i])).save(g("luna-tira.png"))
    def fase_i(i):
        L = M.Lienzo(30, 28, "noche", t=2.0 + i); luna_c(L, 15, 10, FASES6[i][1], 2.5); return L
    tira([n for n, _ in FASES6], 30, 28, 8, fase_i).save(g("luna-fases-tira.png"))
    tira(["sin luz (solo el reflejo)", "con luz (regla comun)", "con luz + canto que mira a la luna (extra)"], 64, 44, 8,
         escena_koi).save(g("luna-con-koi.png"))
    for ficha in FICHAS:
        with open(g(ficha["id"] + ".json"), "w", encoding="utf-8") as fh:
            json.dump(ficha, fh, ensure_ascii=False, indent=1); fh.write("\n")

if __name__ == "__main__":
    generar(); print("escrito en", SALIDA)
