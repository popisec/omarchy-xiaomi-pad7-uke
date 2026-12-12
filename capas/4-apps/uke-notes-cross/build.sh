#!/bin/bash
# Empaqueta uke-notes para la uke (aarch64) EN EL PC (regla 6: no se compila en la tablet; decision del dueño 28-oct-2026).
#   build.sh sysroot            copia el sysroot de la tablet (cabeceras y .so) a ~/builds/uke-sysroot (solo lectura en la tablet)
#   build.sh paquete [REPO]     makepkg con CARCH=aarch64 sobre HEAD de REPO (por defecto ~/proyectos/otro-proyecto) -> ~/builds/uke-notes-pkg
# El paquete se instala en la tablet con pacman -U (turno «sistema») tras comprobar su sha256.
set -Eeuo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); R=$(git -C "$HERE" rev-parse --show-toplevel)
SR=${UKE_SYSROOT:-$HOME/builds/uke-sysroot}
SSH=(ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes "${UKE_HOST:-root@uke}")
case "${1:-}" in
sysroot)
  mkdir -p "$SR"
  "${SSH[@]}" bash -s <<'EOS' | tar --zstd -x -C "$SR"
cd /
{ echo usr/include; echo usr/lib/gcc; echo usr/lib/cmake; echo usr/lib/pkgconfig; echo usr/lib/qt6
  find usr/lib -maxdepth 1 \( -name '*.so*' -o -name '*.o' -o -name '*.a' \) ! -name 'libLLVM*' ! -name 'libwebkit*' \
    ! -name 'libmozjs*' ! -name 'libjavascriptcore*' ! -name 'libgallium*' ! -name 'libclang*'
} > /root/sysroot-list.txt
tar -c --zstd -T /root/sysroot-list.txt 2>/dev/null | cat
rm -f /root/sysroot-list.txt
EOS
  du -sh "$SR" ;;
paquete)
  REPO=${2:-$HOME/proyectos/otro-proyecto}
  # Qt del PC (moc, rcc, qmlcachegen) = Qt del sysroot (copia de la tablet), o el codigo generado no vale.
  [ -f "$SR/usr/lib/libQt6Core.so" ] || { echo "falta el sysroot: build.sh sysroot"; exit 1; }
  qv() { grep -ho 'PACKAGE_VERSION "[^"]*"' "$1"/usr/lib/cmake/Qt6Core/Qt6CoreConfigVersion*.cmake | head -1; }
  [ "$(qv /)" = "$(qv "$SR")" ] || { echo "Qt distinto: PC [$(qv /)] sysroot [$(qv "$SR")]"; exit 1; }
  W=$HOME/builds/uke-notes-pkg; rm -rf "$W"; mkdir -p "$W"
  cp "$REPO"/pkgbuild/{PKGBUILD,install.sh,uke-notes.desktop,uke-notes.svg} "$W/"
  sed "s|^CARCH=.*|CARCH=\"aarch64\"|; s|^CHOST=.*|CHOST=\"aarch64-unknown-linux-gnu\"|; \
       s|^CFLAGS=.*|CFLAGS=\"-O2 -pipe\"|; s|^CXXFLAGS=.*|CXXFLAGS=\"-O2 -pipe\"|; s|^LDFLAGS=.*|LDFLAGS=\"-Wl,-O1\"|; \
       s|^LTOFLAGS=.*|LTOFLAGS=\"\"|; s|^RUSTFLAGS=.*|RUSTFLAGS=\"\"|; s|^PKGEXT=.*|PKGEXT='.pkg.tar.zst'|" \
       /etc/makepkg.conf > "$W/makepkg-aarch64.conf"
  cd "$W"
  env CMAKE_TOOLCHAIN_FILE="$HERE/aarch64-uke.cmake" UKE_NOTES_SRC="$REPO" \
    makepkg --config "$W/makepkg-aarch64.conf" -fd --noconfirm > "$W/makepkg.log" 2>&1 || { tail -30 "$W/makepkg.log"; exit 1; }
  for p in "$W"/*.pkg.tar.zst; do
    bin=$(bsdtar -xOf "$p" usr/bin/uke-notes | file -b - | cut -d, -f2)
    echo "$(sha256sum "$p")   [binario:$bin]"
  done ;;
*) sed -n '2,6p' "$0"; exit 2 ;;
esac
