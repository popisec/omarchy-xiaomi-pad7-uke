#!/bin/bash
# omamobile-tablet — la UX móvil Omamobile en la uke (ver README.md). Solo lectura salvo `instalar`.
# Uso: ./deploy.sh estado|comprobar|instalar      (UKE_HOST=root@192.168.42.129 por USB)
#   estado    : SOLO LECTURA. `omamobile-tablet status`, servicios, vigías del teclado, salida de audio, cafeína.
#   comprobar : SOLO LECTURA. Compara paquete/ (fuente que reinstala `omamobile-tablet on`) con la tablet:
#               ~/.local/share/omamobile-tablet, las copias instaladas (plugins, ~/.local/bin, hypr, systemd) y el hook.
#               Sale con 1 si hay diferencias.
#   instalar  : copia paquete/ y el hook a la tablet como usuario-uke (con backup en ~/backups/omamobile-<fecha>) y
#               refresca las copias instaladas SOLO si Omamobile está activo. Turno `pantalla` (el shell recarga los
#               plugins en caliente y Hyprland relee omamobile.lua). No activa ni apaga nada (salvo `enable --now` de los .timer con [Install],
#               p. ej. omamobile-weather.timer, F7 del koi): eso es `omamobile-tablet on|off`.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
HOST=${UKE_HOST:-root@uke}
KEY="$ROOT/build/rootfs/uke-arch-root"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$HOST")
H=/home/omarchy
ASU='asu() { U=1001; setpriv --reuid=$U --regid=$U --init-groups env -i LANG=C.UTF-8 HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy PATH=/home/omarchy/.local/bin:/usr/local/bin:/usr/bin XDG_RUNTIME_DIR=/run/user/$U WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/$U/hypr | head -1) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$U/bus "$@"; }'

# Lo que `omamobile-tablet on` instala a partir de paquete/ (instalado = fuente + "# omamobile-port" en los bin).
mapa() {
	cd "$HERE/paquete"
	for d in plugins/*/; do id=$(basename "$d"); find "$d" -type f | sed "s#^#P #; s#\$# .config/omarchy/plugins/$id/#"; done | awk '{f=$2; sub(/^plugins\/[^\/]*\//,"",f); print $1, $2, $3 f}'
	for b in bin/*; do echo "B $b .local/bin/$(basename "$b")"; done
	echo "F hypr/omamobile.lua .config/hypr/omamobile.lua"
	for u in systemd/*.service systemd/*.timer; do echo "F $u .config/systemd/user/$(basename "$u")"; done
}

case "${1:-}" in
estado)
	"${SSH[@]}" "$ASU; asu omamobile-tablet status; echo; echo \"servicio cafeina: \$(asu systemctl --user is-active omamobile-cafeina)\"
		echo \"stay-awake: \$(ls $H/.local/state/omarchy/indicators/stay-awake 2>/dev/null || echo no)\"
		echo \"vigias del teclado: \$(pgrep -c -f '^/bin/bash .*/omamobile-osk-watch') (uno sondea, el resto sigue el fichero)\"
		echo \"salida por defecto: \$(asu pactl get-default-sink)  (debe ser uke-speakers)\"
		echo \"hex: \$(asu hex status --json 2>/dev/null | jq -r .capture.state 2>/dev/null || echo parado)\"" ;;
comprobar)
	T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
	"${SSH[@]}" "cd $H && tar --ignore-failed-read -cf - .local/share/omamobile-tablet .config/omarchy/plugins/omamobile.* .local/bin/omamobile-* .config/hypr/omamobile.lua .config/systemd/user/omamobile-*.service .config/systemd/user/omamobile-*.timer .config/omarchy/hooks/post-update.d/50-omamobile-check.hook 2>/dev/null" | tar -C "$T" -xf -
	R=0
	diff -rq "$HERE/paquete" "$T/.local/share/omamobile-tablet" | sed "s#$T/#tablet:#; s#$HERE/##" || R=1
	diff -q "$HERE/hooks/50-omamobile-check.hook" "$T/.config/omarchy/hooks/post-update.d/50-omamobile-check.hook" || R=1
	if [ -d "$T/.config/omarchy/plugins/omamobile.home" ]; then
		while read -r k src dst; do
			if [ "$k" = B ]; then cmp -s <(cat "$HERE/paquete/$src"; printf '\n# omamobile-port\n') "$T/$dst" || { echo "instalado difiere: $dst"; R=1; }
			else cmp -s "$HERE/paquete/$src" "$T/$dst" || { echo "instalado difiere: $dst"; R=1; }; fi
		done < <(mapa)
	else echo "omamobile apagado: no hay copias instaladas que comparar"; fi
	[ $R = 0 ] && echo "comprobar: la tablet coincide con deploy/omamobile-tablet" || echo "comprobar: hay diferencias (arriba)" >&2
	exit $R ;;
instalar)
	TS=$(date +%Y%m%d-%H%M%S)
	tar -C "$HERE" --owner=1001 --group=1001 --numeric-owner -cf - paquete hooks | "${SSH[@]}" "set -e; $ASU; S=/tmp/omt-\$\$; mkdir -m755 \$S; tar -C \$S -xf -
		B=$H/backups/omamobile-$TS; asu mkdir -p \$B; asu cp -a $H/.local/share/omamobile-tablet \$B/paquete
		asu cp -a $H/.config/omarchy/plugins/omamobile.* $H/.config/hypr/omamobile.lua $H/.config/omarchy/hooks/post-update.d/50-omamobile-check.hook \$B/ 2>/dev/null || true
		asu rm -rf $H/.local/share/omamobile-tablet; asu cp -a \$S/paquete $H/.local/share/omamobile-tablet   # sin rsync en la tablet
		asu install -m755 \$S/hooks/50-omamobile-check.hook $H/.config/omarchy/hooks/post-update.d/50-omamobile-check.hook
		if [ -f $H/.local/state/omamobile-tablet/prior.json ]; then
			cd \$S/paquete
			for d in plugins/*/; do id=\$(basename \$d); asu cp -a \$d. $H/.config/omarchy/plugins/\$id/; done
			for b in bin/*; do n=$H/.local/bin/\$(basename \$b); asu install -m755 \$b \$n; printf '\n# omamobile-port\n' | asu tee -a \$n >/dev/null; done
			asu install -m644 hypr/omamobile.lua $H/.config/hypr/omamobile.lua
			for u in systemd/*.service systemd/*.timer; do asu install -m644 \$u $H/.config/systemd/user/\$(basename \$u); done
			asu systemctl --user daemon-reload
			for u in systemd/*.timer; do if grep -q '^\[Install\]' \$u; then asu systemctl --user enable --now \$(basename \$u); echo \"timer activo: \$(basename \$u)\"; fi; done   # F7: los .timer se activan (como en \`on\`)
			echo 'copias instaladas refrescadas (omamobile activo)'
		else echo 'omamobile apagado: solo se actualizo el paquete'; fi
		rm -rf \$S; echo \"backup: \$B\"; echo \"ficheros de root en el home: \$(find $H -xdev -user root | wc -l) (debe ser 0)\""
	"$0" comprobar ;;
*) sed -n 2,11p "$0"; exit 1 ;;
esac
