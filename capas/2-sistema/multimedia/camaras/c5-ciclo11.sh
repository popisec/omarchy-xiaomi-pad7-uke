#!/usr/bin/env bash
# c5-ciclo11.sh — C5b ciclo 11 (preparado 21-oct-2026, NO EJECUTADO): con el sensor en el regimen sincronizado (0x4800=0x7e/0x76), las 24 permutaciones de lane_assign (etapa 1), barrido de settle x2 (etapa 2) y skew (etapa 3). Uso: --go [1|2|3|all]. MISMOS modulos que ciclos 8-10 (out-ciclo8). Criterios: CAMARAS-C5-CICLO11-PLAN-20261021.md
# Uso:  ./c5-ciclo11.sh --check   (solo PC: verifica modulos y sha)   |   ./c5-ciclo11.sh --go   (EJECUTA en la tablet: carga modulos; SIN flash ni reinicio)
# PRECONDICIONES (todas): orden del dueno para ESTE ciclo; la sesion de audio dijo «libre»; bateria >= 30 %; ningun modulo de camara cargado;
# lector ACM unico vivo; USB 192.168.42.129 alcanzable (via de riesgo; no Tailscale). Resultado en out/c5-ciclo11-AAAAMMDD-HHMM.txt (+ dmesg a fichero).
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel); D=$HERE/out-ciclo8
SSH=(ssh -o ConnectTimeout=8 -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes root@192.168.42.129)
F="uke_cam_camcc.ko camcc-cliffs-uke.ko uke_cam_rear.ko uke_ov13b10.ko uke_cam_camss.ko uke-camss.ko"
cd "$D" || exit 2
for f in $F; do [ -s "$f" ] || { echo "falta $f (build con UKE_SENSDBG=1 UKE_RXIRQ=1 UKE_CSID_LOG=1 UKE_PHY_LOG=1 UKE_CPHY_RX_HZ=19200000 CPPX=-DWITH_IOMMU OUT=out-ciclo8)"; exit 2; }; done
[ "$(modinfo -F vermagic uke-camss.ko | cut -d' ' -f1)" = "7.2.9-senemos.1.4054.3-ouke5" ] || { echo "vermagic != ouke5"; exit 2; }
for p in uke_rx_mask uke_skew uke_lane_assign uke_settle; do modinfo -F parm uke-camss.ko | grep -q "^$p:" || { echo "falta parametro $p"; exit 2; }; done; modinfo -F parm uke_ov13b10.ko | grep -q "^uke_dump:" || { echo "uke_ov13b10.ko sin la sonda (UKE_SENSDBG)"; exit 2; }; modinfo -F parm uke-camss.ko | grep -q uke_rx_mask || { echo "uke-camss.ko sin el IRQ del RX (UKE_RXIRQ)"; exit 2; }
if [ "${1:-}" != "--go" ]; then echo "check OK (vermagic ouke5; parametros uke_skew/uke_lane_assign/uke_settle/uke_ctl7/uke_ctl0_post)"; sha256sum $F | cut -c1-16,65-; exit 0; fi
OUT=$HERE/out/c5-ciclo11-$(date +%Y%m%d-%H%M).txt; exec > >(tee "$OUT") 2>&1
echo "# C5b ciclo 11 $(date -Is)"
BAT=$("${SSH[@]}" 'cat /sys/class/power_supply/qcom-battmgr-bat/capacity'); echo "bateria=$BAT %"; [ "$BAT" -ge 30 ] || { echo "ABORTO: bateria < 30 %"; exit 3; }
[ "$("${SSH[@]}" 'lsmod | grep -cE "uke_cam|camcc|uke_camss|ov13|i2c_qcom_cci"')" = 0 ] || { echo "ABORTO: ya hay modulos de camara cargados"; exit 3; }
tar cf - $F | "${SSH[@]}" 'rm -rf /root/uke-cam; mkdir -p /root/uke-cam; tar xf - -C /root/uke-cam 2>/dev/null; cd /root/uke-cam && sha256sum *.ko' | sort -k2 > /tmp/c5c11.remote
sha256sum $F | sort -k2 | diff - /tmp/c5c11.remote && echo "sha iguales" || { echo "ABORTO: sha distintos"; exit 3; }
DL=$HERE/out/c5c11-dmesg-$(date +%H%M).log; "${SSH[@]}" 'dmesg -w' > "$DL" 2>&1 &
DP=$!; sleep 2
"${SSH[@]}" "bash -s -- ${2:-all}" <<'REMOTE'
U=/root/uke-cam; (setsid nohup systemd-inhibit --what=sleep:idle --who=camara --why=C5c11 sleep 1500 >/dev/null 2>&1 &)
dmesg -n 7
echo ac15000.qcom,cci0 > /sys/bus/platform/drivers/simple-pm-bus/unbind 2>/dev/null; echo i2c-qcom-cci > /sys/bus/platform/devices/ac15000.qcom,cci0/driver_override
for m in mc videodev v4l2-async v4l2-fwnode videobuf2-common videobuf2-v4l2 videobuf2-dma-sg; do modprobe $m; done
insmod $U/uke_cam_camcc.ko; insmod $U/camcc-cliffs-uke.ko ungate=1; insmod $U/uke_cam_rear.ko; modprobe i2c-qcom-cci; insmod $U/uke_ov13b10.ko; sleep 3
echo "chip: $(dmesg | grep -a 'chip id' | tail -1 | cut -c20-120)"
insmod $U/uke_cam_camss.ko; insmod $U/uke-camss.ko; sleep 4
M="media-ctl -d /dev/media0"; F="fmt:SGRBG10_1X10/2104x1560"
$M -l "\"msm_csiphy1\":1->\"msm_csid0\":0[1]"; $M -l "\"msm_csid0\":1->\"msm_vfe0_rdi0\":0[1]"
$M -V "\"ov13b10 7-0010\":0[$F],\"msm_csiphy1\":0[$F],\"msm_csiphy1\":1[$F],\"msm_csid0\":0[$F],\"msm_csid0\":1[$F],\"msm_vfe0_rdi0\":0[$F],\"msm_vfe0_rdi0\":1[$F]"
v4l2-ctl -d /dev/video0 --set-fmt-video=width=2104,height=1560,pixelformat=pgAA | head -1
SUB=$($M -p -e "ov13b10 7-0010" | awk '/device node name/{print $NF; exit}'); echo "subdev del sensor: $SUB"
P=/sys/module/uke_camss/parameters; S=/sys/module/uke_ov13b10/parameters
echo 0xfffffff0 > /dev/null; echo -1 > $P/uke_settle; echo 1 > $S/uke_dump
setmode() {  # $1 ancho $2 alto
  F="fmt:SGRBG10_1X10/$1x$2"
  $M -V "\"ov13b10 7-0010\":0[$F],\"msm_csiphy1\":0[$F],\"msm_csiphy1\":1[$F],\"msm_csid0\":0[$F],\"msm_csid0\":1[$F],\"msm_vfe0_rdi0\":0[$F],\"msm_vfe0_rdi0\":1[$F]" 2>&1 | tail -1
  v4l2-ctl -d /dev/video0 --set-fmt-video=width=$1,height=$2,pixelformat=pgAA | head -1
}
run() {  # $1 etiqueta  $2 test_pattern(1=B,0=A)  $3 xreg(-1)  $4 xval
  echo "######## $1"
  echo $3 > $S/uke_xreg; echo $4 > $S/uke_xval
  v4l2-ctl -d $SUB -c test_pattern=$2 2>&1 | head -1
  echo 400 > $P/uke_rx_budget; echo $((0xfffffff0)) > $P/uke_rx_mask
  dmesg -C 2>/dev/null; rm -f /root/c11.raw
  timeout 12 v4l2-ctl -d /dev/video0 --stream-mmap=3 --stream-count=1 --stream-to=/root/c11.raw 2>&1 | tail -1
  BY=$(stat -c %s /root/c11.raw 2>/dev/null || echo 0)
  dmesg | grep -a "uke-sens" | cut -c20-330 | head -4
  dmesg | grep -ao "RX_IRQ=[0-9a-f]*" | cut -d= -f2 | awk -v L="$1" -v B=$BY 'function bit(v,n){return int(v/(2^n))%2}
    {v=strtonum("0x"$1); n++; sot+=(bit(v,4)||bit(v,5)||bit(v,6)||bit(v,7)); sot4+=(bit(v,4)&&bit(v,5)&&bit(v,6)&&bit(v,7)); ecc+=bit(v,20); lng+=bit(v,8); sht+=bit(v,9); crc+=bit(v,19); ovf+=(bit(v,15)||bit(v,16)||bit(v,17)||bit(v,18)); wecc+=bit(v,14)}
    END{printf "RESUMEN %-26s bytes=%-8d irq=%d SOT=%d SOT4=%d ECC=%d LONG=%d SHORT=%d CRC=%d OVF=%d WECC=%d\n",L,B,n,sot,sot4,ecc,lng,sht,crc,ovf,wecc}'
}
ST=${1:-all}
echo 0 > $P/uke_skew; echo -1 > $P/uke_settle; echo -1 > $P/uke_lane_assign
X=$((0x4800))
la() { printf '%d' $(( $1 | ($2<<4) | ($3<<8) | ($4<<12) )); }   # nibble i = PHY lane que alimenta DLi (identidad 0,1,2,3 = 0x3210)
if [ $ST = 1 -o $ST = all ]; then
  echo "=== ETAPA 1: lane_assign (0x4800=0x7e, patron, settle calculado); control = identidad cada 8"
  n=0
  for a in 0 1 2 3; do for b in 0 1 2 3; do [ $b = $a ] && continue
   for c in 0 1 2 3; do [ $c = $a -o $c = $b ] && continue
    d=$((6-a-b-c)); v=$(la $a $b $c $d)
    [ $((n%8)) = 0 ] && { echo $(la 0 1 2 3) > $P/uke_lane_assign; run "ctl identidad" 1 $X $((0x7e)); }
    echo $v > $P/uke_lane_assign; run "L $a$b$c$d" 1 $X $((0x7e)); n=$((n+1))
   done; done; done
  echo -1 > $P/uke_lane_assign; run "ctl identidad fin" 1 $X $((0x7e))
fi
if [ $ST = 2 -o $ST = all ]; then
  echo "=== ETAPA 2: settle x2 (lane_assign del DT, patron)"
  for r in 1 2; do for st in 10 15 20 25 30 35 40 50; do
    echo $st > $P/uke_settle; run "S st=$st r$r 7e" 1 $X $((0x7e)); run "S st=$st r$r 76" 1 $X $((0x76))
  done; done; echo -1 > $P/uke_settle
fi
if [ $ST = 3 -o $ST = all ]; then
  echo "=== ETAPA 3: skew + settle, imagen normal"
  echo 1 > $P/uke_skew
  for st in 19 30; do echo $st > $P/uke_settle; run "K skew st=$st A 7e" 0 $X $((0x7e)); run "K skew st=$st A 76" 0 $X $((0x76)); done
  echo 0 > $P/uke_skew; echo -1 > $P/uke_settle
fi
echo "fallos SMMU/oops: $(dmesg | grep -acE 'Unhandled (context|stream) fault|Oops')"
echo "=== descarga"
for m in uke_camss uke_cam_camss uke_ov13b10 i2c_qcom_cci uke_cam_rear camcc_cliffs_uke uke_cam_camcc; do rmmod $m 2>&1 | head -1; done
echo "restan $(lsmod | grep -cE 'uke_cam|camcc|uke_camss|ov13|i2c_qcom_cci')"
REMOTE
kill "$DP" 2>/dev/null
echo "# fin; dmesg completo en $DL"
