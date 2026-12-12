#!/bin/bash
# Compila folio 0.8.4 + parche táctil para la uke en el PC (clang cruzado + sysroot de la tablet, como uke-notes-cross).
# Uso: build.sh   (UKE_SYSROOT=… para otro sysroot; FOLIO_SRC=clon de github.com/omacom/folio con la etiqueta v0.8.4)
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
SR=${UKE_SYSROOT:-$HOME/builds/uke-sysroot}
: "${FOLIO_SRC:?clon de https://github.com/omacom/folio}"
qv() { grep -ho 'PACKAGE_VERSION "[0-9][^"]*"' "$1"/usr/lib/cmake/Qt6Core/Qt6CoreConfigVersion*.cmake | head -1; }
[ "$(qv /)" = "$(qv "$SR")" ] || { echo "Qt distinto: PC [$(qv /)] sysroot [$(qv "$SR")]"; exit 1; }
W=$HOME/builds/folio-uke-pkg; rm -rf "$W"; mkdir -p "$W"; cp "$HERE/PKGBUILD" "$W/"
sed "s|^CARCH=.*|CARCH=\"aarch64\"|; s|^CHOST=.*|CHOST=\"aarch64-unknown-linux-gnu\"|; \
     s|^CFLAGS=.*|CFLAGS=\"-O2 -pipe\"|; s|^CXXFLAGS=.*|CXXFLAGS=\"-O2 -pipe\"|; s|^LDFLAGS=.*|LDFLAGS=\"-Wl,-O1\"|; \
     s|^LTOFLAGS=.*|LTOFLAGS=\"\"|; s|^RUSTFLAGS=.*|RUSTFLAGS=\"\"|; s|^PKGEXT=.*|PKGEXT='.pkg.tar.zst'|" \
     /etc/makepkg.conf > "$W/makepkg-aarch64.conf"
cd "$W"
env UKE_SYSROOT="$SR" CMAKE_TOOLCHAIN_FILE="$HERE/../uke-notes-cross/aarch64-uke.cmake" UKE_FOLIO_DIR="$HERE" FOLIO_SRC="$FOLIO_SRC" \
  makepkg --config "$W/makepkg-aarch64.conf" -fd --noconfirm --skipinteg > "$W/makepkg.log" 2>&1 || { tail -30 "$W/makepkg.log"; exit 1; }
for p in "$W"/*.pkg.tar.zst; do
  echo "$(sha256sum "$p")   [$(bsdtar -xOf "$p" usr/bin/folio | file -b - | cut -d, -f1-2)]"
done
