#!/usr/bin/env bash
# deploy.sh — sincronizacion selectiva de Nextcloud en la uke (24-oct-2026).
#
# Contexto: el cliente de Nextcloud (35.0.0daily) sincroniza TODO el servidor, pero
# el dueno solo quiere la carpeta 'Carpeta-sync' (257 ficheros / 868 MiB de los 328 / 923 MiB
# del servidor). El mecanismo oficial del cliente es la 'sincronizacion selectiva'
# (upstream nextcloud/desktop, src/common/syncjournaldb.h):
#
#   SelectiveSyncBlackList = 1 -> carpetas/ficheros NO seleccionados: el motor los
#                                trata como si no existieran (y borra los locales).
#                                Una entrada por elemento, con barra final (igual
#                                que createBlackList() de la GUI).
#   SelectiveSyncWhiteList = 2 -> permitidos (lo crea el setup por CLI con '/').
#
# Ojo: el modo VFS ('virtual files') y la sincronizacion selectiva son MUTUAMENTE
# EXCLUYENTES (src/gui/guiutility.cpp), asi que hay que desactivar VFS.
# Valores validos de virtualFilesMode (src/common/vfs.cpp): off/suffix/wincfapi/
# xattr/openvfs — 'none' NO existe.
#
# Orden importante (medido): el cliente debe estar PARADO al escribir la blacklist
# (si no, la base de datos esta bloqueada: 'database is locked'), y hay que
# escribirla DESPUES de que el cliente haya descubierto el servidor.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(git -C "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" rev-parse --show-toplevel)
S() { timeout 300 ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=8 "${UKE_HOST:-root@uke}" "$@"; }
OM='setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy XDG_RUNTIME_DIR=/run/user/1001'
N=/home/omarchy/Nextcloud
CFG=/home/omarchy/.config/Nextcloud/nextcloud.cfg
KEEP=Carpeta-sync

case "${1:-}" in
apply)
	# 1) desactiva VFS (imprescindible para la selectiva)
	S "$OM python3 - <<'PYEOF'
p = \"/home/omarchy/.config/Nextcloud/nextcloud.cfg\"
out = []
for l in open(p).read().split(\"\\n\"):
    if l.startswith(\"isVfsEnabled=\"):
        out.append(\"isVfsEnabled=false\")
    elif l.startswith(\"0\\\\FoldersWithPlaceholders\\\\0\\\\virtualFilesMode=\"):
        out.append(\"0\\\\FoldersWithPlaceholders\\\\0\\\\virtualFilesMode=off\")
    else:
        out.append(l)
open(p, \"w\").write(\"\\n\".join(out))
print(\"VFS desactivado\")
PYEOF"
	# 2) arranca el cliente para que descubra el servidor
	S "pkill -u omarchy -f /usr/bin/nextcloud; sleep 3; $OM systemctl --user restart nextcloud-desktop.service; sleep 30"
	# 3) para el cliente y escribe la blacklist (con la BD sin bloquear)
	S "pkill -u omarchy -f /usr/bin/nextcloud; sleep 4"
	S "$OM python3 - <<'PYEOF'
import glob, sqlite3
dbs = [d for d in glob.glob(\"$N/.sync_*.db\") if not d.endswith((\"-wal\", \"-shm\"))]
if not dbs:
    raise SystemExit(\"no hay journal; el cliente no ha descubierto nada todavia\")
db = sqlite3.connect(dbs[0])
c = db.cursor()
rows = c.execute(\"select path, type from metadata\").fetchall()
files = [p for p, t in rows if t == 1 and p]
dirs = [p for p, t in rows if t == 2 and p]
root_files = sorted({p for p in files if \"/\" not in p})
tops = sorted({p.split(\"/\")[0] for p in dirs if p})
KEEP = \"$KEEP\"
black = [d + \"/\" for d in tops if d != KEEP] + root_files
c.execute(\"delete from selectivesync where type=1\")
for p in black:
    c.execute(\"insert into selectivesync (path, type) values (?, ?)\", (p, 1))
db.commit()
print(\"blacklist:\", black)
print(\"whitelist:\", [r[0] for r in c.execute(\"select path from selectivesync where type=2\")])
db.close()
PYEOF"
	# 4) relanza: el motor aplica la blacklist y baja solo 'Carpeta-sync'
	S "$OM systemctl --user restart nextcloud-desktop.service"
	;;
reset)
	# Arranque limpio: borra el journal y la carpeta local para que el motor
	# redescubra, y luego aplica la blacklist (cliente parado).
	S "pkill -u omarchy -f /usr/bin/nextcloud; sleep 4"
	S "rm -f $N/.sync_*.db $N/.sync_*.db-wal $N/.sync_*.db-shm; rm -rf $N/Carpeta-sync $N/Documents $N/Notes $N/Photos $N/Plantillas $N/super-productivity; rm -f $N/*.nextcloud"
	S "$OM systemctl --user restart nextcloud-desktop.service; sleep 30"
	S "pkill -u omarchy -f /usr/bin/nextcloud; sleep 4"
	S "$OM python3 - <<'PYEOF'
import glob, sqlite3
dbs = [d for d in glob.glob(\"$N/.sync_*.db\") if not d.endswith((\"-wal\", \"-shm\"))]
db = sqlite3.connect(dbs[0])
c = db.cursor()
rows = c.execute(\"select path, type from metadata\").fetchall()
dirs = [p for p, t in rows if t == 2 and p]
tops = sorted({p.split(\"/\")[0] for p in dirs if p})
KEEP = \"$KEEP\"
black = [d + \"/\" for d in tops if d != KEEP]
c.execute(\"delete from selectivesync where type=1\")
for p in black:
    c.execute(\"insert into selectivesync (path, type) values (?, ?)\", (p, 1))
db.commit()
print(\"blacklist:\", black)
db.close()
PYEOF"
	S "$OM systemctl --user restart nextcloud-desktop.service"
	;;
status)
	S "ls -la $N/.sync_*.db 2>/dev/null | head -3"
	S "find $N -type f ! -name '*.nextcloud' ! -name '.*' 2>/dev/null | wc -l | sed 's/^/  ficheros reales: /'"
	S "find $N -name '*.nextcloud' -type f 2>/dev/null | wc -l | sed 's/^/  marcadores: /'"
	S "du -sh $N 2>/dev/null | sed 's/^/  ocupacion: /'"
	S "ls $N 2>/dev/null | sed 's/^/  /'"
	;;
revert)
	# Quita la blacklist y vuelve a sincronizar todo
	S "pkill -u omarchy -f /usr/bin/nextcloud; sleep 4"
	S "$OM python3 - <<'PYEOF'
import glob, sqlite3
dbs = [d for d in glob.glob(\"$N/.sync_*.db\") if not d.endswith((\"-wal\", \"-shm\"))]
db = sqlite3.connect(dbs[0])
db.execute(\"delete from selectivesync where type=1\")
db.commit()
print(\"blacklist vaciada\")
db.close()
PYEOF"
	S "$OM systemctl --user restart nextcloud-desktop.service"
	;;
*)
	echo "uso: $0 {apply|reset|status|revert}"; exit 2 ;;
esac
