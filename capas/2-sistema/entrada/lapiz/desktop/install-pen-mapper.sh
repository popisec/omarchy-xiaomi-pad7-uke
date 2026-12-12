#!/bin/sh
# install-pen-mapper.sh — lapiz como dedo fuera de las apps de dibujo + botones configurables (27-oct-2026). Desde el PC:
#   deploy/lapiz/desktop/install-pen-mapper.sh [--dry-run]   pruebas offline, copia con backup en /root/pen-mapper-bak-<fecha>,
#                                                            reinicia uke-touch (el tactil se corta ~2 s) y arranca el ayudante
#   deploy/lapiz/desktop/install-pen-mapper.sh --uninstall <dir-de-backup>   restaura uke_pen.py (y el tactil) y quita el ayudante
# Tambien instala el tactil: thp_algo.py (prefiltro de reposo con min(base), 27-oct) y uke-touchd[-pen].py (base en el log de 30 s).
# Sin el ayudante (o con `systemctl --user stop uke-pen-mapper`) el lapiz vuelve en 15 s a lo de siempre: todo tableta.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}
HOST=${UKE_HOST:-root@uke}
SSH="ssh -i $KEY -o BatchMode=yes $HOST"
SCP="scp -q -i $KEY -o BatchMode=yes"
DRY=0; UNINSTALL=
while [ $# -gt 0 ]; do case "$1" in --dry-run) DRY=1;; --uninstall) UNINSTALL=${2:?falta el directorio de backup}; shift;; *) echo "opcion desconocida $1"; exit 2;; esac; shift; done
run() { if [ $DRY = 1 ]; then echo "[dry-run] $*"; else "$@"; fi; }
AS_OMARCHY='setpriv --reuid=omarchy --regid=omarchy --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/$(id -u omarchy) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u omarchy)/bus'
if [ -n "$UNINSTALL" ]; then
  run $SSH "$AS_OMARCHY systemctl --user disable --now uke-pen-mapper.service; rm -f /home/omarchy/.config/systemd/user/uke-pen-mapper.service /usr/local/bin/uke-pen-mapper; \
    cp -a $UNINSTALL/lapiz/uke_pen.py /usr/local/share/uke/lapiz/uke_pen.py && { [ ! -d $UNINSTALL/tactil ] || cp -a $UNINSTALL/tactil/thp_algo.py $UNINSTALL/tactil/uke-touchd.py $UNINSTALL/tactil/uke-touchd-pen.py /usr/local/share/uke/tactil/; } && rm -f /usr/local/share/uke/lapiz/uke_pen_route.py && systemctl restart uke-touch && echo restaurado"
  exit 0
fi
echo "== pruebas offline"
(cd "$HERE/.." && PYTHONPATH=. python3 -m unittest test_route test_uke_pen test_fallos test_lapiz test_touchd_pen_smoke)
(cd "$HERE/../../tactil" && python3 -m unittest test_reposo test_palma)
python3 -m py_compile "$HERE/uke-pen-mapper"
# 27-oct: tambien el prefiltro de reposo arreglado (thp_algo.py) y el demonio con la base en el log: se reconstruye como install-lapiz.sh
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
cp "$HERE/../../tactil/uke-touchd.py" "$TMP/uke-touchd-pen.py"
patch -p0 -s "$TMP/uke-touchd-pen.py" < "$HERE/../uke-touchd-pen.patch"
patch -p0 -s "$TMP/uke-touchd-pen.py" < "$HERE/uke-touchd-palm.patch"
python3 -m py_compile "$TMP/uke-touchd-pen.py"
echo "== sha256 de lo que se instala"
(cd "$HERE/.." && sha256sum uke_pen.py uke_pen_route.py desktop/uke-pen-mapper desktop/uke-pen.conf desktop/systemd/uke-pen-mapper.service ../tactil/thp_algo.py ../tactil/uke-touchd.py "$TMP/uke-touchd-pen.py")
D=/root/pen-mapper-bak-$(date +%Y%m%d-%H%M%S)
run $SSH "mkdir -p $D && cp -a /usr/local/share/uke/lapiz /usr/local/share/uke/tactil $D/ && cp -a /home/omarchy/.config/uke-pen.conf /usr/local/bin/uke-pen-mapper /home/omarchy/.config/systemd/user/uke-pen-mapper.service $D/ 2>/dev/null; echo backup en $D"
run $SCP "$HERE/../uke_pen.py" "$HERE/../uke_pen_route.py" "$HERE/uke-pen.conf" $HOST:/usr/local/share/uke/lapiz/
run $SCP "$HERE/uke-pen-mapper" $HOST:/usr/local/bin/uke-pen-mapper
run $SCP "$HERE/../../tactil/thp_algo.py" "$HERE/../../tactil/uke-touchd.py" "$TMP/uke-touchd-pen.py" $HOST:/usr/local/share/uke/tactil/
run $SCP "$HERE/systemd/uke-pen-mapper.service" $HOST:/tmp/uke-pen-mapper.service
# ficheros del HOME de omarchy: los crea omarchy (regla: nada de root en ~omarchy); la configuracion del usuario no se pisa
run $SSH "chmod 755 /usr/local/bin/uke-pen-mapper; chmod 644 /usr/local/share/uke/lapiz/*.py /usr/local/share/uke/lapiz/uke-pen.conf /tmp/uke-pen-mapper.service; \
  $AS_OMARCHY sh -c 'install -m644 /tmp/uke-pen-mapper.service ~/.config/systemd/user/uke-pen-mapper.service; [ -e ~/.config/uke-pen.conf ] || install -m644 /usr/local/share/uke/lapiz/uke-pen.conf ~/.config/uke-pen.conf'; rm -f /tmp/uke-pen-mapper.service; \
  systemctl restart uke-touch && sleep 3 && journalctl -u uke-touch --since -10s --no-pager | tail -5; \
  $AS_OMARCHY sh -c 'systemctl --user daemon-reload && systemctl --user enable --now uke-pen-mapper.service && sleep 2 && journalctl --user -u uke-pen-mapper --since -10s --no-pager | tail -5'; \
  find /home/omarchy -user root | head"
