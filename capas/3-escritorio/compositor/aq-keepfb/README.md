# aq-keepfb: que Hyprland no remapee el búfer de escaneo en cada fotograma (6-dic-2026)

Informe: `docs/informes/pantalla-gpu/TIRONES-PAGER-20261206.md`.

**Problema.** La uke arranca con `msm.separate_gpu_kms=1` (GPU = `renderD128`, DPU = `card1`; la cmdline lo fuerza,
`GPU-SENEMOS-20261017.md`). Aquamarine 0.16.0 (`CDRMFB::import`, `src/backend/drm/DRM.cpp`) importa cada búfer en `card1`,
crea el FB y **cierra el handle GEM en el acto**. En msm 7.2 el mapeo IOMMU de KMS de un objeto solo se conserva mientras
`vma_ref > 0` (handle abierto o dma-buf exportado, `msm_gem.h`), así que cada `cleanup_fb` desmapea el búfer entero
(3200×2136×4 = 27 MB, TLBI por página en un kworker) y el `prepare_fb` siguiente lo vuelve a mapear dentro del
`DRM_IOCTL_MODE_ATOMIC` de Hyprland, peleando el ww_mutex con ese kworker: **~4,3 ms por commit** a 120 Hz.

**Arreglo.** `aq-keepfb.so` (LD_PRELOAD, solo actúa si el proceso se llama `Hyprland`) intercepta
`drmModeAddFB2[WithModifiers]`, `drmCloseBufferHandle` y `drmModeCloseFB`/`drmModeRmFB` de libdrm y **difiere el cierre del
handle hasta que se borra el último FB que lo usa**. msm conserva el mapeo mientras el FB vive (como con un solo dispositivo).
Quita `LD_PRELOAD` de su entorno al cargar en Hyprland para que las apps no lo hereden. `UKE_AQ_KEEPFB=0` lo apaga,
`UKE_AQ_KEEPFB_DEBUG=1` escribe en stderr.

| Fichero | Qué |
|---|---|
| `aq-keepfb.c` | el shim |
| `test-keepfb.c` | prueba de la lógica con un búfer dumb (sin master ni commit): con el shim el handle sigue vivo tras cerrarlo y se cierra al quitar el último FB |
| `build.sh` | compila en el PC (clang + `~/builds/uke-sysroot`) la versión aarch64, la x86_64 y las pruebas, en `out/` |
| `sostener-fb.py on/off` | experimento en caliente sin reiniciar Hyprland: abre con `GETFB2` (sobre un dup del fd de Hyprland por `pidfd_getfd`) un handle por cada FB que ya tiene, y `off` los cierra. Es lo que usó el A/B del informe |

## Instalar (pide cerrar y abrir sesión: lo decide el dueño)

`uke-aq-keepfb` (en la tablet como root; copia en `/usr/local/sbin/` o `/root/tirones2/`) lo hace todo:

```bash
./build.sh                                                   # en el PC; anota el sha256 de out/aq-keepfb.so
scp out/aq-keepfb.so uke-aq-keepfb root@uke:/root/tirones2/  # turnos pantalla + sistema (uke-turno pedir sin --recurso)
uke-aq-keepfb instalar /root/tirones2/aq-keepfb.so <sha256>  # .so en /usr/local/lib (root:root 0644) + drop-in
uke-aq-keepfb relogin --dry-run                              # enseña la sesión que cerraría
uke-aq-keepfb relogin                                        # sync; loginctl terminate-session; rm /run/greetd.run; restart greetd
uke-aq-keepfb estado                                         # ¿.so cargada en Hyprland? ¿LD_PRELOAD fuera de su entorno?
uke-aq-keepfb vuelta                                         # VUELTA ATRÁS en un paso: quita el drop-in y vuelve a abrir sesión
```

El drop-in es `/etc/systemd/user/wayland-wm@hyprland.desktop.service.d/20-uke-aq-keepfb.conf` (root, fuera del home; un fichero
nuevo, no cambia ninguno existente): solo el servicio de uwsm que lanza `start-hyprland` → `Hyprland` lleva `LD_PRELOAD`; el resto de
la sesión no. Hyprland se lo quita de su entorno al cargar, así que las apps que lanza (y `uwsm finalize`) no lo heredan.

Comprobar: `grep aq-keepfb /proc/$(pgrep -x Hyprland)/maps`; en `/sys/kernel/debug/dri/1/gem` los tres búferes de 27 MB del
swapchain deben salir con `vmas: [mdp_kms … mapped]` (antes solo el que está en pantalla), y `perf trace -s -p <Hyprland> -e ioctl`
durante el gesto debe dar el ATOMIC en decenas de µs, no en ~4 ms. Quitar: borrar el drop-in y volver a abrir sesión.

Arreglos de fondo (no aplicados): en Aquamarine, cerrar los handles en `CDRMFB::drop()` en vez de tras el `AddFB` (con cuenta
por handle, porque `drmPrimeFDToHandle` devuelve el mismo handle para el mismo dma-buf); o en el kernel, que un objeto
importado de otro dispositivo (`msm_gem_prime_import_sg_table`) cuente como usuario de `vma_ref` mientras viva.
