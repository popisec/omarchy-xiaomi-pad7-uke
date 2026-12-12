# source en la tablet (root): helpers para la sesión tirones2
export XDG_RUNTIME_DIR=/run/user/1001
# La instancia VIVA: tras un relogin quedan directorios de Hyprland viejos en /run/user/1001/hypr; se elige el más reciente
# que tenga socket (con `head -1` sobre el orden alfabético salía una instancia muerta).
export HYPRLAND_INSTANCE_SIGNATURE=$(basename "$(ls -dt /run/user/1001/hypr/*/ | while read -r d; do [ -S "$d/.socket.sock" ] && { echo "$d"; break; }; done)")
U(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001 WAYLAND_DISPLAY=wayland-1 HYPRLAND_INSTANCE_SIGNATURE=$HYPRLAND_INSTANCE_SIGNATURE "$@"; }
H(){ U hyprctl "$@"; }
HP=$(pgrep -x Hyprland); QP=$(pgrep -x quickshell | tail -1)
