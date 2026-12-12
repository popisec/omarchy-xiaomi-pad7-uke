#!/bin/bash
# test-scripts-release.sh (v8e) — 28-oct-2026: prueba EN EL PC (sin root, sin tocar la tablet) de scripts-release-ouke11.diff.
# Copia del de v8b. Toma COPIAS de los 3 scripts de la tablet (por defecto por scp, solo lectura; o un directorio como $1) — hoy son los
# parcheados por v8d (aceptan ouke5/8/9) —, les aplica el diff en un temporal y los ejecuta con `uname -r` FALSO (stub en PATH).
# Criterio: (a) ouke5, ouke9 y ouke10 parcheado == original; (b) ouke11 pasa la puerta y en camaras usa $U/ouke11/;
# (c) ouke11 sin el directorio ouke11 -> sale 0 sin insmod; (d) el original rechaza ouke11; ouke12 / no-senemos rechazados por los dos.
set -u
H=$(cd "$(dirname "$0")" && pwd)
P=$H/scripts-release-ouke11.diff
T=$(mktemp -d "${TMPDIR:-/tmp}/v8e-test.XXXXXX"); trap 'rm -rf "$T"' EXIT
if [ -n "${1:-}" ]; then cp -a "$1" "$T/orig"; else
  K=/home/usuario/proyectos/otro-proyecto/omarchy-uke/build/rootfs/uke-arch-root; IP=${UKE_IP:-uke}
  mkdir -p "$T/orig/usr/local/sbin" "$T/orig/usr/lib/uke-camaras"
  for f in usr/local/sbin/uke-audio-up.sh usr/local/sbin/uke-audio-amps-up.sh usr/lib/uke-camaras/uke-camaras-up.sh; do
    scp -q -i "$K" -o BatchMode=yes -o ConnectTimeout=8 "root@$IP:/$f" "$T/orig/$f" || { echo "no pude bajar /$f"; exit 2; }; done
fi
echo "originales: $(cd "$T/orig" && sha256sum usr/local/sbin/uke-audio-up.sh usr/local/sbin/uke-audio-amps-up.sh usr/lib/uke-camaras/uke-camaras-up.sh | cut -c1-16 | tr '\n' ' ')"
cp -a "$T/orig" "$T/pat"; patch -s -p1 -d "$T/pat" --no-backup-if-mismatch < "$P" || { echo "FALLA: el diff no aplica"; exit 1; }
OK=0; NG=0; g() { if [ "$2" = 1 ]; then echo "  PASA  $1"; OK=$((OK+1)); else echo "  FALLA $1"; NG=$((NG+1)); fi; }
for v in orig pat; do for f in "$T/$v"/usr/local/sbin/*.sh "$T/$v"/usr/lib/uke-camaras/*.sh; do bash -n "$f" || g "bash -n $v/${f##*/}" 0; done; done
# --- stubs ---
mkdir -p "$T/bin"
cat > "$T/bin/uname" <<'EOF'
#!/bin/sh
case "$1" in -r) echo "$FAKE_KREL";; *) echo Linux;; esac
EOF
cat > "$T/bin/id" <<'EOF'
#!/bin/sh
echo 0
EOF
for c in modprobe insmod v4l2-ctl; do printf '#!/bin/sh\necho "%s $*" >> "$ACT"\nexit 0\n' "$c" > "$T/bin/$c"; done
cat > "$T/bin/modinfo" <<'EOF'
#!/bin/sh
echo "modinfo $*" >> "$ACT"; exit 1
EOF
cat > "$T/bin/media-ctl" <<'EOF'
#!/bin/sh
echo "- entity 1: ov13b10 2-0010 (1 pad)"; echo "- entity 2: ov08d10 3-0036 (1 pad)"; echo "- entity 3: dw9714 2-000c (0 pad)"
EOF
chmod +x "$T/bin"/*
camprep() {  # $1 = orig|pat -> copia del script de camaras con rutas del sistema redirigidas a $T/sb
  sed -e "s|{UKE_CAM_DIR:-/usr/lib/uke-camaras}|{UKE_CAM_DIR:-$T/U}|" -e "s|/run/|$T/sb/run/|g" -e "s|/etc/uke/|$T/sb/etc/uke/|g" -e "s|/sys/|$T/sb/sys/|g" -e "s|/dev/media0|$T/sb/dev/media0|g" \
    "$T/$1/usr/lib/uke-camaras/uke-camaras-up.sh" > "$T/cam-$1.sh"; }
camrun() {  # $1 orig|pat  $2 krel  $3 con-dir(1|0)  $4 dir (ouke9|ouke11) -> imprime rc y acciones (rutas del temporal normalizadas)
  rm -rf "$T/sb" "$T/act"; mkdir -p "$T/sb/run" "$T/sb/etc/uke" "$T/sb/sys/bus/platform/devices/acb6000.isp/power" "$T/sb/dev" \
    "$T/sb/sys/bus/platform/devices/ac15000.qcom,cci0" "$T/sb/sys/bus/platform/drivers/simple-pm-bus"; rm -rf "$T/U"; mkdir -p "$T/U/${4:-ouke9}"
  : > "$T/sb/dev/media0"; [ "$3" = 1 ] || rmdir "$T/U/${4:-ouke9}"
  local out rc
  out=$(cd "$T" && env -u UKE_CAM_DIR PATH="$T/bin:$PATH" FAKE_KREL=$2 ACT="$T/act" timeout 30 bash "$T/cam-$1.sh" 2>&1); rc=$?
  echo "rc=$rc"; echo "$out" | sed "s|$T|T|g" | head -3; [ -f "$T/act" ] && sed "s|$T|T|g" "$T/act"; }
audrun() {  # $1 orig|pat $2 script $3 krel -> rc + primera linea de say
  rm -rf "$T/ar"; mkdir -p "$T/ar/var/log" "$T/ar/run" "$T/ar/proc" "$T/ar/etc/uke" "$T/ar/var/lib/uke"; : > "$T/ar/proc/modules"; : > "$T/ar/run/uke-audio-apm-ok"
  local out rc
  out=$(PATH="$T/bin:$PATH" UKE_AUDIO_PATH="$T/bin:$PATH" FAKE_KREL=$3 ACT="$T/act-a" UKE_AUDIO_ROOT="$T/ar" timeout 20 bash "$T/$1/usr/local/sbin/$2" --up 2>&1); rc=$?
  echo "rc=$rc $(echo "$out" | head -1 | cut -d' ' -f2-)"; }
camprep orig; camprep pat
K5=7.2.9-senemos.1.4054.3-ouke5; K8=7.2.9-senemos.1.4054.3-ouke8; K9=7.2.9-senemos.1.4054.3-ouke9; K10=7.2.9-senemos.1.4054.3-ouke10; K11=7.2.9-senemos.1.4054.3-ouke11; K12=7.2.9-senemos.1.4054.3-ouke12; KX=7.2.11-arch1-1
echo "== camaras =="
for k in $K5 $K8 $K9 $K10; do A=$(camrun orig $k 1 ${k##*-}); B=$(camrun pat $k 1 ${k##*-})
  [ "$A" = "$B" ] && g "${k##*-}: parcheado == original ($(echo "$B" | grep -c '^insmod') insmod)" 1 || { g "${k##*-}: parcheado == original" 0; diff <(echo "$A") <(echo "$B"); }; done
C=$(camrun pat $K11 1 ouke11); NI=$(echo "$C" | grep -c '^insmod'); N9=$(echo "$C" | grep '^insmod' | grep -c 'T/U/ouke11/')
[ "$NI" -gt 0 ] && [ "$NI" = "$N9" ] && echo "$C" | grep -q '^rc=0' && g "ouke11: pasa la puerta; $NI insmod, TODOS de \$U/ouke11/" 1 || { g "ouke11 usa \$U/ouke11 ($NI/$N9)" 0; echo "$C"; }
echo "$C" | grep '^insmod' | head -11 | sed 's/^/        /'
D=$(camrun pat $K11 0 ouke11); echo "$D" | grep -q '^rc=0' && ! echo "$D" | grep -q '^insmod' && g "ouke11 sin \$U/ouke11: sale 0 sin insmod ('$(echo "$D" | sed -n 2p)')" 1 || { g "ouke11 sin ouke10/" 0; echo "$D"; }
E=$(camrun orig $K11 1 ouke11); echo "$E" | grep -q 'kernel distinto' && ! echo "$E" | grep -q '^insmod' && g "(control) original con ouke11: rechaza" 1 || { g "(control) original con ouke11 rechaza" 0; echo "$E"; }
for k in $K12 $KX; do F=$(camrun pat $k 1 ouke11); echo "$F" | grep -q 'kernel distinto' && ! echo "$F" | grep -q '^insmod' && g "${k} rechazado (camaras)" 1 || g "$k rechazado (camaras)" 0; done
echo "== audio (puerta de release; el stub de modinfo falla => 'no encuentro el modulo' = la puerta se paso) =="
for s in uke-audio-up.sh uke-audio-amps-up.sh; do
  for k in $K5 $K9 $K10 $K11 $K12 $KX; do
    o=$(audrun orig $s $k); p=$(audrun pat $s $k); echo "    $s $k  orig: $o | pat: $p"
    case "$k" in
      "$K5"|"$K9"|"$K10") [ "$o" = "$p" ] && echo "$p" | grep -q 'no encuentro el modulo' && g "$s ${k##*-}: pasa la puerta igual que el original" 1 || g "$s ${k##*-} igual" 0 ;;
      "$K11") echo "$o" | grep -q 'no es senemos' && echo "$p" | grep -q 'no encuentro el modulo' && g "$s ouke11: original rechaza, parcheado pasa" 1 || g "$s ouke11" 0 ;;
      *) echo "$p" | grep -q 'no es senemos' && g "$s $k rechazado" 1 || g "$s $k rechazado" 0 ;;
    esac
  done
done
echo "parcheados: $(cd "$T/pat" && sha256sum usr/local/sbin/uke-audio-up.sh usr/local/sbin/uke-audio-amps-up.sh usr/lib/uke-camaras/uke-camaras-up.sh | cut -c1-16 | tr '\n' ' ')"
echo "TEST-SCRIPTS-RELEASE: $OK PASA / $NG FALLA"
[ "$NG" = 0 ]
