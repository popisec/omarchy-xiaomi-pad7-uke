#!/bin/bash
# build-senemos.sh — 17-oct-2026. Compila el arbol senemos .4054 reproducido (reproducir-arbol.sh)
# + deltas-omarchy.sh con el clang/LLVM del PC, DESPRENDIDO (regla 6: setsid nohup, MAKE/ARCH explicitos).
# Objetivos: Image(.gz) + dtbs. Modulos NO (no se instalan en nuestro rootfs).
# Uso: setsid nohup bash build-senemos.sh > /dev/null 2>&1 &   (log en archivo/logs/build-senemos.log)
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
K=$R/kernel/pokes/senemos-7.2.9/linux-7.2.9
B=$R/kernel/pokes/senemos-build
LOG=$R/archivo/logs/build-senemos.log
LV=-senemos.1.4054.3-ouke1
JOBS=${JOBS:-8}
mkdir -p "$(dirname "$LOG")"
exec >"$LOG" 2>&1
echo "[build-senemos] inicio $(date -Is) jobs=$JOBS clang=$(clang --version | head -1)"
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP="2026-10-17 18:00:00 UTC"
cmp "$B/.config" "$B/config-senemos-ouke1" || { echo "[build-senemos] .config != config-senemos-ouke1"; exit 1; }
/usr/bin/make -C "$K" O="$B" LOCALVERSION="$LV" olddefconfig
cmp "$B/.config" "$B/config-senemos-ouke1" || { echo "[build-senemos] olddefconfig cambio la config"; exit 1; }
/usr/bin/make -C "$K" O="$B" LOCALVERSION="$LV" -j"$JOBS" Image.gz dtbs
KREL=$(/usr/bin/make -s -C "$K" O="$B" LOCALVERSION="$LV" kernelrelease)
echo "[build-senemos] kernelrelease=$KREL"
[ "$KREL" = "7.2.9$LV" ] || { echo "[build-senemos] kernelrelease inesperado"; exit 1; }
ls -la "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/arch/arm64/boot/dts/qcom/sm7675-xiaomi-uke.dtb"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/arch/arm64/boot/dts/qcom/sm7675-xiaomi-uke.dtb" "$B/.config"
echo "[build-senemos] FIN OK $(date -Is)"
