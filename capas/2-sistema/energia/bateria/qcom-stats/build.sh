#!/bin/bash
# build.sh — compila uke_qcom_stats.ko (qcom_stats.c de linux-7.2.9 + compatible "qcom,rpmh-stats-v4" del DT de la uke) contra el arbol ouke5. 22-oct-2026.
# Motivo: el modulo del kernel no reconoce el nodo sram@c3f0000 del DT de Xiaomi (compatible de Android) y no da /sys/kernel/debug/qcom_stats.
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
KB=${KB:-$R/capas/0-kernel/pokes/senemos-ouke5/build}; REL=$(cat "$KB/include/config/kernel.release")
S=$(mktemp -d); trap 'rm -rf "$S"' EXIT; cp "$HERE"/src/* "$S/"
env -u MAKEFLAGS -u MFLAGS -u MAKELEVEL MAKE=/usr/bin/make ARCH=arm64 LLVM=1 /usr/bin/make -C "$KB" M="$S" modules > "$S/make.log" 2>&1 || { cat "$S/make.log"; exit 1; }
[ -s "$S/uke_qcom_stats.ko" ] || { echo "no se genero el .ko (make no-op?)"; exit 1; }
grep -Ei 'warning|error' "$S/make.log" | grep -v 'Entering\|Leaving\|se entra\|se sale' && { echo "avisos"; exit 1; } || true
mkdir -p "$HERE/out"; cp "$S/uke_qcom_stats.ko" "$HERE/out/"
[ "$(modinfo -F vermagic "$HERE/out/uke_qcom_stats.ko" | cut -d' ' -f1)" = "$REL" ] || { echo "vermagic != $REL"; exit 1; }
echo "vermagic $(modinfo -F vermagic "$HERE/out/uke_qcom_stats.ko") alias: $(modinfo -F alias "$HERE/out/uke_qcom_stats.ko" | grep -c v4)"; sha256sum "$HERE/out/uke_qcom_stats.ko"
