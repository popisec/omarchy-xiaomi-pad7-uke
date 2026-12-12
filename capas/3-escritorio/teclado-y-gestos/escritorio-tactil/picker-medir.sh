#!/bin/bash
# Copiar a /tmp de la tablet junto con mt-inject.py (como /tmp/hum.py), u.sh y medir.sh; ejecutar como root con turno pantalla.
# El QML del selector necesita console.warn("UKEMED …") temporales (ver NOTAS 6-dic 00:55); reponer luego la serie.
# medir.sh GESTO...: para cada gesto abre el selector de fondos (selección = fondo actual, índice 0), hace el gesto,
# espera a que encaje, lee las líneas UKEMED nuevas del log de quickshell y cierra con Escape.
log() { /tmp/u.sh quickshell log -p /usr/share/omarchy/shell 2>/dev/null | grep UKEMED | sed 's/.*UKEMED/UKEMED/'; }
for g in "$@"; do
  /tmp/u.sh omarchy-shell shell summon omarchy.image-picker '{"source":"backgrounds"}' >/dev/null; sleep 1.6
  n=$(log | wc -l)
  python3 /tmp/hum.py "$g"; sleep 1.2
  echo "== $g"; log | tail -n +$((n+1))
  /tmp/u.sh wtype -k Escape; sleep 0.6
done
