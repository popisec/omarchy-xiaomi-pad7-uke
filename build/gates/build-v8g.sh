#!/bin/bash
# build-v8g.sh — kernel «v8g» de PRUEBA (11-nov-2026), autorizado por el dueño aunque NO reproduzca v8e.
#
# Base: árbol reconstruido desde r3-work/dest + 0001/0002 (ver build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md)
# + 0046 (camera SMMU, deploy/camaras/patches) + overlay USB v2 regenerado (sin usb-psy-name)
# + K1 (build/gates/patches/v8g-k1-gem-unevictable.patch: GEM de msm no intercambiable mientras está en uso).
#
# Config: build11r/.config (la de v8e) + P3 LRU_GEN_ENABLED=y + P4 DAMON(VADDR/SYSFS) + P5 UCLAMP_TASK=y.
# SIN P1 (BTF/sched_ext): secundario para el cuello de memoria y encarece build/Image; queda para v8h si hace falta.
# Diff exacto en build/gates/v8g-config-diff-esperado.txt.
#
# RELEASE NUEVA 7.2.9-senemos.1.4054.3-ouke11 (UCLAMP_TASK cambia structs y MODVERSIONS está apagado: TODOS los .ko
# se recompilan). Banner #12 / 2026-11-11 12:00:00 UTC. Toolchain clang 23.1.4.
# DESPRENDIDO: setsid nohup bash build/gates/build-v8g.sh >/dev/null 2>&1 &
# No flashea nada.
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
K=$D/linux-7.2.9-v8g
B11=$D/build11r
B=$D/build12
CPIO=$R/build/kernel-pokes/optim-ouke6/v8a/uke-k34-fw-v8a-initramfs.cpio.gz
PATCH_K1=$R/build/gates/patches/v8g-k1-gem-unevictable.patch
LV=-senemos.1.4054.3-ouke11
mkdir -p "$B"
exec >"$D/build12.log" 2>&1
echo "[build-v8g] inicio $(date -Is)"

# --- gates de entrada -------------------------------------------------------
[ "$(sha256sum "$CPIO" | cut -d' ' -f1)" = af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591 ] || { echo "cpio v8a con sha distinto"; exit 1; }
[ "$(sha256sum "$B11/.config" | cut -d' ' -f1)" = a3d2a9c55e3373afa6db167d062d4605a41549522d4bbec886bfa3fb1446cb25 ] || { echo ".config base (v8e) con sha distinto"; exit 1; }
[ "$(clang --version | head -1)" = "clang version 23.1.4" ] || { echo "toolchain distinto del previsto"; exit 1; }
# K1 presente y con el patch aplicado tal cual
grep -q "gem_unevictable_max_mb" "$K/drivers/gpu/drm/msm/msm_gem.c" || { echo "K1 no esta en msm_gem.c"; exit 1; }
grep -q "bool unevictable;" "$K/drivers/gpu/drm/msm/msm_gem.h" || { echo "K1: falta el campo unevictable"; exit 1; }
# USB v2: el array embebido no lleva usb-psy-name
python3 - "$K/arch/arm64/kernel/uke-abl-overlays.h" <<'EOF' || exit 1
import re, sys
h = open(sys.argv[1]).read()
m = re.search(r'uke_usb_overlay\[\].*?\{(.*?)\};', h, re.S)
b = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-f]{2})', m.group(1)))
assert b'usb-psy-name' not in b, 'el overlay USB embebido aun lleva usb-psy-name'
assert b'dr_mode' in b and b'peripheral' in b, 'overlay USB sin dr_mode peripheral'
print('[build-v8g] overlay USB v2 OK (%d B, sin usb-psy-name)' % len(b))
EOF
# camera SMMU 0046
grep -q "camera ACTLR write did not stick" "$K/drivers/iommu/arm/arm-smmu/uke-display-smmu.c" || { echo "falta 0046 (camera ACTLR)"; exit 1; }
echo "[build-v8g] arbol: 0001+0002+0046+USB v2+K1"

# --- .config ---------------------------------------------------------------
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make LOCALVERSION=$LV
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=12
export KBUILD_BUILD_TIMESTAMP="2026-11-11 12:00:00 UTC"
cp "$B11/.config" "$B/.config"
"$K/scripts/config" --file "$B/.config" --enable LRU_GEN_ENABLED --enable UCLAMP_TASK \
  --enable DAMON --enable DAMON_VADDR --enable DAMON_SYSFS
/usr/bin/make -C "$K" O="$B" olddefconfig
diff "$B11/.config" "$B/.config" > "$B/config-diff-build11.txt" || true
cat "$B/config-diff-build11.txt"
cmp "$B/config-diff-build11.txt" "$R/build/gates/v8g-config-diff-esperado.txt" || { echo "diff de .config distinto del revisado"; exit 1; }
for l in CONFIG_PREEMPT=y CONFIG_PREEMPT_DYNAMIC=y CONFIG_HZ=250 CONFIG_RCU_LAZY=y CONFIG_RCU_NOCB_CPU=y "# CONFIG_MODVERSIONS is not set" \
         CONFIG_SECURITY_LANDLOCK=y CONFIG_NR_CPUS=16 "# CONFIG_NUMA is not set" CONFIG_ZRAM_MULTI_COMP=y CONFIG_PSI=y \
         CONFIG_SOFTLOCKUP_DETECTOR=y CONFIG_HARDLOCKUP_DETECTOR=y CONFIG_DETECT_HUNG_TASK=y CONFIG_WQ_WATCHDOG=y \
         CONFIG_LRU_GEN=y CONFIG_LRU_GEN_ENABLED=y CONFIG_UCLAMP_TASK=y CONFIG_DAMON=y CONFIG_DAMON_VADDR=y CONFIG_DAMON_SYSFS=y \
         CONFIG_THP_SWAP=y CONFIG_TRANSPARENT_HUGEPAGE_MADVISE=y "# CONFIG_ZSWAP is not set" "# CONFIG_ZRAM_WRITEBACK is not set"; do
  grep -qxF "$l" "$B/.config" || { echo "falta '$l'"; exit 1; }; done

# --- compilación -----------------------------------------------------------
# Trampa del árbol: `$(addprefix $(obj)/,$(msm-display-y)): $(DISPLAY_HEADERS)` es un no-op porque
# msm-display-y no existe en este Makefile (todo va en msm-y) => con -j14 msm_atomic.o puede compilar
# antes de que exista generated/mdp_common.xml.h. Se generan los headers de display primero.
DH=$(sed -n '/^DISPLAY_HEADERS = /,/^$/p' "$K/drivers/gpu/drm/msm/Makefile" | grep -oE 'generated/[a-z0-9_.-]+\.xml\.h' | sort -u)
[ -n "$DH" ] || { echo "no pude leer DISPLAY_HEADERS"; exit 1; }
mkdir -p "$B/drivers/gpu/drm/msm/generated"
for x in $DH; do
  ng=$(basename "$x" .xml.h)
  python3 "$K/drivers/gpu/drm/msm/registers/gen_header.py" --no-validate \
    --rnn "$K/drivers/gpu/drm/msm/registers" \
    --xml "$K/drivers/gpu/drm/msm/registers/display/$ng.xml" c-defines > "$B/drivers/gpu/drm/msm/$x" \
    || { echo "fallo generando $x"; exit 1; }
done
echo "[build-v8g] headers de display generados: $(echo $DH | wc -w)"
/usr/bin/make -C "$K" O="$B" -j14 Image.gz dtbs modules
KREL=$(/usr/bin/make -s -C "$K" O="$B" kernelrelease)
echo "[build-v8g] kernelrelease=$KREL"
[ "$KREL" = "7.2.9$LV" ] || { echo "release inesperada"; exit 1; }
for s in icc_sync_state_apply uke_nodrv_list landlock_init watchdog_hardlockup_check touch_all_softlockup_watchdogs \
         reset_hung_task_detector watchdog_thresh psi_init msm_gem_pin_obj_locked uclamp_eff_value; do
  grep -q " $s$" "$B/System.map" || { echo "System.map sin $s"; exit 1; }; done
# K1 dentro del binario: el parametro de modulo deja su cadena
grep -aq "gem_unevictable_max_mb" "$B/arch/arm64/boot/Image" || { echo "el Image no lleva K1"; exit 1; }
rm -rf "$B/modinst"; /usr/bin/make -C "$K" O="$B" INSTALL_MOD_PATH="$B/modinst" INSTALL_MOD_STRIP=1 modules_install
rm -f "$B/modinst/lib/modules/$KREL/build" "$B/modinst/lib/modules/$KREL/source"
ln -sfn modinst "$B/modroot"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/.config"
echo "[build-v8g] FIN OK $(date -Is)"
