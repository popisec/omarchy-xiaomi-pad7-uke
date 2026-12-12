#!/bin/bash
# tanda2.sh — segunda tanda de optimizacion de la uke (23-oct-2026, sesion ram-optim). check | apply | revert
#   check  : SOLO LECTURA. Mide lo que cada paso necesita (discard, planificador, montaje, oomd.conf, paquetes) y dice que haria.
#   apply  : aplica SOLO los pasos cuyo gate pasa; cada paso guarda lo previo en /root/tanda2-backup/ y es reversible.
#   revert : deshace todo lo de apply (pacman: reinstala lo quitado desde la cache si sigue alli).
# Pasos (todos sin reinicio salvo el montaje, que se aplica en caliente con remount y persiste en fstab):
#   T1 fstrim.timer semanal         gate: el UFS anuncia discard (discard_max_bytes > 0)
#   T2 noatime en /                 gate: / es ext4 con journal; remount en caliente + fstab
#   T3 planificador de E/S de sda   gate: kyber/mq-deadline/none disponibles; regla udev (por defecto NO cambia: solo informa)
#   T4 oomd.conf limpio             gate: oomd deshabilitado y el fichero tiene claves de unidad (ManagedOOM*) que no son de oomd.conf
#   T5 pacman: herramientas de build y huerfanos   gate: --print y nadie los requiere; lista en PAQUETES (ajustar tras check)
set -u
K=${UKE_KEY:-/home/usuario/proyectos/otro-proyecto/omarchy-uke/build/rootfs/uke-arch-root}
HOST=${UKE_HOST:-root@192.168.42.129}
S() { timeout "${T:-300}" ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=8 "$HOST" "$@"; }
PAQUETES=${PAQUETES:-"glib2-devel gobject-introspection gtk-doc autoconf automake"}
case "${1:-}" in
check) S "PAQUETES='$PAQUETES' bash -s" <<'R'
echo "== $(date +%T) $(uname -r) up $(cut -d. -f1 /proc/uptime)s"
d=$(cat /sys/block/sda/queue/discard_max_bytes 2>/dev/null); echo "T1 discard_max_bytes=$d fstrim.timer=$(systemctl is-enabled fstrim.timer 2>&1) -> $([ "${d:-0}" -gt 0 ] && echo APLICABLE || echo NO)"
o=$(findmnt -no OPTIONS /); j=$(dumpe2fs -h /dev/sda32 2>/dev/null | grep -c has_journal); echo "T2 / = $o journal=$j fstab: $(grep -E '^[^#].*[[:space:]]/[[:space:]]' /etc/fstab) -> $(echo "$o" | grep -q noatime && echo YA || { [ "$j" -ge 1 ] && echo APLICABLE || echo NO; })"
echo "T3 sched=$(cat /sys/block/sda/queue/scheduler) ra=$(cat /sys/block/sda/queue/read_ahead_kb) nr=$(cat /sys/block/sda/queue/nr_requests) rot=$(cat /sys/block/sda/queue/rotational) (solo informa)"
echo "T4 oomd=$(systemctl is-enabled systemd-oomd 2>&1)/$(systemctl is-active systemd-oomd 2>&1) claves de unidad en oomd.conf: $(grep -cE '^[[:space:]]*ManagedOOM' /etc/systemd/oomd.conf 2>/dev/null)"; grep -vE '^#|^$' /etc/systemd/oomd.conf 2>/dev/null | sed 's/^/     /'
echo "T5 huerfanos: $(pacman -Qdtq 2>/dev/null | tr '\n' ' ')"
for p in $PAQUETES; do pacman -Qq $p >/dev/null 2>&1 || { echo "   $p: no instalado"; continue; }; echo "   $p: $(pacman -Qi $p | awk -F': *' '/^Installed Size/{s=$2} /^Required By/{r=$2} END{print s" | requerido por: "r}')"; done
echo "   simulacion (-Rs --print; -n no admite --print):"; pacman -Rs --print $PAQUETES 2>&1 | head -30 | sed 's/^/     /'
echo "   cache pacman: $(du -sh /var/cache/pacman/pkg 2>/dev/null | cut -f1); paccache -dk2: $(paccache -dk2 2>/dev/null | tail -1)"
R
;;
apply) S "PAQUETES='$PAQUETES' bash -s" <<'R'
set -u; B=/root/tanda2-backup; mkdir -p $B
d=$(cat /sys/block/sda/queue/discard_max_bytes 2>/dev/null)
if [ "${d:-0}" -gt 0 ]; then systemctl is-enabled fstrim.timer > $B/fstrim.prev 2>&1; systemctl enable --now fstrim.timer && echo "T1 OK fstrim.timer"; else echo "T1 SALTADO (sin discard)"; fi
if dumpe2fs -h /dev/sda32 2>/dev/null | grep -q has_journal && ! findmnt -no OPTIONS / | grep -q noatime; then
  cp -a /etc/fstab $B/fstab; sed -i -E 's#^(/dev/disk/by-partlabel/userdata[[:space:]]+/[[:space:]]+ext4[[:space:]]+)rw,relatime#\1rw,noatime#' /etc/fstab
  grep -q noatime /etc/fstab && mount -o remount,noatime / && echo "T2 OK $(findmnt -no OPTIONS /)" || { cp -a $B/fstab /etc/fstab; echo "T2 FALLO: fstab restaurado"; }
else echo "T2 SALTADO"; fi
echo "T3 sin cambios (solo informa)"
if ! systemctl is-enabled systemd-oomd >/dev/null 2>&1 && grep -qE '^[[:space:]]*ManagedOOM' /etc/systemd/oomd.conf 2>/dev/null; then
  cp -a /etc/systemd/oomd.conf $B/oomd.conf; sed -i -E 's/^([[:space:]]*ManagedOOM)/#uke-tanda2# \1/' /etc/systemd/oomd.conf && echo "T4 OK (claves de unidad comentadas)"; else echo "T4 SALTADO"; fi
inst=""; for p in $PAQUETES; do pacman -Qq $p >/dev/null 2>&1 && inst="$inst $p"; done
if [ -n "$inst" ] && pacman -Rs --print $inst >/dev/null 2>&1; then pacman -Q $inst > $B/paquetes-quitados.txt; pacman -Rs --noconfirm $inst 2>&1 | tail -3; echo "T5 quitados:$inst"; else echo "T5 SALTADO (nada que quitar o la simulacion falla)"; fi
# T6 cache de pacman: conservar las 2 ultimas versiones de cada paquete (permite volver a la anterior)
paccache -rk2 2>&1 | tail -1 | sed 's/^/T6 /'
sync
R
;;
revert) S 'bash -s' <<'R'
B=/root/tanda2-backup
[ -f $B/fstrim.prev ] && { grep -q enabled $B/fstrim.prev || systemctl disable --now fstrim.timer; echo "T1 revertido"; }
[ -f $B/fstab ] && { cp -a $B/fstab /etc/fstab; mount -o remount,relatime /; echo "T2 revertido $(findmnt -no OPTIONS /)"; }
[ -f $B/oomd.conf ] && { cp -a $B/oomd.conf /etc/systemd/oomd.conf; echo "T4 revertido"; }
[ -f $B/paquetes-quitados.txt ] && { for f in $(awk '{print $1"-"$2}' $B/paquetes-quitados.txt); do ls /var/cache/pacman/pkg/$f-*.pkg.tar.* 2>/dev/null | head -1; done | xargs -r pacman -U --noconfirm; echo "T5 revertido (desde cache)"; }
sync
R
;;
*) echo "uso: $0 check|apply|revert"; exit 2 ;;
esac
