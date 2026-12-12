#!/bin/bash
# Re-empareja el Focus Pen: copia el bond viejo, `remove`, agente NoInputNoOutput + scan LE, pair/trust/connect.
# Cuándo: el lápiz conecta pero el cifrado falla con «PIN or Key Missing» (btmon) y bluetoothd repite
# «input-hog profile accept failed» cada intento: el lápiz olvidó la clave y la tablet sigue con la vieja (10-dic-2026).
# Sin `remove` el `pair` falla con AlreadyExists. El lápiz se anuncia unos segundos al despegarlo/pegarlo o al usarlo.
# La copia del bond (contiene la LTK) queda en /root/lapiz-repar/bond-<fecha>/ y NUNCA va al repo.
M=02:00:5e:00:00:xx; D=/root/lapiz-repar; L=$D/repar.log; T=${LAPIZ_REPAR_TIMEOUT:-400}
mkdir -p $D; chmod 700 $D; rm -f $D/fifo; mkfifo $D/fifo
for c in /var/lib/bluetooth/*/$M; do [ -d "$c" ] && cp -a "$c" "$D/bond-$(date +%Y%m%d-%H%M%S)"; done
systemctl stop uke-lapiz
( exec 3<>$D/fifo; timeout $T bluetoothctl <&3 >$D/bt.log 2>&1 ) &
exec 4>$D/fifo
echo "armado $(date +%T)" >$L
echo "agent NoInputNoOutput" >&4; echo "default-agent" >&4
echo "remove $M" >&4; sleep 2
echo "pairable on" >&4; echo "scan le" >&4
ok=0
for i in $(seq 1 $((T*2-60))); do
  if sed "s/\x1b\[[0-9;]*m//g" $D/bt.log | grep -a -q "NEW.*Device $M"; then
    echo "visto $(date +%T)" >>$L
    echo "scan off" >&4; sleep 1
    echo "pair $M" >&4; sleep 10
    echo "trust $M" >&4; echo "connect $M" >&4; sleep 8
    ok=1; break
  fi
  sleep 0.5
done
[ $ok = 0 ] && echo "no visto $(date +%T)" >>$L && echo "scan off" >&4
echo "pairable off" >&4; echo quit >&4; sleep 1
bluetoothctl info $M | grep -E "Paired|Bonded|Trusted|Connected|Battery" >>$L
sed "s/\x1b\[[0-9;]*m//g" $D/bt.log | grep -aiE "pair|fail|error|success|remov" | tail -15 >>$L
systemctl start uke-lapiz
echo "fin $(date +%T)" >>$L
