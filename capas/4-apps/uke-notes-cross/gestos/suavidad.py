#!/usr/bin/env python3
"""Suavidad de la inercia: en cada fotograma, velocidad de la vista (dy/dt) frente a la media local (5 fotogramas).
Un animador ligado al reloj da cociente ~1; uno de paso fijo da ~0,5 en los fotogramas perdidos. Uso: suavidad.py app.log"""
import re, sys, statistics
fr = []
for l in open(sys.argv[1], errors="replace"):
    m = re.match(r"\[gesto ([\d.]+)\] frame dt=([\d.]+) x=[-\d.]+ y=([-\d.]+) w=[\d.]+ mov$", l.strip())
    if m: fr.append((float(m[1]), float(m[2]), float(m[3])))
r = []
for i in range(3, len(fr) - 3):
    t, dt, y = fr[i]
    if not 4 < dt < 60: continue
    dy = y - fr[i - 1][2]
    seg = fr[i - 3:i + 4]
    T = seg[-1][0] - seg[0][0]; Y = seg[-1][2] - seg[0][2]
    if T <= 0 or abs(Y / T) < 0.3: continue   # < 300 px/s: casi parado
    r.append((dy / dt) / (Y / T))
r.sort()
print(f"muestras={len(r)} mediana={statistics.median(r):.2f} p10={r[len(r)//10]:.2f} p90={r[9*len(r)//10]:.2f} "
      f"fuera de 0,8-1,25: {sum(1 for x in r if not 0.8 <= x <= 1.25) * 100 // len(r)} %")
