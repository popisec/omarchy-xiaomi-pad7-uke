#!/bin/bash
# deploy.sh — llavero de GNOME + cliente de Nextcloud en la uke (23-oct-2026).
#
# Contexto: el cliente de Nextcloud (35.0.0daily) guarda la app-password en el
# llavero de GNOME. En la tablet no habia llavero utilizable, asi que el
# cliente conectaba pero no persistia la credencial y al relanzar pedia login
# ("Invalid credentials"). Este despliegue deja el keyring 'login' desbloqueado
# al inicio de sesion.
#
#   apply     instala el servicio uke-gnome-keyring (usuario) y el helper
#   keyring   crea el keyring 'login' con una contrasena propia (600) y lo
#             desbloquea; deja el daemon sirviendo el secret-service
#   status    comprueba llavero, cliente y sincronizacion
#   revert    para el servicio y borra la contrasena del keyring
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
S() { timeout 300 ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=8 "${UKE_HOST:-root@uke}" "$@"; }
OM='setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001'
KR=/home/omarchy/.local/share/keyrings
PASSFILE=$KR/keyring-pass

case "${1:-}" in
apply)
	S "install -d -o omarchy -g omarchy /home/omarchy/.local/bin"
	S "install -m 755 /dev/stdin /home/omarchy/.local/bin/uke-gnome-keyring && chown omarchy:omarchy /home/omarchy/.local/bin/uke-gnome-keyring" < "$HERE/uke-gnome-keyring"
	S "install -d -o omarchy -g omarchy /home/omarchy/.config/systemd/user && install -m 644 /dev/stdin /home/omarchy/.config/systemd/user/uke-gnome-keyring.service && chown omarchy:omarchy /home/omarchy/.config/systemd/user/uke-gnome-keyring.service" < "$HERE/uke-gnome-keyring.service"
	# El daemon de serie (activado por su .socket al iniciar sesion) se queda con el
	# secret-service y la coleccion 'login' BLOQUEADA (medido 24-oct): se enmascara.
	# Y la activacion D-Bus (org.freedesktop.secrets / org.gnome.keyring) lanzaba un
	# '--start' en cuanto una app pedia secretos, antes que el --unlock: se redirige a
	# nuestra unit con ficheros de servicio de usuario (tienen prioridad sobre /usr/share).
	S "install -d -o omarchy -g omarchy /home/omarchy/.local/share/dbus-1 /home/omarchy/.local/share/dbus-1/services"
	for n in org.freedesktop.secrets org.gnome.keyring; do
		S "install -m 644 -o omarchy -g omarchy /dev/stdin /home/omarchy/.local/share/dbus-1/services/$n.service" < "$HERE/$n.service"
	done
	S "$OM systemctl --user mask gnome-keyring-daemon.socket gnome-keyring-daemon.service && echo 'daemon de serie enmascarado'"
	S "$OM systemctl --user daemon-reload && $OM systemctl --user enable uke-gnome-keyring.service && echo 'servicio habilitado'"
	;;
keyring)
	# Contrasena propia del keyring, guardada en 600 (nunca en argv ni en el log).
	S "install -d -o omarchy -g omarchy $KR && chmod 700 $KR"
	S "test -s $PASSFILE || (head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 20 > $PASSFILE); chown omarchy:omarchy $PASSFILE; chmod 600 $PASSFILE; echo 'contrasena del keyring en $PASSFILE (600)'"
	# Descifra el keyring: el helper --unlock lee la contrasena de stdin y se
	# queda sirviendo el secret-service con 'login' desbloqueado.
	S "printf %s \"\$(cat $PASSFILE)\" | $OM gnome-keyring-daemon --unlock --components=pkcs11,secrets >/dev/null 2>&1 || true"
	S "sleep 1; for c in session login; do printf '  %-8s locked=' \$c; $OM DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus dbus-send --session --dest=org.freedesktop.secrets --print-reply --type=method_call /org/freedesktop/secrets/collection/\$c org.freedesktop.DBus.Properties.Get string:org.freedesktop.Secret.Collection string:Locked 2>/dev/null | grep -oE 'boolean (true|false)' | sed 's/boolean //'; done"
	;;
status)
	echo "== llavero =="
	S "$OM systemctl --user is-enabled uke-gnome-keyring.service; $OM systemctl --user is-active uke-gnome-keyring.service"
	S "printf '  daemons: '; pgrep -u omarchy -x gnome-keyring-d | wc -l; printf '  socket de serie: '; $OM systemctl --user is-enabled gnome-keyring-daemon.socket 2>&1"
	S "for c in session login; do printf '  %-8s locked=' \$c; $OM DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus dbus-send --session --dest=org.freedesktop.secrets --print-reply --type=method_call /org/freedesktop/secrets/collection/\$c org.freedesktop.DBus.Properties.Get string:org.freedesktop.Secret.Collection string:Locked 2>/dev/null | grep -oE 'boolean (true|false)' | sed 's/boolean //'; done"
	S "ls -la $PASSFILE $KR/login.keyring 2>/dev/null"
	echo "== cliente de Nextcloud =="
	S "pgrep -u omarchy -f '/usr/bin/nextcloud' >/dev/null && echo '  vivo' || echo '  parado'"
	S "grep -c . /home/omarchy/Nextcloud/.sync_*.db 2>/dev/null | head -1"
	S "find /home/omarchy/Nextcloud -type f 2>/dev/null | wc -l | sed 's/^/  ficheros sincronizados: /'"
	;;
revert)
	S "rm -f /home/omarchy/.local/share/dbus-1/services/org.freedesktop.secrets.service /home/omarchy/.local/share/dbus-1/services/org.gnome.keyring.service"
	S "$OM systemctl --user unmask gnome-keyring-daemon.socket gnome-keyring-daemon.service 2>/dev/null; echo 'daemon de serie desenmascarado'"
	S "$OM systemctl --user disable --now uke-gnome-keyring.service 2>/dev/null; rm -f /home/omarchy/.config/systemd/user/uke-gnome-keyring.service /home/omarchy/.local/bin/uke-gnome-keyring; echo 'servicio retirado'"
	S "rm -f $PASSFILE; echo 'contrasena del keyring borrada'"
	;;
*)
	echo "uso: $0 {apply|keyring|status|revert}"; exit 2 ;;
esac
