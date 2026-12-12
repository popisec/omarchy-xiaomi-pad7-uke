#!/usr/bin/env python3
"""Dos dedos de verdad con mt-inject.py (su pinch_* es de 3 dedos = gesto de escritorio).
Uso: pinch2.py MT_INJECT PATH_FILE CX CY   (pixeles del panel, 3200x2136): pellizco abriendo y luego arrastre de dos dedos."""
import importlib.util, sys, time
spec = importlib.util.spec_from_file_location("mt", sys.argv[1]); mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
cx, cy = float(sys.argv[3]), float(sys.argv[4])
t = mt.Touch()
open(sys.argv[2], "w").write(t.path()); time.sleep(1.0)
t.stroke(mt.ring(cx, cy, 150, n=2), mt.ring(cx, cy, 450, n=2), dur=0.5)   # amplia
time.sleep(1.2)
t.stroke([(cx - 150, cy), (cx + 150, cy)], [(cx - 150, cy - 400), (cx + 150, cy - 400)], dur=0.5)  # desplaza
time.sleep(0.5); t.close(); print("hecho")
