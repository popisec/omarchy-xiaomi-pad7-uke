#!/bin/bash
# relanzar-shell.sh ["VAR=1 VAR2=x"] — EN la tablet (root, por ssh: bash -s "VARS" < relanzar-shell.sh). Reinicia la shell como usuario-uke
# con esas variables de entorno (vacio = sin variables, como siempre) usando una copia de omarchy-restart-shell, y desliza a la pagina 2.
# Para perfiles: "QSG_RENDER_TIMING=1" (tiempos de Qt en el journal, etiqueta omarchy-shell), "QV4_PROFILE_WRITE_PERF_MAP=1" (/tmp/perf-PID.map).
VARS="$1"
sed "s|hl.dsp.exec_cmd(\"omarchy-launch-shell\")|hl.dsp.exec_cmd(\"env $VARS omarchy-launch-shell\")|" /usr/bin/omarchy-restart-shell > /tmp/koi-restart
chmod 755 /tmp/koi-restart
S=$(ls -td /run/user/1001/hypr/*/ | head -1); S=${S%/}; S=${S##*/}
setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 HYPRLAND_INSTANCE_SIGNATURE=$S WAYLAND_DISPLAY=wayland-1 \
  PATH=/usr/share/omarchy/bin:/usr/local/bin:/usr/bin OMARCHY_PATH=/usr/share/omarchy DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus /tmp/koi-restart
echo "rc=$?"; sleep 3
P=$(pgrep -x quickshell | tail -1); echo "pid $P"; tr '\0' '\n' < /proc/$P/environ | grep -E '^(QSG|QV4|QT_LOGGING)'
[ "${PAGINA2:-1}" = 1 ] && { sleep 6; cd /root && python3 -B mt-inject.py --path-file /tmp/mtp --wait 1 "path:2700,1200;500,1200" 2>&1 | tail -1; }
