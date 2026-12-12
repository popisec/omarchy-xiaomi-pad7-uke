# capas/2-sistema/base/rendimiento — modo juego y sonda de rendimiento (10-nov-2026)

Dos piezas, ninguna instala nada por sí sola (el `deploy.sh` no existe a propósito: son ficheros
sueldos que se copian a mano y se revierten borrándolos).

| Fichero | Destino en la tablet | Qué hace |
|---|---|---|
| `uke-juego` | `/usr/local/bin/uke-juego` (755) | `on` / `off` / `estado`: modo juego en caliente (suelo de GPU, `polling_interval`, suelo de UFS, `direct_scanout`, `nice` de Steam y quickshell). Guarda el estado previo en `/run/uke-juego.estado`. |
| `uke-juego-sonda` | `/usr/local/bin/uke-juego-sonda` (755) + `uke-juego-sonda.service` | Detecta un juego de Proton (`uid 1001` + `steamapps/compatdata/<appid>`) y graba una muestra cada 5 s en `/var/log/uke-perf/juego-*.csv`. Solo lectura. |
| `uke-juego-sonda.service` | `/etc/systemd/system/` | Unidad de la sonda (`ProtectSystem=strict`, `MemoryMax=64M`, `Nice=10`). |
| `LEEME-BACKUP.md` | `/home/omarchy/backups/uke-perf-20261110/LEEME.md` | Copia y reversión exacta de lo tocado el 10-nov. |

## Instalar

```bash
S="ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke"
cat capas/2-sistema/base/rendimiento/uke-juego | $S 'cat > /usr/local/bin/uke-juego; chmod 755 /usr/local/bin/uke-juego'
cat capas/2-sistema/base/rendimiento/uke-juego-sonda | $S 'cat > /usr/local/bin/uke-juego-sonda; chmod 755 /usr/local/bin/uke-juego-sonda'
cat capas/2-sistema/base/rendimiento/uke-juego-sonda.service | $S 'cat > /etc/systemd/system/uke-juego-sonda.service; systemctl daemon-reload; systemctl enable --now uke-juego-sonda'
```

> Ojo con el `cat | ssh`: si se pone `ssh … 'cat > f' < /dev/null` el fichero queda **vacío** y
> systemd falla con `Exec format error`. Pasó en esta sesión; el `|` es lo que funciona.

## Uso

```bash
uke-juego on          # antes de jugar
uke-juego estado
uke-juego off         # al salir
```

```bash
# leer la última sesión grabada (columnas: 2 hora, 10 PSI mem 300s, 16 shmem, 18 swap,
# 26 PSS del juego, 28 CPU del juego, 29 CPU de steamwebhelper, 44 shmem_gap, 46 top_shmem)
awk -F, 'NR==1 || NR%6==0 {printf "%s psi300=%s shmem=%sMB swap=%sMB juego_pss=%sMB juego_cpu=%s%% gpu=%sMHz gap=%s\n",
  $2,$10,$16/1024,$18/1024,$26/1024,$28,$24,$44}' /var/log/uke-perf/juego-*.csv
```

**`shmem_gap` es la columna que importa** para el cuelgue del 11-nov: es el `shmem` que no es tmpfs
ni dma-buf, o sea **memoria del driver GPU** (`drm/msm` respalda sus GEM con page cache). Si
`shmem_gap` sube y `top_shmem` viene vacío, el que se está comiendo la RAM es el driver y el kernel
lo está mandando a zram: eso es el bucle que deja la tablet inservible.

## Modo presión (11-nov-2026)

La sonda pasa a **1 muestra por segundo** cuando `PSI memoria avg10 > 15 %` o el swap supera 2,5 GiB,
y entonces lee además `dma_buf_mb` y `top_shmem`. Es la ventana en la que la tablet se cuelga; con
5 s se perdía la rampa. También reabre el CSV si alguien lo borra mientras está abierto.

## Medido (10-nov-2026)

- Sonda en reposo: **0,42 % de un núcleo**, 7,5 MB de pico de memoria.
- `direct_scanout` 0 → 2: el motivo de bloqueo del monitor pasa de `user settings` a `windowed mode`
  (queda armado para la ventana a pantalla completa).
- `devfreq` de la GPU: **no hay gobernador `performance`** (`EINVAL`), `target_freq` es de solo
  lectura y `userspace` dejaría el reloj clavado en 255 MHz. Por eso se usa `min_freq`.
- Hyprland 0.56: `hyprctl keyword` está desactivado con el parser Lua; los cambios van por
  `hyprctl eval 'hl.config({...})'`.
