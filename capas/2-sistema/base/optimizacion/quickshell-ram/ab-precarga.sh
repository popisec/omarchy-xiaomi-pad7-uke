#!/bin/bash
# A/B (25-oct, ram-optim): serpbar Main.qml con y sin la precarga de guia+selector de fondos en Component.onCompleted.
# Intercala N arranques de cada variante (reinicio completo de la shell), mide Pss/Pss_Anon a los 45 s y deja SIEMPRE el original (cmp).
set -u
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@192.168.42.129}; N=${N:-5}
cd $R
UKE_HOST=$H timeout 30 deploy/turno/uke-turno pedir --recurso pantalla ram-optim "A/B precarga de serpbar (reinicios de la shell, ~12 min)" || { echo SIN-TURNO; exit 2; }
ssh -i $K -o BatchMode=yes $H "N=$N bash -s" <<'REMOTO'
set -u
F=/home/omarchy/.config/omarchy/plugins/usuario.serpbar/dist/quickshell/Main.qml
B=/root/serpbar-Main.qml.antes-ab-$(date +%Y%m%d-%H%M); cp -a $F $B; echo "copia $B"
python3 - $F $B.sin <<'PY'
import sys
s=open(sys.argv[1]).read()
a=s.index("        Qt.callLater(function() {\n            if (masterWindow.currentActive === \"hidden\") {\n                let t = masterWindow.getLayout(\"guide\");")
b=s.index("        });\n",a)+len("        });\n")
open(sys.argv[2],"w").write(s[:a]+"        // 25-oct (ram-optim): sin precarga de guia/selector; executeSwitch los crea al abrirlos (ensureWidgetItem)\n"+s[b:])
PY
diff $B $B.sin | head -12
systemd-inhibit --what=idle:sleep:handle-lid-switch --who=ram-optim --why="A/B precarga serpbar" sleep 1800 & INH=$!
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
cp -a $B $F; cmp $B $F && echo "ORIGINAL RESTAURADO (cmp OK)"
sudo -u omarchy env $E omarchy-restart-shell >/dev/null 2>&1; sleep 20; pgrep -xo quickshell >/dev/null && echo "shell viva"
kill $INH 2>/dev/null
REMOTO
UKE_HOST=$H timeout 30 deploy/turno/uke-turno soltar --recurso pantalla ram-optim | tail -1
