#!/usr/bin/env python3
"""Resumen del registro UKE_GESTURE_LOG por gesto. Uso: frames.py app.log gestos.txt
Para cada gesto (inicio..fin+2 s): fotogramas con movimiento, cuantos con dt > 20 ms (perdidos), dt maximo,
duracion del movimiento tras soltar (inercia) y desplazamiento total de la vista."""
import re, sys
fr = []; ev = []
for l in open(sys.argv[1], errors="replace"):
    m = re.match(r"\[gesto ([\d.]+)\] frame dt=([\d.]+) x=([-\d.]+) y=([-\d.]+) w=([-\d.]+)( mov)?( pellizco)?", l)
    if m:
        fr.append((float(m[1]), float(m[2]), float(m[3]), float(m[4]), float(m[5]), bool(m[6]), bool(m[7]))); continue
    m = re.match(r"\[gesto ([\d.]+)\] (touch \w+|pellizco \w+|palma)", l)
    if m: ev.append((float(m[1]), m[2]))
for l in open(sys.argv[2]):
    _, g, a, b = l.split(); a = float(a) * 1000; b = float(b) * 1000
    seg = [f for f in fr if a <= f[0] <= b + 2000]
    if not seg: print(f"{g:10s} sin fotogramas"); continue
    mv = [f for f in seg if f[1] > 0]
    lost = [f for f in seg[1:] if f[1] > 20]
    end = max((e[0] for e in ev if e[1] == "touch end" and a <= e[0] <= b + 500), default=b)
    last_move = max((f[0] for f, p in zip(seg[1:], seg) if (f[2], f[3], f[4]) != (p[2], p[3], p[4])), default=end)
    d = (seg[-1][2] - seg[0][2], seg[-1][3] - seg[0][3]); w = (seg[0][4], seg[-1][4])
    print(f"{g:10s} fotogramas={len(seg):3d} dt>20ms={len(lost):3d} dtmax={max(f[1] for f in seg[1:]):5.1f} "
          f"inercia={last_move - end:6.0f} ms  dx={d[0]:7.1f} dy={d[1]:7.1f}  w {w[0]:.0f}->{w[1]:.0f}  "
          f"palma={sum(1 for e in ev if e[1]=='palma' and a<=e[0]<=b+500)}")
