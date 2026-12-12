#!/bin/bash
# uke-console-cap.sh — captura permanente de la consola de la tablet.
#
# POR QUE EXISTE (25-sep): la evidencia de FASE 3 son los prints UKE-CM3DBG del kernel
# (a6xx_gmu.c:312/950/1384) y salen por DRM_DEV_INFO = nivel 6. El CM3 del GMU **cuelga sin
# panic** (wedge del bus), asi que cuando eso pasa no hay pstore, no hay ramoops y el dmesg
# por SSH es inalcanzable: la UNICA copia de esas lineas es lo que salga por la consola.
# Segundo motivo: si nadie lee el /dev/ttyACM0, los write() del kernel de la tablet se pueden
# bloquear con el buffer lleno (el bug X9DUMP-block, ledger #268/#269).
#
# Canal: la tablet lleva `console=ttyGS0,115200` en la cmdline; el gadget USB expone acm.usb0
# ademas de ncm.usb0, y el PC lo ve como /dev/ttyACM0 (driver cdc_acm, grupo uucp).
#
# El nivel de consola de la TABLET tiene que estar en 7 o los UKE-CM3DBG no salen:
#   ssh root@192.168.42.129 'dmesg -n 7'
# (bin/uke-postreset-s215.sh lo deja asi en su paso 1; antes ponia `dmesg -n 1`, que los
#  silenciaba justo a ellos.)
#
# Uso: setsid nohup bin/uke-console-cap.sh >/dev/null 2>&1 &
LOG=/home/usuario/proyectos/otro-proyecto/uke-ubuntu_console.log
DEV=${UKE_CONSOLE_DEV:-/dev/ttyACM0}
mkdir -p "$(dirname "$LOG")"
while true; do
    # se reabre en cada vuelta: tras un reinicio de la tablet el gadget se re-enumera y el
    # descriptor viejo deja de valer; reabrir por ruta lo recupera solo.
    cat "$DEV" >> "$LOG" 2>/dev/null
    sleep 1
done
