#!/bin/bash
# deploy.sh — backoff de los reintentos `bluetoothctl connect` de uke-lapiz (1-nov-2026).  comprobar | apply | revert
#   comprobar  SOLO LECTURA: aplica el parche a una copia temporal, pasa py_compile + pruebas, y compara con lo que hay en la tablet (diff, sha256).
#   apply      copia de seguridad en /root/bt-lapiz-reintentos-bak-<fecha>/ y instala la copia parcheada. NO reinicia uke-lapiz (lo decide el dueno).
#   revert     restaura la ultima copia de seguridad (o el original del repo si no hay). NO reinicia uke-lapiz.
# Pide turno `sistema` antes de `apply`/`revert` (regla 1). No toca BlueZ, ni la confianza (Trusted) del lapiz, ni /etc/bluetooth.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout "${T:-60}" ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
SRC=$R/capas/2-sistema/entrada/lapiz/uke_lapiz_ble.py
DST=/usr/local/share/uke/lapiz/uke_lapiz_ble.py
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

construir() {   # copia parcheada en $TMP + gates
	cp "$SRC" "$TMP/uke_lapiz_ble.py" && patch -p0 -s "$TMP/uke_lapiz_ble.py" < "$HERE/uke_lapiz_ble-backoff.patch" || { echo "FALLO: el parche no aplica sobre $SRC"; return 1; }
	python3 -m py_compile "$TMP/uke_lapiz_ble.py" || return 1
	( cd "$HERE" && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TMP:$R/capas/2-sistema/entrada/lapiz" python3 -W error -m unittest test_backoff ) || return 1
	( cd "$R/capas/2-sistema/entrada/lapiz" && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TMP:." python3 -W error -m unittest test_uke_lapiz_ble ) || return 1
	echo "original (repo): $(sha256sum "$SRC" | cut -c1-16)   parcheado: $(sha256sum "$TMP/uke_lapiz_ble.py" | cut -c1-16)"
}

case "${1:-}" in
comprobar)
	construir || exit 1
	echo "== tablet: $DST"
	REM=$(S "sha256sum $DST | cut -d' ' -f1") || { echo "sin acceso a la tablet"; exit 1; }
	echo "tablet: ${REM:0:16}"
	if [ "$REM" = "$(sha256sum "$SRC" | cut -d' ' -f1)" ]; then echo "la tablet tiene el ORIGINAL: apply instalaria el backoff"
	elif [ "$REM" = "$(sha256sum "$TMP/uke_lapiz_ble.py" | cut -d' ' -f1)" ]; then echo "la tablet YA tiene el parche"
	else echo "AVISO: la tablet tiene OTRA version; apply se negara"; fi
	S "cat $DST" | diff -u - "$TMP/uke_lapiz_ble.py" | head -60
	S "systemctl is-active uke-lapiz; ls -d /root/bt-lapiz-reintentos-bak-* 2>/dev/null" ;;
apply)
	construir || exit 1
	REM=$(S "sha256sum $DST | cut -d' ' -f1") || exit 1
	[ "$REM" = "$(sha256sum "$SRC" | cut -d' ' -f1)" ] || { echo "la tablet no tiene el original del repo (sha $REM): no se toca"; exit 1; }
	D=/root/bt-lapiz-reintentos-bak-$(date +%Y%m%d-%H%M%S)
	S "mkdir -p $D && cp -a $DST $D/ && sha256sum $D/uke_lapiz_ble.py" || exit 1
	S "cat > $DST.new && chmod 644 $DST.new && python3 -m py_compile $DST.new && mv $DST.new $DST && rm -rf /usr/local/share/uke/lapiz/__pycache__/uke_lapiz_ble*.pyc && sha256sum $DST" < "$TMP/uke_lapiz_ble.py"
	echo "instalado. Copia en $D. Para activarlo: systemctl restart uke-lapiz (con el lapiz FUERA de uso: corta ~2 s la conexion)." ;;
revert)
	D=$(S "ls -d /root/bt-lapiz-reintentos-bak-* 2>/dev/null | tail -1")
	if [ -n "$D" ]; then S "cp -a $D/uke_lapiz_ble.py $DST && sha256sum $DST"
	else S "cat > $DST" < "$SRC" && S "sha256sum $DST"; fi
	echo "revertido (sha del original: $(sha256sum "$SRC" | cut -c1-64)). Reinicia uke-lapiz para activarlo." ;;
*) echo "uso: $0 comprobar|apply|revert"; exit 2 ;;
esac
