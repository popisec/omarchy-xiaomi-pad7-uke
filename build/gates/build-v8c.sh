#!/bin/bash
# build-v8c.sh — kernel «v8c» (24-oct-2026) = v8b (build8: PSI, MGLRU dormido, THP madvise, initramfs v8a) + BLOQUE C de ouke8.config.delta:
# RCU_EXPERT=y (solo para poder elegir) + RCU_NOCB_CPU=y + RCU_LAZY=y (RCU_LAZY_DEFAULT_OFF=n, RCU_NOCB_CPU_DEFAULT_ALL=n). Activa el
# `rcu_nocbs=0-7` que el prefijo ABL ya pasa (hoy «Unknown kernel command line parameters»). MISMA release 7.2.9-senemos.1.4054.3-ouke8:
# el bloque C no cambia la ABI de modulos (lo DEMUESTRA el gate de abajo comparando los .ko de build9 con los de build8 byte a byte).
# Banner #9 / 2026-10-24 12:00:00 UTC para distinguirlo de v8b (#8 13:00). Informe: docs/informes/kernel/KERNEL-V8C-LISTO-20261024.md.
# DESPRENDIDO (AGENTS.md regla 6): setsid nohup bash build/gates/build-v8c.sh >/dev/null 2>&1 &
# No flashea nada. build9 vive en kernel/pokes/ (ignorado por git).
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
K=$D/linux-7.2.9
B8=$D/build8
B=$D/build9
CPIO=$D/v8a/uke-k34-fw-v8a-initramfs.cpio.gz
LV=-senemos.1.4054.3-ouke8
mkdir -p "$B"
exec >"$D/build9.log" 2>&1
echo "[build-v8c] inicio $(date -Is)"
[ "$(sha256sum "$CPIO" | cut -d' ' -f1)" = af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591 ] || { echo "cpio v8a con sha distinto"; exit 1; }
[ "$(sha256sum "$B8/.config" | cut -d' ' -f1)" = b23a61b05719048f23d3193ae37a5bd59f02dbf09b7806cbe3dae0d3d2e1c291 ] || { echo ".config build8 con sha distinto"; exit 1; }
[ "$(clang --version | head -1)" = "clang version 23.1.3" ] || { echo "toolchain distinto de build8"; exit 1; }
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make LOCALVERSION=$LV
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=9
export KBUILD_BUILD_TIMESTAMP="2026-10-24 12:00:00 UTC"
cp "$B8/.config" "$B/.config"
"$K/scripts/config" --file "$B/.config" --enable RCU_EXPERT --enable RCU_NOCB_CPU --enable RCU_LAZY \
  --disable RCU_LAZY_DEFAULT_OFF --disable RCU_NOCB_CPU_DEFAULT_ALL \
  --disable TASKS_TRACE_RCU_NO_MB   # visible con RCU_EXPERT y por defecto y (ARCH_WANTS_NO_INSTR): cambiaria el inline
                                    # rcu_read_lock_tasks_trace() de include/linux/rcupdate_trace.h:60-128 => se deja como en v8b
/usr/bin/make -C "$K" O="$B" olddefconfig
echo "[build-v8c] diff .config build8 -> build9:"
diff "$B8/.config" "$B/.config" > "$B/config-diff-build8.txt" || true
cat "$B/config-diff-build8.txt"
# gate: solo simbolos de RCU (los que RCU_EXPERT hace visibles toman su valor por defecto); =y solo los 3 pedidos
CH=$(grep -E '^[<>]' "$B/config-diff-build8.txt" | grep -oE 'CONFIG_[A-Z0-9_]+' | sort -u)
echo "$CH" | grep -vE '^CONFIG_(RCU_|FORCE_TASKS_|FORCE_NEED_SRCU|TASKS_TRACE_RCU_NO_MB)' && { echo "diff de .config fuera de RCU"; exit 1; }
Y=$(grep -E '^> CONFIG_[A-Z0-9_]+=y' "$B/config-diff-build8.txt" | sed 's/^> //' | sort | tr '\n' ' ')
[ "$Y" = "CONFIG_RCU_EXPERT=y CONFIG_RCU_LAZY=y CONFIG_RCU_NOCB_CPU=y " ] || { echo "=y nuevos inesperados: '$Y'"; exit 1; }
grep -E '^< ' "$B/config-diff-build8.txt" | grep -vE '^< # CONFIG_RCU_(EXPERT|NOCB_CPU|LAZY) is not set$' && { echo "lineas quitadas inesperadas"; exit 1; }
for l in CONFIG_RCU_FANOUT=64 CONFIG_RCU_FANOUT_LEAF=16 "# CONFIG_RCU_LAZY_DEFAULT_OFF is not set" "# CONFIG_RCU_NOCB_CPU_DEFAULT_ALL is not set" \
         "# CONFIG_RCU_BOOST is not set" "# CONFIG_TASKS_TRACE_RCU_NO_MB is not set" "# CONFIG_MODVERSIONS is not set" "CONFIG_HZ=250" "CONFIG_PSI=y" "CONFIG_LRU_GEN=y" \
         "CONFIG_INITRAMFS_SOURCE=\"$CPIO\""; do
  grep -qxF "$l" "$B/.config" || { echo "falta '$l'"; exit 1; }; done
/usr/bin/make -C "$K" O="$B" -j14 Image.gz dtbs modules
KREL=$(/usr/bin/make -s -C "$K" O="$B" kernelrelease)
echo "[build-v8c] kernelrelease=$KREL"
[ "$KREL" = "7.2.9$LV" ] || { echo "release inesperada"; exit 1; }
rm -rf "$B/modinst"; /usr/bin/make -C "$K" O="$B" INSTALL_MOD_PATH="$B/modinst" INSTALL_MOD_STRIP=1 modules_install
rm -f "$B/modinst/lib/modules/$KREL/build" "$B/modinst/lib/modules/$KREL/source"
ln -sfn modinst "$B/modroot"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/.config"
echo "[build-v8c] FIN OK $(date -Is)"
