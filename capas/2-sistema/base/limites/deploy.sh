#!/bin/bash
# deploy.sh — limites de user-0.slice (28-oct-2026).  apply | revert | estado
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KEY=${UKE_KEY:-$R/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@uke}
S() { timeout "${T:-60}" ssh -i "$KEY" -o BatchMode=yes "$HOST" "$@"; }
F=etc/systemd/system/user-0.slice.d/50-uke-limites.conf
case "${1:-}" in
apply) S "install -d -m755 /etc/systemd/system/user-0.slice.d && cat > /$F && systemctl daemon-reload && sha256sum /$F" < "$HERE/root/$F"
	sha256sum "$HERE/root/$F"; bash "$0" estado ;;
revert) S "rm -f /$F && systemctl daemon-reload && echo revertido" ;;
estado) S "systemctl show user-0.slice -p MemoryHigh -p MemoryMax -p CPUQuotaPerSecUSec -p MemoryCurrent" ;;
*) echo "uso: $0 apply|revert|estado"; exit 2 ;;
esac
