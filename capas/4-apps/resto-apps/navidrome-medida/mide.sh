#!/bin/bash
# mide.sh SEGUNDOS ETIQUETA — CPU (% de un nucleo) y PSS de quickshell y del mpv de Navidrome durante SEGUNDOS.
# Se ejecuta en la tablet como root. Solo lee /proc.
T=${1:-60}; L=${2:-medida}
qs=$(pgrep -u omarchy -f '^quickshell -n -p /usr/share/omarchy/shell' | head -1)   # la shell (hay otro quickshell aparte)
mp=$(pgrep -u omarchy -f 'navidrome-mpv.sock' | head -1)
hz=$(getconf CLK_TCK)
tk() { [ -n "$1" ] && [ -r /proc/$1/stat ] && awk '{print $14+$15}' /proc/$1/stat || echo 0; }
# PSS + SwapPss: con zram lleno, el PSS solo engana (26-oct: quickshell 30 MB de PSS con 243 MB en swap).
pss() { [ -n "$1" ] && awk '/^(Pss|SwapPss):/{s+=$2} END{print int(s/1024)}' /proc/$1/smaps_rollup 2>/dev/null || echo -; }
a1=$(tk $qs); b1=$(tk $mp); sleep $T; a2=$(tk $qs); b2=$(tk $mp)
printf '%s\t%ss\tquickshell %s%% PSS+swap %s MB\tmpv %s%% PSS+swap %s MB\n' "$L" "$T" \
  "$(awk -v d=$((a2-a1)) -v h=$hz -v t=$T 'BEGIN{printf "%.2f", d*100/h/t}')" "$(pss $qs)" \
  "$(awk -v d=$((b2-b1)) -v h=$hz -v t=$T 'BEGIN{printf "%.2f", d*100/h/t}')" "$(pss $mp)"
