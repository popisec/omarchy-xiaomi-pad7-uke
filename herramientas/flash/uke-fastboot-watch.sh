#!/bin/bash
# uke-fastboot-watch.sh — saca a la tablet de fastboot AUTOMÁTICAMENTE.
#
# POR QUE EXISTE. **En fastboot la tablet NO CARGA** (medido el 26-sep: `fastboot getvar
# battery-voltage` da 3662 -> 3655 mV en dos minutos, o sea que se DESCARGA). Y cada arranque que
# falla acaba ahí: el ABL agota el contador del slot b y cae a fastboot, donde la tablet se queda
# drenando hasta apagarse. Pasó el 26-sep: se quedó sin batería en mitad de una prueba, desapareció
# del USB y hubo que esperar a que volviera. Este vigilante la devuelve a Ubuntu (que SÍ carga) en
# cuanto la ve en fastboot.
#
# QUE HACE al detectar fastboot:
#   1. lee el estado (current-slot, retry-count y unbootable de los dos slots) y la tensión de
#      batería, y lo apunta en el log
#   2. `set_active a` + `set_active b` -> el contador vuelve a 7 y el slot deja de ser unbootable
#   3. `reboot` -> arranca Ubuntu y empieza a cargar
#   4. si vuelve a caer a fastboot (o sea: el par flasheado está roto), tras UKE_MAX_INTENTOS
#      restaura el **par bueno conocido** para no dejarla en un bucle
#
# PAUSA. Si existe el fichero /tmp/uke-fastboot-watch.pause, NO toca nada: solo observa y apunta.
# Es para cuando se está probando a propósito un par nuevo y la caída a fastboot es el resultado
# esperado (si no, el vigilante competiría con la prueba).
#   pausar:   touch /tmp/uke-fastboot-watch.pause
#   reanudar: rm -f /tmp/uke-fastboot-watch.pause
#
# Uso: setsid nohup bin/uke-fastboot-watch.sh >/dev/null 2>&1 &
set -u
S21=/home/usuario/trabajo/ramaa/s21
LOG=/home/usuario/proyectos/otro-proyecto/uke-fastboot-watch.log
PAUSA=/tmp/uke-fastboot-watch.pause
FB=$(command -v fastboot || echo /opt/android-sdk/platform-tools/fastboot)
# par bueno (26-sep noche): el par vigente del WiFi, con el pool de rebote (boot s244-bounce + dtbo s229)
#   (antes: boot s215-wdt + dtbo s220, de la era FASE 3 sin WiFi; re-apuntado a mano)
BOOT_OK="$S21/avb/boot-s244-bounce.img"
DTBO_OK="$S21/dtbo-gpu/s229-boot-dtbo-wifi-wpss.img"
SHA_BOOT_OK=ffff8c51265ff03c84cff15ffdb275f396a666a491eb5d67580be705321db99e
SHA_DTBO_OK=d2a29ea524707e322c9054c5ada5730394215367b7ee82974e317ca08f1ac728
INTERVALO=${UKE_FB_INTERVALO:-15}      # segundos entre sondeos
MAX_INTENTOS=${UKE_FB_MAX_INTENTOS:-3} # caídas seguidas antes de restaurar el par bueno

mkdir -p "$(dirname "$LOG")"
say() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*" >> "$LOG"; }

# --- el par bueno tiene que estar y ser el que creemos, o no se restaura nada ---
if [ "$(sha256sum "$BOOT_OK" 2>/dev/null | cut -d' ' -f1)" != "$SHA_BOOT_OK" ]; then
    say "AVISO: el boot del par bueno no está o su sha no cuadra: NO se restaurará ($BOOT_OK)"
    BOOT_OK=""
fi
if [ "$(sha256sum "$DTBO_OK" 2>/dev/null | cut -d' ' -f1)" != "$SHA_DTBO_OK" ]; then
    say "AVISO: el dtbo del par bueno no está o su sha no cuadra: NO se restaurará ($DTBO_OK)"
    DTBO_OK=""
fi

say "vigilante de fastboot arrancado (sondeo cada ${INTERVALO}s, ${MAX_INTENTOS} intentos antes de restaurar)"
say "  par bueno: $(basename "${BOOT_OK:-NINGUNO}") + $(basename "${DTBO_OK:-NINGUNO}")"

estado() {   # imprime el estado de slots y la tensión
    local v
    for v in current-slot slot-retry-count:a slot-unbootable:a slot-retry-count:b slot-unbootable:b battery-voltage; do
        printf '    %-22s %s\n' "$v" "$(timeout 12 "$FB" getvar "$v" 2>&1 | head -1)"
    done
}

# en_ubuntu: la tablet ha arrancado Ubuntu (gadget USB o red). Es la UNICA señal que resetea la
# cuenta de caidas: antes se reseteaba con solo "no estar en fastboot", y como tras cada reboot la
# tablet pasa unos segundos ni-en-fastboot-ni-en-Ubuntu, el contador nunca llegaba a 3 y el vigia
# reiniciaba en bucle sin restaurar el par bueno (visto el 26-sep noche, 19:03-19:08).
en_ubuntu() { lsusb 2>/dev/null | grep -q '1d6b:0104' || ping -c1 -W1 192.168.42.129 >/dev/null 2>&1; }

intentos=0
while :; do
    if en_ubuntu; then
        [ "${intentos:-0}" -ne 0 ] && say "  la tablet arranco Ubuntu: cuenta de caidas a 0 (era $intentos)"
        intentos=0
        sleep "$INTERVALO"
        continue
    fi
    if ! timeout 10 "$FB" devices 2>/dev/null | grep -q .; then
        sleep "$INTERVALO"               # ni Ubuntu ni fastboot (arrancando): NO se resetea la cuenta
        continue
    fi

    say "FASTBOOT detectado"
    estado | while IFS= read -r l; do say "$l"; done

    if [ -e "$PAUSA" ]; then
        say "  PAUSA activa ($PAUSA): no toco nada. Recuerda que en fastboot NO carga."
        sleep "$INTERVALO"
        continue
    fi

    intentos=$((intentos + 1))
    say "  intento $intentos/$MAX_INTENTOS: reinicio contadores y arranco (en fastboot no carga)"

    if [ "$intentos" -ge "$MAX_INTENTOS" ] && [ -n "$BOOT_OK" ] && [ -n "$DTBO_OK" ]; then
        say "  $intentos caídas seguidas: el par flasheado está roto -> restauro el par bueno"
        timeout 200 "$FB" flash boot_b "$BOOT_OK" 2>&1 | tail -1 | while IFS= read -r l; do say "    $l"; done
        timeout 200 "$FB" flash dtbo_b "$DTBO_OK" 2>&1 | tail -1 | while IFS= read -r l; do say "    $l"; done
        intentos=0
    fi

    timeout 20 "$FB" set_active a 2>&1 | tail -1 >/dev/null
    timeout 20 "$FB" set_active b 2>&1 | tail -1 >/dev/null
    say "  contadores: $(timeout 12 "$FB" getvar slot-retry-count:b 2>&1 | head -1)"
    timeout 20 "$FB" reboot 2>&1 | tail -1 >/dev/null
    say "  reboot lanzado; si vuelve a fastboot en <90 s es que el par no arranca"
    sleep 90
done
