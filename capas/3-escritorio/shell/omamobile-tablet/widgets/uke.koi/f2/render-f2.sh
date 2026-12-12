#!/bin/bash
# render-f2.sh ESCENA DIR_SALIDA — SOLO para iterar en el PC: fotogramas PNG (420x148) de una escena de f2/escenas-f2.js con los ficheros del widget
# (shader de calma, pond.base.frag.qsb). Necesita qml6, xvfb-run y Mesa (llvmpipe). La evidencia que vale es la tablet.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; ESC="$1"; OUT="$2"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp "$W"/{koi.js,pondu.js,criaturas.js,pond.frag.qsb,pond.base.frag.qsb,Estanque.qml,atlas.png,giro.js,clima.js,esquinas.frag.qsb} "$T"/
sed -e 's|"\.\./|"|' "$AQUI/render-f2.qml" > "$T/render.qml"
cp "$AQUI/escenas-f2.js" "$T"/
mkdir -p "$OUT"; rm -f "$OUT"/*.png
QT_QPA_PLATFORM=xcb QT_FORCE_STDERR_LOGGING=1 xvfb-run -a -s "-screen 0 640x480x24" timeout 600 qml6 "$T/render.qml" -- "$ESC" "$OUT" 2>&1 | grep -v "^qt.qpa\|libEGL\|MESA" | head -20 || true
ls "$OUT" | wc -l
