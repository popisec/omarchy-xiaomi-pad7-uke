#!/bin/bash
# instalar-koi.sh — copia el widget uke.koi a la tablet (~/.config/omamobile/widgets/uke.koi) como usuario-uke (uid 1001), con copia
# previa en ~/.config/omamobile/uke.koi.bak-<fecha>. No reinicia la shell: el shell no recarga el codigo de un widget de usuario
# al cambiar sus ficheros, hace falta `omarchy-restart-shell` (turno `pantalla`).
set -euo pipefail
AQUI="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
# sin pond.frag ni esquinas.frag (F4): solo hacen falta los .qsb y el widget no puede pasar de 1024 KiB (omamobile-widget: MAX_BYTES)
F=(Widget.qml Estanque.qml koi.js giro.js pondu.js reloj.js clima.js criaturas.js reacciones.js album.js pond.frag.qsb pond.base.frag.qsb esquinas.frag.qsb atlas.png manifest.json README.md)
TS=$(date +%Y%m%d-%H%M%S)
tar -C "$AQUI" --owner=1001 --group=1001 --numeric-owner -cf - "${F[@]}" | ssh -i "$REPO/build/rootfs/uke-arch-root" -o BatchMode=yes root@uke "
  set -e; D=/home/omarchy/.config/omamobile/widgets/uke.koi
  asu() { setpriv --reuid=1001 --regid=1001 --init-groups \"\$@\"; }
  asu cp -a \$D /home/omarchy/.config/omamobile/uke.koi.bak-$TS
  asu tar -C \$D --no-same-owner -xf -
  cd \$D && md5sum ${F[*]}
  echo \"copia previa: ~/.config/omamobile/uke.koi.bak-$TS; ficheros de root en el home: \$(find /home/omarchy -xdev -user root | wc -l)\""
