#!/bin/bash
# A/B (25-oct, ram-optim): serpbar quickactions/Floating.qml con los 5 modulos cargados al arrancar (actual) frente a carga bajo demanda
# (Loader.active solo para el modulo abierto, «pegajoso» una vez cargado; Timer.qml siempre cargado porque restaura su estado al arrancar).
# N arranques intercalados de cada variante; deja SIEMPRE el original (cmp).
set -u
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@192.168.42.129}; N=${N:-5}
cd $R
UKE_HOST=$H timeout 30 deploy/turno/uke-turno pedir --recurso pantalla ram-optim "A/B Floating bajo demanda (reinicios de la shell, ~12 min)" || { echo SIN-TURNO; exit 2; }
ssh -i $K -o BatchMode=yes $H "N=$N bash -s" <<'REMOTO'
set -u
F=/home/omarchy/.config/omarchy/plugins/usuario.serpbar/dist/quickshell/quickactions/Floating.qml
B=/root/serpbar-Floating.qml.antes-ab-$(date +%Y%m%d-%H%M); cp -a $F $B; echo "copia $B"
python3 - $F $B.sin <<'PY'
import sys
s=open(sys.argv[1]).read()
a="""                                source: modelData
                                asynchronous: false
"""
b="""                                source: modelData
                                asynchronous: false
                                // uke-tablet (ram-optim): bajo demanda; Timer siempre (restaura su estado al arrancar y lo publica en la barra)
                                property bool everActive: false
                                active: everActive || String(modelData).indexOf("Timer") >= 0 || (index === floatingWidget.activeIndex && floatingWidget.expandProgress > 0.01)
                                onActiveChanged: if (active) everActive = true
"""
assert s.count(a)==1, s.count(a)
open(sys.argv[2],"w").write(s.replace(a,b))
PY
diff $B $B.sin
grep -oE 'tabModules[^\n]{0,200}' $F | head -2
systemd-inhibit --what=idle:sleep --who=ram-optim --why="A/B Floating" sleep 1800 & INH=$!
p0=$(pgrep -xo quickshell)
E=$(tr '\0' '\n' < /proc/$p0/environ | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|HYPRLAND_INSTANCE_SIGNATURE|OMARCHY_PATH|PATH|DBUS_SESSION_BUS_ADDRESS)=' | tr '\n' ' ')
medir() { sleep 45; p=$(pgrep -xo quickshell); [ -n "$p" ] || { echo "SIN-QS"; return; }; awk '/^Pss:/{t=int($2/1024)} /^Pss_Anon:/{a=int($2/1024)} END{print t"/"a}' /proc/$p/smaps_rollup; }
for i in $(seq 1 $N); do
  for v in con sin; do
    if [ $v = con ]; then cp -a $B $F; else cp $B.sin $F; chown omarchy:omarchy $F; fi
    sudo -u omarchy env $E omarchy-restart-shell >/tmp/qs-restart.log 2>&1 || echo "  restart rc=$? $(tail -1 /tmp/qs-restart.log)"
    echo "$i $v $(medir)"
  done
done
journalctl --user -M omarchy@ --since -3min -o cat --no-pager 2>/dev/null | grep -iE "Floating.qml|TypeError|ReferenceError" | sort | uniq -c | head -5
cp -a $B $F; cmp $B $F && echo "ORIGINAL RESTAURADO (cmp OK)"
sudo -u omarchy env $E omarchy-restart-shell >/dev/null 2>&1; sleep 20; pgrep -xo quickshell >/dev/null && echo "shell viva"
kill $INH 2>/dev/null
REMOTO
UKE_HOST=$H timeout 30 deploy/turno/uke-turno soltar --recurso pantalla ram-optim | tail -1
