#!/usr/bin/env bash
# test-condicion.sh — prueba en el PC de `uke-nextcloud-sync --condicion` (ExecCondition) con tailscale y curl falsos. 1-nov-2026.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$T/bin" "$T/home"
ok=0; mal=0; ck() { n=$1; shift; if "$@"; then echo "  OK   $n"; ok=$((ok+1)); else echo "  FALLA $n"; mal=$((mal+1)); fi; }
printf '#!/bin/sh\n[ -e "$T/ts-off" ] && exit 1; exit 0\n' > "$T/bin/tailscale"
printf '#!/bin/sh\n[ -e "$T/red-off" ] && exit 7; echo "$*" > "$T/curl-args"; exit 0\n' > "$T/bin/curl"
chmod +x "$T/bin/"*; export T
run() { env PATH="$T/bin:$PATH" HOME="$T/home" XDG_STATE_HOME="$T/st" sh "$HERE/uke-nextcloud-sync" --condicion; }
sh -n "$HERE/uke-nextcloud-sync"; ck "sintaxis" test $? = 0
run >/dev/null; ck "Tailscale activo y servidor responde: 0 (se sincroniza)" test $? = 0
touch "$T/ts-off"; out=$(run); rc=$?; ck "Tailscale parado: 1 (se omite)" test $rc = 1; ck "  dice por que" grep -q Tailscale <<<"$out"
rm "$T/ts-off"; touch "$T/red-off"; out=$(run); rc=$?; ck "servidor sin respuesta: 1 (se omite)" test $rc = 1; ck "  dice por que" grep -q "sin ruta" <<<"$out"
rm "$T/red-off"; NC_HTTPPROXY=http://127.0.0.1:1055 run >/dev/null; ck "con NC_HTTPPROXY usa --proxy" grep -q -- "--proxy http://127.0.0.1:1055" "$T/curl-args"
ck "la unidad declara ExecCondition con --condicion" grep -q '^ExecCondition=/usr/local/bin/uke-nextcloud-sync --condicion' "$HERE/uke-nextcloud-sync.service"
echo "$ok OK, $mal fallos"; [ "$mal" = 0 ]
