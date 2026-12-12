#!/bin/bash
# aplicar.sh (v8g) — 11-nov-2026: aplica / revierte scripts-release-ouke11.diff EN LA TABLET (por SSH desde el PC). PREPARADO, NO EJECUTADO.
# Copia de v8e-parches/aplicar.sh: «ORIGINAL» = los 3 scripts ya parcheados por v8e (aceptan ouke5/8/9/10; shas be9a85b4/f7ec45aa/52d5f46d medidos en la tablet 11-nov),
# «PARCHEADO» = ademas aceptan ouke11 (camaras de $U/ouke11/). Con v8e en marcha el comportamiento no cambia. Requisito de v8f.
# Modos: --status | --dry-run | --apply | --revert [DIR]  (ver v8b-parches/aplicar.sh). Por defecto UKE_IP=uke (Tailscale).
set -u
cd /home/usuario/proyectos/otro-proyecto/omarchy-uke || exit 1
H=deploy/optimizacion/kernel/v8g-parches
P=$H/scripts-release-ouke11.diff
KEY=build/rootfs/uke-arch-root
IP=${UKE_IP:-uke}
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
O1=be9a85b442dd0256a8e0c60f6d18bcda8e490fadfe7ddc84f911234d809a71aa; N1=b0ddaad1cf232935df29e0d618f1acff85e933b784714ce0a93b3f1aaad3f53c
O2=f7ec45aa083a04bd62f4171f8c86f9dd913976697d7dff121b60eafea7665ca5; N2=dd335b8f699abb99cea446a0f695c8b517f0d581cefc330439a5708522f22cae
O3=52d5f46df91de9639101c1148739c57d94b0356c7c494f1d4f7c24dceeb6c648; N3=80bedd8d6ad6f41c2693c3e9bd8e3df1cbb07c68b9acbabfa55e28bba304ea6e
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
    B=$R/root/v8g-parches-backup-$TS; mkdir -p "$B" || exit 4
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
    B=${ARG:-$(ls -1d "$R"/root/v8g-parches-backup-* 2>/dev/null | tail -1)}
    [ -n "$B" ] && [ -f "$B/SHA256SUMS" ] || { echo "ABORTADO: sin backup (${B:-ninguno})"; exit 3; }
    (cd "$B" && sha256sum -c --quiet SHA256SUMS) || { echo "ABORTADO: el backup $B no cuadra con su SHA256SUMS"; exit 3; }
    for f in $F1 $F2 $F3; do cp -a "$B${f#$R}" "$f" || exit 4; done; sync
    estado; r=$?; [ $r = 0 ] && { echo "REVERTIDO desde $B"; exit 0; }; echo "*** tras revertir no son los originales ***"; exit 5 ;;
  *) echo "modo desconocido: $MODE (--status|--dry-run|--apply|--revert [DIR])"; exit 2 ;;
esac
EOS
