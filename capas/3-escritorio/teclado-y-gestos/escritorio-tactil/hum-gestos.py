#!/usr/bin/env python3
# Copiar a /tmp/hum.py en la tablet junto a /tmp/mt-inject.py (NOTAS 6-dic 00:55, medida del selector de fondos).
"""hum.py GESTO: un dedo «humano» con el Touch de mt-inject.py (uinput 3200x2136, píxeles físicos).
  drag:X0,Y,DX,DUR,SUELTA  recorre DX px en DUR s con perfil smoothstep; suelta en la fracción SUELTA del perfil
                           (1.0 = se para y levanta tras 80 ms quieto; 0.75 = levanta en movimiento, como un golpe)
  temblor:X,Y,AMP          toque con AMP px de temblor horizontal en ~70 ms
"""
import importlib.util, sys, time, math
spec = importlib.util.spec_from_file_location("mt", "/tmp/mt-inject.py"); mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
g = sys.argv[1]
t = mt.Touch(); time.sleep(1.0)
DT = 0.008
try:
    kind, args = g.split(":", 1); a = [float(v) for v in args.split(",")]
    if kind == "drag":
        x0, y, dx, dur, rel = a
        s = lambda u: 3 * u * u - 2 * u ** 3
        scale = dx / s(rel)              # la distancia recorrida al soltar es DX
        total = dur / rel                # duración del perfil completo
        t.frame([(x0, y)]); time.sleep(0.05)
        n = max(2, int(dur / DT))
        for i in range(1, n + 1):
            u = rel * i / n
            t.frame([(x0 + scale * s(u), y)]); time.sleep(DT)
        if rel >= 1.0: time.sleep(0.08)
        t.frame([None])
    elif kind == "temblor":
        x, y, amp = a
        t.frame([(x, y)]); time.sleep(0.02)
        for i in range(1, 9):
            t.frame([(x + amp * math.sin(math.pi * i / 8), y)]); time.sleep(0.008)
        t.frame([(x + amp, y)]); time.sleep(0.01)
        t.frame([None])
    time.sleep(0.2)
finally:
    t.close()
