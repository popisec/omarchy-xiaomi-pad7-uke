#!/usr/bin/env bash
# deploy.sh -- copia a la tablet los artefactos de camara de UNA etapa. NO carga nada (insmod/rmmod son a mano, ver el plan).
#   ./deploy.sh --check            solo PC: verifica MANIFEST.sha256 y muestra el plan; no abre ninguna conexion
#   ./deploy.sh --go --push C2     (ORDEN DEL DUENO) tar|ssh de los ficheros de la etapa a /root/uke-cam/ (ext4, no tmpfs) y verifica sha256 alli
# Etapas: C2 = uke_cam_camcc.ko + camcc-cliffs-uke.ko ; C4 = + uke_cam_rear.ko + uke_ov13b10.ko ; C5 = + uke_cam_camss.ko + uke-camss.ko ;
#         C6 = + uke_cam_front.ko + uke_ov08d10.ko. No toca /lib/modules ni depmod: se carga con insmod por ruta (nada persiste tras reiniciar).
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel); OUT=$HERE/out
declare -A FILES=( [C2]="uke_cam_camcc.ko camcc-cliffs-uke.ko" [C4]="uke_cam_rear.ko uke_ov13b10.ko" [C5]="uke_cam_camss.ko uke-camss.ko" [C6]="uke_cam_front.ko uke_ov08d10.ko" )
( cd "$HERE" && sha256sum -c --quiet MANIFEST.sha256 ) || { echo "MANIFEST.sha256 no cuadra: ejecuta build.sh"; exit 2; }
echo "manifiesto OK ($(wc -l < "$HERE/MANIFEST.sha256") ficheros)"
case "${1:-}" in
--check|"") for s in C2 C4 C5 C6; do echo "$s: ${FILES[$s]}"; done; exit 0;;
--go) [ "${2:-}" = "--push" ] && [ -n "${FILES[${3:-}]:-}" ] || { echo "uso: --go --push C2|C4|C5|C6"; exit 2; }
	st=$3; cd "$OUT"
	tar cf - ${FILES[$st]} | ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes root@192.168.42.129 \
		"mkdir -p /root/uke-cam && tar xf - -C /root/uke-cam && cd /root/uke-cam && sha256sum ${FILES[$st]}"
	( cd "$OUT" && sha256sum ${FILES[$st]} ); echo "comparar las dos listas de sha256";;
*) echo "uso: --check | --go --push <etapa>"; exit 2;;
esac
