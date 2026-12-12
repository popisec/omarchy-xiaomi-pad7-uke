#!/bin/bash
# gif.sh DIR_FOTOGRAMAS SALIDA.gif FPS [ESCALA] [DESDE_S] [HASTA_S] — monta en el PC un GIF con los fotogramas de grabar-grim.py (f0000.jpg ...)
# ESCALA 1 = 1050x370 (5 px por pixel de arte); 0.6 por defecto (pixel-art con vecino mas cercano, sin suavizar)
set -euo pipefail
D="$1"; O="$2"; FPS="$3"; E="${4:-0.6}"; A="${5:-0}"; B="${6:-99999}"
ext=jpg; ls "$D"/f0000.png >/dev/null 2>&1 && ext=png
ffmpeg -loglevel error -y -framerate "$FPS" -i "$D/f%04d.$ext" -vf "trim=start=$A:end=$B,setpts=PTS-STARTPTS,scale=iw*$E:ih*$E:flags=neighbor,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=none" "$O"
ls -la "$O" | awk '{print $5, $9}'
