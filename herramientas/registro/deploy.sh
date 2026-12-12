#!/bin/bash
# deploy.sh — registro largo de la tablet (27-oct-2026).  check | apply | revert | estado | traer [nombre]
# apply: instala /usr/local/bin/uke-registro y uke-registro.service (NO inicia ningun experimento: eso es
#        «uke-registro iniciar [nombre]» en la tablet, con turno sistema).
# traer: copia /var/log/uke-registro/<nombre>.tar (o el experimento activo, en vivo) a archivo/registro/ en el PC.
# revert: para el experimento si lo hay (deja el .tar), borra el binario y el servicio. Conserva /var/log/uke-registro.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout "${T:-120}" ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
case "${1:-}" in
check) python3 -m py_compile "$HERE/root/usr/local/bin/uke-registro" && rm -rf "$HERE"/root/usr/local/bin/__pycache__
	python3 -m py_compile "$HERE/analiza-registro.py" && rm -rf "$HERE"/__pycache__ && echo "CHECK OK" ;;
apply) bash "$0" check || exit 1
	tar -C "$HERE/root" --owner=0 --group=0 --numeric-owner -cf - . | S "tar -x -C / && chmod 755 /usr/local/bin/uke-registro && systemctl daemon-reload && sha256sum /usr/local/bin/uke-registro"
	sha256sum "$HERE/root/usr/local/bin/uke-registro" ;;
revert) S "[ -e /var/lib/uke-registro/activo ] && /usr/local/bin/uke-registro parar; systemctl disable --now uke-registro.service 2>/dev/null
	rm -f /usr/local/bin/uke-registro /etc/systemd/system/uke-registro.service /etc/systemd/journald.conf.d/uke-registro.conf; systemctl daemon-reload; sync; echo revertido" ;;
estado) S "/usr/local/bin/uke-registro estado" ;;
traer) mkdir -p "$R/archivo/registro"
	if [ -n "${2:-}" ]; then S "cat /var/log/uke-registro/$2.tar" > "$R/archivo/registro/$2.tar"
	else n=$(S "python3 -c 'import json;print(json.load(open(\"/var/lib/uke-registro/activo\"))[\"nombre\"])'") || exit 1
		S "tar -C /var/log/uke-registro -cf - $n" > "$R/archivo/registro/$n-vivo.tar"; fi
	ls -la "$R/archivo/registro/" ;;
*) echo "uso: $0 check|apply|revert|estado|traer [nombre]"; exit 2 ;;
esac
