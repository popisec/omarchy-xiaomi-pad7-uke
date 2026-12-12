#!/bin/bash
# uke-avisos — centro de avisos propio (ver README.md). Desde el PC.
# Uso: ./deploy.sh estado|comprobar|instalar|on|off|prueba [casos…]     (UKE_HOST=root@192.168.42.129 por USB)
#   estado    : SOLO LECTURA. `uke-avisos status` en la tablet.
#   comprobar : SOLO LECTURA. Compara plugin/ y bin/ con lo instalado. Sale con 1 si difieren.
#   instalar  : copia plugin/ a ~/.config/omarchy/plugins/uke.avisos y bin/uke-avisos a ~/.local/bin, como usuario-uke,
#               con backup de lo anterior. No activa nada. Turno `pantalla` (si está activo, el shell recarga el plugin).
#   on | off  : activa uke.avisos / vuelve a omarchy.notifications (un paso). Turno `pantalla`.
#   prueba    : manda avisos de prueba (`uke-avisos prueba …`). Turno `pantalla`.
#   reglas    : copia config/reglas.json a ~/.config/uke-avisos/ SOLO si allí no hay ninguno (el plugin lo relee solo).
#   vigia [off]: instala y arranca (o para y desactiva) el vigía de batería, Bluetooth, red, Tailscale y disco
#               (servicio de usuario uke-avisos-vigia). Turno `sistema`.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
HOST=${UKE_HOST:-root@uke}
KEY="$ROOT/build/rootfs/uke-arch-root"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$HOST")
H=/home/omarchy
P=$H/.config/omarchy/plugins/uke.avisos
ASU='asu() { U=1001; setpriv --reuid=$U --regid=$U --init-groups env -i LANG=C.UTF-8 HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy PATH=/home/omarchy/.local/bin:/usr/local/bin:/usr/bin XDG_RUNTIME_DIR=/run/user/$U WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/$U/hypr | head -1) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$U/bus "$@"; }'

case "${1:-}" in
estado) "${SSH[@]}" "$ASU; asu uke-avisos status" ;;
comprobar)
	T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
	"${SSH[@]}" "cd $H && tar --ignore-failed-read -cf - .config/omarchy/plugins/uke.avisos .local/bin/uke-avisos 2>/dev/null" | tar -C "$T" -xf -
	R=0
	diff -rq "$HERE/plugin" "$T/.config/omarchy/plugins/uke.avisos" | sed "s#$T/#tablet:#; s#$HERE/##" || R=1
	cmp -s "$HERE/bin/uke-avisos" "$T/.local/bin/uke-avisos" || { echo "difiere: bin/uke-avisos"; R=1; }
	[ $R = 0 ] && echo "comprobar: la tablet coincide" || echo "comprobar: hay diferencias" >&2
	exit $R ;;
instalar)
	TS=$(date +%Y%m%d-%H%M%S)
	tar -C "$HERE" --owner=1001 --group=1001 --numeric-owner -cf - plugin bin | "${SSH[@]}" "set -e; $ASU; S=/tmp/uka-\$\$; mkdir -m755 \$S; tar -C \$S -xf -
		B=$H/backups/uke-avisos-$TS; asu mkdir -p \$B
		[ -d $P ] && asu cp -a $P \$B/plugin || true
		asu mkdir -p $P $H/.local/bin
		asu cp -a \$S/plugin/. $P/
		asu install -m755 \$S/bin/uke-avisos $H/.local/bin/uke-avisos
		rm -rf \$S; echo \"backup: \$B\"; echo \"ficheros de root en el home: \$(find $H -xdev -user root | wc -l) (debe ser 0)\""
	"$0" comprobar ;;
on|off) "${SSH[@]}" "$ASU; asu uke-avisos $1" ;;
reglas)
	"${SSH[@]}" "$ASU; asu mkdir -p $H/.config/uke-avisos; if [ -e $H/.config/uke-avisos/reglas.json ]; then echo 'ya hay reglas.json: no lo toco'; else asu tee $H/.config/uke-avisos/reglas.json >/dev/null; echo 'reglas.json instalado'; fi" < "$HERE/config/reglas.json" ;;
vigia)
	if [ "${2:-}" = off ]; then "${SSH[@]}" "$ASU; asu systemctl --user disable --now uke-avisos-vigia.service"; exit; fi
	tar -C "$HERE/vigia" --owner=1001 --group=1001 --numeric-owner -cf - uke-avisos-vigia uke-avisos-vigia.service | "${SSH[@]}" "set -e; $ASU; S=/tmp/ukv-\$\$; mkdir -m755 \$S; tar -C \$S -xf -
		asu mkdir -p $H/.local/bin $H/.config/systemd/user
		asu install -m755 \$S/uke-avisos-vigia $H/.local/bin/uke-avisos-vigia
		asu install -m644 \$S/uke-avisos-vigia.service $H/.config/systemd/user/uke-avisos-vigia.service
		rm -rf \$S
		asu systemctl --user daemon-reload
		asu systemctl --user enable uke-avisos-vigia.service
		asu systemctl --user restart uke-avisos-vigia.service
		asu systemctl --user --no-pager status uke-avisos-vigia.service | head -5
		echo \"ficheros de root en el home: \$(find $H -xdev -user root | wc -l) (debe ser 0)\"" ;;
prueba) shift; "${SSH[@]}" "$ASU; asu uke-avisos prueba $*" ;;
*) sed -n 2,10p "$0"; exit 1 ;;
esac
