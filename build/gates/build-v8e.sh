#!/bin/bash
# build-v8e.sh — kernel «v8e» (28-oct-2026) = v8d (build10) + deteccion de cuelgues + 0002 gunyah_wdt (para que un cuelgue mudo sea panic -> reinicio, panic=10):
#   SOFTLOCKUP_DETECTOR=y + BOOTPARAM_SOFTLOCKUP_PANIC=1; HARDLOCKUP_DETECTOR=y (variante BUDDY: arm64 sin pseudo-NMI no tiene PERF) + BOOTPARAM_HARDLOCKUP_PANIC=y;
#   DETECT_HUNG_TASK=y (timeout 120 s, BOOTPARAM_HUNG_TASK_PANIC=0: no hay panic por tarea colgada) ; WQ_WATCHDOG=y (BOOTPARAM_WQ_STALL_PANIC=0).
#   Arrastres que deriva olddefconfig (revisados a mano): LOCKUP_DETECTOR, SOFTLOCKUP_DETECTOR_INTR_STORM (default y), GENERIC_IRQ_STAT_SNAPSHOT,
#   HARDLOCKUP_DETECTOR_COUNTS_HRTIMER, DETECT_HUNG_TASK_BLOCKER (default y). Arbol linux-7.2.9-v8e = v8d + parche 0002 (gunyah_wdt: un DISABLE inicial fallido ya no aborta gunyah_wdt_start; ver deploy/optimizacion/kernel/v8e-parches/).
# ABI: DETECT_HUNG_TASK anade campos a task_struct (last_switch_count/last_switch_time/blocker) y MODVERSIONS esta apagado => los .ko ouke9 NO son
#   fiables con este Image => RELEASE NUEVA -ouke10 y todos los .ko recompilados (mk-modules-v8e.sh, build-v8e-propios.sh).
# Toolchain clang 23.1.4 (igual que build10: el diff no lleva lineas de version). Banner #11 / 2026-10-28 12:00:00 UTC.
# DESPRENDIDO (AGENTS.md regla 6): setsid nohup bash build/gates/build-v8e.sh >/dev/null 2>&1 &
# No flashea nada. build11 vive en kernel/pokes/ (ignorado por git).
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
K=$D/linux-7.2.9-v8e
K8D=$D/linux-7.2.9-v8d
PATCH=$R/deploy/optimizacion/kernel/v8e-parches/0002-gunyah-wdt-resume.patch
B10=$D/build10
B=$D/build11
CPIO=$D/v8a/uke-k34-fw-v8a-initramfs.cpio.gz
LV=-senemos.1.4054.3-ouke10
mkdir -p "$B"
exec >"$D/build11.log" 2>&1
echo "[build-v8e] inicio $(date -Is)"
[ "$(sha256sum "$CPIO" | cut -d' ' -f1)" = af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591 ] || { echo "cpio v8a con sha distinto"; exit 1; }
[ "$(sha256sum "$B10/.config" | cut -d' ' -f1)" = 8417903caeab7d5186361abed3e7c3f298c02cdd510e715188faa988ec8413fc ] || { echo ".config build10 (v8d) con sha distinto"; exit 1; }
[ "$(sha256sum "$B10/arch/arm64/boot/Image.gz" | cut -d' ' -f1)" = 78e28a30483d6f98e878ba624210d8efdee80a0df4b0ed5759703b1dcea38509 ] || { echo "Image.gz build10 con sha distinto"; exit 1; }
[ "$(clang --version | head -1)" = "clang version 23.1.4" ] || { echo "toolchain distinto del previsto"; exit 1; }
# el arbol v8e = arbol v8d + SOLO el parche 0002 (gunyah_wdt.c); mismo patron que build-v8d.sh con el 0001
diff -u "$K8D/drivers/watchdog/gunyah_wdt.c" "$K/drivers/watchdog/gunyah_wdt.c" | tail -n +3 > "$B/patch-check.txt" || true
tail -n +3 "$PATCH" | cmp - "$B/patch-check.txt" || { echo "gunyah_wdt.c de v8e != v8d + parche 0002"; exit 1; }
diff -rq -x gunyah_wdt.c "$K8D/drivers/watchdog" "$K/drivers/watchdog" || { echo "drivers/watchdog difiere fuera de gunyah_wdt.c"; exit 1; }
# y ningun otro fuente se ha separado del arbol v8d (cp -al: lo no tocado comparte inodo; solo gunyah_wdt.c tiene nlink 1)
[ "$(find "$K" -type f -links 1 | sed 's#^.*/linux-7.2.9-v8e/##')" = drivers/watchdog/gunyah_wdt.c ] || { echo "hay ficheros del arbol v8e distintos de gunyah_wdt.c que no comparten inodo con v8d"; find "$K" -type f -links 1 | head; exit 1; }
export ARCH=arm64 LLVM=1 LLVM_IAS=1 MAKE=/usr/bin/make LOCALVERSION=$LV
export KBUILD_BUILD_USER=omarchy-uke KBUILD_BUILD_HOST=pc KBUILD_BUILD_VERSION=11
export KBUILD_BUILD_TIMESTAMP="2026-10-28 12:00:00 UTC"
cp "$B10/.config" "$B/.config"
"$K/scripts/config" --file "$B/.config" --enable SOFTLOCKUP_DETECTOR --set-val BOOTPARAM_SOFTLOCKUP_PANIC 1 \
  --enable HARDLOCKUP_DETECTOR --enable BOOTPARAM_HARDLOCKUP_PANIC \
  --enable DETECT_HUNG_TASK --set-val DEFAULT_HUNG_TASK_TIMEOUT 120 --set-val BOOTPARAM_HUNG_TASK_PANIC 0 --enable WQ_WATCHDOG
/usr/bin/make -C "$K" O="$B" olddefconfig
diff "$B10/.config" "$B/.config" > "$B/config-diff-build10.txt" || true
cat "$B/config-diff-build10.txt"
# gate: el diff es EXACTAMENTE el revisado a mano el 28-oct (build/gates/v8e-config-diff-esperado.txt)
cmp "$B/config-diff-build10.txt" "$R/build/gates/v8e-config-diff-esperado.txt" || { echo "diff de .config distinto del revisado"; exit 1; }
for l in CONFIG_PREEMPT=y CONFIG_PREEMPT_DYNAMIC=y CONFIG_HZ=250 CONFIG_RCU_LAZY=y CONFIG_RCU_NOCB_CPU=y "# CONFIG_MODVERSIONS is not set" \
         CONFIG_SECURITY_LANDLOCK=y CONFIG_NR_CPUS=16 "# CONFIG_NUMA is not set" CONFIG_ZRAM_MULTI_COMP=y \
         CONFIG_SOFTLOCKUP_DETECTOR=y CONFIG_BOOTPARAM_SOFTLOCKUP_PANIC=1 CONFIG_HARDLOCKUP_DETECTOR=y CONFIG_HARDLOCKUP_DETECTOR_BUDDY=y \
         CONFIG_BOOTPARAM_HARDLOCKUP_PANIC=y CONFIG_DETECT_HUNG_TASK=y CONFIG_DEFAULT_HUNG_TASK_TIMEOUT=120 CONFIG_BOOTPARAM_HUNG_TASK_PANIC=0 \
         CONFIG_WQ_WATCHDOG=y CONFIG_BOOTPARAM_WQ_STALL_PANIC=0; do
  grep -qxF "$l" "$B/.config" || { echo "falta '$l'"; exit 1; }; done
/usr/bin/make -C "$K" O="$B" -j14 Image.gz dtbs modules
KREL=$(/usr/bin/make -s -C "$K" O="$B" kernelrelease)
echo "[build-v8e] kernelrelease=$KREL"
[ "$KREL" = "7.2.9$LV" ] || { echo "release inesperada"; exit 1; }
for s in icc_sync_state_apply uke_nodrv_list landlock_init watchdog_hardlockup_check touch_all_softlockup_watchdogs reset_hung_task_detector watchdog_thresh; do
  grep -q " $s$" "$B/System.map" || { echo "System.map sin $s"; exit 1; }; done
rm -rf "$B/modinst"; /usr/bin/make -C "$K" O="$B" INSTALL_MOD_PATH="$B/modinst" INSTALL_MOD_STRIP=1 modules_install
rm -f "$B/modinst/lib/modules/$KREL/build" "$B/modinst/lib/modules/$KREL/source"
ln -sfn modinst "$B/modroot"
sha256sum "$B/arch/arm64/boot/Image" "$B/arch/arm64/boot/Image.gz" "$B/.config"
echo "[build-v8e] FIN OK $(date -Is)"
