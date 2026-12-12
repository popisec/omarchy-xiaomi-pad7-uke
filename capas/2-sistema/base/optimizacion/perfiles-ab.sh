#!/bin/bash
# A/B de perfiles de CPU con la tablet desenchufada y quieta (26-oct, ram-optim; el dueño: «la dejo desenchufada y sin tocar 15 min»).
# Corre EN LA TABLET con nohup. Ventanas de 150 s (se descartan los 30 primeros tras cada cambio): ahorro, equilibrado, rendimiento, x2.
# Brillo fijo (el actual). Inhibidor «uke-critico-*» para que ni hypridle ni el boton la suspendan. Al final vuelve al perfil original.
set -u
B=/sys/class/power_supply/qcom-battmgr-bat
log() { echo "$(date +%T) $*"; sync; }
orig=$(uke-perfil get 2>/dev/null); case "$orig" in power-saver) orig=ahorro;; balanced) orig=equilibrado;; performance) orig=rendimiento;; esac; br=$(cat /sys/class/backlight/*/brightness | head -1)
systemd-inhibit --what=idle:sleep:handle-lid-switch:handle-power-key --who=uke-critico-ram-optim --why="A/B perfiles (consumo)" sleep 1800 & INH=$!
log "INICIO perfil=$orig brillo=$br estado=$(cat $B/status) sync_state forzado activo desde 25-oct 23:56"
for i in $(seq 1 90); do [ "$(cat $B/status)" = Discharging ] && break; sleep 10; done
[ "$(cat $B/status)" = Discharging ] || { log "PARO: sigue enchufada"; kill $INH; exit 3; }
log "desenchufada; 60 s de asiento"; sleep 60
ventana() {
  uke-perfil root-set "$1" >/dev/null 2>&1; sleep 30
  echo "$br" > "$(ls -d /sys/class/backlight/* | head -1)/brightness"     # algunos perfiles tocan el brillo: se fija el mismo
  local s=0 n=0 t1 t2; t1=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  for i in $(seq 1 60); do s=$(( s + $(cat $B/current_now) )); n=$((n+1)); sleep 2; done
  t2=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  log "$1 I=$(( -s / n / 1000 )) mA V=$(( $(cat $B/voltage_now)/1000 )) mV W=$(awk -v i=$(( -s / n )) -v v=$(cat $B/voltage_now) 'BEGIN{printf "%.2f", i*v/1e12}') CPU=$(( (t2-t1)/120 )) ticks/s gov=$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor) eas=$(cat /proc/sys/kernel/sched_energy_aware 2>/dev/null)"
}
for r in 1 2; do for p in ahorro equilibrado rendimiento; do ventana $p; done; done
uke-perfil root-set "${orig:-ahorro}" >/dev/null 2>&1; echo "$br" > "$(ls -d /sys/class/backlight/* | head -1)/brightness"
log "FIN perfil restaurado=$(uke-perfil get) brillo=$(cat /sys/class/backlight/*/brightness | head -1)"
kill $INH 2>/dev/null
