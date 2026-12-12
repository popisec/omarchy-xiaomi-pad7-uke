#!/bin/bash
# render-rev.sh ESCENA DIR_SALIDA — SOLO PC (revision final F7b, KOI-REVISION-FINAL-20261211): fotogramas PNG a 210x74 (el lienzo real de la
# casilla en la tablet) con los ficheros del widget y el shader real (qml6 + xvfb-run + llvmpipe). La evidencia que vale es la de la tablet.
#   ESCENA = una de f7/escenas-rev.js (hundimiento, variedadesA, variedadesB, viejos, luna0, luna25, luna50, luna75)
#          | t2:<escena de t2/escenas-t2.js> (garza dura 62 s aqui)  | f2:<escena de f2/escenas-f2.js> (shader de calma)
# GIF: ffmpeg -framerate FPS -i DIR/%04d.png -vf "scale=iw*4:ih*4:flags=neighbor,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none" x.gif
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; ESC="$1"; OUT="$2"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp "$W"/{koi.js,pondu.js,criaturas.js,pond.frag.qsb,pond.base.frag.qsb,Estanque.qml,atlas.png,giro.js,clima.js,esquinas.frag.qsb} "$T"/
A210='s/420/210/g; s/148/74/g'
case "$ESC" in
  t2:*) ESC="${ESC#t2:}"
    sed -e 's|import ".." as W||' -e 's|"\.\./|"|' -e "$A210" "$W/t2/render-t2.qml" > "$T/render.qml"
    sed -e 's/420, 148/210, 74/; s/garza:      { fps: 8,  dur: 36/garza:      { fps: 8,  dur: 62/; s/Cr.tocar(cr, st, 6, 100/Cr.tocar(cr, st, 6, 50/' "$W/t2/escenas-t2.js" > "$T/escenas-t2.js" ;;
  f2:*) ESC="${ESC#f2:}"
    sed -e 's|"\.\./|"|' -e "$A210" "$W/f2/render-f2.qml" > "$T/render.qml"
    sed -e 's/420, 148/210, 74/; s/x: 60 + i \* 90, y: 40 + (i % 2) \* 50/x: 30 + i * 45, y: 20 + (i % 2) * 25/' "$W/f2/escenas-f2.js" > "$T/escenas-f2.js" ;;
  *)
    sed -e 's|import ".." as W||' -e 's|"\.\./|"|' -e "$A210" -e 's/escenas-t2.js/escenas-rev.js/' \
        -e 's/faseLuna: 0.5/faseLuna: p.e.fase === undefined ? 0.5 : p.e.fase/' -e 's/Esc.guion(Koi, Cr, p, escena, t)//' \
        -e 's/Esc.T0 + Math.round/p.ahora + Math.round/' "$W/t2/render-t2.qml" > "$T/render.qml"
    cp "$AQUI/escenas-rev.js" "$T"/ ;;
esac
mkdir -p "$OUT"; rm -f "$OUT"/*.png
cd "$T" && QT_QPA_PLATFORM=xcb QT_FORCE_STDERR_LOGGING=1 xvfb-run -a -s "-screen 0 640x480x24" timeout 600 qml6 render.qml -- "$ESC" "$OUT" 2>&1 | grep -v "^qt.qpa\|libEGL\|MESA" | head -20 || true
ls "$OUT" | wc -l
