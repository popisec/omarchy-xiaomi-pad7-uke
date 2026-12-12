#!/bin/bash
# tablet-f4.sh — pruebas de F4 (reacciones) en la tablet desde el PC (turno `pantalla`). Clave de uke-arch-root; nada de root en /home/omarchy.
# Como f2/tablet-f2.sh (sesiones, copia, tipo, ajustes, grabar, pagina2, ws3 se le pasan tal cual), mas:
#   tablet-f4.sh instalar-b ID            copia el widget del repo (con reacciones.js) a ~/.config/omamobile/widgets/ID (id uke.koi.f4*)
#   tablet-f4.sh borrar-b ID              quita esa copia (solo ids uke.koi.f4*)
#   tablet-f4.sh aviso [vacio]            escribe el fichero de avisos de PRUEBA ~/.local/state/uke-koi/live-prueba.json (como 1001):
#                                         una fila {key: "uprueba<ms>", ts: ahora} o, con «vacio», [] (nunca toca el live.json de uke.avisos)
#   tablet-f4.sh audio get|mute|unmute    volumen del sink por defecto (wpctl como 1001)
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
K="$REPO/build/rootfs/uke-arch-root"
SSH() { ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=10 root@uke "$@"; }
ASU='asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus "$@"; }'
case "${1:-}" in
  instalar-b)
    ID="$2"; case "$ID" in uke.koi.f4*) ;; *) echo "id debe empezar por uke.koi.f4" >&2; exit 1;; esac
    T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
    cp "$W"/{Widget.qml,Estanque.qml,koi.js,giro.js,pondu.js,reloj.js,clima.js,criaturas.js,reacciones.js,pond.frag.qsb,pond.base.frag.qsb,esquinas.frag.qsb,atlas.png} "$T"/
    jq --arg id "$ID" '.id = $id | .name = "Koi (F4 prueba)"' "$W/manifest.json" > "$T/manifest.json"
    tar -C "$T" --owner=1001 --group=1001 --numeric-owner -cf - . | SSH "$ASU; D=/home/omarchy/.config/omamobile/widgets/$ID; asu mkdir -p \$D && asu tar -C \$D --no-same-owner -xf - && cd \$D && md5sum pond.base.frag.qsb pond.frag.qsb reacciones.js Widget.qml && echo \"root en el home: \$(find /home/omarchy -xdev -user root | wc -l)\"" ;;
  borrar-b)
    ID="$2"; case "$ID" in uke.koi.f4*) ;; *) echo "id debe empezar por uke.koi.f4" >&2; exit 1;; esac
    SSH "$ASU; asu rm -rf /home/omarchy/.config/omamobile/widgets/$ID; ls /home/omarchy/.config/omamobile/widgets/" ;;
  aviso)
    SSH "bash -s -- ${2:-uno}" <<'REMOTO'
asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }
D=/home/omarchy/.local/state/uke-koi; F=$D/live-prueba.json
asu mkdir -p $D
if [ "$1" = vacio ]; then asu sh -c "printf '[]\n' > $F.tmp && mv $F.tmp $F"
else asu sh -c "printf '[{\"key\":\"uprueba%s\",\"ts\":%s}]\n' \$(date +%s%3N) \$(date +%s.%3N) > $F.tmp && mv $F.tmp $F"; fi
cat $F; stat -c '%U %n' $F
REMOTO
    ;;
  audio)
    case "$2" in get) A="get-volume";; mute) A="set-mute @DEFAULT_AUDIO_SINK@ 1";; unmute) A="set-mute @DEFAULT_AUDIO_SINK@ 0";; *) exit 1;; esac
    [ "$2" = get ] && A="get-volume @DEFAULT_AUDIO_SINK@"
    SSH "$ASU; asu wpctl $A; asu wpctl get-volume @DEFAULT_AUDIO_SINK@" ;;
  sesiones|copia|tipo|ajustes|grabar|pagina2|ws3) exec "$AQUI/../f2/tablet-f2.sh" "$@" ;;
  *) sed -n 2,9p "$0"; exit 1 ;;
esac
