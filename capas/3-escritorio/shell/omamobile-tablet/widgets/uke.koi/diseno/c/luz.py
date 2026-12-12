#!/usr/bin/env python3
"""luz.py — REGLA COMÚN DE LUZ de la ronda C de uke.koi (módulo reutilizable: farolillos, fuegos, luna…).

    iluminar(L, cx, cy, radio, color, fuerza)

Se aplica AL FINAL, sobre lo ya pintado (agua, piedras, peces, nenúfares…); después se dibuja encima el emisor
(el farolillo, el estallido, el disco de la luna) para que su paleta quede intacta.

La regla, tal cual irá en el shader (un bucle sobre ≤ 4 luces por píxel de arte):

  1. d = distancia del píxel (x, y) al foco (cx, cy);  si d ≥ radio → no se toca.
  2. intensidad continua  k = (1 − d/radio)²                    (0 en el borde, 1 en el foco)
  3. se CUANTIZA en 3 escalones:   n = floor(3·k + ½ + (bayer(x, y) − ½)·ANCHO_TRAMA)   ∈ {0, 1, 2, 3}
     → bandas planas con una frontera tramada (Bayer 4×4 fijo en pantalla) entre escalón y escalón. Nada de degradado
       suave. Con ANCHO_TRAMA = 0,55 las bandas quedan (en d/radio): escalón 3 hasta ≈ 0,09 · escalón 2 hasta ≈ 0,29 ·
       escalón 1 hasta ≈ 0,59, cada frontera tramada ± 0,06–0,12; más allá de ≈ 0,73 no llega nada.
  4. mezcla   m = fuerza · n/3 · peso,   peso = PESO_BASE + PESO_LUM · luminancia(píxel)
     → los píxeles CLAROS (un koi blanco, un loto) reciben más que el agua oscura: el pez «se enciende» al pasar.
  5. píxel = mix(píxel, color, min(m, tope))

Es exactamente la fórmula y las constantes que usa `luna.py` (ANCHO_TRAMA .55, pesos .40 / 1.25, tope 1): llamar a
`iluminar()` sin más argumentos da el mismo resultado píxel a píxel.

Dos ajustes opcionales, pensados para las luces CÁLIDAS y fuertes (farolillos, fuegos), que la luna no necesita:

  · `borde`  — color del escalón más débil sobre el AGUA OSCURA. Mezclar azul noche con ámbar da pardo (el fallo de A
               y de B); pasando por un rojo-ciruela en el escalón 1 y un naranja en el 2 el halo se lee como LUZ.
               El escalón e usa mix(borde, color, (e−1)/2), o bien `borde` = (color del escalón 1, color del 2)
               para elegir los dos a mano (o los tres: escalones 1, 2 y 3). Los píxeles claros (luminancia > .35: peces, hojas, flores)
               toman siempre `color`, para que un koi blanco se vuelva crema dorado y no rosa.
  · `tope`   — mezcla máxima sobre los píxeles CLAROS (el agua oscura no tiene tope: tiene que poder arder en ámbar
               junto al farol); así un koi iluminado no pierde sus manchas debajo del color de la luz.
  · `realce` — ganancia G. Con ella, un píxel CLARO no se mezcla hacia el color de la luz sino hacia
               min(1, G · píxel × color) (con un 30 % del color de la luz): la luz MULTIPLICA el color de la cosa. Un koi blanco se vuelve blanco cálido
               y sus manchas rojas siguen rojas (más vivas), en vez de quedar todo él de color crema. Sin `realce`,
               mezcla simple (la regla base).
  · `pesos`  — (PESO_BASE, PESO_LUM) propios de esa luz.
  · `trama`  — ANCHO_TRAMA propio. Una luz fuerte con frontera ancha deja coronas «de sol con rayos» (lo que hacía
               parecer arañas a los faroles de B); las cálidas usan .35 → bandas más limpias.

Varias luces SUMAN (`iluminar_varias`): cada una se cuantiza por separado y se combinan como pantallas,
m = 1 − Π(1 − mᵢ), con el color promedio ponderado por mᵢ (y el tope de los píxeles claros se aplica también a la
suma). Donde se pisan dos charcos aparece un escalón más. Una fuente rica puede ser DOS luces en el mismo foco: un
núcleo pequeño y fuerte + un charco ancho y flojo (así se consiguen 5–6 escalones junto a un farol).

Los tramados dependen solo de (x, y) de pantalla, nunca del tiempo: si la luz parpadea cambian `fuerza` o `radio`
(las bandas respiran 1 px) pero el dibujo del tramado no «hierve».

Uso suelto:  python3 luz.py [DIR]  → DIR/luz-regla.png (los 3 escalones sobre agua de noche y franjas de prueba;
izquierda la regla base en frío, derecha una luz cálida con `borde` y `tope`).
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from maqueta import bayer, mix, hexc

ESCALONES = 3
ANCHO_TRAMA = .55                 # parte de cada escalón que se trama con el siguiente; el resto es banda limpia
PESO_BASE, PESO_LUM = .40, 1.25   # lo claro (peces, flores) recibe más luz que el agua oscura
TINTE_REALCE = .30                # con `realce`: parte de mezcla simple que se conserva (para que la hoja amarillee)
LUM_CLARO = (.20, .35)            # por debajo: agua oscura (usa `borde`, sin tope); por encima: cosa clara

def luminancia(c):
    return (.30 * c[0] + .59 * c[1] + .11 * c[2]) / 255.0

def escalon(d, radio, x, y, trama=None):
    """Escalón 0…3 de una luz de radio `radio` a distancia d, para el píxel de pantalla (x, y)."""
    if radio <= 0 or d >= radio: return 0
    k = (1 - d / radio) ** 2
    t = ANCHO_TRAMA if trama is None else trama
    return max(0, min(ESCALONES, int(math.floor(k * ESCALONES + .5 + (bayer(x, y) - .5) * t))))

def _c(c): return hexc(c) if isinstance(c, str) else c

class Luz:
    """Una luz: foco, radio, color y fuerza, más los ajustes opcionales (borde, tope, pesos, trama)."""
    def __init__(self, cx, cy, radio, color, fuerza, borde=None, tope=1.0, pesos=None, trama=None, realce=None):
        self.cx, self.cy, self.radio, self.fuerza, self.tope, self.trama = cx, cy, radio, fuerza, tope, trama
        self.realce = realce
        self.color = _c(color)
        if borde is None: self.rampa = (self.color,) * 3
        elif len(borde) == 2 and not isinstance(borde, str): self.rampa = (_c(borde[0]), _c(borde[1]), self.color)
        elif len(borde) == 3 and not isinstance(borde[0], (int, float)): self.rampa = tuple(_c(b) for b in borde)
        else: self.rampa = (_c(borde), mix(_c(borde), self.color, .5), self.color)
        # self.rampa = color hacia el que se mezcla el agua oscura en los escalones 1, 2, 3
        self.pb, self.pl = pesos or (PESO_BASE, PESO_LUM)
    def sobre(self, c, x, y):
        """(mezcla m, color hacia el que se mezcla, tope de ese píxel); m = 0 si la luz no llega a (x, y)."""
        e = escalon(math.hypot(x - self.cx, y - self.cy), self.radio, x, y, self.trama)
        if e == 0: return 0.0, self.color, 1.0
        lum = luminancia(c)
        claro = min(1.0, max(0.0, (lum - LUM_CLARO[0]) / (LUM_CLARO[1] - LUM_CLARO[0])))
        tope = 1.0 + (self.tope - 1.0) * claro
        m = min(self.fuerza * e / ESCALONES * (self.pb + self.pl * lum), tope)
        destino = self.color
        if self.realce:      # lo claro no se pinta del color de la luz: se MULTIPLICA por él (conserva sus manchas)
            destino = mix(tuple(min(255, round(c[i] * self.color[i] / 255.0 * self.realce)) for i in range(3)),
                          self.color, TINTE_REALCE)
        return m, mix(self.rampa[e - 1], destino, claro), tope

def iluminar_varias(L, luces):
    """Suma varias `Luz` sobre lo ya pintado en el lienzo L."""
    luces = [l for l in luces if l.radio > 0 and l.fuerza > 0]
    if not luces: return
    x0 = max(0, int(min(l.cx - l.radio for l in luces)) - 1); x1 = min(L.w - 1, int(max(l.cx + l.radio for l in luces)) + 1)
    y0 = max(0, int(min(l.cy - l.radio for l in luces)) - 1); y1 = min(L.h - 1, int(max(l.cy + l.radio for l in luces)) + 1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = L.px[y][x]; resto, acum, suma, tope = 1.0, [0.0, 0.0, 0.0], 0.0, 0.0
            for l in luces:
                m, col, tp = l.sobre(c, x, y)
                if m <= 0: continue
                resto *= 1 - m; suma += m; tope = max(tope, tp)
                for i in range(3): acum[i] += col[i] * m
            if suma > 0:
                L.px[y][x] = mix(c, tuple(a / suma for a in acum), min(1 - resto, tope))

def iluminar(L, cx, cy, radio, color, fuerza, borde=None, tope=1.0, pesos=None, trama=None, realce=None):
    """La regla común: mezcla hacia `color` (tupla RGB o '#rrggbb') lo ya pintado alrededor de (cx, cy)."""
    iluminar_varias(L, [Luz(cx, cy, radio, color, fuerza, borde, tope, pesos, trama, realce)])

if __name__ == "__main__":
    import maqueta as M
    from PIL import Image
    def prueba(**k):
        L = M.Lienzo(60, 30, "noche", t=2.0)
        for x in range(40, 58):                       # franjas de prueba: blanco, rojo, verde hoja, negro
            for y in range(3, 27):
                L.set(x, y, [hexc("#f1ebe0"), hexc("#d9432f"), hexc("#4f8a4a"), hexc("#2b2b33")][(y - 3) // 6 % 4])
        iluminar(L, 30, 15, 34, **k)
        im = Image.new("RGB", (L.w, L.h)); im.putdata([c for f in L.px for c in f]); return im
    im = Image.new("RGB", (121, 30), (16, 18, 28))
    im.paste(prueba(color="#bcd3f2", fuerza=.5), (0, 0))
    im.paste(prueba(color="#ffc864", fuerza=1.5, borde=("#a8344a", "#e8702a"), tope=.55, trama=.35), (61, 0))
    out = os.path.join(sys.argv[1] if len(sys.argv) > 1 else ".", "luz-regla.png")
    im.resize((im.width * 8, im.height * 8), Image.NEAREST).save(out); print(out)
