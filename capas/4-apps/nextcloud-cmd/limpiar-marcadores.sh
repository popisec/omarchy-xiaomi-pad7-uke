#!/usr/bin/env bash
# limpiar-marcadores.sh — borra del servidor los marcadores «*.nextcloud» de 1 byte que notas-sync subió a Carpeta-sync
# (eran los ficheros virtuales del cliente gráfico en modo sufijo, 22–24 oct). Orden del dueño, 26-oct-2026.
# Solo borra un marcador si (a) mide <= 1 KB en el servidor y (b) el fichero real (sin el sufijo) existe al lado.
# El borrado va a la papelera de Nextcloud. La lista sale de los marcadores que tenía ~/Notas (o su copia apartada).
#   uso: limpiar-marcadores.sh {simular|borrar}
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
R=$(git -C "$HERE" rev-parse --show-toplevel)
MODO=${1:-simular}
timeout 900 ssh -i "$R/build/rootfs/uke-arch-root" -o BatchMode=yes "${UKE_HOST:-root@uke}" \
	"setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy python3 - $MODO" <<'PYEOF'
import os, sys, subprocess, urllib.parse
modo = sys.argv[1]
base = "https://tailnet-ejemplo.ts.net:9454/remote.php/dav/files/usuario/Carpeta-sync/"
src = next(d for d in ("/home/omarchy/.local/share/notas-antes-unificar-20261026", "/home/omarchy/Notas") if os.path.isdir(d) and not os.path.islink(d))
def curl(*a):
    r = subprocess.run(["curl", "-s", "--netrc", "-o", "/dev/null", "-w", "%{http_code} %{size_download}", *a], capture_output=True, text=True)
    c, n = r.stdout.split(); return int(c), int(n)
borr = salt = 0
for d, _, fs in os.walk(src):
    for f in sorted(fs):
        if not f.endswith(".nextcloud"): continue
        rel = os.path.relpath(os.path.join(d, f), src)
        u = base + urllib.parse.quote(rel); real = base + urllib.parse.quote(rel[:-len(".nextcloud")])
        c, n = curl(u)
        if c == 404: print("ya no está:", rel); continue
        cr, _ = curl("-I", real)
        if c != 200 or n > 1024 or cr != 200:
            print(f"SALTO {rel} (marcador {c}/{n} B, real {cr})"); salt += 1; continue
        if modo == "borrar":
            cd, _ = curl("-X", "DELETE", u); print(cd, rel); borr += cd == 204
        else:
            print("borraría", rel); borr += 1
print(f"{modo}: {borr} marcadores, {salt} saltados")
PYEOF
