#!/bin/bash
# Forzar sync_state() proveedor a proveedor EN CALIENTE (25-oct, ram-optim, orden del dueño «sync_state en caliente»; él la desenchufa
# y está cerca para reiniciar). Corre EN LA TABLET con nohup (sobrevive a que se corte el SSH por USB). Cada paso: echo 1 > state_synced,
# 15 s, salud, 60 s de corriente media. Para si falla la salud o la batería baja de 3,7 V. NO se puede deshacer en caliente: un
# reinicio lo devuelve todo a como estaba (es solo runtime). Los reguladores RPMh NO entran (p. ej. ldob4 alimenta la PHY de UFS).
# Uso en la tablet: setsid nohup bash forzar-sync-state.sh > /root/sync-state-<fecha>.log 2>&1 &
set -u
P=/sys/bus/platform/devices; B=/sys/class/power_supply/qcom-battmgr-bat
ORDEN="ade0000.clock-controller 3d90000.clock-controller 1f40000.clock-controller 1700000.interconnect 1600000.interconnect
 1400000.interconnect 24100000.interconnect soc:interconnect@1 af00000.clock-controller 100000.clock-controller GENPD:cluster-pd"
log() { echo "$(date +%T) $*"; sync; }
media() {  # 60 s de corriente (mA, + = descarga) y CPU
  local s=0 n=0 t1 t2; t1=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  for i in $(seq 1 30); do s=$(( s + $(cat $B/current_now) )); n=$((n+1)); sleep 2; done
  t2=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  echo "I=$(( s / n / 1000 )) mA V=$(( $(cat $B/voltage_now) / 1000 )) mV estado=$(cat $B/status) CPU=$(( (t2-t1)/60 )) ticks/s"; }
salud() {
  local ok=1 m=""
  [ "$(cat /sys/class/drm/card1-DSI-1/enabled 2>/dev/null)" = enabled ] || { ok=0; m="$m DSI-desactivada"; }
  ip link show wlan0 | grep -q "state UP" || { ok=0; m="$m wlan0-caida"; }
  pgrep -x Hyprland >/dev/null || { ok=0; m="$m sin-Hyprland"; }
  pgrep -x quickshell >/dev/null || m="$m (quickshell-no)"
  local e; e=$(dmesg --since "-30s" 2>/dev/null | grep -ciE "error|fail|timeout|underrun|smmu|fault" ); [ "${e:-0}" -gt 0 ] && m="$m dmesg-errores=$e"
  [ "$(cat $B/voltage_now)" -gt 3700000 ] || { ok=0; m="$m bateria<3.7V"; }
  echo "salud=$ok$m"; [ $ok = 1 ]; }
log "INICIO $(uname -r) $(cat $B/status) cap=$(cat $B/capacity)"
systemd-inhibit --what=idle:sleep:handle-lid-switch --who=ram-optim --why="sync_state en caliente" sleep 3600 & INH=$!
dmesg -n 7 2>/dev/null
log "esperando a que la desenchufen (estado Discharging), hasta 15 min"
for i in $(seq 1 90); do [ "$(cat $B/status)" = Discharging ] && break; sleep 10; done
[ "$(cat $B/status)" = Discharging ] || { log "PARO: sigue enchufada ($(cat $B/status))"; kill $INH; exit 3; }
log "desenchufada; 60 s para que se asiente"; sleep 60
log "BASE1 $(media)"; log "BASE2 $(media)"
for d in $ORDEN; do
  if [ "${d#GENPD:}" != "$d" ]; then f=/sys/bus/genpd_provider/devices/${d#GENPD:}/state_synced; else f=$P/$d/state_synced; fi
  [ -w "$f" ] || { log "SALTO $d (sin $f)"; continue; }
  [ "$(cat $f)" = 1 ] && { log "YA $d"; continue; }
  # OJO: state_synced_store hace strcmp("1", buf): «echo 1» manda "1\n" y devuelve EINVAL sin hacer nada (25-oct, 1.er intento)
  log "PASO $d: printf 1 > state_synced"; printf 1 > "$f" || log "  ERROR de escritura (rc=$?)"; log "  state_synced=$(cat $f)"
  [ "$(cat $f)" = 1 ] || { log "PARO: state_synced no paso a 1 en $d"; break; }
  sleep 15
  dmesg | tail -5 | sed 's/^/  dmesg: /'; sync
  s=$(salud); log "  $s"
  log "  $(media)"
  case $s in salud=1*) ;; *) log "PARO: salud mala tras $d"; break ;; esac
done
log "FIN. Pendientes: $(dmesg | grep -c 'sync_state() pending') lineas pending (historicas). Reiniciar devuelve todo."
kill $INH 2>/dev/null
