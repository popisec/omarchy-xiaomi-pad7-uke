#!/bin/bash
# soltar-votos.sh estado|icc|niveles — SE EJECUTA EN LA TABLET (como root). 26-oct-2026, sesión suspensión profunda.
# Suelta en caliente los dos votos que impiden que el SoC llegue a ddr/cxsd/aosd en s2idle (informe
# docs/informes/bateria-energia/SUSPENSION-PROFUNDA-20261026.md):
#   icc     : insmod uke_icc_sync.ko → icc_sync_state() llega a 14/14 y los nodos dejan el INT_MAX inicial (DDR y BCM).
#   niveles : printf 1 > state_synced de rpmh-regulator-{cx,mx,mmcx,mxc}lvl → los proxy dejan de votar TURBO (0x180) en activo+sleep.
#   estado  : solo lectura (nodos INT_MAX, state_synced de los niveles, qcom_stats).
# Un paso por llamada (un cambio por ciclo). Ninguno se deshace en caliente: un reinicio lo devuelve todo.
# Requiere turno de sistema (deploy/turno/uke-turno pedir --recurso sistema …) y OK del dueño.
set -u
P=/sys/bus/platform/devices; B=/sys/class/power_supply/qcom-battmgr-bat; RSC=17a00000.rsc:drv@2:rpmh-regulator
KO=${KO:-/root/uke_icc_sync.ko}
log() { echo "$(date +%T) $*"; sync; }
salud() {
  local ok=1 m=""
  [ "$(cat /sys/class/drm/card1-DSI-1/enabled 2>/dev/null)" = enabled ] || { ok=0; m="$m DSI-desactivada"; }
  ip link show wlan0 | grep -q "state UP" || { ok=0; m="$m wlan0-caida"; }
  pgrep -x Hyprland >/dev/null || { ok=0; m="$m sin-Hyprland"; }
  local e; e=$(dmesg --since "-30s" 2>/dev/null | grep -ciE "error|fail|timeout|underrun|smmu|fault"); [ "${e:-0}" -gt 0 ] && m="$m dmesg-errores=$e"
  echo "salud=$ok$m"; [ $ok = 1 ]; }
estado() {
  echo "nodos icc con INT_MAX: $(awk '$2>=2147483647' /sys/kernel/debug/interconnect/interconnect_summary | wc -l)"
  for r in cxlvl mxlvl mmcxlvl mxclvl; do echo "$r state_synced=$(cat $P/$RSC-$r/state_synced)"; done
  for s in apss aosd cxsd ddr; do echo "$s $(tr '\n' ' ' < /sys/kernel/debug/qcom_stats/$s)"; done
  echo "bat $(cat $B/status) $(cat $B/capacity)% $(( $(cat $B/voltage_now)/1000 )) mV"; }
case "${1:-}" in
estado) estado;;
icc)
  # v8d (-ouke9, 27-oct): el kernel trae icc_core.uke_sync_nodrv (parche 0001); escribirle Y hace lo mismo que el modulo
  PRM=/sys/module/icc_core/parameters/uke_sync_nodrv
  if [ -e "$PRM" ]; then
    [ "$(cat $PRM)" = Y ] && { echo "ya hecho (uke_sync_nodrv=Y)"; estado; exit 0; }
    dmesg -n 7; log "ANTES"; estado; salud
    log "printf Y > $PRM"; printf Y > "$PRM" || { log "escritura fallo"; exit 1; }
    sleep 10; dmesg | tail -5 | sed 's/^/  dmesg: /'; log "DESPUES"; estado; salud; exit $?
  fi
  [ -f "$KO" ] || { echo "falta $KO"; exit 1; }
  lsmod | grep -q '^uke_icc_sync' && { echo "ya cargado"; estado; exit 0; }
  dmesg -n 7; log "ANTES"; estado; salud
  log "insmod $KO"; insmod "$KO" || { log "insmod fallo"; exit 1; }
  sleep 10; dmesg | tail -5 | sed 's/^/  dmesg: /'; log "DESPUES"; estado; salud;;
niveles)
  dmesg -n 7; log "ANTES"; estado; salud
  for r in cxlvl mxlvl mmcxlvl mxclvl; do
    f=$P/$RSC-$r/state_synced; [ "$(cat $f)" = 1 ] && { log "YA $r"; continue; }
    # state_synced_store hace strcmp("1", buf): con «echo 1» da EINVAL (25-oct)
    log "PASO $r: printf 1"; printf 1 > "$f"; log "  state_synced=$(cat $f)"
    sleep 15; dmesg | tail -3 | sed 's/^/  dmesg: /'
    s=$(salud); log "  $s"; case $s in salud=1*) ;; *) log "PARO: salud mala tras $r"; exit 2;; esac
  done; log "DESPUES"; estado;;
*) echo "uso: $0 estado|icc|niveles"; exit 2;;
esac
