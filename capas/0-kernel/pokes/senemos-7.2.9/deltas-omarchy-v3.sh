#!/usr/bin/env bash
# deltas-omarchy-v3.sh — 17-oct-2026 (noche). Delta v3 sobre ouke2 (deltas-omarchy-v2.sh): UNA linea de .config,
# CONFIG_SM_GPUCC_CLIFFS=m -> =y. Causa (docs/informes/pantalla-gpu/GPU-SENEMOS-20261017.md, confirmada por E1 en vivo):
# con gpucc =m su genpd/relojes llegan despues del deferred_probe_timeout (10 s) y 3da0000.kgsl-smmu muere con -110
# => la GPU queda sin IOMMU => create_vm -ENODEV ("failed to load adreno gpu"). Built-in, el proveedor existe desde
# el arranque. SM_GCC_CLIFFS (el select) ya es =y. DT/overlays: los de ouke2 SIN cambios (uke-abl-overlays.h igual).
set -Eeuo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
W=$R/kernel/pokes/senemos-7.2.9
K=$W/linux-7.2.9
B=$R/kernel/pokes/senemos-build
G2=$K/native-generated-v2
LV=-senemos.1.4054.3-ouke3
say() { printf '[deltas-v3] %s\n' "$*"; }

# overlays: el .h del arbol tiene que ser el de ouke2 (ufs+usb de native-generated-v2)
{
    for name in ufs usb; do
        printf 'static unsigned char uke_%s_overlay[] __initdata __aligned(8) = {\n' "$name"
        od -An -v -tx1 "$G2/$name.dtbo" | sed -E 's/[a-f0-9]{2}/0x&,/g'
        printf '};\n'
    done
} | cmp - "$K/arch/arm64/kernel/uke-abl-overlays.h" || { say "uke-abl-overlays.h no es el de ouke2"; exit 1; }
(cd "$G2" && sha256sum -c --quiet overlay-SHA256SUMS) || { say "overlays ouke2 alterados"; exit 1; }

[[ -f $B/config-senemos-ouke2 ]] || { say "falta config-senemos-ouke2"; exit 1; }
grep -qx 'CONFIG_SM_GPUCC_CLIFFS=m' "$B/config-senemos-ouke2" || { say "ouke2 no tiene SM_GPUCC_CLIFFS=m"; exit 1; }
sed 's/^CONFIG_SM_GPUCC_CLIFFS=m$/CONFIG_SM_GPUCC_CLIFFS=y/' "$B/config-senemos-ouke2" > "$B/.config"
env MAKE=/usr/bin/make /usr/bin/make -C "$K" O="$B" ARCH=arm64 LLVM=1 LLVM_IAS=1 LOCALVERSION="$LV" olddefconfig >/dev/null
# Simbolos de VERSION del toolchain: el PC paso de clang/lld 23.1.1 a 23.1.3 (y rustc) con el reinicio de las 22:48;
# olddefconfig los reescribe. No son opciones del kernel: se excluyen del gate (y se anotan en el informe).
TC='^[<>] CONFIG_(CC_VERSION_TEXT|CLANG_VERSION|AS_VERSION|LLD_VERSION|RUSTC_VERSION|RUSTC_LLVM_VERSION)='
D=$(diff "$B/config-senemos-ouke2" "$B/.config" | grep -E '^[<>]' | grep -vE "$TC" || true)
[[ $D == $'< CONFIG_SM_GPUCC_CLIFFS=m\n> CONFIG_SM_GPUCC_CLIFFS=y' ]] || { say "la config v3 difiere de ouke2 en algo mas:"; printf '%s\n' "$D"; exit 1; }
install -m644 "$B/.config" "$B/config-senemos-ouke3"
say "OK: config-senemos-ouke3 = ouke2 + SM_GPUCC_CLIFFS=y (unica diferencia); overlays ouke2 intactos"
