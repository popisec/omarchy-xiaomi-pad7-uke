#!/bin/bash
# tablet-f5.sh — pruebas de F5 (album) en la tablet desde el PC (turno `pantalla`). Clave de uke-arch-root; nada de root en /home/omarchy.
# Como f4/tablet-f4.sh (sesiones, copia, tipo, ajustes, grabar, pagina2, ws3, audio se le pasan tal cual), mas:
#   tablet-f5.sh instalar-b ID        copia el widget del repo (con album.js) a ~/.config/omamobile/widgets/ID (id uke.koi.f5*)
#   tablet-f5.sh borrar-b ID          quita esa copia (solo ids uke.koi.f5*)
#   tablet-f5.sh pulsar GESTO ...     f5/pulsar.py: larga:X,Y[,SEG] | toque:X,Y | espera:SEG (pixeles de arte; no toca si hay una ventana delante)
#   tablet-f5.sh estado-guardar|estado-comprobar   copia del config.estado de w7 (/root/koi-f5-estado-antes.json) y comparacion
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
K="$REPO/build/rootfs/uke-arch-root"
SSH() { ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=10 root@uke "$@"; }
ASU='asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }'
H=/home/omarchy/.config/omamobile/home.json
case "${1:-}" in
  instalar-b)
    ID="$2"; case "$ID" in uke.koi.f5*) ;; *) echo "id debe empezar por uke.koi.f5" >&2; exit 1;; esac
    T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
    cp "$W"/{Widget.qml,Estanque.qml,koi.js,giro.js,pondu.js,reloj.js,clima.js,criaturas.js,reacciones.js,album.js,pond.frag.qsb,pond.base.frag.qsb,esquinas.frag.qsb,atlas.png} "$T"/
    jq --arg id "$ID" '.id = $id | .name = "Koi (F5 prueba)"' "$W/manifest.json" > "$T/manifest.json"
    tar -C "$T" --owner=1001 --group=1001 --numeric-owner -cf - . | SSH "$ASU; D=/home/omarchy/.config/omamobile/widgets/$ID; asu mkdir -p \$D && asu tar -C \$D --no-same-owner -xf - && cd \$D && md5sum pond.frag.qsb album.js Widget.qml && du -sb \$D && echo \"root en el home: \$(find /home/omarchy -xdev -user root | wc -l)\"" ;;
  borrar-b)
    ID="$2"; case "$ID" in uke.koi.f5*) ;; *) echo "id debe empezar por uke.koi.f5" >&2; exit 1;; esac
    SSH "$ASU; asu rm -rf /home/omarchy/.config/omamobile/widgets/$ID; ls /home/omarchy/.config/omamobile/widgets/" ;;
  pulsar) shift; SSH "python3 -I - $(printf '%q ' "$@")" < "$AQUI/pulsar.py" ;;
  estado-guardar) SSH "[ -f /root/koi-f5-estado-antes.json ] || jq -cS '[.pages[].items[]|select(.id==\"w7\")|.config.estado][0]' $H > /root/koi-f5-estado-antes.json; sha256sum /root/koi-f5-estado-antes.json" ;;
  estado-comprobar)
    SSH "jq -cS '[.pages[].items[]|select(.id==\"w7\")|.config.estado][0]' $H > /root/koi-f5-estado-despues.json; sha256sum /root/koi-f5-estado-*.json
         for f in antes despues; do jq -c '{p: [.p[]|.[0:8]], r: [.r[]|.[0:9]], h: .h, gn, id, sm}' /root/koi-f5-estado-\$f.json | sha256sum; done
         jq -c '{ah, p: [.p[]|[.[0], .[1], .[8]]], r: (.r|length)}' /root/koi-f5-estado-antes.json /root/koi-f5-estado-despues.json" ;;
  tipo)
    case "$2" in uke.koi|uke.koi.f5*) ;; *) echo "tipo: uke.koi o uke.koi.f5*" >&2; exit 1;; esac
    SSH "bash -s -- user:$2" <<'REMOTO'
H=/home/omarchy/.config/omamobile/home.json
asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }
printf '%s' "$1" > /tmp/koi-f5-tipo; chmod 644 /tmp/koi-f5-tipo
asu sh -c "jq --rawfile t /tmp/koi-f5-tipo '(.pages[].items[]|select(.id==\"w7\")|.type) = \$t' $H > $H.tmp-koi-f5 && mv $H.tmp-koi-f5 $H"
jq -c '[.pages[].items[]|select(.id=="w7")|{type, c:(.config|del(.estado)), estado:(.config.estado|type)}]' $H
REMOTO
    ;;
  sesiones|copia|ajustes|grabar|pagina2|ws3|audio|aviso) exec "$AQUI/../f4/tablet-f4.sh" "$@" ;;
  *) sed -n 2,8p "$0"; exit 1 ;;
esac
