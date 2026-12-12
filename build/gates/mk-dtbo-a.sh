#!/bin/bash
# mk-dtbo-a.sh — construye (NO flashea) la imagen dtbo del CICLO A: refrigeracion cpufreq de CPU + ramoops record-size.
# = payload del dtbo STOCK (27e61d21…, 1 entrada) + fragmentos target-path de dtbo-termico-ramoops/cycle-a.dtso.
# Uso: bash build/gates/mk-dtbo-a.sh        (idempotente; todo en /var/tmp/uke-dtbo-A; imagen en build/bootimg/)
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/build/gates/dtbo-termico-ramoops
W=/var/tmp/uke-dtbo-A
STOCK=$R/android/flash-b/dtbo-b-stock.img
STOCK_SHA=27e61d21fd6a0858135e322eef9e8a223f6612ad24b1913fd7d9d680d602b3d8
BASE=/home/usuario/tmp/uke-audit/base.dtb          # base de vendor_boot (el mismo que usa el ABL), pin por sha
BASE_SHA=3f973c78f7dc6a66f1acea363be27774c51ff174fbf71117ebe74c385547562e
OUT=$R/build/bootimg/dtbo-A-termico-ramoops-20261028.img
MAX_IMG=610304                                      # techo historico de los mkdtbo (dtbo_b); la particion admite 25165824
LOG=$D/GATES-dtbo-A.log
mkdir -p "$W"; : > "$LOG"
exec > >(tee -a "$LOG") 2>&1
die(){ echo "*** FALLO: $* ***"; exit 1; }
sha(){ sha256sum "$1" | cut -d' ' -f1; }

echo "=== G0: pins y herramientas ($(date -Is)) ==="
[ -f "$STOCK" ] && [ "$(sha "$STOCK")" = "$STOCK_SHA" ] || die "stock dtbo != $STOCK_SHA"
[ -f "$BASE" ]  && [ "$(sha "$BASE")"  = "$BASE_SHA" ]  || die "base.dtb != $BASE_SHA"
for t in dtc fdtoverlay fdtget python3 python3.14; do command -v $t >/dev/null || die "falta $t"; done
echo "  OK  stock $STOCK_SHA ; base $BASE_SHA ; $(dtc --version)"
python3 "$D/gen-dtso.py" | cmp - "$D/cycle-a.dtso" || die "cycle-a.dtso no coincide con gen-dtso.py"
echo "  OK  cycle-a.dtso == salida de gen-dtso.py"

echo "=== G1: payload stock (dt_table de 1 entrada) y roundtrip dtc ==="
python3 $R/build/bootimg/dtbo-extract.py "$STOCK" "$W/stock.dtb" | sed 's/^/  /'
dtc -I dtb -O dts -o "$W/stock.dts" "$W/stock.dtb" 2>/dev/null
dtc -I dts -O dtb -o "$W/stock-rt.dtb" "$W/stock.dts" 2>/dev/null
fdtoverlay -i "$BASE" -o "$W/m-stock.dtb" "$W/stock.dtb"
fdtoverlay -i "$BASE" -o "$W/m-stock-rt.dtb" "$W/stock-rt.dtb"
dtc -I dtb -O dts -o "$W/m-stock.dts" "$W/m-stock.dtb" 2>/dev/null
dtc -I dtb -O dts -o "$W/m-stock-rt.dts" "$W/m-stock-rt.dtb" 2>/dev/null
cmp "$W/m-stock.dts" "$W/m-stock-rt.dts" || die "el roundtrip dtc del stock cambia el DT fusionado"
echo "  OK  fdtoverlay(base, stock) == fdtoverlay(base, stock recompilado): DT fusionado identico ($(wc -l < "$W/m-stock.dts") lineas)"

echo "=== G2: overlay standalone (dtc -@) aplica sobre la base ==="
dtc -@ -I dts -O dtb -o "$W/cycle-a-alone.dtbo" "$D/cycle-a.dtso" 2>&1 | grep -v -i warning || true
fdtoverlay -i "$BASE" -o "$W/m-alone.dtb" "$W/cycle-a-alone.dtbo" && echo "  OK  fdtoverlay(base, cycle-a.dtbo) verde"

echo "=== G3: construir payload = stock + fragmentos (texto anadido, patron mkdtbo-s268) ==="
python3 - "$W/stock.dts" "$D/cycle-a.dtso" "$W/new.dts" <<'PY'
import sys,re
st=open(sys.argv[1],encoding='utf-8').read().rstrip().split("\n")
assert st[-1].strip()=="};", "cierre raiz"
cuerpo="\n".join(st[:-1])+"\n"
so=open(sys.argv[2],encoding='utf-8').read()
m=re.search(r"^/ \{\n(.*)\n\};\s*$",so,re.S|re.M); assert m
frag=m.group(1)
ex=set(re.findall(r"^\tfragment@(\d+) \{",cuerpo,re.M)); nu=set(re.findall(r"^\tfragment@(\d+) \{",frag,re.M))
assert not (ex&nu), "colision de fragmentos"; assert min(map(int,nu))>max(map(int,ex)), "indices no posteriores"
assert "__fixups__" not in frag and "&" not in frag.replace("<&uke_","")," solo referencias por etiqueta propia"
open(sys.argv[3],"w",encoding='utf-8').write(cuerpo+frag+"\n};\n")
print("  OK  %d fragmentos existentes (max %d) + %d nuevos (%d..%d); existentes intactos"%(len(ex),max(map(int,ex)),len(nu),min(map(int,nu)),max(map(int,nu))))
PY
dtc -I dts -O dtb -o "$W/new.dtb" "$W/new.dts" 2>&1 | grep -v -i warning || true
dtc -I dts -O dtb -o "$W/new2.dtb" "$W/new.dts" 2>/dev/null; [ "$(sha "$W/new.dtb")" = "$(sha "$W/new2.dtb")" ] || die "dtc no determinista"
echo "  OK  dtc determinista; payload nuevo $(stat -c%s "$W/new.dtb") B (stock $(stat -c%s "$W/stock.dtb") B)"

echo "=== G4: fdtoverlay (mismo algoritmo libfdt del ABL) base + payload nuevo ==="
fdtoverlay -i "$BASE" -o "$W/m-new.dtb" "$W/new.dtb" && echo "  OK  fdtoverlay verde -> $W/m-new.dtb"
dtc -I dtb -O dts -o "$W/m-new.dts" "$W/m-new.dtb" 2>/dev/null

echo "=== G5: gates semanticos (check-a.py) ==="
python3.14 "$D/check-a.py" "$BASE" "$W/stock.dtb" "$W/new.dtb" "$W/m-stock.dtb" "$W/m-new.dtb" || die "check-a.py"

echo "=== G6: dt_table de 1 entrada, roundtrip y tamano ==="
python3 - "$W/new.dtb" "$OUT" <<'PY'
import struct,sys
pay=open(sys.argv[1],'rb').read()
img=(struct.pack(">IIIIIIII",0xD7B7AB1E,64+len(pay),32,32,1,32,4096,0)
     +struct.pack(">IIIIIIII",len(pay),64,0,0,0,0,0,0)+pay)
open(sys.argv[2],'wb').write(img)
PY
# la cabecera/entrada deben ser byte a byte las del stock salvo total_size y dt_size
python3 - "$STOCK" "$OUT" <<'PY'
import struct,sys
a=open(sys.argv[1],'rb').read(64); b=open(sys.argv[2],'rb').read(64)
ha=struct.unpack(">16I",a); hb=struct.unpack(">16I",b)
dif=[i for i in range(16) if ha[i]!=hb[i]]
assert dif==[1,8], "cabecera difiere en campos %s (solo total_size y dt_size pueden)"%dif
print("  OK  cabecera + entrada identicas al stock salvo total_size y dt_size (entrada unica id=0 rev=0, custom=0)")
PY
python3 $R/build/bootimg/dtbo-extract.py "$OUT" "$W/rt.dtb" >/dev/null
[ "$(sha "$W/rt.dtb")" = "$(sha "$W/new.dtb")" ] && echo "  OK  roundtrip del payload byte a byte" || die "roundtrip"
SZ=$(stat -c%s "$OUT"); [ "$SZ" -le "$MAX_IMG" ] || die "imagen $SZ > $MAX_IMG"
echo "  OK  $SZ B <= $MAX_IMG (techo historico) y <= 25165824 (particion dtbo)"

echo "=== G7: uke-dtbo-check.py (proyecto hermano) ==="
python3.14 /home/usuario/proyectos/otro-proyecto/omarchy-uke/bin/uke-dtbo-check.py "$OUT" "$BASE" | tail -6

echo "=== G9: el transform del kernel (uke_abl_transform + uke_abl_native, port check-uke-abl.py) ADMITE el DT nuevo ==="
DT=$R/kernel/pokes/senemos-7.2.9/dt; GEN=$R/kernel/pokes/optim-ouke6/linux-7.2.9/native-generated-v2
mkdir -p "$W/abl"
for m in stock new; do
  python3.14 $DT/abl-root-merge.py "$W/m-$m.dtb" "$W/$m.dtb" "$W/abl-$m.dtb"     # el ABL copia las props de la raiz del dtbo
  python3 -I $DT/check-uke-abl.py "$W/abl-$m.dtb" $DT/bootargs-captura-L52.txt $GEN/ufs.dtbo $GEN/usb.dtbo $GEN/display.dtbo "$W/abl/$m" > "$W/abl/$m.log" 2>&1 || true
  grep -q 'RESULTADO uke_abl_transform = 1 (ADMITIDO)' "$W/abl/$m.log" && grep -q 'RESULTADO uke_abl_native = OK' "$W/abl/$m.log" \
    && echo "  OK  $m: transform ADMITIDO + overlay nativo display OK" || { cat "$W/abl/$m.log" | tail -5; die "el transform no admite el DT $m"; }
done
F="$W/abl/new-final.dtb"
[ "$(fdtget -t x "$F" /reserved-memory/ramoops_region record-size)" = 40000 ] || die "record-size no sobrevive al transform"
[ "$(fdtget -t u "$F" /thermal-zones/cpu-2-0-1/cooling-maps/uke-cpu7-map0 cooling-device)" = "34 0 5" ] || die "mapa prime no sobrevive al transform"
echo "  OK  tras el transform del kernel (DT final): record-size=0x40000 y cpu-2-0-1/uke-cpu7-map0 = <0x22 0 5>"

echo "=== G8: dtc del DT fusionado: cooling-maps y ramoops nuevos ==="
for z in cpu-2-0-1 cpu-1-3-1 cpu-0-0-0 cpuss-1; do
  echo "--- thermal-zones/$z"
  awk -v z="$z" '$1==z && $2=="{" {f=1} f{print} f&&/^\t\t};/{exit}' "$W/m-new.dts" | grep -v "^$" | head -80
done
echo "--- ramoops_region"; grep -n -A12 "ramoops_region {" "$W/m-new.dts" | head -16

echo
echo "IMAGEN: $OUT"
echo "  bytes  = $(stat -c%s "$OUT")"
echo "  sha256 = $(sha "$OUT")"
echo "  payload sha256 = $(sha "$W/new.dtb")"
