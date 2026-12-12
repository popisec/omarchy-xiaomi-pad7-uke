#!/bin/bash
# medir-qs.sh N : abre los ajustes rapidos N veces tocando la barra (mt-inject) y los cierra por IPC; saca las lineas de medida
E="setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-1 OMARCHY_PATH=/usr/share/omarchy PATH=/home/omarchy/.local/bin:/usr/local/bin:/usr/bin"
T=$(date +%s)
G=(); for i in $(seq 1 ${1:-3}); do G+=(tap1:0.6,0.012); done
python3 /home/omarchy/mt-inject.py --path-file /tmp/mt.path --wait 1.0 --stdin < <(for g in "${G[@]}"; do echo "$g"; sleep 2; $E omarchy-shell shell call omamobile.quicksettings dismiss "" >/dev/null 2>&1; sleep 1.5; done) >/dev/null
sleep 1
journalctl _UID=1001 --since @$T -o cat | grep "omamobile-quicksettings: reveal" | sed 's/.*reveal/reveal/'
