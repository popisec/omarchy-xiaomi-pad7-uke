#!/usr/bin/env python3
# hoja.py DIR SALIDA.png [i0 i1 paso] [x0 y0 x1 y1] [zoom] [cols] — hoja de contacto de fotogramas de render-t2.sh (PC)
import sys, glob
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(d + "/*.png"))
i0, i1, st = (int(a) for a in sys.argv[3:6]) if len(sys.argv) > 5 else (0, len(fs), 1)
x0, y0, x1, y1 = (int(a) for a in sys.argv[6:10]) if len(sys.argv) > 9 else (0, 0, 420, 148)
z = int(sys.argv[10]) if len(sys.argv) > 10 else 2
cols = int(sys.argv[11]) if len(sys.argv) > 11 else 3
sel = fs[i0:i1:st]
w, h = (x1 - x0) * z, (y1 - y0) * z
rows = (len(sel) + cols - 1) // cols
im = Image.new("RGB", (cols * (w + 4), rows * (h + 4)), (20, 20, 28))
for k, f in enumerate(sel):
    a = Image.open(f).convert("RGB").crop((x0, y0, x1, y1)).resize((w, h), Image.NEAREST)
    im.paste(a, ((k % cols) * (w + 4), (k // cols) * (h + 4)))
im.save(out); print(len(sel), im.size)
