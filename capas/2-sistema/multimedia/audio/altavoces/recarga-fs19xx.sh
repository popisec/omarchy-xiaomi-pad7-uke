#!/bin/bash
# recarga-fs19xx.sh KO — EN la tablet, como root (23-oct-2026): cambia uke_fs19xx.ko EN CALIENTE sin reiniciar y sin tocar el codec/SoundWire.
#   Para PipeWire del usuario (el micro «siempre abierto» tiene hw:UKE,2 abierto) -> modprobe -r uke_audio_e9a (~15 s de timeouts del APM)
#   -> modprobe -r uke_fs19xx -> copia KO a extra/ (copia del anterior en /root/uke-altavoces/) -> depmod -> modprobe uke_fs19xx (4 DEVID)
#   -> modprobe uke_audio_e9a -> mezclador PRIMARY_TDM_RX_0 ON + ruta de micro amic1 -> arranca PipeWire del usuario.
# Para ante cualquier Oops/BUG en dmesg (no seguir descargando tras un oops: reiniciar, con el OK del dueño). Salida 0 = VERDE.
set -u
KO=${1:?uso: $0 /root/uke-altavoces/uke_fs19xx.ko}; U=omarchy; ID=$(id -u $U); D=/root/uke-altavoces; mkdir -p $D
EX=/lib/modules/$(uname -r)/extra/uke_fs19xx.ko
say() { echo "$(date +%T) recarga: $*"; }
oops() { dmesg | tail -n +$((MARK+1)) | grep -E -q 'Oops|BUG:|Internal error|Call trace|Unable to handle' && { say "ROJO: oops/traza en dmesg tras empezar: PARO (reiniciar con OK del dueño)"; dmesg | tail -n +$((MARK+1)) | grep -E -A3 'Oops|BUG:|Internal error|Call trace|Unable' | head -20; exit 3; }; return 0; }
upw() { XDG_RUNTIME_DIR=/run/user/$ID runuser -u $U -- systemctl --user "$@"; }
[ -s "$KO" ] || { say "no existe $KO"; exit 1; }
[ "$(modinfo -F vermagic "$KO" | cut -d' ' -f1)" = "$(uname -r)" ] || { say "vermagic de $KO != $(uname -r)"; exit 1; }
modinfo -F parm "$KO" | grep -q '^uke_fs_rx_dup:' || { say "$KO no trae uke_fs_rx_dup"; exit 1; }
grep -q '^uke_audio_e9a ' /proc/modules || { say "uke_audio_e9a no esta cargado (¿e8b?): no sigo"; exit 1; }
MARK=$(dmesg | wc -l); sync
cp -n "$EX" "$D/uke_fs19xx.ko.$(sha256sum "$EX" | cut -c1-8)"; say "copia del .ko actual: $(ls $D/uke_fs19xx.ko.* | tr '\n' ' ')"
say "paro PipeWire de $U"; upw stop pipewire.socket pipewire-pulse.socket wireplumber pipewire-pulse pipewire; sleep 1
fuser -v /dev/snd/* 2>&1 | grep -v '^ *USER' | head; 
say "modprobe -r uke_audio_e9a (espera ~15 s)"; timeout 90 modprobe -r uke_audio_e9a || { say "ROJO: no se descargo e9a"; oops; upw start pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber; exit 3; }
oops
modprobe -r uke_fs19xx || { say "ROJO: no se descargo uke_fs19xx"; exit 3; }
oops; install -m 0644 "$KO" "$EX"; depmod -a; say "instalado $(sha256sum "$EX" | cut -c1-16)"
modprobe uke_fs19xx || { say "ROJO: modprobe uke_fs19xx"; exit 3; }
for i in $(seq 20); do [ "$(dmesg | tail -n +$((MARK+1)) | grep -c 'uke-fs19xx 4-003.*DEVID')" -ge 4 ] && break; sleep 1; done
say "amps: $(dmesg | tail -n +$((MARK+1)) | grep -c 'uke-fs19xx 4-003.*DEVID')/4; rx_dup=$(cat /sys/module/uke_fs19xx/parameters/uke_fs_rx_dup) vol=$(cat /sys/module/uke_fs19xx/parameters/uke_fs_vol)"
oops
modprobe uke_audio_e9a || { say "ROJO: modprobe uke_audio_e9a"; exit 3; }
for i in $(seq 30); do grep -q UKE /proc/asound/cards && break; sleep 1; done
grep -q UKE /proc/asound/cards || { say "ROJO: no aparece la tarjeta UKE"; oops; exit 3; }
amixer -c UKE cset name='PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' on >/dev/null && say "mezclador ON" || say "AMARILLO: mezclador"
[ -x /usr/local/sbin/uke-mic-route.sh ] && /usr/local/sbin/uke-mic-route.sh --apply amic1 >/dev/null 2>&1 && say "ruta amic1" || say "AMARILLO: ruta de micro"
oops
upw reset-failed pipewire.socket pipewire pipewire-pulse.socket pipewire-pulse wireplumber >/dev/null 2>&1
upw start pipewire.socket pipewire-pulse.socket pipewire pipewire-pulse wireplumber; sleep 4
XDG_RUNTIME_DIR=/run/user/$ID runuser -u $U -- pw-cli ls Node 2>/dev/null | grep -o 'node.name = "uke-[a-z-]*"' | sort -u | tr '\n' ' '; echo
dmesg | tail -n +$((MARK+1)) | grep -E 'uke-fs19xx|fs19xx-codec' | tail -8
oops; say "VERDE"
