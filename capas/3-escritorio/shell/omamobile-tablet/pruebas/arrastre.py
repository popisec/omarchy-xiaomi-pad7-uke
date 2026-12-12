# arrastre.py: casos de arrastre sobre los ajustes rapidos con el Touch de mt-inject.py (como root).
# Desde el PC: scp a /root/ de la tablet; uso: python3 /root/arrastre.py <prefijo setpriv…> omarchy-shell shell call omamobile.quicksettings
# Cada caso deja en el journal la linea DEBUG "omamobile-quicksettings: soltar en … -> cierra|vuelve" (turno pantalla).
import importlib.util, subprocess, sys, time
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("mt", "/home/omarchy/mt-inject.py")
mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
W, H = mt.W, mt.H
t = mt.Touch(); time.sleep(1.2)
X, Y0 = 0.29 * W, 0.28 * H

def move(pts, dur):
    n = max(2, int(dur / 0.008))
    seg = len(pts) - 1
    for i in range(1, n + 1):
        f = i / n * seg; k = min(int(f), seg - 1); g = f - k
        y = pts[k] + (pts[k + 1] - pts[k]) * g
        t.frame([(X, y)]); time.sleep(dur / n)

def caso(nombre, pts, dur, hold=0.0):
    t.stroke([(0.6 * W, 0.012 * H)], [(0.6 * W, 0.012 * H)], dur=0.06, steps=2)   # abrir: toque en la barra
    time.sleep(1.2)
    print("caso", nombre, flush=True)
    t.frame([(X, pts[0])]); time.sleep(0.05)
    move(pts, dur)
    time.sleep(hold)
    t.frame([None])
    time.sleep(1.2)
    st = subprocess.run(sys.argv[1:] + ["state", ""], capture_output=True, text=True).stdout
    print("  abierto despues:", '"opened":true' in st, flush=True)
    if '"opened":true' in st:
        subprocess.run(sys.argv[1:] + ["dismiss", ""], capture_output=True); time.sleep(1.0)

caso("A lenta larga 1,2 s, 500 px", [Y0, Y0 - 500], 1.2, 0.0)
caso("B lenta corta 1,2 s, 250 px", [Y0, Y0 - 250], 1.2, 0.0)
caso("C golpe rapido 0,1 s, 220 px", [Y0, Y0 - 220], 0.1, 0.0)
caso("D sube 450 y vuelve a 100, 1,5 s", [Y0, Y0 - 450, Y0 - 100], 1.5, 0.15)
caso("E lenta larga y se para 0,4 s", [Y0, Y0 - 520], 1.0, 0.4)
t.close()
