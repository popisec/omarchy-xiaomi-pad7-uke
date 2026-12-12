#!/bin/bash
# uke-informe5: resumen automatico cada 5 min de tablet despierta (orden del dueño 26-oct: «informe cada 5 min, y luego los recoges»).
#   install [--esperar] : copia /usr/local/bin/uke-informe5 y crea uke-informe5.service + .timer (Nice 19, E/S idle)
#   recoger             : trae /var/log/uke-informes/ a build/logs/uke-informes/ (solo lectura en la tablet)
#   revert              : quita timer, service y binario (deja los CSV)
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$H" rev-parse --show-toplevel); K=$R/build/rootfs/uke-arch-root; HOST=${UKE_HOST:-root@uke}
S() { timeout 60 ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=10 "$HOST" "$@"; }
case "${1:-}" in
install)
  if [ "${2:-}" = --esperar ]; then until S true 2>/dev/null; do sleep 60; done; fi
  scp -q -i "$K" -o BatchMode=yes "$H/uke-informe5" "$HOST:/usr/local/bin/uke-informe5"
  S 'chmod 755 /usr/local/bin/uke-informe5
cat > /etc/systemd/system/uke-informe5.service <<EOF
[Unit]
Description=uke-informe5: resumen de consumo/memoria/kernel de los ultimos 5 min
[Service]
Type=oneshot
ExecStart=/usr/local/bin/uke-informe5
Nice=19
IOSchedulingClass=idle
EOF
cat > /etc/systemd/system/uke-informe5.timer <<EOF
[Unit]
Description=uke-informe5 cada 5 min de tablet despierta
[Timer]
OnBootSec=3min
OnUnitActiveSec=5min
AccuracySec=30s
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload && systemctl enable --now uke-informe5.timer && systemctl start uke-informe5.service
systemctl is-active uke-informe5.timer; cat /var/log/uke-informes/$(date +%F).csv' ;;
recoger)
  mkdir -p "$R/build/logs/uke-informes"; S 'tar -C /var/log/uke-informes -cf - .' | tar -C "$R/build/logs/uke-informes" -xf -
  ls -la "$R/build/logs/uke-informes" ;;
revert) S 'systemctl disable --now uke-informe5.timer; rm -f /etc/systemd/system/uke-informe5.{service,timer} /usr/local/bin/uke-informe5; systemctl daemon-reload; echo revertido' ;;
*) echo "uso: $0 install [--esperar]|recoger|revert" >&2; exit 2 ;;
esac
