#!/bin/bash
# Limpieza de espacio en uke (26-oct, ram-optim, el dueño: «Liberar ~2,9 GB»). Primero ARCHIVA al PC (~/backups/uke-limpieza-20261026),
# comprueba que la copia tiene el mismo numero de bytes y ficheros, y solo entonces borra en la tablet. Con turno de sistema.
set -u
R=/home/usuario/proyectos/otro-proyecto/omarchy-uke; K=$R/build/rootfs/uke-arch-root; H=${UKE_HOST:-root@uke}; T=$R/herramientas/turno/uke-turno
DST=$HOME/backups/uke-limpieza-20261026; mkdir -p "$DST"
RUTAS="/root/qs-new /root/dictado-build /root/syu-qt612-20261022 /root/pkgs-apps /root/pacdb-tmp /root/wifi-qr-pkgs /root/pkgs-modetest
/home/omarchy/.cache/uke-steam-pkg /var/lib/systemd/coredump /home/omarchy/.local/share/claude/versions/2.1.308"
UKE_HOST=$H timeout 600 $T pedir --recurso sistema ram-optim "limpieza de espacio (archivar al PC y borrar ~2,6 GB)" 540 | tail -1 || exit 2
S() { ssh -i $K -o BatchMode=yes -o ConnectTimeout=10 $H "$@"; }
# 1) recuento en la tablet (bytes y ficheros de cada ruta)
echo "$RUTAS" | tr ' ' '\n' | grep . > "$DST/rutas.txt"
S 'while read p; do [ -e "$p" ] && echo "$(du -sb "$p" | cut -f1) $(find "$p" -type f | wc -l) $p"; done' < "$DST/rutas.txt" > "$DST/origen.txt"
cat "$DST/origen.txt"
# 2) copia (tar con rutas absolutas -> rutas relativas bajo DST/raiz)
mkdir -p "$DST/raiz"
S 'tar -C / -cf - --files-from=- 2>/dev/null' < <(sed 's|^/||' "$DST/rutas.txt") | tar -C "$DST/raiz" -xf -
# 3) verificacion (ssh -n: sin -n el ssh se traga el resto de la lista del bucle y solo se verifica la 1.a ruta; paso el 26-oct): mismos ficheros por ruta (el tamaño en bytes puede variar por metadatos de directorio: se comparan ficheros y bytes de ficheros)
ok=1
while read b n p; do
  l="$DST/raiz$p"; nl=$(find "$l" -type f 2>/dev/null | wc -l); bl=$(find "$l" -type f -printf '%s\n' 2>/dev/null | awk '{s+=$1}END{print s+0}')
  br=$(ssh -n -i $K -o BatchMode=yes -o ConnectTimeout=10 $H "find '$p' -type f -printf '%s\n' | awk '{s+=\$1}END{print s+0}'")
  if [ "$nl" = "$n" ] && [ "$bl" = "$br" ]; then echo "OK   $p ($n ficheros, $bl B)"; else echo "MAL  $p local=$nl/$bl tablet=$n/$br"; ok=0; fi
done < "$DST/origen.txt"
# 4) borrar solo si TODO verifica
if [ $ok = 1 ]; then
  S 'df -h / | tail -1; while read p; do rm -rf --one-file-system "$p" && echo "borrado $p"; done; mkdir -p /var/lib/systemd/coredump; df -h / | tail -1' < "$DST/rutas.txt"
else
  echo "NO SE BORRA NADA: la copia no verifica"
fi
UKE_HOST=$H timeout 30 $T soltar --recurso sistema ram-optim | tail -1
du -sh "$DST"
