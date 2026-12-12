#!/usr/bin/python3
# OBSOLETO (F7 del plan de la noche, 10-dic): NO USAR. wf-recorder deja una sesion de captura de Hyprland por fotograma; graba con
# f2/grabar-grim.py (grim -g en bucle) via t2/tablet.sh grabar o f2/tablet-f2.sh grabar.
# grabar.py — corre EN la tablet como root (turno `pantalla`). Graba con wf-recorder una region de la pantalla (la casilla del koi)
# mientras da toques con el dedo virtual de mt-inject.py. Antes de cada toque comprueba que no hay ninguna app delante.
#   grabar-t2.py SALIDA.mp4 SEGUNDOS "X,Y WxH" [EVENTO ...]   (copia de giro/grabar/grabar.py para T2; salida entera + crop, nunca por region)
#     t:fx,fy      toque en la fraccion de la pantalla (0..1) en el segundo t
#     a:t:x,y      toque en pixeles de ARTE del estanque (el estanque va en pantalla fisica de 1082,512, 5 px por pixel de arte)
#     pez:t        toque encima de un koi (se busca con una captura grim de pantalla entera justo antes; centroide del rojo del kohaku (el ogon dorado se confunde con las hojas de otono))
#     rep:t:x,y:n:dt   n toques en art x,y cada dt s desde t
import importlib.util, json, os, signal, subprocess, sys, time
sys.dont_write_bytecode = True
out, dur, geo = sys.argv[1], float(sys.argv[2]), sys.argv[3]
BX, BY, ESC = 1082, 512, 5
toques = []
for a in sys.argv[4:]:
    p = a.split(":")
    if p[0] == "pez": toques.append((float(p[1]), "pez", 0, 0))
    elif p[0] == "a": x, y = map(float, p[2].split(",")); toques.append((float(p[1]), "xy", (BX + ESC * x + 2) / 3200, (BY + ESC * y + 2) / 2136))
    elif p[0] == "rep":
        x, y = map(float, p[2].split(",")); n = int(p[3]); dt = float(p[4])
        for i in range(n): toques.append((float(p[1]) + i * dt, "xy", (BX + ESC * x + 2) / 3200, (BY + ESC * y + 2) / 2136))
    else: toques.append((float(p[0]), "xy", *map(float, p[1].split(","))))
toques.sort()
U = 1001
hy = sorted(os.listdir(f"/run/user/{U}/hypr"), key=lambda d: os.path.getmtime(f"/run/user/{U}/hypr/{d}"))[-1]
ENV = ["setpriv", f"--reuid={U}", f"--regid={U}", "--init-groups", "env", "-i", "LANG=C.UTF-8", "HOME=/home/omarchy",
       "PATH=/usr/local/bin:/usr/bin", f"XDG_RUNTIME_DIR=/run/user/{U}", "WAYLAND_DISPLAY=wayland-1", f"HYPRLAND_INSTANCE_SIGNATURE={hy}"]
def libre():
    a = subprocess.run(ENV + ["hyprctl", "activewindow", "-j"], capture_output=True, text=True).stdout.strip()
    w = subprocess.run(ENV + ["hyprctl", "activeworkspace", "-j"], capture_output=True, text=True).stdout
    try: n = json.loads(w).get("windows", 1)
    except Exception: n = 1
    return a in ("", "{}") and n == 0
if not libre():
    print("HAY UNA APP DELANTE: no grabo ni toco"); sys.exit(3)
t = None
if toques:
    spec = importlib.util.spec_from_file_location("mt", "/home/omarchy/mt-inject.py")
    mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
    t = mt.Touch(); time.sleep(1.2)
os.makedirs(os.path.dirname(out), exist_ok=True)
os.chown(os.path.dirname(out), U, U)
# Sin `-g`: en Hyprland 0.57.2 cada fotograma de una captura de REGION por wlr-screencopy crea una sesion gestionada que no se
# libera nunca (Hyprland compara la caja pedida con la ya escalada) y el render la recorre en cada fotograma (ver
# docs/informes/pantalla-gpu/CAPTURA-HYPRLAND-20261206.md). Se graba la salida entera (una sola sesion por grabacion) y se recorta.
mon = json.loads(subprocess.run(ENV + ["hyprctl", "monitors", "-j"], capture_output=True, text=True).stdout)[0]
(gx, gy), (gw, gh) = (map(int, s.split(sep)) for s, sep in zip(geo.split(), (",", "x")))
s = mon["scale"]
crop = f"crop={round(gw * s)}:{round(gh * s)}:{round((gx - mon['x']) * s)}:{round((gy - mon['y']) * s)}"
rec = subprocess.Popen(ENV + ["wf-recorder", "-y", "-o", mon["name"], "-F", crop, "-r", "30", "-c", "libx264", "-p", "preset=ultrafast",
                              "-p", "crf=14", "-x", "yuv444p", "-f", out], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                       start_new_session=True)
time.sleep(0.8)
t0 = time.monotonic()
print("grabando", out, geo, flush=True)
def buscar_pez():
    """centroide (px fisicos) de los pixeles de un koi en la casilla; None si no se ve"""
    r = subprocess.run(ENV + ["grim", "-t", "ppm", "-"], capture_output=True)
    d = r.stdout
    if not d.startswith(b"P6"): return None
    i = 2; campos = []
    while len(campos) < 3:
        while d[i:i + 1].isspace(): i += 1
        j = i
        while not d[j:j + 1].isspace(): j += 1
        campos.append(int(d[i:j])); i = j
    i += 1; W, H = campos[0], campos[1]
    sx = sy = n = 0
    for y in range(BY + 8, BY + 740 - 8, 3):
        base = i + (y * W) * 3
        for x in range(BX + 8, BX + 2100 - 8, 3):
            o = base + x * 3; R, G, B = d[o], d[o + 1], d[o + 2]
            if R > 190 and G < 80 and B < 70 and R - G > 125:
                sx += x; sy += y; n += 1
    return (sx / n, sy / n, n) if n > 12 else None
for (ts, kind, fx, fy) in toques:
    time.sleep(max(0, t0 + ts - time.monotonic()))
    if not libre(): print(f"  t={ts}: app delante, toque saltado", flush=True); continue
    if kind == "pez":
        c = buscar_pez()
        if not c: print("  pez: no se ve", flush=True); continue
        print(f"  pez en {c[0]:.0f},{c[1]:.0f} ({c[2]} muestras)", flush=True); fx, fy = c[0] / mt.W, c[1] / mt.H
    p = (fx * mt.W, fy * mt.H)
    t.stroke([p], [p], dur=0.06, steps=2)
    print(f"  toque t={time.monotonic() - t0:.2f} en {fx:.3f},{fy:.3f}", flush=True)
time.sleep(max(0, t0 + dur - time.monotonic()))
os.killpg(rec.pid, signal.SIGINT)
try: rec.wait(10)
except subprocess.TimeoutExpired: os.killpg(rec.pid, signal.SIGKILL)
if t: t.close()
print("fin", os.path.getsize(out) if os.path.exists(out) else "SIN FICHERO", (rec.stderr.read() or b"")[-300:].decode(errors="replace"))
