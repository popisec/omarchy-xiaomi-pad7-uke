#!/bin/bash
# paso: desplegar osk-daemon.c (sin prediccion si el campo lo pide) + uke.launcher (PreferLowercase), comprobar el buscador
# del lanzador sin sugerencias y la regresion de sugerencias en GTK
HERE=$(cd "$(dirname "$0")" && pwd); KEY=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)/build/rootfs/uke-arch-root
PL=/home/omarchy/.config/omarchy/plugins
S() { ssh -i "$KEY" -o BatchMode=yes root@uke "$@"; }
S "cat > $PL/omarkyy.tablet/osk-daemon.c && chown omarchy:omarchy $PL/omarkyy.tablet/osk-daemon.c" < "$HERE/../touch-mode/fork/osk-daemon.c"
tar -C "$HERE/uke.launcher" --owner=omarchy --group=omarchy -cf - . | S "tar -x -C $PL/uke.launcher && chown -R omarchy:omarchy $PL/uke.launcher"
S "cat > /tmp/osk-click.py" < "$HERE/../touch-mode/osk-click.py"
{ cat <<'PRE'
export XDG_RUNTIME_DIR=/run/user/1001 HOME=/home/omarchy USER=omarchy WAYLAND_DISPLAY=wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus
export HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) LANG=C.UTF-8 OMARCHY_PATH=/usr/share/omarchy
export PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin
PRE
cat <<'REMOTE'
omarchy restart shell >/dev/null 2>&1; sleep 11
hyprctl eval 'hl.dispatch(hl.dsp.focus({ workspace = "empty" }))' >/dev/null; sleep 0.5
omarchy-shell uke.launcher open >/dev/null 2>&1; sleep 1.5; python3 -I /tmp/osk-click.py 0.47,0.057; sleep 1.2
for c in f i r; do omarchy-shell omarkyy.tablet type "$c" >/dev/null 2>&1; sleep 0.2; done; sleep 0.8
st=$(omarchy-shell omarkyy.tablet status 2>/dev/null)
echo "lanzador: $(echo "$st" | grep -o '"ct":"[^"]*"\|"sugs":\[[^]]*\]\|"imActive":[a-z]*' | tr '\n' ' ')"
echo "$st" | grep -q '"sugs":\[\]' && echo "PASS  buscador del lanzador sin sugerencias" || echo "FAIL  el buscador del lanzador sugiere"
omarchy-shell uke.launcher close >/dev/null 2>&1
REMOTE
} | S 'setpriv --reuid=1001 --regid=1001 --init-groups bash -s'
echo "== REGRESION"; timeout 300 bash "$HERE/osk-pred-test.sh" 2>&1 | grep -E "PASS|FAIL|RESULT"
