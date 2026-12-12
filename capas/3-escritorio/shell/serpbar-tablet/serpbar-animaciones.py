#!/usr/bin/env python3
"""pulido-sistema (27-oct-2026): animaciones de Ajustes (la guia de serpbar) mas cortas y su boton sin pasar por bash.

Idempotente. Desde el 27-oct lo llama adapt-serpbar.py (paso 1y) sobre el bundle: ya NO hay que ejecutarlo aparte tras
desplegar serpbar (vivia en deploy/pulido-sistema/). A mano: serpbar-animaciones.py DIST.

Medido el 27-oct (wf-recorder a 60 fps, docs/informes/apps-escritorio/PULIDO-SISTEMA-20261027.md §Animaciones):
  - el boton de engranaje lanzaba `bash qs_manager.sh toggle guide` (carga 3 scripts y app_rank.py) -> 210-270 ms hasta
    el IPC; directo con omarchy-shell, 115-160 ms;
  - la entrada de la guia duraba 650 ms + escalonados hasta 830 ms, encima del fundido de 200 ms de la ventana comun.
Uso: serpbar-animaciones.py [DIST]
"""
import os, sys

DIST = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.config/omarchy/plugins/usuario.serpbar/dist")
MARK = "uke-pulido-anim"


def load(rel):
    p = os.path.join(DIST, rel)
    return p, open(p, encoding="utf-8").read()


# 1) Boton de Ajustes: IPC directo
p, s = load("quickshell/bar/faces/left/LeftFace.qml")
old = 'Quickshell.execDetached(["bash", "-c", Caching.serpantinumDir + "/scripts/qs_manager.sh toggle guide"])'
new = 'Quickshell.execDetached(["omarchy-shell", "-q", "serp.main", "handleCommand", "toggle", "guide", ""])  // ' + MARK
if new in s:
    print("LeftFace.qml: ya aplicado")
elif s.count(old) == 1:
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    print("LeftFace.qml: boton de ajustes con IPC directo")
else:
    sys.exit("LeftFace.qml: no encuentro el boton de ajustes (¿cambio serpbar?)")

# 2) Guia: entrada ~280 ms en vez de 650-830 ms; salida 150 ms en vez de 200
p, s = load("quickshell/guide/GuidePopup.qml")
if MARK in s:
    print("GuidePopup.qml: ya aplicado")
else:
    a = s.index("id: startupSequence")
    b = s.index("id: closeSequence", a)
    c = s.index("ScriptAction", s.index("\"introBase\"", b))
    block = s[a:b]
    pos = 0
    for o, n in ((650, 280), (60, 30), (400, 240), (100, 50), (550, 240), (180, 80), (650, 260)):
        k = block.index(f"duration: {o}", pos)
        block = block[:k] + f"duration: {n}" + block[k + len(f"duration: {o}"):]
        pos = k + len(f"duration: {n}")
    close = s[b:c]
    if close.count("duration: 200") != 1:
        sys.exit("GuidePopup.qml: la salida no es la esperada (¿cambio serpbar?)")
    close = close.replace("duration: 200", "duration: 150")
    s = s[:a] + f"// {MARK}: entrada y salida acortadas (pulido-sistema 27-oct)\n        " + block + close + s[c:]
    open(p, "w", encoding="utf-8").write(s)
    print("GuidePopup.qml: animaciones acortadas")
