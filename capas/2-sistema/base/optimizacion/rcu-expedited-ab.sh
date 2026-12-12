#!/bin/bash
# A/B en caliente de /sys/kernel/rcu_expedited (25-oct, ram-optim). El ABL fuerza rcupdate.rcu_expedited=1 en la cmdline, lo que
# anula parte de RCU_LAZY (v8c). 3 ventanas de 60 s: expedited=1, 0, 1. Mide IPI0/IPI1, softirq RCU y CPU. Deja SIEMPRE el valor
# original. Reversible y sin reinicio. Uso: rcu-expedited-ab.sh [--esperar]   (--esperar: espera hasta 8 h a que la tablet responda)
set -u
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@192.168.42.129}
cd $R
if [ "${1:-}" = --esperar ]; then
  for i in $(seq 1 960); do timeout 8 ssh -i $K -o BatchMode=yes -o ConnectTimeout=5 $H true 2>/dev/null && break; sleep 30; done
  echo "$(date +%T) tablet responde"; sleep 120                      # que se asiente tras despertar
fi
UKE_HOST=$H timeout 900 deploy/turno/uke-turno pedir ${FORZAR:+--forzar} --recurso sistema ram-optim "A/B rcu_expedited en caliente (~4 min, reversible)" 600 || { echo SIN-TURNO; exit 2; }
ssh -i $K -o BatchMode=yes $H 'bash -s' <<'REMOTO'
systemd-inhibit --what=sleep:idle --who=ram-optim --why="A/B rcu_expedited" sleep 400 & INH=$!
orig=$(cat /sys/kernel/rcu_expedited); echo "$(date +%T) original: expedited=$orig normal=$(cat /sys/kernel/rcu_normal) pantalla=$(cat /sys/class/backlight/*/brightness | head -1) bat=$(cat /sys/class/power_supply/qcom-battmgr-bat/status)"
sum() { awk -v k="$1" '$1==k{s=0;for(i=2;i<=9;i++)s+=$i;print s}' "$2"; }
med() { a1=$(sum IPI1: /proc/interrupts); i1=$(sum IPI0: /proc/interrupts); r1=$(sum RCU: /proc/softirqs); t1=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  sleep 60
  a2=$(sum IPI1: /proc/interrupts); i2=$(sum IPI0: /proc/interrupts); r2=$(sum RCU: /proc/softirqs); t2=$(awk '/^cpu /{print $2+$3+$4+$6+$7+$8}' /proc/stat)
  echo "  IPI1/s=$(( (a2-a1)/60 )) IPI0/s=$(( (i2-i1)/60 )) softirqRCU/s=$(( (r2-r1)/60 )) CPU=$(( (t2-t1)/60 )) ticks/s"; }
echo "A expedited=1:"; echo 1 > /sys/kernel/rcu_expedited; med
echo "B expedited=0:"; echo 0 > /sys/kernel/rcu_expedited; med
echo "A2 expedited=1:"; echo 1 > /sys/kernel/rcu_expedited; med
echo "B2 expedited=0:"; echo 0 > /sys/kernel/rcu_expedited; med
echo $orig > /sys/kernel/rcu_expedited
echo "stalls RCU en dmesg: $(dmesg | grep -ciE 'rcu.*(stall|self-detected)'); final expedited=$(cat /sys/kernel/rcu_expedited) (original $orig)"
kill $INH 2>/dev/null
REMOTO
UKE_HOST=$H timeout 30 deploy/turno/uke-turno soltar --recurso sistema ram-optim | tail -1
