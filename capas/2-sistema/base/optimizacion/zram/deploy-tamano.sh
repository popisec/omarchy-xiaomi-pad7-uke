#!/bin/bash
# deploy-tamano.sh — zram de 8 GiB (1-nov-2026).  comprobar | apply | ahora | revert | estado.  Turno `sistema`.
# apply: instala el drop-in 50-tamano.conf y la version de uke-zram-up que entiende ZRAM_LIMIT_MB (copia antes la actual a .bak-<fecha>).
#        Tiene efecto en el PROXIMO arranque. ahora: lo aplica en caliente (swapoff + reset + disksize): solo si el swap esta casi vacio.
# revert: borra el drop-in (vuelve a 4 GiB en el proximo arranque; con `ahora` se reaplica en caliente). El script nuevo es compatible hacia atras: se deja.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout "${T:-90}" ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
D=etc/systemd/system/uke-zram.service.d/50-tamano.conf; U=usr/local/sbin/uke-zram-up
case "${1:-}" in
comprobar) bash -n "$HERE/root/$U" || exit 1; bash -n "$0" || exit 1
	grep -rnE '^[A-Za-z][A-Za-z0-9]*=.*[[:space:]]#' "$HERE/root/$D" && { echo "comentario al final de linea"; exit 1; }
	command -v shellcheck >/dev/null && shellcheck -s bash "$HERE/root/$U" "$0"
	echo "CHECK LOCAL OK"
	S 'zramctl; cat /sys/block/zram0/mm_stat; free -m | sed -n 1,3p; ls /etc/systemd/system/uke-zram.service.d 2>&1; swapon --show' ;;
apply) bash "$0" comprobar >/dev/null || exit 1
	S "[ -s /$U ] && cp -a /$U /$U.bak-\$(date +%Y%m%d-%H%M%S); echo backup hecho"
	tar -C "$HERE/root" --owner=0 --group=0 --numeric-owner -cf - $U $D | S "tar -x -C / && chmod 755 /$U && systemctl daemon-reload; sync; systemctl show uke-zram.service -p Environment; echo 'efecto en el proximo arranque (o: $0 ahora)'" ;;
ahora) S 'set -e; u=$(free -m | awk "/Swap/{print \$3}"); a=$(free -m | awk "/Mem/{print \$7}")
	echo "swap usado ${u} MiB, disponible ${a} MiB"; [ "$u" -lt 300 ] && [ "$a" -gt 2500 ] || { echo "ABORTADO: swap usado >= 300 MiB o disponible <= 2500 MiB (swapoff traeria todo a RAM)"; exit 2; }
	systemctl restart uke-zram.service; sync; zramctl; cat /sys/block/zram0/mem_limit; free -m | sed -n 1,3p' ;;
revert) S "rm -f /$D; rmdir /etc/systemd/system/uke-zram.service.d 2>/dev/null; systemctl daemon-reload; sync; echo revertido: 4 GiB en el proximo arranque" ;;
estado) S 'zramctl; echo "mem_limit=$(cat /sys/block/zram0/mem_limit)"; cat /sys/block/zram0/mm_stat; swapon --show; systemctl show uke-zram.service -p Environment' ;;
*) echo "uso: $0 comprobar | apply | ahora | revert | estado"; exit 2 ;;
esac
