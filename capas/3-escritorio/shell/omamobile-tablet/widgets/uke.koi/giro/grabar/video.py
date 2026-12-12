#!/usr/bin/python3
# video.py — herramientas del PC para los videos de la casilla del koi grabados en la tablet (grabar.py).
#   arte(mp4)            -> (fps, array N x H x W x 3) a resolucion de ARTE (1 muestra en el centro de cada pixel de arte)
#   hoja / tira / gif    -> contactos, tiras de fotogramas y GIF a velocidad real
# Uso rapido:  video.py hoja VIDEO.mp4 SALIDA.png [cada_s=1] [cols=5]
#              video.py tira VIDEO.mp4 SALIDA.png t0 t1 x0 y0 x1 y1 [paso_s=0.2] [zoom=6] [cols=8]
#              video.py gif  VIDEO.mp4 SALIDA.gif t0 t1 x0 y0 x1 y1 [fps=10] [zoom=6]
# (x0..y1 en pixeles de arte; 0 0 0 0 = toda la casilla)
import subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw

def arte(mp4, px=None):
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                      "-of", "json", mp4], capture_output=True, text=True).stdout)["streams"][0]
    w, h = info["width"], info["height"]; a, b = info["r_frame_rate"].split("/"); fps = float(a) / float(b)
    aw = round(w / (px or 10)); ah = int(h * aw / w)        # el escalado lo hace ffmpeg (vecino): en RAM solo cabe a resolucion de arte
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"scale={aw}:{ah}:flags=neighbor", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    n = len(raw) // (aw * ah * 3)
    return fps, np.frombuffer(raw[:n * aw * ah * 3], np.uint8).reshape(n, ah, aw, 3)

def recorte(f, caja):
    x0, y0, x1, y1 = caja
    if x1 <= x0 or y1 <= y0: return f
    return f[..., max(0, y0):y1, max(0, x0):x1, :]

def grande(f, zoom): return Image.fromarray(f).resize((f.shape[1] * zoom, f.shape[0] * zoom), Image.NEAREST)

def hoja(frames, etiquetas, cols, zoom, salida, sep=4):
    h, w = frames[0].shape[:2]; rows = (len(frames) + cols - 1) // cols
    im = Image.new("RGB", (cols * (w * zoom + sep) + sep, rows * (h * zoom + sep + 12) + sep), (20, 20, 24)); d = ImageDraw.Draw(im)
    for i, f in enumerate(frames):
        x = sep + (i % cols) * (w * zoom + sep); y = sep + (i // cols) * (h * zoom + sep + 12)
        im.paste(grande(f, zoom), (x, y + 12)); d.text((x + 1, y), etiquetas[i], fill=(220, 220, 220))
    im.save(salida); return im.size

def gif(frames, fps, zoom, salida):
    ims = [grande(f, zoom).convert("P", palette=Image.ADAPTIVE, colors=128) for f in frames]
    ims[0].save(salida, save_all=True, append_images=ims[1:], duration=round(1000 / fps), loop=0, optimize=False)

if __name__ == "__main__":
    modo, mp4, salida = sys.argv[1:4]; a = sys.argv[4:]
    fps, v = arte(mp4)
    if modo == "hoja":
        cada = float(a[0]) if a else 1.0; cols = int(a[1]) if len(a) > 1 else 5
        idx = [int(i * cada * fps) for i in range(int(len(v) / fps / cada))]
        print(hoja([v[i] for i in idx], [f"{i / fps:.1f}s" for i in idx], cols, 2, salida))
    else:
        t0, t1 = float(a[0]), float(a[1]); caja = tuple(map(int, a[2:6]))
        if modo == "tira":
            paso = float(a[6]) if len(a) > 6 else 0.2; zoom = int(a[7]) if len(a) > 7 else 6; cols = int(a[8]) if len(a) > 8 else 8
            ts = np.arange(t0, t1, paso); fr = [recorte(v[min(len(v) - 1, int(t * fps))], caja) for t in ts]
            print(hoja(fr, [f"{t:.1f}s" for t in ts], cols, zoom, salida))
        else:
            g = float(a[6]) if len(a) > 6 else 10; zoom = int(a[7]) if len(a) > 7 else 6
            ts = np.arange(t0, t1, 1 / g); gif([recorte(v[min(len(v) - 1, int(t * fps))], caja) for t in ts], g, zoom, salida)
            print(len(ts), "fotogramas")

# ---- seguimiento por color: "oro" (ogon) o "rojo" (kohaku: blanco + rojo); devuelve el centro (x, y) o None
def centro(f, pez):
    r, g, b = f[..., 0].astype(int), f[..., 1].astype(int), f[..., 2].astype(int)
    if pez == "oro": m = (r > 190) & (g > 140) & (g < 215) & (b < 130)
    else: m = ((r > 190) & (g < 110) & (b < 100)) | ((r > 225) & (g > 220) & (b > 200))
    ys, xs = np.nonzero(m)
    if len(xs) < 6: return None
    mx, my = np.median(xs), np.median(ys); k = (np.abs(xs - mx) < 16) & (np.abs(ys - my) < 16)
    return float(xs[k].mean()), float(ys[k].mean())

# caja fija que contiene al pez durante [t0, t1] (+ margen)
def caja_de(v, fps, t0, t1, pez, margen=17):
    cs = [c for c in (centro(v[i], pez) for i in range(int(t0 * fps), min(len(v), int(t1 * fps)))) if c]
    xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
    return (max(0, int(min(xs) - margen)), max(0, int(min(ys) - margen)), min(v.shape[2], int(max(xs) + margen)), min(v.shape[1], int(max(ys) + margen)))
