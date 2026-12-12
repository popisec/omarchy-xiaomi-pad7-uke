#!/usr/bin/env bash
# deploy.sh — blacklist de los drivers CoreSight en la uke (1-nov-2026). Ver README.md. Por SSH, como root.
#   comprobar : solo lectura: modulos cargados, fichero instalado vs repo, quien usa los dispositivos (no cambia nada)
#   apply     : guarda en /root/coresight-backup-<fecha>/ la version previa (si habia) e instala /etc/modprobe.d/uke-coresight.conf (efecto en el SIGUIENTE arranque)
#   revert    : borra el fichero
# Pedir turno antes de apply/revert: deploy/turno/uke-turno pedir --recurso sistema <sesion> "<que>"
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-uke}
sshq() { ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8 "root@$HOST" "$@"; }
F=etc/modprobe.d/uke-coresight.conf
[ -f "$HERE/root/$F" ] || { echo "falta root/$F"; exit 1; }
# cada modulo del conf debe existir como .ko en el kernel de la tablet (un nombre mal escrito no avisaria): se comprueba en comprobar
mods=$(sed -n 's/^blacklist //p' "$HERE/root/$F" | tr '\n' ' ')
case ${1:-plan} in
plan) echo "arbol local OK ($(echo $mods | wc -w) modulos). Modos: comprobar | apply | revert" ;;
comprobar)
	echo "== modulos coresight/stm cargados ahora =="; sshq 'lsmod | grep -E "^(coresight|stm)" || echo "(ninguno)"'
	echo "== fichero instalado vs repo =="
	if sshq "test -f /$F"; then sshq "sha256sum /$F" | awk '{print "tablet: "$1}'; sha256sum "$HERE/root/$F" | awk '{print "repo:   "$1}'; else echo "no instalado"; fi
	echo "== ¿alguien los usa? (holders, abiertos, referencias en /etc y /usr/local) =="
	sshq 'for m in coresight_cti coresight_stm coresight_tmc coresight_replicator stm_p_basic; do echo "holders $m: $(ls /sys/module/$m/holders 2>/dev/null | tr "\n" " ")"; done
	      (command -v fuser >/dev/null && fuser -v /dev/stm0 /dev/tmc_etf0 2>&1) || echo "(fuser: sin procesos o no instalado)"
	      grep -rIl -E "coresight|/dev/stm|tmc_etf" /etc/modules-load.d /etc/systemd /usr/local/bin /usr/local/sbin 2>/dev/null || echo "(sin referencias)"'
	echo "== los .ko del blacklist existen en este kernel =="
	sshq "cd /lib/modules/\$(uname -r) && for m in $mods; do f=\$(modinfo -n \$m 2>/dev/null) && echo \"ok  \$m\" || echo \"NO  \$m (no existe: nombre mal o ya integrado)\"; done" ;;
apply)
	D=$(date +%Y%m%d-%H%M%S)
	sshq "mkdir -p /root/coresight-backup-$D && { [ -f /$F ] && cp -a /$F /root/coresight-backup-$D/ || true; }; echo copia en /root/coresight-backup-$D"
	sshq "cat > /$F && chmod 0644 /$F && sync" < "$HERE/root/$F"
	sshq "sha256sum /$F"; sha256sum "$HERE/root/$F"
	echo "instalado. Efecto en el SIGUIENTE arranque (no se descargan modulos en caliente). Revertir: $0 revert" ;;
revert)
	sshq "rm -f /$F && sync"; echo "fichero borrado (efecto en el siguiente arranque)" ;;
*) echo "uso: $0 {comprobar|apply|revert}"; exit 2 ;;
esac
