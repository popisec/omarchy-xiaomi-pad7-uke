#!/bin/bash
# build-v8d.sh — kernel «v8d» (27-oct-2026) = v8c (build9) + candidatos de KERNEL-V8D-CANDIDATOS-20261025.md:
#   Landlock (LSM="landlock,selinux,bpf", lo pide localsearch), PREEMPT_DYNAMIC (por defecto sigue «full»; permite preempt= en cmdline),
#   NR_CPUS 512->16 y NUMA=n (un solo nodo), ZRAM_MULTI_COMP; + parche icc_core.uke_sync_nodrv (deploy/optimizacion/kernel/v8d-parches/0001,
#   por defecto 0 = mismo comportamiento que v8c). LOG_BUF_SHIFT NO: el sufijo del ABL pasa log_buf_len=2M despues del nuestro y gana (dmesg 27-oct).
# Cambia la ABI de modulos (NUMA/NR_CPUS/PREEMPT_DYNAMIC) => RELEASE NUEVA -ouke9, todos los .ko recompilados.
# Toolchain: clang 23.1.4 (build9 era 23.1.3; da igual porque se recompila todo).
# Banner #10 / 2026-10-27 12:00:00 UTC. Informe: docs/informes/kernel/KERNEL-V8D-LISTO-20261027.md.
# DESPRENDIDO (AGENTS.md regla 6): setsid nohup bash build/gates/build-v8d.sh >/dev/null 2>&1 &
# No flashea nada. build10 vive en kernel/pokes/ (ignorado por git).
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
K=$D/linux-7.2.9-v8d
B9=$D/build9
B=$D/build10
CPIO=$D/v8a/uke-k34-fw-v8a-initramfs.cpio.gz
LV=-senemos.1.4054.3-ouke9
PATCH=$R/deploy/optimizacion/kernel/v8d-parches/0001-icc-uke-sync-nodrv.patch
mkdir -p "$B"
exec >"$D/build10.log" 2>&1
echo "[build-v8d] inicio $(date -Is)"
[ "$(sha256sum "$CPIO" | cut -d' ' -f1)" = af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591 ] || { echo "cpio v8a con sha distinto"; exit 1; }
[ "$(sha256sum "$B9/.config" | cut -d' ' -f1)" = 54f6731fa5b206e6834ad53be138c4a00c21fd75f41d6575971613c9c174f896 ] || { echo ".config build9 con sha distinto"; exit 1; }
[ "$(clang --version | head -1)" = "clang version 23.1.4" ] || { echo "toolchain distinto del previsto"; exit 1; }
# el arbol v8d = arbol v8c + solo el parche icc
diff -u "$D/linux-7.2.9/drivers/interconnect/core.c" "$K/drivers/interconnect/core.c" | tail -n +3 > "$B/patch-check.txt" || true
tail -n +3 "$PATCH" | cmp - "$B/patch-check.txt" || { echo "core.c de v8d != v8c + parche 0001"; exit 1; }
diff -rq -x core.c "$D/linux-7.2.9/drivers/interconnect" "$K/drivers/interconnect" || { echo "drivers/interconnect difiere fuera de core.c"; exit 1; }
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make LOCALVERSION=$LV
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=10
export KBUILD_BUILD_TIMESTAMP="2026-10-27 12:00:00 UTC"
cp "$B9/.config" "$B/.config"
"$K/scripts/config" --file "$B/.config" --enable SECURITY_LANDLOCK --set-str LSM "landlock,selinux,bpf" --enable PREEMPT_DYNAMIC \
  --set-val NR_CPUS 16 --disable NUMA --enable ZRAM_MULTI_COMP
/usr/bin/make -C "$K" O="$B" olddefconfig
diff "$B9/.config" "$B/.config" > "$B/config-diff-build9.txt" || true
cat "$B/config-diff-build9.txt"
# gate: el diff es EXACTAMENTE el revisado a mano el 27-oct (build/gates/v8d-config-diff-esperado.txt)
cmp "$B/config-diff-build9.txt" "$R/build/gates/v8d-config-diff-esperado.txt" || { echo "diff de .config distinto del revisado"; exit 1; }
for l in CONFIG_PREEMPT=y CONFIG_PREEMPT_DYNAMIC=y CONFIG_HZ=250 CONFIG_RCU_LAZY=y CONFIG_RCU_NOCB_CPU=y "# CONFIG_MODVERSIONS is not set" \
         CONFIG_SECURITY_LANDLOCK=y CONFIG_NR_CPUS=16 "# CONFIG_NUMA is not set" CONFIG_ZRAM_MULTI_COMP=y; do
  grep -qxF "$l" "$B/.config" || { echo "falta '$l'"; exit 1; }; done
/usr/bin/make -C "$K" O="$B" -j14 Image.gz dtbs modules
KREL=$(/usr/bin/make -s -C "$K" O="$B" kernelrelease)
echo "[build-v8d] kernelrelease=$KREL"
[ "$KREL" = "7.2.9$LV" ] || { echo "release inesperada"; exit 1; }
for s in icc_sync_state_apply uke_nodrv_list landlock_init; do grep -q " $s$" "$B/System.map" || { echo "System.map sin $s"; exit 1; }; done
rm -rf "$B/modinst"; /usr/bin/make -C "$K" O="$B" INSTALL_MOD_PATH="$B/modinst" INSTALL_MOD_STRIP=1 modules_install
rm -f "$B/modinst/lib/modules/$KREL/build" "$B/modinst/lib/modules/$KREL/source"
ln -sfn modinst "$B/modroot"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/.config"
echo "[build-v8d] FIN OK $(date -Is)"
