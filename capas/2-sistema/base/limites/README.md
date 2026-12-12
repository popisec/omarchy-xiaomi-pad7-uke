# limites: tope de memoria y CPU para las sesiones de root (28-oct-2026)

`root/etc/systemd/system/user-0.slice.d/50-uke-limites.conf`: `MemoryHigh=2800M`, `MemoryMax=3500M`, `CPUQuota=400%` para
`user-0.slice`. Ahí están todas las sesiones SSH de root (comprobado con `systemctl status` de una sesión). No sustituye a la regla 6
(**no compilar en la tablet**): solo evita que una compilación se lleve por delante el escritorio. Motivo y datos en
`docs/informes/bateria-energia/registro-semana-20261028/memoria-disco.md`.

Instalar: `./deploy.sh apply` (turno `sistema`). Quitar: `./deploy.sh revert`. Ver: `./deploy.sh estado`.

## uke-compilar y ukecompilar.slice (1-nov-2026, PREPARADO, NO APLICADO)

**Por qué.** `ANALISIS-VIVO-20261101.md` §3: RAM 7443 MiB; el único OOM (28-oct 00:13) fueron ~10 `cc1plus` + rustc (hasta 3 GB) del uid 1001
(zram lleno, earlyoom con `-m 5 -s 10` no actuó, el kernel mató steamwebhelper) y esas compilaciones son el 69 % de las escrituras a
disco. `user-1001.slice` no tiene límites y **no se le ponen** (hundiría el escritorio, que usa 2,5-4,5 GB); `user-0.slice` ya está
topado (arriba). Lo que falta es un cinturón para las compilaciones que se hagan aquí, como root **o** como uid 1001. La regla 6
(compilar en el PC) sigue mandando.

Piezas independientes (`./deploy-compilar.sh apply|revert [compilar|slice|todo]`):

1. **`root/usr/local/bin/uke-compilar`** — `uke-compilar [-n] [-j N] [--mem-max X] -- ORDEN…`. Ejecuta la orden en un scope transitorio
   (`systemd-run --scope`, del sistema si eres root; `--user` con `XDG_RUNTIME_DIR=/run/user/1001` si eres 1001, y se niega a compilar sin
   límites si no hay bus de usuario) con `MemoryHigh=2200M MemoryMax=2800M MemorySwapMax=1G CPUQuota=400% CPUWeight=20`, `nice 15`,
   `ionice -c2 -n7`, `oom_score_adj=500` y `CARGO_BUILD_JOBS=MAKEFLAGS=-jN=CMAKE_BUILD_PARALLEL_LEVEL=2`.
   Números: 7443 − 4500 (pico del escritorio) − ~890 (umbral de earlyoom, 12 %) ≈ 2,0 GB para la compilación → High 2200M (reclama y
   frena antes de molestar) y Max 2800M (si se pasa, el kernel mata **dentro del scope**, no el escritorio). 400 % = 4 de 8 núcleos
   (igual que user-0). Si cargo necesita más de 2,8 GB: `--mem-max 3500M` (y mira que el escritorio no esté abierto con mucho).
   **ninja** (`ninja -j2`) y los scripts que fijan su propio `-j` no leen esas variables: pásalo a mano. makepkg respeta `MAKEFLAGS` del
   entorno (la tablet no lo fija en `/etc/makepkg.conf`). IOWeight solo se delega a root: en 1001 el manager de usuario solo tiene `cpu memory pids`.
4. **`ukecompilar.slice`** (`/etc/systemd/system/` y `/etc/systemd/user/`; `MemoryHigh=2500M MemoryMax=3000M MemorySwapMax=1G`) — tope
   **común** de todos los `uke-compilar` simultáneos (dos builds a la vez no suman 2×). Solo agrupa lo que pasa por el envoltorio; no cuelga
   de `user-1001.slice` más allá de su sitio natural. Sin esta pieza el envoltorio sigue funcionando (systemd crea la slice sin límites).
   Nota: el scope de root vive en `ukecompilar.slice` (sistema), no dentro de `user-0.slice`, así que le aplican **estos** topes y no los de user-0.

**Probar (solo lectura primero).** `./deploy-compilar.sh comprobar` (bash -n, systemd-analyze verify, dry-run local; remoto: solo `ls`/`cat`).
Tras `apply`, con turno `sistema`, en la tablet:
- `uke-compilar --probar` (como root y como `setpriv --reuid=1001 --regid=1001 --init-groups env HOME=/home/omarchy uke-compilar --probar`):
  imprime `memory.high/max`, `memory.swap.max`, `cpu.max`, `oom_score_adj=500`, jobs=2 y el cgroup (`…/ukecompilar.slice/run-….scope`).
- `uke-compilar -n -- cargo build` enseña el comando sin ejecutarlo.
- Estrés sintético: `uke-compilar --mem-max 600M --mem-high 400M -- stress-ng --vm 1 --vm-bytes 1G --vm-keep -t 20s` → debe morir con
  `Killed`/137 sin que el escritorio lo note (`journalctl -k | grep -i "memory cgroup"`). `free -m` y `systemctl show ukecompilar.slice -p MemoryCurrent` durante la prueba.

**Revertir.** `./deploy-compilar.sh revert [compilar|slice|todo]` (borra lo instalado y recarga ambos managers; `apply` deja copia de lo
que hubiera en `/var/lib/uke-optim/compilar-backup-<fecha>/`). Nada de esto persiste en memoria: un reinicio con los ficheros borrados deja todo como estaba.

Caveats: no probado en la tablet (hipótesis hasta entonces: que el manager de usuario acepte `--slice=ukecompilar.slice` con el `.slice` de `/etc/systemd/user`;
el bus `/run/user/1001/bus` existía a 1-nov). Medido 1-nov-2026 (caduca el 15-nov).
