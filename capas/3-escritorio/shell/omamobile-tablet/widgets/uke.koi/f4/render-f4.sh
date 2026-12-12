#!/bin/bash
# render-f4.sh ESCENA DIR_SALIDA — SOLO para iterar en el PC: fotogramas PNG (420x148) de una escena de f4/escenas-f4.js con los ficheros del
# widget (shader de calma; completo para los fuegos). Necesita qml6, xvfb-run y Mesa (llvmpipe). La evidencia que vale es la tablet.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; ESC="$1"; OUT="$2"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/w/f4"
cp "$W"/{koi.js,pondu.js,criaturas.js,reacciones.js,pond.frag.qsb,pond.base.frag.qsb,Estanque.qml,atlas.png,giro.js,clima.js,esquinas.frag.qsb} "$T/w"/
cp "$AQUI"/{render-f4.qml,escenas-f4.js} "$T/w/f4"/
mkdir -p "$OUT"; find "$OUT" -maxdepth 1 -name '*.png' -delete
QT_QPA_PLATFORM=xcb QT_FORCE_STDERR_LOGGING=1 xvfb-run -a -s "-screen 0 640x480x24" timeout 600 qml6 "$T/w/f4/render-f4.qml" -- "$ESC" "$OUT" 2>&1 | grep -v "^qt.qpa\|libEGL\|MESA" | head -20 || true
ls "$OUT" | wc -l
