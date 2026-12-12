#!/bin/bash
# paso: ¿de dónde salen los ~160 ms de CPU del shell por cada aparición del teclado? Variantes medidas en la tablet:
#  V0 actual · V2 sin animación de capa del teclado (hl.layer_rule no_anim) · V1 teclas sin Text.Fit (fuente fija)
# Por variante: 20 cambios entre una ventana con campo y otra sin campo (CPU Hyprland/shell) + latencia de aparición (10).
# Al final se restaura Keyboard.qml del repo y se recarga Hyprland y el shell.
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
PL=/home/omarchy/.config/omarchy/plugins/omarkyy.tablet
S() { ssh -i "$KEY" -o BatchMode=yes root@uke "$@"; }
for f in osk-entry.py osk-latencia.py; do S "cat > /tmp/$f" < "$HERE/$f"; done
S "cat > /tmp/Keyboard-v1.qml" < /tmp/claude-1000/Keyboard-v1.qml
U() { { cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
cat; } | S 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'; }
MIDE='cd /tmp; H=$(pgrep -x Hyprland); Q=$(pgrep -x quickshell); hz=$(getconf CLK_TCK)
python3 -I /tmp/osk-entry.py --sin-campo >/dev/null 2>&1 & A=$!; sleep 2
python3 -I /tmp/osk-entry.py >/dev/null 2>&1 & B=$!; sleep 2.5
wa=$(hyprctl clients -j | python3 -c "import json,sys;print(next(c[\"workspace\"][\"id\"] for c in json.load(sys.stdin) if c[\"class\"]==\"uke.osksincampo\"))")
wb=$(hyprctl clients -j | python3 -c "import json,sys;print(next(c[\"workspace\"][\"id\"] for c in json.load(sys.stdin) if c[\"class\"]==\"uke.oskprueba\"))")
a=$(awk "{print \$14+\$15}" /proc/$H/stat); q=$(awk "{print \$14+\$15}" /proc/$Q/stat)
for i in $(seq 10); do hyprctl eval "hl.dispatch(hl.dsp.focus({ workspace = $wa }))" >/dev/null; sleep 0.6; hyprctl eval "hl.dispatch(hl.dsp.focus({ workspace = $wb }))" >/dev/null; sleep 0.6; done
b=$(awk "{print \$14+\$15}" /proc/$H/stat); r=$(awk "{print \$14+\$15}" /proc/$Q/stat)
echo "  20 cambios con teclado: Hyprland $(( (b-a)*1000/hz )) ms, shell $(( (r-q)*1000/hz )) ms"
python3 -I /tmp/osk-latencia.py 10 uke.oskprueba uke.osksincampo | grep aparicion | sed "s/^/  /"
kill $A $B'
echo "== V0 actual"; echo "$MIDE" | U
echo "== V2 sin animación de capa"; { echo "hyprctl eval 'hl.layer_rule({ name = \"uke-osk-slide\", match = { namespace = \"omarchy-keyboard\" }, no_anim = true })' >/dev/null"; echo "$MIDE"; echo "hyprctl reload >/dev/null"; } | U
echo "== V1 teclas sin Text.Fit"; S "cp $PL/Keyboard.qml /tmp/Keyboard-orig.qml && cp /tmp/Keyboard-v1.qml $PL/Keyboard.qml && chown omarchy:omarchy $PL/Keyboard.qml"
{ echo "omarchy restart shell >/dev/null 2>&1; sleep 10"; echo "$MIDE"; } | U
S "cp /tmp/Keyboard-orig.qml $PL/Keyboard.qml && chown omarchy:omarchy $PL/Keyboard.qml"
echo "omarchy restart shell >/dev/null 2>&1; sleep 9; hyprctl configerrors; omarchy-shell omarkyy.tablet status | cut -c1-40" | U
echo "== restaurado"
