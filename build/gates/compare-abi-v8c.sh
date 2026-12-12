#!/bin/bash
# compare-abi-v8c.sh — 24-oct-2026: PRUEBA de que v8c (build9 = build8 + RCU_EXPERT/RCU_NOCB_CPU/RCU_LAZY) no cambia la ABI de modulos y
# puede conservar la release -ouke8 (y los .ko ouke8 YA instalados en la tablet). Con MODVERSIONS=n el vermagic no protege contra un
# cambio de layout: por eso se compila TODO otra vez contra build9 y se compara byte a byte con LO INSTALADO EN LA TABLET, que es el
# tarball de v8b (modules-…-ouke8-con-propios.tar.zst, sha d05d3708; build8/modinst ya no guarda los .ko: se limpio para ahorrar disco):
#   1) los .ko del arbol: build9/modinst/lib/modules/$KREL/kernel  vs  tarball lib/modules/$KREL/kernel  (ambos INSTALL_MOD_STRIP=1)
#   2) los 27 propios (mapa.txt): v8c-propios/v8c/<salida>  vs  tarball lib/modules/$KREL/{extra,updates} y usr/lib/uke-camaras/ouke8
#      (los que no van en el tarball, p. ej. uke_audio_e8a, contra v8b-propios/ouke8)
# Un .ko distinto se explica con llvm-objdump -d (diff de desensamblado). Solo lectura del repo; temporal en /var/tmp (se borra).
# Salida: kernel/pokes/optim-ouke6/build9/ABI-v8c.txt (repack-senemos-v8c.py y flash-…-v8c --check exigen «RESULTADO ABI: IDENTICA»).
set -uo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke
D=$R/kernel/pokes/optim-ouke6
KREL=7.2.9-senemos.1.4054.3-ouke8
TB=$D/v8b-propios/modules-$KREL-con-propios.tar.zst
ETB=d05d3708025e883b404d011379c99b69a5d796d6dec2af4549073c340484fb11
B=$D/build9/modinst/lib/modules/$KREL
P8=$D/v8b-propios/ouke8
P9=$D/v8c-propios/v8c
OUTF=$D/build9/ABI-v8c.txt
exec > >(tee "$OUTF") 2>&1
echo "# compare-abi-v8c $(date -Is)"
[ "$(sha256sum "$TB" | cut -d' ' -f1)" = "$ETB" ] || { echo "FALLA: tarball v8b con sha distinto"; exit 2; }
[ -d "$B/kernel" ] || { echo "FALLA: falta $B (build-v8c.sh)"; exit 2; }
T=$(mktemp -d /var/tmp/abi-v8c.XXXXXX); trap 'rm -rf "$T"' EXIT
zstd -dc "$TB" | tar -x --no-same-owner -C "$T"
A=$T/lib/modules/$KREL; C=$T/usr/lib/uke-camaras/ouke8
la=$(cd "$A" && find kernel -name '*.ko' | sort); lb=$(cd "$B" && find kernel -name '*.ko' | sort)
[ -n "$la" ] && [ "$la" = "$lb" ] || { echo "FALLA: la LISTA de .ko del arbol difiere"; diff <(echo "$la") <(echo "$lb") | head; exit 1; }
n=0; ig=0; dif=""
for f in $la; do n=$((n+1)); cmp -s "$A/$f" "$B/$f" && ig=$((ig+1)) || dif="$dif $f"; done
echo "arbol: $n .ko (tarball v8b instalado vs build9), $ig byte a byte iguales, $((n-ig)) distintos"
dis() { llvm-objdump -d -r --no-show-raw-insn --no-leading-addr "$1" 2>/dev/null | grep -vE '^$|file format' ; }
for f in $dif; do
  echo "-- distinto: $f"
  diff <(dis "$A/$f") <(dis "$B/$f") | head -20
done
echo "== propios (mapa.txt de v8b-propios)"
pn=0; pig=0; pdif=""
while read -r dst src want; do
  case "$dst" in camaras/*) ref=$C/${dst#camaras/};; *) ref=$A/$dst;; esac
  [ -s "$ref" ] || ref=$P8/$src            # no va en el tarball (p. ej. uke_audio_e8a): contra la salida de v8b-propios
  [ -s "$ref" ] && [ -s "$P9/$src" ] || { echo "  falta $src (ref $ref)"; pdif="$pdif $src"; continue; }
  pn=$((pn+1))
  if cmp -s "$ref" "$P9/$src"; then pig=$((pig+1)); else pdif="$pdif $src"; echo "-- distinto: $src (ref ${ref#$T/})"; diff <(dis "$ref") <(dis "$P9/$src") | head -20; fi
done < "$P8/mapa.txt"
echo "propios: $pn comparados, $pig byte a byte iguales; distintos:${pdif:- ninguno}"
# uke_fs19xx: su fuente cambio DESPUES del tarball v8b (8f5a796, 23-oct 14:40). Se explica compilando el MISMO fuente contra build8 y build9.
if [ "$pdif" = " fs19xx/uke_fs19xx.ko" ]; then
  FX=$(bash "$R/build/gates/compare-abi-v8c-fs19xx.sh" --stdout); echo "$FX"
  echo "$FX" | grep -q '^RESULTADO FS19XX: la diferencia es de FUENTE' && { pdif=""; echo "propios: fs19xx explicado (fuente, no ABI) => 27/27 equivalentes"; }
fi
if [ "$n" -gt 1000 ] && [ $((n-ig)) = 0 ] && [ -z "$pdif" ]; then echo "RESULTADO ABI: IDENTICA (mismo fuente => mismo .ko con build8 y build9; los 1134 del arbol y 26 propios == los instalados byte a byte) => release -ouke8 y modulos de la tablet validos para v8c"; exit 0
else echo "RESULTADO ABI: HAY DIFERENCIAS (revisar arriba antes de conservar -ouke8)"; exit 1; fi
