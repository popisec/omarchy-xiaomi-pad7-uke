#!/usr/bin/env bash
# unificar-notas.sh — ~/Notas pasa a ser un enlace a ~/Nextcloud/Carpeta-sync y se retira notas-sync (26-oct-2026, orden del dueño).
# Antes: notas-sync copiaba ~/Notas <-> Carpeta-sync del servidor (1,6 GB duplicados con ~/Nextcloud/Carpeta-sync, que ya sincroniza
# nextcloudcmd). Notas-abrir, Xournal++ y el resto siguen usando ~/Notas: el enlace lo hace transparente.
#   apply  : para notas-sync, comprueba que no se pierde nada, aparta ~/Notas y crea el enlace; oculta «Sincronizar notas»
#            y da a «Nuevo apunte» el icono de Xournal++ (document-new no existe en color en la tablet).
#   revert : quita el enlace, devuelve la copia apartada y reactiva notas-sync.
# Pedir turno de sistema antes.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(git -C "$HERE" rev-parse --show-toplevel)
H=${UKE_HOST:-root@uke}
S() { timeout 600 ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=8 "$H" "$@"; }
OM='setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001'
HM=/home/omarchy
APARTE=$HM/.local/share/notas-antes-unificar-20261026
APPS=$HM/.local/share/applications

case "${1:-}" in
apply)
	S "[ -L $HM/Notas ] && { echo 'ya unificado'; exit 3; }; true" || exit 0
	S "$OM systemctl --user disable --now notas-sync.timer; while pgrep -u omarchy -f /usr/bin/notas-sync >/dev/null; do sleep 2; done; echo notas-sync parado"
	# lo que solo esté en ~/Notas (sin marcadores *.nextcloud ni el estado de notas-sync) se copia a Carpeta-sync sin pisar nada
	S "cd $HM && $OM python3 - <<'PYEOF'
import os, shutil, filecmp
src, dst = 'Notas', 'Nextcloud/Carpeta-sync'
copiados, distintos = [], []
for d, _, fs in os.walk(src):
    for f in fs:
        if f.endswith('.nextcloud') or f.startswith('.notas-sync'):
            continue
        a = os.path.join(d, f); b = os.path.join(dst, os.path.relpath(a, src))
        if not os.path.exists(b):
            os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b); copiados.append(b)
        elif not filecmp.cmp(a, b, shallow=False):
            distintos.append(b)
print('copiados a Carpeta-sync:', len(copiados)); [print('  +', c) for c in copiados]
print('distintos (se queda la de Carpeta-sync; la de ~/Notas, en la copia apartada):', len(distintos)); [print('  !', c) for c in distintos]
PYEOF"
	S "$OM mkdir -p $HM/.local/share && $OM mv $HM/Notas $APARTE && $OM ln -s Nextcloud/Carpeta-sync $HM/Notas && ls -la $HM/Notas"
	S "$OM mkdir -p $APPS; $OM sh -c 'sed \"s/^Icon=.*/Icon=com.github.xournalpp.xournalpp/\" /usr/share/applications/notas-nuevo.desktop > $APPS/notas-nuevo.desktop; sed \"/^\\[Desktop Entry\\]/a NoDisplay=true\" /usr/share/applications/notas-sync-ahora.desktop > $APPS/notas-sync-ahora.desktop'; grep -H -E '^(Icon|NoDisplay)=' $APPS/notas-nuevo.desktop $APPS/notas-sync-ahora.desktop"
	S "find $HM -maxdepth 1 -user root | wc -l | sed 's/^/ficheros de root en la raíz del home: /'"
	;;
revert)
	S "[ -L $HM/Notas ] && [ -d $APARTE ] && $OM rm $HM/Notas && $OM mv $APARTE $HM/Notas; rm -f $APPS/notas-nuevo.desktop $APPS/notas-sync-ahora.desktop; $OM systemctl --user enable --now notas-sync.timer; ls -ld $HM/Notas"
	;;
*) echo "uso: $0 {apply|revert}"; exit 2 ;;
esac
