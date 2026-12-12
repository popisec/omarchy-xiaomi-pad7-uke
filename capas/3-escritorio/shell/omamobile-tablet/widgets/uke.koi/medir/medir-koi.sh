#!/bin/bash
# medir-koi.sh — mide en la tablet (SOLO LECTURA, por ssh) el coste del widget uke.koi en una ventana de N segundos.
#   medir-koi.sh [--segundos 60] [--etiqueta "6fps-vista"] [--host root@uke] [--sin-guardar]
# Escribe un resumen en pantalla y acumula una linea en medir/resultados.csv (cabecera automatica).
# Para que valga: deja la tablet quieta, en la pagina del koi (2), pantalla encendida y, para W de bateria, SIN cargador.
# Ojo: con pocos fps los % de CPU son ruidosos (+-1-3 puntos si hay otras sesiones activas): usa >= 60 s y repite.
set -u
AQUI="$(cd "$(dirname "$0")" && pwd)"
REPO="$(git -C "$AQUI" rev-parse --show-toplevel)"
SEG=60; ETQ=""; HOST="root@uke"; GUARDAR=1
while [ $# -gt 0 ]; do
  case "$1" in
    -s|--segundos) SEG="$2"; shift 2;;
    -e|--etiqueta) ETQ="$2"; shift 2;;
    --host) HOST="$2"; shift 2;;
    --sin-guardar) GUARDAR=0; shift;;
    -h|--help) sed -n 2,6p "$0"; exit 0;;
    *) echo "argumento desconocido: $1" >&2; exit 1;;
  esac
done
case "$SEG" in ''|*[!0-9]*) echo "--segundos debe ser entero" >&2; exit 1;; esac
OUT="$(ssh -i "$REPO/build/rootfs/uke-arch-root" -o BatchMode=yes -o ConnectTimeout=10 "$HOST" python3 - "$SEG" < "$AQUI/medir-remoto.py")" || { echo "$OUT"; echo "fallo la medida" >&2; exit 2; }
echo "$OUT" | grep -v '^CSV,\|^COLS,'
CSV="$(echo "$OUT" | sed -n 's/^CSV,//p')"; COLS="$(echo "$OUT" | sed -n 's/^COLS,//p')"
[ "$GUARDAR" = 1 ] && {
  R="$AQUI/resultados.csv"
  [ -s "$R" ] || echo "etiqueta,$COLS" > "$R"
  echo "${ETQ//,/;},$CSV" >> "$R"
  echo "-> añadido a $R (etiqueta: ${ETQ:-sin etiqueta})"
}
