# Megapixels: caidas del 29-oct y 31-oct-2026 — diagnostico y propuesta (1-nov-2026)

Estado: **PREPARADO, NO APLICADO NI COMPILADO**. Diagnostico hecho en solo lectura sobre la tablet (`coredumpctl info`, `journalctl`; sin gdb ni
simbolos de depuracion: no hay `gdb` ni `/usr/lib/debug`, y los frames de libgallium/libwayland salen sin nombre). El binario de la tablet
(`/usr/local/bin/megapixels`, sha256 `0c2f2f9b...5ec4`, **no stripped**) se desensamblo en el PC para resolver los desplazamientos propios.
Las fechas son de medicion 1-nov-2026.

## Contenido de esta carpeta

| Fichero | Que es |
|---|---|
| `0008-gl-quiesce-before-exit.patch` | Parche de codigo (main.c, process_pipeline.c/.h). `build-megapixels.sh --src` lo aplica solo (aplica `0*.patch`). |
| `propuestas/uke-megapixels-journal-y-refresco.diff` | Diff contra `uke-megapixels` (lanzador): stderr al journal y reaplicar el refresco al cerrar. NO se aplica con `--src` (esta fuera del glob). |
| `propuestas/uke-refresco-flock-sin-camara.diff` | Diff contra `capas/2-sistema/energia/bateria/root/usr/local/bin/uke-refresco` (no se ha tocado): un solo `uke-refresco` a la vez y saltar el cambio mientras Megapixels esta abierto. |

Comprobado en el PC: `patch --dry-run` de 0008 sobre upstream 1.8.3 (commit `c856651e`, https://gitlab.com/megapixels-org/Megapixels/-/tree/1.8.3)
+ 0001..0007 y sobre el arbol del tarball `megapixels-1.8.3-uke.tar.gz`: limpio; `gcc -fsyntax-only` de `process_pipeline.c`
(gtk4 del PC, `config.h` falso): sin errores. `git apply --check` de los dos diffs de `propuestas/` contra el repo: limpio.
Sin compilar en aarch64 ni probar en pantalla.

## Los tres volcados

| # | Hora | Señal | Hilo / pila (hechos) | Disparador en el journal (hecho) |
|---|---|---|---|---|
| A | 29-oct 13:26:34 (PID 316361) | SIGSEGV `SEGV_MAPERR` | hilo de proceso: `process_image+0x16cf4` -> libgallium (8 frames). El hilo **principal** esta en `exit()` -> `__run_exit_handlers` -> destructor de libgallium (`+0x70bbd8`, `pthread_cond_wait`) | 13:26:33.97 gesto `three_down` -> `hl.dsp.window.close()` (0,08 s antes) |
| B | 29-oct 14:47:00 (PID 409526; el journal pone el volcado a las 14:47:04) | SIGABRT | hilo principal: `abort` <- libwayland-client (3 frames) <- `wl_display_dispatch_queue_pending` <- libgtk-4 <- `g_application_run`. El hilo de proceso esta en `glFinish` (normal, `process_image+0x16db0`) | 14:46:59.26 y .28 **dos** `uke-refresco auto` (60 Hz al desenchufar) y 1,3 s despues el abort; ademas tormenta de toques fantasma (gestos `four_*`, decenas de `gtk-launch`) |
| C | 31-oct 17:38:02 (PID 286078; volcado 17:38:07, 120 MB) | SIGABRT | idéntica pila principal que B. El hilo de proceso zbar esta en `zbar_scan_image` (`zbar_pipeline process_image+0x179e8`, normal) | 17:38:02.18 USB gana carrier; 02.335 y 02.430 **dos** `uke-refresco auto` (120 Hz; `DSI-1 3200x2136@120`); abort a 02.515 (0,1-0,2 s despues); `uke-perfil root-set ahorro` y reinicio de hypridle |

## Diagnostico

### A — SIGSEGV en GL (causa probable: carrera de cierre; alta confianza, no probada con gdb)

Hechos:
- La direccion de retorno `process_image+0x16cf4` desensamblada es la instruccion siguiente al `blr` de **`glTexImage2D(GL_TEXTURE_2D, 0, GL_LUMINANCE=0x1909, ..., GL_UNSIGNED_BYTE)`** de `process_image_for_preview` (el `check_gl` de la linea 468 del fichero compilado): la subida del fotograma crudo.
- En el mismo volcado el hilo principal esta ya dentro de `exit()` ejecutando destructores de libgallium (Mesa), es decir, el proceso se estaba cerrando.
- El cierre venia de `window.close()` por gesto de tres dedos, 0,08 s antes.
- En Megapixels 1.8.3 `shutdown()` (`src/main.c`, https://gitlab.com/megapixels-org/Megapixels/-/blob/1.8.3/src/main.c) **solo limpia con `#ifdef DEBUG`** («let the OS clean up otherwise»): no para ni espera a los hilos de `MPPipeline` (E/S, proceso, zbar). `main()` vuelve, `exit()` corre los destructores de Mesa y el hilo de proceso sigue llamando a GL por debajo.

Hipotesis (sin verificar con gdb): el SEGV es el hilo de proceso entrando en un `util_queue`/screen que el destructor de Mesa ya desmonto. Encaja con la pila (profundidad 8 en libgallium, sin driver propio de Adreno visible), pero no hay simbolos para afirmarlo.

Alternativas no descartadas: (a) fallo real de la subida de textura sin relacion con el cierre (el dato del hilo principal en `exit()` lo hace poco probable); (b) bug de Mesa 26.2.4 en `glTexImage2D` con `GL_LUMINANCE` (la tablet tiene hoy `mesa 26.2.6`, asi que el binario de libgallium del volcado ya no esta).

Arreglo propuesto (`0008`): `mp_process_pipeline_quiesce()` (nueva) se llama **siempre** desde `shutdown()`: en el hilo de proceso libera el desbayer (`gles2_debayer_free`), `glFinish`, `gdk_gl_context_clear_current` y suelta el contexto, y deja `gl_shutdown` activo; bloquea con `mp_pipeline_sync` hasta acabar. `process_image` sale sin tocar GL si `gl_shutdown` y **sin devolver el buffer** (la tuberia de E/S puede estar ya liberada: `mp_io_pipeline_release_buffer` invocaria sobre memoria liberada). Ademas, se protege el camino GL contra un `init_gl` fallido (`gl_ready`): antes `process_image` desreferenciaba `gles2_debayer`/`context` NULL si no habia contexto ES 2.0.

Riesgos del parche (no probados): `g_clear_object(&context)` desde un hilo que no es el principal; la tuberia de proceso sigue viva tras `quiesce` (hasta que `exit()` la mate). Si el cierre se colgara, el sintoma seria una ventana que no acaba de cerrarse: `mp_pipeline_sync` bloquea hasta que el hilo de proceso corra `teardown_gl`, y este hilo puede estar dentro de un `glFinish` largo.

### B y C — SIGABRT de libwayland-client (disparador casi seguro externo; el defecto exacto, sin determinar)

Hechos medidos:
- En las dos pilas, `#3` (`libwayland-client + 0xd12c`) es `wl_abort` y `#4` (`+0xbcc0`) es el **codigo que lo llama justo despues de `blr x3` con la cadena de formato en `0xe858`** del `.so` de la tablet (`libwayland-client.so.0` 1.26.0): **«listener function for opcode %u of %s is NULL»** (`wl_closure_invoke`; mismo texto en 1.24: https://gitlab.freedesktop.org/wayland/wayland/-/blob/1.24.0/src/connection.c). Es decir: el compositor envio un evento a un proxy cuya tabla de listeners tiene ese opcode a NULL, y libwayland aborta. Se descarta «desconexion del display» (eso daria `wl_display_dispatch` con error y GTK saldria con mensaje, no `abort`).
- **No hay ni el opcode ni la interfaz**: el mensaje va a stderr y Megapixels lanzado por `uwsm app` no lo envia al journal (ni `printf` de Megapixels aparecen).
- Los dos abortos ocurren **0,1-1,3 s despues de un `uke-refresco auto`** (cambio de modo del panel con `hyprctl eval hl.monitor{...}`), cada vez con **dos** `uke-refresco` simultaneos que lanza la regla udev `90-uke-icl.rules` (`capas/2-sistema/energia/bateria/.../90-uke-icl.rules:4`) al cambiar el cargador. Esa regla dispara hasta 5 instancias (30-oct 17:45:06).
- Mismo patron el 22-oct 16:41 (`CAMARAS-MEGAPIXELS-20261022.md`: «abort de Wayland al aplicarse un cambio de transformacion de Hyprland»). Los volcados de 22-oct ya no estan (`COREFILE missing`).
- En el journal de C, 0,1 s antes del lanzamiento de esta sesion de Megapixels: `uwsm_hyprland.desktop: error marshalling arguments for leave (signature o): null value passed for arg 0` (17:37:29.8, una vez en todo el journal desde el 29-oct). Es un fallo de Hyprland 0.56.2 al serializar un `leave`; **no** se ha podido relacionar con el abort (33 s antes).

Hipotesis (sin verificar): el reconfigurado del monitor (modo/refresco) hace que Hyprland 0.56.2 emita eventos de `wl_surface`/`wl_output`/`fractional_scale` que algun listener de GTK 4.24.1 o de Megapixels no registra (NULL). No se ve ninguna causa en el codigo de Megapixels (la pila del abort es toda GTK/libwayland; Megapixels solo llama a `g_application_run`). La hipotesis anterior del 22-oct («dispositivos uinput virtuales») queda **no corroborada**: B ocurre en una tormenta de toques pero C no tiene ningun evento de entrada raro; ambos tienen un `uke-refresco` 0,2-1,3 s antes. Muestra: 2 de 2 volcados con datos; no es una correlacion probada (otras sesiones de Megapixels con `uke-refresco` fuera de esa ventana no abortaron, pero tampoco hay muchas).

Mitigacion propuesta (no es codigo de Megapixels, por eso va en `propuestas/`):
1. `uke-megapixels` lanza con `systemd-cat -t megapixels` (stderr/stdout al journal): el siguiente aborto dira interfaz y opcode. Misma efecto sobre el volcado (systemd-cat hace `exec`). Hoy el lanzador **no se usa siempre**: en el journal de C el arranque fue `app -- megapixels` (sin `uke-megapixels`), asi que ni siquiera se aplico `media-ctl -r`. Pendiente: que el atajo de Hyprland/uwsm llame a `uke-megapixels`.
2. `uke-refresco`: `flock` para que corra una sola instancia, y saltar el cambio mientras `pgrep -x megapixels`; el lanzador lo reaplica al cerrar. Si el abort desaparece con esta mitigacion, la hipotesis queda confirmada.

## Otros hallazgos (no son las caidas, pero influyen)

- Megapixels sigue procesando fotogramas con la ventana oculta: `NOTAS-2026-10.md` (28-oct) lo ve 15 min al 107 % de CPU antes del volcado B. Un `mp_io_pipeline_stop` al perder el foco no existe en 1.8.3; no se ha preparado parche.
- B coincide con un episodio de memoria (swap 45 MB -> 1,1 GB, ver `NOTAS-2026-10.md` 28-29-oct): el aborto pudo ser consecuencia del atasco, no su causa; no distinguible con estos datos.
- El `exit()` del volcado A no es el unico camino: cualquier cierre (gesto, `omarchy-... close`, SIGTERM) pasa por `shutdown()`.

## Plan de prueba (cuando haya turno `pantalla`; no se ha ejecutado nada)

1. PC: `build-megapixels.sh --src` (aplica 0008), copiar el tarball; en la tablet `--build` con turno (`sistema`) segun la regla de «no compilar paquetes grandes»: Megapixels ya se compilo alli (22-oct), pero el reglamento prefiere el PC; sin cross toolchain preparada, hace falta OK del dueño para repetir la excepcion.
2. Abrir Megapixels, dejar la vista previa 10 s y cerrar 20 veces con `hyprctl dispatch 'hl.dsp.window.close()'` (con la ventana activa comprobada, regla 9): 0 volcados nuevos en `coredumpctl list megapixels` (antes: 1 en 1 caso observado).
3. Cierre desde el gesto de tres dedos durante el primer segundo de la vista previa (peor caso).
4. Mitigacion B/C: aplicar los diffs de `propuestas/` (con OK), abrir Megapixels y provocar `uke-refresco auto` conectando/desconectando el cargador 10 veces.

Fuente consultada: https://gitlab.com/megapixels-org/Megapixels (tag 1.8.3, commit c856651ee38316cd90195194162dc3f361a4cd41, `MEGAPIXELS-VERSION`), https://gitlab.freedesktop.org/wayland/wayland (connection.c, wayland-client.c, 1.24.0 como referencia del mensaje).
