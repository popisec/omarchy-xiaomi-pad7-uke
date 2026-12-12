#!/bin/bash
# Latencia de la PRIMERA apertura de la guia de serpbar con y sin precarga (25-oct, ram-optim). 3 repeticiones por variante.
# Medida: desde la orden IPC hasta que quickshell lleva 300 ms sin gastar CPU (aproximacion de «abierta y pintada»). Restaura el original.
set -u
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@192.168.42.129}
cd $R
UKE_HOST=$H timeout 30 deploy/turno/uke-turno pedir --recurso pantalla ram-optim "latencia de apertura de la guia (~8 min)" || { echo SIN-TURNO; exit 2; }
ssh -i $K -o BatchMode=yes $H 'bash -s' <<'REMOTO'
set -u
F=/home/omarchy/.config/omarchy/plugins/usuario.serpbar/dist/quickshell/Main.qml
B=$(ls -t /root/serpbar-Main.qml.antes-ab-* | grep -v '\.sin$' | head -1); cmp $B $F || { echo "Main.qml distinto de la copia: paro"; exit 3; }
systemd-inhibit --what=idle:sleep --who=ram-optim --why="latencia guia" sleep 900 & INH=$!
p0=$(pgrep -xo quickshell)
E=$(tr '\0' '\n' < /proc/$p0/environ | grep -E '^(XDG_RUNTIME_DIR|WAYLAND_DISPLAY|HYPRLAND_INSTANCE_SIGNATURE|OMARCHY_PATH|PATH|DBUS_SESSION_BUS_ADDRESS)=' | tr '\n' ' ')
for i in 1 2 3; do for v in con sin; do
  if [ $v = con ]; then cp -a $B $F; else cp $B.sin $F; chown omarchy:omarchy $F; fi
  sudo -u omarchy env $E omarchy-restart-shell >/dev/null 2>&1; sleep 40
  p=$(pgrep -xo quickshell)
  r=$(python3 - $p "$E" <<'PY'
import os,subprocess,sys,time
pid=sys.argv[1]; env=dict(x.split("=",1) for x in sys.argv[2].split())
def ticks():
    f=open(f"/proc/{pid}/stat").read().rsplit(")",1)[1].split(); return int(f[11])+int(f[12])
time.sleep(1.0); base=ticks()
t0=time.monotonic()
subprocess.Popen(["sudo","-u","omarchy","env",*[f"{k}={v}" for k,v in env.items()],"qs","-p","/usr/share/omarchy/shell","ipc","call","serp.main","handleCommand","open","guide",""],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
last=ticks(); tlast=time.monotonic()
while time.monotonic()-t0<10:
    time.sleep(0.02); x=ticks()
    if x!=last: last=x; tlast=time.monotonic()
    elif time.monotonic()-tlast>0.3 and last>base: break
print("%.0f ms (CPU %d ms)"%((tlast-t0)*1000,(last-base)*10))
PY
)
  echo "$i $v apertura: $r"
  sudo -u omarchy env $E qs -p /usr/share/omarchy/shell ipc call serp.main handleCommand close "" "" >/dev/null 2>&1
done; done
cp -a $B $F; cmp $B $F && echo "ORIGINAL RESTAURADO (cmp OK)"
sudo -u omarchy env $E omarchy-restart-shell >/dev/null 2>&1; sleep 15; pgrep -xo quickshell >/dev/null && echo "shell viva"
kill $INH 2>/dev/null
REMOTO
UKE_HOST=$H timeout 30 deploy/turno/uke-turno soltar --recurso pantalla ram-optim | tail -1
