#!/bin/bash
# EN la tablet (root): fusiona el JSON $1 en config de w7 (solo w7, conserva config.estado), con copia previa unica y releyendo justo antes.
H=/home/omarchy/.config/omamobile/home.json
asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }
[ -f $H.bak-koi-t2 ] || asu cp -a $H $H.bak-koi-t2
printf '%s' "$1" > /tmp/koi-t2-n.json
asu sh -c "jq --slurpfile n /tmp/koi-t2-n.json '(.pages[].items[]|select(.id==\"w7\")|.config) |= ({estado: .estado} + \$n[0])' $H > $H.tmp-koi-t2 && mv $H.tmp-koi-t2 $H"
jq -c '[.pages[].items[]|select(.id=="w7")|{type, c: (.config|del(.estado)), estado: (.config.estado|type)}]' $H
echo "ficheros de root en el home: $(find /home/omarchy -xdev -user root | wc -l)"
