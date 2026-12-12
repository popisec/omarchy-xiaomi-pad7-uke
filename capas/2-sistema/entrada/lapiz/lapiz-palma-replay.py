#!/usr/bin/env python3
"""lapiz-palma-replay.py — reproduce un volcado LAPIZ_RAWDUMP por PenSession y cuenta los «dientes de peine» con la punta apoyada (26-oct).

Uso: lapiz-palma-replay.py volcado.bin [thp_pen_viejo.py]
Diente = paso de mas de UMBRAL unidades (10 = 1 px) que vuelve en <= 6 frames a menos de UMBRAL/2 del punto de partida. Con un segundo
argumento compara con otro decodificador (p. ej. `git show <rev>:deploy/lapiz/thp_pen.py`).
"""
import importlib.util, os, struct, sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thp_pen
import uke_pen

UMBRAL = 600


def load(path):
    b = open(path, "rb").read()
    i, out = 0, []
    while i + 10 <= len(b):
        t, n = struct.unpack_from("<dH", b, i)
        i += 10
        F = b[i:i + n]
        i += n
        if len(F) >= 0x14 and struct.unpack_from("<H", F, 8)[0] == thp_pen.MAGIC_PEN:   # el volcado trae tambien tramas tactiles (0x4BF)
            out.append((t, F))
    return out


def run(frames, parse):
    with mock.patch.object(uke_pen.thp_pen, "parse", parse):
        s = uke_pen.PenSession()
        pts, touching = [], False
        for t, F in frames:
            for e in s.feed_frame(F, t):
                if e[0] == "touch":
                    touching = e[1]
                    if not touching:
                        pts.append(None)
                elif e[0] == "pos" and touching:
                    pts.append((t, e[1], e[2]))
            s.tick(t)
    return pts


def teeth(pts):
    n = 0
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        if a is None or b is None:
            continue
        if max(abs(b[1] - a[1]), abs(b[2] - a[2])) <= UMBRAL:
            continue
        for c in pts[i + 1:i + 7]:
            if c is None:
                break
            if max(abs(c[1] - a[1]), abs(c[2] - a[2])) <= UMBRAL / 2:
                n += 1
                break
    return n


def main():
    frames = load(sys.argv[1])
    dec = [("actual", thp_pen.parse)]
    if len(sys.argv) > 2:
        spec = importlib.util.spec_from_file_location("thp_pen_otro", sys.argv[2])
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        dec.insert(0, (os.path.basename(sys.argv[2]), m.parse))
    print("%d frames, %.1f s" % (len(frames), frames[-1][0] - frames[0][0] if frames else 0))
    for name, parse in dec:
        pts = run(frames, parse)
        steps = [max(abs(b[1] - a[1]), abs(b[2] - a[2])) for a, b in zip(pts, pts[1:]) if a and b]
        print("%-16s puntos con punta %5d  dientes %3d  pasos >%d u: %d  paso max %d u" % (
            name, sum(1 for p in pts if p), teeth(pts), UMBRAL, sum(1 for d in steps if d > UMBRAL), max(steps or [0])))


if __name__ == "__main__":
    main()
