#!/bin/bash
# u.sh <cmd...>: ejecuta como usuario-uke en la sesión gráfica
H=$(ls -t /run/user/1001/hypr | head -1)
exec setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus HYPRLAND_INSTANCE_SIGNATURE=$H WAYLAND_DISPLAY=wayland-1 OMARCHY_PATH=/usr/share/omarchy PATH=/home/omarchy/.local/bin:/usr/share/omarchy/bin:/usr/local/bin:/usr/bin "$@"
