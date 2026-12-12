#!/bin/bash
# tablet.sh — pruebas de T2 en la tablet (PC; necesita el turno `pantalla`). Todo con la clave de uke-arch-root; nada de root en /home/omarchy.
#   tablet.sh ajustes '{"garza":true}'   fusiona esas claves en config de w7 (jq, copia previa, relee; conserva config.estado); '{}' = quita las forzadas
#   tablet.sh pagina2                     va a la pagina 2 del inicio (swipe) si no hay ninguna app delante
#   tablet.sh grim SALIDA.png             captura de la pantalla ENTERA (grim) y la copia al PC
#   tablet.sh grabar DIR SEG FPS [png]    F7: `grim -g` en bucle (f2/grabar-grim.py, ext-image-copy-capture: sin sesiones colgadas) de la casilla
#                                         (GEO, por defecto 541,256 1050x370) y trae los fotogramas a DIR; el GIF se monta en el PC con f2/gif.sh.
#                                         Nunca wf-recorder ni /root/grabar.py (dejaban una sesion de captura por fotograma). Los toques, aparte.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"; REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
K="$REPO/build/rootfs/uke-arch-root"
SSH() { ssh -i "$K" -o BatchMode=yes -o ConnectTimeout=10 root@uke "$@"; }
PRE='asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$(ls -t /run/user/1001/hypr|head -1) "$@"; }; H=/home/omarchy/.config/omamobile/home.json'
case "$1" in
  ajustes) SSH "bash -s -- $(printf %q "${2:-{\}}")" < "$AQUI/ajustes-remoto.sh" ;;
  ws3)    # espacio de trabajo vacio (sin cerrar la app del dueno, que se queda en el 1)
    SSH "$PRE"'; asu hyprctl dispatch "hl.dsp.focus({ workspace = 3 })"; asu hyprctl activeworkspace -j | jq -c "{id,windows}"' ;;
  pagina2)
    SSH 'cd /root && python3 -B mt-inject.py --path-file /tmp/mtp --wait 1 "path:2700,1200;500,1200" 2>&1 | tail -1' ;;
  grim)
    SSH "$PRE"'; asu grim /tmp/koi-t2.png' && scp -q -i "$K" -o BatchMode=yes root@uke:/tmp/koi-t2.png "$2" ;;
  grabar) exec "$AQUI/../f2/tablet-f2.sh" grabar "$2" "$3" "$4" ${5:-} ;;
esac
