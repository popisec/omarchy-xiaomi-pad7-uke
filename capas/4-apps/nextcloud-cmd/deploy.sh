#!/usr/bin/env bash
# deploy.sh — sync de Nextcloud sin ventana con nextcloudcmd en la uke (25-oct-2026).
# El dueño no quiere la ventana del cliente gráfico, solo sync + ficheros en su gestor de archivos.
# apply : instala script+unidades, copia el journal, quita el cliente gráfico del autoarranque (sin desinstalarlo),
#         lo cierra y activa el timer. revert: lo contrario. status: estado y último registro.
# Pedir turno antes: deploy/turno/uke-turno pedir --recurso sistema <sesion> "<qué>"
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
H=${UKE_HOST:-root@uke}
K=(-i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=8)
S() { timeout 300 ssh "${K[@]}" "$H" "$@"; }
OM='setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001'
U=/home/omarchy/.config/systemd/user
A=/home/omarchy/.config/autostart
N=/home/omarchy/Nextcloud
D=/home/omarchy/.local/share/dbus-1/services
TS=$(date +%Y%m%d-%H%M%S)

case "${1:-}" in
apply)
	scp "${K[@]}" "$HERE/uke-nextcloud-sync" "$H:/usr/local/bin/uke-nextcloud-sync" || exit 1
	scp "${K[@]}" "$HERE/uke-nextcloud-sync.service" "$HERE/uke-nextcloud-sync.timer" "$H:$U/" || exit 1
	S "chmod 755 /usr/local/bin/uke-nextcloud-sync; chown omarchy:omarchy $U/uke-nextcloud-sync.*"
	# sin esto D-Bus relanza el cliente gráfico al cerrarlo (alguien pide com.nextcloudgmbh.Nextcloud)
	S "$OM mkdir -p $D" && scp "${K[@]}" "$HERE/com.nextcloudgmbh.Nextcloud.service" "$H:$D/" || exit 1
	S "chown omarchy:omarchy $D/com.nextcloudgmbh.Nextcloud.service; $OM systemctl --user reload dbus.service"
	# cliente gráfico: fuera del autoarranque (unidad + .desktop) y cerrado; el paquete se queda
	S "$OM systemctl --user disable --now nextcloud-desktop.service; [ -f $A/Nextcloud.desktop ] && mv $A/Nextcloud.desktop $A/.Nextcloud.desktop.off-nextcloudcmd; pkill -TERM -u omarchy -x nextcloud; sleep 5; pgrep -a -u omarchy -x nextcloud || echo 'cliente grafico cerrado'"
	# copia del journal con el cliente parado
	S "mkdir -p /root/backup-nextcloud-journal-$TS && cp -a $N/.sync_*.db* /root/backup-nextcloud-journal-$TS/; ls -la /root/backup-nextcloud-journal-$TS"
	S "$OM systemctl --user daemon-reload && $OM systemctl --user enable --now uke-nextcloud-sync.timer && $OM systemctl --user list-timers uke-nextcloud-sync.timer --no-pager"
	;;
revert)
	S "rm -f $D/com.nextcloudgmbh.Nextcloud.service; $OM systemctl --user reload dbus.service"
	S "$OM systemctl --user disable --now uke-nextcloud-sync.timer; [ -f $A/.Nextcloud.desktop.off-nextcloudcmd ] && mv $A/.Nextcloud.desktop.off-nextcloudcmd $A/Nextcloud.desktop; $OM systemctl --user enable --now nextcloud-desktop.service; sleep 3; pgrep -a -u omarchy -x nextcloud"
	;;
status)
	S "$OM systemctl --user list-timers uke-nextcloud-sync.timer --no-pager; $OM systemctl --user status uke-nextcloud-sync.service --no-pager -n 0 | head -6; $OM journalctl --user -u uke-nextcloud-sync.service -n 15 --no-pager -o short-iso; ls -la $N/.sync_*.db; pgrep -a -u omarchy -x nextcloud || echo 'cliente grafico: parado'"
	;;
*) echo "uso: $0 {apply|status|revert}"; exit 2 ;;
esac
