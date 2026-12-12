#!/bin/bash
# Aislar que componente reserva la RAM de arranque de quickshell (25-oct, ram-optim, orden del dueno «hazlo tu»).
# Cada paso: restaura los originales, aplica UN cambio de configuracion (sin tocar codigo), reinicia la shell, espera, mide Pss/Pss_Anon
# 3 veces y restaura. Al final deja todo como estaba (cmp) y reinicia. Uso (en el PC): aislar.sh [pasos...]   (por defecto todos)
set -u
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@192.168.42.129}
PASOS=${*:-"base bar-omarchy no-background no-blur wp-vacio widgets-vacios overlays terceros final"}
cd $R
UKE_HOST=$H timeout 30 deploy/turno/uke-turno pedir --recurso pantalla ram-optim "aislar RAM de quickshell (reinicios de la shell, ~30 min)" || { echo SIN-TURNO; exit 2; }
ssh -i $K -o BatchMode=yes $H "PASOS='$PASOS' bash -s" <<'REMOTO'
set -u
C=/home/omarchy/.config/omarchy; SJ=$C/shell.json; ST=$C/serpbar/settings.json; WL=/home/omarchy/.local/state/omarchy/serpbar/widgets/DSI-1/layout.json
B=/root/qs-ram-aislar-$(date +%Y%m%d-%H%M); mkdir -p $B; cp -a $SJ $B/shell.json; cp -a $ST $B/settings.json; [ -f $WL ] && cp -a $WL $B/layout.json
echo "copias en $B"
systemd-inhibit --what=idle:sleep:handle-lid-switch --who=ram-optim --why="aislar RAM quickshell" sleep 2400 & INH=$!
p0=$(pgrep -xo quickshell)
E=$(tr '\0' '\n' < /proc/$p0/environ | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|HYPRLAND_INSTANCE_SIGNATURE|OMARCHY_PATH|PATH|DBUS_SESSION_BUS_ADDRESS)=' | tr '\n' ' ')
restaurar() { cp -a $B/shell.json $SJ; cp -a $B/settings.json $ST; [ -f $B/layout.json ] && cp -a $B/layout.json $WL; chown omarchy:omarchy $SJ $ST; [ -f $WL ] && chown omarchy:omarchy $WL; }
jset() { python3 - "$@" <<'PY'
import json,sys
f,expr=sys.argv[1],sys.argv[2]; d=json.load(open(f)); exec(expr); json.dump(d,open(f,"w"),indent=2)
PY
}
reiniciar() { sudo -u omarchy env $E omarchy-restart-shell >/tmp/qs-restart.log 2>&1; rc=$?; [ $rc = 0 ] || { echo "  restart rc=$rc: $(tail -2 /tmp/qs-restart.log)"; }; }
medir() { sleep 45; local s=""; for i in 1 2 3; do p=$(pgrep -xo quickshell); [ -n "$p" ] || { echo "  SIN quickshell"; return; }
  a=$(awk '/^Pss_Anon:/{print int($2/1024)}' /proc/$p/smaps_rollup); t=$(awk '/^Pss:/{print int($2/1024)}' /proc/$p/smaps_rollup); s="$s $t/$a"; sleep 5; done
  echo "  pid $(pgrep -xo quickshell) Pss/Pss_Anon MiB:$s"; }
for paso in $PASOS; do
  restaurar
  case $paso in
    base|final) ;;
    bar-omarchy)     jset $SJ 'd["bar"]["id"]="omarchy.bar"' ;;
    no-background)   jset $SJ 'd.setdefault("disabledPlugins",[]); d["disabledPlugins"]+=["omarchy.background"]' ;;
    no-blur)         jset $ST 't=d.setdefault("theme",{}); t["blurBackground"]=False; t["elementOpacity"]=100' ;;
    wp-vacio)        mkdir -p /tmp/emptywp; chmod 755 /tmp/emptywp; jset $ST 'd["wallpaperDir"]="/tmp/emptywp"' ;;
    widgets-vacios)  [ -f $WL ] && { echo '[]' > $WL; chown omarchy:omarchy $WL; } ;;
    overlays)        jset $SJ 'd.setdefault("disabledPlugins",[]); d["disabledPlugins"]+=["omarchy.image-picker","omarchy.emojis","omarchy.clipboard","omarchy.reminders"]' ;;
    terceros)        jset $SJ 'd.setdefault("disabledPlugins",[]); d["disabledPlugins"]+=["omarchy.tablet","uke.launcher","usuario.bitwarden"]' ;;
    *) echo "paso desconocido $paso"; continue ;;
  esac
  echo "== $(date +%T) $paso"; reiniciar; medir
done
restaurar
cmp $B/shell.json $SJ && cmp $B/settings.json $ST && { [ ! -f $B/layout.json ] || cmp $B/layout.json $WL; } && echo "RESTAURADO (cmp OK)"
kill $INH 2>/dev/null
REMOTO
UKE_HOST=$H timeout 30 deploy/turno/uke-turno soltar --recurso pantalla ram-optim | tail -1
