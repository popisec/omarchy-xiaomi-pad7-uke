#!/usr/bin/env python3
"""lapiz-hyprlag.py — retraso uinput -> Hyprland (25-oct-2026). Solo lee.

Registra a la vez (CLOCK_MONOTONIC) las posiciones del nodo uinput «uke Focus Pen» y la posicion del cursor que tiene Hyprland
(`cursorpos` por su socket de control, ~100 Hz). Con el lapiz escribiendo, el cursor sigue al lapiz: el desfase que mejor alinea las dos
series es lo que tarda Hyprland en procesar la entrada (cola del compositor). Ejecutar como root; lee el socket de la sesion de omarchy.
Uso: lapiz-hyprlag.py [segundos] [fichero]   -> lineas «E t x y» (px del panel) y «C t x y» (coordenadas logicas de Hyprland)
Analisis: lapiz-hyprlag.py --ana fichero
"""
import fcntl, glob, os, re, select, socket, struct, sys, time


def record(sec, out):
    dev = None
    for blk in open("/proc/bus/input/devices").read().split("\n\n"):
        if 'Name="uke Focus Pen"' in blk:
            m = re.search(r"event(\d+)", blk)
            dev = "/dev/input/event" + m.group(1) if m else None
    efd = os.open(dev, os.O_RDONLY | os.O_NONBLOCK)
    fcntl.ioctl(efd, 0x400445a0, struct.pack("i", 1))
    sock = sorted(glob.glob("/run/user/1001/hypr/*/.socket.sock"), key=os.path.getmtime)[-1]
    cur, end, nxt = {}, time.monotonic() + sec, 0.0
    with open(out, "w") as f:
        while time.monotonic() < end:
            now = time.monotonic()
            r, _, _ = select.select([efd], [], [], max(0.0, nxt - now))
            if r:
                data = os.read(efd, 24 * 256)
                for i in range(0, len(data) - 23, 24):
                    s, us, t, c, v = struct.unpack("qqHHi", data[i:i + 24])
                    if t == 3 and c in (0, 1):
                        cur[c] = v
                    elif t == 0 and cur:
                        f.write("E %.6f %d %d\n" % (s + us / 1e6, cur.get(0, -1), cur.get(1, -1)))
                    elif t == 1 and c == 0x14A:
                        f.write("T %.6f %d\n" % (s + us / 1e6, v))
            now = time.monotonic()
            if now >= nxt:
                nxt = now + 0.01
                c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                try:
                    c.connect(sock)
                    c.sendall(b"cursorpos")
                    rep = c.recv(256).decode()
                    t1 = time.monotonic()
                    m = re.match(r"\s*(-?[\d.]+),\s*(-?[\d.]+)", rep)
                    if m:
                        f.write("C %.6f %s %s\n" % ((now + t1) / 2, m.group(1), m.group(2)))
                except OSError:
                    pass
                finally:
                    c.close()


def analyse(path):
    E, C, T = [], [], []
    for ln in open(path):
        p = ln.split()
        if p[0] == "E":
            E.append((float(p[1]), int(p[2]), int(p[3])))
        elif p[0] == "C":
            C.append((float(p[1]), float(p[2]), float(p[3])))
        elif p[0] == "T":
            T.append((float(p[1]), int(p[2])))
    if not E or not C:
        sys.exit("sin datos")
    # escala lineal E(px panel) -> C(logico) por minimos cuadrados con desfase 0 (rotacion 0: x->x, y->y)
    import bisect
    et = [e[0] for e in E]

    def epos(t):
        i = bisect.bisect_right(et, t) - 1
        return E[i] if i >= 0 else None

    def fit(lag, CC):
        pairs = [(epos(t - lag), x, y) for t, x, y in CC if t - lag > et[0]]
        pairs = [(e, x, y) for e, x, y in pairs if e and e[1] >= 0 and e[2] >= 0]
        if len(pairs) < 20:
            return None
        res = []
        for k, ci in ((1, 1), (2, 2)):
            xs = [p[0][k] for p in pairs]; ys = [p[ci] for p in pairs]
            n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
            vx = sum((a - mx) ** 2 for a in xs) or 1
            a = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / vx
            b = my - a * mx
            res.append(sum((a * xx + b - yy) ** 2 for xx, yy in zip(xs, ys)) / n)
        return sum(res), len(pairs)

    lags = list(range(0, 200, 2)) + list(range(200, 5000, 20))

    def best(CC):
        bb = None
        for ms in lags:
            r = fit(ms / 1000, CC)
            if r and (bb is None or r[0] < bb[1]):
                bb = (ms, r[0], r[1])
        return bb

    b = best(C)
    print("desfase uinput -> cursor de Hyprland que mejor alinea: %d ms (error cuadratico %.1f, %d muestras de cursor, %d de uinput)" % (
        b[0], b[1], b[2], len(E)))
    t0 = C[0][0]
    while t0 < C[-1][0]:                                       # por tramos de 2 s: ¿crece la cola?
        sub = [c for c in C if t0 <= c[0] < t0 + 2]
        moving = len(set((round(c[1]), round(c[2])) for c in sub)) > 20
        bb = best(sub) if len(sub) > 50 and moving else None
        if bb:
            print("  tramo %5.0f s: %4d ms" % (t0 - C[0][0], bb[0]))
        t0 += 2


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--ana":
        analyse(sys.argv[2])
    else:
        record(float(sys.argv[1]) if len(sys.argv) > 1 else 60, sys.argv[2] if len(sys.argv) > 2 else "/root/lapiz-hyprlag.log")
