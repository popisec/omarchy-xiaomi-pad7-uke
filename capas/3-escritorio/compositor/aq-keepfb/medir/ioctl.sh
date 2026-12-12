#!/bin/bash
# Copiar a /root/tirones2/ en la tablet junto a env.sh y deslizar-cpu.sh (capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/medir/); turno pantalla.
# ioctl.sh ETIQUETA — perf trace de los ioctl de Hyprland durante 1 par de gestos (empieza en la página 1); resumen por cmd
cd /root/tirones2; . ./env.sh; E=$1
python3 -B /tmp/hum.py drag:2600,1200,-2000,0.6,1.0 >/dev/null 2>&1; sleep 1
timeout 25 perf trace -p $HP -e ioctl -o trace-$E.txt -- sh -c "python3 -B /tmp/hum.py drag:600,1200,2000,0.6,1.0; sleep 0.5; python3 -B /tmp/hum.py drag:2600,1200,-2000,0.6,1.0" >/dev/null 2>&1
python3 -B /tmp/hum.py drag:600,1200,2000,0.6,1.0 >/dev/null 2>&1
python3 - $E <<'PY'
import re,sys,collections
d=collections.defaultdict(list)
for l in open("trace-%s.txt"%sys.argv[1]):
    m=re.search(r"\(\s*([\d.]+) ms\).*ioctl\(fd: (\d+)[^,]*, cmd: ([^,)]+)",l)
    if m: d[m.group(3)].append(float(m.group(1)))
names={"3224921276":"MODE_ATOMIC(card1)"}
for k,v in sorted(d.items(), key=lambda x:-sum(x[1]))[:3]:
    v.sort(); print(sys.argv[1], names.get(k,k), "n=%d total=%.0f ms media=%.2f p50=%.2f p95=%.2f max=%.2f"%(len(v),sum(v),sum(v)/len(v),v[len(v)//2],v[int(len(v)*.95)],v[-1]))
PY
