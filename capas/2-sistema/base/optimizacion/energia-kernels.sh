#!/bin/bash
# H4 de #678: copia (SOLO LECTURA) /var/log/uke-bateria de la tablet y compara el consumo de v8b y v8c con energia-kernels.py.
# Uso: energia-kernels.sh [args de energia-kernels.py, p. ej. --corte "2026-10-24 02:54"]
set -eu
R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel); K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@uke}
D=$(mktemp -d)
ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=8 "$H" 'tar -C /var/log/uke-bateria -cf - .' | tar -C "$D" -xf -
python3 "$(dirname "$0")/energia-kernels.py" "$D" "$@"
rm -rf "$D"
