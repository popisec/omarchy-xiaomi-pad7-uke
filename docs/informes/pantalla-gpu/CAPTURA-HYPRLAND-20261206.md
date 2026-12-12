# Hyprland al 100 % al deslizar: 14 537 sesiones de captura «region» que nunca se liberan (6-dic-2026, 15:20–15:30)

Continúa `docs/informes/apps-escritorio/KOI-OPTIMIZACION2-20261206.md` §8: `perf` daba **36 % propio en
`Screenshare::CScreenshareManager::outputCopyFBState`** y 14,5 % en `CScreenshareSession::isActive` aunque no había
nadie compartiendo pantalla. Todo lo de la tablet se hizo **en solo lectura** (no se pidió turno: no hubo toques ni
capturas; solo `ssh`, `/proc`, `nm`, `perf report` sobre los `perf-*.data` ya grabados en §8).

## Resumen

- **No es un cliente vivo**: son **14 537 sesiones de captura de tipo `region`** de clientes que **ya murieron**, guardadas
  para siempre en `CScreenshareManager` (medido 15:28 leyendo la memoria de Hyprland). Las crearon nuestras grabaciones con
  **`wf-recorder -g "X,Y WxH"`** (protocolo `wlr-screencopy`, `capture_output_region`): en Hyprland 0.57.2 **cada
  fotograma** de una captura de región crea una sesión nueva que no se libera nunca.
- El render recorre esa lista **varias veces por fotograma** (una por cada textura dibujada), de ahí el 36 % + 14,5 %.
- No es el `ScreencopyView` de `restart-cover.qml` (usa `ext-image-copy-capture`, cuyas sesiones mueren con el cliente) ni
  el del conmutador (`toplevel-export`: solo hay 2 sesiones de ventana), ni el portal, ni grim (1.5.0 usa `ext-image-copy-capture`).
- **La prueba de «pararlo» no se puede hacer** sin cerrar la sesión de Hyprland: las sesiones son de clientes muertos y
  Hyprland solo las suelta cuando la salida se desconecta (`DSI-1` es la única pantalla). **Propuesta: el dueño cierra sesión
  y vuelve a entrar (o reinicia) y se repite la medida del §8.** No se hizo.

## 1. El código (Hyprland v0.57.2, commit `11cbc6c5`, el mismo hash que `/run/user/1001/hypr/11cbc6c5…`)

Fuente: `git clone https://github.com/hyprwm/Hyprland` en el tag `v0.57.2` (copia en el scratchpad, no se compiló ni ejecutó).

**Quién llama a `outputCopyFBState`.** Solo `outputNeedsCopyFB()` (`src/managers/screenshare/ScreenshareManager.cpp:208-210`),
que solo llama `CMonitor::needsACopyFB()` (`src/output/Monitor.cpp:2660-2662`: `!m_mirrors.empty() || …outputNeedsCopyFB(…)`).
`needsACopyFB()` se evalúa en cada fotograma desde:
- `src/render/OpenGL.cpp:1512` — **dentro de `renderToFBInternal`, una vez por cada textura dibujada**, y solo para un
  `LOG(Log::TRACE, …)`; la macro `LOG` (`src/debug/log/Logger.hpp:10-13`) no tiene guarda de nivel, así que la condición se
  evalúa aunque el log esté apagado. Es el 22,98 % de los 36 % en el call graph de `perf-despues.data`.
- `src/render/OpenGL.cpp:833` (al final del render, copia al mirror FB), `src/render/Renderer.cpp:1936`, `:2500` y `:2752`.

**Qué hace.** `outputCopyFBState` (`ScreenshareManager.cpp:212-246`) recorre **todas** las sesiones de `m_sessions` llamando
`isActive()` (`ScreenshareSession.cpp:95-97`, `return !m_stopped`) y luego `m_pendingFrames`. Con N sesiones el coste por
fotograma es N × (texturas + 4). Que copie o no la pantalla solo depende de `pendingFrames > 0` (`ScreenshareManager.hpp:227-229`):
**hoy no copia nada** (`m_pendingFrames` vacío), el gasto es solo recorrer la lista.

**Por qué la lista crece sin fin** (dos fallos que se suman):
1. `wlr-screencopy` usa sesiones «gestionadas»: `CScreencopyClient::captureOutput` → `getManagedSession(client, monitor, box)`
   (`src/protocols/Screencopy.cpp:36-37`) por **cada** `capture_output_region`, o sea por cada fotograma. La búsqueda compara
   la caja pedida (coordenadas lógicas) con `m_captureBox` (`ScreenshareManager.cpp:147`), pero el constructor ya la **escaló a
   píxeles físicos** (`ScreenshareSession.cpp:126`: `m_captureBox.scale(PMONITOR->m_scale).round()`). Con escala 2 nunca
   coincide ⇒ **una sesión nueva por fotograma** (`ScreenshareManager.cpp:155-172`). Con `capture_output` (salida entera)
   sí coincide y queda una sola por cliente.
2. Las sesiones gestionadas solo salen de `m_managedSessions` cuando se paran (`ScreenshareManager.cpp:175-181`), y en 0.57.2
   solo se paran si **la salida se desconecta** (`ScreenshareSession.cpp:128`) o cambia de modo y falla: **nada las para cuando
   el cliente se desconecta.** Upstream lo arregló después del 0.57.2 con `4a09f8d1` «screenshare: stop managed sessions when
   their client disconnects» (16-nov-2026, en `main`, no en el tag). El fallo 1 (caja escalada) **sigue en `main`**
   (comprobado en `FETCH_HEAD` el 6-dic: misma comparación en la línea 148 y mismo `scale` en la 126).

Preguntas del encargo: (a) sí, el coste existe en cada render de la salida mientras haya sesiones **registradas**, aunque no
pidan fotogramas (solo recorrerlas; la copia real exige un fotograma pendiente); (b) las «persistentes» son justo estas
gestionadas de `wlr-screencopy`/`toplevel-export`; las de `ext-image-copy-capture` (`ImageCopyCapture.cpp:37-41`, `newSession`)
son del recurso del cliente y mueren con él; (c) no hay «screenshare de fondo de la ventana activa»: lo único por ventana es
`needsWorkspaceCaptureSnapshot` (`ScreenshareManager.cpp:248-279`), que solo pesa con sesiones de tipo `workspace` (hay 0).

## 2. La tablet (solo lectura, 15:23–15:29)

Versiones: `hyprland 0.57.2-12` (repo `[omarchy]`, compilado 1-dic, binario `stripped` pero con 15 073 símbolos dinámicos),
`hyprutils 0.14.4`, `quickshell 0.3.2.r7.g2b4501a`, `wf-recorder 0.6.0` (solo `zwlr_screencopy_manager_v1` en `strings`),
`grim 1.5.0` (`ext_image_copy_capture_manager_v1` y wlr). Hyprland vivo desde el 5-dic 23:31. `hyprland.log` no dice nada
(0 líneas con «screenshare»: la creación es `TRACE`).

**`perf` (fichero ya grabado en §8, `/root/perf-despues.data`).** El 36,02 % de `outputCopyFBState` es real (no un símbolo
vecino mal atribuido: ocupa 0xbddbe8–0xbddf70, 904 bytes, y la pila sube por `outputNeedsCopyFB → needsACopyFB →
renderToFBInternal`).

**Memoria de Hyprland** (`herramientas/sonda/hypr-sesiones-captura.py`, lee `/proc/<pid>/mem` sin parar el proceso; offsets
de `nm -D -C /usr/bin/Hyprland` → `Screenshare::mgr()::manager` en 0xfafb98 y el layout de `ScreenshareManager.hpp:48-112`):

```
m_sessions: 14537   m_cursorSessions: 0   m_pendingFrames: 0   m_managedSessions: 14537
  6177  tipo=region activa caja=(1082, 512, 2102, 1512) salida='DSI-1' stale
  5063  tipo=region activa caja=(1082, 512, 2102, 740)  salida='DSI-1' stale
  2054  tipo=region activa caja=(0, 560, 3200, 1000)   salida='DSI-1' stale
  1241  tipo=region activa caja=(1080, 524, 2100, 800)  salida='DSI-1' stale
     2  tipo=window activa caja=(0, 0, 0, 0)           titulo='Sign in or create an account | Claude.ai — Mozilla Firefox' stale
clientes wl distintos: 9
```

- Ningún `wf-recorder`/`grim` vivo (`pgrep` vacío). Los `wl_client*` de las sesiones son de procesos muertos (el que parecía
  `osk-daemon` es memoria reutilizada: ese proceso arrancó a las 15:24:44, después de crearse las sesiones).
- Las cajas, divididas por la escala 2 (`hyprctl monitors`: `3200x2136`, `scale: 2`), son **exactamente** las de nuestras
  grabaciones de región: `541,256 1051x370` (NOTAS 6-dic «Koi: el giro», turno pantalla **13:38–13:41**, `grabar.py`),
  `541,256 1051x756` (la casilla entera del koi), `0,280 1600x500` (la banda del selector de fondos grabada con
  `wf-recorder`, NOTAS 6-dic «Fluidez») y `540,262 1050x400` (koi, KOI-MEDIDAS). 5063 sesiones de un solo cliente ≈ 30 fps × 169 s.
- Encaja con el salto de Hyprland en reposo de 2–6 % a 14–20 % **a las 13:41** que vio el CSV de `uke-fps` (§8): es el final
  del turno en que se grabó el koi con `-g`. Las 2 sesiones de ventana son de `toplevel-export` (conmutador) y se paran solas
  al cerrar la ventana.

**Cifra del daño:** en el gesto, `outputCopyFBState` (36 %) + `isActive` (14,5 %) ≈ **la mitad de los ciclos de Hyprland**
se van en recorrer 14 537 sesiones muertas. Hipótesis (sin medir): sin ellas Hyprland bajaría a ~50 % de un núcleo al deslizar
y a los 2–6 % de antes en reposo.

## 3. La prueba (no hecha: necesita cerrar la sesión)

No hay ningún proceso nuestro que parar: los clientes están muertos y en 0.57.2 lo único que para estas sesiones es la
desconexión de `DSI-1` (deshabilitar la única pantalla no es aceptable) o reiniciar Hyprland. Según el encargo, me paro aquí.

**Prueba propuesta (con el dueño):** cerrar sesión y volver a entrar (o reiniciar), y entonces
1. `python3 -I hypr-sesiones-captura.py` → debe dar `m_sessions` ≈ 0–2;
2. repetir el método del §8 (`deslizar-cpu.sh`, 5 pares 1↔2, `perf record -g` de Hyprland) → esperado:
   `outputCopyFBState` < 1 %, Hyprland claramente por debajo del 100 % en el gesto;
3. comprobar el mecanismo (opcional): `wf-recorder -g "541,256 1051x370"` 5 s → `m_sessions` sube ~150 y no baja al salir;
   con `-o DSI-1 -F crop=…` sube 1.

## 4. Arreglo

1. **Ya (aplicado en el repo, sin probar en la tablet):** `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/giro/grabar/grabar.py`
   graba la salida entera (`-o <salida>`) y recorta con `-F crop=W:H:X:Y` en px físicos (misma línea de órdenes: `"X,Y WxH"`
   lógico). Con `capture_output` la sesión gestionada se reutiliza: **1 sesión por grabación** en vez de 30 por segundo.
   (Esa sesión de monitor también se queda hasta el arreglo upstream; mientras siga «activa» mantiene reservado el mirror FB,
   `MonitorResources.cpp:96-98`, ~27 MB, pero no copia nada por fotograma.)
2. **Regla mientras Hyprland sea 0.57.2:** **no usar `wf-recorder -g`** (ni ninguna captura de región por `wlr-screencopy`) en la
   tablet; `grim -g` sí vale (1.5.0 va por `ext-image-copy-capture`). Mismo cambio pendiente, **fuera de `capas/3-escritorio/shell/`
   y por eso no aplicado**: `capas/4-apps/uke-notes-cross/gestos/medir.sh:33` (`wf-recorder -r 60 -g "650,250 300x700"`).
   `omamobile-screenrecord` ya usa `-o` (bien).
3. **Limpiar lo acumulado:** cerrar sesión / reiniciar (el dueño decide cuándo). Hasta entonces la tablet sigue pagando las 14 537.
4. **Definitivo, en Hyprland (fuera de este alcance, no aplicado):** (a) traer `4a09f8d1` (para sesiones gestionadas al
   desconectarse el cliente) — llegará con el próximo Hyprland de Omarchy o como parche en un PKGBUILD propio; (b) avisar
   upstream del fallo de la caja: en `getManagedSession` comparar contra la caja **sin escalar** (guardar la pedida aparte, o
   escalar `captureBox` antes de comparar en `ScreenshareManager.cpp:147`). Sin (b), aun con (a), una grabación de región larga
   hace crecer la lista mientras dura. Y (c) el `LOG(TRACE…)` de `OpenGL.cpp:1512` evalúa `needsACopyFB()` por textura sin guarda
   de nivel: barato con 0 sesiones, pero conviene reportarlo también.

## 5. Tras cerrar sesión (6-dic, 15:36–15:46, turno `pantalla` «relogin», autorizado por el dueño)

Cierre: `sync`; `loginctl terminate-session 3`; greetd mostró el greeter (el autologin `initial_session` solo corre una vez por
arranque de greetd: lo marca `/run/greetd.run`); **`rm -f /run/greetd.run && systemctl restart greetd`** devolvió el escritorio
por autologin en <50 s (sin reiniciar la tablet). Comprobado con `grim` de pantalla entera: inicio de vuelta, koi en la página 2.
Mismas condiciones que el §8 de `KOI-OPTIMIZACION2` (`deslizar-cpu.sh`, 5 pares ×2 series 2↔1, `hum.py`, sin apps delante, audio silenciado
y restaurado a 0,40). Ojo: tras el relogin el governor de CPU pasó de `performance` a **`schedutil`** (no lo cambié; el «después» va con schedutil).

| | ANTES (misma sesión, 15:36) | DESPUÉS (sesión nueva) |
|---|---|---|
| `m_sessions` de captura | **14 537** | **0** |
| Hyprland en reposo 30 s (página 1 / página 2 con koi) | 1,3 % (página 1) | 7,7 % (página 2, koi a la vista) |
| Hyprland durante el gesto | 103–104 % de un núcleo | **86–92 %** |
| quickshell durante el gesto | 41–42 % | 55–57 % (schedutil, frecuencias más bajas) |
| `perf` Hyprland: `outputCopyFBState` | 33,7 % | **0,03 %** |
| `perf`: `mutex_spin_on_owner` (kernel) | ~17 % (§8) | **50 %** (vía `drmHandleEvent`) |

Koi a la vista 60 s (`medir-koi.sh -s 60`, cargador puesto, schedutil): quickshell **8,7 %**, Hyprland **7,0 %**, GPU 2,9 / 1,9 %,
`uke-fps` 8,9 % / 7,1 %. Es la cifra limpia sin capturas colgadas (batería no válida: cargador).

**Conclusión:** el diagnóstico queda confirmado (las sesiones desaparecen y `outputCopyFBState` pasa de 34 % a 0 %), pero Hyprland sigue en
~90 % de un núcleo al deslizar: ahora lo domina el kernel (`mutex_spin_on_owner`, `__arm_lpae_map`, `iommu_map*`: mapeo IOMMU por fotograma). No es
fluido «demostrado» (no se grabó vídeo): mejora ~12 puntos, no los ~50 % esperados. Queda como siguiente hipótesis ese mutex del DRM/GPU. `/home/omarchy` sin ficheros de root.

## 10-dic-2026 15:00 — Grabar sin fugar: gpu-screen-recorder por el portal (sesión «grabador», turnos `sistema` 14:51 y `pantalla` 14:52–15:00)

Corrige el §4.1 («con `-o` una sola sesión»): según la medida del koi del 10-dic (`koi-capturas-fuga-20261210.md`), **cualquier wf-recorder** fuga, también
`-o DSI-1`. El botón «Grabar» de omamobile usaba `wf-recorder -o`. Se probaron alternativas con la sonda `hypr-sesiones-captura.py` (Hyprland 3526701, tras el relogin;
**0 sesiones al empezar**), 20 s grabando con la pantalla quieta, y CPU sacada de `/proc/<pid>/stat` (100 % = un núcleo):

| Grabador | Sesiones antes → después (+5 s) | CPU grabador / Hyprland / xdph | Vídeo | Audio |
|---|---|---|---|---|
| `gpu-screen-recorder 6.2.1` `-w portal -encoder cpu`, 1600×1068 | 0 → **1** → 1 | 126,6 % / 0,5 % / 0,1 % | h264, 587 fotogramas en 19,6 s (30 fps), color bt709 | — |
| ídem, 2.ª vez (token del portal, sin selector), + micro | 1 → **1** | 123,7 % / 0,4 % / 0,0 % | 584 fotogramas | micro: −51 dB de media / −33 dB de pico (ruido real de la sala) |
| ídem, 720×480, sonido del sistema | 1 → **1** | 64,7 % / 0,5 % / 0,1 % | 591 fotogramas | sí (`default_output`) |
| botón real (720×480, micro, AAC) | 1 (+1 vieja del xdph reiniciado) → 2 grabando → **1** al acabar | — | 1068 fotogramas / 35,6 s | AAC |

- La sesión que queda es **la del propio xdph** (cliente vivo, `capture_output` de salida entera: la caja coincide y se reutiliza). No crece al repetir. Reiniciar xdph deja
  como mucho una vieja (aquí desapareció en el siguiente ciclo).
- `gpu-screen-recorder --list-capture-options` en la uke solo da `portal`: freedreno es un fabricante «unsupported», no hay VA-API (`vaInitialize failed`), así que no hay
  captura KMS ni codificación por GPU (`h264_software` únicamente).
- **Descartados sin probar:** `wl-screenrec` (no está empaquetado para aarch64 y solo codifica por VA-API); `kooha` (usa el mismo portal, pero es una app GTK, no una orden);
  `ffmpeg -f kmsgrab` (necesita root, y los búferes de Adreno van con tiling UBWC). Tampoco hay codificador V4L2 m2m (no hay `/dev/video*` de venus/iris).
- **Problema encontrado:** el `xdph.conf` del dueño apuntaba a `hyprland-preview-share-picker`, que no está instalado, así que **el portal no podía compartir pantalla**
  (gsr: «SelectSources failed… canceled by the user»).
- **Arreglo:** `omamobile-share-picker` (en `paquete/bin`) contesta `[SELECTION]r/screen:DSI-1` cuando `omamobile-screenrecord` deja un fichero de petición de un solo
  uso (30 s, solo del dueño); en cualquier otro caso abre el selector normal (`hyprland-share-picker`). `omamobile-tablet on` lo pone en `xdph.conf` (con copia en
  `~/.local/state/omamobile-tablet/xdph.prior`) y `off` lo restaura.
- Capturas: `capturas-grabador-20261210/` (página Grabar, aviso «Screen recording saved», fotograma de la prueba a 1600).
