#!/bin/bash
# paso: respuestas del dueño (23-oct): botón de clic sin emoji, borde 1 dedo = Atrás, borrar hyprmoncfg/omafind; e2e de gestos
cd "$(dirname "$0")"
S() { ssh -i "$(git rev-parse --show-toplevel)/build/rootfs/uke-arch-root" -o BatchMode=yes root@uke "$@"; }
S "rm -rf /home/omarchy/.local/share/uke-escritorio/plugins/crmne.hyprmoncfg /home/omarchy/.cache/omafind; echo restos: \$(ls /home/omarchy/.local/share/uke-escritorio/plugins/ 2>/dev/null | wc -l)"
PL=/home/omarchy/.config/omarchy/plugins/omarkyy.tablet
S "cat > $PL/Keyboard.qml && chown omarchy:omarchy $PL/Keyboard.qml" < ../touch-mode/fork/Keyboard.qml
bash deploy.sh gestos 2>&1 | tail -1
echo 'omarchy restart shell >/dev/null 2>&1; sleep 9; omarchy-shell omarkyy.tablet status | cut -c1-60; grep -n "^edge_" ~/.config/uke-gestures.conf' | /tmp/claude-1000/-home-usuario-proyectos-omarchy-uke/c1dd1fee-38cd-4e30-859c-32f97186a01f/scratchpad/tu
timeout 400 bash gestos-e2e.sh 2>&1 | grep -E "PASS|FAIL|RESULT"
