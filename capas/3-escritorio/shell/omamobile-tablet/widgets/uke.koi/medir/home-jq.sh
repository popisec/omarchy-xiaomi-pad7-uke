#!/bin/bash
# home-jq.sh 'FILTRO jq' — EN la tablet (root). Aplica un filtro jq a home.json como usuario-uke, con copia previa unica
# (home.json.bak-koi-opt2) y releyendo el fichero justo antes. Ej.: '(.pages[].items[]|select(.id=="w7")|.config.sub)=false'
H=/home/omarchy/.config/omamobile/home.json
asu(){ setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy "$@"; }
[ -f $H.bak-koi-opt2 ] || asu cp -a $H $H.bak-koi-opt2
asu sh -c "jq '$1' $H > $H.tmp-koi && mv $H.tmp-koi $H" && jq -c '[.pages[] | [.items[] | {id, type, c: (.config // {} | del(.estado))}]]' $H
