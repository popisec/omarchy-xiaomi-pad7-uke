#!/bin/bash
# tablet-f7.sh — pruebas de F7 (arreglos) en la tablet desde el PC (turno `pantalla`). Clave de uke-arch-root; nada de root en /home/omarchy.
# Como f4/tablet-f4.sh (sesiones, copia, ajustes, grabar, pagina2, ws3, aviso, audio se le pasan tal cual), mas:
#   tablet-f7.sh instalar-b ID [BASE.qsb]  copia el widget del repo a ~/.config/omamobile/widgets/ID (id uke.koi.f7*); con BASE.qsb, ese fichero
#                                         hace de pond.base.frag.qsb (variantes de la biseccion del shader de calma)
#   tablet-f7.sh borrar-b ID              quita esa copia (solo ids uke.koi.f7*)
#   tablet-f7.sh tipo ID                  w7 pasa a «user:ID» (uke.koi o uke.koi.f7*; jq, relee justo antes; conserva config)
#   tablet-f7.sh estado-sha               sha256 de config.estado de w7 (para comprobar que el estado del dueno no cambia)
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
K="$REPO/build/rootfs/uke-arch-root"
SSH() { ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=10 root@uke "$@"; }
ASU='asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }'
case "${1:-}" in
  instalar-b)
    ID="$2"; case "$ID" in uke.koi.f7*) ;; *) echo "id debe empezar por uke.koi.f7" >&2; exit 1;; esac
    T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
    cp "$W"/{Widget.qml,Estanque.qml,koi.js,giro.js,pondu.js,reloj.js,clima.js,criaturas.js,reacciones.js,album.js,pond.frag.qsb,pond.base.frag.qsb,esquinas.frag.qsb,atlas.png} "$T"/
    [ -n "${3:-}" ] && cp "$3" "$T/pond.base.frag.qsb"
    jq --arg id "$ID" '.id = $id | .name = "Koi (F7 prueba)"' "$W/manifest.json" > "$T/manifest.json"
    tar -C "$T" --owner=1001 --group=1001 --numeric-owner -cf - . | SSH "$ASU; D=/home/omarchy/.config/omamobile/widgets/$ID; asu mkdir -p \$D && asu tar -C \$D --no-same-owner -xf - && cd \$D && md5sum pond.base.frag.qsb pond.frag.qsb && du -sb \$D && echo \"root en el home: \$(find /home/omarchy -xdev -user root | wc -l)\"" ;;
  borrar-b)
    ID="$2"; case "$ID" in uke.koi.f7*) ;; *) echo "id debe empezar por uke.koi.f7" >&2; exit 1;; esac
    SSH "$ASU; asu rm -rf /home/omarchy/.config/omamobile/widgets/$ID; ls /home/omarchy/.config/omamobile/widgets/" ;;
  tipo)
    case "$2" in uke.koi|uke.koi.f7*) ;; *) echo "tipo: uke.koi o uke.koi.f7*" >&2; exit 1;; esac
    SSH "bash -s -- user:$2" <<'REMOTO'
H=/home/omarchy/.config/omamobile/home.json
asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }
printf '%s' "$1" > /tmp/koi-f7-tipo; chmod 644 /tmp/koi-f7-tipo
asu sh -c "jq --rawfile t /tmp/koi-f7-tipo '(.pages[].items[]|select(.id==\"w7\")|.type) = \$t' $H > $H.tmp-koi-f7 && mv $H.tmp-koi-f7 $H"
jq -c '[.pages[].items[]|select(.id=="w7")|{type, c:(.config|del(.estado)), estado:(.config.estado|type)}]' $H
REMOTO
    ;;
  estado-sha) SSH 'jq -c "[.pages[].items[]|select(.id==\"w7\")|.config.estado]" /home/omarchy/.config/omamobile/home.json | sha256sum' ;;
  sesiones|copia|ajustes|grabar|pagina2|ws3|aviso|audio) exec "$AQUI/../f4/tablet-f4.sh" "$@" ;;
  *) sed -n 2,9p "$0"; exit 1 ;;
esac
