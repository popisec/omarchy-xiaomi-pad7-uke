#!/usr/bin/env bash
# publicar.sh — genera una instantanea publica desde el cuaderno privado.
#
# POR QUE. El cuaderno privado es la verdad y sigue vivo; su HISTORIAL lleva
# secretos y material del fabricante, asi que nunca se publica: solo
# instantaneas de su HEAD, filtradas por lista blanca y anonimizadas.
#
# QUE HACE (sobre una rama local de ESTE repo; nunca hace push):
#   1. COPIA por lista blanca (tools/seleccionar.py): solo texto UTF-8 <= 1 MB,
#      sin binarios, volcados de Android, out/, capturas ni decompilados.
#   2. CONSERVA lo propio del repo publico (README, LICENSE, tools/, .github/...).
#   3. ORDENA la raiz: el material de trabajo va a docs/proyecto/ y docs/notas/.
#   4. ANONIMIZA con tools/redact.py (+ reglas privadas fuera del repo).
#   5. Convierte los duplicados en symlinks y pasa los checks de la CI.
#
# Lo que queda A MANO (y por eso no hay --go): revisar el diff, convertir los
# duplicados en symlinks (dupcheck lo avisa), actualizar README/ESTADO/CHANGELOG,
# pasar gitleaks, revisar con agentes y subir con el OK del dueno.
#
# USO:  bash tools/publicar.sh --privado ~/proyectos/tablet/omarchy-uke [--rama NOMBRE]
set -Eeuo pipefail

R="$(git rev-parse --show-toplevel)"
PRIVADO=""
RAMA="instantanea-$(date +%Y%m%d)"
while [ $# -gt 0 ]; do
	case "$1" in
	--privado) PRIVADO="$2"; shift 2 ;;
	--rama) RAMA="$2"; shift 2 ;;
	*) echo "uso: $0 --privado RUTA [--rama NOMBRE]" >&2; exit 2 ;;
	esac
done
[ -d "$PRIVADO/.git" ] || { echo "falta --privado (repo git)" >&2; exit 2; }
[ -z "$(git -C "$R" status --porcelain)" ] || { echo "el repo publico tiene cambios sin commit" >&2; exit 2; }

say() { printf '\n[publicar] %s\n' "$*"; }
TMP="$(mktemp -d)"
PROPIOS=(README.md LICENSE THIRD-PARTY.md SECURITY.md CONTRIBUTING.md CHANGELOG.md HARDWARE.md BUILD.md
	ESTADO.md .github .gitleaks.toml .gitattributes Makefile tools docs/img build/gates/senemos
	docs/ARQUITECTURA-ARRANQUE.md docs/ARQUITECTURA-ARRANQUE.es.md
	# documentacion traducida al ingles (se mantiene a mano: comparar con el cuaderno al publicar)
	capas/README.md capas/README.es.md herramientas/README.md herramientas/README.es.md
	deploy/README.md deploy/README.es.md build/gates/senemos/README.es.md)

say "1/5 lista blanca desde $PRIVADO ($(git -C "$PRIVADO" rev-parse --short HEAD))"
mkdir -p "$TMP/stage" "$TMP/propios"
python3 -I "$R/tools/seleccionar.py" "$PRIVADO" "$TMP/stage"

say "2/5 rama $RAMA con lo propio del repo publico"
cd "$R"
for f in "${PROPIOS[@]}"; do [ -e "$f" ] && cp -a --parents "$f" "$TMP/propios/"; done
# las versiones de cada capa (README.md en ingles + README.es.md) y los .es.md de la raiz
for f in capas/*/README.md capas/*/README.es.md *.es.md; do [ -e "$f" ] && cp -a --parents "$f" "$TMP/propios/"; done
git switch -c "$RAMA"
git rm -r -q .
find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf -- {} +
cp -a "$TMP/stage/." "$R/"
mkdir -p docs/proyecto
[ -f README.md ] && mv README.md docs/proyecto/README-PROYECTO.md   # el README interno del cuaderno
cp -a "$TMP/propios/." "$R/"

say "3/5 raiz ordenada"
mkdir -p docs/proyecto docs/notas
for f in AGENTS.md ESTADO-VIVO.md REGLAS.md OBJETIVOS.md; do [ -f "$f" ] && mv "$f" docs/proyecto/; done
[ -f NOTAS-OMARCHY.md ] && mv NOTAS-OMARCHY.md docs/notas/

say "4/5 anonimizando y quitando lo personal"
python3 -I tools/redact.py --raiz "$R"     # datos sueltos (aborta si faltan las reglas privadas)
python3 -I tools/omitir.py --raiz "$R"     # temas enteros: cuentas, estudios, terceros (reglas privadas)
python3 -I tools/check-manifests.py --regenerar >/dev/null   # el sha de lo anonimizado cambia

say "5/5 comprobaciones"
git add -A
rc=0
for c in check-privacidad check-manifests dupcheck check-links; do
	echo "--- $c"; python3 -I "tools/$c.py" || rc=1
done
echo
echo "Revisa 'git diff --cached --stat' y los fallos de arriba. Nada se ha subido."
exit $rc
