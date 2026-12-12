#!/usr/bin/env bash
# deltas-omarchy.sh — 17-oct-2026. Lo que CAMBIAMOS respecto al build .4054 de senemos para
# arrancar con NUESTRO boot v4 + initramfs k34-fw (busybox, sin kmod ni modulos) + rootfs Arch.
#  (1) parche propio: uke-abl.c, rechazo/foraneo -> panic diferido (early_initcall) en vez de
#      while(true) cpu_relax() mudo   [build/gates/patches/senemos-uke-abl-panic-en-vez-de-cuelgue.diff]
#  (2) config: packaging/native/native.config + los =y / cmdline / initramfs de abajo.
# Uso: deltas-omarchy.sh  (idempotente; deja .config en senemos-build/)
set -Eeuo pipefail
W=/home/usuario/proyectos/otro-proyecto/omarchy-uke/kernel/pokes/senemos-7.2.9
K=$W/linux-7.2.9
B=/home/usuario/proyectos/otro-proyecto/omarchy-uke/kernel/pokes/senemos-build
EXT=/tmp/claude-1000/ext-senemos
P=/home/usuario/proyectos/otro-proyecto/omarchy-uke/build/gates/patches/senemos-uke-abl-panic-en-vez-de-cuelgue.diff
INITRD=/home/usuario/proyectos/otro-proyecto/omarchy-uke/build/init/uke-k34-fw-k52b2-initramfs.cpio.gz
INITRD_SHA=ebc2de46ea89a4512be06b87e92d5dbb2f8aca8fe9a07304b697566551bf48bc
LV=-senemos.1.4054.3-ouke1
mk() { env MAKE=/usr/bin/make /usr/bin/make -C "$K" O="$B" ARCH=arm64 LLVM=1 LLVM_IAS=1 LOCALVERSION="$LV" "$@"; }

# (1) parche propio
if git -C "$K" apply --check -p1 "$P" 2>/dev/null; then
    git -C "$K" apply -p1 "$P"; echo "[deltas] parche panic aplicado"
elif git -C "$K" apply --check -R -p1 "$P" 2>/dev/null; then
    echo "[deltas] parche panic ya estaba aplicado"
else
    echo "[deltas] el parche panic NO casa"; exit 1
fi

# (2) config
[[ $(sha256sum "$INITRD" | cut -d' ' -f1) == "$INITRD_SHA" ]] || { echo "initramfs k34-fw con sha distinto"; exit 1; }
mkdir -p "$B"
install -m644 "$EXT/packaging/native/native.config" "$B/.config"
C() { "$K/scripts/config" --file "$B/.config" "$@"; }
# --- cmdline: manda la del boot.img (ABL), no la forzada de Fedora (root=PARTLABEL=linux) ---
C --disable CMDLINE_FORCE --enable CMDLINE_FROM_BOOTLOADER
C --set-str CMDLINE "rdinit=/ukeinit panic=10 clk_ignore_unused pd_ignore_unused regulator_ignore_unused"
# --- initramfs: el k34-fw de nuestro esquema embebido en el Image (como L76R) ---
C --set-str INITRAMFS_SOURCE "$INITRD" --enable INITRAMFS_COMPRESSION_GZIP
# --- almacenamiento UFS (su initramfs systemd los cargaba como modulos) ---
C --enable PHY_QCOM_QMP --enable PHY_QCOM_QMP_UFS --enable SCSI_UFS_QCOM
# --- USB peripheral + gadget configfs (ukeinit crea acm.usb0 + ncm.usb0 sobre /sys/class/udc) ---
C --enable USB_DWC3 --enable USB_DWC3_QCOM --enable USB_PHY_QCOM_UKE --enable USB_REPEATER_QCOM_UKE
C --enable USB_LIBCOMPOSITE --enable USB_CONFIGFS --enable USB_U_SERIAL --enable USB_U_ETHER
C --enable USB_F_ACM --enable USB_F_NCM --enable USB_F_RNDIS
C --enable USB_CONFIGFS_ACM --enable USB_CONFIGFS_NCM --enable USB_CONFIGFS_RNDIS
# bus I2C GENI (wcd939x_i2c del USB y los dos KTZ8866) + su DMA GPI
C --enable I2C_QCOM_GENI --enable QCOM_GPI_DMA
# --- display nativo: MSM DPU/DSI + panel O82 + KTZ8866 + DISPCC sm7675 (dispcc-sm8550.c) ---
C --enable DRM_MSM --enable DRM_PANEL_XIAOMI_O82 --enable BACKLIGHT_KTZ8866 --enable SM_DISPCC_8550
# DRM_MSM "depends on QCOM_LLCC || QCOM_LLCC=n" (idem OCMEM): con =m lo topan a m
C --enable QCOM_LLCC --enable QCOM_OCMEM --enable QCOM_UBWC_CONFIG
# --- ayuda al rollback: 'reboot bootloader' desde SSH (SDAM nvmem-reboot-mode + PON) ---
C --enable NVMEM_SPMI_SDAM --enable NVMEM_REBOOT_MODE --enable POWER_RESET_QCOM_PON
mk olddefconfig >/dev/null
# verificacion: todo lo pedido quedo =y tras resolver dependencias
bad=0
for s in CMDLINE_FROM_BOOTLOADER PHY_QCOM_QMP_UFS SCSI_UFS_QCOM SCSI_UFSHCD SCSI_UFSHCD_PLATFORM BLK_DEV_SD \
         EFI_PARTITION EXT4_FS DEVTMPFS DEVTMPFS_MOUNT TMPFS CONFIGFS_FS DEBUG_FS PSTORE \
         USB_DWC3 USB_DWC3_QCOM USB_DWC3_DUAL_ROLE USB_PHY_QCOM_UKE USB_REPEATER_QCOM_UKE USB_WCD939X_UKE \
         USB_GADGET USB_LIBCOMPOSITE USB_CONFIGFS USB_CONFIGFS_ACM USB_CONFIGFS_NCM USB_CONFIGFS_RNDIS \
         USB_F_ACM USB_F_NCM USB_F_RNDIS USB_U_SERIAL USB_U_ETHER I2C_QCOM_GENI QCOM_GPI_DMA \
         DRM_MSM DRM_MSM_DPU DRM_MSM_DSI DRM_MSM_DSI_7NM_PHY DRM_PANEL_XIAOMI_O82 BACKLIGHT_KTZ8866 SM_DISPCC_8550 \
         QCOM_UBWC_CONFIG DRM_FBDEV_EMULATION FRAMEBUFFER_CONSOLE QCOM_UKE_ABL_DT REGULATOR_QCOM_RPMH_UKE \
         QCOM_GDSC_REGULATOR_UKE SM_GCC_CLIFFS QCOM_RPMH_UKE INTERCONNECT_QCOM_CLIFFS_USB PINCTRL_CLIFFS \
         ARM_SMMU ARM_SMMU_QCOM SPMI_MSM_PMIC_ARB PINCTRL_QCOM_SPMI_PMIC REGULATOR_FIXED_VOLTAGE \
         NVMEM_SPMI_SDAM NVMEM_REBOOT_MODE POWER_RESET_QCOM_PON; do
    grep -qx "CONFIG_$s=y" "$B/.config" || { echo "[deltas] FALTA CONFIG_$s=y ($(grep -E "^(# )?CONFIG_$s[= ]" "$B/.config"))"; bad=1; }
done
grep -qx '# CONFIG_CMDLINE_FORCE is not set' "$B/.config" || { echo "[deltas] CMDLINE_FORCE sigue"; bad=1; }
grep -qx "CONFIG_INITRAMFS_SOURCE=\"$INITRD\"" "$B/.config" || { echo "[deltas] INITRAMFS_SOURCE mal"; bad=1; }
[[ $bad == 0 ]] || exit 1
cp "$B/.config" "$B/config-senemos-ouke1"
diff <(grep -E '^(CONFIG_|# CONFIG_)' "$B/config-base-olddef" | sort) <(grep -E '^(CONFIG_|# CONFIG_)' "$B/.config" | sort) \
    > "$B/config-delta-vs-su-native.diff" || true
echo "[deltas] OK: .config listo; delta frente a su native.config+olddefconfig en $B/config-delta-vs-su-native.diff"
