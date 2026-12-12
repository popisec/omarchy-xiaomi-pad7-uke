#!/bin/bash
# tablet-f2.sh — pruebas de F2 en la tablet desde el PC (turno `pantalla`). Clave de uke-arch-root; nada de root en /home/omarchy.
#   tablet-f2.sh sesiones                 m_sessions de Hyprland (herramientas/sonda/hypr-sesiones-captura.py; solo lectura)
#   tablet-f2.sh copia                    copia previa de home.json (home.json.bak-koi-f2, una sola vez)
#   tablet-f2.sh instalar-b ID            copia el widget del repo a ~/.config/omamobile/widgets/ID con el id del manifest cambiado (para ABAB
#                                         sin reiniciar la shell: el inicio carga un widget nuevo al verlo; borrar-b lo quita)
#   tablet-f2.sh borrar-b ID              quita esa copia (solo ids uke.koi.f2*)
#   tablet-f2.sh tipo ID                  w7 pasa a «user:ID» (jq, relee justo antes; conserva config)
#   tablet-f2.sh ajustes '{"temp":31}'    fusiona en config de w7 (t2/ajustes-remoto.sh: conserva config.estado); '{}' = sin forzados
#   tablet-f2.sh grabar DIR SEG FPS [png] grim -g en bucle (f2/grabar-grim.py) de la casilla y trae los fotogramas a DIR (PC)
#   tablet-f2.sh pagina2 | ws3            como t2/tablet.sh
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; W="$AQUI/.."; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
K="$REPO/build/rootfs/uke-arch-root"
SSH() { ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=10 root@uke "$@"; }
GEO=${GEO:-"541,256 1050x370"}
H=/home/omarchy/.config/omamobile/home.json
ASU='asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }'
case "$1" in
  sesiones) SSH 'python3 -I /root/hypr-sesiones-captura.py 2>&1 | head -1' ;;
  copia) SSH "$ASU; [ -f $H.bak-koi-f2 ] || asu cp -a $H $H.bak-koi-f2; ls -la $H.bak-koi-f2" ;;
  instalar-b)
    ID="$2"; case "$ID" in uke.koi.f2*) ;; *) echo "id debe empezar por uke.koi.f2" >&2; exit 1;; esac
    T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
    cp "$W"/{Widget.qml,Estanque.qml,koi.js,giro.js,pondu.js,reloj.js,clima.js,criaturas.js,reacciones.js,pond.frag.qsb,pond.base.frag.qsb,esquinas.frag.qsb,atlas.png} "$T"/
    jq --arg id "$ID" '.id = $id | .name = "Koi (F2 prueba)"' "$W/manifest.json" > "$T/manifest.json"
    tar -C "$T" --owner=1001 --group=1001 --numeric-owner -cf - . | SSH "$ASU; D=/home/omarchy/.config/omamobile/widgets/$ID; asu mkdir -p \$D && asu tar -C \$D --no-same-owner -xf - && cd \$D && md5sum pond.base.frag.qsb koi.js && echo \"root en el home: \$(find /home/omarchy -xdev -user root | wc -l)\"" ;;
  borrar-b)
    ID="$2"; case "$ID" in uke.koi.f2*) ;; *) echo "id debe empezar por uke.koi.f2" >&2; exit 1;; esac
    SSH "$ASU; asu rm -rf /home/omarchy/.config/omamobile/widgets/$ID; ls /home/omarchy/.config/omamobile/widgets/" ;;
  tipo)
    case "$2" in uke.koi|uke.koi.f2*|uke.koi.f4*) ;; *) echo "tipo: uke.koi, uke.koi.f2* o uke.koi.f4*" >&2; exit 1;; esac
    SSH "bash -s -- user:$2" <<'REMOTO'
H=/home/omarchy/.config/omamobile/home.json
asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }
printf '%s' "$1" > /tmp/koi-f2-tipo; chmod 644 /tmp/koi-f2-tipo
asu sh -c "jq --rawfile t /tmp/koi-f2-tipo '(.pages[].items[]|select(.id==\"w7\")|.type) = \$t' $H > $H.tmp-koi-f2 && mv $H.tmp-koi-f2 $H"
jq -c '[.pages[].items[]|select(.id=="w7")|{type, c:(.config|del(.estado)), estado:(.config.estado|type)}]' $H
REMOTO
    ;;
  ajustes) SSH "bash -s -- $(printf %q "${2:-{\}}")" < "$REPO/capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/t2/ajustes-remoto.sh" ;;
  grabar)
    D="$2"; N=$(basename "$D"); mkdir -p "$D"
    SSH "python3 -I - /tmp/koi-f2/$N $3 $4 \"$GEO\" ${5:-}" < "$AQUI/grabar-grim.py"
    SSH "tar -C /tmp/koi-f2/$N -cf - . && rm -rf /tmp/koi-f2/$N" | tar -C "$D" -xf - ;;
  pagina2) SSH 'cd /root && python3 -B mt-inject.py --path-file /tmp/mtp --wait 1 "path:2700,1200;500,1200" 2>&1 | tail -1' ;;
  ws3)
    SSH 'asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr|head -1) "$@"; }; asu hyprctl dispatch "hl.dsp.focus({ workspace = 3 })"; asu hyprctl activeworkspace -j | jq -c "{id,windows}"' ;;
  *) sed -n 2,13p "$0"; exit 1 ;;
esac
