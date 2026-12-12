#!/bin/bash
# deslizar-medir.sh ETIQUETA — EN la tablet (root; shell lanzada con QSG_RENDER_TIMING=1 via relanzar-shell.sh; turno pantalla).
# Desliza 2->1 y 1->2 (lento 0,6 s y rapido 0,18 s con suelta en movimiento) empezando en la pagina 2, y resume por ventana los
# tiempos de Qt de cada gesto: fotogramas, intervalo entre fotogramas (polishAndSync), cuantos > 12 / > 25 ms, maximo, y el
# peor polish+sync del hilo principal. Necesita /tmp/mt-inject.py y /tmp/hum.py (hum-gestos.py).
E=${1:-x}; H=/home/omarchy/.config/omamobile/home.json
gesto() { # $1 nombre, $2 gesto hum
  local t0; t0=$(date '+%Y-%m-%d %H:%M:%S.%N' | cut -c1-23); local m0; m0=$(stat -c %Y $H)
  python3 -B /tmp/hum.py "$2" >/dev/null 2>&1; sleep 1.6
  journalctl -t omarchy-shell --since "$t0" -o cat --no-pager | python3 -c '
import sys, re, collections
ev = collections.defaultdict(list); pr = collections.defaultdict(list)
for l in sys.stdin:
    m = re.search(r"\[window (0x[0-9a-f]+)\]\[gui thread\] polishAndSync: start, elapsed since last call: (\d+) ms", l)
    if m: ev[m.group(1)].append(int(m.group(2)))
    m = re.search(r"\[window (0x[0-9a-f]+)\]\[gui thread\] Frame prepared, polish=(\d+) ms, lock=(\d+) ms, blockedForSync=(\d+) ms, animations=(\d+)", l)
    if m: pr[m.group(1)].append(int(m.group(2)) + int(m.group(4)))
for w, v in sorted(ev.items(), key=lambda x: -len(x[1])):
    if len(v) < 8: continue
    v2 = v[1:]   # el primero mide el reposo previo
    print("   %s n=%3d  medio=%5.1f ms  >12ms=%2d  >25ms=%2d  max=%3d ms  peor polish+sync=%2d ms" % (w[-6:], len(v), sum(v2)/max(1,len(v2)), sum(1 for x in v2 if x > 12), sum(1 for x in v2 if x > 25), max(v2) if v2 else 0, max(pr[w]) if pr[w] else -1))
' | sed "s/^/$E $1 /"
  [ "$(stat -c %Y $H)" != "$m0" ] && echo "$E $1   (home.json reescrito durante el gesto)"
}
gesto "2->1 lento"  "drag:600,1200,2000,0.6,1.0"
gesto "1->2 lento"  "drag:2600,1200,-2000,0.6,1.0"
gesto "2->1 rapido" "drag:700,1200,1400,0.18,0.75"
gesto "1->2 rapido" "drag:2500,1200,-1400,0.18,0.75"
