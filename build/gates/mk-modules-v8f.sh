#!/bin/bash
# mk-modules-v8f.sh — 11-nov-2026: arma el tarball de modulos de v8f (release -ouke11) con la MISMA estructura que el de v8b
# (modules-…-ouke8-con-propios.tar.zst, d05d3708): lib/modules/$KREL/{kernel,extra,updates,modules.*} + usr/lib/uke-camaras/ouke11/*.ko,
# dueño root:root, y propios-ouke11.sha256 (26 lineas: los 15 de extra/updates + 11 de camaras; uke_audio_e8a NO, como en v8b).
# Entradas: build11/modinst (build-v8e.sh) y v8e-propios/ouke10 (build-v8e-propios.sh). Solo PC; no toca la tablet.
set -euo pipefail
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; D=$R/kernel/pokes/optim-ouke6; B=$D/build12; P=$D/v8f-propios/ouke11
KREL=$(cat "$B/include/config/kernel.release"); [ "$KREL" = 7.2.9-senemos.1.4054.3-ouke11 ] || { echo "release $KREL"; exit 1; }
OUT=$D/v8f-propios; TB=$OUT/modules-$KREL-con-propios.tar.zst; SH=$OUT/propios-ouke11.sha256
T=$(mktemp -d /var/tmp/v8f-mods.XXXXXX); trap 'rm -rf "$T"' EXIT
L=$T/lib/modules/$KREL; C=$T/usr/lib/uke-camaras/ouke11
mkdir -p "$T/lib/modules" "$C"
cp -a "$B/modinst/lib/modules/$KREL" "$L"; rm -f "$L/build" "$L/source"; mkdir -p "$L/extra" "$L/updates"
n=0
while read -r dst src _; do
  case "$dst" in extra/uke_audio_e8a.ko) continue;; esac
  [ -s "$P/$src" ] || { echo "falta $P/$src"; exit 1; }
  case "$dst" in camaras/*) cp "$P/$src" "$C/${dst#camaras/}";; *) cp "$P/$src" "$L/$dst";; esac
  n=$((n+1))
done < "$P/mapa.txt"
[ $n = 26 ] || { echo "propios: $n (esperado 26)"; exit 1; }
vm=$(find "$T" -name '*.ko' -print0 | xargs -0 modinfo -F vermagic | sort | uniq -c)
[ "$(echo "$vm" | wc -l)" = 1 ] && echo "$vm" | grep -qE " $KREL SMP preempt mod_unload aarch64$" || { echo "vermagic: $vm"; exit 1; }
depmod -b "$T" -e -F "$B/System.map" "$KREL" 2> "$T/depmod.err"; [ ! -s "$T/depmod.err" ] || { cat "$T/depmod.err"; exit 1; }
(cd "$T" && find lib/modules/$KREL/extra lib/modules/$KREL/updates usr/lib/uke-camaras/ouke10 -name '*.ko' | sort | xargs sha256sum) > "$SH"
[ "$(wc -l < "$SH")" = 26 ] || { echo "sha256 de propios != 26"; exit 1; }
(cd "$T" && tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-11-11 00:00:00 UTC' -cf - lib usr) | zstd -q -19 -T0 -o "$TB" -f
echo "lib: $(find "$L" -name '*.ko' | wc -l) .ko · camaras: $(find "$C" -name '*.ko' | wc -l) .ko · vermagic: $(echo $vm)"
sha256sum "$TB" "$SH"
