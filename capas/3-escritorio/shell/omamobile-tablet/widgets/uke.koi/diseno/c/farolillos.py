#!/usr/bin/env python3
"""farolillos.py — VERSIÓN C de los farolillos de cumpleaños de uke.koi (id `farolillos`), ronda C, 6-dic-2026.

El dueño eligió la B (caja de papel con la luz dentro) y pidió: «las luces de fuentes más grandes, como los farolillos,
quiero que tengan impacto: que los píxeles de alrededor estén iluminados». C = la B con LUZ DE VERDAD:

  1. FAROL: sprite 7×7 (B: 4×4). Balsa de madera, cuatro postes, papel con la vela dentro (llama casi blanca →
     resplandor → papel de color → papel en sombra abajo-derecha). Tres papeles: naranja, coral y crema.
     `farolillos-c.png` = cenital estricto (como todo el estanque). `farolillos-c2.png` = el mismo farol dibujado
     «de pie» (tejadillo, cuerpo de papel, balsa): se reconoce antes como farolillo, pero es la única pieza del
     estanque que no estaría vista desde arriba.
  2. LUZ (regla común, `luz.py`), aplicada AL FINAL sobre lo ya pintado. Cada farol son DOS luces en el mismo foco:
       · vela   — radio 18, fuerte:  oro junto al papel → ámbar → naranja
       · charco — radio 26, floja:   teja → vino (la penumbra)
     Sumadas dan cinco escalones planos con fronteras tramadas (nada de degradado): oro, ámbar, naranja, teja, vino.
     El agua se tiñe y conserva su dibujo de ondas; los nenúfares se vuelven verde-amarillo por el lado del farol; un
     koi que pasa se enciende (blanco cálido, rojos más vivos: sobre lo claro la luz MULTIPLICA, no tapa). Varios
     faroles SUMAN. Al atardecer alumbran la mitad y de día solo queda un brillo corto junto al papel.
     Por qué no sale parda como en A y B: el azul noche mezclado con ámbar da marrón; aquí la penumbra tira a vino
     (rojo-ciruela) y el naranja solo aparece donde la mezcla ya es fuerte.
  3. REFLEJO TEMBLOROSO: bajo la balsa, guiones cálidos cada vez más cortos (oro → naranja → brasa) separados por
     filas de agua; el reloj del agua (4 pasos/s) los corre ±1 px por filas, y las puntas se encienden y apagan.
     Tres chispas sueltas saltan de sitio a los lados. Solo sobre agua: un nenúfar o un pez lo tapan.
  4. VELA: la llama tiene 3 estados (centro, ladeada, baja) que cambian ~3 veces por segundo con un hash, y la luz
     respira con ella (radios −1/0/+1 px). El farol cabecea 1 px muy despacio y deriva con el viento.
Nada hierve: los tramados son Bayer fijo en pantalla; con el tiempo solo cambian radios y desplazamientos enteros.

Uso (desde esta carpeta):  python3 farolillos.py   → docs/planes/koi-ab/c/farolillos-c.png, farolillos-c2.png,
                                                     farolillos-tira.png, luz-con-koi.png y farolillos.json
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

# =====================================================================================================================
# EL FAROL
# =====================================================================================================================
#   b balsa (madera oscura)   B canto claro de la balsa   m poste   t tejadillo
#   p papel   P papel en sombra (abajo-derecha)   n resplandor   N llama (casi blanco; se pinta según el estado)
MODELOS = {
    # cenital: se ve la balsa alrededor y, dentro de los cuatro postes, la caja de papel con la vela en el centro
    "cenital": dict(filas=[".bBBBb.",
                           "BmpppmB",
                           "BpnnnPb",
                           "BpnnnPb",
                           "BpnnnPb",
                           "bmPPPmb",
                           ".bbbbb."],
                    foco=(3, 3), llama=[[(3, 3)], [(2, 3)], [(3, 4)]]),
    # de pie: tejadillo, cuerpo de papel con la llama alargada, balsa
    "de-pie":  dict(filas=[".ttttt.",
                           "..mmm..",
                           ".pnnnP.",
                           ".pnnnP.",
                           ".pnnnP.",
                           ".mPPPm.",
                           "bBBBBBb"],
                    foco=(3, 3), llama=[[(3, 2), (3, 3)], [(2, 3), (3, 3)], [(3, 3), (3, 4)]]),
}
MADERA = {"b": "#4a2c1c", "B": "#7a4a26", "m": "#2e1a12", "t": "#8a4f24"}
PAPELES = {                                # papel, papel en sombra, resplandor, llama
    "naranja": {"p": "#f6a03a", "P": "#d9702a", "n": "#ffdf8a", "N": "#fffbe6"},
    "coral":   {"p": "#f47a6a", "P": "#cf4a56", "n": "#ffd0a0", "N": "#fff6e6"},
    "crema":   {"p": "#f8dc96", "P": "#e0a850", "n": "#fff4c4", "N": "#ffffff"},
}
# luz de cada papel:  vela = (color, (escalón 1, escalón 2))   charco = (color, (escalón 1, escalón 2))
LUCES = {
    "naranja": (("#ffdc80", ("#e8782a", "#ffb840")), ("#ffcf6a", ("#a8344a", "#c8503a"))),
    "coral":   (("#ffd296", ("#e8683a", "#ffa858")), ("#ffc07a", ("#a03060", "#c84858"))),
    "crema":   (("#ffe9a8", ("#e8862a", "#ffc450")), ("#ffe08a", ("#a83c40", "#cc6034"))),
}
VELA_R, VELA_F = 18, 1.6          # radio y fuerza de la vela
CHARCO_R, CHARCO_F = 26, 1.3      # radio y fuerza del charco
TOPE, TRAMA, REALCE = .80, .35, 1.5   # mezcla máxima sobre peces/flores; ancho de frontera tramada; ganancia sobre lo claro
DE_DIA = {"dia": .20, "tarde": .50, "noche": 1.0}     # cuánto alumbra según la hora (de día casi solo se ve el papel)
REFLEJO = [hexc(c) for c in ("#ffe9a0", "#ffc25a", "#f08a34", "#c8543a")]     # de junto a la balsa a la punta
# estela: (fila bajo la balsa, x inicial respecto al centro, largo, tono)
ESTELA = [(2, -2, 5, 0), (4, -1, 3, 1), (5, 1, 2, 1), (7, -2, 3, 2), (9, 0, 2, 3), (11, -1, 1, 3)]
CORRE = (1, 0, -1, 0)

def vela(t, semilla=0):
    """Estado de la llama 0, 1, 2 (cambia ~3 veces por segundo, sin patrón) y respiración de la luz −1/0/+1 px."""
    e = int(B.hsh(int(math.floor(t * 3)), semilla, 11) * 3) % 3
    return e, (0, -1, 1)[e]

def cabeceo(t, semilla=0): return int(round(.5 + .5 * math.sin(t * .6 + semilla * 2.1)))      # 0 o 1 px, muy despacio

def luces_farol(x, y, papel="naranja", t=0.0, semilla=0, modelo="cenital", hora=1.0):
    """Las dos `Luz` (vela y charco) de un farol cuya esquina superior izquierda es (x, y). hora: 1 de noche … .34 de día."""
    _, resp = vela(t, semilla); fx, fy = MODELOS[modelo]["foco"]
    cx, cy = x + fx, y + fy + cabeceo(t, semilla); (cv, bv), (cc, bc) = LUCES[papel]
    charco = max(0.0, (hora - .3) / .7)                     # de día no hay penumbra: solo el brillo de la vela
    return [Z.Luz(cx, cy, VELA_R + resp, cv, VELA_F * hora, borde=bv, tope=TOPE, trama=TRAMA, realce=REALCE),
            Z.Luz(cx, cy, CHARCO_R + resp, cc, CHARCO_F * charco, borde=bc, tope=TOPE, trama=TRAMA, realce=REALCE)]

def reflejo(L, x, y, t=0.0, semilla=0, es_agua=None, modelo="cenital"):
    """Estela temblorosa bajo la balsa. Solo sobre agua (no encima de un nenúfar ni del lomo de un pez)."""
    paso = int(math.floor(t * 4)); cx = x + MODELOS[modelo]["foco"][0]
    y0 = y + cabeceo(t, semilla) + len(MODELOS[modelo]["filas"]) - 1
    for n, (fila, x0, largo, tono) in enumerate(ESTELA):
        corre = CORRE[(fila + paso + semilla) % 4]
        if fila >= 7 and (paso + n + semilla) % 3 == 0: continue                    # las puntas se encienden y apagan
        for i in range(largo):
            px_, py_ = cx + x0 + i + corre, y0 + fila
            if es_agua is None or es_agua(px_, py_): L.set(px_, py_, REFLEJO[tono])
    for n in range(3):                                                              # chispas sueltas a los lados
        h = B.hsh(paso // 2, n + semilla * 7, 5)
        px_, py_ = cx + (-4, 4, -3)[n] + int(h * 3) - 1, y0 + 3 + n * 2 + int(h * 7) % 2
        if es_agua is None or es_agua(px_, py_): L.set(px_, py_, REFLEJO[2 + n % 2])

def farol(L, x, y, papel="naranja", t=0.0, semilla=0, modelo="cenital"):
    """Solo el sprite (va DESPUÉS de la luz, para que su paleta quede intacta)."""
    mod = MODELOS[modelo]; y += cabeceo(t, semilla); e, _ = vela(t, semilla)
    pal = dict(MADERA); pal.update(PAPELES[papel])
    for j, fila in enumerate(mod["filas"]):
        for i, ch in enumerate(fila):
            if ch != ".": L.set(x + i, y + j, hexc(pal[ch]))
    for (lx, ly) in mod["llama"][e]: L.set(x + lx, y + ly, hexc(pal["N"]))

def farolillos(L, lista, t=0.0, con_luz=True, modelo="cenital", momento="noche"):
    """lista = [(x, y, papel), …]. Orden: 1) luz sobre todo lo ya pintado, 2) reflejos, 3) faroles."""
    antes = [fila[:] for fila in L.px]; tonos = set(L.pal)
    es_agua = lambda px_, py_: 0 <= int(px_) < L.w and 0 <= int(py_) < L.h and antes[int(py_)][int(px_)] in tonos
    if con_luz:
        Z.iluminar_varias(L, [l for i, (x, y, p) in enumerate(lista)
                              for l in luces_farol(x, y, p, t, i, modelo, DE_DIA[momento])])
    for i, (x, y, p) in enumerate(lista): reflejo(L, x, y, t, i, es_agua, modelo)
    for i, (x, y, p) in enumerate(lista): farol(L, x, y, p, t, i, modelo)

# =====================================================================================================================
# IMÁGENES
# =====================================================================================================================
TRES = [(7, 2, "naranja"), (27, 11, "coral"), (46, 1, "crema")]       # mismos sitios que en A y B (centros ±2 px)

def escala(L, esc):
    im = B._arte(L); return im.resize((im.width * esc, im.height * esc), Image.NEAREST)

def principal(modelo="cenital", t=2.0):
    """Mismo recorte y fondo que farolillos-a/b.png: 60×30, noche, agua de A en t=2.0, ×8."""
    L = M.Lienzo(60, 30, "noche", t=t); farolillos(L, TRES, t, modelo=modelo); return escala(L, 8)

def fotograma(k, esc=6, momento="noche"):
    """Cuatro instantes (cada 0,5 s): un koi cruza por debajo, la vela baila, el reflejo tiembla, el farol cabecea."""
    t = 2.0 + k * .5
    L = M.Lienzo(60, 30, momento, t=t)
    B.pez_b(L, 22 + k * 8, 21 - k * 1.5, math.radians(-12), "adulto", "kohaku", 4, curva=.25, fase=1.0 + k * 1.6)
    M.nenufar(L, 53, 23, 5)
    farolillos(L, [(12 + k // 2, 4, "naranja"), (38 + (k + 1) // 2, 2, "coral")], t, momento=momento)
    return escala(L, esc)

def tira(esc=6):
    """Arriba y en medio: cuatro fotogramas de noche. Abajo: los mismos faroles al atardecer y de día."""
    w, h, tit = 60 * esc, 30 * esc, 14
    im = Image.new("RGB", (2 * w + esc, 3 * (h + tit) + 2 * esc), (16, 18, 28)); d = ImageDraw.Draw(im)
    vinetas = [("%d  noche  +%.1f s" % (k + 1, k * .5), k, "noche") for k in range(4)] + [("al atardecer", 1, "tarde"), ("de dia", 1, "dia")]
    for n, (titulo, k, momento) in enumerate(vinetas):
        x, y = (n % 2) * (w + esc), (n // 2) * (h + tit + esc)
        d.text((x + 3, y + 1), titulo, fill=(200, 205, 220)); im.paste(fotograma(k, esc, momento), (x, y + tit))
    return im

def con_koi(esc=8):
    """Un koi B y un nenúfar con loto junto a un farol, de noche: a la izquierda sin la luz, a la derecha con ella."""
    w, h, tit = 64, 40, 14
    im = Image.new("RGB", (2 * w * esc + esc, h * esc + tit), (16, 18, 28)); d = ImageDraw.Draw(im)
    for i, con in enumerate((False, True)):
        L = M.Lienzo(w, h, "noche", t=2.0); L.piedras(4, 3)
        B.pez_b(L, 21, 24, math.radians(200), "adulto", "kohaku", 4, curva=.45, fase=1.0)
        B.nenufar_b(L, 47, 13, 8, flor=True)
        B.pez_b(L, 52, 34, math.radians(170), "joven", "sanke", 5, curva=.3, fase=2.0)
        farolillos(L, [(26, 9, "naranja")], 2.0, con_luz=con)
        d.text((i * (w * esc + esc) + 3, 1), "sin luz (solo el farol)" if not con else "C: con la luz del farol", fill=(200, 205, 220))
        im.paste(escala(L, esc), (i * (w * esc + esc), tit))
    return im

TEXTO = {
    "id": "farolillos",
    "titulo": "Farolillos",
    "c": "farolillos-c.png",
    "c2": "farolillos-c2.png",
    "tira": "farolillos-tira.png",
    "extra": "luz-con-koi.png",
    "cambio": "El farolillo de B (caja de papel con la vela dentro), más grande y en tres colores de papel, y ahora "
              "ALUMBRA: oro junto al papel, naranja alrededor y una penumbra color vino más lejos. Tiñe el agua, "
              "los nenúfares y los peces que pasan, y deja un reflejo que tiembla debajo. C2 es el mismo farol "
              "dibujado «de pie», con tejadillo.",
    "porque": "En A el halo parecía tierra y en B un charco pardo de 5 píxeles. Aquí la luz llega a 18 píxeles en "
              "cinco escalones limpios y no sale parda, porque la penumbra tira a vino en vez de a marrón. Un koi "
              "que pasa se enciende sin perder sus manchas (mira luz-con-koi.png) y dos faroles juntos suman luz.",
    "riesgo": "Tres faroles encendidos tiñen de cálido buena parte del estanque de noche (es lo pedido, pero manda "
              "sobre todo lo demás). La penumbra vino puede parecer morada. C2 se reconoce mejor como farolillo, "
              "pero sería la única pieza del estanque que no está vista desde arriba.",
    "animacion": "La llama cambia entre tres posturas unas tres veces por segundo y la luz respira 1 píxel con ella; "
                 "el reflejo se corre a izquierda y derecha con el reloj del agua; el farol cabecea 1 píxel y deriva "
                 "despacio. Al atardecer alumbra la mitad y de día casi solo se ve el papel.",
    "shader": "El farol es un sprite de 7×7 con paleta. La luz es la función común iluminar() de luz.py (dos por "
              "farol: vela y charco): distancia al farol, tres escalones con tramado fijo y mezcla hacia el color. "
              "El reflejo son seis guiones con posiciones fijas que se corren 1 píxel según el reloj del agua.",
}

if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    principal().save(os.path.join(SALIDA, "farolillos-c.png"))
    principal("de-pie").save(os.path.join(SALIDA, "farolillos-c2.png"))
    tira().save(os.path.join(SALIDA, "farolillos-tira.png"))
    con_koi().save(os.path.join(SALIDA, "luz-con-koi.png"))
    with open(os.path.join(SALIDA, "farolillos.json"), "w", encoding="utf-8") as fh:
        json.dump(TEXTO, fh, ensure_ascii=False, indent=1)
    print("farolillos: ok →", SALIDA)
