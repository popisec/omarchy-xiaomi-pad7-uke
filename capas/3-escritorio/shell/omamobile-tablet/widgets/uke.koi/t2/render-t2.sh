#!/bin/bash
# render-t2.sh ESCENA DIR_SALIDA — SOLO para iterar en el PC: fotogramas PNG (420x148) de una escena de t2/escenas-t2.js con los ficheros del widget.
# Necesita qml6, xvfb-run y Mesa (llvmpipe). La evidencia que vale es la grabacion de la tablet.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; ESC="$1"; OUT="$2"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp "$W"/{koi.js,pondu.js,criaturas.js,pond.frag.qsb,pond.base.frag.qsb,Estanque.qml,atlas.png,giro.js,clima.js,esquinas.frag.qsb} "$T"/
sed -e 's|import ".." as W||' -e 's|"\.\./|"|' "$AQUI/render-t2.qml" > "$T/render.qml"
cp "$AQUI/escenas-t2.js" "$T"/
mkdir -p "$OUT"; rm -f "$OUT"/*.png
QT_QPA_PLATFORM=xcb QT_FORCE_STDERR_LOGGING=1 xvfb-run -a -s "-screen 0 640x480x24" timeout 600 qml6 "$T/render.qml" -- "$ESC" "$OUT" 2>&1 | grep -v "^qt.qpa\|libEGL\|MESA" | head -20 || true
ls "$OUT" | wc -l
