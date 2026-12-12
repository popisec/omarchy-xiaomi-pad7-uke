# Arte del widget del actualizador: propuesta B «Un obrerito que trabaja», elegida por el dueño el 6-dic-2026.
# Copiado de docs/diseno/20261206-actualizador/ronda1/genB.py (funciones y escenas, sin la página HTML).
# Genera B.html: el obrerito que trabaja (pixel art con SVG <rect>, animado con steps()).
import math

C = {  # clave -> variable CSS
    'W': 'texto-fuerte', 'T': 'texto', 'L': 'apagado', 'V': 'acento', 'k': 'fondo', '2': 'fondo2',
    'A': 'acento', 'Y': 'amarillo', 'G': 'verde', 'R': 'rojo', 'M': 'magenta', 'C': 'cian',
    'O': 'claude', 'o': 'claude-osc', 'P': 'claude-cla',
    'E': 'buho', 'e': 'buho-osc', 'F': 'buho-cla',
}
GW, GH = 32, 16  # rejilla de escena (arte)


class F:
    def __init__(s, w=GW, h=GH):
        s.w, s.h, s.p = w, h, {}

    def px(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.p[(x, y)] = c

    def rect(s, x, y, w, h, c):
        for i in range(w):
            for j in range(h):
                s.px(x + i, y + j, c)

    def art(s, rows, x, y, flip=False):
        for j, r in enumerate(rows):
            if flip:
                r = r[::-1]
            for i, ch in enumerate(r):
                if ch not in '. ':
                    s.px(x + i, y + j, ch)

    def line(s, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for t in range(n + 1):
            s.px(round(x0 + (x1 - x0) * t / max(n, 1)), round(y0 + (y1 - y0) * t / max(n, 1)), c)


# ---------- obrerito ----------
ARMS = {
    'down': [(1, 7), (1, 8), (7, 7), (7, 8)],
    'front': [(1, 7), (1, 8), (7, 7), (8, 7)],
    'up': [(1, 7), (0, 6), (0, 5), (7, 7), (8, 6), (8, 5)],
    'wave': [(1, 7), (1, 8), (7, 7), (8, 6), (8, 5)],
    'wave2': [(1, 7), (1, 8), (7, 7), (8, 6), (9, 5)],
    'tool': [(1, 7), (1, 8), (7, 8), (8, 8)],
    'toolup': [(1, 7), (1, 8), (7, 7), (8, 7)],
}
LEGS = {
    'stand': [(3, 10), (3, 11), (5, 10), (5, 11)],
    'runA': [(3, 10), (2, 11), (5, 10), (6, 11)],
    'runB': [(4, 10), (4, 11), (3, 10), (5, 11)],
    'sit': [(2, 10), (3, 10), (5, 10), (6, 10), (7, 10)],
}


def obrero(f, x, y, visor='V', eyes='r', arms='down', legs='stand', ant='A', casco=False, sit=False):
    if sit:
        y += 1
    if casco:
        f.rect(x + 2, y, 5, 1, 'Y'); f.rect(x + 1, y + 1, 7, 1, 'Y'); f.rect(x, y + 2, 9, 1, 'Y')
    elif ant:
        f.px(x + 4, y, ant)
    f.rect(x + 2, y + 1, 5, 1, 'W') if not casco else None
    if not casco:
        f.rect(x + 1, y + 2, 7, 1, 'W')
    f.rect(x + 1, y + 3, 7, 2, 'W')
    f.rect(x + 2, y + 3, 5, 2, visor)
    if eyes == 'r':
        f.px(x + 4, y + 4, 'k'); f.px(x + 6, y + 4, 'k')
    elif eyes == 'f':
        f.px(x + 3, y + 4, 'k'); f.px(x + 5, y + 4, 'k')
    elif eyes == 'l':
        f.px(x + 2, y + 4, 'k'); f.px(x + 4, y + 4, 'k')
    elif eyes == 'feliz':
        f.px(x + 3, y + 3, 'k'); f.px(x + 5, y + 3, 'k')
    f.rect(x + 1, y + 5, 7, 1, 'W')
    f.rect(x + 2, y + 6, 5, 1, 'W')
    f.rect(x + 2, y + 7, 5, 3 if not sit else 2, 'T')
    f.px(x + 4, y + 8, 'C')
    for (a, b) in ARMS[arms]:
        f.px(x + a, y + b, 'L')
    lg = LEGS['sit' if sit else legs]
    for (a, b) in lg:
        f.px(x + a, y + b - (1 if sit else 0), 'L')


def caja(f, x, y, c='Y'):
    f.rect(x, y, 4, 3, c)
    f.px(x + 1, y, 'L'); f.px(x + 2, y, 'L')


def pila(f, x, n, c='Y', ground=15):
    for i in range(n):
        caja(f, x, ground - 2 - 4 * i, c)


def nube(f, x, y):
    f.art(['.TT.TT.', 'TTTTTTT', '.TTTTT.'], x, y)


def zeta(f, x, y, c='L'):
    f.art([c * 4, '..' + c + '.', '.' + c + '..', c * 4], x, y)


def check(f, x, y, c='G'):
    f.art(['....' + c, '...' + c + '.', c + '.' + c + '..', '.' + c + '...'], x, y)


# ---------- mascotas ----------
PULPO = [
    '..PPPPPPOO..',
    '..OkOOOOkO..',
    '..OkOOOOkO..',
    '..OOOOOOOO..',
    '..oooooooo..',
    '..o.o..o.o..',
    '..o.o..o.o..',
]


def pulpo(f, x, y, brazos='medio', ojos='abiertos', alt=0, triste=False):
    rows = [r for r in PULPO]
    if triste:
        y += 1
        rows = ['..OOOOOOOO..', '..OOOOOOOO..', '..OkkOOkkO..', '..OOOOOOOO..', '..oooooooo..', '..o.o..o.o..']
    if ojos == 'feliz':
        rows[2] = '..OOOOOOOO..'
    f.art(rows, x, y)
    if brazos == 'medio':
        f.rect(x, y + 2, 2, 2, 'O'); f.rect(x + 10, y + 2, 2, 2, 'O')
    elif brazos == 'tecleaA':
        f.rect(x, y + 2, 2, 2, 'O'); f.rect(x + 10, y + 3, 2, 2, 'O')
    elif brazos == 'tecleaB':
        f.rect(x, y + 3, 2, 2, 'O'); f.rect(x + 10, y + 2, 2, 2, 'O')
    elif brazos == 'arriba':
        f.rect(x, y, 2, 2, 'O'); f.rect(x + 10, y, 2, 2, 'O'); f.px(x, y - 1, 'P'); f.px(x + 11, y - 1, 'P')
    elif brazos == 'caidos':
        f.rect(x, y + 3, 2, 2, 'o'); f.rect(x + 10, y + 3, 2, 2, 'o')


BUHO = [
    '.e......e.',
    '.eEEEEEEe.',
    'EFFFEEFFFE',
    'EFkFEEFkFE',
    'EFFFYYFFFE',
    'eEEEYYEEEe',
    'eEFFFFFFEe',
    '.eEFFFFEe.',
    '..Y....Y..',
]


def buho(f, x, y, alas='plegadas', mira='c', triste=False):
    rows = [r for r in BUHO]
    if mira == 'izq':
        rows[3] = 'EkFFEEkFFE'
    elif mira == 'der':
        rows[3] = 'EFFkEEFFkE'
    if triste:
        rows[2] = 'EEEEEEEEEE'; rows[3] = 'EkkkEEkkkE'; rows[0] = '..........'
    f.art(rows, x, y)
    if alas == 'abiertas':
        f.rect(x - 2, y + 4, 2, 1, 'e'); f.rect(x - 3, y + 3, 1, 1, 'e')
        f.rect(x + 10, y + 4, 2, 1, 'e'); f.rect(x + 12, y + 3, 1, 1, 'e')
    elif alas == 'abajo':
        f.rect(x - 1, y + 5, 1, 3, 'e'); f.rect(x + 10, y + 5, 1, 3, 'e')
    elif alas == 'tecleaA':
        f.rect(x + 10, y + 5, 2, 1, 'e')
    elif alas == 'tecleaB':
        f.rect(x - 2, y + 5, 2, 1, 'e')


def portatil(f, x, y, fr):
    f.rect(x, y, 5, 4, 'L')
    f.rect(x + 1, y + 1, 3, 2, '2')
    f.px(x + 1, y + 1 + (fr % 2), 'T'); f.px(x + 2, y + 1 + ((fr + 1) % 2), 'G' if fr == 3 else 'T')
    f.rect(x - 1, y + 4, 7, 1, 'T')


# ---------- escenas ----------
def esc_al_dia(i):
    f = F(); obrero(f, 10, 4, visor='L', eyes=None, ant='L', sit=True)
    zeta(f, 20, 7 if i == 0 else 6); zeta(f, 24, 3) if i == 1 else None
    return f


def esc_comprobando(i):
    f = F(); obrero(f, 12, 4, eyes='f', ant='W' if i else 'A')
    f.px(16, 2, 'A') if i == 0 else None
    if i == 0:
        for p in [(15, 2), (16, 1), (17, 2)]: f.px(*p, 'A')
    else:
        for p in [(13, 2), (14, 1), (15, 0), (16, 0), (17, 0), (18, 1), (19, 2)]: f.px(*p, 'A')
    nube(f, 24, 1)
    return f


def esc_disponible(i):
    f = F(); pila(f, 2, 2); caja(f, 7, 13)
    obrero(f, 14, 4, eyes='f', arms='wave' if i == 0 else 'wave2')
    return f


def esc_sin_red(i):
    f = F(); obrero(f, 6, 4, visor='L', eyes='f', ant='L', sit=True)
    f.line(17, 14, 23, 14, 'L'); f.rect(24, 13, 2, 3, 'T'); f.px(26, 13, 'L'); f.px(26, 15, 'L')
    f.rect(29, 11, 2, 5, 'L'); f.px(28, 12, 'k')
    return f


def esc_bloqueado(i):
    f = F(); obrero(f, 3, 4, eyes='r', casco=True, sit=True)
    for xx in range(16, 30):
        f.rect(xx, 8, 1, 3, 'Y' if (xx // 2) % 2 == 0 else 'R')
    f.rect(17, 11, 1, 5, 'L'); f.rect(28, 11, 1, 5, 'L')
    return f


def esc_descargando(i):
    f = F(); nube(f, 0, 0)
    f.px(3, 5 + (i % 2), 'A'); f.rect(2, 4 + (i % 2), 3, 1, 'A') if False else None
    f.art(['.A.', 'AAA'][::-1] if False else ['AAA', '.A.'], 2, 4 + (i % 2))
    y = 4 if i % 2 == 0 else 3
    obrero(f, 9, y, eyes='r', arms='front', legs='runA' if i % 2 == 0 else 'runB')
    caja(f, 18, y + 6)
    off = i % 4
    for k in range(2):
        f.rect(6 - ((off + k * 2) % 4), 10 + k * 3, 2, 1, 'L')
    pila(f, 26, 2)
    return f


def esc_instalando(i, c='Y', n=2):
    f = F(); pila(f, 1, 2, c)
    x = 12
    if i == 0:
        obrero(f, x, 4, eyes='r', arms='up'); caja(f, x + 3, 0, c)
        pila(f, 26, n, c)
    elif i == 1:
        obrero(f, x, 4, eyes='r', arms='front'); caja(f, 21, 1, c)
        pila(f, 26, n, c)
    else:
        obrero(f, x, 4, eyes='r', arms='down')
        pila(f, 26, n + 1, c)
        if i == 2:
            f.px(25, 15 - 4 * n - 3, 'W'); f.px(30, 15 - 4 * n - 3, 'W')
    return f


def esc_preparando(i):
    f = F(); obrero(f, 6, 4, eyes='r', arms='front'); caja(f, 15, 10)
    if i >= 1:
        for p in [(22, 10), (24, 10), (25, 11), (22, 12), (24, 12)] if i == 1 else []:
            f.px(*p, 'L')
    if i == 2:
        f.rect(22, 10, 4, 1, 'L'); f.rect(22, 12, 4, 1, 'L'); f.px(22, 11, 'L'); f.px(25, 11, 'L')
    if i == 3:
        f.rect(22, 10, 4, 3, 'W'); f.px(23, 10, 'L'); f.px(24, 10, 'L')
    f.art(['.CC.', 'CCCC', 'CCCC', '.CC.'], 27, 11) if i == 3 else None
    return f


def esc_configurando(i):
    f = F(); obrero(f, 9, 4, eyes='r', arms='tool' if i == 0 else 'toolup')
    if i == 0:
        f.line(18, 12, 21, 12, 'W')
    else:
        f.line(18, 11, 21, 9, 'W')
    g = ['..T.T..', '.TTTTT.', 'TTTTTTT', '.TTkTT.', 'TTTTTTT', '.TTTTT.', '..T.T..'] if i == 0 else \
        ['.T...T.', 'TTTTTTT', '.TTTTT.', '.TTkTT.', '.TTTTT.', 'TTTTTTT', '.T...T.']
    f.art(g, 22, 8)
    if i == 1:
        f.px(21, 7, 'Y'); f.px(29, 6, 'Y')
    else:
        f.px(30, 9, 'Y')
    return f


def esc_verificando(i):
    f = F(); pila(f, 26, 3)
    obrero(f, 11, 4, eyes='r', arms='front')
    cy = [13, 9, 5][i]
    f.line(20, 11, 24, cy + 2, 'L')
    f.art(['.CC.', 'C..C', 'C..C', '.CC.'], 25, cy - 1)
    for k in range(i):
        f.px(31, [14, 10][k] if k < 2 else 6, 'G')
    return f


def esc_hecho(i):
    f = F(); pila(f, 26, 3)
    if i in (0, 2):
        obrero(f, 12, 3, visor='G', eyes='feliz', arms='up')
    else:
        obrero(f, 12, 4, visor='G', eyes='feliz', arms='down')
    check(f, 26, 0)
    return f


def esc_reinicio(i):
    f = F(); obrero(f, 6, 4, eyes='r', arms='front')
    f.rect(18, 1, 9, 8, 'Y'); f.rect(22, 9, 1, 7, 'L')
    f.art(['.kkk.', 'k...k', 'k....', 'k...k', '.kkk.'], 20, 2)
    f.art(['kkk', '.k.'], 23, 3) if False else f.art(['.kk', 'kk.'], 24, 2)
    return f


def esc_error(i):
    f = F(); obrero(f, 4, 4, visor='R', eyes='f', sit=True)
    caja(f, 18, 13); caja(f, 25, 13); f.rect(22, 10, 3, 3, 'Y'); f.px(23, 10, 'L')
    if i == 0:
        f.rect(8, 0, 1, 2, 'R'); f.px(8, 3, 'R')
    return f


def esc_reparando(i, quien='claude'):
    f = F(); obrero(f, 0, 4, visor='Y', eyes='r', sit=True)
    if quien == 'claude':
        pulpo(f, 11, 8, brazos='tecleaA' if i % 2 == 0 else 'tecleaB')
    else:
        buho(f, 12, 6, alas='tecleaA' if i % 2 == 0 else 'tecleaB', mira='der')
    portatil(f, 25, 10, i)
    return f


def esc_arreglado(i, quien='claude'):
    f = F(); obrero(f, 0, 4, visor='G', eyes='feliz', sit=True)
    if quien == 'claude':
        pulpo(f, 13, 8 - (i % 2), brazos='arriba', ojos='feliz')
    else:
        buho(f, 13, 6 - (i % 2), alas='abiertas')
    if i % 2:
        f.px(11, 4, 'Y'); f.px(28, 3, 'Y'); f.px(30, 8, 'P' if quien == 'claude' else 'F')
    return f


def esc_rendido(i, quien='claude'):
    f = F(); obrero(f, 0, 4, visor='R', eyes='f', sit=True)
    if quien == 'claude':
        pulpo(f, 12, 8, brazos='caidos', triste=True)
    else:
        buho(f, 12, 7, alas='abajo', triste=True)
    portatil(f, 25, 10, 0)
    f.px(24 if quien == 'claude' else 23, 7 + (i % 2), 'C')
    return f


# ---------- mascotas solas (panel) ----------
MW, MH = 18, 12


def m_frames(quien, accion):
    fr = []
    if accion == 'aparecer':
        for k in range(4):
            f = F(MW, MH)
            if quien == 'claude':
                pulpo(f, 3, [10, 8, 5, 5][k])
                if k == 3:
                    for p in [(1, 3), (16, 4), (2, 10), (15, 10)]: f.px(*p, 'P')
            else:
                buho(f, 4, [-7, -3, 1, 3][k], alas='abiertas' if k % 2 == 0 else 'abajo')
            fr.append(f)
    elif accion == 'trabajar':
        for k in range(4):
            f = F(MW, MH)
            if quien == 'claude':
                pulpo(f, 0, 5, brazos='tecleaA' if k % 2 == 0 else 'tecleaB')
            else:
                buho(f, 0, 3, alas='tecleaA' if k % 2 == 0 else 'tecleaB', mira='der' if k < 2 else 'c')
            portatil(f, 12, 6, k)
            fr.append(f)
    elif accion == 'celebrar':
        for k in range(2):
            f = F(MW, MH)
            if quien == 'claude':
                pulpo(f, 3, 5 - k * 2, brazos='arriba' if k else 'medio', ojos='feliz')
            else:
                buho(f, 4, 3 - k * 2, alas='abiertas' if k else 'plegadas')
            if k:
                for p in [(1, 1), (16, 2), (0, 7), (17, 8)]: f.px(*p, 'Y')
            fr.append(f)
    elif accion == 'rendirse':
        for k in range(2):
            f = F(MW, MH)
            if quien == 'claude':
                pulpo(f, 3, 5, brazos='caidos', triste=True)
                f.px(15, 3 + k, 'C')
            else:
                buho(f, 4, 3, alas='abajo', triste=True)
                f.px(15, 2 + k, 'C')
            fr.append(f)
    return fr


# ---------- render ----------
def svg_strip(frames, px, fps, cls=''):
    n = len(frames)
    w, h = frames[0].w, frames[0].h
    groups = {}
    for i, f in enumerate(frames):
        for y in range(h):
            x = 0
            while x < w:
                c = f.p.get((x, y))
                if c is None:
                    x += 1; continue
                x2 = x
                while x2 + 1 < w and f.p.get((x2 + 1, y)) == c:
                    x2 += 1
                groups.setdefault(c, []).append(f'<rect x="{i * w + x}" y="{y}" width="{x2 - x + 1}" height="1"/>')
                x = x2 + 1
    body = ''.join(f'<g style="fill:var(--{C[c]})">{"".join(r)}</g>' for c, r in groups.items())
    anim = f' class="dB-an" style="--n:{n};--d:{n / fps:.3f}s"' if n > 1 else ''
    return (f'<div class="dB-vp {cls}" style="width:{w * px}px;height:{h * px}px">'
            f'<svg{anim} width="{w * px * n}" height="{h * px}" viewBox="0 0 {w * n} {h}" shape-rendering="crispEdges">{body}</svg></div>')


def seq(fn, order):
    cache = {}
    return [cache.setdefault(k, fn(k)) for k in order]


# estado: (nombre, frames, fps, texto, color-clase)
EST = [
    ('al-dia', seq(esc_al_dia, [0, 1]), 1, '', ''),
    ('comprobando', seq(esc_comprobando, [0, 1]), 3, 'busca', 'apag'),
    ('disponible', seq(esc_disponible, [0, 1, 0, 1, 0, 0, 0, 0]), 4, '26', 'acento big'),
    ('sin-red', [esc_sin_red(0)], 1, 'sin red', 'apag'),
    ('bloqueado', [esc_bloqueado(0)], 1, 'bat 12%', 'amarillo'),
    ('descargando', seq(esc_descargando, [0, 1, 2, 3]), 8, '11/26', 'acento'),
    ('preparando', seq(esc_preparando, [0, 1, 2, 3, 3]), 5, 'copia', 'cian'),
    ('instalando', seq(esc_instalando, [0, 1, 2, 3]), 5, '11/26', 'acento'),
    ('configurando', seq(esc_configurando, [0, 1]), 5, '2/5', 'acento'),
    ('apps', seq(lambda k: esc_instalando(k, 'M', 1), [0, 1, 2, 3]), 5, '2/4', 'magenta'),
    ('extras', seq(lambda k: esc_instalando(k, 'C', 0), [0, 1, 2, 3]), 5, '1/2', 'cian'),
    ('verificando', seq(esc_verificando, [0, 1, 2]), 4, '26', 'acento'),
    ('hecho', seq(esc_hecho, [0, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1]), 6, '26 ✓', 'verde'),
    ('reinicio', [esc_reinicio(0)], 1, 'reiniciar', 'amarillo'),
    ('error', seq(esc_error, [0, 1]), 2, 'error', 'rojo'),
    ('reparando · Claude', seq(esc_reparando, [0, 1, 2, 3]), 6, 'Claude', 'claude'),
    ('reparando · otra IA', seq(lambda k: esc_reparando(k, 'buho'), [0, 1, 2, 3]), 6, 'IA', 'buho'),
    ('reparado', seq(esc_arreglado, [0, 1]), 4, 'listo', 'verde'),
    ('se rinde', seq(esc_rendido, [0, 1]), 2, 'falló', 'rojo'),
    ('se rinde · otra IA', seq(lambda k: esc_rendido(k, 'buho'), [0, 1]), 2, 'falló', 'rojo'),
]
ESTD = {e[0]: e for e in EST}
