#!/bin/bash
# flash-dtbo-A-gated.sh — ciclo A (28-oct-2026): dtbo_a <- dtbo stock + 17 fragmentos (enfriamiento de CPU a cpufreq y ramoops con
# record-size 0x40000). boot_a (v8d) NO se toca. Imagen y gates: build/gates/mk-dtbo-a.sh, dtbo-termico-ramoops/GATES-dtbo-A.log,
# PRE-REGISTRO-dtbo-A-20261028.md. Motivo: registro-semana-20261028/termico.md y errores.md.
#
# NO EJECUTAR (salvo --check y --pre) sin: (1) orden del dueno, (2) fila pre-registrada en el ledger hermano con el sha de la imagen,
# (3) turno sistema y semaforo libre, (4) UNA escritura (dtbo_a), (5) >=3700 mV en fastboot, (6) lector ACM unico
# (build/gates/uke-consola-lector.sh), (7) uke-termico parado (pelearia con el kernel por cur_state): deploy/termico/deploy.sh revert,
# (8) fastboot puesto a mano por el dueno (Power + Vol-) tras un apagado limpio (en la tablet: sync; systemctl poweroff).
# Uso: bash build/gates/flash-dtbo-A-gated.sh [--check|--pre|--post|--rollback]   (sin argumento: flash)
set -u
set -o pipefail
cd /home/usuario/proyectos/otro-proyecto/omarchy-uke || exit 1
IMG=build/bootimg/dtbo-A-termico-ramoops-20261028.img
EI=1ac9c65f2c3171e5fbebdd6fb3acda154b89ef255784a1e77b50fe8978e7e9d6
SZ=603417
STOCK=build/backup-par-bueno/android-20261017/dtbo_b.img
ES=27e61d21fd6a0858135e322eef9e8a223f6612ad24b1913fd7d9d680d602b3d8
EB=8e31ef81507bb0b30d706496b9e3ed65c42b2f43e34ec255863d50345c1e7f03   # boot_a v8d (no se toca)
KEY=build/rootfs/uke-arch-root
IP=${UKE_IP:-192.168.42.129}
SSHO="-i $KEY -o BatchMode=yes -o ConnectTimeout=8"
PREOK=/var/tmp/uke-dtboA-pre-ok
MODE=${1:-flash}
TS=$(date +%Y%m%d-%H%M%S)
die() { echo "ABORTADO: $*"; exit "${2:-2}"; }
S() { timeout 60 ssh $SSHO root@$IP "$@"; }

pc_gates() {
  echo '== GATES DE PC =='
  [ -f "$IMG" ] && [ "$(sha256sum < "$IMG" | cut -d' ' -f1)" = "$EI" ] && [ "$(stat -c%s "$IMG")" = "$SZ" ] || die "imagen $IMG con sha o tamano distinto"
  echo "  OK  imagen nueva $EI ($SZ B)"
  [ -f "$STOCK" ] && [ "$(head -c 25165824 "$STOCK" | sha256sum | cut -d' ' -f1)" = "$ES" ] || die "dtbo stock de rollback con sha distinto"
  echo "  OK  rollback stock $ES"
  local n; n=$(sed -n '/^# ===FLASH-PATH-BEGIN===/,/^# ===FLASH-PATH-END===/p' "$0" | grep -c 'flash_one ')
  [ "$n" = 1 ] && sed -n '/^# ===FLASH-PATH-BEGIN===/,/^# ===FLASH-PATH-END===/p' "$0" | grep -q 'flash_one dtbo_a "$IMG"' || die "el camino de flash no es exactamente 1 escritura a dtbo_a"
  echo '  OK  camino de flash: 1 escritura (dtbo_a), boot_a intacto'
  grep -q '^  OK  fdtoverlay(base, cycle-a.dtbo) verde' build/gates/dtbo-termico-ramoops/GATES-dtbo-A.log || die "GATES-dtbo-A.log sin fdtoverlay verde"
  echo '  OK  GATES-dtbo-A.log con fdtoverlay verde'
}

fb_gates() {
  DEV=$(timeout 15 fastboot devices 2>/dev/null | head -1); [ -n "$DEV" ] || die "fastboot devices vacio" 3
  echo "device: $DEV"
  for v in battery-voltage current-slot slot-retry-count:a slot-retry-count:b slot-unbootable:a slot-successful:a; do
    timeout 15 fastboot getvar "$v" 2>&1 | grep -E "^$v" | head -1; done
  MV=$(timeout 15 fastboot getvar battery-voltage 2>&1 | grep -oE '[0-9]+' | head -1)
  [ -n "${MV:-}" ] && [ "$MV" -ge 3700 ] || die "bateria '${MV:-?}' mV < 3700" 4
  RB=$(timeout 15 fastboot getvar slot-retry-count:b 2>&1 | grep -E '^slot-retry-count:b' | head -1 | grep -oE '[0-9]+$')
  [ -n "${RB:-}" ] && [ "$RB" -ge 3 ] || die "slot-retry-count:b='${RB:-?}' < 3: hoy solo lectura" 5
  { [ -f /var/tmp/uke-consola-lector.pid ] && kill -0 "$(cat /var/tmp/uke-consola-lector.pid)" 2>/dev/null; } || die "lector ACM no armado (build/gates/uke-consola-lector.sh)" 6
  NR=$(pgrep -fc '^cat /dev/ttyACM' || true)   # el lector es «timeout 5 cat»: contar solo los cat; [ "${NR:-0}" -le 1 ] || die "$NR lectores ACM (debe ser UNICO)" 6
  echo "  OK  bateria $MV mV, retry b $RB, lector ACM unico"
}

flash_one() {
  echo "== ESCRITURA: $1 <- $2 =="
  timeout 600 fastboot flash "$1" "$2" 2>&1 | tail -2
  [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "ABORTADO: fastboot flash $1 rc!=0; NO reboot. Rollback: --rollback"; exit 7; }
}

wait_ssh() {
  local i UP
  for i in $(seq 1 15); do
    UP=$(timeout 12 ssh $SSHO -o ConnectTimeout=6 root@$IP 'uptime' 2>&1 | tail -1)
    case "$UP" in *up*) echo "arrancada: $UP"; return 0;; esac
    echo "reintento SSH $i: $UP"; sleep 12
  done
  return 1
}

pre() {
  echo '== --pre (SOLO LECTURA, tablet viva en v8d con dtbo stock) =='
  local R
  R=$(S "uname -v; systemctl is-active uke-termico; head -c 25165824 /dev/disk/by-partlabel/dtbo_a | sha256sum | cut -d' ' -f1; qbootctl 2>/dev/null | grep -A3 'SLOT _a' | grep Successful")
  echo "$R"
  echo "$R" | grep -q 'PREEMPT_DYNAMIC 2026-10-27' || die "la tablet no corre v8d"
  echo "$R" | grep -q "^$ES" || die "dtbo_a de la tablet != stock"
  echo "$R" | grep -qx 'active' && die "uke-termico activo: deploy/termico/deploy.sh revert antes del flash"
  date +%s > "$PREOK"; echo "  OK  --pre en verde"
}

post() {
  echo '== --post: relectura (hash al tamano EXACTO) y evidencia =='
  local R1 R2
  R1=$(S "head -c $SZ /dev/disk/by-partlabel/dtbo_a | sha256sum" | cut -d' ' -f1)
  [ "$R1" = "$EI" ] && echo "  OK  dtbo_a == ciclo A ($R1)" || echo "  *** dtbo_a releido '${R1:-vacio}' != $EI ***"
  R2=$(S "head -c 100663296 /dev/disk/by-partlabel/boot_a | sha256sum" | cut -d' ' -f1)
  echo "  boot_a (96 MiB) $R2 (v8d se compara al tamano de su imagen en el ledger #679)"
  S 'for z in /sys/class/thermal/thermal_zone*; do t=$(cat $z/type); case $t in cpu-*|cpuss-*) n=$(ls $z | grep -c "^cdev[0-9]*$"); echo "$t cdevs=$n";; esac; done | sort | uniq -c | head -20
     echo "ramoops record_size=$(cat /sys/module/ramoops/parameters/record_size) console=$(cat /sys/module/ramoops/parameters/console_size) pmsg=$(cat /sys/module/ramoops/parameters/pmsg_size)"
     ls /sys/fs/pstore/; uname -v; systemctl --failed --no-legend | head -5; dmesg | grep -i -E "thermal|ramoops|pstore|UKE-SENEMOS" | head -15' 2>&1 | tee "archivo/logs/dtboA-post-$TS.txt"
}

case "$MODE" in
--check) pc_gates; exit 0 ;;
--pre) pc_gates; pre; exit 0 ;;
--post) post; exit 0 ;;
--rollback) fb_gates; flash_one dtbo_a "$STOCK"; timeout 20 fastboot reboot; sleep 90; wait_ssh && S "head -c 25165824 /dev/disk/by-partlabel/dtbo_a | sha256sum"; exit 0 ;;
flash) ;;
*) die "modo desconocido $MODE" ;;
esac

pc_gates
[ -f "$PREOK" ] && [ $(( $(date +%s) - $(cat "$PREOK") )) -lt 10800 ] || die "falta --pre en verde de menos de 3 h"
fb_gates
echo '== 1 ESCRITURA: dtbo_a <- ciclo A (boot_a NO se toca; slot b intacto) =='
# ===FLASH-PATH-BEGIN===
flash_one dtbo_a "$IMG"
# ===FLASH-PATH-END===
timeout 20 fastboot set_active a 2>&1 | tail -1
timeout 20 fastboot reboot 2>&1 | tail -1
echo '== esperar arranque =='
sleep 90
wait_ssh || { echo "SIN SSH. ACM: tail -80 /var/tmp/uke-sesion-console.log. Volver: fastboot (Power + Vol-) y --rollback"; exit 8; }
post
