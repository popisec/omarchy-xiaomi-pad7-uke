#!/bin/bash
# build.sh — compila uke_icc_sync.ko contra el árbol que corre (optim-ouke6/build9 = v8c, -ouke8). 26-oct-2026.
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
KB=${KB:-$R/capas/0-kernel/pokes/optim-ouke6/build9}; REL=$(cat "$KB/include/config/kernel.release")
S=$(mktemp -d); trap 'rm -rf "$S"' EXIT; cp "$HERE"/src/* "$S/"
env -u MAKEFLAGS -u MFLAGS -u MAKELEVEL MAKE=/usr/bin/make ARCH=arm64 LLVM=1 /usr/bin/make -C "$KB" M="$S" modules > "$S/make.log" 2>&1 || { cat "$S/make.log"; exit 1; }
[ -s "$S/uke_icc_sync.ko" ] || { echo "no se genero el .ko (make no-op?)"; exit 1; }
grep -Ei 'warning|error' "$S/make.log" | grep -v 'compiler differs' && { echo "avisos"; exit 1; } || true
mkdir -p "$HERE/out"; cp "$S/uke_icc_sync.ko" "$HERE/out/"
[ "$(modinfo -F vermagic "$HERE/out/uke_icc_sync.ko" | cut -d' ' -f1)" = "$REL" ] || { echo "vermagic != $REL"; exit 1; }
echo "vermagic $(modinfo -F vermagic "$HERE/out/uke_icc_sync.ko")"; sha256sum "$HERE/out/uke_icc_sync.ko"
