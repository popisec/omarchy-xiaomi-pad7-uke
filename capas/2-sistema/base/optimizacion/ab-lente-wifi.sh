#!/bin/bash
# A/B en caliente (26-oct, ram-optim): coste de (a) uke-camaras-lente (mantiene la camara trasera alimentada) y (b) WiFi power_save.
# Corre EN LA TABLET (nohup). Ventanas de 90 s (15 s de asiento tras cada cambio), intercaladas x2. sistema_w = bateria neta + entrada USB
# (vale con cable, como uke-perfil medir). Restaura SIEMPRE el estado inicial. Inhibidor uke-critico-* para no suspender.
set -u
B=/sys/class/power_supply/qcom-battmgr-bat; U=/sys/class/power_supply/qcom-battmgr-usb
log() { echo "$(date +%T) $*"; sync; }
lente0=$(systemctl is-active uke-camaras-lente.service); ps0=$(iw dev wlan0 get power_save | awk '{print $3}')
systemd-inhibit --what=idle:sleep:handle-lid-switch:handle-power-key --who=uke-critico-ram-optim --why="A/B lente y wifi" sleep 1500 & INH=$!
restaurar() { [ "$lente0" = active ] && systemctl start uke-camaras-lente.service || systemctl stop uke-camaras-lente.service; iw dev wlan0 set power_save "$ps0"; }
trap 'restaurar; kill $INH 2>/dev/null' EXIT
ventana() {  # $1 etiqueta
  sleep 15; local s=0 n=0 u=0 t1 t2
  t1=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  for i in $(seq 1 45); do
    s=$(awk -v i=$(cat $B/current_now) -v v=$(cat $B/voltage_now) -v s=$s 'BEGIN{print s + (-i)*v/1e12}')
    u=$(awk -v i=$(cat $U/current_now 2>/dev/null || echo 0) -v v=$(cat $U/voltage_now 2>/dev/null || echo 0) -v s=$u 'BEGIN{print s + i*v/1e12}')
    n=$((n+1)); sleep 2; done
  t2=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  log "$1 sistema=$(awk -v s=$s -v u=$u -v n=$n 'BEGIN{printf "%.3f", (s+u)/n}') W (bat $(awk -v s=$s -v n=$n 'BEGIN{printf "%.3f", s/n}') + usb $(awk -v u=$u -v n=$n 'BEGIN{printf "%.3f", u/n}')) CPU=$(( (t2-t1)/90 )) ticks/s"
}
log "INICIO lente=$lente0 wifi_ps=$ps0 perfil=$(cat /var/lib/uke-bateria/perfil) brillo=$(cat /sys/class/backlight/*/brightness | head -1) estado=$(cat $B/status)"
for r in 1 2; do
  systemctl start uke-camaras-lente.service; iw dev wlan0 set power_save off; ventana "base(lente on, ps off)"
  systemctl stop uke-camaras-lente.service;  iw dev wlan0 set power_save off; ventana "lente OFF        "
  systemctl start uke-camaras-lente.service; iw dev wlan0 set power_save on;  ventana "wifi ps ON       "
  systemctl stop uke-camaras-lente.service;  iw dev wlan0 set power_save on;  ventana "lente OFF + ps ON"
done
restaurar
log "FIN restaurado: lente=$(systemctl is-active uke-camaras-lente.service) wifi_ps=$(iw dev wlan0 get power_save | awk '{print $3}')"
