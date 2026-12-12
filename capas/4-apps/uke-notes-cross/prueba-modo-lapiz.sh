#!/bin/bash
# Prueba del modo lapiz de uke-notes EN LA TABLETA, sin tocar los cuadernos del dueño (28-oct-2026).
# Se ejecuta en la tablet como root, con turno «pantalla»:  bash prueba-modo-lapiz.sh BINARIO PDF [penMode=true|false]
# - Instancia APARTE: XDG_CONFIG/DATA/CACHE/RUNTIME en ~omarchy/.cache/uke-notes-prueba (otro lock, otra library.db),
#   sync apagado (UKE_AUTOSYNC=0, y sin cuenta en esa config). La clase de ventana sigue siendo «uke-notes», asi que
#   el lapiz llega como tableta (lista «tableta» de ~/.config/uke-pen.conf), igual que en la de verdad.
# - Lapiz sintetico: pen-inject.py (tableta uinput como el Focus Pen). Dedo sintetico: mt-inject.py (tactil MT).
# - Evidencia: UKE_PEN_LOG=1 (eventos que llegan a la ventana) + capturas con cursor (grim -c) en $T/capturas.
set -Eeuo pipefail
BIN=$1; PDF=$2; MODE=${3:-true}
U=$(id -u omarchy); RUN=/run/user/$U
T=/home/omarchy/.cache/uke-notes-prueba
SIG=$(ls "$RUN/hypr" | head -1)
AS=(setpriv --reuid="$U" --regid="$U" --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR="$RUN" WAYLAND_DISPLAY=wayland-1
    HYPRLAND_INSTANCE_SIGNATURE="$SIG" DBUS_SESSION_BUS_ADDRESS=unix:path=$RUN/bus)
P=/home/omarchy/Projects/uke-notes
MT=/home/omarchy/.cache/uke-notes-prueba/mt-inject.py

"${AS[@]}" mkdir -p "$T"/{config/uke-notes,data,cache,run,capturas,bin}
chmod 700 "$T/run"
install -o omarchy -g omarchy -m 755 "$BIN" "$T/bin/uke-notes"
install -o omarchy -g omarchy -m 644 "$PDF" "$T/prueba-lapiz.pdf"
printf '[uke-notes]\nwelcomeSeen=true\npenMode=%s\n' "$MODE" > "$T/config/uke-notes/uke-notes.conf"
chown omarchy:omarchy "$T/config/uke-notes/uke-notes.conf"

hypr() { "${AS[@]}" hyprctl "$@"; }
shot() { "${AS[@]}" grim -c "$T/capturas/$1.png"; echo "captura $1"; }

"${AS[@]}" env XDG_RUNTIME_DIR="$T/run" WAYLAND_DISPLAY="$RUN/wayland-1" XDG_CONFIG_HOME="$T/config" \
  XDG_DATA_HOME="$T/data" XDG_CACHE_HOME="$T/cache" UKE_AUTOSYNC=0 UKE_PEN_LOG=1 \
  UKE_PDFIUM_LIB=/usr/lib/uke-notes/libpdfium.so \
  setsid "$T/bin/uke-notes" --abrir-pdf "$T/prueba-lapiz.pdf" --leccion prueba-lapiz > "$T/app.log" 2>&1 &
sleep 8
APP=$(pgrep -f "$T/bin/uke-notes" | head -1)
echo "pid de prueba: $APP"
ACT=$(hypr activewindow -j)
echo "$ACT" | grep -E '"class"|"pid"|"at"|"size"' | tr -d ' \n'; echo
echo "$ACT" | grep -q "\"pid\": $APP," || { echo "la ventana activa NO es la instancia de prueba: paro"; kill "$APP"; exit 1; }

# Fracciones de pantalla del centro de la ventana (monitor sin rotar: 1600x1068 logicos a escala 2).
read -r FX FY FX2 FY2 < <(echo "$ACT" | python3 -c '
import json,sys; w=json.load(sys.stdin); (x,y),(cw,ch)=w["at"],w["size"]
cx,cy=x+cw/2,y+ch*0.55
print(f"{cx/1600:.3f} {cy/1068:.3f} {(cx+250)/1600:.3f} {cy/1068:.3f}")')
echo "centro de la hoja ~ $FX,$FY"

shot 0-antes
# 1) Lapiz: cerca sin tocar (hover) 1,2 s -> captura (no debe verse cursor sobre la app)
# (eventos de posicion seguidos, como el lapiz de verdad: con un hover quieto libinput saca la herramienta a los ~90 ms)
python3 -c "
for i in range(300): print(f'hover {$FX+0.0001*(i%2):.4f} $FY'); print('wait 0.01')" > "$T/guion-hover.txt"
"${AS[@]}" python3 "$P/pen-inject.py" < "$T/guion-hover.txt" > /dev/null &
PEN=$!
sleep 2.6; shot 1-lapiz-cerca; wait "$PEN"
sleep 0.8; shot 1b-lapiz-fuera
# 2) Lapiz: trazo recto -> debe pintar desde el primer punto
printf 'hover %s %s\nwait 0.5\nline %s %s %s %s 0.6\n' "$FX" "$FY" "$FX" "$FY" "$FX2" "$FY2" | "${AS[@]}" python3 "$P/pen-inject.py" > /dev/null
sleep 0.6; shot 2-lapiz-trazo
# 3) Dedo: arrastre de un dedo en vertical por la hoja (modo lapiz: desplaza, no pinta)
PX=$(python3 -c "print(int($FX*3200))"); PY=$(python3 -c "print(int(($FY+0.10)*2136))"); PY2=$(python3 -c "print(int(($FY-0.15)*2136))")
"${AS[@]}" python3 "$MT" --path-file "$T/mt.path" --wait 1 "path:$PX,$PY;$PX,$PY2" > /dev/null
sleep 0.8; shot 3-dedo-arrastre
# 4) Dos dedos: pellizco (amplia)
"${AS[@]}" python3 "$MT" --path-file "$T/mt.path" --wait 1 pinch_out > /dev/null
sleep 0.8; shot 4-dos-dedos
hypr activewindow -j | grep -q "\"pid\": $APP," && echo "la instancia de prueba sigue activa"
sleep 0.5; shot 5-final
kill "$APP"; sleep 1
echo "--- eventos (UKE_PEN_LOG) ---"
grep '^\[pen' "$T/app.log" | awk '{print $3}' | sort | uniq -c
grep -n 'tablet-enter\|tablet-press\|tablet-release\|tablet-leave\|touch-begin\|touch-end' "$T/app.log" | head -40
