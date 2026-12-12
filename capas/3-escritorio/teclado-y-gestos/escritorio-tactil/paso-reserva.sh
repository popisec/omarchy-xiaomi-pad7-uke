#!/bin/bash
# paso: opcion «Subir app» del teclado (reserva su zona). Apagada: la ventana no encoge; encendida: encoge la altura del
# teclado. Latencia de aparicion en ambos casos. Deja la opcion APAGADA (por defecto).
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
PL=/home/omarchy/.config/omarchy/plugins/omarkyy.tablet
S() { ssh -i "$KEY" -o BatchMode=yes root@uke "$@"; }
for f in Keyboard.qml Service.qml; do S "cat > $PL/$f && chown omarchy:omarchy $PL/$f" < "$HERE/../touch-mode/fork/$f"; done
for f in osk-entry.py osk-latencia.py; do S "cat > /tmp/$f" < "$HERE/$f"; done
{ cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
cat <<'REMOTE'
omarchy restart shell >/dev/null 2>&1; sleep 11; cd /tmp
size() { hyprctl clients -j | python3 -c "import json,sys;c=next(c for c in json.load(sys.stdin) if c['class']=='uke.oskprueba');print(c['size'][0],'x',c['size'][1])"; }
python3 -I /tmp/osk-entry.py --sin-campo >/dev/null 2>&1 & A=$!; sleep 2
python3 -I /tmp/osk-entry.py >/dev/null 2>&1 & B=$!; sleep 2.5
echo "opcion: $(omarchy-shell omarkyy.tablet status | grep -o '"reserve":[a-z]*')  teclado: $(hyprctl layers | grep -o 'xywh: [0-9 ]*, a: 1, namespace: omarchy-keyboard' | cut -d, -f1)"
echo "APAGADA: ventana $(size)"
python3 -I /tmp/osk-latencia.py 10 uke.oskprueba uke.osksincampo | grep aparicion
omarchy-shell omarkyy.tablet reserveToggle >/dev/null; sleep 0.5
hyprctl eval "hl.dispatch(hl.dsp.focus({ window = \"class:uke.osksincampo\" }))" >/dev/null; sleep 1
hyprctl eval "hl.dispatch(hl.dsp.focus({ window = \"class:uke.oskprueba\" }))" >/dev/null; sleep 1.5
echo "ENCENDIDA ($(omarchy-shell omarkyy.tablet status | grep -o '"reserve":[a-z]*')): ventana $(size)"
grim /tmp/reserva.png
python3 -I /tmp/osk-latencia.py 10 uke.oskprueba uke.osksincampo | grep aparicion
hyprctl eval "hl.dispatch(hl.dsp.focus({ window = \"class:uke.osksincampo\" }))" >/dev/null; sleep 1
echo "ENCENDIDA, teclado oculto: ventana entry $(size)"
omarchy-shell omarkyy.tablet reserveToggle >/dev/null; sleep 0.5
echo "restaurada: $(omarchy-shell omarkyy.tablet status | grep -o '"reserve":[a-z]*'), fichero: $(cat ~/.local/state/uke-touch-mode/reserve)"
kill $A $B
REMOTE
} | S 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'
S 'cat /tmp/reserva.png' > /home/usuario/proyectos/otro-proyecto/omarchy-uke/docs/informes/apps-escritorio/capturas-escritorio-tactil-20261022/osk-subir-app.png
