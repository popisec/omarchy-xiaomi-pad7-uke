#!/bin/bash
# install.sh — instala uke_qcom_stats.ko en /lib/modules/<rel>/extra/ de la tablet, depmod -a y lo carga (pedir turno de sistema antes). 22-oct-2026.
# Arranque: /etc/modules-load.d/uke-qcom-stats.conf (bateria/deploy.sh apply). Revertir: rmmod uke_qcom_stats; borrar el .ko y el .conf; depmod -a.
set -eu; HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
KO=$HERE/out/uke_qcom_stats.ko; [ -s "$KO" ] || bash "$HERE/build.sh"
ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes "${UKE_HOST:-root@uke}" \
  'd=/lib/modules/$(uname -r)/extra; cat > $d/uke_qcom_stats.ko && sha256sum $d/uke_qcom_stats.ko && depmod -a && sync && modprobe uke_qcom_stats && ls /sys/kernel/debug/qcom_stats/ | tr "\n" " "' < "$KO"
