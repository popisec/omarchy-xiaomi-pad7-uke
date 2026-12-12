#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Saca los sprites del widget del actualizador (propuesta B) a PNG: una tira horizontal por estado, 1 píxel de arte
= 1 píxel de imagen (32×16 por fotograma); el widget la pinta a ×2 sin suavizar. Escribe también sprites.json
({estado: {"frames": n, "fps": f, "orden": [...] }}). Colores: Tokyo Night (el tema de la uke).

    python3 exportar.py [DIR]     (por defecto ./sprites)
"""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arte  # noqa: E402

PALETTE = {"fondo": "#1a1b26", "fondo2": "#24283b", "texto": "#a9b1d6", "texto-fuerte": "#c0caf5", "apagado": "#565f89",
           "acento": "#7aa2f7", "verde": "#9ece6a", "amarillo": "#e0af68", "rojo": "#f7768e", "magenta": "#bb9af7",
           "cian": "#0db9d7", "claude": "#d97757", "claude-osc": "#a8512f", "claude-cla": "#f0a585",
           "buho": "#3fbf9f", "buho-osc": "#24806b", "buho-cla": "#a6ecd8"}


def rgb(hexa):
    h = hexa.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def llegada(i, quien):
    """The mascot arrives: the octopus climbs up from below, the owl flies in from above (played once)."""
    f = arte.F()
    arte.obrero(f, 0, 4, visor="Y", eyes="r", sit=True)
    if quien == "claude":
        arte.pulpo(f, 11, [16, 13, 10, 8][i])
        if i == 3:
            for p in [(10, 7), (23, 8)]:
                f.px(*p, "P")
    else:
        arte.buho(f, 12, [-9, -4, 1, 6][i], alas="abiertas" if i % 2 == 0 else "abajo")
    arte.portatil(f, 25, 10, 0)
    return f


# estado -> (frames, fps). Same scenes and timings as the mock-up (arte.EST), plus the arrivals.
STATES = {
    "al-dia": "al-dia", "comprobando": "comprobando", "disponible": "disponible", "sin-red": "sin-red",
    "bloqueado": "bloqueado", "descargando": "descargando", "preparando": "preparando", "instalando": "instalando",
    "configurando": "configurando", "apps": "apps", "extras": "extras", "verificando": "verificando",
    "hecho": "hecho", "reinicio": "reinicio", "error": "error",
    "reparando-claude": "reparando · Claude", "reparando-otro": "reparando · otra IA",
    "reparado-claude": "reparado", "rendido-claude": "se rinde", "rendido-otro": "se rinde · otra IA",
}


def strip(frames, path):
    w, h = frames[0].w, frames[0].h
    im = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    px = im.load()
    for i, f in enumerate(frames):
        for (x, y), c in f.p.items():
            px[i * w + x, y] = rgb(PALETTE[arte.C[c]])
    im.save(path, optimize=True)


def main(out):
    os.makedirs(out, exist_ok=True)
    manifest = {}
    for name, key in STATES.items():
        _, frames, fps, _, _ = arte.ESTD[key]
        strip(frames, os.path.join(out, name + ".png"))
        manifest[name] = {"frames": len(frames), "fps": fps}
    extra = {
        "reparado-otro": ([arte.esc_arreglado(k, "buho") for k in (0, 1)], 4),
        "llegada-claude": ([llegada(k, "claude") for k in range(4)], 6),
        "llegada-otro": ([llegada(k, "otro") for k in range(4)], 6),
    }
    for name, (frames, fps) in extra.items():
        strip(frames, os.path.join(out, name + ".png"))
        manifest[name] = {"frames": len(frames), "fps": fps}
    with open(os.path.join(out, "sprites.json"), "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(os.path.dirname(out.rstrip("/")) or ".", "Sprites.js"), "w") as f:
        f.write(".pragma library\n// Generado por exportar.py: fotogramas y fps de cada tira de sprites/ (propuesta B).\n"
                "var S = %s;\n" % json.dumps(manifest, sort_keys=True))
    print("%d tiras en %s" % (len(manifest), out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprites"))
