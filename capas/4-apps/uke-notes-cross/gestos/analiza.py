#!/usr/bin/env python3
"""Desplazamiento vertical por fotograma de un video de wf-recorder (franja de la hoja con rayas).
Uso: analiza.py VIDEO [--escala]  -> t(s)  dy(px)  y_acum  (y, con --escala, la separacion media entre rayas = zoom)"""
import subprocess, sys, json, numpy as np
v = sys.argv[1]
info = json.loads(subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height:frame=pts_time","-of","json",v],capture_output=True,text=True).stdout)
W, H = info["streams"][0]["width"], info["streams"][0]["height"]
ts = [float(f["pts_time"]) for f in info["frames"]]
raw = subprocess.run(["ffmpeg","-v","error","-i",v,"-f","rawvideo","-pix_fmt","gray","-fps_mode","passthrough","-"],capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
prof = fr[:, :, W//4: 3*W//4].mean(axis=2)  # perfil vertical
def shift(a, b, maxs=300):
    a = a - a.mean(); b = b - b.mean()
    best, bs = None, 0
    for s in range(-maxs, maxs+1):
        if s >= 0: x, y = a[s:], b[:len(b)-s]
        else: x, y = a[:s], b[-s:]
        if len(x) < H//3: continue
        c = float((x*y).mean())
        if best is None or c > best: best, bs = c, s
    return bs
def spacing(p):
    q = p - p.mean(); f = np.abs(np.fft.rfft(q)); f[:3] = 0
    k = int(f.argmax()); return len(p)/k if k else 0
y = 0; out = []
for i in range(len(prof)):
    d = 0 if i == 0 else shift(prof[i-1], prof[i])
    y += d
    s = spacing(prof[i]) if "--escala" in sys.argv else 0
    out.append((ts[i] if i < len(ts) else i/60, d, y, s))
for t, d, yy, s in out:
    print(f"{t:7.3f} {d:5d} {yy:6d}" + (f" {s:6.1f}" if s else ""))
