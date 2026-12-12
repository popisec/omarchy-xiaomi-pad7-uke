#!/bin/bash
# aplicar.sh — 23-oct-2026: aplica / revierte scripts-release-ouke8.diff EN LA TABLET (por SSH desde el PC). PREPARADO, NO EJECUTADO.
# Hace que los 3 scripts con puerta de release acepten ouke5 Y ouke8 (con ouke5 = v7/v8a el comportamiento no cambia: probado en el PC
# con test-scripts-release.sh, 15/15). Se puede aplicar YA con v8a en marcha; es requisito de v8b (sin el, audio y camaras no cargan).
#   /usr/local/sbin/uke-audio-up.sh:52       *senemos*ouke[45]*  ->  *senemos*ouke[458]*
#   /usr/local/sbin/uke-audio-amps-up.sh:93  idem
#   /usr/lib/uke-camaras/uke-camaras-up.sh:9 == ...-ouke5  ->  ouke5 (de $U) | ouke8 (de $U/ouke8/, que instala --pre-modules) | resto: no carga
# Modos (orquestador, con orden del dueno para --apply/--revert):
#   --status   (solo lectura) sha de los 3 ficheros: ORIGINAL / PARCHEADO / OTRO
#   --dry-run  (solo lectura) patch --dry-run en la tablet con el diff enviado por la entrada estandar
#   --apply    backup a /root/v8b-parches-backup-<TS>/ (cp -a, rutas completas) -> patch -p1 -d / -> sha + bash -n de los 3;
#              si algo no cuadra, restaura el backup solo. Exige los 3 ORIGINALES (no aplica sobre ficheros desconocidos).
#   --revert [DIR]  restaura desde DIR (por defecto el backup mas reciente) y comprueba los sha ORIGINALES.
# El repo tambien tiene copias (audio/boot/root/usr/local/sbin/*.sh, camaras/persist/uke-camaras-up.sh): se parchean aparte en el commit.
set -u
cd /home/usuario/proyectos/otro-proyecto/omarchy-uke || exit 1
H=deploy/optimizacion/kernel/v8b-parches
P=$H/scripts-release-ouke8.diff
KEY=build/rootfs/uke-arch-root
IP=${UKE_IP:-192.168.42.129}
SSHO="-i $KEY -o BatchMode=yes -o ConnectTimeout=8"
MODE=${1:---status}
[ -f "$P" ] || { echo "falta $P"; exit 2; }
DIFF_B64=$(base64 -w0 < "$P")
# PRUEBA EN EL PC: APLICAR_ROOT=<dir con copias> ejecuta el mismo cuerpo EN LOCAL sobre <dir> (sin SSH; backups en <dir>/root/)
if [ -n "${APLICAR_ROOT:-}" ]; then RUN() { env R="$APLICAR_ROOT" MODE="$MODE" ARG="${2:-}" DIFF_B64="$DIFF_B64" TS=$(date +%Y%m%d-%H%M%S%N) bash -s; }
else RUN() { timeout 120 ssh $SSHO root@$IP "R= MODE='$MODE' ARG='${2:-}' DIFF_B64='$DIFF_B64' TS=$(date +%Y%m%d-%H%M%S) bash -s"; }; fi
RUN "$@" <<'EOS'
set -u
F1=$R/usr/local/sbin/uke-audio-up.sh; F2=$R/usr/local/sbin/uke-audio-amps-up.sh; F3=$R/usr/lib/uke-camaras/uke-camaras-up.sh
O1=d1feae7092dc74aef578bc8ee0277fe4a92578b01f11d62aaf3b479ed89be2f9; N1=095b6df9c257602dc810c4255ddaefb5054a1470d17f91f03981edaf5aa5dd7e
O2=bdc51859645d8066ff61b10287868487f325e013f934e762e6d9d4269344cbf0; N2=967f352797ab16f6e02d435b091d2b10b08d8fe475bbf56ad64990943e0b7d09
O3=caa9099583df85504c119c7f6fff911d38c05a43fa78b9181b7a15894f14515e; N3=f5c71aeb22e0991fc8217a771fc5a5afd3b4edde78bf6405c919c98cac66af76
estado() {  # imprime y devuelve: 0 = los 3 originales, 1 = los 3 parcheados, 2 = mezcla/otro
  local i f o n s e no=0 nn=0
  for i in 1 2 3; do eval f=\$F$i o=\$O$i n=\$N$i
    s=$(sha256sum "$f" 2>/dev/null | cut -d' ' -f1)
    if [ "$s" = "$o" ]; then e=ORIGINAL; no=$((no+1)); elif [ "$s" = "$n" ]; then e=PARCHEADO; nn=$((nn+1)); else e="OTRO(${s:-falta})"; fi
    echo "  $e  $f"; done
  [ $no = 3 ] && return 0; [ $nn = 3 ] && return 1; return 2; }
dif() { echo "$DIFF_B64" | base64 -d; }   # sin fichero temporal: --status/--dry-run no escriben NADA en la tablet
echo "tablet: $(uname -r) $(uname -v | cut -d' ' -f1)"
case "$MODE" in
  --status) estado; echo "estado rc=$? (0 original, 1 parcheado, 2 otro)"; exit 0 ;;
  --dry-run) estado; patch -p1 -d "$R/" --dry-run < <(dif); exit $? ;;
  --apply)
    estado; r=$?
    [ $r = 1 ] && { echo "YA PARCHEADO: nada que hacer"; exit 0; }
    [ $r = 0 ] || { echo "ABORTADO: los ficheros no son los originales esperados (no se toca nada)"; exit 3; }
    patch -p1 -d "$R/" --dry-run < <(dif) >/dev/null || { echo "ABORTADO: patch --dry-run falla"; exit 3; }
    B=$R/root/v8b-parches-backup-$TS; mkdir -p "$B" || exit 4
    for f in $F1 $F2 $F3; do g=${f#$R}; mkdir -p "$B$(dirname "$g")" && cp -a "$f" "$B$g" || { echo "ABORTADO: backup de $f"; exit 4; }; done
    (cd "$B" && sha256sum ./usr/local/sbin/uke-audio-up.sh ./usr/local/sbin/uke-audio-amps-up.sh ./usr/lib/uke-camaras/uke-camaras-up.sh) > "$B/SHA256SUMS"
    sync; echo "backup: $B"
    patch -p1 -d "$R/" --no-backup-if-mismatch < <(dif) || echo "AVISO: patch rc!=0"
    estado; r=$?
    ok=1; [ $r = 1 ] || ok=0
    for f in $F1 $F2 $F3; do bash -n "$f" || ok=0; [ "$(stat -c %a "$f")" = 755 ] || ok=0; done
    if [ $ok = 1 ]; then sync; echo "APLICADO (backup en $B; revertir: aplicar.sh --revert $B)"; exit 0; fi
    echo "*** el resultado no es el esperado: RESTAURO el backup ***"
    for f in $F1 $F2 $F3; do cp -a "$B${f#$R}" "$f"; done; sync; estado; exit 5 ;;
  --revert)
    B=${ARG:-$(ls -1d "$R"/root/v8b-parches-backup-* 2>/dev/null | tail -1)}
    [ -n "$B" ] && [ -f "$B/SHA256SUMS" ] || { echo "ABORTADO: sin backup (${B:-ninguno})"; exit 3; }
    (cd "$B" && sha256sum -c --quiet SHA256SUMS) || { echo "ABORTADO: el backup $B no cuadra con su SHA256SUMS"; exit 3; }
    for f in $F1 $F2 $F3; do cp -a "$B${f#$R}" "$f" || exit 4; done; sync
    estado; r=$?; [ $r = 0 ] && { echo "REVERTIDO desde $B"; exit 0; }; echo "*** tras revertir no son los originales ***"; exit 5 ;;
  *) echo "modo desconocido: $MODE (--status|--dry-run|--apply|--revert [DIR])"; exit 2 ;;
esac
EOS
