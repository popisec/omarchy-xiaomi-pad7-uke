#!/bin/bash
# probar-en-tablet.sh poner|quitar|estado — widget de PRUEBA `uke.koi-giro` (el koi con el parche de giro) en la tablet, AL LADO del
# koi real (uke.koi, w7, que no se toca): lo pone en el hueco libre de la pagina 2 (x2 y3, 4x2) con una copia del estado de w7.
# Necesita el turno `pantalla` (reinicia la shell). `quitar` deja home.json como estaba (sin el item y con su nextId) y borra el widget.
#   poner: aplicar.sh --en <tmp> -> ~/.config/omamobile/widgets/uke.koi-giro (uid 1001) -> item w<nextId> en home.json (jq, con copia)
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
SSH=(ssh -i "$REPO/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=10 root@uke)
PRE='set -e; H=/home/omarchy/.config/omamobile; D=$H/widgets/uke.koi-giro
asu() { setpriv --reuid=1001 --regid=1001 --init-groups env -i LANG=C.UTF-8 HOME=/home/omarchy USER=usuario-uke OMARCHY_PATH=/usr/share/omarchy PATH=/home/omarchy/.local/bin:/usr/local/bin:/usr/bin XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr | head -1) "$@"; }
ver() { jq -c "{nextId, p2: (.pages[1].items | map({id, type, x, y, w, h}))}" $H/home.json; }'
scp -q -i "$REPO/build/rootfs/uke-arch-root" -o BatchMode=yes "$AQUI/poner.jq" root@uke:/tmp/koi-giro-poner.jq
scp -q -i "$REPO/build/rootfs/uke-arch-root" -o BatchMode=yes "$AQUI/quitar.jq" root@uke:/tmp/koi-giro-quitar.jq
case "${1:-estado}" in
  poner)
    T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
    "$AQUI/../aplicar.sh" --en "$T/uke.koi-giro" >/dev/null
    (cd "$T/uke.koi-giro" && rm -rf medir test.js test-giro.js CICLO.md README.md atlas.py && jq '.id = "uke.koi-giro" | .name = "Koi (prueba de giro)"' manifest.json > m && mv m manifest.json)
    tar -C "$T" --owner=1001 --group=1001 --numeric-owner -cf - uke.koi-giro | "${SSH[@]}" "$PRE"'
      asu mkdir -p $H/widgets; asu tar -C $H/widgets --no-same-owner -xf -
      if jq -e ".pages[1].items[] | select(.type == \"user:uke.koi-giro\")" $H/home.json >/dev/null; then echo "ya estaba en home.json"; else
        asu cp -a $H/home.json $H/home.json.bak-koi-giro
        asu sh -c "jq --indent 2 -f /tmp/koi-giro-poner.jq $H/home.json > $H/home.json.giro && mv $H/home.json.giro $H/home.json"
      fi
      asu omarchy-restart-shell >/dev/null 2>&1 || true; sleep 6
      asu omarchy-shell shell call omamobile.home page 1 || true; sleep 1; ver
      echo "ficheros de root en el home: $(find /home/omarchy -xdev -user root | wc -l)"';;
  quitar)
    "${SSH[@]}" "$PRE"'
      for k in 1 2 3; do
        asu sh -c "jq --indent 2 -f /tmp/koi-giro-quitar.jq $H/home.json > $H/home.json.giro && mv $H/home.json.giro $H/home.json"
        asu omarchy-restart-shell >/dev/null 2>&1 || true; sleep 6
        jq -e ".pages[1].items[] | select(.type == \"user:uke.koi-giro\")" $H/home.json >/dev/null || break     # la shell no lo reescribio
      done
      asu rm -rf $D; asu omarchy-shell shell call omamobile.home page 1 || true; ver; ls $H/widgets
      echo "ficheros de root en el home: $(find /home/omarchy -xdev -user root | wc -l)"';;
  estado) "${SSH[@]}" "$PRE"'
      ver; ls $H/widgets; ls $H | grep giro || true';;
esac
