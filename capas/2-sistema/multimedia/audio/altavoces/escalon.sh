#!/bin/bash
# escalon.sh N [WAV] — EN la tablet, como root: pone el escalon N de uke-nivel.sh y reproduce WAV (defecto ruido rosa -18 dBFS 8 s)
# por «uke-speakers» (la cadena con paso alto y limitador) con vigia-termica.sh en paralelo. Al terminar deja el escalon N puesto.
set -u
N=${1:?uso: $0 0|1|2|3 [wav]}; W=${2:-/root/uke-altavoces/rosa-m18-8s.wav}; D=/root/uke-altavoces; U=omarchy; ID=$(id -u $U)
case "$N" in 0|1|2|3) ;; *) echo "solo 0..3 (el 4 no esta autorizado)"; exit 1;; esac
B=/sys/class/power_supply/qcom-battmgr-bat
echo "antes: T=$(cat $B/temp) V=$(cat $B/voltage_now)"
setsid nohup "$D/vigia-termica.sh" 120 >/dev/null 2>&1 & VP=$!
/usr/local/sbin/uke-nivel.sh "$N" || { kill $VP; exit 1; }
XDG_RUNTIME_DIR=/run/user/$ID runuser -u $U -- pw-play --target uke-speakers "$W" 2>&1 | grep -v mod.rt
sleep 1; kill $VP 2>/dev/null
echo "despues: T=$(cat $B/temp) V=$(cat $B/voltage_now)"; /usr/local/sbin/uke-nivel.sh --estado
grep -h DISPARO $D/vigia-*.log 2>/dev/null | tail -1
