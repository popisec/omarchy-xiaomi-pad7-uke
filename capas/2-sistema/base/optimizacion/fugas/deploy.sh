#!/bin/bash
# Muestreador de fugas en la propia tablet (24-oct, ram-optim). install | status | informe | revert
#   install : copia uke-fugas a /usr/local/bin y crea uke-fugas.service + .timer (cada 10 min de tablet despierta, Nice 19, idle IO)
#   status  : estado del timer y ultimas filas
#   informe : trae /var/log/uke-fugas (solo lectura) y ejecuta informe.py en el PC
#   revert  : quita timer, service y binario (deja los CSV)
set -eu
H=$(cd "$(dirname "$0")" && pwd); K=${UKE_KEY:-/home/usuario/proyectos/otro-proyecto/omarchy-uke/build/rootfs/uke-arch-root}; HOST=${UKE_HOST:-root@192.168.42.129}
S() { timeout 60 ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=8 "$HOST" "$@"; }
case "${1:-}" in
install)
  scp -q -i "$K" -o BatchMode=yes "$H/uke-fugas" "$HOST:/usr/local/bin/uke-fugas"
  S 'chmod 755 /usr/local/bin/uke-fugas
cat > /etc/systemd/system/uke-fugas.service <<EOF
[Unit]
Description=uke-fugas: muestra de memoria por proceso (deteccion de fugas)
[Service]
Type=oneshot
ExecStart=/usr/local/bin/uke-fugas
Nice=19
IOSchedulingClass=idle
EOF
cat > /etc/systemd/system/uke-fugas.timer <<EOF
[Unit]
Description=uke-fugas cada 10 min de tablet despierta
[Timer]
OnBootSec=5min
OnUnitActiveSec=10min
AccuracySec=1min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload && systemctl enable --now uke-fugas.timer && systemctl start uke-fugas.service
systemctl is-active uke-fugas.timer; wc -l /var/log/uke-fugas/*.csv' ;;
status) S 'systemctl list-timers uke-fugas.timer --no-pager; tail -5 /var/log/uke-fugas/$(date +%F).csv' ;;
informe)
  T=$(mktemp -d); S 'tar -C /var/log/uke-fugas -cf - .' | tar -C "$T" -xf -; python3 "$H/informe.py" "$T" "${@:2}"; rm -rf "$T" ;;
revert) S 'systemctl disable --now uke-fugas.timer; rm -f /etc/systemd/system/uke-fugas.{service,timer} /usr/local/bin/uke-fugas; systemctl daemon-reload; echo revertido' ;;
*) echo "uso: $0 install|status|informe|revert" >&2; exit 2 ;;
esac
