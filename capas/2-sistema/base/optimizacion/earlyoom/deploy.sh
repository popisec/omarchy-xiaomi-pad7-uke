#!/bin/bash
# earlyoom en la uke (23-oct-2026). comprobar | apply | revert | revert-ultimo | status. Requiere `pacman -S earlyoom` hecho (turno de sistema).
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout 60 ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
# comprobar: solo lectura. Local: sintaxis del EARLYOOM_ARGS (sin comillas ni espacios dentro de las regex, regex validas) y bash -n. Remoto: diff con lo instalado.
# revert-ultimo: vuelve a la version que habia justo ANTES del ultimo apply (/etc/default/earlyoom.prev); revert vuelve a la del paquete (.orig).
case "${1:-}" in
comprobar) bash -n "$0" || exit 1
	( . "$HERE/root/etc/default/earlyoom" && python3 - "$EARLYOOM_ARGS" <<'PY'
import re,sys
a=sys.argv[1].split(' ')
assert '' not in a and not any('"' in x or "'" in x for x in a), 'comillas o espacios dobles'
for i,x in enumerate(a):
    if x in ('--prefer','--avoid'): re.compile(a[i+1]); print(x, 'OK', a[i+1][:60]+'...')
print('args:', ' '.join(a[:6]))
PY
	) || exit 1
	S 'diff <(cat /etc/default/earlyoom) - >/dev/null' < "$HERE/root/etc/default/earlyoom" && echo "remoto: ya igual que el repo" || echo "remoto: DIFIERE del repo (esperado antes de apply)"
	S 'systemctl is-active earlyoom; pgrep -a earlyoom' ;;
apply) S 'command -v earlyoom >/dev/null' || { echo "ABORTADO: earlyoom no instalado"; exit 2; }
	S '[ -f /etc/default/earlyoom.orig ] || cp -a /etc/default/earlyoom /etc/default/earlyoom.orig'
	S 'cmp -s /etc/default/earlyoom /dev/stdin || cp -a /etc/default/earlyoom /etc/default/earlyoom.prev' < "$HERE/root/etc/default/earlyoom"
	S 'cat > /etc/default/earlyoom' < "$HERE/root/etc/default/earlyoom"
	S 'systemctl enable earlyoom.service && systemctl restart earlyoom.service; sync; sleep 2; systemctl is-active earlyoom; journalctl -u earlyoom -n 12 --no-pager -o cat' ;;
revert) S 'systemctl disable --now earlyoom.service; [ -f /etc/default/earlyoom.orig ] && mv /etc/default/earlyoom.orig /etc/default/earlyoom; sync; echo "revertido (para quitar el paquete: pacman -R earlyoom)"' ;;
revert-ultimo) S '[ -f /etc/default/earlyoom.prev ] || { echo "no hay .prev"; exit 1; }; cp -a /etc/default/earlyoom.prev /etc/default/earlyoom && systemctl restart earlyoom.service; sync; systemctl is-active earlyoom; echo revertido al estado previo al ultimo apply'  ;;
status) S 'systemctl is-active earlyoom; journalctl -u earlyoom -n 12 --no-pager -o cat' ;;
*) echo "uso: $0 comprobar|apply|revert|revert-ultimo|status"; exit 2 ;;
esac
