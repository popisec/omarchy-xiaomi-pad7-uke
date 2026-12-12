# zram de la uke

Configuración real (leída 1-nov-2026): **no** hay zram-generator (paquete no instalado). La monta `uke-zram.service` (oneshot) →
`/usr/local/sbin/uke-zram-up`: zstd, 4096 MiB (`ZRAM_MB`), prioridad 100, `mem_limit` = 3/4 del tamaño (3 GiB), sysctl `vm.swappiness=100 vm.page-cluster=0`
(`99-uke-zram.conf`). `deploy.sh` = instalación original (22-oct).

## 8 GiB (PREPARADO, NO APLICADO) — `deploy-tamano.sh comprobar | apply | ahora | revert | estado`
- **Por qué**: ANALISIS-VIVO-20261101.md §3 y OOM 28-oct 00:13 con el zram de 4 GiB lleno (104 kB libres).
- **Cómo**: drop-in `root/etc/systemd/system/uke-zram.service.d/50-tamano.conf` con `ZRAM_MB=8192` y `ZRAM_LIMIT_MB=3584`, y `uke-zram-up` ahora entiende
  `ZRAM_LIMIT_MB` (sin él se comporta igual que antes: 3/4 del tamaño; compatible con `deploy.sh`). El límite explícito evita que 8 GiB implicasen 6 GiB de RAM física.
- **Trade-off**: (+) más margen antes del «zram lleno», y con zstd ~2,5-3:1 3,5 GiB de RAM alojan ~9-10 GiB, así que el techo práctico pasa a ser el disco de 8 GiB.
  (−) el swap ocupa RAM real hasta 3,5 GiB: el escritorio (2,5-4,5 GB) + zram lleno se acercan a los 7,4 GiB, y un swap más grande **retrasa** el OOM: más tiempo de
  tablet «atascada» (caso del 29-oct 14:47) antes de que alguien muera. Por eso solo tiene sentido con earlyoom `-m 12` y las compilaciones acotadas (capas/2-sistema/base/limites,
  capas/2-sistema/base/optimizacion/earlyoom). Coste de la tabla de zram (unos MB por disksize): no medido. Alternativa más prudente: `ZRAM_MB=6144 ZRAM_LIMIT_MB=3072` (edita el drop-in).
- **Aplicar**: `apply` (turno `sistema`) → efecto en el próximo arranque. `ahora` lo hace en caliente (`systemctl restart uke-zram.service` = swapoff + reset + disksize) y se niega si el swap
  usado ≥ 300 MiB o MemAvailable ≤ 2500 MiB. Verificar: `zramctl` (DISKSIZE 8G), `cat /sys/block/zram0/mem_limit` (3758096384), `swapon --show`.
- **Revertir**: `revert` borra el drop-in (4 GiB al reiniciar; `ahora` lo reaplica en caliente). El script viejo queda guardado como `uke-zram-up.bak-<fecha>`.
- **Hallazgo aparte (no tocado)**: `journalctl -b -g "ordering cycle"` muestra ciclos de ordenación con `uke-zram.service` (After=sysinit vía DefaultDependencies, Before=swap.target); systemd borra
  trabajos de arranque para romperlos. Posible arreglo: `DefaultDependencies=no` en la unidad. Sin probar.
