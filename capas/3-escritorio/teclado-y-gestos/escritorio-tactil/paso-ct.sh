#!/bin/bash
# paso: desplegar osk-daemon.c + Service.qml con las pistas del campo en status, y leerlas en un campo GTK4, el buscador del
# lanzador (Qt, ImhNoPredictiveText) y foot (terminal)
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
PL=/home/omarchy/.config/omarchy/plugins/omarkyy.tablet
S() { ssh -i "$KEY" -o BatchMode=yes root@uke "$@"; }
for f in osk-daemon.c Service.qml; do S "cat > $PL/$f && chown omarchy:omarchy $PL/$f" < "$HERE/../touch-mode/fork/$f"; done
for f in osk-entry.py; do S "cat > /tmp/$f" < "$HERE/$f"; done
S "cat > /tmp/osk-click.py" < "$HERE/../touch-mode/osk-click.py"
{ cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
cat <<'REMOTE'
ct() { omarchy-shell omarkyy.tablet status 2>/dev/null | grep -o '"ct":"[^"]*"\|"imActive":[a-z]*\|"app":"[^"]*"' | tr '\n' ' '; echo; }
omarchy restart shell >/dev/null 2>&1; sleep 11; cd /tmp
python3 -I /tmp/osk-entry.py >/dev/null 2>&1 & B=$!; sleep 2.5
echo "GTK4 Entry:  $(ct)"
omarchy-shell uke.launcher open >/dev/null 2>&1; sleep 1.5; python3 -I /tmp/osk-click.py 0.47,0.057; sleep 1.2
echo "lanzador:    $(ct)"
omarchy-shell uke.launcher close >/dev/null 2>&1; kill $B; sleep 1
foot --title osk-ct -e sh -c 'sleep 6' & F=$!; sleep 3
echo "foot:        $(ct)"
kill $F
REMOTE
} | S 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'
