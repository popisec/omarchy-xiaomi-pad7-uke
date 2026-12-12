#!/bin/bash
# compare-abi-v8c-fs19xx.sh — 24-oct-2026: explica la UNICA diferencia de compare-abi-v8c.sh (uke_fs19xx.ko). El tarball v8b (23-oct 04:24)
# se compilo con uke_fs19xx.c de cc03982; el 23-oct 14:40 el fuente cambio (8f5a796: parametro uke_fs_rx_dup). Para separar «fuente
# distinto» de «ABI distinta» se compila el MISMO fuente contra build8 y contra build9:
#   (a) fuente de cc03982 contra build9  ==  .ko del tarball (sha 4c4c9450…)  => ABI igual para este modulo
#   (b) fuente actual (HEAD/arbol) contra build8 y contra build9: iguales entre si (lo que se instale despues vale para v8c)
# Solo PC; temporales en mktemp (se borran). Anade su resultado a build9/ABI-v8c.txt.
set -uo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
F=deploy/audio/fs19xx
WANT_TB=4c4c945033261d905507bd74e2dd4e600dcb9511bfef64defe444ccaff5a65ed   # extra/uke_fs19xx.ko del tarball v8b (d05d3708)
mk() {  # mk <KB> <dir con uke_fs19xx.c y Kbuild>  -> imprime sha del .ko
  env -u MAKEFLAGS -u MFLAGS -u MAKELEVEL MAKE=/usr/bin/make ARCH=arm64 LLVM=1 /usr/bin/make -C "$1" M="$2" modules > "$2/make.log" 2>&1 || { tail -5 "$2/make.log"; return 1; }
  sha256sum "$2/uke_fs19xx.ko" | cut -d' ' -f1
}
cd "$R" || exit 1
S1=$(mktemp -d); S2=$(mktemp -d); S3=$(mktemp -d); trap 'rm -rf "$S1" "$S2" "$S3"' EXIT
git show cc03982:$F/uke_fs19xx.c > "$S1/uke_fs19xx.c"; git show cc03982:$F/Kbuild > "$S1/Kbuild"
cp $F/uke_fs19xx.c $F/Kbuild "$S2/"; cp $F/uke_fs19xx.c $F/Kbuild "$S3/"
a=$(mk "$D/build9" "$S1"); b8=$(mk "$D/build8" "$S2"); b9=$(mk "$D/build9" "$S3")
{
echo "== fs19xx (compare-abi-v8c-fs19xx.sh $(date -Is))"
echo "  (a) fuente cc03982 contra build9: $a  (tarball v8b: $WANT_TB) => $([ "$a" = "$WANT_TB" ] && echo IGUAL || echo DISTINTO)"
echo "  (b) fuente actual ($(git log -1 --format=%h -- $F/uke_fs19xx.c), sha fuente $(sha256sum $F/uke_fs19xx.c | cut -c1-16)) build8: $b8 / build9: $b9 => $([ -n "$b8" ] && [ "$b8" = "$b9" ] && echo IGUAL || echo DISTINTO)"
if [ "$a" = "$WANT_TB" ] && [ -n "$b8" ] && [ "$b8" = "$b9" ]; then
  echo "RESULTADO FS19XX: la diferencia es de FUENTE (8f5a796), no de ABI: mismo fuente => mismo .ko con build8 y build9"
else echo "RESULTADO FS19XX: NO explicado"; fi
} | if [ "${1:-}" = --stdout ]; then cat; else tee -a "$D/build9/ABI-v8c.txt"; fi   # --stdout: lo llama compare-abi-v8c.sh
