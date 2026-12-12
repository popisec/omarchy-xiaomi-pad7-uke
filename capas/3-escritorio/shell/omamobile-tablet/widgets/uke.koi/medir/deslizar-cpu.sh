#!/bin/bash
# deslizar-cpu.sh ETIQUETA [N] — EN la tablet (root, turno pantalla, empezando en la pagina 2). N pares de deslizamientos lentos 2->1 y 1->2
# (hum.py drag 0,6 s); mide la CPU de Hyprland y de quickshell solo durante el gesto (de que empieza a que acaba + 0,3 s).
E=${1:-x}; N=${2:-3}; H=$(pgrep -x Hyprland); Q=$(pgrep -x quickshell | tail -1)
t(){ awk '{print $14+$15}' /proc/$1/stat; }
th=0; tq=0; tt=0
for i in $(seq $N); do for g in "drag:600,1200,2000,0.6,1.0" "drag:2600,1200,-2000,0.6,1.0"; do
  h0=$(t $H); q0=$(t $Q); s0=$(date +%s%N); python3 -B /tmp/hum.py $g >/dev/null 2>&1; sleep 0.3
  s1=$(date +%s%N); th=$((th + $(t $H) - h0)); tq=$((tq + $(t $Q) - q0)); tt=$((tt + (s1 - s0) / 1000000 - 1000)); sleep 1.2
done; done
echo "$E: durante el gesto ($tt ms, sin el segundo de espera de hum.py) Hyprland $((th * 1000 / tt))% quickshell $((tq * 1000 / tt))% de un nucleo"
