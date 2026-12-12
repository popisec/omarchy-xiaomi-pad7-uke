#!/bin/bash
# build.sh — compila aq-keepfb.so para la uke (aarch64) en el PC con clang + el sysroot de ~/builds/uke-sysroot,
# y la versión x86_64 + test-keepfb para probar la lógica en el PC (ver test-keepfb.c).
set -e; cd "$(dirname "$0")"; O=${O:-out}; mkdir -p $O
S=${SYSROOT:-$HOME/builds/uke-sysroot}; G=$(ls -d $S/usr/lib/gcc/aarch64-unknown-linux-gnu/* | head -1)
A="--target=aarch64-unknown-linux-gnu --sysroot=$S --gcc-install-dir=$G -fuse-ld=lld"
clang $A -O2 -Wall -Wextra -shared -fPIC -o $O/aq-keepfb.so aq-keepfb.c -ldl -lpthread
clang $A -O2 -I$S/usr/include/libdrm -o $O/test-keepfb-aarch64 test-keepfb.c -ldrm
clang -O2 -Wall -Wextra -shared -fPIC -o $O/aq-keepfb-x86_64.so aq-keepfb.c -ldl -lpthread
clang -O2 $(pkg-config --cflags libdrm) -o $O/test-keepfb test-keepfb.c -ldrm
sha256sum $O/aq-keepfb.so
