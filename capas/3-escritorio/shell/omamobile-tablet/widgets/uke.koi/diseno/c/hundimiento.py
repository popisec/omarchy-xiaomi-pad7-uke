#!/usr/bin/env python3
"""hundimiento.py — RONDA C del elemento «hundimiento» (la despedida del koi viejo) de uke.koi.

Usa tal cual la base aprobada: cuerpo, cabeza, aletas y cola B del koi viejo (perfil_b, patron_b, aletas_color de
maqueta_b), sombra del pez, onda, burbuja y nenúfar de A, loto B. En reposo (z=0, sin vuelco) `koi_c` pinta
EXACTAMENTE los mismos píxeles que `maqueta_b.pez_b`: se comprueba al ejecutar.

Qué cambia respecto de A y B (resumen llano en docs/planes/koi-ab/c/hundimiento.json):
  1. El vuelco es una rotación de verdad: el cuerpo es un cilindro que gira 55° (nunca panza arriba). El dibujo del
     lomo se desliza hacia un borde y por el otro asoma el vientre crema; un ojo se va debajo y el otro acaba en
     mitad de la cabeza y se CIERRA en un arquito (dormido); aparecen el arco de la agalla, la dorsal de carpa, las
     ventrales y una pectoral de perfil, y la cola se despliega en abanico.
  2. La profundidad no es «más oscuro y con agujeros»: es agua ENCIMA. El color pierde primero el rojo y se vela hacia
     el azul del estanque en 5 escalones fijos (`hondo`), los destellos de la superficie y el anillo pasan por
     delante, la sombra se le junta hasta quedar a 1 px (como la de las piedras) y el pez acaba siendo una silueta
     azul pálida posada en el fondo, que se apaga en 3 escalones. Nada se deshace en tramado.
  3. Las burbujas suben HACIA quien mira (vista cenital): 1 px tenue, 1 px claro, 2 px con brillo, y revientan en un
     anillito. Los anillos tienen luz (cresta clara y un toque de sol arriba-izquierda) y se apagan partiéndose en
     arcos, no en motas.
  4. Cierre: la última burbuja revienta en la onda final doble, de su centro brota un capullo que se abre en loto
     sobre una hojita, y el koi más cercano se acerca a mirar.

Tiempos (segundos; todo sale de `estado(t)` y de las constantes T_*):
   0,0– 3,0  quieto en la superficie: la cola se rinde en 1,5 s; sol en el lomo mojado (titila a 4 pasos/s) y una
             ondita que lo rodea y late despacio; a 2,2 s un suspiro (una burbuja)
   3,0– 5,0  se tumba (vuelco 0→1 suavizado); la ondita se aleja; a 4,4 s cierra el ojo
   5,0–10,0  se hunde (z 0→1, arranque y llegada suaves): encoge al 70 %, gira ~17°, se arquea un poco y se mece
             ±1 px como una hoja que cae; el anillo que cierra la superficie nace a 5,0 s y dura 3,6 s;
             burbujas a 5,4 / 6,8 / 8,2 s (1,6 s de subida cada una)
  10,0–11,2  posado en el fondo: la silueta se apaga en 3 escalones (0,4 s cada uno)
  10,8–12,2  sube la última burbuja; a 12,2 s revienta → onda final doble (dos anillos, 0,9 s entre ellos, ~3,3 s)
  12,6–14,2  capullo (12,6) → medio abierto (13,4) → loto abierto (14,2) con tres destellos de 0,6 s
  13,0–17,0  el koi más cercano llega en 1,5 s, se queda y sigue su camino (regla de DISENO §4)
  A 8–12 fps; el agua sigue a 4 pasos/s. Con el cierre son ~15 s (DISENO §4 decía ~10 s hasta la onda).

Para el shader: todo son reglas por píxel sobre lo que ya calcula el pez B (u, v, d, rr): el vuelco es
`asin(v) − ángulo` antes de consultar el dibujo; `hondo` son tres multiplicaciones y dos mezclas con el color del agua
que el shader ya tiene; anillos = distancia a una elipse + regla angular; burbujas y loto = sprites de 1 a 7 px.

Uso: python3 hundimiento.py   (desde esta carpeta) → docs/planes/koi-ab/c/hundimiento-c.png y hundimiento-tira.png
"""
import math, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer

SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "..", "..", "..", "docs", "planes", "koi-ab", "c"))

BLANCO, NEGRO = (255, 255, 255), (0, 0, 0)
VIENTRE = hexc("#efe6d2")          # crema del vientre (un punto más cálido que el blanco del lomo)
BRILLO = hexc("#fffdf0")           # sol en el lomo mojado
BARBA = hexc("#e9dcc4")            # barbillas del viejo B; también el párpado sobre cabezas oscuras
VUELCO_MAX = math.radians(55)      # no llega a 90°: de costado, nunca panza arriba
NIVELES = 5                        # escalones de profundidad del color (el tamaño y la sombra sí son continuos)

def clamp(v, a=0.0, b=1.0): return a if v < a else b if v > b else v
def sol(L):
    """El brillo más claro de la escena: blanco de sol de día, dorado al atardecer, luz de luna (más apagada) de noche."""
    return mix(BRILLO, L.pal[3], min(1, L.noche * 1.3))
def suave(v): v = clamp(v); return v * v * (3 - 2 * v)


# =====================================================================================================================
# COLOR BAJO EL AGUA
# =====================================================================================================================
def hondo(L, c, q, loc, apagado=0.0):
    """Color c visto a través de una capa de agua de espesor q (0…1) y con el dibujo de la superficie encima.
    1) el agua absorbe primero el rojo; 2) velo hacia el tono medio del agua; 3) la superficie (loc = color del agua
    en ese píxel, con sus bandas y tramas) se mezcla por encima. apagado 0…1: la luz deja de llegar (fundido final)."""
    if q <= 0 and apagado <= 0: return c
    a = (c[0] * (1 - .72 * q), c[1] * (1 - .26 * q), c[2] * (1 - .08 * q))
    a = mix(a, L.pal[1], .42 * q)
    a = mix(a, loc, .22 * q * q)
    return mix(a, loc, apagado)


# =====================================================================================================================
# EL KOI VIEJO, CON VUELCO Y PROFUNDIDAD
# =====================================================================================================================
def espina(rumbo, largo, n, curva, ondula):
    """Espina con la cabeza en el origen (misma fórmula que pez_b, fase 0; ondula 1→0 cuando la cola se rinde)."""
    pts = []; px_, py_, a = 0.0, 0.0, rumbo + math.pi
    for i in range(n + 1):
        u = i / n; pts.append((px_, py_, a))
        a += curva / n + math.sin(-u * 4.2) * .9 * u / n * .5 * ondula
        px_ += math.cos(a) * largo / n; py_ += math.sin(a) * largo / n
    return pts

def koi_c(L, x, y, rumbo=0.0, vuelco=0.0, z=0.0, ondula=1.0, curva=.15, variedad="kohaku", semilla=4,
          apagado=0.0, ojo_abierto=True, brillo=0, centro=None, fondo=None, lado=1, orla=None):
    """Koi viejo B. (x, y) = cabeza, o centro=(cx, cy) para fijar el punto medio del lomo (así encoge y gira «en su
    sitio»). vuelco 0…1 = giro de costado; z 0…1 = profundidad; lado=+1: el lomo se va hacia el lado + (arriba en
    pantalla si mira a la derecha) y el vientre asoma por el otro. orla=(distancia, fuerza): ondita que rodea al pez
    mientras toca la superficie."""
    e = dict(M.ETAPAS["viejo"]); e.update(w=4.6)
    esc = 1 - .30 * z
    largo, w, cola = e["L"] * esc, e["w"] * esc, e["cola"] * esc
    q = round(clamp(z) * NIVELES) / NIVELES                       # profundidad del color, en escalones
    phi = VUELCO_MAX * vuelco
    fondo = fondo or [fila[:] for fila in L.px]                   # el agua tal como está antes de pintar el pez
    def loc(ix, iy):
        return fondo[iy][ix] if 0 <= ix < L.w and 0 <= iy < L.h else L.pal[0]
    def tinte(c):
        c = mix(B.gris(c, .40), M.VIEJO_GRIS, .10)
        return mix(c, L.pal[1], L.noche * .45)
    pat, base = B.patron_b(variedad, semilla, e["sillas"])
    a_sol, a_tra = B.aletas_color(variedad, base, L, True)
    n = max(6, int(largo * 3))
    pts = espina(rumbo, largo, n, curva, ondula)
    if centro is not None:
        mx, my, _ = pts[n // 2]; x, y = centro[0] - mx, centro[1] - my
        x, y = round(x * 2) / 2, round(y * 2) / 2                 # cabeza a medio píxel como mucho: no parpadea
    pts = [(px_ + x, py_ + y, a) for (px_, py_, a) in pts]
    cx, cy, ca = pts[-1]
    ca += math.sin(-4.6) * .30 * ondula
    fi = int(n * .27); fx, fy, fa = pts[fi]; rf = B.perfil_b(fi / n, w); sc = esc * 1.3
    mxc, myc, _ = pts[n // 2]
    perfil_k = suave((vuelco - .25) / .75)                         # cuánto se ve ya «de perfil»

    def zona(qx, qy):
        best = None
        for i, (sx, sy, sa) in enumerate(pts):
            d = (qx - sx) ** 2 + (qy - sy) ** 2
            if best is None or d < best[0]: best = (d, i, sx, sy, sa)
        d, i, sx, sy, sa = best; d = math.sqrt(d); u = i / n; rr = B.perfil_b(u, w)
        ld = (qx - sx) * -math.sin(sa) + (qy - sy) * math.cos(sa)
        if vuelco > 0:                                                              # de perfil: lomo algo más recto, panza más llena
            rr *= (1 - .07 * vuelco) if ld * lado > 0 else (1 + .10 * vuelco * math.sin(math.pi * min(1, u / .8)))
        v = ld / max(rr, .01)
        info = (u, v, d, rr, qx - sx, qy - sy)
        lx = (qx - fx) * math.cos(fa) + (qy - fy) * math.sin(fa)
        ly = (-(qx - fx) * math.sin(fa) + (qy - fy) * math.cos(fa)) * lado          # ly > 0: lado del lomo
        # --- pectoral de perfil: hoja pequeña pegada tras la agalla, tendida hacia atrás y hacia la panza, SOBRE el flanco
        if perfil_k > 0:
            g = 28 * math.pi / 180; bx_, by_ = .2 * esc, rf * .30
            px2, py2 = lx - bx_, -ly - by_
            aa = px2 * math.cos(g) + py2 * math.sin(g); bb = -px2 * math.sin(g) + py2 * math.cos(g)
            La, Lb = 5.6 * esc * perfil_k, 1.75 * esc * perfil_k
            if 0 <= aa <= La and abs(bb) < Lb * math.sin(math.pi * (aa / La) ** .7) ** .8 + .25:
                return ("ala_r" if bb < -Lb * .25 and aa < La * .8 else "ala_s" if aa < La * .62 else "ala_p"), info
        if d <= rr: return "cuerpo", info
        # --- cola: abanico B; al volcar se despliega (se ve de plano) un 25 % más y deja de caer
        tx = (qx - cx) * math.cos(ca) + (qy - cy) * math.sin(ca)
        ty = -(qx - cx) * math.sin(ca) + (qy - cy) * math.cos(ca)
        ty -= .25 * tx * (1 - .6 * vuelco)
        hw = (.75 + tx * .62) * (1 + .25 * vuelco)
        if 0 < tx <= cola * (.78 + .22 * min(1, abs(ty) / max(hw, .01))) and abs(ty) < hw \
                and not (tx > cola * .52 and abs(ty) < (tx - cola * .52) * 1.0):
            if tx > cola * .62 and B.hsh(round(tx / esc * 2), round(ty / esc * 2), 3) < .35 * (1 - vuelco): return None, info
            return ("cola_s" if tx < cola * .62 else "cola_p"), info
        # --- pectorales B vistas desde arriba: las dos en reposo; al volcar se recogen (una queda debajo, la otra pasa
        #     a verse de perfil)
        k = 1 - clamp(vuelco / .55)
        if k > 0:
            qq = ((lx - 1.7 * sc) / (2.3 * sc)) ** 2 + ((abs(ly) - (rf + 1.1 * sc * k)) / (1.6 * sc * k)) ** 2
            if qq < 1 and abs(ly) > rf - .3: return ("aleta_s" if abs(ly) < rf + 1.1 * sc * k else "aleta_p"), info
        # --- dorsal de carpa: vela que nace alta tras la nuca y baja hacia la cola; solo se ve de costado
        if vuelco > 0 and ld * lado > 0 and .27 < u < .74:
            t_ = (u - .27) / .47
            alto = 2.6 * esc * vuelco * (min(1, t_ / .12) * (1 - t_) ** .6)
            if d - rr < alto: return ("dorsal_s" if d - rr < max(1.0, alto * .5) else "dorsal_p"), info
        # --- ventral y anal: dos triangulitos bajo la panza
        if perfil_k > 0 and ld * lado < 0:
            for (u0, u1, hh) in ((.50, .60, 1.7), (.72, .80, 1.3)):
                if u0 < u < u1 and d - rr < hh * esc * perfil_k * (u - u0) / (u1 - u0): return "dorsal_p", info
        return None, info

    R = int(largo + cola + 9); x0, y0 = int(x), int(y)
    def recorrer(ox, oy, pintar, todo=False):
        for iy in range(y0 - R, y0 + R + 1):
            for ix in range(x0 - R, x0 + R + 1):
                if not (0 <= ix < L.w and 0 <= iy < L.h): continue
                tipo, info = zona(ix + .5 - ox, iy + .5 - oy)
                if tipo or todo: pintar(ix, iy, tipo, info)
    # sombra del pez (la de A): se le acerca al bajar; en el fondo queda a 1 px, como la de las piedras B
    if apagado < 1:
        k = 1 - z; dens = .5 + apagado * .5
        recorrer(1 + 1.0 * k, 1 + 2.0 * k, lambda ix, iy, tipo, info: L.set(ix, iy, L.pal[4]) if bayer(ix, iy) > dens else None)

    def cuerpo(ix, iy, tipo, info):
        u, v, d, rr, nx, ny = info
        lc = loc(ix, iy)
        H = lambda c: hondo(L, tinte(c), q, lc, apagado)
        if tipo is None:                                                                # orla: el agua que lo rodea en la superficie
            if orla and u < .93 and abs((d - rr) - orla[0]) < .5:
                seg = math.floor((math.atan2(iy + .5 - myc, ix + .5 - mxc) / (2 * math.pi) + .5) * 13)
                if B.hsh(seg, 4, 11) < orla[1]: L.set(ix, iy, L.pal[3] if (nx + ny) < d * .3 else L.pal[2])
            return
        if tipo == "cola_s": L.set(ix, iy, H(mix(mix(base, BLANCO, .10), L.pal[2], .30))); return
        if tipo == "cola_p":
            if q < .8: L.set(ix, iy, H(mix(base, L.pal[2], .58)))
            return
        if tipo == "aleta_s": L.set(ix, iy, H(a_sol)); return
        if tipo == "ala_s": L.set(ix, iy, H(mix(a_sol, L.pal[1], .22))); return                # ala: un punto más oscura, se lee sobre la panza
        if tipo == "ala_r": L.set(ix, iy, H(mix(a_sol, BLANCO, .55))); return                  # radio claro del ala
        if tipo == "dorsal_s": L.set(ix, iy, H(mix(a_sol, a_tra, .5))); return
        if tipo in ("aleta_p", "dorsal_p", "ala_p"):
            if q < .8: L.set(ix, iy, H(a_tra))
            return
        # el cuerpo es un cilindro que gira: ángulo del píxel sobre el lomo (0 = espina dorsal)
        ang = math.asin(clamp(v * lado, -1, 1))
        alfa = ang - phi
        panza = alfa < -math.pi / 2
        vm = math.sin(alfa) * lado if not panza else -lado
        if panza:
            c = VIENTRE if alfa < -math.pi / 2 - .22 else mix(pat(u, -lado * .99, largo, rr) or base, VIENTRE, .55)
        else:
            c = pat(u, vm, largo, rr) or base
        if variedad == "ogon" and not panza:                                                           # brillo metálico B
            if (nx + ny) < -.2 and rr * .30 < d < rr - .55: c = mix(c, hexc("#fff2b8"), .55)
            if u < .16: c = mix(c, hexc("#fbe08a"), .35)
        if q < .5:
            if rr > 1.4 and not panza and abs(vm) < .14 and .30 < u < .70: c = mix(c, NEGRO, .13)        # lomo
            if rr > 1.2 and d > rr - .9 and (nx + ny) < -.3:                                            # luz
                c = mix(c, hexc("#5d6476"), .30) if variedad == "karasu" else mix(c, BLANCO, .20)
            if perfil_k > 0 and rr > 2:                                                                 # opérculo (agalla): arco
                xa = .185 * largo + 1.1 * esc * (1 - ((ang + .15) / 1.0) ** 2)
                if abs(u * largo - xa) < .5 and abs(ang + .15) < .95: c = mix(c, BLANCO, .34 * perfil_k)
        if rr > 1.2 and d > rr - .9 and (nx + ny) > 0: c = mix(c, NEGRO, .22 if q < .5 else .12)        # sombra propia
        c = tinte(c)
        if vuelco <= 0 and .07 < u < .15 and .55 < abs(v) < 1.0: c = tinte(M.OJO)                       # ojos B (reposo)
        c = hondo(L, c, q, lc, apagado)
        if q >= .6 and d > rr - .9: c = mix(c, lc, .30)                                                 # lejos: borde blando
        if brillo and q == 0 and not panza and rr > 2:                                              # sol en el lomo mojado
            if (nx + ny) < -.2 and 1.2 < rr - d < 2.3 and B.hsh(round(u * 40), brillo, 7) < .34 and u > .13: c = sol(L)
        L.set(ix, iy, c)
    recorrer(0, 0, cuerpo, todo=bool(orla))
    # ojos durante el vuelco: puntos materiales del cilindro (±51° del lomo). Uno se va debajo; el otro acaba en
    # mitad de la cabeza, redondo y con brillo, y luego se cierra en un arquito (dormido, no muerto).
    if vuelco > 0 and q < .4:
        ie = round(.11 * n); sx, sy, sa = pts[ie]; re = B.perfil_b(ie / n, w)
        for s in (-1, 1):
            th = math.radians(51 - 11 * vuelco) * s + phi
            if th > math.radians(80): continue
            vs = math.sin(th) * lado * re * .92
            ex, ey = math.floor(sx - math.sin(sa) * vs), math.floor(sy + math.cos(sa) * vs)
            def pon(dx, dy, c, k=1.0):
                bx, by = ex + dx, ey + dy
                if 0 <= bx < L.w and 0 <= by < L.h: L.set(bx, by, mix(L.px[by][bx], c, k * (1.0 if q == 0 else .6)))
            if not ojo_abierto:                                         # párpado: oscuro sobre cabeza clara, crema sobre cabeza oscura
                ac = L.px[ey][ex] if 0 <= ex < L.w and 0 <= ey < L.h else BLANCO
                pc = tinte(M.OJO) if .30 * ac[0] + .59 * ac[1] + .11 * ac[2] > 90 else tinte(BARBA)
                pon(-1, 0, pc, .8); pon(0, 1, pc, .8); pon(1, 0, pc, .8)
            elif vuelco > .6: pon(0, 0, tinte(M.OJO)); pon(1, 0, tinte(M.OJO)); pon(0, 1, tinte(M.OJO)); pon(1, 1, tinte(M.OJO)); pon(0, 0, BLANCO, .8)
            else: pon(0, 0, tinte(M.OJO)); pon(1, 0, tinte(M.OJO))
    if z < .1:                                                                                      # barbillas
        for s in (-1, 1):
            for k in ((1.6, 1.6), (2.4, 2.4)):
                if vuelco > .5 and s == lado: continue
                bx = x + math.cos(rumbo) * k[0] - math.sin(rumbo) * s * k[1]
                by = y + math.sin(rumbo) * k[0] + math.cos(rumbo) * s * k[1]
                L.set(bx, by, tinte(BARBA))
    return pts


# =====================================================================================================================
# SUPERFICIE: ANILLOS CON LUZ Y BURBUJAS QUE SUBEN HACIA QUIEN MIRA
# =====================================================================================================================
def anillo(L, cx, cy, r, fuerza=1.0, achatado=.8, sem=1, n=9):
    """Onda de A (anillo de 1 px achatado ×0,8) con luz: la cresta brilla en «destello» por el lado de la luz
    (arriba-izquierda), con 2–3 px de sol justo en esa dirección mientras es fuerte, y baja al tono claro por el lado
    contrario. Al apagarse NO se trama en motas sueltas: se parte en n arcos que se van acortando (regla angular fija)."""
    if fuerza <= 0: return
    R = int(r + 2)
    for iy in range(int(cy) - R, int(cy) + R + 1):
        for ix in range(int(cx) - R, int(cx) + R + 1):
            dx, dy = ix + .5 - cx, (iy + .5 - cy) / achatado
            dd = math.hypot(dx, dy)
            if abs(dd - r) >= .5: continue
            luz = -(dx + dy) / dd                                   # +1,41 mirando a la luz
            seg = (math.atan2(dy, dx) / (2 * math.pi) + .5) * n + B.hsh(sem, 0, 9)
            if abs((seg % 1) - .5) * 2 < fuerza * (1.15 if luz > 0 else .8):
                L.set(ix, iy, sol(L) if luz > 1.385 and fuerza > .6 else L.pal[3] if luz > -.35 and fuerza > .3
                      else mix(L.pal[2], L.pal[3], .5) if fuerza > .3 else L.pal[2])

def burbuja(L, x, y, f):
    """f 0…1 = subida. Vista cenital: la burbuja no «sube por la pantalla», se ACERCA: tenue y de 1 px en lo hondo,
    1 px claro a media agua, 2 px con brillo justo bajo la superficie, y al llegar revienta en un anillito."""
    x, y = int(round(x)), int(round(y))
    if f < 0 or f >= 1: return
    if f < .30: L.set(x, y, mix(L.pal[2], M.BURBUJA, .30))
    elif f < .58: L.set(x, y, M.BURBUJA)
    elif f < .80:
        L.set(x, y, sol(L)); L.set(x + 1, y, M.BURBUJA); L.set(x, y + 1, M.BURBUJA); L.set(x + 1, y + 1, L.pal[3])
    elif f < .90:
        for dx, dy in ((0, -1), (1, -1), (-1, 0), (2, 0), (-1, 1), (2, 1), (0, 2), (1, 2)):
            L.set(x + dx, y + dy, L.pal[3] if dx + dy < 2 else L.pal[2])
    else:
        for dx, dy in ((0, -2), (-2, 0), (3, 1), (1, 3)): L.set(x + dx, y + dy, L.pal[3] if dx + dy < 2 else L.pal[2])


# =====================================================================================================================
# LOTO DE RECUERDO: capullo → medio abierto → loto B sobre una hojita
# =====================================================================================================================
CAPULLO = [".P.",
           "PLp",
           ".p."]
MEDIO = ["..P..",
         ".PLP.",
         "PLyLp",
         ".PLp.",
         "..p.."]
def hojita(L, cx, cy, r):
    """Nenúfar de A en pequeño (misma regla: disco con muesca, borde oscuro abajo-derecha, brillo arriba-izquierda)
    con sombra corta (+1, +2): es una hoja recién salida."""
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1 and bayer(cx + dx + 1, cy + dy + 2) > .4: L.set(cx + dx + 1, cy + dy + 2, L.pal[4])
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d2 = dx * dx + dy * dy
            if d2 > r * r + 1: continue
            if dx > 0 and dy > 0 and abs(dy - dx * .8) < .5 + dx * .12: continue
            c = M.HOJA
            if d2 > (r - 1) ** 2 and dy + dx > 0: c = M.HOJA_OSC
            if d2 > (r - 1) ** 2 and dx + dy < -r * .6: c = M.HOJA_CLARA
            L.set(cx + dx, cy + dy, mix(c, L.pal[1], L.noche * .4))

def recuerdo(L, cx, cy, etapa, destello=False):
    """etapa 1 = capullo, 2 = medio abierto, 3 = abierto (loto B)."""
    if etapa <= 0: return
    hojita(L, cx + 1, cy + 1, (2, 3, 4)[etapa - 1])
    if etapa == 1: X.sprite(L, cx - 1, cy - 1, CAPULLO, B.P_LOTO_B)
    elif etapa == 2: X.sprite(L, cx - 2, cy - 2, MEDIO, B.P_LOTO_B)
    else: B.loto_b(L, cx, cy)
    if destello:
        for dx, dy in ((-5, -3), (5, -4), (-4, 4)):
            L.set(cx + dx, cy + dy, sol(L))
            for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1)): L.set(cx + dx + ex, cy + dy + ey, L.pal[3])


# =====================================================================================================================
# LA SECUENCIA: todo sale del tiempo t (segundos)
# =====================================================================================================================
CABEZA0 = (34, 13)                 # mismo sitio que hundimiento-a/b, mirando a la derecha
PEZ = dict(variedad="kohaku", semilla=4)   # el viejo de koi-viejo-b.png: el kohaku es el primer koi que morirá de viejo
T_VUELCO, T_BAJA, T_FONDO, T_ONDA = 3.0, 5.0, 10.0, 12.2
T_OJO = 4.4                        # cierra el ojo
T_APAGA = 1.2                      # tras posarse, la silueta se apaga en 3 escalones
BURBUJAS = [(5.4, 30, 10), (6.8, 25, 16), (8.2, 31, 15)]     # (nace, x, y): junto a la cabeza y bajo la aleta; 1,6 s de subida
ULTIMA = (10.8, 22, 13)            # la última sale de donde quedó el pez y revienta en T_ONDA
LOTO = (12.6, 13.4, 14.2)          # capullo, medio abierto, abierto
VISITA = (13.0, 1.5)               # el koi más cercano llega (inicio, duración del acercamiento)

def _centro0():
    e = M.ETAPAS["viejo"]; n = max(6, int(e["L"] * 3)); mx, my, _ = espina(0.0, e["L"], n, .15, 0.0)[n // 2]
    return (CABEZA0[0] + mx, CABEZA0[1] + my)
CENTRO0 = _centro0()               # punto medio del lomo cuando empieza a volcar: el pez gira y encoge alrededor de él

def estado(t):
    s = clamp((t - T_BAJA) / (T_FONDO - T_BAJA))
    if t < T_VUELCO: orla = (2.0, .30 + .14 * math.sin(t * 2.1))                 # respira: la ondita late despacio
    elif t < T_BAJA: k = (t - T_VUELCO) / (T_BAJA - T_VUELCO); orla = (2.0 + 2.5 * k, .60 * (1 - k * k))
    else: orla = None
    return dict(
        ondula=1 - suave(t / 1.5),                                               # la cola se rinde en 1,5 s
        vuelco=suave((t - T_VUELCO) / (T_BAJA - T_VUELCO)),
        ojo_abierto=t < T_OJO,
        z=suave(s),                                                              # arranque y llegada suaves
        rumbo=.30 * suave(s),                                                    # gira ~17° mientras baja
        curva=.15 + .20 * suave((t - T_VUELCO) / 5.0),                           # se arquea un poco: se acurruca
        vaiven=round(math.sin(s * math.pi * 3)) if 0 < s < 1 else 0,             # ±1 px: hoja que cae
        apagado=min(3, math.floor(clamp((t - T_FONDO) / T_APAGA) * 3 + 1e-6)) / 3 if t >= T_FONDO else 0.0,
        brillo=(1 + int(t * 4) % 3) if t < T_BAJA - .4 else 0,                   # el sol en el lomo titila a 4 pasos/s
        orla=orla,
    )

def fotograma(L, t, visita=True, pez=None, origen=(0, 0)):
    """Pinta sobre el lienzo L (ya con su agua) el instante t de la despedida. origen desplaza toda la escena (las
    coordenadas de arriba son las del recorte de 44×26)."""
    e = estado(t); pez = pez or PEZ; ox, oy = origen
    fondo = [fila[:] for fila in L.px]
    if e["apagado"] < 1:
        if t < T_VUELCO:
            koi_c(L, CABEZA0[0] + ox, CABEZA0[1] + oy, 0.0, 0.0, 0.0, e["ondula"], brillo=e["brillo"], fondo=fondo,
                  orla=e["orla"], **pez)
        else:
            c = (CENTRO0[0] + ox, CENTRO0[1] + oy + e["vaiven"])
            koi_c(L, 0, 0, e["rumbo"], e["vuelco"], e["z"], e["ondula"], curva=e["curva"], apagado=e["apagado"],
                  ojo_abierto=e["ojo_abierto"], brillo=e["brillo"], centro=c, fondo=fondo, orla=e["orla"], **pez)
    # la superficie por encima del pez: los destellos del agua que ya había, el anillo que la cierra, las burbujas
    if e["z"] > .12:
        for iy in range(L.h):
            for ix in range(L.w):
                if fondo[iy][ix] == L.pal[3]: L.px[iy][ix] = L.pal[3]
    if 2.2 <= t < 3.2: burbuja(L, 38 + ox, 11 + oy, (t - 2.2) / 1.0)            # un suspiro antes de tumbarse
    if T_BAJA <= t < T_BAJA + 3.6:                                              # el agua se cierra sobre él
        k = (t - T_BAJA) / 3.6
        anillo(L, CENTRO0[0] + ox, CENTRO0[1] + oy, 9.5 + 10 * k, 1.15 * (1 - k * k), sem=1, n=11)
    for (t0, bx, by) in BURBUJAS: burbuja(L, bx + ox, by + oy, (t - t0) / 1.6)
    burbuja(L, ULTIMA[1] + ox, ULTIMA[2] + oy, (t - ULTIMA[0]) / (T_ONDA - ULTIMA[0]))
    # cierre: onda final doble, loto de recuerdo y visita
    if t >= T_ONDA:
        for i, (t0, dur, f0) in enumerate(((T_ONDA, 3.2, 1.0), (T_ONDA + .9, 3.4, .9))):
            k = (t - t0) / dur
            if 0 <= k < 1: anillo(L, 22.5 + ox, 13.5 + oy, 3 + 10 * k, f0 * (1 - k * k), sem=3 + i, n=11 - 4 * i)
    if visita and t >= VISITA[0]:
        k = suave((t - VISITA[0]) / VISITA[1])
        B.pez_b(L, 45 - 15.5 * k + ox, 22 - 3 * k + oy, math.radians(188), "joven", "kohaku", 4, curva=-.45, fase=t * 6)
    et = sum(1 for tl in LOTO if t >= tl)
    recuerdo(L, 22 + ox, 13 + oy, et, destello=LOTO[2] <= t < LOTO[2] + .6)


# =====================================================================================================================
# IMÁGENES
# =====================================================================================================================
ANCHO, ALTO, ESC = 44, 26, 6       # mismo recorte y escala que hundimiento-a/b (maqueta_b._tiras)
CLAVES = [1.5, 4.7, 6.3, 8.0, 10.0, 14.5]                       # las 6 viñetas de hundimiento-c.png
TIRA = [0.5, 2.6, 3.8, 4.8, 5.4, 6.4, 7.4,
        8.4, 9.6, 10.6, 12.0, 12.4, 13.5, 14.4]
OGON, SHOWA = dict(variedad="ogon", semilla=2), dict(variedad="showa", semilla=9)
OTROS = [(4.8, "tarde", OGON), (6.4, "tarde", OGON), (8.4, "tarde", OGON), (14.4, "tarde", OGON),
         (4.8, "noche", SHOWA), (7.0, "noche", SHOWA), (14.4, "noche", SHOWA)]

def rotulo(t):
    if t < T_VUELCO: return "quieto"
    if t < T_BAJA: return "se tumba"
    if t < T_FONDO: return "se hunde"
    if t < ULTIMA[0]: return "en el fondo, se apaga"
    if t < T_ONDA: return "sube la burbuja final"     # (sin tildes: la fuente por defecto de PIL no las tiene)
    if t < LOTO[0]: return "onda final"
    if t < LOTO[2]: return "brota el loto"
    return "loto y visita"

def tira(vinetas, por_fila, etiquetas=False, esc=ESC, ancho=ANCHO, alto=ALTO, lienzo=None):
    """vinetas: lista de (t, t_agua, momento, pez, rótulo). Mismo montaje que maqueta_b._tiras (1 px entre viñetas).
    lienzo(momento, t_agua) → (L, origen) permite otro fondo (la fila «en el estanque»)."""
    filas = (len(vinetas) + por_fila - 1) // por_fila
    cab = 3 if etiquetas else 0                                    # px de arte para el rótulo
    im = Image.new("RGB", (por_fila * ancho + por_fila - 1, filas * (alto + cab) + (filas - 1)), (16, 18, 28))
    for i, (t, t_agua, momento, pez, _) in enumerate(vinetas):
        L, origen = lienzo(momento, t_agua) if lienzo else (M.Lienzo(ancho, alto, momento, t=t_agua), (0, 0))
        fotograma(L, t, pez=pez, origen=origen)
        im.paste(B._arte(L), ((i % por_fila) * (ancho + 1), (i // por_fila) * (alto + cab + 1) + cab))
    im = im.resize((im.width * esc, im.height * esc), Image.NEAREST)
    if etiquetas:
        d = ImageDraw.Draw(im)
        for i, v in enumerate(vinetas):
            d.text(((i % por_fila) * (ancho + 1) * esc + 4, (i // por_fila) * (alto + cab + 1) * esc + 3), v[4], fill=(200, 205, 220))
    return im

def estanque(momento, t_agua):
    """Un trozo de estanque de 104×40 con el agua, las piedras y las algas B y un nenúfar: para ver la despedida en su
    sitio (el pez baja hasta parecerse a las piedras del fondo)."""
    L = B.LienzoB(104, 40, momento, t=t_agua); L.piedras(7, 4)
    B.algas_b(L, 12, 34, 7, 12); B.nenufar_b(L, 88, 12, 7, flor=True)
    return L, (28, 8)

def apilar(ims):
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims) + ESC * (len(ims) - 1)), (16, 18, 28)); y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height + ESC
    return out

def seg(t): return ("%.1f s" % t).replace(".", ",")

def comprobar_base():
    """En reposo, koi_c == pez_b píxel a píxel (la base aprobada no se toca)."""
    dif = 0
    for pez in (PEZ, OGON, SHOWA):
        a = M.Lienzo(ANCHO, ALTO, "dia", t=1.0); b = M.Lienzo(ANCHO, ALTO, "dia", t=1.0)
        B.pez_b(a, *CABEZA0, 0.0, "viejo", pez["variedad"], pez["semilla"], curva=.15)
        koi_c(b, *CABEZA0, 0.0, curva=.15, **pez)
        dif += sum(1 for yy in range(ALTO) for xx in range(ANCHO) if a.px[yy][xx] != b.px[yy][xx])
    return dif

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else SALIDA
    os.makedirs(out, exist_ok=True)
    print("píxeles distintos de pez_b en reposo (debe ser 0):", comprobar_base())
    # hundimiento-c.png: 6 viñetas de 44×26 a ×6 sobre el mismo agua que A/B (Lienzo A, t = 1 + i)
    tira([(t, 1.0 + i, "dia", PEZ, "") for i, t in enumerate(CLAVES)], 6).save(os.path.join(out, "hundimiento-c.png"))
    # hundimiento-tira.png: 14 instantes con su segundo, una fila con otras variedades y horas, y tres en el estanque
    v = [(t, 1.0 + t, "dia", PEZ, seg(t) + "  " + rotulo(t)) for t in TIRA]
    v += [(t, 1.0 + t, m, p, "%s, %s  %s" % (p["variedad"], m, seg(t))) for (t, m, p) in OTROS]
    ctx = [(t, 1.0 + t, "dia", PEZ, "en el estanque (agua, piedras y algas B)  " + seg(t)) for t in (6.4, 9.6, 14.4)]
    apilar([tira(v, 7, etiquetas=True), tira(ctx, 3, etiquetas=True, ancho=104, alto=40, lienzo=estanque)]).save(os.path.join(out, "hundimiento-tira.png"))
    print("escrito en", out)
