#!/bin/bash
# uke-omarchy en la uke (31-oct-2026): parches de la uke a Omarchy (reaplicados por un hook de pacman tras
# cada actualización) y uke-update ("omarchy update" con las comprobaciones de la tablet). Basado en
# derekross/omarchy-mobile (MIT). Ver README.md.
#   build                compila el paquete en el PC (arch any; ejecuta test/all)
#   apply                copia por sha256 y pacman -U en la tablet (pide y suelta el turno 'sistema')
#   status               versión instalada, estado de la serie y uke-update check
#   revert               pacman -R uke-omarchy (antes repone los ficheros originales de Omarchy)
#   repo / repo-revert   [omarchy] stable antes de [core] y hold solo kernel+firmware / volver a las copias
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout 600 ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8 "$HOST" "$@"; }
TURNO=$R/herramientas/turno/uke-turno; QUIEN=uke-omarchy
ver=$(cat "$HERE/version")
pkg() { ls -t "$HERE"/uke-omarchy-"$ver"-*-any.pkg.tar.zst 2>/dev/null | head -1; }
ASO='aso() { U=$(id -u omarchy); setpriv --reuid=omarchy --regid=omarchy --init-groups env -i LANG=C.UTF-8 HOME=/home/omarchy USER=omarchy PATH=/usr/local/bin:/usr/bin XDG_RUNTIME_DIR=/run/user/$U DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$U/bus "$@"; }'
case "${1:-}" in
build)   # -d: el PC no tiene omarchy 4.0.6 de pacman; las dependencias se resuelven en la tablet
	cd "$HERE" && env PKGDEST="$HERE" BUILDDIR="$HERE" makepkg -f -d --cleanbuild >/dev/null && rm -rf "$HERE/src" "$HERE/pkg" "$HERE/uke-omarchy"
	p=$(pkg); [ -n "$p" ] || { echo "ABORTADO: no hay paquete"; exit 1; }
	sha256sum "$p" ;;
apply)
	p=$(pkg); [ -n "$p" ] || { echo "ABORTADO: primero $0 build"; exit 2; }
	sha=$(sha256sum "$p" | cut -d' ' -f1); n=$(basename "$p")
	"$TURNO" pedir --recurso sistema "$QUIEN" "pacman -U $n" 2400 || exit 3
	trap '"$TURNO" soltar --recurso sistema "$QUIEN"' EXIT
	S 'pacman -Qkk omarchy 2>&1 | tail -1; mkdir -p /root/uke-omarchy' && \
	scp -q -i "$KEY" -o BatchMode=yes "$p" "$HOST:/root/uke-omarchy/$n" && \
	S "cd /root/uke-omarchy && echo '$sha  $n' | sha256sum -c - && pacman -U --noconfirm $n && sync && uke-omarchy-parches status" ;;
status)
	S "pacman -Q uke-omarchy omarchy; uke-omarchy-parches verify; $ASO; aso uke-update check" ;;
revert)
	"$TURNO" pedir --recurso sistema "$QUIEN" "pacman -R uke-omarchy" 600 || exit 3
	trap '"$TURNO" soltar --recurso sistema "$QUIEN"' EXIT
	S 'pacman -R --noconfirm uke-omarchy && sync && pacman -Qkk omarchy 2>&1 | tail -1' ;;
repo)   # 0.2.0: [omarchy] stable antes de [core] y hold solo de kernel+firmware (copias *.antes-repo-omarchy)
	"$TURNO" pedir --recurso sistema "$QUIEN" "pacman.conf: repo omarchy stable" 2400 || exit 3
	trap '"$TURNO" soltar --recurso sistema "$QUIEN"' EXIT
	S 'set -e; B=antes-repo-omarchy-$(date +%Y%m%d-%H%M); cp -a /etc/pacman.conf /root/pacman.conf.$B; cp -a /etc/pacman.d/uke-hold.conf /root/uke-hold.conf.$B; pacman -Q > /root/pacman-Q.$B.txt
	   if ! grep -q "^\[omarchy\]" /etc/pacman.conf; then
	     awk "/^\[core\]/ && !d {print \"[omarchy]\nServer = https://pkgs.omarchy.org/stable/\$arch\n\"; d=1} {print}" /etc/pacman.conf > /etc/pacman.conf.new
	     mv /etc/pacman.conf.new /etc/pacman.conf
	   fi
	   sed -i "s/^IgnorePkg = .*/IgnorePkg = linux-aarch64 linux-firmware*/" /etc/pacman.d/uke-hold.conf
	   sync; echo "copias: /root/*.$B"; grep -n -A1 "^\[" /etc/pacman.conf | grep -v "^--"; pacman-conf IgnorePkg' ;;
repo-revert)
	"$TURNO" pedir --recurso sistema "$QUIEN" "pacman.conf: quitar repo omarchy" 600 || exit 3
	trap '"$TURNO" soltar --recurso sistema "$QUIEN"' EXIT
	S 'set -e; c=$(ls -t /root/pacman.conf.antes-repo-omarchy-* | head -1); h=$(ls -t /root/uke-hold.conf.antes-repo-omarchy-* | head -1)
	   cp -a "$c" /etc/pacman.conf; cp -a "$h" /etc/pacman.d/uke-hold.conf; sync; echo "repuestos $c y $h"; pacman-conf IgnorePkg' ;;
*) echo "uso: $0 build|apply|status|revert|repo|repo-revert"; exit 2 ;;
esac
