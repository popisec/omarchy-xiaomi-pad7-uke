#!/usr/bin/env bash
# deploy-boton.sh — boton de encendido + reposo de hypridle (arreglos 1-3, BOTON-ENCENDIDO-20261026.md) en la tablet por SSH.
#   (sin args)  plan + sintaxis local
#   --check     lectura: versiones instaladas vs repo, regla polkit, hypridle activo
#   --install   copia de seguridad en /root/boton-backup-<fecha>/, instala scripts + polkit + gancho + perfiles de hypridle,
#               actualiza el hypridle.conf activo (mismo perfil) y reinicia uke-hypridle (usuario omarchy). Pide turno de sistema antes.
#   --revert D  restaura la copia /root/boton-backup-D/ y reinicia uke-hypridle
# El debounce de la funda va aparte: ../tapa (OUTD=out-ouke8 KREL=...-ouke8 ./deploy.sh --install, y rmmod/modprobe uke_tapa).
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-uke}
sshq() { ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8 "root@$HOST" "$@"; }
B=/usr/local/bin
FILES="usr/local/bin/uke-power-button usr/local/bin/uke-pantalla-encender usr/local/bin/uke-suspension-critica usr/local/bin/uke-reposo
usr/lib/systemd/system-sleep/uke-resume-stamp etc/polkit-1/rules.d/50-uke-power.rules"
IDLE="etc/uke/hypridle-normal.conf etc/uke/hypridle-ahorro.conf"
CUR=/home/omarchy/.config/hypr/hypridle.conf
MODE=${1:-plan}
for f in $FILES; do [ -f "$HERE/root/$f" ] || { echo "falta $f"; exit 1; }; done
for f in $B/uke-power-button $B/uke-pantalla-encender $B/uke-suspension-critica; do bash -n "$HERE/root$f"; done
sh -n "$HERE/root$B/uke-reposo"; sh -n "$HERE/root/usr/lib/systemd/system-sleep/uke-resume-stamp"
case $MODE in
plan) echo "arbol local OK. Modos: --check --install --revert FECHA"; bash "$HERE/test-power-button.sh" ;;
--check)
	( cd "$HERE/root" && sha256sum $FILES ) > /tmp/.boton-local.$$
	( cd "$HERE/../bateria/root" && sha256sum $IDLE ) >> /tmp/.boton-local.$$
	sshq 'cd / && sha256sum -c' < /tmp/.boton-local.$$ 2>&1 | sed 's/^/  /' || true; rm -f /tmp/.boton-local.$$
	sshq "grep -c uke-reposo $CUR; grep after_sleep_cmd $CUR; pgrep -a hypridle" ;;
--install)
	D=$(date +%Y%m%d-%H%M%S)
	sshq "mkdir -p /root/boton-backup-$D && cd / && tar -cf /root/boton-backup-$D/previo.tar --ignore-failed-read $(echo $FILES $IDLE) ${CUR#/} 2>/dev/null; ls -la /root/boton-backup-$D"
	{ tar -C "$HERE/root" -cf - $FILES; } | sshq 'tar -C / --no-same-owner -xf - && chmod 0755 /usr/local/bin/uke-power-button /usr/local/bin/uke-pantalla-encender /usr/local/bin/uke-suspension-critica /usr/local/bin/uke-reposo /usr/lib/systemd/system-sleep/uke-resume-stamp && chmod 0644 /etc/polkit-1/rules.d/50-uke-power.rules'
	# el perfil activo es la copia de /etc/uke/hypridle-<perfil>.conf que coincide con el hypridle.conf actual (antes de instalar)
	perfil=$(sshq "for p in normal ahorro; do cmp -s /etc/uke/hypridle-\$p.conf $CUR && echo \$p; done; true" | head -1)
	{ tar -C "$HERE/../bateria/root" -cf - $IDLE; } | sshq 'tar -C / --no-same-owner -xf -'
	if [ -n "$perfil" ]; then
		sshq "install -o omarchy -g omarchy -m 0644 /etc/uke/hypridle-$perfil.conf $CUR"
		echo "hypridle.conf activo = perfil $perfil (nuevo)"
	else
		echo "AVISO: hypridle.conf activo no coincide con ningun perfil: no se toca (aplica a mano el marcador y after_sleep_cmd)"
	fi
	sshq 'sync; uid=$(id -u omarchy); setpriv --reuid=omarchy --regid=omarchy --init-groups env XDG_RUNTIME_DIR=/run/user/$uid DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus systemctl --user restart uke-hypridle.service; sleep 1; pgrep -a hypridle; pkcheck --action-id org.freedesktop.login1.suspend-ignore-inhibit --process $(pgrep -u omarchy -x hypridle | head -1) && echo "polkit: suspend-ignore-inhibit = SI para omarchy"'
	echo "copia previa: /root/boton-backup-$D (revertir: $0 --revert $D)" ;;
--revert)
	D=${2:?fecha de la copia}
	sshq "cd / && tar -xf /root/boton-backup-$D/previo.tar && rm -f /usr/local/bin/uke-pantalla-encender /usr/local/bin/uke-suspension-critica /usr/local/bin/uke-reposo && { tar -tf /root/boton-backup-$D/previo.tar | grep -q 50-uke-power.rules || rm -f /etc/polkit-1/rules.d/50-uke-power.rules; }; sync"
	sshq 'uid=$(id -u omarchy); setpriv --reuid=omarchy --regid=omarchy --init-groups env XDG_RUNTIME_DIR=/run/user/$uid DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus systemctl --user restart uke-hypridle.service' ;;
*) echo "modo desconocido"; exit 2 ;;
esac
