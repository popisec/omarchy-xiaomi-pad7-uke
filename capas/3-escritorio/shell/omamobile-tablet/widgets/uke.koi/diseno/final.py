#!/usr/bin/env python3
"""final.py — REFERENCIA EJECUTABLE ÚNICA del diseño final de uke.koi (elección del dueño, 6-dic-2026).

Une, con una API estable, las piezas que eligió el dueño en `docs/planes/koi-ab/ELECCION-FINAL.md`:
  A  maqueta.py / maqueta_extras.py    nenúfar, pienso, onda, burbujas, sombra del pez
  B  maqueta_b.py                      peces (cuerpo, cola, viejo, joven, alevín), huevos, 6 variedades, piedras, libélula,
                                       renacuajos, garza, algas, camino, hojas, pétalos, nube, orilla seca, luciérnagas
  C  c/*.py                            agua (3 momentos), loto, luna, rana, hielo/copos, niebla, hundimiento, asagi, bekko,
                                       fuegos, fugaz, fantasma, farolillos (C2 = modelo «de pie») y la luz común (luz.py)
No copia código: importa las piezas y envuelve lo mínimo. `NOTAS.md` (misma carpeta de salida) dice qué función sale de
qué fichero, qué choques hubo al juntarlas y qué necesita el shader.

Uso:   python3 final.py DIR   → escena-dia/tarde/noche.png, escena-noche-cumple.png, escena-nochevieja.png, estaciones.png,
                                 clima.png, variedades.png, etapas.png, hundimiento.png, secretos.png
Python: `from final import Estanque`; ejemplo mínimo al final del fichero (`escena()`).

Convenciones (las del diseño): lienzo 212×80 de arte (×5 al mostrarlo); (x, y) en px de arte; rumbo en radianes; tramado
Bayer 4×4 fijo en pantalla; nada depende del tiempo salvo lo que dice cada pieza (el agua avanza a 4 pasos/s).
Orden de pintado = orden de las llamadas (el del diseño, §1): agua → fondo → huevos → peces → pienso → nenúfares →
ondas/burbujas → clima (hielo, niebla, nube) → `iluminar()` (todas las luces a la vez y luego los emisores).
"""
import sys, os, math, random, importlib.util

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(AQUI, "c"))
from PIL import Image, ImageDraw
import maqueta as M
import maqueta_extras as X
import maqueta_b as B
from maqueta import hexc, mix, bayer
import agua as CA        # c/agua.py      LienzoC, huevos sobre la rampa C
import luz as Z          # c/luz.py       regla común de luz
import luna as CL        # c/luna.py      luna (reflejo, fases, estrellas) y su luz
import loto as CLO       # c/loto.py      loto C (5 estados)
import rana as CR        # c/rana.py      rana C
import niebla as CN      # c/niebla.py    niebla C
import fugaz as CF       # c/fugaz.py     estrella fugaz C
import fuegos as CU      # c/fuegos.py    fuegos C
import farolillos as CFA  # c/farolillos.py farolillos (modelo «de-pie» = C2)
import fantasma as CFN   # c/fantasma.py  pez fantasma C
import hundimiento as CH  # c/hundimiento.py koi viejo hundiéndose + loto de recuerdo

def _cargar(nombre, fichero):
    """Los ficheros con guion (hielo-copos.py, var-asagi.py…) no se pueden importar con `import`."""
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, "c", fichero))
    m = importlib.util.module_from_spec(spec); sys.modules[nombre] = m; spec.loader.exec_module(m); return m
CHI = _cargar("hielo_copos", "hielo-copos.py")   # c/hielo-copos.py hielo, escarcha, copos
CAS = _cargar("var_asagi", "var-asagi.py")       # c/var-asagi.py   asagi C
CBE = _cargar("var_bekko", "var-bekko.py")       # c/var-bekko.py   bekko C

W, H = M.W, M.H
VARIEDADES = list(M.VARIEDADES)                 # kohaku sanke showa ogon tancho asagi karasu bekko
ETAPAS = ["huevo", "alevin", "joven", "adulto", "viejo"]
rad = math.radians

# =====================================================================================================================
# 1. AGUA C CON RAMPA DE 8 TONOS, TEÑIDA POR EL CLIMA, Y RECONOCIDA POR LAS PIEZAS DE B/C
# =====================================================================================================================
class PalAmplia(list):
    """`L.pal` sigue siendo la paleta de 5 tonos de A/B (índices 0…4, el `pal[3]` = destello y `pal[4]` = fondo siguen
    valiendo), pero `x in L.pal` y `set(L.pal)` reconocen TAMBIÉN los 8 tonos de la rampa C. Es la integración mínima de
    las piezas que preguntan «¿esto es agua?» comparando con la paleta (loto, fantasma, hielo, luces)."""
    extra = ()
    def __contains__(self, c): return list.__contains__(self, c) or c in self.extra
    def __iter__(self):
        yield from list.__iter__(self); yield from self.extra

class LienzoF(CA.LienzoC):
    """Agua C (agua.py) con tinte de clima aplicado ANTES de pintar (un solo cálculo) y paleta amplia."""
    def __init__(self, w=W, h=H, momento="dia", t=0.0, modo=None, tinte=None):
        self._tinte, self._ya = tinte, False
        super().__init__(w, h, momento, t, modo)
        base = list(list.__iter__(self.pal)); self.pal = PalAmplia(base)
        self.pal.extra = tuple(c for c in self.tonos() if c not in base)
    def agua(self, x, y):
        if not self._ya:
            self._ya = True
            if self._tinte: self.pal = [mix(c, hexc(self._tinte[0]), self._tinte[1]) for c in self.pal]
        return super().agua(x, y)
    def tonos(self):
        p = self.pal; self.pal = list(list.__iter__(p)) if isinstance(p, PalAmplia) else p
        try: return super().tonos()
        finally: self.pal = p

# Clima (DISENO §9, tabla TEMP de maqueta_extras): (tope °C, nombre, tinte, cuánto, fuerza de la red de cáusticas)
BANDAS = [(2, "helada", "#a9c4d4", .34, 0.0), (9, "frio", "#8fb2c4", .20, .4), (19, "templado", None, 0, 1.0),
          (27, "calido", "#2f9a9a", .16, 1.4), (99, "calor", "#5aa37a", .26, 2.0)]
def banda(temp):
    """Banda de temperatura de DISENO §9 para una temperatura en °C."""
    return next(b for b in BANDAS if temp <= b[0])

def _arte(L):
    im = Image.new("RGB", (L.w, L.h)); im.putdata([c for fila in L.px for c in fila]); return im

class Estanque:
    """El estanque completo. Todo lo que se llama pinta ya, en ese orden, salvo las LUCES (`luna`, `farolillo`, `fuegos`):
    esas se anotan y se aplican juntas en `iluminar()`, que debe ser la última llamada de la escena.

    momento  «dia» | «tarde» | «noche»          t       segundos (el agua avanza a 4 pasos/s)
    estacion «primavera» | «verano» | «otono» | «invierno»   (solo decide el decorado que pone quien compone la escena)
    temp     °C reales (sin dato: 15) → banda de DISENO §9: tinte del agua y fuerza de las cáusticas
    cielo    0 despejado … 1 cubierto (menos cáusticas y chispas de sol)
    luna     (x, y) del reflejo de la luna: de noche el agua pone su claro de luna ahí (None = sin foco)
    w, h     tamaño del lienzo (212×80 por defecto; los recortes son ventanas del mismo estanque)"""
    def __init__(self, momento="dia", t=3.0, estacion="primavera", temp=15.0, cielo=0.0, luna=(70, 52), w=W, h=H):
        self.momento, self.t, self.estacion, self.temp, self.cielo = momento, t, estacion, temp, cielo
        self.w, self.h, self.pos_luna = w, h, luna
        self.banda = banda(temp)
        self.agua()

    # ---- AGUA -------------------------------------------------------------------------------------------------------
    def agua(self):
        """(Re)pinta el agua C del momento, teñida por el clima. Agua C: fondo en 5 tonos + red de cáusticas (solo de día)
        + rayas/chispas; ver c/agua.py. Se llama sola al crear el Estanque."""
        _, _, col, k, red = self.banda
        modo = {}
        if self.momento == "dia":
            modo = dict(red=red * (1 - .6 * self.cielo), chispas=CA.MODO["dia"]["chispas"] * (1 - .8 * self.cielo))
        elif self.momento == "noche" and self.pos_luna:
            modo = dict(foco=CA.LUNA(*self.pos_luna))
        elif self.momento == "tarde":
            modo = dict(chispas=CA.MODO["tarde"]["chispas"] * (1 - .8 * self.cielo))
        self.L = LienzoF(self.w, self.h, self.momento, self.t, modo, (col, k) if col else None)
        self.nenufares, self.flota, self.camino_px, self.luces, self.emisores = [], set(), set(), [], []
        return self

    @property
    def pal(self): return self.L.pal
    @property
    def noche(self): return self.L.noche
    def arte(self): return _arte(self.L)
    def imagen(self, esc=5):
        im = self.arte(); return im.resize((im.width * esc, im.height * esc), Image.NEAREST)

    # ---- FONDO ------------------------------------------------------------------------------------------------------
    def fondo(self, piedras=True, algas=True, camino=5, semilla=7):
        """Piedras del fondo (B), 4 matas de algas (B) y el camino de piedras (B, una por generación; `camino`=n)."""
        L = self.L
        if piedras: B.piedras_b(L, semilla, 9)
        if algas:
            for xa in (38, 44, 130, 196):
                if xa < self.w: B.algas_b(L, xa, (72 if xa != 130 else 14) * self.h // H, 7, xa)
        if camino: self.camino_px |= CHI.encima(L, lambda: B.camino_b(L, camino))
        return self

    # ---- PECES ------------------------------------------------------------------------------------------------------
    def pez(self, x, y, rumbo, etapa="adulto", variedad="kohaku", semilla=1, curva=0.0, fase=0.0, z=0.0, tumbado=0.0, **kw):
        """Un koi de cualquier etapa (alevin|joven|adulto|viejo) y las 8 variedades. (x, y) = cabeza.
        z 0…1 = profundidad y tumbado 0…1 = giro de costado (hundimiento C; solo el viejo, que es el que muere).
        Sale de: B.pez_b (kohaku sanke showa ogon tancho karasu) · CAS.pez_c (asagi) · CBE.bekko_c (bekko) · CH.koi_c
        (viejo con z o tumbado > 0). Cada uno pinta su sombra."""
        L = self.L
        if etapa == "viejo" and (z > 0 or tumbado > 0):
            return CH.koi_c(L, x, y, rumbo, vuelco=tumbado, z=z, curva=curva, variedad=variedad, semilla=semilla, **kw)
        if variedad == "asagi" and etapa in CAS.EDAD:
            return CAS.pez_c(L, x, y, rumbo, etapa, semilla, curva, fase, z, tumbado, **kw)
        if variedad == "bekko":
            return CBE.bekko_c(L, x, y, rumbo, etapa, semilla, curva, fase, z, tumbado, **kw)
        return B.pez_b(L, x, y, rumbo, etapa, variedad, semilla, curva=curva, fase=fase, z=z, tumbado=tumbado)

    def alevines(self, x, y, n=4, variedades=("kohaku", "ogon", "bekko", "kohaku"), rumbo=30, fase=0.0):
        """Banco de alevines B (astillas de 4 px) junto a (x, y)."""
        for i, (dx, dy) in enumerate([(0, 0), (5, 3), (-3, 5), (7, -2), (-6, -1), (3, 7)][:n]):
            B.alevin_b(self.L, x + dx, y + dy, rad(rumbo + i * 9), variedades[i % len(variedades)], fase + i)
        return self

    def huevos(self, cx, cy, n=6, semilla=3):
        """Puesta B (huevos sobre gelatina) sobre el agua C: B.huevos_b solo reconoce 4 tonos de agua, así que los 8 de la
        rampa se «prestan» como pal[2] mientras se pinta la gelatina y se devuelven después (misma idea que
        CA.huevos_sobre_c, con n y semilla)."""
        L = self.L; p = L.tonos(); antes = {}
        for dy in range(-4, 7):
            for dx in range(-5, 8):
                c = L.get(cx + dx, cy + dy)
                if c in p and c not in L.pal[:4]: antes[(cx + dx, cy + dy)] = c; L.set(cx + dx, cy + dy, L.pal[2])
        B.huevos_b(L, cx, cy, n, semilla)
        for (x, y), c in antes.items():
            if L.get(x, y) == L.pal[2]: L.set(x, y, c)
        return self

    # ---- NENÚFARES, LOTO, RANA --------------------------------------------------------------------------------------
    def nenufar(self, cx, cy, r=7, loto=None, destello=0):
        """Nenúfar A (disco con muesca, sombra tramada). loto = None | «capullo» | «abre1» | «abre2» | «abierta» | «cerrada»
        pone encima el loto C (centrado en (cx−1, cy−2)). Recuerda sus píxeles: tapan el reflejo de la luna y el hielo
        los respeta."""
        L = self.L
        if loto: px = CHI.encima(L, lambda: CLO.nenufar_c(L, cx, cy, r, loto, destello))
        else: px = CHI.encima(L, lambda: M.nenufar(L, cx, cy, r, flor=False))
        self.nenufares.append((cx, cy, r, px)); self.flota |= px
        return self

    def loto(self, cx, cy, estado="abierta", sobre="agua", destello=0, brasa=0):
        """Flor de loto C suelta (recuerdo) o sobre una hoja (sobre=«hoja»). Estados de CLO.FOTOGRAMAS."""
        CLO.loto_c(self.L, cx, cy, estado, sobre, destello, brasa); return self

    def rana(self, cx, cy, r=8, pose="sentada"):
        """Rana C sobre el nenúfar de centro (cx, cy) y radio r. pose: sentada | parpadeo | croa1 | croa2 | prepara | lengua
        | aire (en el salto; (cx, cy) = esquina de la rana) | chapuzon (entra al agua en (cx, cy)) | asoma (solo los ojos)."""
        L = self.L
        if pose == "aire": CR.rana_aire(L, cx, cy)
        elif pose == "chapuzon": CR.chapuzon(L, cx, cy)
        elif pose == "asoma": CR.asoma(L, cx, cy)
        else:
            if pose == "croa2": CR.onda_hoja(L, cx, cy, r)
            CR.rana_c(L, cx + CR.ASIENTO[0], cy + CR.ASIENTO[1], pose, hoja=(cx, cy, r))
        return self

    # ---- CRIATURAS Y DECORADO DE ESTACIÓN (todas B) ----------------------------------------------------------------
    def libelula(self, x, y, volando=True): B.libelula_b(self.L, x, y, volando); return self
    def renacuajos(self, cx, cy, n=4, semilla=2): B.renacuajos_b(self.L, cx, cy, n, semilla); return self
    def garza(self, x, y): B.garza_b(self.L, x, y); return self
    def luciernagas(self, pts): [B.luciernaga_b(self.L, x, y) for x, y in pts]; return self
    def hojas(self, pos=None, n=9, semilla=11):
        """Hojas de otoño B (arce, nervio, ginkgo) con sombra. pos = [(x, y)…] o n posiciones de una semilla."""
        if pos is None:
            r = random.Random(semilla); pos = [(r.randint(6, self.w - 8), r.randint(6, self.h - 8)) for _ in range(n)]
        B.hojas_otono_b(self.L, pos); return self
    def petalos(self, semilla=11, n=16): B.petalos_b(self.L, semilla, n); return self
    def orilla_seca(self, alto=3): B.orilla_seca_b(self.L, alto); return self

    # ---- TOQUES: onda, pienso, burbujas (A) ------------------------------------------------------------------------
    def onda(self, cx, cy, r, fuerza=1.0): M.onda(self.L, cx, cy, r, fuerza); return self
    def pienso(self, pts): M.pienso(self.L, pts); return self
    def burbujas(self, pts): [self.L.set(x, y, M.BURBUJA) for x, y in pts]; return self

    # ---- CLIMA ------------------------------------------------------------------------------------------------------
    def _sobre_base(self, fn):
        """Aplica `fn` (una pieza que solo conoce el agua de 5 tonos: el hielo C) sobre una copia del lienzo con la rampa
        C reducida a esos 5 tonos, y devuelve a su sitio los píxeles que `fn` no tocó: el agua C se conserva donde no
        hay hielo; el hielo ve «agua de A» como cuando se diseñó."""
        L = self.L; r = L.tonos(); b = list(list.__iter__(L.pal))
        q = {r[0]: b[0], r[4]: b[2], r[5]: b[3], r[7]: b[3]}
        orig = [f[:] for f in L.px]; cuant = [[q.get(c, c) for c in f] for f in orig]
        L.px = [f[:] for f in cuant]
        try: fn()
        finally:
            for y in range(L.h):
                for x in range(L.w):
                    if L.px[y][x] == cuant[y][x]: L.px[y][x] = orig[y][x]

    def hielo(self, grado=2, nieva=False, semilla=11):
        """Hielo C. grado 1 = escarcha fina en las 4 esquinas (la mañana más fría del invierno) · 2 = helada (≤ 2 °C): hielo en
        las orillas · 3 = helada fuerte. Escarcha en los nenúfares, nieve en el camino (grado 3) y, con nieva, copos.
        Va después de peces y hojas: los nenúfares y el camino quedan por encima del hielo."""
        G = CHI.GRADOS[grado]; L = self.L
        prot = set(self.flota) | set(self.camino_px); hel = [None]
        def f():
            h = CHI.Helada(L.w, L.h, G[2], semilla, G[3]); hel[0] = h
            if grado == 1: CHI.escarcha_esquinas(L, protegidos=prot); hel[0] = None
            else: CHI.hielo_c(L, h, prot)
            for (cx, cy, r, px) in self.nenufares: CHI.escarcha_hoja(L, cx, cy, r, px, G[4])
            if grado == 3:
                for (x, y) in self.camino_px:
                    if (x, y - 1) not in self.camino_px and B.hsh(x, y, 3) < .8: L.px[y][x] = CHI.NIEVE
            if hel[0]:
                n = 0
                for i in range(400):
                    x, y = int(B.hsh(i, 1, semilla) * (L.w - 4)) + 2, int(B.hsh(i, 2, semilla) * (L.h - 4)) + 2
                    if all(hel[0].zona(x + a, y + b) == (CHI.HIELO, None) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) and L.px[y][x] == CHI.HIELO_F:
                        CHI.destello(L, x, y, n % 2); n += 1
                        if n >= 4: break
            if nieva and hel[0]: CHI.nevada(L, hel[0], prot)
        self._sobre_base(f)
        return self

    def niebla(self, fuerza=1.0, amanecer=0.0, jirones=None, t=0.0):
        """Niebla C (jirones que derivan; 4 escalones fijos). fuerza 0…1 (sube al amanecer, se va a las 10 h); amanecer 0…1
        tiñe las hebras de la luz de la hora. `jirones` por defecto = CN.J_ESCENA escalado al tamaño del lienzo."""
        if jirones is None:
            sx, sy = self.w / W, self.h / H
            jirones = [(cx * sx, cy * sy, lh * sx, hh * sy, v, s) for cx, cy, lh, hh, v, s in CN.J_ESCENA]
        CN.niebla_c(self.L, jirones, t, fuerza, amanecer); return self

    def nube(self, cx, cy, rx, ry):
        """Sombra de nube: forma de varios lóbulos que BAJA UN PELDAÑO la rampa de 8 tonos del agua (B.nube_b solo conocía
        los tonos de B; aquí la tabla `baja` es la de la rampa C) con 2 px de borde tramado."""
        L = self.L; r = L.tonos(); fondo = L.pal[4]
        baja = {r[0]: mix(r[0], fondo, .5), r[1]: r[0], r[2]: r[1], r[3]: r[2], r[4]: r[3], r[5]: r[3], r[6]: r[2], r[7]: r[4]}
        lob = [(cx, cy, 1.0), (cx - rx * .55, cy + ry * .25, .7), (cx + rx * .5, cy + ry * .15, .75), (cx + rx * .1, cy - ry * .5, .6)]
        for y in range(L.h):
            for x in range(L.w):
                fv = max(1 - math.hypot((x - lx) / (rx * s), (y - ly) / (ry * s)) for (lx, ly, s) in lob)
                if fv + (bayer(x, y) - .5) * .25 > 0 and L.px[y][x] in baja: L.px[y][x] = baja[L.px[y][x]]
        return self

    # ---- LUCES (se anotan; `iluminar()` las aplica juntas) ---------------------------------------------------------
    def luna(self, fase=.5, pos=None):
        """Luna C (reflejo con onda, estela, estrellas en luna nueva) + su luz. fase 0 nueva … .5 llena … 1 nueva."""
        cx, cy = pos or self.pos_luna; radio, fuerza = CL.luz_de_luna(fase); t = self.t
        if radio > 0:
            self.luces.append(Z.Luz(cx + CL.vaiven(t) + CL.centro_luz(fase), cy + 1, radio, CL.LUZ_LUNA, fuerza, CL.LUZ_BORDE))
        self.emisores.append(lambda ctx: CL.reflejo(self.L, cx, cy, fase, t, self.flota))
        return self

    def farolillo(self, x, y, papel="naranja", semilla=0, modelo="de-pie"):
        """Farolillo C2 («de pie»; modelo=«cenital» es el C1). Esquina superior izquierda (x, y). Luz de vela + charco,
        reflejo temblón en el agua libre y el sprite encima. De día alumbra casi nada (CFA.DE_DIA)."""
        t, hora = self.t, CFA.DE_DIA[self.momento]
        self.luces += CFA.luces_farol(x, y, papel, t, semilla, modelo, hora)
        self.emisores.append(lambda ctx: CFA.reflejo(self.L, x, y, t, semilla, ctx["es_agua"], modelo))
        self.emisores.append(lambda ctx: CFA.farol(self.L, x, y, papel, t, semilla, modelo))
        return self

    def fuegos(self, cx, cy, r=9, tipo="peonia", edad=3):
        """Un estallido C (tipo peonia|palmera|anillo; edad = fotograma de vida 0…6; a 8 fps). Echa luz cercana + ambiente."""
        paso = int(math.floor(self.t * 4))
        self.luces += CU.luces_estallido(cx, cy, r, tipo, edad)
        self.emisores.append(lambda ctx: CU.estallido(self.L, cx, cy, r, tipo, edad, paso, ctx["tapa"]))
        return self

    def iluminar(self):
        """Aplica TODAS las luces anotadas a la vez (Z.iluminar_varias: se suman como pantallas, los charcos que se pisan
        suben un escalón) y después pinta los emisores en el orden en que se anotaron (reflejo de luna, reflejos y sprites
        de farolillos, estallidos). Los emisores solo se reflejan en agua libre (lo que era agua antes de la luz)."""
        L = self.L; tonos = set(L.pal); antes = [f[:] for f in L.px]
        es_agua = lambda x, y: 0 <= int(x) < L.w and 0 <= int(y) < L.h and antes[int(y)][int(x)] in tonos
        tapa = lambda x, y: 0 <= x < L.w and 0 <= y < L.h and antes[y][x] in tonos
        if self.luces: Z.iluminar_varias(L, self.luces)
        for f in self.emisores: f(dict(es_agua=es_agua, tapa=tapa))
        self.luces, self.emisores = [], []
        return self

    # ---- EVENTOS Y SECRETOS (después de `iluminar`) -----------------------------------------------------------------
    def fugaz(self, fotograma, x0=20, y0=8):
        """Estrella fugaz C, fotograma 0…11 (12 fps = 1 s). (x0, y0) = donde nace la pista (24 px en diagonal suave)."""
        CF.fugaz_c(self.L, x0, y0, fotograma, int(math.floor(self.t * 4))); return self

    CAMINO_FANTASMA = [(70, 52), (82, 62), (104, 64), (128, 58), (152, 50), (176, 46), (250, 40)]
    def fantasma(self, fotograma, pos_luna=None, puntos=None):
        """Pez fantasma C, fotograma 0…119 (12 fps = 10 s): sale de la luna (0–1 s), cruza, y de 8,5 s se disuelve.
        Pinta su propia luz (c/fantasma.py: la distancia se mide a la silueta)."""
        luna = pos_luna or self.pos_luna; cam = CFN.Camino([luna] + list(puntos or self.CAMINO_FANTASMA[1:]))
        s0, s1 = cam.s_de_x(luna[0] + 14), cam.s_de_x(self.w + 20); t = fotograma / 12.0
        k = max(0.0, min(1.0, t / 8.5)); s = s0 + (s1 - s0) * (k * k * (3 - 2 * k) * .55 + k * .45)
        nace = 1.0 if t < 1.0 else 0.0
        dis = max(0.0, min(1.0, (t - 8.5) / 1.5))
        oro = .30 if t < 1.5 else max(0.0, .45 - (t - 1.5) * .1) * (1 - dis)
        CFN.fantasma_c(self.L, cam, s, fase=1.0 + t * 6, tic=int(t * 6), latido=(t * .4) % 1, luna=luna, nace=nace,
                       disuelve=dis, luna_oro=oro, anillo_r=8.0 * t / .8 if t < .8 else None)
        return self

    def hundimiento(self, t, x=34, y=13, variedad="kohaku", semilla=4, visita=True):
        """La despedida del koi viejo C, instante t (s) de ~15 s: quieto → se tumba → se hunde → silueta que se apaga →
        burbuja final y onda → capullo → loto de recuerdo, con el koi más cercano que se acerca. (x, y) = cabeza de
        partida; el loto sale 12 px a la izquierda y a la misma altura. Vale para cualquier variedad (B)."""
        CH.fotograma(self.L, t, visita=visita, pez=dict(variedad=variedad, semilla=semilla), origen=(x - CH.CABEZA0[0], y - CH.CABEZA0[1]))
        return self

# ---- las piezas de luz de la ronda C se escribieron contra el agua de 3 tonos de A/B: dos ajustes a la rampa C ---------
def _luz_agua_rampa(L, cx, cy, r, achatado=.8):
    """Sustituye a CF.luz_agua: «el agua sube un tono cerca de la luz». B/C solo subían profundo→medio→claro; con la rampa
    de 8 tonos son los mismos peldaños (abismo→profundo→medio→claro)."""
    t = L.tonos(); sube = {t[0]: t[1], t[1]: t[2], t[2]: t[3]}; R = int(r) + 2
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            x, y = cx + dx, cy + dy
            if math.hypot(dx, dy / achatado) + (bayer(x, y) - .5) * 1.6 < r:
                c = L.get(x, y)
                if c in sube: L.set(x, y, sube[c])
CF.luz_agua = _luz_agua_rampa

def _luna_dorada_c(L, mx, my, k):
    """Sustituye a CFN.luna_dorada: la luna elegida es la C (otra paleta que la B que usaba el fantasma). Plata → crema,
    mares → oro, limbo → dorado pálido; lo claro de alrededor (estela, estrellas) se dora."""
    if k <= 0: return
    oro = {CL.P_LUNA["L"]: CFN.G1, CL.P_LUNA["c"]: CFN.G1, CL.P_LUNA["m"]: CFN.G3, CL.P_LUNA["s"]: CFN.G2, CL.TERMINADOR: CFN.G3}
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            c = L.get(mx + dx, my + dy)
            if c in oro: L.set(mx + dx, my + dy, mix(c, oro[c], k))
            elif CFN.luminancia(c) > .30: L.set(mx + dx, my + dy, mix(c, CFN.G3, k * .8))
CFN.luna_dorada = _luna_dorada_c

# =====================================================================================================================
# 2. COMPOSICIÓN POR DEFECTO (DISENO §6) Y SUS VARIANTES
# =====================================================================================================================
LOTO_ESTACION = {"primavera": "abierta", "verano": "abierta", "otono": "cerrada", "invierno": "cerrada"}

def escena(momento="dia", t=3.0, estacion="primavera", temp=15.0, cielo=0.0, luna=.5, rana=True, libelula=None,
           farolillos=(), fuegos=(), decorado=True, w=W, h=H):
    """La escena por defecto de DISENO §6 con las piezas elegidas: 2 adultos (kohaku y ogon), un viejo showa, un joven sanke,
    4 alevines, huevos junto al nenúfar grande (con loto), nenúfar pequeño, un tercer nenúfar con la rana, libélula de día,
    luna de noche. `farolillos` = [(x, y, papel)…] y `fuegos` = [(cx, cy, r, tipo, edad)…] se suman a la luna en la misma
    pasada de luz. decorado=True añade el de la estación (pétalos, hojas, hielo, niebla…)."""
    e = Estanque(momento, t, estacion, temp, cielo, luna=(70, 52) if luna is not None else None, w=w, h=h)
    noche = momento == "noche"; lento = .3 if noche else 1.0
    lento *= {"helada": .3, "frio": .6, "calido": 1.2}.get(e.banda[1], 1.0)
    e.fondo()
    e.huevos(143, 29)
    e.pez(60, 26, rad(200), "adulto", "kohaku", 4, curva=.5 * lento, fase=1.0)
    e.pez(120, 56, rad(-15), "adulto", "ogon", 2, curva=-.4 * lento, fase=2.5)
    e.pez(176, 44, rad(120), "viejo", "showa", 9, curva=.25, fase=.5)
    e.pez(88, 66, rad(160), "joven", "sanke", 5, curva=.6 * lento, fase=2.0)
    e.alevines(28, 58)
    estado = LOTO_ESTACION[estacion]
    e.nenufar(158, 24, 8, loto=estado); e.nenufar(22, 16, 5)
    if rana: e.nenufar(104, 14, 8); e.rana(104, 14, 8, "sentada" if t % 6 > .5 else "parpadeo")
    if libelula is None: libelula = momento != "noche" and e.banda[1] in ("templado", "calido", "calor")
    if libelula: e.libelula(126, 36)
    if momento != "noche": pass
    e.burbujas([(184, 34), (183, 31)])
    if decorado: _decorado(e)
    if luna is not None and noche: e.luna(luna)
    for (x, y, papel) in farolillos: e.farolillo(x, y, papel)
    for (cx, cy, r, tp, ed) in fuegos: e.fuegos(cx, cy, r, tp, ed)
    return e.iluminar()

def _decorado(e):
    """Lo que añade la estación (DISENO §8.1) y el clima (§9) a una escena ya pintada."""
    b = e.banda[1]
    if e.estacion == "primavera": e.petalos(); e.renacuajos(186, 68)
    if e.estacion == "verano": e.nenufar(96, 44, 6, loto="abierta"); e.nenufar(190, 62, 6)
    if e.estacion == "otono": e.hojas()
    if b == "helada": e.hielo(3, nieva=e.estacion == "invierno")
    elif b == "frio" and e.momento == "dia" and e.estacion == "invierno": e.niebla(1.0, 0.0)
    elif b == "calor": e.orilla_seca()
    if e.cielo > .5 and b == "templado": e.nube(40, 30, 30, 12)

# =====================================================================================================================
# 3. IMÁGENES
# =====================================================================================================================
FONDO_HOJA = (16, 18, 28); TEXTO = (200, 205, 220)

def hoja(vinetas, cols, esc, titulos=True, sep=2):
    """Cuadrícula de Estanque→imagen con rótulo: vinetas = [(titulo, Estanque)…]."""
    ims = [(t, e.imagen(esc)) for t, e in vinetas]; w, h = ims[0][1].size; cab = 16 if titulos else 0
    filas = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * w + (cols - 1) * sep, filas * (h + cab) + (filas - 1) * sep), FONDO_HOJA); d = ImageDraw.Draw(out)
    for i, (t, im) in enumerate(ims):
        x, y = (i % cols) * (w + sep), (i // cols) * (h + cab + sep)
        out.paste(im, (x, y + cab)); d.text((x + 4, y + 2), t, fill=TEXTO)
    return out

def apilar(ims, sep=4):
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims) + sep * (len(ims) - 1)), FONDO_HOJA); y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height + sep
    return out

def estaciones():
    """Primavera 14 °C, verano 24 °C, otoño 13 °C, invierno 6 °C (frío; niebla de mañana), y una fila de helada fuerte (−1 °C)."""
    filas = [("primavera 14 C (templado)", dict(estacion="primavera", temp=14)),
             ("verano 24 C (calido)", dict(estacion="verano", temp=24)),
             ("otono 13 C (templado)", dict(estacion="otono", temp=13)),
             ("invierno 6 C (frio) + niebla de la manana", dict(estacion="invierno", temp=6)),
             ("invierno, helada fuerte -1 C (hielo, escarcha en las hojas, copos)", dict(estacion="invierno", temp=-1))]
    out = []
    for tit, kw in filas:
        e = escena("dia", 3.0, rana=kw["estacion"] in ("primavera", "verano"), **kw)
        im = e.imagen(3); cab = Image.new("RGB", (im.width, im.height + 14), FONDO_HOJA)
        cab.paste(im, (0, 14)); ImageDraw.Draw(cab).text((4, 1), tit, fill=TEXTO); out.append(cab)
    return apilar(out)

def clima():
    """Las 5 bandas de DISENO §9 en ventanas de 106×50 (×5)."""
    def pan(banda_, temp):
        e = Estanque("dia", 2.0, temp=temp, w=106, h=50); e.fondo(algas=False, camino=0); b = e.banda[1]
        if b == "helada":
            e.pez(44, 24, .2, "adulto", "kohaku", 4, curva=.1); e.nenufar(84, 14, 7)
        elif b == "frio": e.pez(44, 24, .2, "adulto", "kohaku", 4, curva=.2); e.nenufar(84, 14, 7, loto="cerrada")
        elif b == "templado": e.pez(44, 22, .2, "adulto", "kohaku", 4, curva=.35, fase=1); e.nenufar(84, 14, 7, loto="abierta")
        elif b == "calido":
            e.pez(46, 28, -.3, "adulto", "kohaku", 4, curva=.5, fase=2); e.nenufar(84, 14, 7, loto="abierta"); e.libelula(14, 10)
        else:
            e.pez(36, 22, 2.6, "adulto", "kohaku", 4, curva=.2); e.nenufar(34, 20, 9); e.nenufar(84, 14, 7, loto="cerrada")
            e.onda(70, 36, 3, .8); e.burbujas([(70, 36)])
        if b == "helada": e.hielo(2)
        elif b == "frio": e.niebla(1.0)
        elif b == "templado": e.nube(30, 30, 24, 10)
        elif b == "calor": e.orilla_seca()
        return banda_, e.iluminar()
    return hoja([pan("helada <= 2 C", 0), pan("frio 3-9 C", 6), pan("templado 10-19 C", 15), pan("calido 20-27 C", 24),
                 pan("calor >= 28 C", 31)], 3, 4)

def variedades():
    """Las 8 variedades finales en adulto (B salvo asagi y bekko = C), mismo encuadre que variedad B (46×30 ×6)."""
    v = []
    for i, nombre in enumerate(VARIEDADES):
        e = Estanque("dia", 2.0 + i, w=46, h=30); e.pez(32, 15, 0.0, "adulto", nombre, 4 + i, curva=.3, fase=1.0)
        v.append((nombre, e))
    return hoja(v, 4, 6)

def etapas():
    """Huevo → alevín → joven → adulto → viejo (kohaku) con el agua C."""
    v = []
    for i, n in enumerate(ETAPAS):
        e = Estanque("dia", 1.0 + i, w=46, h=30)
        if n == "huevo": e.huevos(20, 15, 6)
        elif n == "alevin": e.alevines(14, 12)
        else: e.pez(30 if n == "joven" else 38, 15, 0.0, n, "kohaku", 4, curva=.25, fase=1.2)
        v.append((n, e))
    return hoja(v, 5, 4)

def hundimiento_tira():
    """La secuencia C (≈ 15 s) en ventanas de 44×26 (×6): día/kohaku, y noche/showa."""
    dia = [1.5, 4.7, 6.3, 8.0, 10.0, 12.4, 13.5, 14.5]; noche = [4.7, 6.3, 8.0, 14.5]
    v = []
    for i, tt in enumerate(dia):
        e = Estanque("dia", 1.0 + i, w=44, h=26); e.hundimiento(tt); v.append(("dia %s s" % str(tt).replace(".", ","), e))
    for i, tt in enumerate(noche):
        e = Estanque("noche", 1.0 + i, w=44, h=26, luna=None); e.hundimiento(tt, variedad="showa", semilla=9)
        v.append(("noche, showa %s s" % str(tt).replace(".", ","), e))
    return hoja(v, 4, 6)

def secretos():
    """Luna (fases), estrella fugaz, pez fantasma y farolillos en ventanas, para comprobar que conviven con el agua C."""
    v = []
    for i, f in enumerate((0.0, .15, .32, .5, .72)):
        e = Estanque("noche", 2.0, w=44, h=36, luna=(22, 14)); e.fondo(algas=False, camino=0)
        e.luna(f, (22, 14)); v.append(("luna fase %.2f" % f, e.iluminar()))
    for k in (3, 7, 9):
        e = Estanque("noche", 2.0, w=60, h=36, luna=None); e.fugaz(k, 8, 6); v.append(("fugaz %d" % k, e))
    return hoja(v, 4, 4)

def fantasma_tira():
    v = []
    for k in (4, 20, 50, 80, 105):
        e = Estanque("noche", 7.5 + k / 12.0)
        e.fondo(); e.pez(120, 56, rad(-15), "adulto", "kohaku", 4, curva=-.1, fase=2.5); e.nenufar(158, 24, 8, loto="cerrada")
        e.luna(.5); e.iluminar(); e.fantasma(k); v.append(("fantasma %d" % k, e))
    return hoja(v, 1, 3)

def main(out):
    os.makedirs(out, exist_ok=True)
    g = lambda n, im: (im.save(os.path.join(out, n)), print(n, im.size))
    for m in ("dia", "tarde", "noche"): g("escena-%s.png" % m, escena(m).imagen(5))
    g("escena-noche-cumple.png", escena("noche", farolillos=[(44, 48, "naranja"), (118, 30, "coral"), (182, 12, "crema")]).imagen(5))
    g("escena-nochevieja.png", escena("noche", fuegos=[(38, 9, 9, "peonia", 3), (126, 16, 7, "palmera", 2), (150, 56, 7, "anillo", 4)]).imagen(5))
    g("estaciones.png", estaciones()); g("clima.png", clima()); g("variedades.png", variedades()); g("etapas.png", etapas())
    g("hundimiento.png", hundimiento_tira()); g("secretos.png", secretos()); g("fantasma.png", fantasma_tira())

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
