#!/usr/bin/env bash
# deltas-omarchy-v2.sh — 17-oct-2026 (noche). Delta v2 sobre el build ouke1 (deltas-omarchy.sh):
# SOLO se cambia el overlay USB embebido. Causa del "sin gadget USB" en ouke1: el overlay
# sm7675-uke-usb2.dtso:61 pone usb-psy-name="qcom-battmgr-usb" en &usb0; drivers/usb/dwc3/core.c
# (dwc3_get_usb_power_supply L2216-2238 + dwc3_core_probe L2286-2288) devuelve -EPROBE_DEFER hasta que
# exista ese power_supply, y solo lo registra qcom_battmgr (=m, tras pmic_glink + ADSP). En nuestro
# initramfs no se carga ninguno => dwc3 diferido para siempre => /sys/class/udc vacio.
# Cambio: dt/sm7675-uke-usb2-ouke2.dtso = el dtso de senemos sin esa linea (diff en
# build/gates/patches/senemos-usb-sin-usb-psy-name.diff). dr_mode ya era "peripheral" (no se toca).
# La .config NO cambia (config-senemos-ouke2 == config-senemos-ouke1); solo cambia el sufijo -ouke2.
#
# Hace (idempotente):
#   1) compila el overlay v2 (cpp+dtc, mismo procedimiento que reproducir-arbol.sh) -> native-generated-v2/usb.dtbo
#   2) copia ufs.dtbo/display.dtbo de ouke1 (byte a byte iguales) y regenera arch/arm64/kernel/uke-abl-overlays.h
#   3) .config = config-senemos-ouke1 -> config-senemos-ouke2 (olddefconfig no debe cambiar nada)
set -Eeuo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
W=$R/kernel/pokes/senemos-7.2.9
K=$W/linux-7.2.9
B=$R/kernel/pokes/senemos-build
EXT=/tmp/claude-1000/ext-senemos
G1=$K/native-generated/ouke1
G2=$K/native-generated-v2
LV=-senemos.1.4054.3-ouke2
say() { printf '[deltas-v2] %s\n' "$*"; }

[[ -f $G1/usb.dtbo && -f $G1/ufs.dtbo && -f $G1/display.dtbo ]] || { say "faltan los overlays ouke1 en $G1"; exit 1; }
[[ $(sha256sum "$G1/usb.dtbo" | cut -d' ' -f1) == 082dd8c5e0a28fb66c5d14a91bc7fd1fa205e8daf6cf20527805810a6bd6cacc ]] || { say "usb.dtbo ouke1 con sha inesperado"; exit 1; }
[[ -f $EXT/src/boot/sm7675-uke-usb2.dtso ]] || { say "falta el dtso original en $EXT"; exit 1; }
# el dtso v2 debe diferir del original SOLO en la propiedad usb-psy-name (+ comentario)
diff <(grep -v '^[[:space:]]*\(/\*\|\*\)' "$W/dt/sm7675-uke-usb2-ouke2.dtso") \
     <(grep -v 'usb-psy-name' "$EXT/src/boot/sm7675-uke-usb2.dtso" | grep -v '^[[:space:]]*\(/\*\|\*\)') >/dev/null \
  || { say "el dtso v2 difiere del original en algo mas que usb-psy-name"; exit 1; }
! grep -v '^[[:space:]]*\(/\*\|\*\)' "$W/dt/sm7675-uke-usb2-ouke2.dtso" | grep -q 'usb-psy-name' || { say "dtso v2 aun lleva usb-psy-name"; exit 1; }

mkdir -p "$G2"
cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp -I "$K/include" -I "$EXT/src/boot" "$W/dt/sm7675-uke-usb2-ouke2.dtso" > "$G2/usb.dts"
dtc -q -@ -I dts -O dtb -o "$G2/usb.dtbo" "$G2/usb.dts"
cp -p "$G1/ufs.dtbo" "$G1/display.dtbo" "$G2/"
cp -p "$K/native-generated/ufs.dts" "$K/native-generated/display.dts" "$G2/"
# el dtbo v2 NO lleva usb-psy-name y conserva dr_mode peripheral
fdtdump "$G2/usb.dtbo" 2>/dev/null | grep -q 'usb-psy-name' && { say "usb.dtbo v2 aun trae usb-psy-name"; exit 1; }
fdtdump "$G2/usb.dtbo" 2>/dev/null | grep -q 'dr_mode = "peripheral"' || { say "usb.dtbo v2 sin dr_mode peripheral"; exit 1; }
(cd "$G2"; sha256sum ufs.dtbo usb.dtbo display.dtbo > overlay-SHA256SUMS)

header=$K/arch/arm64/kernel/uke-abl-overlays.h
: > "$header.new"
for name in ufs usb; do
    {
        printf 'static unsigned char uke_%s_overlay[] __initdata __aligned(8) = {\n' "$name"
        od -An -v -tx1 "$G2/$name.dtbo" | sed -E 's/[a-f0-9]{2}/0x&,/g'
        printf '};\n'
    } >> "$header.new"
done
# regenerado con el MISMO procedimiento: con los dtbo de ouke1 debe reproducir el .h de ouke1 byte a byte
{
    for name in ufs usb; do
        printf 'static unsigned char uke_%s_overlay[] __initdata __aligned(8) = {\n' "$name"
        od -An -v -tx1 "$G1/$name.dtbo" | sed -E 's/[a-f0-9]{2}/0x&,/g'
        printf '};\n'
    done
} | cmp - "$G1/uke-abl-overlays.h" || { say "el procedimiento no reproduce el uke-abl-overlays.h de ouke1"; exit 1; }
if ! cmp -s "$header.new" "$header"; then mv "$header.new" "$header"; say "uke-abl-overlays.h regenerado (solo cambia el array usb)"; else rm -f "$header.new"; say "uke-abl-overlays.h ya estaba al dia"; fi

# config: identica a ouke1
cmp -s "$B/ouke1-artefactos/.config" "$B/config-senemos-ouke1" || { say "config-senemos-ouke1 != copia de seguridad"; exit 1; }
install -m644 "$B/config-senemos-ouke1" "$B/.config"
env MAKE=/usr/bin/make /usr/bin/make -C "$K" O="$B" ARCH=arm64 LLVM=1 LLVM_IAS=1 LOCALVERSION="$LV" olddefconfig >/dev/null
cmp "$B/.config" "$B/config-senemos-ouke1" || { say "olddefconfig cambio la config"; exit 1; }
install -m644 "$B/.config" "$B/config-senemos-ouke2"
say "OK: overlay USB v2 listo ($(sha256sum "$G2/usb.dtbo" | cut -c1-16)…), .config == config-senemos-ouke1 (copiada a ouke2)"
