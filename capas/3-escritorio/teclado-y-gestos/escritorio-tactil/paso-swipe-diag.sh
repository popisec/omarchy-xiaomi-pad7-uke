#!/bin/bash
# paso: copiar Keyboard/Service con la traza del trazo, reiniciar el shell y deslizar palabras sueltas mostrando lo que llega
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
PL=/home/omarchy/.config/omarchy/plugins/omarkyy.tablet
for f in Keyboard.qml Service.qml; do ssh -i "$KEY" -o BatchMode=yes root@uke "cat > $PL/$f && chown omarchy:omarchy $PL/$f" < "$HERE/../touch-mode/fork/$f"; done
for f in mt-inject.py osk-entry.py; do ssh -i "$KEY" -o BatchMode=yes root@uke "cat > /tmp/$f" < "$HERE/$f"; done
WORDS=${WORDS:-casa casa mesa paso nada}
{ cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
echo "WORDS='$WORDS'"
for w in $WORDS; do echo "P_$w='$(python3 "$HERE/osk-swipe-paths.py" $w)'"; done
cat <<'REMOTE'
omarchy restart shell >/dev/null 2>&1; sleep 9
cd /tmp; python3 -I /tmp/osk-entry.py >/dev/null 2>&1 & GP=$!
for i in $(seq 40); do hyprctl activewindow | grep -q oskprueba && break; sleep 0.5; done; sleep 1.5
for w in $WORDS; do
  omarchy-shell omarkyy.tablet key 30 1 >/dev/null 2>&1; omarchy-shell omarkyy.tablet key 111 0 >/dev/null 2>&1; sleep 0.3
  eval "p=\$P_$w"; python3 -I /tmp/mt-inject.py --path-file /tmp/mt.path --wait 1.2 "$p" >/dev/null 2>&1; sleep 0.6
  st=$(omarchy-shell omarkyy.tablet status 2>/dev/null)
  echo "$w -> [$(cat /tmp/osk-entry.txt)]  trazo: $(echo "$st" | grep -o '"swipe":"[^"]*"')  sugs: $(echo "$st" | grep -o '"sugs":\[[^]]*\]')"
done
kill $GP
REMOTE
} | ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 root@uke 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'
