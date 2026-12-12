#!/bin/bash
# instalar.sh — widgets OWL de omamobile.home (koi-pond, earthquakes, forecast… y la pestaña Store) en la uke.
# Equivale al paquete upstream omamobile-owl-widgets 0.1.3 (arch=any, solo datos) SIN ejecutar nada de lo bajado:
# su PKGBUILD/install/test no se corren (el 6-dic el clasificador denegó makepkg por eso). Se bajan los widget.owl
# del store de Simon Schubert (MIT) al commit que fija upstream, se comprueba cada uno contra el sha256 de su
# index.json (stage-owl.py, nuestro) y contra MANIFEST.sha256, y se copian a /usr/share/omamobile/owl-widgets.
# Turno `sistema`. Después hay que reiniciar el shell (turno `pantalla`): omamobile.home cachea el «no está».
#   ./instalar.sh           baja, verifica e instala
#   ./instalar.sh --quitar  borra lo instalado (según MANIFEST.sha256)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
SSH=(ssh -i "$ROOT/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=10 "${UKE_HOST:-root@uke}")
OMAMOBILE=c6d21721179ec715f586e9ed1d966704ba8b7575   # = paquete/UPSTREAM-COMMIT.txt
STORE=b63886b75e02ccef1a8a11baeef2d6eff7a374af        # _commit del PKGBUILD de omamobile-owl-widgets
if [ "${1:-}" = --quitar ]; then
	"${SSH[@]}" "rm -rf /usr/share/omamobile/owl-widgets /usr/share/licenses/omamobile-owl-widgets; rmdir /usr/share/omamobile 2>/dev/null; echo quitado"
	exit 0
fi
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git -C "$T" init -q om; git -C "$T/om" remote add o https://github.com/derekross/omamobile.git
git -C "$T/om" sparse-checkout set packages/omamobile-owl-widgets
git -C "$T/om" fetch -q --depth 1 --filter=blob:none o "$OMAMOBILE"; git -C "$T/om" checkout -q FETCH_HEAD
git -C "$T" init -q store; git -C "$T/store" remote add o https://github.com/SimonSchubert/omarchy-widgets.git
git -C "$T/store" fetch -q --filter=blob:none o '+refs/heads/*:refs/remotes/o/*'; git -C "$T/store" checkout -q "$STORE"
python3 -I "$HERE/stage-owl.py" "$T/om/packages/omamobile-owl-widgets" "$T/store" "$T/stage"
(cd "$T/stage/usr/share" && sha256sum -c --quiet "$HERE/MANIFEST.sha256") && echo "MANIFEST.sha256: OK"
tar -C "$T/stage" --owner=0 --group=0 --numeric-owner -cf - usr | "${SSH[@]}" "set -e; tar -C / --no-overwrite-dir -xf -
	chmod -R a+rX /usr/share/omamobile /usr/share/licenses/omamobile-owl-widgets
	echo \"instalado: \$(find /usr/share/omamobile/owl-widgets -name widget.owl | wc -l) widgets, version \$(cat /usr/share/omamobile/owl-widgets/version)\""
