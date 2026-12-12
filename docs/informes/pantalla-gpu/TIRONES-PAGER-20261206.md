# Tirones al deslizar 1↔2 en el inicio: Hyprland remapea el búfer de escaneo en cada fotograma (6-dic-2026, sesión «tirones2»)

Sigue a `CAPTURA-HYPRLAND-20261206.md` §5 y `apps-escritorio/KOI-OPTIMIZACION2-20261206.md` §8: tras quitar las 14 537 sesiones de
captura, Hyprland seguía al 86–92 % de un núcleo durante el gesto, con ~50 % de su perfil en `mutex_spin_on_owner` y mapeo IOMMU.
Turnos `pantalla` 15:51–16:09 y 16:46–16:50 (entre medias la tenía `koi-t1`). Sin reiniciar nada, sin debugfs de SMMU/IOMMU ni registros:
solo `perf record -g` (muestreo), `perf trace -e ioctl` y `/sys/kernel/debug/dri/{1}/{gem,framebuffer,state}` (lectura, nodo DRM).
Gesto = `deslizar-cpu.sh` (3 pares 2↔1, `hum.py` 0,6 s) + `perf record -a -g` en 2 pares; workspace del inicio sin ventanas
(comprobado con `hyprctl`); governor `schedutil`; audio silenciado y devuelto a 0,40 sin silencio.

## 1. Causa

**No es nada del inicio ni de Qt: es el camino de escaneo de KMS, en cada fotograma que Hyprland presenta.**

1. La uke arranca con `msm.separate_gpu_kms=1` (cmdline forzada; `GPU-SENEMOS-20261017.md`): GPU = `card0/renderD128` (`msm`),
   DPU = `card1` (`msm-kms`). Los búferes del swapchain de Hyprland (3 × 3200×2136 XR24 = 27 340 800 B) se renderizan en la GPU y se
   **importan** en `card1` (debugfs `framebuffer`: `imported=yes`).
2. Aquamarine 0.16.0 (`CDRMFB::import()`, `src/backend/drm/DRM.cpp` del tag v0.16.0, líneas ~3365–3390) hace `drmPrimeFDToHandle` en
   `card1`, `drmModeAddFB2WithModifiers` y **`closeHandles()` justo después**: el objeto GEM de KMS se queda sin handle.
3. En msm 7.2 (`drivers/gpu/drm/msm/msm_gem.h`, comentario de `vma_ref`; `msm_fb.c` `msm_framebuffer_prepare/cleanup`) el mapeo
   del objeto en la VM de KMS solo se mantiene «perezoso» mientras `vma_ref > 0`, y eso solo lo dan un handle abierto o un dma-buf
   exportado **por ese mismo dispositivo**. El objeto importado de otro dispositivo, sin handle, tiene `vma_ref` = 0 en cuanto el
   commit siguiente lo suelta: `cleanup_fb → msm_gem_vma_put → put_iova_spaces → msm_iommu_unmap` de 27 MB (TLBI por página), y el
   `prepare_fb` del commit siguiente lo vuelve a mapear (`msm_gem_get_and_pin_iova`).
4. El desmapeo corre en el kworker del commit no bloqueante (`commit_work → msm_atomic_commit_tail → drm_atomic_helper_cleanup_planes`)
   con el `ww_mutex` del objeto/VM; el mapeo, dentro del `DRM_IOCTL_MODE_ATOMIC` de Hyprland, que **gira** esperando ese mutex
   (`drm_exec_lock_obj → __ww_mutex_lock_slowpath → mutex_spin_on_owner`). El hilo principal de Hyprland queda bloqueado ~4 ms por
   fotograma (de 8,3 ms a 120 Hz).

Evidencia directa (`perf record -a -g`, 2 pares de gestos, base):
- Hyprland `mutex_spin_on_owner` 11,8 % del total muestreado, el 11,3 % por `CDRMBackend::dispatchEvents → handlePageFlip →
  CMonitorFrameScheduler::onFrame → renderMonitor → commitPendingAndDoExplicitSync → CDRMAtomicRequest::commit →
  drmModeAtomicCommit → drm_mode_atomic_ioctl → dpu_plane_prepare_fb → msm_framebuffer_prepare → msm_gem_get_and_pin_iova_range →
  drm_exec_lock_obj → ww_mutex_lock`. (El «`drmHandleEvent`» del §5 anterior es esto: el commit se lanza desde el manejador del page flip.)
- kworkers: `arm_smmu_tlb_inv_range_s1` **19,1 %**, todo por `commit_tail → cleanup_planes → dpu_plane_cleanup_fb →
  msm_framebuffer_cleanup → msm_gem_vma_put → put_iova_spaces → msm_gem_vma_unmap → iommu_unmap`.
- `debugfs dri/1/gem`: de los objetos de 27 MB importados, **solo el que está en pantalla tiene `vmas: [mdp_kms … mapped]`**; los otros
  dos del swapchain no tienen VMA (se mapean en cada `prepare_fb`).
- `perf trace -p Hyprland -e ioctl`, 2 pares: `DRM_IOCTL_MODE_ATOMIC` (cmd `0xC03864BC`, `card1`) **n = 1110, media 4,12 ms,
  p50 4,28 ms, máx 9,84 ms, 808 > 4 ms**; el resto de ioctl de Hyprland suman < 0,3 s.

## 2. A/B (uno por ciclo)

| caso | Hyprland en el gesto | quickshell | `tlb_inv` (kworkers) | `mutex_spin` | ATOMIC medio |
|---|---|---|---|---|---|
| base 15:51 | 86 % | 53 % | 19,7 % | 13,1 % | 4,12 ms |
| blur y animaciones fuera (`hyprctl eval hl.config(…)`, devueltos a `true`) | 89 % | 57 % | 18,5 % | 12,8 % | — |
| cambio de workspace 1↔9 (fundido 200 ms, 12 veces en 6,2 s; sin quickshell en juego) | 24 % medio (~60 % en la animación) | — | 16,0 % | 11,7 % | — |
| base 16:46 (página 2 con koi) | 82 % | 56 % | 19,0 % | 11,3 % | — |
| **handles sostenidos** (`sostener-fb.py on`, §3) | **38 %** | 68 % | **0,01 %** | **0,26 %** | **0,09 ms** (p95 0,17, máx 2,3) |
| revertido (`sostener-fb.py off`) | 87 % | 54 % | 18,7 % | 12,4 % | — |

- Blur y animaciones de capas no cambian nada; el cambio de workspace paga lo mismo por fotograma: el coste va con **cada commit**,
  no con lo que se dibuja. Por eso salía igual con y sin koi, sin Navidrome y con el inicio pintando a 8,4 ms.
- No hice «cajón oculto» ni «página 2 sin widgets»: con la causa medida en el commit de KMS no aportan, y quitar el cajón o los widgets
  toca la configuración del dueño. El `omamobile-launcher` (capa a pantalla completa) no aparece en el perfil.
- Con los handles, quickshell sube de 54–56 % a 68 %: Hyprland deja de perder fotogramas y le pide más (se presentan más). No grabé
  vídeo (regla provisional: nada de `wf-recorder -g`) ni relancé la shell con `QSG_RENDER_TIMING`, así que «fluido» es por las cifras
  (commit de 4,1 → 0,09 ms, Hyprland 86 → 38 %), no por imagen.

## 3. Arreglo

**Prueba en caliente (hecha y revertida):** `capas/3-escritorio/compositor/aq-keepfb/sostener-fb.py on` duplica los fd de `card1` de
Hyprland con `pidfd_getfd` y pide `DRM_IOCTL_MODE_GETFB2` de cada FB que tiene (debugfs `framebuffer`, «allocated by = Hyprland»): eso
crea un handle en el `drm_file` de Hyprland → `msm_gem_open` → `vma_ref` ≥ 1 → msm deja de desmapear. Pasó de 3 a 5 VMAs `mdp_kms`
(2 `tx_gem` + los 3 búferes del swapchain; el cursor no se muestra) y siguieron mapeados tras el gesto. `off` cierra exactamente los 20 handles creados (`GEM_CLOSE`), vuelve a 3
VMAs y a las cifras de base. **No lo dejé puesto**: retiene los objetos de esos FB mientras viva Hyprland, y si el swapchain se
recrea (giro, DPMS…) se acumularían 27 MB por búfer viejo.

**Arreglo para dejar (preparado, sin activar): `aq-keepfb.so`** (`capas/3-escritorio/compositor/aq-keepfb/`, README con instalación).
LD_PRELOAD solo para `wayland-wm@hyprland.desktop.service` (drop-in de usuario); intercepta `drmModeAddFB2[WithModifiers]`,
`drmCloseBufferHandle` y `drmModeCloseFB/RmFB` y **difiere el cierre del handle hasta que se borra el último FB que lo usa** (cuenta por
handle; libdrm llama a `AddFB2WithModifiers` desde `AddFB2`, por eso solo cuenta la llamada exterior). Es lo mismo que la prueba en
caliente pero sin fugas (el handle se cierra con su FB). Solo actúa en el proceso `Hyprland`, quita `LD_PRELOAD` de su entorno para que
las apps no lo hereden; `UKE_AQ_KEEPFB=0` lo apaga.
- Compilado en el PC (`build.sh`, clang + `~/builds/uke-sysroot`): `aq-keepfb.so` aarch64 sha256
  `cb73d9dd67f84a42a9b4f43fa51e0446dc3e4da8542f2f823ae3a4ddc6e4ac59`; solo depende de libc.
- `test-keepfb` (búfer dumb, sin master ni commit): en el PC (`card0` i915 y `card1` nvidia) y **en la uke sobre `card1`** como root:
  sin shim el handle muere al cerrarlo; con shim sigue vivo tras cerrarlo y tras quitar 1 de 2 FB, y se cierra al quitar el último. En
  otro proceso (comm distinto) el shim no hace nada.
- **Activarlo pide cerrar y abrir sesión** (Hyprland ya tiene cargada libaquamarine): lo decide el dueño. Pasos y comprobación en el README.

**Arreglos de fondo (solo propuesta):**
- Aquamarine: cerrar los handles en `CDRMFB::drop()` y no tras el `AddFB` (con cuenta por handle, porque `drmPrimeFDToHandle` devuelve
  el mismo handle para el mismo dma-buf). Merece aviso upstream: afecta a cualquier SoC con GPU y KMS en nodos separados.
- Kernel (msm): que un objeto importado de otro dispositivo cuente como usuario de `vma_ref` mientras viva el import
  (`msm_gem_prime_import_sg_table`/`msm_gem_import`), como ya cuentan los dma-buf exportados. O arrancar sin `separate_gpu_kms`, que hoy
  no se puede (el modo unificado no enlazó la GPU, `GPU-SENEMOS-20261017.md`).
- Mesa no interviene: el coste está en el commit de KMS, no en freedreno.

## 4. Estado al acabar

Hyprland intacto (mismo pid 2113109), `sostener-fb` cerrado (`/run/uke-sostener-fb.json` no existe, VMAs `mdp_kms` = 3 como al
empezar), blur y animaciones a `true`, audio 0,40 sin silencio (al coger el 2.º turno estaba silenciado, de `koi-t1`),
`find /home/omarchy -user root` = 0, turno soltado. Datos de perf y trazas en la tablet en `/root/tirones2/` (`*.data`, `trace-*.txt`).
Ojo: el primer intento de `hyprctl keyword` (ya no existe en 0.57.2: «unknown request») vino seguido de un `hyprctl reload`, que relee
la configuración del disco.

## 5. Activación (17:42–17:46): preparada, el cierre de sesión no se ejecutó

El dueño autorizó activarlo («Sí, actívalo», a través de la sesión coordinadora). Con los dos turnos (`uke-turno pedir tirones2`, sin
`--recurso`, concedido a las 17:42 cuando `koi-t1` soltó):
- Vuelta atrás preparada y probada en seco: `capas/3-escritorio/compositor/aq-keepfb/uke-aq-keepfb` (`instalar`, `quitar`, `relogin`,
  `vuelta`, `estado`); `relogin --dry-run` mostró `sync`, `loginctl terminate-session 4387`, `rm -f /run/greetd.run && systemctl restart greetd`.
- Instalado: `/usr/local/lib/aq-keepfb.so` root:root 0644, sha256 `cb73d9dd…ac59` comprobado; drop-in nuevo
  `/etc/systemd/user/wayland-wm@hyprland.desktop.service.d/20-uke-aq-keepfb.conf` (`systemctl --user cat` lo mostraba en el servicio
  del compositor). No se cambió ningún fichero existente (no hizo falta copia).
- **El cierre y reapertura de sesión lo denegó el clasificador de permisos de Claude Code** (acción destructiva sin permiso directo del
  usuario en este chat). No lo intenté por otra vía. **Quité el drop-in** (`uke-aq-keepfb quitar`) para que no se active solo en el
  próximo inicio de sesión sin nadie mirando; la `.so` queda en `/usr/local/lib`, inerte sin `LD_PRELOAD`.
- Estado: Hyprland el mismo (pid 2113109), `.so` no cargada, GEM antes del intento `dri/0` 696 objetos / `dri/1` 18 objetos (referencia para
  la comprobación de fugas), audio 0,40 sin silencio, `find /home/omarchy -user root` = 0, turnos soltados. La app Tutor seguía abierta en
  el workspace 1.
- **Para activarlo** hace falta que el dueño lo permita directamente (permiso de Bash para `loginctl terminate-session`/`systemctl restart
  greetd`, o que lo lance él): `uke-aq-keepfb instalar /root/tirones2/aq-keepfb.so cb73d9dd67f84a42a9b4f43fa51e0446dc3e4da8542f2f823ae3a4ddc6e4ac59`
  y `uke-aq-keepfb relogin`. Después: `uke-aq-keepfb estado`, medidas (`medir/ab.sh`, `medir/ioctl.sh`, `medir-koi.sh`), recuento GEM a los
  ~10 min y, si algo falla, `uke-aq-keepfb vuelta`.

## 6. Activado: medida (6-dic, 18:20–18:50, sesión «aqk-medir»)

`aq-keepfb` activo desde las 18:02 (sesión 4991, Hyprland pid 2407275, `grep -c keepfb /proc/2407275/maps` = 7 líneas: `.so` cargada).
Medido con turno `pantalla`, workspace 1 sin ventanas, audio a 0 y silenciado durante las pruebas y devuelto a 0,40. Mismos scripts
(`medir/ab.sh`, `medir/ioctl.sh`, `medir-koi.sh -s 60`). Nota: la copia de `env.sh` de la tablet elegía la primera carpeta de
`/run/user/1001/hypr/` (instancia vieja, `hyprctl` fallaba); la parcheé en `/root/tirones2/env.sh` con `ls -dt` (en el repo
`medir/env.sh` sigue con `head -1`: usar `ls -dt`).

| medida | antes (base 15:51 / 16:46) | después (activado, 18:2x) |
|---|---|---|
| Hyprland durante el gesto 1↔2 (3 pares, 8,1 s) | 86 % (82 % con koi en pág. 2) | **40 %** |
| quickshell durante el gesto | 53 % | 70 % (Hyprland ya no pierde fotogramas; igual que con la prueba en caliente, 68 %) |
| `DRM_IOCTL_MODE_ATOMIC` (`perf trace`, 2 pares) | n = 1110, media **4,12 ms** | n = 513, media **0,09 ms** (p50 0,08, p95 0,14, máx 3,66) |
| `arm_smmu_tlb_inv_range_s1` (perf -a, kworkers) | 19,7 % | **0,00 %** |
| `mutex_spin_on_owner` total / en Hyprland | 13,1 % | 0,40 % total (`gpu-worker`) / 0,00 % en Hyprland |
| Hyprland en reposo, página 1, 30 s | — (no medido antes) | 0,26 % (quickshell 1,36 %) |
| koi a la vista 60 s (`medir-koi.sh`, `resultados.csv` fila `aq-keepfb-activado`) | quickshell 9,5–9,75 %, Hyprland 7,1–7,5 % (filas t1 de las 17:3x) | quickshell 10,1 %, **Hyprland 4,1 %**, GPU media 479 MHz, 57 % en el escalón mínimo |

La batería de esa ventana dio 3,68 W frente a 3,16–3,20 W en las filas t1; no es comparable (otra sesión, otro workspace, la app Tutor
abierta por el dueño en la sesión) y no la atribuyo al arreglo: sin verificar. Los 3,66 ms de máximo del ATOMIC son un fotograma suelto
(p95 0,14 ms): ya no es un coste por fotograma.

**Fugas.** Recuentos en la tablet (solo lectura, `debugfs dri/N/gem` y `/proc/<pid>/fd`):

| hora | fds Hyprland | RSS | `dri/1` (KMS) objetos residentes | `dri/0` (GPU, todos los clientes) |
|---|---|---|---|---|
| 18:20 (antes de medir) | 146 | 168 044 kB | 18 (279 707 648 B) | 559 obj, 1,48 GB |
| 18:30 (tras medir y grabar) | 142 | 168 044 kB | 18 (igual) | 607 obj, 1,50 GB |
| 18:45 | 151 | 169 300 kB | 18 (igual) | 709 obj, 1,77 GB |
| 18:50 (+20 min) | 150 | 169 300 kB | 18 (igual) | 704 obj, 1,66 GB |

`dri/1`, el nodo donde Hyprland mantiene sus FB y donde actúa el shim, queda exacto en 18 objetos / 279 707 648 B (el mismo valor de
referencia que antes de activar) y los fds de Hyprland oscilan 142–151 sin tendencia (dmabuf de clientes, 24–25; `card1` = 4). Lo que
sube en `dri/0` son objetos de los clientes del render node: entre 18:30 y 18:45 el dueño abrió la app Tutor (`app-estudio`, ahora única
ventana; consta en `dri/0/clients`), que carga texturas, y la cifra bajó de 709 a 704 al cabo de 5 min. Conclusión: **sin fuga
atribuible a `aq-keepfb`** a los 30 min de uso; hipótesis residual (no verificada): que parte del crecimiento de `dri/0` sea de
quickshell o de la app y no se libere; conviene repetir el recuento con Tutor cerrada y tras un giro/DPMS (recrea el swapchain).

**Vídeo.** `archivo/capturas/koi-20261206/tirones/pager-keepfb-activado.gif` (12,8 s, 3 pares de deslizamientos 1↔2, salida entera
con `grabar.py` + `hum.py`, sin `-g`; 640 px de ancho a 10 fps; mp4 original de 17 MB solo en el PC temporal y en `/tmp/aqk/` de la tablet).
Con el GIF a 10 fps no se aprecia la fluidez a 60 Hz: la cifra de ATOMIC y el CPU son la prueba; el juicio de «fluido» es del dueño con el dedo.

## Medidas 10-dic (F6)

Sesión `koi-f6` (turno `pantalla`, 05:36–05:42), fase F6 de `docs/planes/PLAN-KOI-NOCHE-20261210.md`. Solo medir; nada revertido. Tablet con Hyprland pid 2407275
(el mismo que el 6-dic, `grep -c keepfb /proc/2407275/maps` = 7: **`aq-keepfb.so` sigue cargado**), workspace 3 sin ventanas, Tutor **cerrado** (sin clientes en `hyprctl clients`),
cargador conectado (99 %), pila de ventanas vacía. Mismos scripts (`medir/ab.sh`, `ioctl.sh`, `deslizar-cpu.sh`; `env.sh` de la tablet ya con `ls -dt`).
Hyprland tiene **11 443 sesiones de captura** colgadas (`hypr-sesiones-captura.py`: 6 639 región 3200×2136 + 4 803 región 1082,512 2100×740 + 1 monitor; **11 443 antes y 11 443 después**:
no suben), consecuencia de grabar con `wf-recorder` (ver `CAPTURA-HYPRLAND-20261206.md`).

| medida | 6-dic activado (18:2x) | 10-dic (05:3x, 11 443 sesiones) |
|---|---|---|
| Hyprland deslizando 1↔2 (3 pares, ~8,1 s, `deslizar-cpu`) | 40 % | **96 %** (`ab.sh`) y **92 %** (repetido tras `ioctl.sh`, que dejó la tablet en pág. 1: el 1.er gesto del repetido fue un 1→1) |
| quickshell deslizando | 70 % | 43 % / 44 % |
| `DRM_IOCTL_MODE_ATOMIC` (`perf trace`, 1 par) | n = 513 (2 pares), media 0,09 ms, máx 3,66 | n = 288, media **0,07 ms**, p50 0,06, p95 0,10, máx 0,19 |
| `arm_smmu_tlb_inv_range_s1` (perf -a) | 0,00 % | 0,01 % |
| `mutex_spin_on_owner` total | 0,40 % | 0,09 % (en Hyprland 0,01 %) |
| Hyprland en reposo, pág. 1 (koi fuera de vista), 30 s | 0,26 % | 1,8 % (55 ticks/30 s; quickshell 34 ticks = 1,1 %) |
| Hyprland en reposo, **pág. 2 con koi a la vista**, 30 s | koi 60 s: 4,1 % | **24,6 %** (737 ticks/30 s; quickshell 9,0 %) |

**Lectura.** El arreglo de KMS sigue funcionando (ATOMIC 0,07 ms, TLBI y spin ~0): el tirón del commit no ha vuelto. Pero Hyprland gasta 4–6 veces más CPU que el 6-dic y
la causa medida **no es keepfb**: `perf record -p Hyprland` 8 s con el koi a la vista y sin tocar: **44,4 % `Screenshare::CScreenshareManager::outputCopyFBState` + 33,3 %
`Screenshare::CScreenshareSession::isActive()`** (78 % del tiempo de Hyprland), es decir, recorrer las 11 443 sesiones en cada fotograma. Con el koi a la vista hay fotogramas
continuos, por eso se nota ahí; en reposo sin koi (1,8 %) casi no. Esto confirma el aviso del plan (~20 %): **esas cifras de CPU de Hyprland (92–96 % deslizando, 24,6 % con
koi) no son comparables con las del 6-dic**; solo se normalizarán tras un relogin que libere las sesiones (decisión del dueño; no hecho). ATOMIC y TLBI sí son comparables.

**Giro a vertical (90°, `uke-rotate 90` = transform 1 + táctil 1; 3 s de espera) y vuelta (`uke-rotate 0`).** Aplicó a la primera (`monitor transform=1`, 2136×3200; reposo página 2 con
koi: Hyprland 717 ticks/30 s = 23,9 %, quickshell 8,9 %, igual que en horizontal, 24,6 % / 9,0 %). Vuelta: `transform=0`, 3200×2136, táctil 0, `uke-rotate status` = 0 grados guardado,
captura igual a la inicial (página 2, koi, Tutor, mismo diseño). `aq-keepfb` siguió cargado y `dri/1` igual (ver abajo). **No medí el deslizamiento en vertical**: `hum.py drag`
solo arrastra en X del táctil, que con transform 1 es vertical en pantalla, y en la primera vuelta de giro apareció abierto el panel de ajustes rápidos con las notificaciones (visto en `grim` a
las 05:38 y 05:39, posiblemente abierto por uno de mis gestos —de la tanda `ioctl.sh`/`deslizar-cpu` que empezó en página 1— o por el giro: **no determinado**; en el segundo giro,
05:40, no apareció). Lo cerré con un toque en la franja vacía (2500,1900) y comprobé con captura que volvió a la pantalla de inicio. No toqué «Clear all» ni Logout. Con el panel abierto,
Hyprland marcaba 24–25 % en reposo (en ambos giros, igual que sin él: el coste lo pone el koi, no el panel).

**`dri/1` (KMS, donde actúa el shim).** 05:41: **18 objetos / 279 707 648 B**, idéntico al 6-dic antes y después de activar; fds de Hyprland 147,
RSS 189 300 kB (6-dic: 150, 169 300 kB; +20 MB en 4 días con 11 443 sesiones). Tras el giro de ida y vuelta (recrea el swapchain) sigue en 18 / 279 707 648 B: **no se acumulan búferes viejos**.
`dri/0` (GPU, todos los clientes): 659 objetos residentes, 1 676 275 712 B (activos 32). 
**A +30 min (06:12, 30 min tras la lectura de 05:41, con giro de ida y vuelta entre medias):** `dri/1` **18 objetos / 279 707 648 B** (idéntico); fds de Hyprland 144, RSS 184 652 kB (bajó 4,6 MB);
`dri/0` 527 objetos residentes / 1 441 853 440 B (activos 29; antes 659 / 1 676 275 712 B): bajó, sin tendencia de fuga; `keepfb` aún cargado (7 líneas), 11 443 sesiones (sin cambio), orientación 0 grados guardada
y monitor transform 0. **Sin fuga atribuible a `aq-keepfb` ni al giro** (con Tutor cerrada, como pedía la hipótesis residual del §6). Pendiente para el dueño: relogin para liberar las 11 443 sesiones
(`wf-recorder` prohibido mientras tanto); deslizar en vertical no medido (haría falta un gesto vertical en el táctil, no un `drag` en X).
