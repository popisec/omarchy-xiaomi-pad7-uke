#!/bin/bash
# build-v8f.sh — kernel «v8f» (11-nov-2026) = v8e + plan P1/P3/P4/P5 de docs/informes/rendimiento/RENDIMIENTO-20261110.md §7.
#
# Fuente: NO hay parche de código. El árbol v8f es un clon (cp -al) del árbol v8e ya verificado; el árbol v8e se
# reconstruyó desde `dest2` (reproducir-arbol.sh) + 0001 icc-uke-sync-nodrv (v8d) + 0002 gunyah-wdt-resume (v8e) y se
# VALIDÓ reproduciendo el Image.gz de build11 bit a bit (bde9052f…, gate duro de este script).
#
# .config (build12 = build11 + scripts/config + olddefconfig; diff EXACTO revisado en build/gates/v8f-config-diff-esperado.txt):
#   P1  DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT + DEBUG_INFO_BTF + SCHED_CLASS_EXT   (sched_ext; BPF_SYSCALL y BPF_JIT ya venían y)
#       DEBUG_INFO_BTF_MODULES=n (no hace falta BTF en los .ko y ahorra tiempo/tamaño)
#   P3  LRU_GEN_ENABLED=y   (MGLRU desde el arranque: hoy `/sys/kernel/mm/lru_gen/enabled` = 0x0000 tras reiniciar)
#   P4  DAMON + DAMON_VADDR + DAMON_SYSFS   (kdamond apagado hasta que se configure; palanca sin reflashear)
#   P5  UCLAMP_TASK=y   (+ UCLAMP_BUCKETS_COUNT, seleccionado)
#   HZ se queda en 250 (P6: no prioritario; sube consumo en reposo y no ataca el cuello medido).
#   zram: SIN cambios (zstd + MULTI_COMP, ratio medido 4,8:1); THP sigue MADVISE; PSI ya estaba en y; ZSWAP/ZRAM_WRITEBACK siguen fuera.
#
# ABI: DEBUG_INFO no cambia structs, pero SCHED_CLASS_EXT (EXT_GROUP_SCHED/EXT_SUB_SCHED) y UCLAMP_TASK sí, y MODVERSIONS está
# apagado => RELEASE NUEVA 7.2.9-senemos.1.4054.3-ouke11 y TODOS los .ko recompilados (mk-modules-v8f.sh, build-v8f-propios.sh).
# Banner #12 / 2026-11-11 12:00:00 UTC. Toolchain clang 23.1.4 (la misma de v8e).
# DESPRENDIDO (AGENTS.md regla 6): setsid nohup bash build/gates/build-v8f.sh >/dev/null 2>&1 &
# No flashea nada. build12 vive en kernel/pokes/ (ignorado por git).
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
K=$D/linux-7.2.9-v8f
K8E=$D/linux-7.2.9-v8e
B11=$D/build11r          # v8e reproducido (verificación del árbol, 11-nov)
B=$D/build12
CPIO=$R/build/kernel-pokes/optim-ouke6/v8a/uke-k34-fw-v8a-initramfs.cpio.gz
LV=-senemos.1.4054.3-ouke11
mkdir -p "$B"
exec >"$D/build12.log" 2>&1
echo "[build-v8f] inicio $(date -Is)"

# --- gates de entrada -------------------------------------------------------
[ "$(sha256sum "$CPIO" | cut -d' ' -f1)" = af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591 ] || { echo "cpio v8a con sha distinto"; exit 1; }
[ "$(sha256sum "$B11/.config" | cut -d' ' -f1)" = a3d2a9c55e3373afa6db167d062d4605a41549522d4bbec886bfa3fb1446cb25 ] || { echo ".config de v8e (build11r) con sha distinto"; exit 1; }
[ "$(sha256sum "$B11/arch/arm64/boot/Image.gz" | cut -d' ' -f1)" = bde9052f85c32f974bb37cc47c2deaf6d14a0cf2f7212f759c65d3b36f35b713 ] || { echo "Image.gz de v8e (build11r) con sha distinto: el arbol no es el de v8e"; exit 1; }
[ "$(clang --version | head -1)" = "clang version 23.1.4" ] || { echo "toolchain distinto del previsto"; exit 1; }
# el arbol v8f no cambia NI UN fuente respecto de v8e: clon con inodos compartidos, ningun fichero con nlink 1
[ -d "$K" ] || cp -al "$K8E" "$K"
[ -z "$(find "$K" -type f -links 1 -print -quit)" ] || { echo "hay ficheros del arbol v8f que no comparten inodo con v8e"; find "$K" -type f -links 1 | head; exit 1; }
diff -rq "$K8E" "$K" >/dev/null || { echo "arbol v8f difiere de v8e"; exit 1; }
echo "[build-v8f] arbol v8f == v8e (0 ficheros propios)"

# --- .config ---------------------------------------------------------------
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make LOCALVERSION=$LV
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=12
export KBUILD_BUILD_TIMESTAMP="2026-11-11 12:00:00 UTC"
cp "$B11/.config" "$B/.config"
"$K/scripts/config" --file "$B/.config" \
  --disable DEBUG_INFO_NONE --enable DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT --enable DEBUG_INFO_BTF --disable DEBUG_INFO_BTF_MODULES \
  --enable SCHED_CLASS_EXT \
  --enable LRU_GEN_ENABLED \
  --enable UCLAMP_TASK \
  --enable DAMON --enable DAMON_VADDR --enable DAMON_SYSFS
/usr/bin/make -C "$K" O="$B" olddefconfig
diff "$B11/.config" "$B/.config" > "$B/config-diff-build11.txt" || true
cat "$B/config-diff-build11.txt"
cmp "$B/config-diff-build11.txt" "$R/build/gates/v8f-config-diff-esperado.txt" || { echo "diff de .config distinto del revisado"; exit 1; }
for l in CONFIG_PREEMPT=y CONFIG_PREEMPT_DYNAMIC=y CONFIG_HZ=250 CONFIG_RCU_LAZY=y CONFIG_RCU_NOCB_CPU=y "# CONFIG_MODVERSIONS is not set" \
         CONFIG_SECURITY_LANDLOCK=y CONFIG_NR_CPUS=16 "# CONFIG_NUMA is not set" CONFIG_ZRAM_MULTI_COMP=y \
         CONFIG_SOFTLOCKUP_DETECTOR=y CONFIG_HARDLOCKUP_DETECTOR=y CONFIG_DETECT_HUNG_TASK=y CONFIG_WQ_WATCHDOG=y \
         CONFIG_PSI=y CONFIG_LRU_GEN=y CONFIG_LRU_GEN_ENABLED=y CONFIG_THP_SWAP=y CONFIG_TRANSPARENT_HUGEPAGE_MADVISE=y \
         CONFIG_BPF_SYSCALL=y CONFIG_BPF_JIT=y CONFIG_DEBUG_INFO_BTF=y CONFIG_SCHED_CLASS_EXT=y \
         CONFIG_UCLAMP_TASK=y CONFIG_DAMON=y CONFIG_DAMON_VADDR=y CONFIG_DAMON_SYSFS=y \
         "# CONFIG_DEBUG_INFO_BTF_MODULES is not set" "# CONFIG_ZSWAP is not set" "# CONFIG_ZRAM_WRITEBACK is not set"; do
  grep -qxF "$l" "$B/.config" || { echo "falta '$l'"; exit 1; }; done

# --- compilación -----------------------------------------------------------
/usr/bin/make -C "$K" O="$B" -j14 Image.gz dtbs modules
KREL=$(/usr/bin/make -s -C "$K" O="$B" kernelrelease)
echo "[build-v8f] kernelrelease=$KREL"
[ "$KREL" = "7.2.9$LV" ] || { echo "release inesperada"; exit 1; }
for s in icc_sync_state_apply uke_nodrv_list landlock_init watchdog_hardlockup_check touch_all_softlockup_watchdogs reset_hung_task_detector \
         watchdog_thresh scx_fork scx_tick scx_rq_activate sched_ext_dead uclamp_eff_value __start_BTF; do
  grep -q " $s$" "$B/System.map" || { echo "System.map sin $s"; exit 1; }; done
rm -rf "$B/modinst"; /usr/bin/make -C "$K" O="$B" INSTALL_MOD_PATH="$B/modinst" INSTALL_MOD_STRIP=1 modules_install
rm -f "$B/modinst/lib/modules/$KREL/build" "$B/modinst/lib/modules/$KREL/source"
ln -sfn modinst "$B/modroot"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/.config"
echo "[build-v8f] FIN OK $(date -Is)"
