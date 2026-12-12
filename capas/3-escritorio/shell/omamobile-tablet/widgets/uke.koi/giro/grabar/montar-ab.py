#!/usr/bin/python3
# montar-ab.py AB.mp4 DIR_SALIDA — de la grabacion de la tablet con el koi real arriba (ANTES) y el widget de prueba uke.koi-giro
# debajo (DESPUES): GIF a velocidad real y tiras de cada tipo de movimiento, y el GIF completo de los dos a la vez.
# Los tramos (segundos y pez) se eligieron mirando el rumbo de cada pez segundo a segundo (toma 2, 6-dic 14:25).
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video
mp4, O = sys.argv[1], sys.argv[2].rstrip("/") + "/"
fps, v = video.arte(mp4)
SUB = {"antes": v[:, 0:74], "despues": v[:, 77:151]}
CLIPS = {            # tipo: (antes: t0, t1, pez), (despues: t0, t1, pez)
    "recto":   ((10.0, 14.5, "oro"),  (2.0, 6.5, "rojo")),
    "giro":    ((7.5, 12.5, "rojo"),  (11.0, 16.0, "oro")),
    "vuelta":  ((18.0, 22.5, "oro"),  (8.5, 13.0, "rojo")),
    "cerrado": ((32.0, 37.5, "rojo"), (36.3, 41.8, "rojo")),
    "comer":   ((47.0, 53.0, "rojo"), (57.0, 63.0, "rojo")),
}
for tipo, par in CLIPS.items():
    filas = []
    for (que, (t0, t1, pez)) in zip(("antes", "despues"), par):
        s = SUB[que]; caja = video.caja_de(s, fps, t0, t1, pez, 18)
        ts = np.arange(t0, t1, 0.08)
        video.gif([video.recorte(s[min(len(s) - 1, int(t * fps))], caja) for t in ts], 12.5, 6, f"{O}tablet-{tipo}-{que}.gif")
        ts = np.arange(t0, t1, 0.25)
        video.hoja([video.recorte(s[int(t * fps)], caja) for t in ts], [f"{que} {t:.2f}s" for t in ts], 9, 4, f"{O}.tmp-{que}.png")
        filas.append(Image.open(f"{O}.tmp-{que}.png")); os.remove(f"{O}.tmp-{que}.png")
    im = Image.new("RGB", (max(f.width for f in filas), sum(f.height for f in filas) + 6), (20, 20, 24)); y = 0
    for f in filas: im.paste(f, (0, y)); y += f.height + 6
    im.save(f"{O}tablet-{tipo}-tira.png"); print(tipo, im.size)
# el completo va en MP4 (un GIF de 82 s pesa 13 MB): ffmpeg -i AB.mp4 -vf "scale=210:151:flags=neighbor,scale=840:604:flags=neighbor" -crf 16 completo.mp4
