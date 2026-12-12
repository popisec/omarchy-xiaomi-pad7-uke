#!/bin/bash
# Medida de gestos de uke-notes en una instancia APARTE (notas-gestos, 2-nov-2026). Como root, con turno pantalla.
# Uso: medir.sh BINARIO ETIQUETA PENMODE GESTO...
set -Eeuo pipefail
BIN=$1; TAG=$2; MODE=$3; shift 3
U=1001; RUN=/run/user/$U
T=/home/omarchy/.cache/uke-notes-gestos
SIG=$(ls "$RUN/hypr" | head -1)
AS=(setpriv --reuid=$U --regid=$U --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=$RUN WAYLAND_DISPLAY=wayland-1
    HYPRLAND_INSTANCE_SIGNATURE=$SIG DBUS_SESSION_BUS_ADDRESS=unix:path=$RUN/bus)
MT=/home/omarchy/Projects/uke-notes/mt-inject.py
"${AS[@]}" mkdir -p "$T"/{config/uke-notes,data,cache,run,out,bin}
chmod 700 "$T/run"
install -o $U -g $U -m 755 "$BIN" "$T/bin/uke-notes"
install -o $U -g $U -m 644 "${PDF:-/root/gestos/rayas8.pdf}" "$T/rayas8.pdf"
install -o $U -g $U -m 644 /root/gestos/gestos.py "$T/gestos.py"
printf '[uke-notes]\nwelcomeSeen=true\npenMode=%s\ncontinuousScroll=true\n%s' "$MODE" "${EXTRA_CONF:-}" > "$T/config/uke-notes/uke-notes.conf"
chown $U:$U "$T/config/uke-notes/uke-notes.conf"
O=$T/out/$TAG; "${AS[@]}" mkdir -p "$O"
"${AS[@]}" env XDG_RUNTIME_DIR="$T/run" WAYLAND_DISPLAY="$RUN/wayland-1" XDG_CONFIG_HOME="$T/config" \
  XDG_DATA_HOME="$T/data" XDG_CACHE_HOME="$T/cache" XDG_STATE_HOME="$T/state" UKE_AUTOSYNC=0 UKE_GESTURE_LOG=1 QT_FORCE_STDERR_LOGGING=1 \
  QT_LOGGING_RULES="qt.quick.flickable*=true;qt.quick.flickable.filter=false;qt.quick.flickable.replay=false" \
  QT_MESSAGE_PATTERN='%{time process} %{category} %{message}' \
  UKE_PDFIUM_LIB=/usr/lib/uke-notes/libpdfium.so ${EXTRA_ENV:-} \
  setsid "$T/bin/uke-notes" --abrir-pdf "$T/rayas8.pdf" --leccion prueba-gestos > "$O/app.log" 2>&1 &
sleep 9
APP=$(pgrep -f "$T/bin/uke-notes" | head -1)
ACT=$("${AS[@]}" hyprctl activewindow -j)
echo "$ACT" | grep -q "\"pid\": $APP," || { echo "la ventana activa NO es la instancia de prueba: paro"; kill "$APP"; exit 1; }
echo "$ACT" | grep -E '"at"|"size"' | tr -d ' \n'; echo
"${AS[@]}" grim "$O/antes.png"
# Rafaga de capturas de la franja central (300x700 logicos) con `grim -g` y, al final, video con ffmpeg.
# NO usar wf-recorder con Hyprland 0.57.2: con region (-g) o con la salida entera (-o) deja una sesion de screenshare
# colgada por fotograma (~3 600/min a 60 fps) y acaba dando tirones a todo el escritorio (arreglado upstream en 4a09f8d1).
# grim usa ext-image-copy-capture y no fuga (comprobado 10-dic, ~470 capturas con el contador quieto).
# Ver docs/informes/pantalla-gpu/CAPTURA-HYPRLAND-20261206.md y NOTAS 10-dic.
if [ -z "${NOREC:-}" ]; then
  mkdir -p "$O/fotos"
  ( i=0; while [ ! -e "$O/fotos.stop" ]; do "${AS[@]}" grim -g "650,250 300x700" "$O/fotos/$(printf %05d $i).png"; i=$((i+1)); done ) &
  REC=$!
fi
sleep 1.5
date +%s.%N > "$O/t0"
"${AS[@]}" python3 "$T/gestos.py" "$MT" "$T/mt.path" "$@" | tee "$O/gestos.txt"
"${AS[@]}" hyprctl activewindow -j | grep -q "\"pid\": $APP," && echo "la instancia de prueba sigue activa" || echo "OJO: la ventana activa cambio"
sleep 0.5
if [ -z "${NOREC:-}" ]; then
  touch "$O/fotos.stop"; wait $REC 2>/dev/null || true
  n=$(ls "$O/fotos" | wc -l); echo "capturas: $n"
  ffmpeg -loglevel error -y -framerate 15 -i "$O/fotos/%05d.png" -c:v libx264 -preset ultrafast -pix_fmt yuv420p "$O/video.mkv" \
    || echo "OJO: no se pudo montar el video; quedan las capturas en fotos/"
fi
"${AS[@]}" grim "$O/despues.png"
kill "$APP"; sleep 1
echo "fin $TAG"
