#!/bin/bash
# deploy-compilar.sh — uke-compilar + tope comun de compilaciones (1-nov-2026).  comprobar | apply [PIEZA] | revert [PIEZA] | estado
# PIEZA: compilar (envoltorio /usr/local/bin/uke-compilar, pieza 1)  |  slice (ukecompilar.slice de sistema y de usuario, pieza 4)  |  todo (por defecto).
# Cada pieza se instala y se quita por separado. NO toca user-0.slice (eso es deploy.sh) ni user-1001.slice. Turno `sistema`.
# apply guarda lo que hubiera en /var/lib/uke-optim/compilar-backup-<fecha>/ antes de sobrescribir; revert borra lo instalado.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout "${T:-60}" ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
B=usr/local/bin/uke-compilar
SL="etc/systemd/system/ukecompilar.slice etc/systemd/user/ukecompilar.slice"
ficheros() { case "${1:-todo}" in compilar) echo "$B" ;; slice) echo "$SL" ;; todo) echo "$B $SL" ;; *) echo "pieza desconocida: $1 (compilar|slice|todo)" >&2; return 2 ;; esac; }
case "${1:-}" in
comprobar)  # solo local + lectura remota
	bash -n "$HERE/root/$B" || exit 1
	grep -rnE '^[A-Za-z][A-Za-z0-9]*=.*[[:space:]]#' "$HERE/root" --include=*.slice && { echo "comentario al final de linea: systemd >=262 lo rechaza"; exit 1; }
	command -v shellcheck >/dev/null && shellcheck -s bash "$HERE/root/$B" "$0"
	for f in $SL; do systemd-analyze verify "$HERE/root/$f" 2>&1 | grep -v '^$' && { echo "systemd-analyze verify: $f"; exit 1; }; done
	"$HERE/root/$B" -n -- true >/dev/null || exit 1
	echo "CHECK LOCAL OK"
	S 'echo "remoto: $(systemd-run --version | head -1)"; ls -l /usr/local/bin/uke-compilar /etc/systemd/*/ukecompilar.slice 2>&1; [ -S /run/user/1001/bus ] && echo "bus de usuario 1001: OK" || echo "bus de usuario 1001: AUSENTE"; cat /sys/fs/cgroup/user.slice/user-1001.slice/user@1001.service/cgroup.controllers' ;;
apply) bash "$0" comprobar >/dev/null || { bash "$0" comprobar; exit 1; }
	P=${2:-todo}; L=$(ficheros "$P") || exit 2
	S "d=/var/lib/uke-optim/compilar-backup-\$(date +%Y%m%d-%H%M%S); mkdir -p \$d; cd /; for f in $L; do [ -e \$f ] && cp -a --parents \$f \$d; done; echo backup en \$d"
	tar -C "$HERE/root" --owner=0 --group=0 --numeric-owner -cf - $L | S "tar -x -C / && chmod 755 /$B 2>/dev/null; chmod 644 /etc/systemd/*/ukecompilar.slice 2>/dev/null; systemctl daemon-reload; [ -S /run/user/1001/bus ] && setpriv --reuid=1001 --regid=1001 --init-groups env XDG_RUNTIME_DIR=/run/user/1001 systemctl --user daemon-reload; sync; echo instalado: $L"
	bash "$0" estado ;;
revert) P=${2:-todo}; L=$(ficheros "$P") || exit 2
	S "cd /; rm -f $L; systemctl daemon-reload; [ -S /run/user/1001/bus ] && setpriv --reuid=1001 --regid=1001 --init-groups env XDG_RUNTIME_DIR=/run/user/1001 systemctl --user daemon-reload; sync; echo revertido: $L" ;;
estado) S "ls -l /usr/local/bin/uke-compilar /etc/systemd/*/ukecompilar.slice 2>&1; systemctl show ukecompilar.slice -p MemoryHigh -p MemoryMax -p MemorySwapMax -p MemoryCurrent 2>&1; systemd-cgls --no-pager ukecompilar.slice 2>&1 | head" ;;
*) echo "uso: $0 comprobar | apply [compilar|slice|todo] | revert [compilar|slice|todo] | estado"; exit 2 ;;
esac
