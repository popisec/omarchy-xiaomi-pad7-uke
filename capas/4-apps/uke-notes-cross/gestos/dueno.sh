#!/bin/bash
# Instancia APARTE de uke-notes para que el dueño haga gestos reales mientras se graba el tactil (notas-gestos, 2-nov-2026).
# Uso (root, turno pantalla): dueno.sh BINARIO ETIQUETA SEGUNDOS
set -Eeuo pipefail
BIN=$1; TAG=$2; SECS=${3:-90}
U=1001; RUN=/run/user/$U
T=/home/omarchy/.cache/uke-notes-gestos
SIG=$(ls "$RUN/hypr" | head -1)
AS=(setpriv --reuid=$U --regid=$U --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=$RUN WAYLAND_DISPLAY=wayland-1
    HYPRLAND_INSTANCE_SIGNATURE=$SIG DBUS_SESSION_BUS_ADDRESS=unix:path=$RUN/bus)
"${AS[@]}" mkdir -p "$T"/{config/uke-notes,data,cache,run,out,bin}
install -o $U -g $U -m 755 "$BIN" "$T/bin/uke-notes"
install -o $U -g $U -m 644 /root/gestos/rayas8.pdf "$T/rayas8.pdf"
printf '[uke-notes]\nwelcomeSeen=true\npenMode=true\ncontinuousScroll=true\n' > "$T/config/uke-notes/uke-notes.conf"
chown $U:$U "$T/config/uke-notes/uke-notes.conf"
O=$T/out/$TAG; "${AS[@]}" mkdir -p "$O"
"${AS[@]}" env XDG_RUNTIME_DIR="$T/run" WAYLAND_DISPLAY="$RUN/wayland-1" XDG_CONFIG_HOME="$T/config" \
  XDG_DATA_HOME="$T/data" XDG_CACHE_HOME="$T/cache" XDG_STATE_HOME="$T/state" UKE_AUTOSYNC=0 UKE_GESTURE_LOG=1 QT_FORCE_STDERR_LOGGING=1 \
  QT_LOGGING_RULES="qt.quick.flickable.velocity=true" QT_MESSAGE_PATTERN='%{time process} %{category} %{message}' \
  UKE_PDFIUM_LIB=/usr/lib/uke-notes/libpdfium.so \
  setsid "$T/bin/uke-notes" --abrir-pdf "$T/rayas8.pdf" --leccion prueba-gestos > "$O/app.log" 2>&1 &
sleep 8
APP=$(pgrep -f "$T/bin/uke-notes" | head -1)
"${AS[@]}" hyprctl activewindow -j | grep -q "\"pid\": $APP," || { echo "la ventana activa NO es la instancia de prueba"; }
echo "listo: graba $SECS s"
python3 /root/gestos/graba-tactil.py "$O/tactil.txt" "$SECS"
kill "$APP"; sleep 1
echo "fin $TAG"
