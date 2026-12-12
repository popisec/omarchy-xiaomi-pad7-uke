#!/usr/bin/python3
# grabar-grim.py — corre EN la tablet como root (turno `pantalla`). Graba la casilla del koi con `grim -g` en bucle (un cliente nuevo por
# fotograma: ext-image-copy-capture, cuya sesion muere con el cliente; nunca wf-recorder, ver PLAN-KOI-NOCHE «Reglas de la tablet»).
#   grabar-grim.py DIR SEGUNDOS FPS "X,Y WxH" [png]
# Deja DIR/f0000.jpg ... (o .png con «png»; 1 fotograma = captura fija) y DIR/tiempos.txt (instante real de cada fotograma, para montar el GIF).
# Antes de empezar comprueba que no hay ninguna app delante (sale con 3 si la hay). No toca nada: sin toques.
import json, os, subprocess, sys, time
sys.dont_write_bytecode = True
out, dur, fps, geo = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
png = len(sys.argv) > 5 and sys.argv[5] == "png"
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
    print("HAY UNA APP DELANTE: no grabo"); sys.exit(3)
os.makedirs(out, exist_ok=True); os.chown(out, U, U)
n = max(1, int(round(dur * fps)))
t0 = time.monotonic(); tiempos = []
for i in range(n):
    time.sleep(max(0, t0 + i / fps - time.monotonic()))
    f = os.path.join(out, f"f{i:04d}." + ("png" if png else "jpg"))
    ti = time.monotonic() - t0
    # -s 1: la casilla en pixeles logicos (la pantalla va a escala 2) (1 px de arte = 5 px exactos), mitad de bytes que la fisica y sin perder el pixel-art
    r = subprocess.run(ENV + ["grim", "-s", "1", "-g", geo] + (["-l", "1"] if png else ["-t", "jpeg", "-q", "94"]) + [f], capture_output=True, text=True)
    if r.returncode: print("grim fallo:", r.stderr.strip()[:200]); break
    tiempos.append(f"{i} {ti:.3f}")
open(os.path.join(out, "tiempos.txt"), "w").write("\n".join(tiempos) + "\n")
print(f"{len(tiempos)} fotogramas en {time.monotonic() - t0:.1f} s ({len(tiempos) / max(0.001, time.monotonic() - t0):.1f} fps reales) -> {out}")
