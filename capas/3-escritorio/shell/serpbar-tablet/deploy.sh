#!/bin/bash
# serpbar-tablet — la barra del portatil (usuario.serpbar + plugins + ajustes + fondos) en la tablet uke (22-oct-2026).
# Uso: ./deploy.sh comprobar|backup|pkgs|hyprmoncfg|apply|limpiar|menu|revert   (UKE_HOST=root@192.168.42.129 por USB)
# UNICA FUENTE DE VERDAD de la barra de la tablet (27-oct): ver README.md. Nada de parches a mano en la tablet.
# Con turno: deploy/turno/uke-turno pedir --recurso pantalla <sesion> "..." (apply y revert reinician la shell)
#   comprobar  : SOLO LECTURA. Genera lo que pondria apply y lo compara con la tablet (plugin, settings.json, shell.json).
#                Sale con 1 si hay diferencias. Hazlo antes de cada apply.
#   backup     : tar de shell.json, plugins y estado de la shell de la tablet (en la tablet y una copia en el PC, ~/backups)
#   pkgs       : lo que usa serpbar y falta en la tablet (cava, ddcutil, matugen, wf-recorder, gpu-screen-recorder,
#                xdg-terminal-exec), de ALARM extra. Antes muestra `pacman -S --print`.
#   hyprmoncfg : paquete local hyprmoncfg-bin 1.24.0 aarch64 (binario oficial arm64) con makepkg en la tablet.
#   apply      : backup; copia la barra del portatil (plugins, ~/.config/omarchy/serpbar, serpantinum, estado, fondos),
#                la adapta (adapt-serpbar.py: parches/, serpbar-animaciones.py, ajustes-tablet.json), fusiona shell.json
#                (merge-shell.py), valida la sintaxis de todos los QML (qmllint de Qt 6) ANTES de copiar, reinicia la shell
#                y mira el journal: si sale «bar option usuario.serpbar failed to load», hace revert solo.
#   revert     : restaura el ultimo backup (shell.json + plugins + estado) y reinicia la shell.
# No copia credenciales: ninguno de estos ficheros las lleva (comprobado: sin token/password/secret).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
HOST=${UKE_HOST:-root@uke}
KEY="$ROOT/build/rootfs/uke-arch-root"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$HOST")
SCP=(scp -q -i "$KEY" -o BatchMode=yes)
H=/home/omarchy
BK=$H/.local/share/uke-plugins
ASO='aso() { U=$(id -u omarchy); cd /home/omarchy; setpriv --reuid=omarchy --regid=omarchy --init-groups env -i LANG=C.UTF-8 HOME=/home/omarchy USER=omarchy OMARCHY_PATH=/usr/share/omarchy PATH=/usr/local/bin:/usr/bin XDG_RUNTIME_DIR=/run/user/$U WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/$U/hypr | head -1) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$U/bus "$@"; }'
PKGS="cava ddcutil hyprsunset matugen wf-recorder xdg-terminal-exec"   # gpu-screen-recorder: 404 en ALARM (22-oct); hyprsunset: filtro de luz azul (parche 07, 28-oct)

bundle() {   # HOME en miniatura con lo del portatil que va a la tablet
	B=$1; L=${PORTATIL_HOME:-$HOME}
	mkdir -p "$B/.config/omarchy/plugins" "$B/.config/omarchy/backgrounds" "$B/.local/state/omarchy"
	rsync -aL --exclude '*.bak' --exclude '*.pre-*' --exclude '.git' \
		"$L/.config/omarchy/plugins/usuario.serpbar" "$B/.config/omarchy/plugins/"
	# Los assets que el plugin NO trae pero serpantinum si estan en su codigo de origen:
	#   pushy.gif / pushy2.gif (cuadro de notificaciones vacio, Wellbeing)
	#   sounds/**            (38 ficheros: los 18 SFX de la interfaz + los de notificaciones)
	# Sin esto la tablet se queda MUDO (0 de 38 sonidos) y sin el cuadro de notificaciones.
	# (Auditoria 26-oct: 'dist/assets/sounds/' no existia en la tablet -> 18 SFX mudos y
	#  el popup de notificaciones roto por pushy.gif ausente.)
	for S in "$L/.local/share/serpantinum/src" /home/usuario/.local/share/serpantinum/src; do
		[ -d "$S/assets" ] || continue
		[ -d "$S/assets/sounds" ] && cp -a "$S/assets/sounds" "$B/.config/omarchy/plugins/usuario.serpbar/dist/assets/"
		[ -f "$S/assets/pushy.gif" ] && cp -a "$S/assets/pushy.gif" "$S/assets/pushy2.gif" "$B/.config/omarchy/plugins/usuario.serpbar/dist/assets/"
		break
	done
	# El sonido de arranque del upstream son 44,6 MB (96 kHz float): demasiado para una tablet.
	# Se remuestrea a mono 22,05 kHz (~2,4 MB) como se hizo en la tablet el 26-oct.
	BW="$B/.config/omarchy/plugins/usuario.serpbar/dist/assets/sounds/start/background.wav"
	if [ -f "$BW" ] && [ "$(stat -c %s "$BW")" -gt 5000000 ] && command -v ffmpeg >/dev/null; then
		# OJO: el temporal necesita extension .wav; ffmpeg no deduce el muxer de ".tmp".
		ffmpeg -loglevel error -y -i "$BW" -ac 1 -ar 22050 "$BW.resample.wav" \
			&& mv "$BW.resample.wav" "$BW" \
			&& echo "  background.wav remuestreado a $(stat -c %s "$BW") bytes"
	fi
	rsync -a --exclude '*.bak' --exclude '*.pre-*' "$L/.config/omarchy/serpbar" "$B/.config/omarchy/"
	rsync -a "$L/.config/serpantinum" "$B/.config/"
	rsync -a "$L/.local/state/omarchy/serpbar" "$B/.local/state/omarchy/"
	rsync -a "$L/.local/state/serpantinum" "$B/.local/state/"
	rsync -a "$L/.config/omarchy/backgrounds/catppuccin" "$B/.config/omarchy/backgrounds/"
	rsync -aL "$L/Wallpapers/" "$B/Wallpapers/"
	grep -rIl "/home/usuario" "$B" | while read -r f; do
		sed -i 's#/home/usuario#/home/omarchy#g; s#/home/usuario#/home/omarchy#g' "$f"; done
	if grep -rIil -E '"(token|password|secret|apikey)"' "$B/.config/omarchy/serpbar" "$B/.config/serpantinum" "$B/.local/state"; then
		echo "hay algo con pinta de credencial: no sigo" >&2; exit 1; fi
	python3 -I "$HERE/adapt-serpbar.py" "$B"
}

# Tablet -> $1/tablet-shell.json y $1/tablet-settings.json (lo que bundle/merge necesitan de la tablet)
traer_ajustes() {
	"${SCP[@]}" "$HOST:$H/.config/omarchy/shell.json" "$1/tablet-shell.json"
	"${SCP[@]}" "$HOST:$H/.config/omarchy/serpbar/settings.json" "$1/tablet-settings.json"
}

# Lo que apply pondria en la tablet, en $1/home (UKE_SETTINGS_TABLETA: adapt-serpbar conserva el estado de la cafeina)
generar() {
	traer_ajustes "$1"
	UKE_SETTINGS_TABLETA="$1/tablet-settings.json" bundle "$1/home"
	python3 -I "$HERE/merge-shell.py" "$1/tablet-shell.json" "${PORTATIL_HOME:-$HOME}/.config/omarchy/shell.json" "$1/home/.config/omarchy/shell.json"
}

# Gate de sintaxis QML (27-oct: un `Timer {` sin cerrar en dock/DockWindow.qml tumbo serpbar a las 09:25). qmllint de Qt 6
# da cientos de avisos de tipos con los modulos de Quickshell; solo cuentan los de id «syntax». Los 302 QML de la tablet: 0.
validar_qml() {
	local Q=/usr/lib/qt6/bin/qmllint
	[ -x "$Q" ] || { echo "falta $Q (qt6-declarative): sin validar no despliego" >&2; return 1; }
	local J; J=$(mktemp --suffix=.qmllint.json)   # fuera del bundle: lo que hay en el bundle va a la tablet
	find "$1" -name '*.qml' -print0 | xargs -0 "$Q" --bare --json "$J" >/dev/null 2>&1 || true
	python3 -I - "$J" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
mal = [(f["filename"], m["line"], m["message"]) for f in d["files"] for m in f["warnings"] if m.get("id") == "syntax"]
for f, l, m in mal: print(f"  SINTAXIS {f}:{l}: {m}", file=sys.stderr)
print(f"qmllint: {len(d['files'])} QML, {len(mal)} con error de sintaxis")
sys.exit(1 if mal else 0)
PY
	local r=$?; rm -f "$J"; return $r
}

# Reinicia la shell y mira el journal 20 s: falla si serpbar no carga o si la shell no queda viva.
reiniciar_y_vigilar() {
	"${SSH[@]}" "$ASO; T0=\$(date +%s); aso omarchy restart shell >/dev/null 2>&1 || true
		for i in \$(seq 20); do sleep 1
			if journalctl --since @\$T0 -o cat | grep -q 'bar option usuario.serpbar failed to load'; then
				journalctl --since @\$T0 -o cat | grep -E 'usuario.serpbar|Expected token' | head -5; exit 1; fi
		done
		pgrep -u omarchy -f 'quickshell.*omarchy/shell' >/dev/null || { echo 'la shell no esta viva'; exit 1; }
		echo \"serpbar carga: \$(journalctl --since @\$T0 -o cat | grep -c 'WARN') WARN en 20 s, ningun 'failed to load'\""
}

# K9 (6-dic-2026): con omamobile-tablet activo (prior.json en la tablet), apply/revert romperian Omamobile:
# merge-shell.py vuelve a poner usuario.serpbar como barra y desactiva omarchy.background y omarchy.notifications
# (el inicio de omamobile.home se queda sin fondo y sin avisos). Primero `omamobile-tablet off` en la tablet
# (ver deploy/omamobile-tablet/README.md) o UKE_SERPBAR_CON_OMAMOBILE=1 si de verdad se quiere.
guardia_omamobile() {
	[ "${UKE_SERPBAR_CON_OMAMOBILE:-0}" = 1 ] && return 0
	if "${SSH[@]}" "test -f $H/.local/state/omamobile-tablet/prior.json"; then
		echo "ABORTO: omamobile-tablet esta ACTIVO en la tablet; '$1' de serpbar lo romperia (K9, deploy/omamobile-tablet/README.md)." >&2
		echo "        Apagalo antes (como usuario-uke: omamobile-tablet off) o exporta UKE_SERPBAR_CON_OMAMOBILE=1." >&2
		exit 3
	fi
}

case "${1:-}" in
apply|revert) guardia_omamobile "$1" ;;
esac

case "${1:-}" in
comprobar)
	T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
	generar "$T" >/dev/null
	mkdir "$T/vivo"
	"${SSH[@]}" "cd $H && tar -cf - .config/omarchy/plugins/usuario.serpbar .config/omarchy/serpbar/settings.json .config/serpantinum" | tar -C "$T/vivo" -xf -
	cp "$T/tablet-shell.json" "$T/vivo/.config/omarchy/shell.json"
	R=0
	diff -rq "$T/vivo/.config/omarchy/plugins/usuario.serpbar" "$T/home/.config/omarchy/plugins/usuario.serpbar" | sed "s#$T/##g" || R=1
	diff -rq "$T/vivo/.config/serpantinum" "$T/home/.config/serpantinum" | sed "s#$T/##g" || R=1
	for J in .config/omarchy/serpbar/settings.json .config/omarchy/shell.json; do
		python3 -I - "$T/vivo/$J" "$T/home/$J" "$J" <<'PY' || R=1
import json, sys
def plano(d, p=""):
    if isinstance(d, dict) and d:
        o = {}
        for k, v in d.items(): o.update(plano(v, f"{p}.{k}" if p else k))
        return o
    return {p: d}
a, b = (plano(json.load(open(f, encoding="utf-8"))) for f in sys.argv[1:3])
dif = [k for k in sorted(set(a) | set(b)) if a.get(k, "<falta>") != b.get(k, "<falta>")]
for k in dif: print(f"  {sys.argv[3]}: {k}\n    tablet: {json.dumps(a.get(k, '<falta>'), ensure_ascii=False)[:160]}\n    apply : {json.dumps(b.get(k, '<falta>'), ensure_ascii=False)[:160]}")
sys.exit(1 if dif else 0)
PY
	done
	[ $R = 0 ] && echo "comprobar: la tablet es EXACTAMENTE lo que pondria apply (plugin, serpantinum, settings.json, shell.json)" \
		|| echo "comprobar: hay diferencias (arriba). Llevalas a los scripts o justificalas antes de hacer apply" >&2
	exit $R ;;
backup)
	TS=$(date +%Y%m%d-%H%M%S)
	"${SSH[@]}" "set -e; mkdir -p $BK; cd $H; tar --ignore-failed-read -czf $BK/barra-$TS.tar.gz \
		.config/omarchy/shell.json .config/omarchy/plugins .config/omarchy/serpbar .config/serpantinum \
		.local/state/omarchy/serpbar .local/state/serpantinum .local/state/omarchy/current 2>/dev/null; \
		chown omarchy:omarchy $BK/barra-$TS.tar.gz; ls -la $BK/barra-$TS.tar.gz; sha256sum $BK/barra-$TS.tar.gz"
	mkdir -p "$HOME/backups/uke-barra-$TS"
	"${SCP[@]}" "$HOST:$BK/barra-$TS.tar.gz" "$HOME/backups/uke-barra-$TS/"
	sha256sum "$HOME/backups/uke-barra-$TS/barra-$TS.tar.gz" ;;
pkgs)
	"${SSH[@]}" "pacman -S --print --needed $PKGS && pacman -S --needed --noconfirm $PKGS | tail -2 && pacman -Q $PKGS" ;;
hyprmoncfg)
	"${SCP[@]}" "$HERE/hyprmoncfg-bin/PKGBUILD" "$HOST:/tmp/hyprmoncfg-PKGBUILD"
	"${SSH[@]}" "set -e; D=/tmp/hyprmoncfg-build; rm -rf \$D; mkdir \$D; mv /tmp/hyprmoncfg-PKGBUILD \$D/PKGBUILD; chown -R omarchy:omarchy \$D
		cd \$D; setpriv --reuid=omarchy --regid=omarchy --init-groups env HOME=/home/omarchy makepkg -f --nodeps 2>&1 | tail -3
		pacman -U --noconfirm \$D/hyprmoncfg-bin-1.24.0-1-aarch64.pkg.tar.* | tail -1; pacman -Q hyprmoncfg-bin; file /usr/bin/hyprmoncfg | cut -c1-90; rm -rf \$D" ;;
apply)
	T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
	generar "$T"
	validar_qml "$T/home/.config/omarchy/plugins/usuario.serpbar" || { echo "QML roto: no toco la tablet" >&2; exit 1; }
	"$0" backup   # revert restaura el ultimo backup: este
	# Mismo fondo que el portatil (la imagen va en backgrounds/catppuccin)
	BG=$(basename "$(readlink -f "${PORTATIL_HOME:-$HOME}/.local/state/omarchy/current/background")")
	BGSET="ln -sfn $H/.config/omarchy/backgrounds/catppuccin/$BG $H/.local/state/omarchy/current/background && chown -h omarchy:omarchy $H/.local/state/omarchy/current/background"
	# Todo con el dueno de omarchy (uid/gid 1001) y --no-overwrite-dir: NO tocar dueno ni permisos de ~, ~/.config,
	# ~/.local... (22-oct 21:35 un `cp -a` como root los dejo root:root y omarchy no podia escribir en su home).
	"${SCP[@]}" "$HERE/tactil-plugins.py" "$HOST:/tmp/uke-tactil-plugins.py"
	tar -C "$T/home" --owner=1001 --group=1001 --numeric-owner -cf - .config .local Wallpapers | "${SSH[@]}" "set -e; $ASO
		for p in usuario.serpbar; do rm -rf $H/.config/omarchy/plugins/\$p; done
		tar -C $H --no-overwrite-dir -xf -
		chmod 644 /tmp/uke-tactil-plugins.py; (cd $H && setpriv --reuid=omarchy --regid=omarchy --init-groups python3 -I /tmp/uke-tactil-plugins.py $H/.config/omarchy/plugins); rm -f /tmp/uke-tactil-plugins.py
		n=\$(find $H -xdev -user root | wc -l); echo \"ficheros de root en el home: \$n (debe ser 0)\"
		[ -f $H/.config/omarchy/backgrounds/catppuccin/$BG ] && $BGSET
		echo 'barra del portatil aplicada'"
	reiniciar_y_vigilar || { echo "serpbar NO carga: revert automatico" >&2; "$0" revert; exit 1; } ;;
limpiar)
	# Quita lo que el duenio descarto (22-oct ~22:00). Copia de todo en el backup de la barra (deploy.sh backup/revert).
	"${SSH[@]}" "set -e; P=$H/.config/omarchy/plugins; for p in p0werj0int.powerbar uke.apps crmne.hyprmoncfg backmeupplz.navidrome uke.network uke.bateria radimsem.omafind; do
		[ -d \$P/\$p ] && rm -rf \$P/\$p && echo \"quitado \$p\"; done
		systemctl --user -M omarchy@ disable --now hyprmoncfgd.service 2>/dev/null || true
		if pacman -Q hyprmoncfg-bin >/dev/null 2>&1; then pacman -R --print hyprmoncfg-bin && pacman -R --noconfirm hyprmoncfg-bin | tail -1; fi" ;;
menu)
	# Logout/Reboot/Shutdown del menu de Omarchy con confirmacion (submenu Cancel / accion). Copia la anterior al lado.
	F=$H/.config/omarchy/extensions/omarchy-menu.jsonc
	"${SSH[@]}" "[ -f $F ] && cp -a $F $F.pre-uke-confirm-\$(date +%Y%m%d%H%M%S) || true"
	"${SCP[@]}" "$HERE/menu/omarchy-menu.jsonc" "$HOST:$F"
	"${SSH[@]}" "chown omarchy:omarchy $F; ls -la $F" ;;
bundle) bundle "${2:?DIR}"; du -sh "$2" ;;   # solo en el PC, para revisar lo que se copiaria
revert)
	"${SSH[@]}" "set -e; $ASO; F=\$(ls -t $BK/barra-*.tar.gz | head -1); echo \"restaurando \$F\"
		for p in usuario.serpbar crmne.hyprmoncfg radimsem.omafind; do rm -rf $H/.config/omarchy/plugins/\$p; done
		tar -C $H -xzf \$F; chown -R omarchy:omarchy $H/.config/omarchy; echo revertido"
	reiniciar_y_vigilar || echo "OJO: ni el backup carga serpbar (la tablet esta con la barra de Omarchy)" >&2 ;;
*) sed -n 2,19p "$0"; exit 1 ;;
esac
