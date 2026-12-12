#!/bin/bash
# render-f5.sh HORA SEMILLA DIR_SALIDA — SOLO para iterar en el PC: fotogramas PNG (840x296 = 210x74 de arte x4) del guion de render-f5.qml
# (abrir el album con la historia simulada, pasar 3 fichas, la rara, cerrar). Necesita qml6, xvfb-run y Mesa (llvmpipe). La evidencia que vale es la tablet.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; HORA="$1"; SEM="$2"; OUT="$3"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/w/f5"
cp "$W"/{koi.js,pondu.js,criaturas.js,reacciones.js,album.js,pond.frag.qsb,pond.base.frag.qsb,Estanque.qml,atlas.png,giro.js,clima.js,esquinas.frag.qsb} "$T/w"/
cp "$AQUI"/render-f5.qml "$T/w/f5"/
mkdir -p "$OUT"; find "$OUT" -maxdepth 1 -name '*.png' -delete
QT_QPA_PLATFORM=xcb QT_FORCE_STDERR_LOGGING=1 xvfb-run -a -s "-screen 0 1024x480x24" timeout 600 qml6 "$T/w/f5/render-f5.qml" -- "$HORA" "$SEM" "$OUT" 2>&1 | grep -v "^qt.qpa\|libEGL\|MESA" | head -20 || true
ls "$OUT" | wc -l
