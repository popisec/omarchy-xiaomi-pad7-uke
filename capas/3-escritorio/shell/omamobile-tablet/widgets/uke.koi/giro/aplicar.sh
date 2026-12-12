#!/bin/bash
# aplicar.sh — aplica el parche de giro al widget uke.koi (la carpeta de arriba): giro.patch + giro.js + test-giro.js + recompila el shader.
#   aplicar.sh            aplica en el arbol de trabajo (falla sin tocar nada si el parche no encaja)
#   aplicar.sh --en DIR   deja en DIR una copia del widget YA parcheada (no toca el repo; para probar o desplegar como widget aparte)
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$(cd "$AQUI/.." && pwd)"; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
QSB=${QSB:-/usr/lib/qt6/bin/qsb}
if [ "${1:-}" = "--en" ]; then
  D="$2"; mkdir -p "$D"
  (cd "$W" && tar -cf - --exclude=giro --exclude=diseno .) | tar -C "$D" -xf -
  REL="$(realpath --relative-to="$REPO" "$W")"
  (cd "$D" && git init -q . 2>/dev/null && git apply -p"$(( $(tr -cd / <<<"$REL" | wc -c) + 2 ))" "$AQUI/giro.patch" && rm -rf .git)
  W="$D"
else
  git -C "$REPO" apply --check "$AQUI/giro.patch"
  git -C "$REPO" apply "$AQUI/giro.patch"
fi
cp "$AQUI/giro.js" "$AQUI/test-giro.js" "$W"/
"$QSB" --glsl "100 es,120,150" --hlsl 50 --msl 12 -o "$W/pond.frag.qsb" "$W/pond.frag"
(cd "$W" && node test-giro.js | tail -2 && node test.js | tail -1)
echo "aplicado en $W"
