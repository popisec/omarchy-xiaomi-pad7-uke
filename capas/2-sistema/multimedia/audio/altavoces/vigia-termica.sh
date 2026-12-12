#!/bin/bash
# vigia-termica.sh [SEG] — se ejecuta EN la tablet como root durante la prueba de altavoces (23-oct-2026). Cada 2 s registra
# temperatura y tension de la bateria (qcom-battmgr-bat; los FS19xx no dan temperatura por I2C y no hay FSADSP) y los amps.
# Si la bateria pasa de 40,0 °C o sube 4 °C sobre el inicio: corta la reproduccion (pkill pw-play/aplay) y baja al escalon 0
# (uke-nivel.sh 0). Sale solo a los SEG s (defecto 1800). Log: /root/uke-altavoces/vigia-<fecha>.log
B=/sys/class/power_supply/qcom-battmgr-bat; P=/sys/module/uke_fs19xx/parameters
NIVEL=${NIVEL:-/usr/local/sbin/uke-nivel.sh}; MAX=${MAX:-400}; DMAX=${DMAX:-40}
mkdir -p /root/uke-altavoces; L=/root/uke-altavoces/vigia-$(date +%Y%m%d-%H%M%S).log
T0=$(cat $B/temp); END=$(( $(date +%s) + ${1:-1800} ))
echo "inicio T0=$T0 (decimas de C) limite $MAX o +$DMAX" | tee -a "$L"
while [ "$(date +%s)" -lt "$END" ]; do
	T=$(cat $B/temp); V=$(cat $B/voltage_now)
	ST=$(cat /proc/asound/card0/pcm0p/sub0/status 2>/dev/null | head -1)
	echo "$(date +%T) T=$T V=$V vol=$(cat $P/uke_fs_vol) max=$(cat $P/uke_fs_volmax) pcm=${ST:-?}" >> "$L"
	if [ "$T" -ge "$MAX" ] || [ "$T" -ge $((T0 + DMAX)) ]; then
		echo "$(date +%T) DISPARO T=$T: corto la reproduccion y bajo al escalon 0" | tee -a "$L"
		pkill -x pw-play; pkill -x pw-cat; pkill -x aplay
		[ -x "$NIVEL" ] && "$NIVEL" 0 >> "$L" 2>&1
		exit 2
	fi
	sleep 2
done
echo "fin sin disparo" >> "$L"
