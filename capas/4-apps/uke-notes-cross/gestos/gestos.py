#!/usr/bin/env python3
"""Gestos de medida para uke-notes (notas-gestos, 2-nov-2026). Uso: gestos.py MT_INJECT PATH_FILE GESTO...
Pixeles del panel (3200x2136). Cada gesto imprime su instante (CLOCK_MONOTONIC) de inicio y de fin.
Gestos: flick (1 dedo, 700 px en 100 ms, suelta en movimiento) · flickfast (1000 px en 70 ms) · drag (500 px en 0,8 s y quieto 0,3 s)
        pinch (2 dedos, distancia 300->900 en 0,5 s, centroide quieto) · pinchmove (pellizco con el centroide desplazandose)
        pan2 (2 dedos 400 px arriba en 0,5 s) · wait"""
import importlib.util, sys, time, math
spec = importlib.util.spec_from_file_location("mt", sys.argv[1]); mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
t = mt.Touch()
open(sys.argv[2], "w").write(t.path()); time.sleep(1.0)
CX, CY = 1600.0, 1150.0
HZ = 120.0  # frecuencia de muestreo del "dedo"
def now(): return time.clock_gettime(time.CLOCK_MONOTONIC)
def run(paths, dur, hold_end=0.0):
    """paths: funciones a(0..1) -> (x,y) por dedo. Suelta sin pausa salvo hold_end."""
    n = max(2, int(dur * HZ))
    t.frame([p(0) for p in paths]); time.sleep(1 / HZ)
    for i in range(1, n + 1):
        a = i / n
        t.frame([p(a) for p in paths]); time.sleep(dur / n)
    if hold_end:
        end = [p(1) for p in paths]
        k = int(hold_end * HZ)
        for _ in range(k):
            t.frame(end); time.sleep(1 / HZ)
    t.frame([None] * len(paths))
for g in sys.argv[3:]:
    t0 = now()
    if g == "flick":
        run([lambda a: (CX, CY + 350 - 700 * a)], 0.10)
    elif g == "flickfast":
        run([lambda a: (CX, CY + 500 - 1000 * a)], 0.07)
    elif g == "flickdown":
        run([lambda a: (CX, CY - 350 + 700 * a)], 0.10)
    elif g == "drag":
        run([lambda a: (CX, CY + 250 - 500 * a)], 0.8, hold_end=0.3)
    elif g == "pinch":
        run([lambda a: (CX - 150 - 300 * a, CY), lambda a: (CX + 150 + 300 * a, CY)], 0.5)
    elif g == "pinchin":
        run([lambda a: (CX - 450 + 300 * a, CY), lambda a: (CX + 450 - 300 * a, CY)], 0.5)
    elif g == "pinchmove":
        run([lambda a: (CX - 150 - 200 * a + 300 * a, CY - 300 * a), lambda a: (CX + 150 + 200 * a + 300 * a, CY - 300 * a)], 0.6)
    elif g == "pan2":
        run([lambda a: (CX - 200, CY + 200 - 400 * a), lambda a: (CX + 200, CY + 200 - 400 * a)], 0.5)
    elif g in ("dragpen", "flickpen"):
        # el lapiz (pen-inject.py, tableta uinput) se acerca SIN tocar a mitad del arrastre / 150 ms despues de soltar
        import subprocess, threading
        pen = subprocess.Popen(["python3", "/home/omarchy/Projects/uke-notes/pen-inject.py"], stdin=subprocess.PIPE, text=True,
                               stdout=subprocess.DEVNULL)
        lines = "".join(f"hover {0.75 + 0.0001 * (i % 2):.4f} 0.70\nwait 0.01\n" for i in range(60))
        def later(d):
            time.sleep(d); pen.stdin.write(lines); pen.stdin.close()
        threading.Thread(target=later, args=(0.5 if g == "dragpen" else 0.25,), daemon=True).start()
        if g == "dragpen":
            run([lambda a: (CX, CY + 250 - 500 * a)], 1.0)
        else:
            run([lambda a: (CX, CY + 350 - 700 * a)], 0.10)
        pen.wait()
    elif g == "pinchlift":
        # pellizco de 2 dedos (0,4 s), se levanta el 2.o y el 1.o sigue arrastrando hacia arriba 400 px (0,5 s)
        a0 = [(CX - 150, CY), (CX + 150, CY)]
        n = int(0.4 * HZ)
        for i in range(n + 1):
            a = i / n
            t.frame([(CX - 150 - 150 * a, CY), (CX + 150 + 150 * a, CY)]); time.sleep(1 / HZ)
        t.frame([(CX - 300, CY), None]); time.sleep(1 / HZ)
        n = int(0.5 * HZ)
        for i in range(1, n + 1):
            t.frame([(CX - 300, CY - 400 * i / n)]); time.sleep(1 / HZ)
        t.frame([None])
    elif g.startswith("wait"):
        time.sleep(float(g[4:] or 1))
        continue
    print(f"gesto {g} {t0:.3f} {now():.3f}", flush=True)
    time.sleep(1.5)
t.close()
