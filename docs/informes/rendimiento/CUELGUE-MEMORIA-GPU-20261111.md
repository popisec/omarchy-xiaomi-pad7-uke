# El cuelgue del juego es memoria del driver GPU, no del juego (11-nov-2026, 01:40–02:35)

> Continuación de `RENDIMIENTO-20261110.md`. Sesión `rendimiento-20261110`.
> Datos: `/var/log/uke-perf/juego-20261111-0156.csv` (221 muestras, 01:56:30 → 02:07:42, **con el
> cuelgue dentro**), `juego-20261111-0211.csv` y `juego-20261111-0230.csv`; copias en
> `/home/USUARIO/proyectos/otro-proyecto*.csv`.
> No se ha relanzado el juego: las muestras son de las partidas del propietario.

## 1. Qué pasó, con las cifras de la propia sonda

| hora | load | PSI mem 300s | RAM disp. | swap | RAM de zram | **shmem** | **PSS del juego** | GPU |
|---|---|---|---|---|---|---|---|---|
| 01:56:51 | 4,5 | 0,1 % | 2.121 MiB | 1.780 | 257 | 2.504 MiB | **745 MiB** | 736 |
| 01:57:34 | 4,2 | 0,5 % | 1.920 | 2.786 | 550 | 2.871 | 355 | 736 |
| 01:57:55 | 6,4 | 3,9 % | 1.661 | 3.421 | 637 | 3.510 | **33 MiB** | 255 |
| 01:59:10 | 15,9 | 25,3 % | 1.616 | 3.424 | 637 | 3.510 | 33 | 255 |
| 02:02:35 | 20,8 | 60,1 % | 1.530 | 3.483 | 649 | 3.564 | 33 | 500 |
| 02:05:59 | 23,3 | 78,2 % | 1.581 | 3.490 | 649 | 3.520 | 33 | 255 |
| 02:10 (menú) | 3,7 | 2,0 % | 2.059 | 2.168 | 434 | 3.105 | 93 | 353 |
| **02:27 (tras cargar)** | 4,5 | 7,2 % (60 s) | **4.515** | **1.395** | **285** | **962** | **1.973** | 255 |

Lo que dicen estos números, en orden:

1. **El `shmem` sube a 3,5 GiB y ahí se queda, mientras la memoria del propio juego (PSS) se hunde de
   745 a 33 MiB.** O sea: el kernel no está llenándose de basura del juego; está **mandando a zram
   páginas que no son suyas** y a la vez expulsa las del juego.
2. **`cpu_sy` llega al 70–86 % de la máquina** (5–7 núcleos en tiempo de sistema) con `load 22-24`:
   eso es comprimir y descomprimir zram en bucle, no calcular. La GPU se cae a 255 MHz porque no le
   llegan fotogramas: está esperando, no es el límite.
3. **`PSI memoria` 97,9 % (full 92,1)** con **1,37 GiB «disponibles»**: `MemAvailable` miente en este
   estado, y por eso `earlyoom` (que solo mira `MemAvailable` con umbral 12 %) **no disparó nunca**.
4. **Cuando termina la carga se recupera solo**: a las 02:27 el `shmem` ha bajado de 3,05 a 0,96 GiB,
   el swap de 3,4 a 1,4 GiB y el PSS del juego ha vuelto a 1.973 MiB. **No es una fuga: es un pico
   transitorio del cargador.**

## 2. Quién tiene esos 3,5 GiB: el driver GPU, no el juego

La sonda v4 (11-nov) mide el desglose cada vez que hay presión:

```
shmem      = 3.105.148 kB   (2,96 GiB)
tmpfs      =   560.000 kB   (/dev/shm 505 + /tmp 50 + /run 5 MiB)
dma_buf_mb =       368 MB   (37 objetos, todos exportados por «msm»)
shmem_gap  = 1.996.792 kB   (1,90 GiB SIN EXPLICAR por tmpfs ni dma-buf)
top_shmem  = ""             (ningún proceso del sistema tiene Pss_Shmem > 20 MiB)
```

Y las comprobaciones que descartan a los sospechosos habituales:

- **`/dev/shm` dentro del namespace del juego**: 625 MB de 3,7 GB. No es eso.
- **memfd**: 621 regiones, **173 MiB** en total (el mayor, `memfd:pulseaudio` 128 MiB). No es eso.
- **dma-buf exportados**: 399 MiB, todos del driver `msm`. No llega.
- **`top_shmem` vacío**: **ningún proceso del espacio de usuario mapea esos 1,9 GiB.**

⇒ Son **objetos GEM del driver `drm/msm`** (freedreno). El driver los respalda con **memoria shmem**
(page cache) y el kernel los puede **intercambiar a zram**. Ahí está el bucle: la GPU o el cargador
tocan un buffer → falta de página → descomprimir → escribir otro → …

**Agravante medido**: `Player.log` del juego dice `Renderer: Turnip Adreno (TM) 735`, **`VRAM: 5582 MB`**.
Unity dimensiona sus texturas y render targets para una tarjeta con 5,5 GB de VRAM dedicada, pero en
esta tablet esos 5,5 GB **salen de la misma RAM de 7,4 GiB que comparten el escritorio, Steam y el
kernel**. El juego no está loco: le han dicho que tiene 5,5 GB.

## 3. Por qué `swappiness=60` no lo evita (y bajar a 20 iría peor)

`swappiness` no crea memoria: elige **a quién se le quita**. Aquí el conjunto de trabajo no cabe
(unos 6 GiB de juego contra 7,4 GiB menos 2,3 GiB de Steam+escritorio), así que se expulsa algo
caliente se ponga como se ponga. Y hay un detalle que va en contra de bajar más:

- Con `swappiness` **bajo**, el kernel tira **más** de la lista de ficheros… y **el `shmem` está en esa
  lista**. Es decir, bajar a 20 expulsaría *más* buffers de GPU, que es justo lo que produce el bucle.
- Con `swappiness` **alto**, se sacrifica la memoria anónima del juego (su heap) y se protege el
  `shmem` (los buffers).

Los datos encajan: ayer con 100 el cuelgue fue a PSI 85 %; hoy con 60 fue a PSI **97,9 %**. No es
concluyente (el estado del juego era otro: ayer menú, hoy pantalla de carga), pero la dirección es
la esperada y **no hay ninguna razón para bajar a 20**.

## 4. Respuestas a las preguntas concretas

### ¿Por qué el juego necesita más de 6 GiB?

| Concepto | Tamaño medido |
|---|---|
| Pico de `shmem` durante la carga | **3,0–3,5 GiB**, de los que 1,9 GiB son GEM del driver |
| Memoria anónima del juego | ~3,2 GiB (1,0–1,1 residente + 2,1 en swap) |
| Steam (`steamwebhelper` + `steam`) | **1,54 GiB** |
| quickshell + Hyprland + Xwayland | 0,43 + 0,17 + 0,14 = **0,74 GiB** |
| **Total** | **≈ 8,5 GiB sobre 7,4 GiB** |

No hace falta ninguna fuga: **no cabe**. Y el reparto del pico es del cargador (los assets son 6,7 GB,
con cuatro `.resS` de 0,8 a 1,7 GB), no del menú.

### ¿Hay fuga real? — No

`juego_pss` sube a 1,97 GiB y **vuelve a bajar solo** al terminar la carga; `shmem` de 3,05 a 0,96 GiB
y el swap de 3,4 a 1,4 GiB. Un pico que se libera no es una fuga. Lo que sí es cierto es que el pico
**no cabe** mientras Steam tiene 1,5 GiB ocupados.

### zram: ¿12–16 GiB? ¿lz4? ¿`mem_limit`?

- **Tamaño del dispositivo 8 GiB → 12/16**: **no sirve**. Nunca pasó del 44 % (3,5 de 8 GiB). El
  límite que importa es el tope de RAM (3.584 MiB), y el dispositivo vacío no consume nada.
- **zstd → lz4**: **no**. Medido: 3,5 GiB de swap ocupan **637 MiB de RAM (5,5:1)** con zstd. Con lz4
  (~2,5:1) los mismos 3,5 GiB ocuparían **~1,4 GiB**: el doble de RAM, que es el recurso escaso. lz4
  descomprime más rápido, pero aquí no compensa porque el problema es que falte RAM.

  > Descartado con datos, no por gusto: `zram_mem` 637 MiB / `swap` 3.486 MiB = **5,47:1**.
- **`mem_limit` 3.584 MiB**: no llegó a tocarse (máximo 650 MiB). Subirlo dejaría a zram comerse más
  RAM; bajarlo no cambia nada.
- **`vm.min_free_kbytes` 128 MiB**: durante el cuelgue había 1,37 GiB «disponibles», así que no era el
  límite. Se deja como está.
- **swapfile en UFS**: **no**. No falta capacidad (8 GiB de zram, 3,5 usados); falta velocidad de
  página. Un swap en UFS es 10–100 veces más lento en faltas de 4 KiB y convertiría un cuelgue de
  30 s en uno de minutos. Solo tendría sentido como colchón para no morir por OOM, y para eso está
  `earlyoom`.

### ¿Y la resolución interna?

**Ya está bajada**: `SETTINGS.es3` del prefijo tiene `ResWidth: 1600`, `ResHeight: 1068`,
`QualityIndex: 0`. No es la palanca que queda; el pico de memoria es del cargador de assets, no de los
render targets.

## 5. Cambios aplicados hoy (11-nov, con copia)

Copia previa en `/home/omarchy/backups/uke-perf-20261110/antes-20261111/`.

### 5.1 `earlyoom`: que la tablet no vuelva a quedarse muerta

`/etc/default/earlyoom`: `-m 12` → **`-m 20`** y la pila del juego **la primera** de `--prefer`.

- **Por qué**: con el cuelgue había 1,37–1,60 GiB «disponibles» (18–21 %), por encima del umbral del
  12 %, así que `earlyoom` **no hizo nada** y la tablet se quedó inaccesible hasta reiniciar a mano.
  Con `-m 20` (≈1,49 GiB) habría disparado.
- Y al disparar, ahora mata **el juego** (`Esoteric.*|wine.*|FEX.*|proton|pv-adverb|pressure-vessel.*`)
  antes que Steam o el escritorio: mejor perder la partida que la tablet.
- **Reversión**: `cp /home/omarchy/backups/uke-perf-20261110/antes-20261111/earlyoom.antes /etc/default/earlyoom && systemctl restart earlyoom`.
- **Comprobado**: el journal muestra `sending SIGTERM when mem avail <= 20.00%` y la lista `--prefer`
  con la pila del juego delante.
- **Ojo**: esto no arregla la causa, la hace **tolerable**. `earlyoom` solo mira memoria disponible,
  no PSI; el arreglo bueno sería `systemd-oomd` con `ManagedOOMMemoryPressure` (sí mira PSI), pero
  cambiar de demonio merece su propia prueba.

### 5.2 Sonda v4: que la próxima vez el pico se explique solo

`uke-juego-sonda` (actualizada en el repo y en la tablet):

- **Modo presión**: si `PSI memoria avg10 > 15 %` o el swap pasa de 2,5 GiB, muestrea **cada 1 s** (en
  vez de 5) mientras dure. Es exactamente la ventana en la que se cuelga.
- **Columnas nuevas**: `anon_pages` (memoria anónima), **`shmem_gap`** (shmem que no es tmpfs ni
  dma-buf = GEM del driver), **`dma_buf_mb`** y **`top_shmem`** (los 3 procesos con más `Pss_Shmem`).
  Con `top_shmem` **vacío** y `shmem_gap` alto, el diagnóstico «es del driver» queda probado en una
  línea, sin volver a hacer esta arqueología.
- **Defensa contra borrados**: si alguien borra el CSV mientras está abierto, lo reabre (me pasó a mí
  probando: el `fd` seguía escribiendo a un inodo sin nombre y la captura se perdía).
- **Coste**: 0,42 % de un núcleo en reposo; en presión sube por el muestreo a 1 s.

## 6. Plan para que se pueda jugar (en orden, cada paso con su medición)

### P0 — ya aplicado: `earlyoom` (arriba)

### P1 — liberar 1,5 GiB antes de jugar (lo prueba el propietario)

Es el paso con mejor relación esfuerzo/beneficio: la demanda es 8,5 GiB y hay 7,4, así que **1,5 GiB
menos bastan para que quepa**.

1. **Steam en «Modo reducido»** (menú *Ver → Modo reducido*): descarga la vista web de la biblioteca.
   Medido: `steamwebhelper` son **1,54 GiB** en 9 procesos. Objetivo: bajar de 1,5 GiB a ~0,4.
2. **Reiniciar quickshell** antes de jugar (medido: arranca en ~300 MB y llega a 433–446 MB):
   `systemctl --user -M omarchy@ restart quickshell` (turno `pantalla`).
3. Comprobar antes: `free -m` + `grep Shmem /proc/meminfo`. Recomendación: **no empezar a jugar con
   menos de 4,5 GiB disponibles**.
4. Medir: la sonda dirá si el pico de `shmem` ya no dispara `PSI`. Éxito = `psi_mem300 < 10 %` y
   `cpu_sy < 20 %` durante la carga.

### P2 — proteger los buffers mientras se cargan (experimento, sin instalar nada)

Lanzar el juego en un cgroup propio con memoria protegida, desde las opciones de lanzamiento de Steam:

```
systemd-run --user --scope -p MemoryMin=4G -- %command%
```

`memory.min` impide que el kernel reclame de ese cgroup: los buffers GEM se quedan residentes y la
presión se va a Steam/escritorio (que es lo barato). Riesgo: si se protege de más, el cgroup del
escritorio sufre y `earlyoom` mataría Steam (aceptable).

### P3 — aflojar el consumo del juego (a probar de uno en uno)

`dxvk.conf` en el prefijo (`steamapps/compatdata/2057760/pfx/dxvk.conf`):

```
dxvk.numCompilerThreads = 2      # menos memoria del compilador de shaders
dxvk.maxChunkSize = 67108864     # 64 MiB: menos fragmentación que los 128 por defecto
dxvk.enableMemoryDefrag = True
```

Variables en las opciones de lanzamiento (probar por separado):

- `PROTON_NO_ESYNC=1` — esync crea objetos en `/dev/shm`; fsync es mejor y usa menos. (Comprobar antes
  qué está usando: `ls /dev/shm | head`.)
- `DXVK_HUD=fps,gpuload,memory` — para ver por fin fps y carga de GPU **dentro** del juego; es el dato
  que falta para saber si además está limitado por GPU.

### P4 — kernel (v8f): lo que estos datos justifican

Nada de lo de ayer (sched_ext, gobernador de GPU) ataca este problema. Lo que sí:

| # | Cambio | Por qué con estos datos | Riesgo |
|---|---|---|---|
| **K1** | **Marcar las páginas GEM de `msm` como no intercambiables** mientras el objeto está en uso (`SetPageDirty` + no `add_to_swap`, o `mlock` de las páginas en `msm_gem_get_pages`) | Es **la causa raíz medida**: 1,9 GiB de GEM viven en page cache `shmem` y el kernel los manda a zram. Si no se pueden intercambiar, el peor caso es un OOM rápido (que `earlyoom` ya sabe gestionar) en vez de 30 min de bucle sys. | Alto: es tocar el driver GPU; hay que probar que no revienta con OOM. Se puede limitar a objetos con `madv` marcado. |
| **K2** | Bajar la VRAM que Turnip anuncia a los invitados (hoy **5.582 MB**) | Unity dimensiona texturas para 5,5 GB. Si el driver anunciara ~2 GB, el juego reservaría menos. | Medio: hay que ver dónde lo calcula (heap DEVICE_LOCAL de Turnip). |
| **K3** | `CONFIG_...` de `earlyoom`/PSI: nada que compilar; usar `systemd-oomd` | El fallo es que el vigilante no mira PSI. Es configuración, no kernel. | Bajo. |

K1 es el candidato serio; K2 el que más reduciría el pico. Los dos son drivers, no `sched_ext`.

## 7. Qué NO está resuelto

- **La causa sigue ahí**: `earlyoom` convierte «tablet muerta» en «juego cerrado», no en «juego
  jugable». Para jugar hacen falta P1 (y probablemente P2/P3).
- No se ha medido con el juego relanzado por mí (regla de la sesión): todo sale de las partidas del
  propietario.
- No sé los **fps** dentro del juego: sin `DXVK_HUD` no hay forma de saber si además hay un techo de
  GPU.
- La atribución «GEM del driver» es **por eliminación** (tmpfs + dma-buf + memfd + `top_shmem` vacío),
  no por nombre del objeto: `drivers/gpu/drm/msm` respalda sus GEM con shmem y no hay nombre que
  listar. La prueba directa sería `cat /sys/kernel/debug/dri/0/gem` con las páginas residentes por
  objeto, que ese debugfs no da (solo tamaño virtual).

## 8. Ficheros

| Dónde | Qué |
|---|---|
| `deploy/rendimiento/uke-juego-sonda` | sonda v4 (modo presión + desglose de shmem) |
| `/home/omarchy/backups/uke-perf-20261110/antes-20261111/earlyoom.antes` | copia del `earlyoom` previo |
| `/var/log/uke-perf/juego-20261111-0156.csv` | **el cuelgue completo**, 221 muestras |
| `/home/USUARIO/proyectos/otro-proyecto*.csv` | copias en el PC |
