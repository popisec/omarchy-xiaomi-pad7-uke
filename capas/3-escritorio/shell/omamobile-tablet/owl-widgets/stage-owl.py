# Copia los widget.owl del store (o de overrides/) que index.json da por ok/partial, comprobando el sha256 de cada uno.
# No ejecuta nada de lo bajado: solo lee ficheros. Uso: python3 -I stage-owl.py PKGDIR STORE DEST
import json, hashlib, shutil, sys, os
pkg, store, dest = sys.argv[1:4]
idx = json.load(open(os.path.join(pkg, "index.json")))["widgets"]
share = os.path.join(dest, "usr/share/omamobile/owl-widgets")
n = 0
for w in idx:
    if w.get("status") not in ("ok", "partial"): continue
    f = os.path.join(pkg, "overrides", w["id"], "widget.owl")
    if not os.path.isfile(f): f = os.path.join(store, "widgets", w["id"], "widget.owl")
    data = open(f, "rb").read()
    if hashlib.sha256(data).hexdigest() != w["sha256"]: sys.exit("sha256 no coincide: " + w["id"])
    out = os.path.join(share, "widgets", w["id"], "widget.owl"); os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "wb").write(data); n += 1
shutil.copy(os.path.join(pkg, "index.json"), share)
shutil.copy(os.path.join(store, "order.txt"), share)
shutil.copy(os.path.join(pkg, "version"), share)
os.makedirs(os.path.join(dest, "usr/share/licenses/omamobile-owl-widgets"), exist_ok=True)
shutil.copy(os.path.join(store, "LICENSE"), os.path.join(dest, "usr/share/licenses/omamobile-owl-widgets/LICENSE"))
print("widgets copiados y verificados:", n)
