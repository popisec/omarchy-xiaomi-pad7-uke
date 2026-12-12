#!/bin/bash
# paso: desplegar Keyboard.qml sin Text.Fit, captura del teclado con sugerencias y medida de coste/latencia
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
PL=/home/omarchy/.config/omarchy/plugins/omarkyy.tablet
S() { ssh -i "$KEY" -o BatchMode=yes root@uke "$@"; }
S "cat > $PL/Keyboard.qml && chown omarchy:omarchy $PL/Keyboard.qml" < "$HERE/../touch-mode/fork/Keyboard.qml"
for f in osk-entry.py osk-latencia.py; do S "cat > /tmp/$f" < "$HERE/$f"; done
{ cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
cat <<'REMOTE'
omarchy restart shell >/dev/null 2>&1; sleep 10; cd /tmp
python3 -I /tmp/osk-entry.py --sin-campo >/dev/null 2>&1 & A=$!; sleep 2
python3 -I /tmp/osk-entry.py >/dev/null 2>&1 & B=$!; sleep 2.5
for c in h o l; do omarchy-shell omarkyy.tablet type "$c" >/dev/null 2>&1; sleep 0.15; done; sleep 0.8; grim /tmp/osk-fit.png
python3 -I /tmp/osk-latencia.py 20 uke.oskprueba uke.osksincampo | grep aparicion
kill $A $B
REMOTE
} | S 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'
S 'cat /tmp/osk-fit.png' > /home/usuario/proyectos/otro-proyecto/omarchy-uke/docs/informes/apps-escritorio/capturas-escritorio-tactil-20261022/osk-sin-fit.png
