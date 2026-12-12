#!/bin/bash
# desplegar.sh — flujo seguro en 4 pasos:
#   1. backup en la tablet + traer la capa a local (nunca al revés sin traer antes)
#   2. aplicar parches.py en local y revisar el diff
#   3. subir sólo los ficheros tocados
#   4. limpiar datos muertos (monitores inexistentes, versión de estado) y recargar
set -u
export SSHKEY=$HOME/proyectos/otro-proyecto/omarchy-uke/build/rootfs/uke-arch-root
PLUG=/home/omarchy/.config/omarchy/plugins/usuario.serpbar
LOCAL=/tmp/opencode/uke-work
mkdir -p "$LOCAL"

echo "== 1. backup + traer capa"
timeout 90 ssh -o ConnectTimeout=10 -i "$SSHKEY" root@uke "mkdir -p /home/omarchy/auditoria/backups/D && cd $PLUG && tar czf /home/omarchy/auditoria/backups/D/capa-D-\$(date +%Y%m%d-%H%M).tar.gz dist/quickshell/guide dist/quickshell/quickactions dist/quickshell/syspanel dist/quickshell/singletons/widgetcontrols/FloatingController.qml && cp /home/omarchy/.config/omarchy/serpbar/settings.json /home/omarchy/auditoria/backups/D/settings-D-\$(date +%Y%m%d-%H%M).json && tar cf - dist/quickshell/guide dist/quickshell/quickactions dist/quickshell/syspanel dist/quickshell/singletons/widgetcontrols/FloatingController.qml" \
  | tar xf - -C "$LOCAL" || { echo "FALLO traer"; exit 1; }
echo "traído a $LOCAL"

echo "== 2. parches en local"
cp -r "$LOCAL/dist" "$LOCAL/dist.antes" 2>/dev/null
python3 "$LOCAL/parches.py" "$LOCAL/dist/quickshell"
diff -ru "$LOCAL/dist.antes/quickshell/guide" "$LOCAL/dist/quickshell/guide" | head -60

echo "== 3. subir ficheros tocados"
(cd "$LOCAL/dist/quickshell" && tar cf - guide/AboutTab.qml guide/general/GeneralTab.qml guide/GuidePopup.qml) \
  | timeout 60 ssh -o ConnectTimeout=10 -i "$SSHKEY" root@uke "tar xf - -C $PLUG/dist/quickshell && chown -R omarchy:omarchy $PLUG/dist/quickshell/guide && echo SUBIDO"

echo "== 4. datos + recarga"
timeout 60 ssh -o ConnectTimeout=10 -i "$SSHKEY" root@uke "python3 - <<'PY'
import json
p='/home/omarchy/.config/omarchy/serpbar/settings.json'
d=json.load(open(p))
bar=d.setdefault('bar',{})
m=bar.get('monitors',{})
if 'ANMITE' in m:
    del m['ANMITE']; print('bar.monitors.ANMITE eliminado (no existe en la tablet)')
disp=d.setdefault('display',{}).setdefault('monitors',{})
if 'eDP-1' in disp:
    del disp['eDP-1']; print('display.monitors.eDP-1 eliminado (no existe en la tablet)')
disp.setdefault('DSI-1',{}).setdefault('enabled', False)
json.dump(d, open(p,'w'), indent=2, ensure_ascii=False)
print('settings.json actualizado')
PY
V=\$(cat $PLUG/dist/version.txt)
printf 'SERPANTINUM_VERSION=\"%s\"\n' \"\$V\" > /home/omarchy/.local/state/omarchy/serpbar/version
chown omarchy:omarchy /home/omarchy/.local/state/omarchy/serpbar/version /home/omarchy/.config/omarchy/serpbar/settings.json
echo \"version de estado -> \$V\""
timeout 60 ssh -o ConnectTimeout=10 -i "$SSHKEY" root@uke 'flock -w 60 /home/omarchy/auditoria/.reload.lock bash -c "export OMARCHY_PATH=/usr/share/omarchy XDG_RUNTIME_DIR=/run/user/1001; omarchy-shell serp.main forceReload; sleep 3; echo RECARGADO"'
