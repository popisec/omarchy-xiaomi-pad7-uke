#!/bin/bash
# build-senemos-v3.sh — 17-oct-2026 (noche). Build ouke3 = ouke2 + CONFIG_SM_GPUCC_CLIFFS=y
# (deltas-omarchy-v3.sh; informe docs/informes/pantalla-gpu/GPU-SENEMOS-20261017.md) + MODULOS:
#   Image.gz + dtbs + modules, luego modules_install -> senemos-build/modroot y el tarball
#   senemos-build/modules-<release>.tar.zst (+ .sha256). DESPRENDIDO (regla 6: setsid nohup,
#   MAKE/ARCH explicitos). Uso:
#     bash deltas-omarchy-v3.sh   # antes, una vez
#     setsid nohup bash build-senemos-v3.sh > /dev/null 2>&1 &   (log en archivo/logs/build-senemos-v3.log)
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
K=$R/kernel/pokes/senemos-7.2.9/linux-7.2.9
B=$R/kernel/pokes/senemos-build
LOG=$R/archivo/logs/build-senemos-v3.log
LV=-senemos.1.4054.3-ouke3
REL=7.2.9$LV
JOBS=${JOBS:-12}
mkdir -p "$(dirname "$LOG")"
exec >"$LOG" 2>&1
echo "[build-senemos-v3] inicio $(date -Is) jobs=$JOBS clang=$(clang --version | head -1)"
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=3
export KBUILD_BUILD_TIMESTAMP="2026-10-17 23:45:00 UTC"
cmp "$B/.config" "$B/config-senemos-ouke3" || { echo "[build-senemos-v3] .config != config-senemos-ouke3"; exit 1; }
TC='^[<>] CONFIG_(CC_VERSION_TEXT|CLANG_VERSION|AS_VERSION|LLD_VERSION|RUSTC_VERSION|RUSTC_LLVM_VERSION)='   # toolchain 23.1.1 -> 23.1.3
D=$(diff "$B/config-senemos-ouke2" "$B/config-senemos-ouke3" | grep -E '^[<>]' | grep -vE "$TC" || true)
[ "$D" = "$(printf '< CONFIG_SM_GPUCC_CLIFFS=m\n> CONFIG_SM_GPUCC_CLIFFS=y')" ] || { echo "[build-senemos-v3] ouke3 difiere de ouke2 en algo mas que SM_GPUCC_CLIFFS"; exit 1; }
/usr/bin/make -C "$K" O="$B" LOCALVERSION="$LV" olddefconfig
cmp "$B/.config" "$B/config-senemos-ouke3" || { echo "[build-senemos-v3] olddefconfig cambio la config"; exit 1; }
/usr/bin/make -C "$K" O="$B" LOCALVERSION="$LV" -j"$JOBS" Image.gz dtbs
KREL=$(/usr/bin/make -s -C "$K" O="$B" LOCALVERSION="$LV" kernelrelease)
echo "[build-senemos-v3] kernelrelease=$KREL"
[ "$KREL" = "$REL" ] || { echo "[build-senemos-v3] kernelrelease inesperado"; exit 1; }
ls -la "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/.config"
echo "[build-senemos-v3] Image.gz listo $(date -Is); empiezan los modulos"
/usr/bin/make -C "$K" O="$B" LOCALVERSION="$LV" -j"$JOBS" modules
echo "[build-senemos-v3] modulos compilados $(date -Is): $(find "$B" -name '*.ko' | wc -l) .ko"
rm -rf "$B/modroot"
/usr/bin/make -C "$K" O="$B" LOCALVERSION="$LV" modules_install INSTALL_MOD_PATH="$B/modroot"
# 'build' y 'source' apuntan al arbol del PC: fuera del paquete para la tablet
rm -f "$B/modroot/lib/modules/$REL/build" "$B/modroot/lib/modules/$REL/source"
ls "$B/modroot/lib/modules/"
[ -d "$B/modroot/lib/modules/$REL" ] || { echo "[build-senemos-v3] no hay lib/modules/$REL"; exit 1; }
depmod -b "$B/modroot" -a "$REL" -F "$B/System.map"   # idempotente; deja modules.dep/alias/symbols
TB="$B/modules-$REL.tar.zst"
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-10-17 23:45:00 UTC' \
    -C "$B/modroot" -cf - lib/modules | zstd -19 -T0 -q -f -o "$TB"
( cd "$B" && sha256sum "$(basename "$TB")" > "$(basename "$TB").sha256" )
echo "[build-senemos-v3] tarball: $(ls -la "$TB")"
cat "$TB.sha256"
echo "[build-senemos-v3] FIN OK $(date -Is)"
