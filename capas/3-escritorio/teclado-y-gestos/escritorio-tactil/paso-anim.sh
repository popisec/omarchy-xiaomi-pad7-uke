#!/bin/bash
# paso: coste en CPU de Hyprland y del shell de 20 cambios de app entre dos ventanas SIN campo de texto (sin teclado),
# con las animaciones de tablet.lua y sin animaciones; y lo mismo con el teclado entrando y saliendo
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
ssh -i "$KEY" -o BatchMode=yes root@uke "cat > /tmp/osk-entry.py" < "$HERE/osk-entry.py"
{ cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
cat <<'REMOTE'
cd /tmp; H=$(pgrep -x Hyprland); Q=$(pgrep -x quickshell); hz=$(getconf CLK_TCK)
ws() { hyprctl clients -j | python3 -c "import json,sys;print(next(c['workspace']['id'] for c in json.load(sys.stdin) if c['class']=='$1'))"; }
run() { a=$(awk '{print $14+$15}' /proc/$H/stat); q=$(awk '{print $14+$15}' /proc/$Q/stat)
  for i in $(seq 10); do hyprctl eval "hl.dispatch(hl.dsp.focus({ workspace = $1 }))" >/dev/null; sleep 0.6; hyprctl eval "hl.dispatch(hl.dsp.focus({ workspace = $2 }))" >/dev/null; sleep 0.6; done
  b=$(awk '{print $14+$15}' /proc/$H/stat); r=$(awk '{print $14+$15}' /proc/$Q/stat)
  echo "$3: Hyprland $(( (b-a)*1000/hz )) ms, shell $(( (r-q)*1000/hz )) ms de CPU en 20 cambios"; }
python3 -I /tmp/osk-entry.py --sin-campo >/dev/null 2>&1 & A=$!; sleep 2
python3 -I /tmp/osk-entry.py --sin-campo >/dev/null 2>&1 & B=$!; sleep 2
hyprctl clients -j | python3 -c "import json,sys;print(' '.join(str(c['workspace']['id']) for c in json.load(sys.stdin) if c['class']=='uke.osksincampo'))" > /tmp/w2
read W1 W2 < /tmp/w2
python3 -I /tmp/osk-entry.py >/dev/null 2>&1 & C=$!; sleep 2; WE=$(ws uke.oskprueba)
run $W1 $W2 "sin teclado, con animaciones"
run $W1 $WE "teclado entra/sale, con animaciones"
hyprctl eval 'hl.config({ animations = { enabled = false } })' >/dev/null
run $W1 $W2 "sin teclado, SIN animaciones"
run $W1 $WE "teclado entra/sale, SIN animaciones"
hyprctl reload >/dev/null; sleep 1; echo "animaciones restauradas: $(hyprctl getoption animations:enabled | head -1)"
kill $A $B $C
REMOTE
} | ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 root@uke 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'
