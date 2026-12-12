#!/usr/bin/python3
# OBSOLETO (F7 del plan de la noche, 10-dic): NO USAR. wf-recorder deja una sesion de captura de Hyprland por fotograma; graba con
# f2/grabar-grim.py (grim -g en bucle) via t2/tablet.sh grabar o f2/tablet-f2.sh grabar.
# grabar.py — corre EN la tablet como root (turno `pantalla`). Graba con wf-recorder una region de la pantalla (la casilla del koi)
# mientras da toques con el dedo virtual de mt-inject.py. Antes de cada toque comprueba que no hay ninguna app delante.
#   grabar.py SALIDA.mp4 SEGUNDOS "X,Y WxH" [t:fx,fy ...]     (t en s desde el inicio; fx,fy = fraccion de la pantalla 0..1)
import importlib.util, json, os, signal, subprocess, sys, time
sys.dont_write_bytecode = True
out, dur, geo = sys.argv[1], float(sys.argv[2]), sys.argv[3]
toques = sorted((float(a.split(":")[0]), *map(float, a.split(":")[1].split(","))) for a in sys.argv[4:])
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
for (ts, fx, fy) in toques:
    time.sleep(max(0, t0 + ts - time.monotonic()))
    if not libre(): print(f"  t={ts}: app delante, toque saltado", flush=True); continue
    p = (fx * mt.W, fy * mt.H)
    t.stroke([p], [p], dur=0.06, steps=2)
    print(f"  toque t={time.monotonic() - t0:.2f} en {fx:.3f},{fy:.3f}", flush=True)
time.sleep(max(0, t0 + dur - time.monotonic()))
os.killpg(rec.pid, signal.SIGINT)
try: rec.wait(10)
except subprocess.TimeoutExpired: os.killpg(rec.pid, signal.SIGKILL)
if t: t.close()
print("fin", os.path.getsize(out) if os.path.exists(out) else "SIN FICHERO", (rec.stderr.read() or b"")[-300:].decode(errors="replace"))
