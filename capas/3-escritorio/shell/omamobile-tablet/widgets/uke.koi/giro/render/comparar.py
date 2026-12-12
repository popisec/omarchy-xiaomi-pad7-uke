#!/usr/bin/python3
# comparar.py DIR_A DIR_B SALIDA_BASE FPS [pez=rojo] [cada=1] [zoom=5] — tiras y GIF de dos series de fotogramas (render.sh): A arriba, B abajo.
import sys, os, glob
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grabar"))
import video

def serie(d): return np.stack([np.asarray(Image.open(p).convert("RGB")) for p in sorted(glob.glob(d + "/*.png"))])

if __name__ == "__main__":
    a, b, base, fps = serie(sys.argv[1]), serie(sys.argv[2]), sys.argv[3], float(sys.argv[4])
    pez = sys.argv[5] if len(sys.argv) > 5 else "rojo"; cada = int(sys.argv[6]) if len(sys.argv) > 6 else 1; zoom = int(sys.argv[7]) if len(sys.argv) > 7 else 5
    n = min(len(a), len(b))
    if pez == "todo": caja = (0, 0, a.shape[2], a.shape[1])
    else:
        ca, cb = video.caja_de(a, fps, 0, n / fps, pez), video.caja_de(b, fps, 0, n / fps, pez)
        caja = (min(ca[0], cb[0]), min(ca[1], cb[1]), max(ca[2], cb[2]), max(ca[3], cb[3]))
    A, B = video.recorte(a[:n], caja), video.recorte(b[:n], caja)
    sep = np.zeros((2, A.shape[2], 3), np.uint8) + 20
    par = [np.concatenate([A[i], sep, B[i]], axis=0) for i in range(n)]
    idx = list(range(0, n, cada))
    cols = max(4, min(len(idx), 2400 // (A.shape[2] * zoom + 4)))
    print(caja, video.hoja([par[i] for i in idx], [f"{i / fps:.2f}s" for i in idx], cols, zoom, base + "-tira.png"))
    video.gif(par, fps, zoom, base + ".gif")
