#!/bin/bash
# deploy.sh — freno termico provisional (28-oct-2026).  apply | revert | estado
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout "${T:-60}" ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
case "${1:-}" in
apply) python3 -m py_compile "$HERE/root/usr/local/bin/uke-termico" && rm -rf "$HERE/root/usr/local/bin/__pycache__" || exit 1
	tar -C "$HERE/root" --owner=0 --group=0 --numeric-owner -cf - . | S "tar -x -C / && chmod 755 /usr/local/bin/uke-termico && systemctl daemon-reload && systemctl enable --now uke-termico.service && sleep 2 && systemctl is-active uke-termico && sha256sum /usr/local/bin/uke-termico && journalctl -u uke-termico -n 3 --no-pager -o cat"
	sha256sum "$HERE/root/usr/local/bin/uke-termico" ;;
revert) S "systemctl disable --now uke-termico.service; rm -f /usr/local/bin/uke-termico /etc/systemd/system/uke-termico.service; systemctl daemon-reload; grep -H . /sys/class/thermal/cooling_device[012]/cur_state" ;;
estado) S "systemctl is-active uke-termico; grep -H . /sys/class/thermal/cooling_device[012]/{type,cur_state}; journalctl -u uke-termico -n 10 --no-pager -o short" ;;
*) echo "uso: $0 apply|revert|estado"; exit 2 ;;
esac
