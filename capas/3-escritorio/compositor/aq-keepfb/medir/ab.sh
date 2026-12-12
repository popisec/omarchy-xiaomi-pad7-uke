#!/bin/bash
# Copiar a /root/tirones2/ en la tablet junto a env.sh y deslizar-cpu.sh (capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/medir/); turno pantalla.
# ab.sh ETIQUETA — en la tablet (root), empezando en la página 1: perf -a -g durante 2 pares de gestos + CPU de Hyprland/quickshell con deslizar-cpu (3 pares)
cd /root/tirones2; . ./env.sh; E=$1
python3 -B /tmp/hum.py drag:2600,1200,-2000,0.6,1.0 >/dev/null 2>&1; sleep 1   # a la página 2
bash ./deslizar-cpu.sh $E 3
perf record -a -g -F 999 -o $E.data -- sh -c "for i in 1 2; do python3 -B /tmp/hum.py drag:600,1200,2000,0.6,1.0; sleep 0.5; python3 -B /tmp/hum.py drag:2600,1200,-2000,0.6,1.0; sleep 0.5; done" >/dev/null 2>&1
python3 -B /tmp/hum.py drag:600,1200,2000,0.6,1.0 >/dev/null 2>&1   # vuelta a la página 1
perf report -i $E.data --no-children --sort comm,sym --stdio -g none 2>/dev/null | grep -E "mutex_spin_on_owner|arm_smmu_tlb_inv_range_s1|__arm_lpae_map|cpuidle_enter" | head -8 | sed "s/^/$E /"
perf report -i $E.data --no-children --sort sym --stdio -g none 2>/dev/null | grep -E "arm_smmu_tlb_inv_range_s1|mutex_spin_on_owner" | sed "s/^/$E total /"
