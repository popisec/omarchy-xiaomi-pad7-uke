#!/usr/bin/env python3
"""pulsar.py — EN la tablet (root): toques de un dedo con duracion, para el album de uke.koi (F5). Usa el tactil virtual de /root/mt-inject.py
(uinput «uke-mt-prueba»). Antes de cada gesto comprueba con hyprctl que no hay ninguna ventana en el escritorio activo (si la hay, no toca y sale 3).
Uso: python3 -I - [--wait 1] GESTO ... < pulsar.py     GESTO = larga:X,Y[,SEG] | toque:X,Y | espera:SEG   (X, Y = pixeles de arte de la casilla del koi)
La casilla (GEO de f2/tablet-f2.sh, logicos) va de (541, 256) a 1050x370; 1 px de arte = 5 logicos = 10 fisicos."""
import importlib.util, json, os, subprocess, sys, time
spec = importlib.util.spec_from_file_location("mt", "/root/mt-inject.py"); mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
X0, Y0, PX, ESC = 541, 256, 5, 2

def hypr(*a):
    s = sorted(os.listdir("/run/user/1001/hypr"), key=lambda d: os.path.getmtime("/run/user/1001/hypr/" + d))[-1]
    env = dict(HOME="/home/omarchy", XDG_RUNTIME_DIR="/run/user/1001", HYPRLAND_INSTANCE_SIGNATURE=s, PATH="/usr/bin")
    return subprocess.run(["setpriv", "--reuid=1001", "--regid=1001", "--init-groups", "hyprctl", *a], env=env, capture_output=True, text=True).stdout

def libre():
    ws = json.loads(hypr("activeworkspace", "-j") or "{}")
    return ws.get("windows", 1) == 0

def fis(x, y): return ((X0 + (x + 0.5) * PX) * ESC, (Y0 + (y + 0.5) * PX) * ESC)

args = sys.argv[1:]
wait = 1.0
if args[:1] == ["--wait"]: wait = float(args[1]); args = args[2:]
t = mt.Touch(); time.sleep(0.8 + wait)
try:
    for g in args:
        k, _, v = g.partition(":")
        if k == "espera": time.sleep(float(v)); print("hecho", g, flush=True); continue
        p = [float(q) for q in v.split(",")]
        if not libre(): print("hay una ventana delante: no toco", flush=True); sys.exit(3)
        pt = fis(p[0], p[1])
        dur = (p[2] if len(p) > 2 else 0.9) if k == "larga" else 0.06
        t.frame([pt]); time.sleep(dur); t.frame([None]); time.sleep(0.05)
        print("hecho", g, round(time.time(), 2), flush=True)
finally:
    t.close() if hasattr(t, "close") else None
