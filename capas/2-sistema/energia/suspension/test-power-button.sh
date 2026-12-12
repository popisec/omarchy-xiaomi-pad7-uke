#!/usr/bin/env bash
# test-power-button.sh — prueba en el PC (sin tocar la tablet) de la espera tras reanudar de uke-power-button (1-nov-2026).
# Simula con ordenes falsas (logger, notify-send, systemctl, nmcli, hyprctl, systemd-inhibit) y rutas temporales.
# Uso: bash test-power-button.sh   (tarda ~20 s: espera de verdad, con HOLD_MIN de 2 s)
set -u
HERE=$(cd "$(dirname "$0")" && pwd); PB=$HERE/root/usr/local/bin/uke-power-button
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin" "$T/run" "$T/usr"
ok=0; mal=0
ck() { local n=$1; shift; if "$@"; then echo "  OK   $n"; ok=$((ok+1)); else echo "  FALLA $n"; mal=$((mal+1)); fi; }
mk() { # ordenes falsas; el control va por ficheros en $T
	cat > "$T/bin/logger" <<'X'
#!/bin/sh
shift 2; echo "$*" >> "$T/log"
X
	cat > "$T/bin/notify-send" <<'X'
#!/bin/sh
echo "$*" >> "$T/avisos"
X
	cat > "$T/bin/systemctl" <<'X'
#!/bin/sh
case "$1" in
list-units) [ -e "$T/bt-activo" ] && echo "uke-bt-resume-123.service loaded active running x" ;;
is-active) [ -e "$T/nm" ] ;;
suspend) echo "suspend $(date +%s%N)" >> "$T/suspende"; exit 0 ;;
esac
X
	cat > "$T/bin/nmcli" <<'X'
#!/bin/sh
cat "$T/nmestado" 2>/dev/null || echo "100 (connected)"
X
	printf '#!/bin/sh\necho "[]"\n' > "$T/bin/hyprctl"
	printf '#!/bin/sh\nexit 0\n' > "$T/bin/systemd-inhibit"
	printf '#!/bin/sh\nexit 1\n' > "$T/usr/uke-suspension-critica"
	printf '#!/bin/sh\necho encender >> "$T/log"\n' > "$T/usr/uke-pantalla-encender"
	chmod +x "$T"/bin/* "$T"/usr/*
}
mk
export T
run() { # run <ms desde la ultima reanudacion> [HOLD_MIN]; deja log/suspende limpios
	rm -f "$T/log" "$T/avisos" "$T/suspende" "$T/run/uke-power-button.suspend"
	echo $(( $(date +%s%N) - $1 * 1000000 )) > "$T/lastresume"
	env PATH="$T/bin:$PATH" XDG_RUNTIME_DIR="$T/run" UKE_PB_LAST_RESUME="$T/lastresume" UKE_PB_BIN="$T/usr" \
		UKE_PB_HOLD_MIN="${2:-2}" UKE_PB_HOLD_MAX="${3:-6}" UKE_PB_POLL=0.1 bash "$PB"
}
no() { ! "$@"; }
sus() { [ -s "$T/suspende" ]; }
lg() { grep -q -- "$1" "$T/log" 2>/dev/null; }

echo "uke-power-button: espera tras reanudar"
bash -n "$PB"; ck "sintaxis" test $? = 0
rm -f "$T/nm" "$T/bt-activo" "$T/nmestado"
run 60000;  ck "reanudo hace 60 s: suspende al instante, sin espera" sus; ck "  sin aviso de espera" no lg "espero para suspender"
run 800;    ck "800 ms tras reanudar: ignorada (debounce de 1,5 s intacto)" no sus; ck "  registrada como ignorada" lg "ignorada: "
s=$(date +%s%N); run 1700; e=$(( ($(date +%s%N) - s) / 1000000 ))
ck "1,7 s tras reanudar con HOLD_MIN=2: espera y luego suspende" sus; ck "  espero ~0,3 s o mas (>= 250 ms)" test "$e" -ge 550
ck "  aviso de espera mostrado" test -s "$T/avisos"; ck "  registra inicio y fin de la espera" lg "espera terminada"
run 1700 0; ck "HOLD_MIN=0 desactiva la espera (suspende ya)" sus; ck "  sin espera registrada" no lg "espero para suspender"
touch "$T/bt-activo"; run 5000; ck "uke-bt-resume activo y pasado HOLD_MIN, con HOLD_MAX=6 s: espera y suspende igual al agotarse" sus
ck "  registra espera agotada" lg "espera agotada"
run 5000 2 20 & p=$!; sleep 1; rm -f "$T/bt-activo"; wait $p
ck "uke-bt-resume termina durante la espera: suspende sin agotar" sus; ck "  sin 'espera agotada'" no lg "espera agotada"
rm -f "$T/bt-activo"; touch "$T/nm"; echo "40 (connecting (prepare))" > "$T/nmestado"; run 5000 2 6
ck "wlan0 en transicion (NM 40): espera hasta el tope" lg "espera agotada"; ck "  y suspende" sus
echo "100 (connected)" > "$T/nmestado"; run 5000; ck "wlan0 conectada: no espera" sus
echo "30 (disconnected)" > "$T/nmestado"; run 5000; ck "wlan0 desconectada (30): no se espera de mas" sus
rm -f "$T/nm" "$T/nmestado"
# dos pulsaciones a la vez: solo una suspende
rm -f "$T/log" "$T/suspende"; echo $(( $(date +%s%N) - 1500 * 1000000 )) > "$T/lastresume"
E=(env PATH="$T/bin:$PATH" XDG_RUNTIME_DIR="$T/run" UKE_PB_LAST_RESUME="$T/lastresume" UKE_PB_BIN="$T/usr" UKE_PB_HOLD_MIN=4 UKE_PB_HOLD_MAX=8 UKE_PB_POLL=0.1)
rm -f "$T/run/uke-power-button.suspend"
"${E[@]}" bash "$PB" & a=$!; sleep 0.45; "${E[@]}" bash "$PB" & b=$!; wait $a $b
ck "dos pulsaciones durante la espera: una sola suspension" test "$(wc -l < "$T/suspende")" = 1
ck "  la segunda se registra como 'ya hay una suspension en espera'" lg "ya hay una suspension en espera"
# algo critico aparece durante la espera
printf '#!/bin/sh\n[ -e "$T/critico" ] && { echo "pacman en curso"; exit 0; }; exit 1\n' > "$T/usr/uke-suspension-critica"; chmod +x "$T/usr/uke-suspension-critica"
rm -f "$T/log" "$T/suspende" "$T/run/uke-power-button.suspend"; echo $(( $(date +%s%N) - 1600 * 1000000 )) > "$T/lastresume"
( sleep 0.6; touch "$T/critico" ) & "${E[@]}" bash "$PB"; wait
ck "algo critico aparece durante la espera: no suspende" no sus; ck "  lo registra" lg "NO suspende tras la espera"
echo "$ok OK, $mal fallos"; [ "$mal" = 0 ]
