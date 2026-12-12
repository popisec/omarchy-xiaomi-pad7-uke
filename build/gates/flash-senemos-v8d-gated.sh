#!/bin/bash
# flash-senemos-v8d-gated.sh — «v8d» (27-oct-2026): kernel build10 = build9 (v8c) + Landlock + PREEMPT_DYNAMIC + NR_CPUS 16 + NUMA=n +
# ZRAM_MULTI_COMP + parche icc_core.uke_sync_nodrv (por defecto 0) con RELEASE NUEVA 7.2.9-senemos.1.4054.3-ouke9 (ABI nueva: TODOS los .ko
# cambian; los ouke8 se rechazan por vermagic) + el MISMO initramfs embebido (v8c af355bb9) + la MISMA cmdline que v8c (byte a byte).
# Derivado de flash-senemos-v8b-gated.sh (el ultimo que instalo una release nueva de modulos) + G13 de v8c (RCU) + G14 (v8d).
# Informe: docs/informes/kernel/KERNEL-V8D-LISTO-20261027.md. NO EJECUTADO NUNCA salvo --check (PC) y --verify-modules/--pre en modo lectura.
#
# NO EJECUTAR (salvo --check) sin: (1) orden EXPRESA del dueno, (2) fila pre-registrada en el ledger hermano con el sha del boot v8d,
# (3) semaforo inter-proyecto libre + turno de tablet (recurso sistema), (4) presupuesto: UNA escritura (boot_a), (5) >=3700 mV en fastboot
# y cargador de pared, (6) fastboot puesto a mano por el dueno (Power + Vol-) tras un APAGADO LIMPIO.
#
# ORDEN (tablet en v8c, por SSH):
#   0) bash deploy/optimizacion/kernel/v8d-parches/aplicar.sh --apply      (los scripts aceptan ouke5/ouke8 y ademas ouke9; inocuo con v8c)
#   1) bash build/gates/flash-senemos-v8d-gated.sh --pre-modules   (escribe en la tablet: /lib/modules/…-ouke9 + /usr/lib/uke-camaras/ouke9)
#   2) bash build/gates/flash-senemos-v8d-gated.sh --pre           (SOLO LECTURA: v8c vivo, fs clean, scripts parcheados, modulos ouke9 OK)
#   3) lector ACM armado (build/gates/uke-consola-lector.sh), vigia en pausa; en la tablet: sync; systemctl poweroff; el dueno: Power+Vol-
#   4) bash build/gates/flash-senemos-v8d-gated.sh                 (gates fastboot -> 1 escritura boot_a -> set_active a -> reboot -> --post)
# Rollback: --rollback v8c (1 escritura, boot_a <- 75842b16; arranca con los modulos ouke8, que siguen instalados). --rollback v8b (28ce7ec3, release ouke8 como v8c: sus modulos siguen instalados).
# Uso: bash build/gates/flash-senemos-v8d-gated.sh [--check|--pre-modules|--verify-modules|--pre|--post|--undo-modules|--rollback v8c|v8b]
set -u
set -o pipefail
cd /home/usuario/proyectos/otro-proyecto/omarchy-uke || exit 1
BK=build/backup-par-bueno/android-20261017
BOOT=build/bootimg/boot-uke-senemos-7.2.9-v8d.img
EB=8e31ef81507bb0b30d706496b9e3ed65c42b2f43e34ec255863d50345c1e7f03
KGZ_SHA=78e28a30483d6f98e878ba624210d8efdee80a0df4b0ed5759703b1dcea38509   # Image.gz build10
RB_V8C=build/bootimg/boot-uke-senemos-7.2.9-v8c.img
EB_V8C=75842b16800a9ca2e77a424c0b404a5fadaae9f76c187730a58c40806e1d1e6b
RB_V8B=build/bootimg/boot-uke-senemos-7.2.9-v8b.img
EB_V8B=28ce7ec3a29f46c07ce225be0b6eef650dcf5fe392fccde2d63370d135e67db3
DTBO_STOCK=$BK/dtbo_b.img
ED_STOCK=27e61d21fd6a0858135e322eef9e8a223f6612ad24b1913fd7d9d680d602b3d8
DTBO_S288=$BK/dtbo_a.img
ED_S288=69c82e7beb80d7a89d065882615f358c1371b8fc110ca404d7fd81bd4989b214
KREL=7.2.9-senemos.1.4054.3-ouke9
KREL_PREV=7.2.9-senemos.1.4054.3-ouke8
UV_V8C="#9 SMP PREEMPT 2026-10-24 12:00:00 UTC"   # uname -v de v8c (lo que --pre exige)
UV_V8D="#10 SMP PREEMPT_DYNAMIC 2026-10-27 12:00:00 UTC"   # uname -v de v8d (lo que --post exige)
KD=kernel/pokes/optim-ouke6
TB=$KD/v8d-propios/modules-$KREL-con-propios.tar.zst
ETB=9e80580024df4218282cb3ba49d293190d72fe86450f9ee09550e3a55892242b
PROPIOS=$KD/v8d-propios/propios-ouke9.sha256
NKO_LIB=1149     # .ko en lib/modules/…-ouke9 del tarball (arbol + 15 propios en extra/updates)
NKO_CAM=11       # .ko en usr/lib/uke-camaras/ouke9 (insmod por ruta desde uke-camaras-up.sh parcheado)
PARCHES=deploy/optimizacion/kernel/v8d-parches
# sha de los 3 scripts YA PARCHEADOS (v8d-parches/aplicar.sh): uke-audio-up.sh, uke-audio-amps-up.sh, uke-camaras-up.sh
SCR_OK="b793502df2659db36e732f9ab86be85c5e0689ce9f4595b1fb319f09c8ba8ce1 /usr/local/sbin/uke-audio-up.sh
f40d971d3401f17a76a1ffa5a49ed6da70a90c1c80c4c3f60a85f631ec7ca626 /usr/local/sbin/uke-audio-amps-up.sh
9a6dfc525118c512c91ee4182178d7f54bb80eb16f9acd31eeba629250840202 /usr/lib/uke-camaras/uke-camaras-up.sh"
DT=kernel/pokes/senemos-7.2.9/dt
GEN=kernel/pokes/optim-ouke6/linux-7.2.9/native-generated-v2
KEY=build/rootfs/uke-arch-root
IP=${UKE_IP:-192.168.42.129}   # RNDIS (USB) por defecto; con Tailscale: UKE_IP=uke
SSHO="-i $KEY -o BatchMode=yes -o ConnectTimeout=8"
PREOK=/var/tmp/uke-v8d-pre-ok           # marcador de --pre en verde (el flash lo exige con < 3 h; FORCE_NOPRE=1 solo con orden del dueno)
PRELSMOD=/var/tmp/uke-v8d-pre-lsmod.txt # modulos cargados en v8c (lo guarda --pre; --post compara)
MODE=${1:-flash}
TS=$(date +%Y%m%d-%H%M%S)

die() { echo "ABORTADO: $*"; exit "${2:-2}"; }

pc_gates() {
  echo '== GATES DE PC (shas + admision del DT por el transform de uke-abl.c, port propio + modulos ouke9) =='
  local nw nb
  nw=$(sed -n '/^# ===FLASH-PATH-BEGIN===/,/^# ===FLASH-PATH-END===/p' "$0" | grep -c 'flash_one dtbo_a')
  nb=$(sed -n '/^# ===FLASH-PATH-BEGIN===/,/^# ===FLASH-PATH-END===/p' "$0" | grep -c 'flash_one boot_a')
  [ "$nw" = 0 ] && [ "$nb" = 1 ] || die "el camino de prueba escribe dtbo_a ($nw) o no escribe boot_a una vez ($nb)"
  echo '  OK  gate estatico: el camino de prueba tiene 1 escritura (boot_a) y 0 a dtbo_a'
  ! fdtdump "$GEN/usb.dtbo" 2>/dev/null | grep -q 'usb-psy-name' || die "usb.dtbo v2 aun lleva usb-psy-name"
  fdtdump "$GEN/usb.dtbo" 2>/dev/null | grep -q 'dr_mode = "peripheral"' || die "usb.dtbo v2 sin dr_mode peripheral"
  echo '  OK  overlay USB v2: sin usb-psy-name, dr_mode peripheral'
  [ "$(stat -c%s "$BOOT")" = 100663296 ] || die "boot v8d no mide 100663296 B (particion)"
  [ "$(sha256sum "$BOOT" | cut -d' ' -f1)" = "$EB" ] || die "BOOT v8d SHA MISMATCH"
  [ "$(cut -d' ' -f1 "$BOOT.sha256")" = "$EB" ] || die "$BOOT.sha256 no coincide"
  [ "$(sha256sum "$RB_V8C" | cut -d' ' -f1)" = "$EB_V8C" ] || die "rollback v8c SHA MISMATCH"
  [ "$(sha256sum "$RB_V8B" | cut -d' ' -f1)" = "$EB_V8B" ] || die "rollback v8b SHA MISMATCH"
  [ "$(sha256sum "$DTBO_STOCK" | cut -d' ' -f1)" = "$ED_STOCK" ] || die "DTBO STOCK SHA MISMATCH"
  [ "$(sha256sum "$DTBO_S288" | cut -d' ' -f1)" = "$ED_S288" ] || die "DTBO s288 SHA MISMATCH"
  [ "$(stat -c%s "$DTBO_STOCK")" = 25165824 ] || die "dtbo stock no mide 24 MiB (particion completa)"
  echo '  OK  shas: boot v8d, rollback v8c/v8b, dtbo stock (24 MiB) y s288'
  # cabecera: cmdline == v8c byte a byte; kernel == Image.gz build10; release ouke9 #10 2026-10-27; cpio v8a embebido byte a byte, el viejo no
  python3 -I - "$BOOT" "$RB_V8C" "$KGZ_SHA" <<'EOF' || exit 2
import gzip, hashlib, struct, sys, re
b, va = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read()
cmd = lambda x: x[44:44 + 1536].split(b'\0')[0]
assert cmd(b) == cmd(va), 'cmdline v8d != cmdline v8c'
c = cmd(b).split()
for t in (b'hung_task_timeout_secs=20', b'hung_task_panic=0', b'watchdog_thresh=10', b'printk.always_kmsg_dump=0'):
    assert t not in c, 'token muerto %r' % t
assert c[-1] == b'cpufreq.default_governor=schedutil'
for t in (b'cpuidle.governor=teo', b'audit=0', b'rdinit=/ukeinit', b'panic=10', b'console=ttyGS0,115200', b'console=tty0', b'clk_ignore_unused',
          b'pd_ignore_unused', b'regulator_ignore_unused', b'msm.separate_gpu_kms=1', b'fw_devlink.strict=0', b'systemd.unit=multi-user.target'):
    assert c.count(t) == 1, 'REQUIRED %r x%d' % (t, c.count(t))
ks = struct.unpack_from('<I', b, 8)[0]
k = b[4096:4096 + ks]
assert hashlib.sha256(k).hexdigest() == sys.argv[3], 'kernel != Image.gz build10'
raw = gzip.decompress(k)
assert b'Linux version 7.2.9-senemos.1.4054.3-ouke9 (omarchy-uke@pc) (clang version 23.1.4, LLD 23.1.4) #10 SMP PREEMPT_DYNAMIC 2026-10-27 12:00:00 UTC' in raw
assert sorted(set(re.findall(rb'7\.2\.9-senemos[^\x00\n ]* SMP preempt mod_unload aarch64', raw))) == [b'7.2.9-senemos.1.4054.3-ouke9 SMP preempt mod_unload aarch64']
cp = open('kernel/pokes/optim-ouke6/v8a/uke-k34-fw-v8a-initramfs.cpio.gz', 'rb').read()
assert hashlib.sha256(cp).hexdigest() == 'af355bb9e46df36ac969473bfdb4d29ded3c4f7e756521fd60bc31d1d5d21591', 'cpio v8a sha'
assert raw.count(cp) == 1, 'cpio v8a (af355bb9) no embebido byte a byte en el Image'
assert raw.count(open('build/init/uke-k34-fw-k52b2-initramfs.cpio.gz', 'rb').read()) == 0, 'el cpio VIEJO (noload) esta embebido'
d = gzip.decompress(cp)
assert b'V8-FSCK: rc=' in d and b'bin/e2fsck\0' in d and b'if ! mount -t ext4 -o ro "/dev/$UBUNTU" /mnt/ubuntu' in d
print('  OK  boot v8d: cmdline == v8c (== v8b == v8a) byte a byte (REQUIRED x1, sin tokens muertos, schedutil al final); kernel = Image.gz build10;')
print('      release ouke9 #10 2026-10-27 (vermagic unico ouke9); cpio v8a af355bb9 embebido byte a byte (ukeinit sin noload + e2fsck); cpio viejo x0')
EOF
  python3 -I - "$DTBO_STOCK" <<'EOF' || exit 2
import struct, sys, hashlib
b = open(sys.argv[1], 'rb').read()
m, tot, hs, es, n, off = struct.unpack('>6I', b[:24])
assert m == 0xd7b7ab1e and n == 1, 'tabla DT inesperada'
sz, o = struct.unpack('>2I', b[off:off+8])
h = hashlib.sha256(b[o:o+sz]).hexdigest()
assert h == 'e8f991e3324048ee3915fe8342c0b599c630ee2baf8929d4670820b388ecbcfc', 'entrada dtbo stock != verificada: ' + h
assert b'Uke based on SM8635' in b[o:o+sz]
print('  OK  dtbo stock: 1 entrada, sha e8f991e3 (la verificada), modelo Uke')
EOF
  local ok=0 x
  for x in "live-android-os3.dtb bootargs-live-android.txt" "abl-2-dtbo_b-0.dtb bootargs-captura-L52.txt" \
           "abl-3-dtbo_b-0.dtb bootargs-captura-L52.txt" "abl-1-dtbo_b-0.dtb bootargs-captura-L52.txt"; do
    set -- $x
    if python3 -I $DT/check-uke-abl.py $DT/$1 $DT/$2 $GEN/ufs.dtbo $GEN/usb.dtbo $GEN/display.dtbo /var/tmp/uke-senemos-chk-v2 2>&1 \
         | grep -q 'RESULTADO uke_abl_native = OK'; then echo "  OK  admitido + overlay nativo: $1"; ok=$((ok+1))
    else echo "  FALLA admision: $1"; fi
  done
  [ "$ok" = 4 ] || die "el port del transform no admite el DT stock en los 4 casos"
  local neg
  neg=$(python3 -I $DT/check-uke-abl.py $DT/abl-2-dtbo_a-0.dtb $DT/bootargs-captura-L52.txt $GEN/ufs.dtbo $GEN/usb.dtbo $GEN/display.dtbo /var/tmp/uke-senemos-chk-v2 2>&1)
  if printf '%s\n' "$neg" | grep -q 'RESULTADO RECHAZO'; then
    echo "  OK  control negativo: con s288 el transform RECHAZA (por eso dtbo_a <- stock)"
  else die "control negativo fallido: s288 no sale rechazado (el checker no discrimina)"; fi
  # modulos ouke9 (lo que instalara --pre-modules): sha del tarball, vermagic de TODOS, sha de los 26 propios, depmod -e sin simbolos sueltos
  [ "$(sha256sum "$TB" | cut -d' ' -f1)" = "$ETB" ] || die "tarball de modulos ouke9 SHA MISMATCH"
  [ -f "$PROPIOS" ] && [ "$(grep -c '\.ko$' "$PROPIOS")" = 26 ] || die "falta $PROPIOS (26 lineas)"
  if [ "${V8D_CHECK_MODS:-1}" = 1 ]; then
    local MT; MT=$(mktemp -d /var/tmp/v8d-mods.XXXXXX)
    ( set -e
      zstd -dc "$TB" | tar -x --no-same-owner -C "$MT"
      n1=$(find "$MT/lib/modules/$KREL" -name '*.ko' | wc -l); n2=$(find "$MT/usr/lib/uke-camaras/ouke9" -name '*.ko' | wc -l)
      [ "$n1" = $NKO_LIB ] && [ "$n2" = $NKO_CAM ] || { echo "  FALLA cuenta de .ko: lib $n1 (esperado $NKO_LIB), camaras $n2 (esperado $NKO_CAM)"; exit 1; }
      vm=$(find "$MT" -name '*.ko' -print0 | xargs -0 modinfo -F vermagic | sort | uniq -c)
      [ "$(echo "$vm" | wc -l)" = 1 ] && echo "$vm" | grep -qE "^ *$((NKO_LIB+NKO_CAM)) $KREL SMP preempt mod_unload aarch64$" || { echo "  FALLA vermagic: $vm"; exit 1; }
      (cd "$MT" && sha256sum -c --quiet "$OLDPWD/$PROPIOS") || { echo "  FALLA sha de los propios"; exit 1; }
      cp -al "$MT/lib/modules/$KREL" "$MT/chk"; mkdir "$MT/chk/zzcam"; cp "$MT"/usr/lib/uke-camaras/ouke9/*.ko "$MT/chk/zzcam/"
      mkdir -p "$MT/b/lib/modules"; mv "$MT/chk" "$MT/b/lib/modules/$KREL"; rm -f "$MT/b/lib/modules/$KREL"/modules.*
      cp "$MT/lib/modules/$KREL"/modules.{order,builtin,builtin.modinfo} "$MT/b/lib/modules/$KREL/"
      e=$(depmod -b "$MT/b" -e -F "$KD/build10/System.map" "$KREL" 2>&1)
      [ -z "$e" ] || { echo "  FALLA depmod -e: $(echo "$e" | head -5)"; exit 1; }
      [ "$(modprobe -d "$MT" -S "$KREL" -R 'of:NspiT(null)Cqcom,geni-spi' 2>/dev/null)" = spi_geni_qcom ] || { echo "  FALLA alias spi_geni_qcom"; exit 1; }
      modprobe -d "$MT" -S "$KREL" --show-depends snd-q6apm | tail -1 | grep -q "/updates/snd-q6apm.ko" || { echo "  FALLA snd-q6apm no resuelve a updates/"; exit 1; }
      modprobe -d "$MT" -S "$KREL" --show-depends hci_uart | tail -1 | grep -q "/updates/hci_uart.ko" || { echo "  FALLA hci_uart no resuelve a updates/"; exit 1; }
      echo "  OK  modulos ouke9: tarball 9e805800; $n1 .ko en lib/modules + $n2 de camaras, TODOS vermagic $KREL; 26 propios == propios-ouke9.sha256;"
      echo "      depmod -e -F System.map (arbol + propios + camaras): 0 simbolos sin resolver; spi_geni_qcom por alias; snd-q6apm/hci_uart -> updates/"
    ); local r=$?; rm -rf "$MT"; [ $r = 0 ] || die "gates de modulos ouke9"
  else echo "  (V8D_CHECK_MODS=0: prueba de modulos en el PC omitida)"; fi
  bash -n "$PARCHES/aplicar.sh" && bash -n "$PARCHES/test-scripts-release.sh" || die "bash -n de aplicar.sh/test-scripts-release.sh"
  echo '  OK  bash -n aplicar.sh y test-scripts-release.sh'
}

fb_gates() {  # $1 = umbral mV
  DEV=$(timeout 15 fastboot devices 2>/dev/null | head -1)
  [ -n "$DEV" ] || die "fastboot devices vacio" 3
  echo "device: $DEV"
  for v in battery-voltage current-slot slot-retry-count:a slot-retry-count:b slot-unbootable:a slot-successful:a; do
    timeout 15 fastboot getvar "$v" 2>&1 | grep -E "^$v" | head -1; done
  MV=$(timeout 15 fastboot getvar battery-voltage 2>&1 | grep -oE '[0-9]+' | head -1)
  [ -n "${MV:-}" ] || die "sin battery-voltage" 4
  if [ "$MV" -lt 3300 ]; then die "bateria $MV mV < 3300 (riesgo de brick)" 4; fi
  if [ "$MV" -lt "$1" ]; then
    [ "${FORCE_LOWBAT:-0}" = 1 ] || die "bateria $MV mV < $1 (FORCE_LOWBAT=1 solo con orden del dueno)" 4
    echo "AVISO: bateria $MV mV < $1 con FORCE_LOWBAT=1"
  fi
  RB=$(timeout 15 fastboot getvar slot-retry-count:b 2>&1 | grep -E '^slot-retry-count:b' | head -1 | grep -oE '[0-9]+$')
  if [ -z "${RB:-}" ] || [ "$RB" -lt 3 ]; then
    [ "${FORCE_RETRY:-0}" = 1 ] || die "slot-retry-count:b='${RB:-?}' < 3 (FORCE_RETRY=1 para forzar)" 5
  fi
  LPID=/var/tmp/uke-consola-lector.pid
  { [ -f "$LPID" ] && kill -0 "$(cat "$LPID")" 2>/dev/null; } || die "lector ACM no armado (build/gates/uke-consola-lector.sh)" 6
  NR=$(pgrep -fc 'cat /dev/ttyACM' || true)
  [ "${NR:-0}" -le 1 ] || die "$NR lectores ACM vivos (debe ser UNICO)" 6
  echo "lector ACM vivo (pid $(cat "$LPID")), cat activos: ${NR:-0}"
}

flash_one() {  # $1 particion $2 imagen
  echo "== ESCRITURA: $1 <- $2 =="
  timeout 600 fastboot flash "$1" "$2" 2>&1 | tail -2
  [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "ABORTADO: fastboot flash $1 rc!=0; NO set_active ni reboot."
    echo "  estado posible: boot_a a medias -> reintentar o --rollback v8c antes de arrancar"; exit 7; }
}

wait_ssh() {
  local i UP
  for i in $(seq 1 12); do
    UP=$(timeout 12 ssh $SSHO -o ConnectTimeout=6 root@$IP 'uptime' 2>&1 | tail -1)
    case "$UP" in *up*) echo "arrancada: $UP"; return 0;; esac
    echo "reintento SSH $i: $UP"; sleep 12
  done
  return 1
}

# --- verificacion de los modulos ouke9 instalados (SOLO LECTURA; la usan --verify-modules, --pre y el final de --pre-modules) ---
REMOTE_VERIFY='
set -u; K8='"$KREL"'; K5='"$KREL_PREV"'; L=/lib/modules/$K8; C=/usr/lib/uke-camaras/ouke9; ok=1
f() { echo "  FALLA $*"; ok=0; }
[ -d "$L/kernel" ] || { echo "  FALLA no existe $L (correr --pre-modules)"; exit 3; }
n1=$(find "$L" -name "*.ko" | wc -l); n2=$(find "$C" -name "*.ko" 2>/dev/null | wc -l)
[ "$n1" = '"$NKO_LIB"' ] || f ".ko en $L: $n1 (esperado '"$NKO_LIB"')"; [ "$n2" = '"$NKO_CAM"' ] || f ".ko en $C: $n2 (esperado '"$NKO_CAM"')"
vm=$( { find "$L" -name "*.ko"; find "$C" -name "*.ko" 2>/dev/null; } | xargs modinfo -F vermagic | cut -d" " -f1 | sort | uniq -c)
[ "$(echo "$vm" | wc -l)" = 1 ] && echo "$vm" | grep -qE "^ *$((n1+n2)) $K8$" || f "vermagic (cada .ko debe dar UNA linea $K8; ilegibles cuentan como fallo): $(echo $vm)"
for x in modules.dep modules.dep.bin modules.alias.bin modules.symbols.bin; do [ -s "$L/$x" ] || f "falta $L/$x"; done
[ "$(modprobe -S $K8 -R "of:NspiT(null)Cqcom,geni-spi" 2>/dev/null)" = spi_geni_qcom ] || f "alias spi_geni_qcom no resuelve en $K8"
modprobe -S $K8 --show-depends snd-q6apm 2>/dev/null | tail -1 | grep -q "$L/updates/snd-q6apm.ko" || f "snd-q6apm no resuelve a updates/"
modprobe -S $K8 --show-depends hci_uart 2>/dev/null | tail -1 | grep -q "$L/updates/hci_uart.ko" || f "hci_uart no resuelve a updates/"
for m in uke_audio_e2d uke_audio_e3 uke_audio_e5 uke_audio_e7i2c uke_audio_e8b uke_audio_e9a uke_fs19xx uke_bt_a uke_bt_b uke_bt_uart uke_qcom_stats uke_tapa; do
  modprobe -S $K8 --show-depends $m 2>/dev/null | tail -1 | grep -q "$L/extra/$m.ko" || f "$m no resuelve a extra/"; done
[ -d /lib/modules/$K5/kernel ] && [ -s /lib/modules/$K5/modules.dep ] || f "el arbol $K5 (v8c/v8b) no esta intacto"
n5=$(find /usr/lib/uke-camaras/ouke8 -maxdepth 1 -name "*.ko" | wc -l); [ "$n5" = 11 ] || f "camaras ouke8 en /usr/lib/uke-camaras/ouke8: $n5 (esperado 11)"
[ $ok = 1 ] && echo "  OK  modulos $K8: $n1 + $n2 .ko, vermagic unico, modules.* presentes, alias/updates/extra resuelven; $K5 intacto (11 camaras ouke8 en ouke8/)"
[ $ok = 1 ]'

verify_modules() { echo "== modulos ouke9 en la tablet (solo lectura) =="; timeout 120 ssh $SSHO root@$IP 'bash -s' <<< "$REMOTE_VERIFY"; }

pre_modules() {
  echo "== --pre-modules: instala $KREL en la tablet ANTES del flash (directorio NUEVO; $KREL_PREV no se toca). ESCRIBE en la tablet =="
  [ "$(sha256sum "$TB" | cut -d' ' -f1)" = "$ETB" ] || die "tarball SHA MISMATCH"
  timeout 20 ssh $SSHO root@$IP 'uname -r' | grep -qx "$KREL_PREV" || die "la tablet no corre $KREL_PREV (v8c) o sin SSH"
  timeout 20 ssh $SSHO root@$IP "test ! -e /lib/modules/$KREL && test ! -e /usr/lib/uke-camaras/ouke9" || {
    echo "YA HAY modulos $KREL en la tablet: se verifican (si fallan: --undo-modules y repetir)"; verify_modules; exit $?; }
  timeout 20 ssh $SSHO root@$IP 'mkdir -p /root/v8d-staging' || die "mkdir staging"
  timeout 300 scp -q $SSHO "$TB" "$PROPIOS" root@$IP:/root/v8d-staging/ || die "scp del tarball"
  timeout 600 ssh $SSHO root@$IP "K8=$KREL ETB=$ETB TS=$TS bash -s" <<'EOS' || die "instalacion de modulos FALLIDA (nada movido a su sitio si fallo antes del mv; ver salida)"
set -eu
S=/root/v8d-staging; TBZ=$S/modules-$K8-con-propios.tar.zst
[ "$(sha256sum "$TBZ" | cut -d' ' -f1)" = "$ETB" ] || { echo "sha del tarball en la tablet distinto"; exit 2; }
[ "$(stat -c %d /root)" = "$(stat -c %d /usr/lib/modules)" ] && [ "$(stat -c %d /root)" = "$(stat -c %d /usr/lib/uke-camaras)" ] || { echo "/root y /usr/lib en fs distintos (no hay rename atomico)"; exit 2; }
[ "$(df --output=avail -k / | tail -1)" -gt 524288 ] || { echo "menos de 512 MiB libres en /"; exit 2; }
T=$(mktemp -d /root/modnew-$K8.XXXXXX); trap 'rm -rf "$T"' EXIT   # un fallo a medias no deja el temporal (los destinos solo se tocan al final)
zstd -t "$TBZ" >/dev/null
# SIEMPRE a un temporal: el tar trae la entrada 'lib/' y extraer en / sin --keep-directory-symlink reemplazaria el enlace /lib -> usr/lib
zstd -dc "$TBZ" | tar -x --no-same-owner -C "$T"
N=$T/lib/modules/$K8; NC=$T/usr/lib/uke-camaras/ouke9
[ -d "$N/kernel" ] && [ -d "$N/extra" ] && [ -d "$N/updates" ] && [ -d "$NC" ] || { echo "estructura del tarball inesperada"; exit 3; }
rm -f "$N/build" "$N/source"
(cd "$T" && sha256sum -c --quiet "$S/propios-ouke9.sha256") || { echo "sha de los propios distinto"; exit 4; }
nk=$(find "$T" -name '*.ko' | wc -l); vm=$(find "$T" -name '*.ko' | xargs modinfo -F vermagic | cut -d' ' -f1 | sort | uniq -c)
[ "$(echo "$vm" | wc -l)" = 1 ] && echo "$vm" | grep -qE "^ *$nk $K8$" || { echo "vermagic mala ($nk .ko): $vm"; exit 4; }
echo "vermagic: $(echo $vm)"
depmod -b "$T" "$K8"
[ "$(modprobe -d "$T" -S "$K8" -R 'of:NspiT(null)Cqcom,geni-spi')" = spi_geni_qcom ] || { echo "alias spi_geni_qcom no resuelve"; exit 5; }
chown -R root:root "$T/lib" "$T/usr"
# a su sitio (rename en el mismo fs); ninguno de los dos destinos existe (comprobado desde el PC)
[ ! -e "/lib/modules/$K8" ] && [ ! -e /usr/lib/uke-camaras/ouke9 ] || { echo "destino ya existe"; exit 6; }
mv "$N" "/lib/modules/$K8"
mv "$NC" /usr/lib/uke-camaras/ouke9
depmod "$K8"          # regenera modules.* en el sitio final (solo escribe en /lib/modules/$K8)
rm -rf "$T"; sync
echo "instalado: /lib/modules/$K8 ($(find /lib/modules/$K8 -name '*.ko' | wc -l) .ko) y /usr/lib/uke-camaras/ouke9 ($(ls /usr/lib/uke-camaras/ouke9/*.ko | wc -l) .ko); staging en $S (borrable)"
EOS
  verify_modules || die "verificacion tras instalar FALLIDA (deshacer: --undo-modules)"
  echo "--pre-modules hecho. Siguiente: aplicar.sh --apply (si no se hizo) y --pre."
}

undo_modules() {
  echo "== --undo-modules: retira $KREL de la tablet (a /root/v8d-modulos-retirados-$TS/, sin borrar). Solo con la tablet en otro kernel =="
  timeout 60 ssh $SSHO root@$IP "K8=$KREL TS=$TS bash -s" <<'EOS'
set -eu
[ "$(uname -r)" != "$K8" ] || { echo "ABORTADO: la tablet corre $K8; retirar sus modulos la dejaria sin ellos"; exit 2; }
D=/root/v8d-modulos-retirados-$TS; mkdir -p "$D"
[ -e /lib/modules/$K8 ] && mv /lib/modules/$K8 "$D/lib-modules-$K8"
[ -e /usr/lib/uke-camaras/ouke9 ] && mv /usr/lib/uke-camaras/ouke9 "$D/uke-camaras-ouke9"
sync; ls -la "$D"
EOS
}

pre() {
  echo '== --pre (tablet en v8c, por SSH, SOLO LECTURA): kernel, boot_a, rootfs, espacio, scripts parcheados, modulos ouke9. No escribe nada en la tablet =='
  rm -f "$PREOK"
  pc_gates >/dev/null || die "gates de PC fallan (corre --check)"
  local U
  U=$(timeout 20 ssh $SSHO root@$IP 'uname -r; uname -v' | tr '\n' ' ')
  echo "tablet: $U"
  case "$U" in "$KREL_PREV $UV_V8C"*) ;; *) die "la tablet no corre v8c ($KREL_PREV $UV_V8C) o sin SSH";; esac
  local R1; R1=$(timeout 60 ssh $SSHO root@$IP "head -c $(stat -c%s "$RB_V8C") /dev/disk/by-partlabel/boot_a | sha256sum" | cut -d' ' -f1)
  [ "$R1" = "$EB_V8C" ] && echo "  OK  boot_a == v8c ($R1)" || die "boot_a ('$R1') != v8c"
  local ST
  ST=$(timeout 30 ssh $SSHO root@$IP 'dumpe2fs -h /dev/sda32 2>/dev/null | grep -E "^(Filesystem features|Filesystem state|FS Error count|Mount count|Last checked):"; echo "findmnt: $(findmnt -no OPTIONS /)"; echo "libre_kib: $(df --output=avail -k / | tail -1)"') || die "sin dumpe2fs por SSH"
  echo "$ST"
  echo "$ST" | grep -q 'with errors' && die "rootfs 'with errors': fsck en frio antes (fsck-journal.sh)"
  echo "$ST" | grep -qE '^Filesystem state: +clean$' || die "rootfs no 'clean'"
  echo "$ST" | grep -qE '^FS Error count:' && die "rootfs con 'FS Error count' (errores registrados): fsck en frio antes"
  echo "$ST" | grep -q 'has_journal' && echo "  OK  has_journal (v8d lo cargara igual que v8c: mount 'ro' sin noload)" || echo "  AVISO: SIN has_journal (inesperado tras el 23-oct)"
  echo "$ST" | grep -E '^findmnt:' | grep -qE 'norecovery|noload' && die "/ montado con norecovery/noload: ¿no es el ukeinit v8a?"
  [ "$(echo "$ST" | sed -n 's/^libre_kib: //p')" -gt 1048576 ] || die "menos de 1 GiB libre en / de la tablet"
  echo "  OK  rootfs clean, sin errores, montado sin norecovery, >1 GiB libre"
  local SC; SC=$(timeout 20 ssh $SSHO root@$IP "printf '%s\n' '$SCR_OK' | sed 's/ /  /' | sha256sum -c 2>&1") && echo "  OK  scripts de release parcheados (aceptan ouke8 y ouke9)" || {
    echo "$SC"; die "los scripts de release NO estan parcheados: bash $PARCHES/aplicar.sh --apply (sin el, audio y camaras no cargan en v8d)"; }
  verify_modules || die "modulos $KREL no instalados o incompletos: --pre-modules"
  timeout 20 ssh $SSHO root@$IP 'cut -d" " -f1 /proc/modules | sort' > "$PRELSMOD" || die "lsmod"
  cp "$PRELSMOD" "archivo/logs/v8d-pre-lsmod-$TS.txt" 2>/dev/null
  echo "  modulos cargados ahora (v8c): $(wc -l < "$PRELSMOD") -> $PRELSMOD (--post comparara)"
  date +%s > "$PREOK"
  cat <<EOF
--pre EN VERDE ($(date -Is)). Siguiente (con la orden del dueno y la fila #677 pre-registrada):
  1. lector ACM unico armado:  bash build/gates/uke-consola-lector.sh ; vigia: touch /tmp/uke-fastboot-watch.pause
  2. APAGADO LIMPIO (con journal; no usar reboot -f ni sysrq):  ssh ... root@$IP 'sync; systemctl poweroff'
     esperar a que la pantalla se apague del todo; cargador de PARED; el dueno: Power + Vol- hasta fastboot
  3. bash build/gates/flash-senemos-v8d-gated.sh      (exige este --pre con < 3 h)
EOF
}

post() {
  echo "== RELECTURA boot_a y dtbo_a (ledger #241: hash al tamano EXACTO de la imagen) =="
  local SZ R1 R2 MP
  SZ=$(stat -c%s "$BOOT")
  R1=$(timeout 60 ssh $SSHO root@$IP "head -c $SZ /dev/disk/by-partlabel/boot_a | sha256sum" 2>/dev/null | cut -d' ' -f1)
  [ "$R1" = "$EB" ] && echo "  OK  boot_a == senemos v8d ($R1)" || echo "  *** boot_a releido '${R1:-vacio}' != $EB ***"
  R2=$(timeout 60 ssh $SSHO root@$IP "head -c 25165824 /dev/disk/by-partlabel/dtbo_a | sha256sum" 2>/dev/null | cut -d' ' -f1)
  [ "$R2" = "$ED_STOCK" ] && echo "  OK  dtbo_a == stock ($R2)" || echo "  *** dtbo_a releido '${R2:-vacio}' != $ED_STOCK ***"
  MP=$( [ -s "$PRELSMOD" ] && tr '\n' ' ' < "$PRELSMOD" )
  [ -n "$MP" ] || echo "  AVISO: sin $PRELSMOD (lista de modulos de v8c): G12 no comparara"
  timeout 300 ssh $SSHO root@$IP "KREL=$KREL TS=$TS V8_MODETEST=${V8_MODETEST:-0} MODS_PRE='$MP' bash -s" <<'EOS' 2>&1 | tee archivo/logs/senemos-post-$TS.txt | tail -190
exec 2>&1
dmesg -n 7 2>/dev/null
OK=0; NG=0
g() { if [ "$2" = 1 ]; then echo "  PASA  $1"; OK=$((OK+1)); else echo "  FALLA $1"; NG=$((NG+1)); fi; }
dmesg > /root/dmesg-senemos-$TS.txt
D=/root/dmesg-senemos-$TS.txt
echo "== G1 identidad del kernel y del DT =="
echo "uname: $(uname -r)"; [ "$(uname -r)" = "$KREL" ] && g "uname -r = $KREL" 1 || g "uname -r = $KREL" 0
echo "uname -v: $(uname -v)"; case "$(uname -v)" in "#10 "*2026-10-27*) g "banner #10 2026-10-27" 1;; *) g "banner #10 2026-10-27" 0;; esac
echo "cmdline: $(cat /proc/cmdline)"
grep -q 'rdinit=/ukeinit' /proc/cmdline && grep -q 'msm.separate_gpu_kms=1' /proc/cmdline && g "cmdline del boot.img en /proc/cmdline (sin CMDLINE_FORCE)" 1 || g "cmdline del boot.img en /proc/cmdline" 0
echo "model: $(tr -d '\0' < /proc/device-tree/model)"; echo "compatible: $(tr '\0' ' ' < /proc/device-tree/compatible)"
tr -d '\0' < /proc/device-tree/chosen/bootargs | grep -q 'mdss_dsi_o82_42_02_0b_dualdsi_dsc_vid' && g "selector O82-42 en /chosen/bootargs del ABL" 1 || g "selector O82-42 en /chosen/bootargs" 0
grep -a 'Uke ABL DT' $D | head -3
grep -aq 'isolated native display graph prepared' $D && g "uke-abl: grafo nativo preparado" 1 || g "uke-abl: grafo nativo preparado" 0
grep -aq 'UKE-SENEMOS' $D && g "sin panic/aviso UKE-SENEMOS" 0 || g "sin panic/aviso UKE-SENEMOS" 1
echo "== G2 display (msm/dpu/dsi/o82/ktz) =="
grep -aiE 'msm|dpu|dsi|o82|ktz8866|mdss|dispcc|panel|drm' $D | grep -viE 'adreno|a7xx|gmu|zap' | head -60
echo "-- errores display:"; grep -aiE '(msm|dpu|dsi|o82|ktz|mdss|dispcc).*(error|fail|timeout|-[0-9]+)|underrun|fifo|quarantin' $D | head -25
echo "-- /sys/class/drm:"; ls /sys/class/drm/
for c in /sys/class/drm/card*-DSI-*; do [ -d "$c" ] && echo "$c status=$(cat $c/status) enabled=$(cat $c/enabled) modes=$(tr '\n' ' ' < $c/modes)"; done
ls -d /sys/class/drm/card*-DSI-* >/dev/null 2>&1 && g "conector DSI registrado" 1 || g "conector DSI registrado" 0
FBN=$(cat /sys/class/graphics/fb0/name 2>/dev/null); echo "fb0: ${FBN:-ninguno}"
[ "$FBN" = "msm-kmsdrmfb" ] || echo "$FBN" | grep -q msm && g "fb0 = msm (fbdev emulacion sobre DPU)" 1 || g "fb0 = msm (no simpledrm)" 0
for b in /sys/class/backlight/*; do [ -d "$b" ] && echo "$b brightness=$(cat $b/brightness) actual=$(cat $b/actual_brightness) max=$(cat $b/max_brightness) power=$(cat $b/bl_power)"; done
find /sys/devices -name touch_reset_state 2>/dev/null | head -2 | while read -r f; do echo "$f = $(cat $f)"; done
mountpoint -q /sys/kernel/debug || mount -t debugfs none /sys/kernel/debug
echo "-- encoders (debugfs):"; for s in /sys/kernel/debug/dri/*/encoder-*/status; do [ -f "$s" ] && echo "$s: $(head -1 $s)"; done
echo "== G3 patron con modetest (ids descubiertos, no supuestos) =="
systemctl is-active sddm display-manager 2>/dev/null | head -2
[ "${V8_MODETEST:-0}" = 1 ] && { systemctl stop sddm 2>/dev/null; systemctl stop display-manager 2>/dev/null; }
modetest -M msm-kms -c 2>&1 | head -30
modetest -M msm-kms -e 2>&1 | head -12
CON=$(modetest -M msm-kms -c 2>/dev/null | awk '$3=="connected" && $4 ~ /^DSI/ {print $1; exit}')
CRTC=$(modetest -M msm-kms -p 2>/dev/null | awk '/^CRTCs:/{f=1;next} f && $1 ~ /^[0-9]+$/ {print $1; exit}')
echo "conector DSI=${CON:-?} crtc=${CRTC:-?} (modo #0 = preferido, 120 Hz)"
if [ "${V8_MODETEST:-0}" != 1 ]; then
  echo "  (v8d: modetest OMITIDO por defecto: el codigo del display es el de v7 byte a byte y modetest quita el maestro DRM al escritorio; V8_MODETEST=1 para correrlo)"
elif [ -n "$CON" ] && [ -n "$CRTC" ]; then
  S=$(ls /sys/kernel/debug/dri/*/encoder-0/status 2>/dev/null | head -1)
  ( sleep 30 | timeout 40 modetest -M msm-kms -s ${CON}@${CRTC}:#0 -v > /root/modetest-senemos-$TS.txt 2>&1 ) &
  sleep 5
  # el status tiene una linea por INTF (intf:1 e intf:2): se suman
  sumk() { grep -oE "$1: *[0-9]+" "$S" 2>/dev/null | grep -oE "[0-9]+$" | awk '{s+=$1} END{if (NR) print s}'; }
  U1=$(sumk underrun); V1=$(sumk vsync)
  sleep 12
  U2=$(sumk underrun); V2=$(sumk vsync)
  echo "  >>> DUENO: MIRA EL PANEL AHORA (patron SMPTE de modetest ~30 s) <<<"
  wait
  DU=$(( ${U2:-0} - ${U1:-0} )); DV=$(( ${V2:-0} - ${V1:-0} ))
  echo "  12 s con plano: vsync ${V1:-?}->${V2:-?} (delta $DV, ~1440 a 120 Hz) underrun ${U1:-?}->${U2:-?} (delta $DU)"
  grep -aE "setting mode|freq|failed|error" /root/modetest-senemos-$TS.txt | head -4
  [ -n "${U1:-}" ] && [ "$DV" -gt 100 ] && [ "$DU" -eq 0 ] && g "underrun delta 0 con vsync vivo" 1 || g "underrun delta 0 con vsync vivo (DU=$DU DV=$DV)" 0
else g "ids de conector/CRTC descubiertos" 0; fi
echo "== G4 carga/ADSP (uke-carga.service; modulos del arbol ouke9 instalados por --pre-modules) =="
ls /sys/class/remoteproc 2>/dev/null; ls /sys/class/power_supply 2>/dev/null
journalctl -b -u uke-carga.service --no-pager 2>/dev/null | grep -E "RESULTADO|FALLO|modprobe" | tail -8
systemctl is-active -q uke-carga.service && g "uke-carga.service activo" 1 || g "uke-carga.service activo" 0
BS=$(cat /sys/class/power_supply/qcom-battmgr-bat/status 2>/dev/null); echo "bat status: ${BS:-?} cap=$(cat /sys/class/power_supply/qcom-battmgr-bat/capacity 2>/dev/null)"
[ -n "$BS" ] && g "qcom-battmgr-bat presente (status=$BS)" 1 || g "qcom-battmgr-bat presente" 0
echo "== G6 GPU AL ARRANQUE (v3: gpucc built-in => kgsl-smmu sin -110 => adreno con IOMMU). NO se abre renderD128 =="
grep -aE "kgsl-smmu|adreno|gpu_cc|Initialized msm" $D | head -12
grep -aq "3da0000.kgsl-smmu: probe with driver arm-smmu failed with error -110" $D && g "kgsl-smmu SIN el -110 de ouke2" 0 || g "kgsl-smmu SIN el -110 de ouke2" 1
[ -e /sys/bus/platform/devices/3da0000.kgsl-smmu/driver ] && g "3da0000.kgsl-smmu enlazado a arm-smmu" 1 || g "3da0000.kgsl-smmu enlazado" 0
[ "$(basename "$(readlink /sys/bus/platform/devices/3d00000.qcom,kgsl-3d0/driver 2>/dev/null)")" = adreno ] && g "GPU enlazada a adreno" 1 || g "GPU enlazada a adreno" 0
[ -c /dev/dri/renderD128 ] && g "/dev/dri/renderD128 existe" 1 || g "/dev/dri/renderD128 existe" 0
echo "fds abiertos sobre renderD128 (debe ser 0: GMU sin arrancar): $(ls -l /proc/[0-9]*/fd 2>/dev/null | grep -c renderD128)"
grep -aiE "gmu|zap" $D | grep -viE "iommu group|sync_state" | head -3
echo "== G5 USB (como v2) =="
UDCS=$(ls /sys/class/udc 2>/dev/null | head -1); echo "udc: ${UDCS:-NINGUNO}"
[ -n "$UDCS" ] && g "existe /sys/class/udc/* (dwc3 probo, sin usb-psy-name)" 1 || g "existe /sys/class/udc/*" 0
UST=$(cat /sys/class/udc/$UDCS/state 2>/dev/null); echo "udc state: ${UST:-?}"
[ "$UST" = configured ] && g "UDC en estado configured (el host enumero)" 1 || g "UDC en estado configured (state=${UST:-?})" 0
echo "gadget g1/UDC: $(cat /sys/kernel/config/usb_gadget/g1/UDC 2>/dev/null)"
echo "red: $(ls /sys/class/net | tr '\n' ' ')"
tr -d '\0' < /proc/device-tree/soc/ssusb@a600000/dr_mode 2>/dev/null | sed 's/^/dr_mode: /'; echo
[ -e /proc/device-tree/soc/ssusb@a600000/usb-psy-name ] && g "DT vivo SIN usb-psy-name" 0 || g "DT vivo SIN usb-psy-name" 1
grep -aiE 'dwc3|eusb2|repeater|a600000|udc|gadget|usb budget|(usb|phy).*(error|fail|defer)' $D | head -30
echo "-- devices_deferred:"; cat /sys/kernel/debug/devices_deferred 2>/dev/null | head -20
for n in /sys/module/phy_msm_snps_eusb2_uke/parameters/diag_probe /sys/module/dwc3/parameters/diag_events; do [ -r $n ] && echo "$n = $(cat $n)"; done
echo "-- UFS: $(grep -c '' /proc/partitions) lineas en /proc/partitions"
echo "== G7 (v7) release, SMMU y servicios que ya arrancaban solos en v4 =="
[ "$(uname -r)" = "$KREL" ] && g "release $KREL" 1 || g "release $KREL" 0
grep -aE "Unhandled (context|stream) fault|outside Uke boot SMMU scope" $D | head -5
grep -aqE "Unhandled (context|stream) fault|outside Uke boot SMMU scope" $D && g "sin faults ni rechazos del SMMU en el arranque" 0 || g "sin faults ni rechazos del SMMU en el arranque" 1
sleep 25   # WiFi/escritorio llegan ~26 s tras el arranque (uke-bootguard)
[ "$(cat /sys/class/net/wlan0/operstate 2>/dev/null)" = up ] && g "wlan0 up (WiFi al arranque)" 1 || g "wlan0 up (WiFi al arranque)" 0
systemctl is-active -q uke-wifi.service && g "uke-wifi.service activo" 1 || g "uke-wifi.service activo" 0
systemctl is-active -q uke-desktop.service && g "uke-desktop.service activo" 1 || g "uke-desktop.service activo" 0
systemctl is-active -q uke-touch.service && g "uke-touch.service activo" 1 || g "uke-touch.service activo" 0
[ "$(cat /sys/class/remoteproc/remoteproc1/state 2>/dev/null)" = running ] && g "ADSP running (recovery $(cat /sys/class/remoteproc/remoteproc1/recovery))" 1 || g "ADSP running" 0
echo "== G8 (v5) rieles de camara admitidos por 0045 (deben existir, DESHABILITADOS, con su tension) =="
for want in pmxr2230_l20:1800000 pmr735a_l6:1200000 pm_v6c_l3:1200000; do
  rn=${want%%:*}; rv=${want##*:}; found=0
  for d in /sys/class/regulator/regulator.*; do
    [ "$(cat $d/name 2>/dev/null)" = "$rn" ] || continue
    found=1; st=$(cat $d/state); uv=$(cat $d/microvolts 2>/dev/null); echo "  $rn state=$st microvolts=${uv:-?} users=$(cat $d/num_users)"
    [ "$st" = disabled ] && g "$rn disabled" 1 || g "$rn disabled (state=$st)" 0
    [ "${uv:-0}" = "$rv" ] && g "$rn = $rv uV" 1 || g "$rn = $rv uV (leido ${uv:-?})" 0
  done
  [ "$found" = 1 ] || g "$rn presente en /sys/class/regulator" 0
done
grep -aE "rpmh-regulator-(ldob20|ldoe6|ldoc3)" $D | grep -aiE "fail|error|could not" | head -5
for r in pmxr2230_l2 pmxr2230_l4 pmxr2230_s2 pm_v8_s6_level pm_v6c_s6_level; do for d in /sys/class/regulator/regulator.*; do [ "$(cat $d/name 2>/dev/null)" = "$r" ] && echo "  (ref) $r state=$(cat $d/state) uv=$(cat $d/microvolts 2>/dev/null) users=$(cat $d/num_users)"; done; done
echo "== G9 (v7) optimizacion y red =="
grep -q 'cpuidle.governor=teo' /proc/cmdline && grep -q 'audit=0' /proc/cmdline && g "cmdline v7 (cpuidle.governor=teo audit=0)" 1 || g "cmdline v7 (cpuidle.governor=teo audit=0)" 0
[ "$(cat /sys/devices/system/cpu/cpuidle/current_governor 2>/dev/null)" = teo ] && g "cpuidle current_governor = teo" 1 || g "cpuidle current_governor = teo ($(cat /sys/devices/system/cpu/cpuidle/current_governor 2>/dev/null))" 0
echo "audit: $(auditctl -s 2>&1 | head -1) | lineas audit en dmesg: $(grep -ac 'audit:' $D)"
echo "cpuidle uso cpu0: $(cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage | tr '\n' ' ')"
for m in uke-bt uke-audio; do if [ -e /etc/uke/no-${m#uke-} ]; then echo "  (omitido $m: interruptor /etc/uke/no-${m#uke-})"; else systemctl is-active -q $m.service && g "$m.service activo" 1 || g "$m.service activo" 0; fi; done
echo "== G10 (slot) uke-boot-ok / qbootctl (aviso del 22-oct: el servicio marca el slot como correcto 90 s tras arrancar sano) =="
echo "uke-boot-ok.service: $(systemctl is-enabled uke-boot-ok.service 2>&1) / $(systemctl is-active uke-boot-ok.service 2>&1)"
qbootctl 2>/dev/null | head -14      # sin argumentos: `qbootctl -a` da «Couldn't find cmdline arg: slot_suffix» (el kernel no pasa androidboot.slot_suffix)
echo "(informativo ahora: el servicio actua a los ~90 s; comprobar a mano Successful=1 del slot activo con qbootctl a los >90 s)"
echo "== G11 (v8a) initramfs V8 (e2fsck -p + mount ro sin noload) y cmdline =="
grep -a 'V8-FSCK\|V8-MNT\|S123: mount' $D | head -14
grep -aqE 'V8-FSCK: rc=[01] ' $D && g "V8-FSCK rc 0|1 (fs limpio o corregido en preen)" 1 || g "V8-FSCK rc 0|1 ($(grep -aoE 'V8-FSCK: rc=[0-9]+' $D | head -1))" 0
FT=$(grep -aoE 'V8-FSCK: rc=[0-9]+ t=[0-9]+s' $D | grep -oE '[0-9]+s$' | tr -d s); F0=$(grep -aoE 'V8-FSCK: e2fsck -p .* ARRANCA t=[0-9]+s' $D | grep -oE '[0-9]+s$' | tr -d s)
echo "duracion e2fsck: $(( ${FT:-0} - ${F0:-0} )) s (t=${F0:-?}..${FT:-?})"
grep -aq 'V8-MNT AVISO' $D && g "mount 'ro' a la primera (sin respaldo ro,noload)" 0 || g "mount 'ro' a la primera (sin respaldo ro,noload)" 1
grep -aq 'S123: mount ro OK' $D && g "S123: mount ro OK" 1 || g "S123: mount ro OK" 0
grep -aE 'EXT4-fs \(sda32\): mounted filesystem' $D | head -2
O=$(findmnt -no OPTIONS /); echo "findmnt /: $O"
case ",$O," in *,norecovery,*|*,noload,*) g "findmnt / SIN norecovery" 0;; *) g "findmnt / SIN norecovery" 1;; esac
NE=$(grep -ac 'EXT4-fs error' $D); [ "$NE" = 0 ] && g "0 'EXT4-fs error' en este arranque" 1 || g "0 'EXT4-fs error' en este arranque ($NE)" 0
dumpe2fs -h /dev/sda32 2>/dev/null | grep -E 'features|state|FS Error count|Mount count|Last checked'
C=$(cat /proc/cmdline)
case " $C " in *" hung_task_"*|*" watchdog_thresh="*|*" printk.always_kmsg_dump=0 "*) g "cmdline sin los 4 tokens muertos" 0;; *) g "cmdline sin los 4 tokens muertos" 1;; esac
case " $C " in *" cpufreq.default_governor=schedutil "*) g "cmdline con cpufreq.default_governor=schedutil" 1;; *) g "cmdline con cpufreq.default_governor=schedutil" 0;; esac
grep -a 'Unknown kernel command line parameters' $D | head -1
grep -a 'Unknown kernel command line parameters' $D | grep -qE 'hung_task|watchdog_thresh' && g "dmesg sin 'Unknown ... hung_task/watchdog_thresh'" 0 || g "dmesg sin 'Unknown ... hung_task/watchdog_thresh'" 1
echo "governors: $(cat /sys/devices/system/cpu/cpufreq/policy*/scaling_governor 2>/dev/null | tr '\n' ' ')"
[ -z "$(cat /sys/devices/system/cpu/cpufreq/policy*/scaling_governor 2>/dev/null | grep -v '^schedutil$')" ] && g "todas las politicas en schedutil" 1 || g "todas las politicas en schedutil" 0
echo "== G12 (v8d) release ouke9, PSI, MGLRU, THP, modulos propios y journal =="
[ "$(uname -r)" = "$KREL" ] && g "uname -r = $KREL (ouke9)" 1 || g "uname -r = $KREL (ouke9) [$(uname -r)]" 0
case "$(uname -v)" in "#10 SMP PREEMPT_DYNAMIC 2026-10-27 12:00:00 UTC") g "banner v8d (#10 SMP PREEMPT_DYNAMIC 2026-10-27 12:00:00 UTC)" 1;; *) g "banner v8d ($(uname -v))" 0;; esac
for p in cpu memory io; do
  if [ -r /proc/pressure/$p ]; then echo "  /proc/pressure/$p: $(head -1 /proc/pressure/$p)"; g "/proc/pressure/$p existe y se lee" 1; else g "/proc/pressure/$p existe" 0; fi
done
LG=$(cat /sys/kernel/mm/lru_gen/enabled 2>/dev/null); echo "  lru_gen/enabled: ${LG:-AUSENTE}"
[ -n "$LG" ] && g "/sys/kernel/mm/lru_gen/enabled existe" 1 || g "/sys/kernel/mm/lru_gen/enabled existe" 0
case "$LG" in 0x0000|0x0003) g "MGLRU 0x0000 (kernel) o 0x0003 (tmpfiles uke-mglru.conf): $LG" 1;; *) g "MGLRU (leido ${LG:-?})" 0;; esac
THP=$(cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null); echo "  THP enabled: $THP"
case "$THP" in *"[madvise]"*) g "THP en [madvise]" 1;; *) g "THP en [madvise]" 0;; esac
zcat /proc/config.gz 2>/dev/null | grep -E '^CONFIG_(PSI|LRU_GEN|TRANSPARENT_HUGEPAGE_MADVISE)=|^# CONFIG_(PSI_DEFAULT_DISABLED|LRU_GEN_ENABLED) ' | tr '\n' ' '; echo
echo "-- modulos fuera del arbol (ruta / vermagic):"
MISS=""
for m in uke_audio_e2d snd_q6apm q6apm_lpass_dais uke_audio_e3 uke_audio_e5 uke_audio_e7i2c uke_fs19xx uke_bt_b hci_uart uke_tapa uke_qcom_stats; do
  if grep -q "^$m " /proc/modules; then p=$(modinfo -n $m 2>/dev/null); echo "  $m <- $p"
    case "$p" in /lib/modules/$KREL/extra/*|/lib/modules/$KREL/updates/*) ;; *) MISS="$MISS $m(ruta:$p)";; esac
  else MISS="$MISS $m"; fi
done
grep -qE '^uke_audio_e(9a|8b) ' /proc/modules || MISS="$MISS uke_audio_e9a|e8b"
[ -z "$MISS" ] && g "audio (e2d/q6apm/dais/e3/e5/e7i2c/fs19xx/e9a|e8b), BT (uke_bt_b/hci_uart), tapa, qcom_stats cargados desde extra|updates de $KREL" 1 || g "propios cargados desde $KREL (faltan/mal:$MISS)" 0
CMISS=""; for m in uke_cam_camcc camcc_cliffs_uke uke_cam_rear uke_rpmh_ldob14 uke_cam_lens uke_ov13b10 uke_dw9714 uke_cam_camss uke_ov08d10 uke_cam_front uke_camss; do
  grep -q "^$m " /proc/modules || CMISS="$CMISS $m"; done
[ -e /etc/uke/no-camara-frontal ] && CMISS=$(echo "$CMISS" | sed 's/ uke_ov08d10//; s/ uke_cam_front//')
journalctl -b -u uke-camaras.service --no-pager 2>/dev/null | grep -E 'uke-camaras:' | tail -4
[ -z "$CMISS" ] && g "11 modulos de camara cargados (insmod de /usr/lib/uke-camaras/ouke9)" 1 || g "camaras cargadas (faltan:$CMISS)" 0
[ -e /dev/media0 ] && g "/dev/media0 (camss) existe" 1 || g "/dev/media0 existe" 0
grep -q '^spi_geni_qcom ' /proc/modules && g "spi_geni_qcom cargado (tactil)" 1 || g "spi_geni_qcom cargado (tactil)" 0
for s in uke-carga uke-touch uke-lapiz uke-audio-amps uke-camaras uke-tapa; do
  systemctl is-active -q $s.service && g "$s.service activo" 1 || g "$s.service activo ($(systemctl is-active $s.service 2>&1))" 0; done
BAD=$( { grep -aE 'disagrees about version of symbol|Exec format error|Invalid module format|version magic .* should be' $D; journalctl -b --no-pager 2>/dev/null | grep -aE 'disagrees about version of symbol|Exec format error|Invalid module format' ; } | head -8)
[ -z "$BAD" ] && g "0 'disagrees about version' / 'Exec format error' / 'Invalid module format' (dmesg + journal)" 1 || { echo "$BAD"; g "0 errores de formato/version de modulo" 0; }
if [ -n "${MODS_PRE:-}" ]; then
  FALTAN=$(printf '%s\n' $MODS_PRE | sort > /tmp/v8d-pre.$$; cut -d' ' -f1 /proc/modules | sort | comm -23 /tmp/v8d-pre.$$ -; rm -f /tmp/v8d-pre.$$)
  echo "  cargados en v8c: $(printf '%s\n' $MODS_PRE | wc -l); ahora: $(wc -l < /proc/modules); faltan: $(echo $FALTAN)"
  [ -z "$FALTAN" ] && g "todos los modulos que v8c tenia cargados estan cargados en v8d" 1 || g "modulos de v8c ausentes en v8d: $(echo $FALTAN)" 0
fi
echo "-- journal del rootfs:"
grep -aE 'EXT4-fs \(sda32\): mounted filesystem' $D | head -2
grep -aqE 'EXT4-fs \(sda32\): mounted filesystem .* with ordered data mode' $D && g "sda32 montado con journal (ordered data mode)" 1 || g "sda32 montado con journal (ordered data mode)" 0
ps -e -o comm= | grep -q '^jbd2/sda32' && g "hilo jbd2/sda32 vivo" 1 || g "hilo jbd2/sda32 vivo" 0
dumpe2fs -h /dev/sda32 2>/dev/null | grep -q has_journal && g "dumpe2fs: has_journal" 1 || g "dumpe2fs: has_journal" 0
echo "== G13 (v8c) RCU: callbacks descargados (rcu_nocbs=0-7 vivo) y lazy activo =="
zcat /proc/config.gz 2>/dev/null | grep -E '^CONFIG_RCU_(EXPERT|NOCB_CPU|LAZY)=|^# CONFIG_RCU_(LAZY_DEFAULT_OFF|NOCB_CPU_DEFAULT_ALL)|^# CONFIG_TASKS_TRACE_RCU_NO_MB' | tr '\n' ' '; echo
[ "$(zcat /proc/config.gz 2>/dev/null | grep -cE '^CONFIG_RCU_(NOCB_CPU|LAZY)=y$')" = 2 ] && g "/proc/config.gz: RCU_NOCB_CPU=y y RCU_LAZY=y" 1 || g "/proc/config.gz: RCU_NOCB_CPU=y y RCU_LAZY=y" 0
grep -a 'Offload RCU callbacks' $D | head -2
grep -aq 'Offload RCU callbacks from CPUs: 0-7\.' $D && g "dmesg: 'Offload RCU callbacks from CPUs: 0-7.'" 1 || g "dmesg: 'Offload RCU callbacks from CPUs: 0-7.'" 0
UNK=$(grep -a 'Unknown kernel command line parameters' $D | head -1); echo "  ${UNK:-(sin linea Unknown)}"
case "$UNK" in *rcu_nocbs*) g "rcu_nocbs ya NO sale como 'Unknown'" 0;; *) g "rcu_nocbs ya NO sale como 'Unknown'" 1;; esac
NOP=$(ps -e -o comm= | grep -cE '^rcuop/[0-7]$'); NOG=$(ps -e -o comm= | grep -cE '^rcuog/[0-9]+$')
echo "  kthreads: rcuop/N=$NOP rcuog/N=$NOG ($(ps -e -o comm= | grep -E '^rcuo' | sort | tr '\n' ' '))"
[ "$NOP" = 8 ] && g "8 kthreads rcuop/0..7" 1 || g "8 kthreads rcuop/0..7 (hay $NOP)" 0
[ "$NOG" -ge 1 ] && g "al menos 1 kthread rcuog (GP de los nocb)" 1 || g "kthread rcuog" 0
LZ=$(cat /sys/module/rcutree/parameters/enable_rcu_lazy 2>/dev/null); echo "  rcutree.enable_rcu_lazy=${LZ:-AUSENTE}"
[ "$LZ" = Y ] && g "rcutree.enable_rcu_lazy = Y" 1 || g "rcutree.enable_rcu_lazy = Y (leido ${LZ:-?})" 0
grep -aiE 'rcu.*(stall|self-detected|detected stalls)|rcu_preempt kthread starved' $D | head -3
grep -aqiE 'rcu.*(detected stall|self-detected stall)|kthread starved' $D && g "sin RCU stalls en dmesg" 0 || g "sin RCU stalls en dmesg" 1
echo "  rcuop: afinidad/CPU de los kthreads (informativo): $(for p in $(pgrep '^rcuop/'); do echo -n "$(ps -o comm=,psr= -p $p | tr -s ' ' :) "; done)"
echo "== G14 (v8d) Landlock, PREEMPT_DYNAMIC, NR_CPUS 16 / NUMA n, ZRAM_MULTI_COMP, icc_core.uke_sync_nodrv =="
LSM=$(cat /sys/kernel/security/lsm 2>/dev/null); echo "  lsm: $LSM"
case ",$LSM," in *,landlock,*) g "Landlock activo en /sys/kernel/security/lsm" 1;; *) g "Landlock activo ($LSM)" 0;; esac
grep -aq 'landlock: Up and running' $D && g "dmesg: 'landlock: Up and running'" 1 || g "dmesg: 'landlock: Up and running'" 0
PM=$(cat /sys/kernel/debug/sched/preempt 2>/dev/null); echo "  sched/preempt: ${PM:-AUSENTE}"
case "$PM" in *"(full)"*) g "PREEMPT_DYNAMIC en modo (full) (= PREEMPT de v8c)" 1;; *) g "PREEMPT_DYNAMIC en modo (full) (leido ${PM:-?})" 0;; esac
KM=$(cat /sys/devices/system/cpu/kernel_max 2>/dev/null); echo "  cpu/kernel_max=$KM possible=$(cat /sys/devices/system/cpu/possible) online=$(cat /sys/devices/system/cpu/online)"
[ "$KM" = 15 ] && g "NR_CPUS 16 (kernel_max = 15)" 1 || g "NR_CPUS 16 (kernel_max = ${KM:-?})" 0
[ "$(cat /sys/devices/system/cpu/online)" = 0-7 ] && g "8 CPUs online (0-7)" 1 || g "8 CPUs online" 0
zcat /proc/config.gz | grep -qx '# CONFIG_NUMA is not set' && g "/proc/config.gz: NUMA n" 1 || g "/proc/config.gz: NUMA n" 0
RA=$(cat /sys/block/zram0/recomp_algorithm 2>/dev/null); echo "  zram0/recomp_algorithm: ${RA:-AUSENTE} (comp_algorithm: $(cat /sys/block/zram0/comp_algorithm 2>/dev/null))"
[ -e /sys/block/zram0/recompress ] && g "zram0 con recompress (ZRAM_MULTI_COMP)" 1 || g "zram0 con recompress (ZRAM_MULTI_COMP)" 0
swapon --show=NAME,SIZE,USED,PRIO --noheadings 2>/dev/null | sed 's/^/  swap: /'
swapon --show=NAME --noheadings 2>/dev/null | grep -q zram0 && g "zram0 en swap (como v8c)" 1 || g "zram0 en swap" 0
UN=$(cat /sys/module/icc_core/parameters/uke_sync_nodrv 2>/dev/null); echo "  icc_core.uke_sync_nodrv=${UN:-AUSENTE}"
[ "$UN" = N ] && g "icc_core.uke_sync_nodrv existe y vale N (por defecto: mismo comportamiento que v8c)" 1 || g "icc_core.uke_sync_nodrv = N (leido ${UN:-?})" 0
NI=$(awk '$2>=2147483647' /sys/kernel/debug/interconnect/interconnect_summary 2>/dev/null | wc -l); echo "  nodos icc con INT_MAX: $NI (v8c: 39; informativo: con el parametro en N no debe cambiar)"
echo "SENEMOS-GATES: $OK PASA / $NG FALLA"
sync
EOS
  timeout 60 scp $SSHO root@$IP:/root/dmesg-senemos-$TS.txt archivo/logs/ 2>/dev/null && echo "dmesg copiado a archivo/logs/dmesg-senemos-$TS.txt"
  echo '== CRITERIO PREFIJADO v8d (= v8c G1-G13 + G14) =='
  echo '  PASA  = SSH + G1-G11 como v8a/v8b/v8c (sin faults de SMMU, GPU, WiFi, escritorio, V8-FSCK rc 0|1, mount ro sin respaldo, sin norecovery, cmdline)'
  echo '          + G12: uname ouke9 #10 SMP PREEMPT_DYNAMIC 2026-10-27 12:00:00 UTC, PSI, lru_gen 0x0000|0x0003, THP [madvise], propios cargados desde'
  echo '          /lib/modules/…-ouke9/{extra,updates} y 11 camaras de /usr/lib/uke-camaras/ouke9, 0 errores de version/formato de modulo,'
  echo '          ningun modulo de v8c ausente, journal (ordered data mode + jbd2)'
  echo '          + G13 (RCU de v8c: offload 0-7, rcuop/rcuog, lazy, sin stalls) + G14 (Landlock en lsm, preempt (full), kernel_max 15, NUMA n,'
  echo '          zram recompress, icc_core.uke_sync_nodrv=N); y uke-boot-ok -> Successful=1 a los ~90 s (qbootctl).'
  echo '  FALLAS conocidas heredadas (no cuentan): G8 rieles de camara enabled, wlan0 sin red conocida.'
  echo '  G12 FALLA solo en modulos con el resto bien => NO es fallo de arranque: mirar el modulo (modinfo, dmesg) antes de volver atras.'
  echo '  Volver: sync; systemctl poweroff; fastboot a mano (Power+Vol-)  y  bash build/gates/flash-senemos-v8d-gated.sh --rollback v8c'
  echo '          (los modulos ouke8 no se tocaron: nada que hacer con ellos; los ouke9 pueden quedarse o retirarse con --undo-modules)'
}

case "$MODE" in
  --check) pc_gates; echo "GATES DE PC OK"; exit 0;;
  --pre) pre; exit 0;;
  --pre-modules) pre_modules; exit 0;;
  --verify-modules) verify_modules; exit $?;;
  --undo-modules) undo_modules; exit $?;;
  --post) post; exit 0;;
  --rollback)
    case "${2:-}" in
      v8c)
        # 1 escritura: boot_a <- v8c (release ouke8: sus modulos siguen intactos). v8c monta 'ro' SIN noload => reproduce el journal: directo.
        [ "$(sha256sum "$RB_V8C" | cut -d' ' -f1)" = "$EB_V8C" ] || die "rollback v8c SHA MISMATCH"
        fb_gates 3300
        flash_one boot_a "$RB_V8C"
        timeout 20 fastboot set_active a 2>&1 | tail -1
        timeout 20 fastboot reboot 2>&1 | tail -1
        echo "v8c restaurada (boot_a = $EB_V8C). Tras arrancar: SSH; modulos ouke8 intactos; los ouke9 quedan instalados (inertes) o --undo-modules."
        exit 0;;
      v8b)
        # 1 escritura: boot_a <- v8b (release ouke8 como v8c: mismos modulos, mismo initramfs/cmdline): directo.
        [ "$(sha256sum "$RB_V8B" | cut -d' ' -f1)" = "$EB_V8B" ] || die "rollback v8b SHA MISMATCH"
        fb_gates 3300
        flash_one boot_a "$RB_V8B"
        timeout 20 fastboot set_active a 2>&1 | tail -1
        timeout 20 fastboot reboot 2>&1 | tail -1
        echo "v8b restaurada (boot_a = $EB_V8B). Tras arrancar: SSH; modulos ouke8 intactos; los ouke9 quedan instalados (inertes) o --undo-modules."
        exit 0;;
      *) die "uso: --rollback v8c|v8b (rollbacks mas antiguos: flash-senemos-v8c-gated.sh)";;
    esac;;
  flash) ;;
  *) die "modo desconocido: $MODE";;
esac

pc_gates
# --pre en verde y reciente (la tablet ya no responde por SSH en fastboot: lo que se comprobo en --pre es lo que hay)
if [ "${FORCE_NOPRE:-0}" != 1 ]; then
  [ -f "$PREOK" ] || die "falta --pre en verde ($PREOK): correr --pre-modules y --pre con la tablet en v8c ANTES del apagado"
  AGE=$(( $(date +%s) - $(cat "$PREOK") )); [ "$AGE" -lt 10800 ] || die "--pre tiene $AGE s (> 3 h): repetir --pre"
  echo "  OK  --pre en verde hace $AGE s"
else echo "AVISO: FORCE_NOPRE=1 (sin --pre reciente)"; fi
fb_gates 3700
MF=$(timeout 15 fastboot getvar max-fetch-size 2>&1 | grep -oE '(0x[0-9a-fA-F]+|[0-9]+)$' | head -1)
if [ -n "${MF:-}" ] && [ "$((MF))" -gt 0 ] 2>/dev/null; then
  FT=/var/tmp/uke-dtbo_a-fetch-$TS.img
  if timeout 300 fastboot fetch dtbo_a "$FT" >/dev/null 2>&1 && [ -s "$FT" ]; then
    FH=$(head -c 25165824 "$FT" | sha256sum | cut -d' ' -f1); rm -f "$FT"
    [ "$FH" = "$ED_STOCK" ] || die "dtbo_a del aparato ($FH) != stock ($ED_STOCK): NO se flashea (con s288 el transform rechaza)" 9
    echo "  OK  dtbo_a del aparato == stock ($FH) por fastboot fetch"
  else
    echo "  AVISO: fastboot fetch dtbo_a fallo; se confia en el arranque de v8c (mismo dtbo_a) y se relee por SSH en --post"
  fi
else
  echo "  AVISO: el bootloader no ofrece fastboot fetch (max-fetch-size='${MF:-ausente}'): dtbo_a = el que arranco v8c; relectura en --post."
fi
echo '== 1 ESCRITURA: boot_a <- senemos v8d (dtbo_a NO se toca; slot b intacto) =='
# ===FLASH-PATH-BEGIN===
flash_one boot_a "$BOOT"
# ===FLASH-PATH-END===
timeout 20 fastboot set_active a 2>&1 | tail -1
[ "${PIPESTATUS[0]}" -eq 0 ] || die "set_active a fallo; NO reboot" 7
timeout 20 fastboot reboot 2>&1 | tail -1
echo '== esperar arranque (hasta ~4 min) =='
sleep 90
if ! wait_ssh; then
  echo "SIN SSH. Revisar ACM: tail -60 /var/tmp/uke-sesion-console.log (UKE-SENEMOS => DT rechazado; V8-FSCK => e2fsck en curso)."
  echo "Para volver: fastboot (Vol- + Power) y --rollback v8c (1 escritura; modulos ouke8 intactos)."
  exit 8
fi
post
