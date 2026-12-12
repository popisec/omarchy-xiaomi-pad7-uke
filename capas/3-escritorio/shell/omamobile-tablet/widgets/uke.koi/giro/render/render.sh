#!/bin/bash
# render.sh DIR_WIDGET ESCENA DIR_SALIDA — SOLO para iterar en el PC: fotogramas PNG (212x80) de una escena de escenas.js con los
# ficheros del widget que haya en DIR_WIDGET (koi.js, pondu.js, pond.frag.qsb, Estanque.qml, atlas.png y giro.js si existe).
# Necesita qml6, xvfb-run y Mesa (llvmpipe). La evidencia que vale es la grabacion de la tablet (../grabar/).
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$1"; ESC="$2"; OUT="$3"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp "$W"/{koi.js,pondu.js,pond.frag.qsb,Estanque.qml,atlas.png} "$T"/; cp "$W"/esquinas.frag.qsb "$T"/ 2>/dev/null || true
[ -f "$W/giro.js" ] && cp "$W/giro.js" "$T"/
cp "$AQUI"/render.qml "$AQUI"/escenas.js "$T"/
mkdir -p "$OUT"; rm -f "$OUT"/*.png
QT_QPA_PLATFORM=xcb QT_FORCE_STDERR_LOGGING=1 xvfb-run -a -s "-screen 0 640x480x24" timeout 300 qml6 "$T/render.qml" -- "$ESC" "$OUT" 2>&1 | grep -v "^qt.qpa\|libEGL\|MESA" | head -20 || true
ls "$OUT" | wc -l
