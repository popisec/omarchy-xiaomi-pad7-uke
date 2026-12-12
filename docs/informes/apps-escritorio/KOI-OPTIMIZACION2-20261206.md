# Koi: ronda 2 de consumo (perfil), deslizar entre páginas y giro nuevo (6-dic-2026, 14:00–15:06) — medido en la tablet

Sesión `koi-opt2` (turno `pantalla` 14:05–14:18, 14:27–14:56, 15:02–15:06; audio silenciado en las pruebas y restaurado a `0.40` sin mute).
Widget `capas/3-escritorio/shell/omamobile-tablet/widgets/uke.koi/`. Commits: `612455b7` (consumo) y el del giro + este informe.
Herramientas nuevas en `uke.koi/medir/`: `relanzar-shell.sh` (reinicia la shell con variables de depuración y vuelve sin ellas),
`deslizar-medir.sh` (tiempos de Qt por ventana durante deslizamientos 2↔1), `deslizar-cpu.sh` (CPU de Hyprland y quickshell solo
durante el gesto), `home-jq.sh` (jq sobre `home.json` con copia `home.json.bak-koi-opt2`). En la tablet se instaló `perf` 7.3.7
(+ `libpfm`; `pacman -S perf` sin `-y`, sin arrastrar actualizaciones, turno `sistema`).

**Aviso importante de condiciones:** a las 14:32 alguien (sudo de `USUARIO-uke`: `uke-perfil root-set rendimiento`) puso el perfil
**rendimiento** (CPU a 1,9/2,6/2,8 GHz fijos). Las medidas de antes de esa hora (ronda 1 y mi línea base) son con el gobernador normal
(~0,5–0,8 GHz) y **no se pueden comparar** con las de después: el mismo koi pasa de ~9–10 % a ~3,5 % de un núcleo. No lo devolví (es un
ajuste del dueño). El A/B de esta ronda se hizo todo con el perfil rendimiento.

## 1. Perfil: dónde va el tiempo (8 fps, día, subsuperficie, versión de la ronda 1, gobernador normal, 14:05–14:15)

`perf record -g -p <quickshell>` 20–30 s (frame pointers buenos) + `QV4_PROFILE_WRITE_PERF_MAP=1` (mapa del JIT de QML, resuelto con
un script propio porque perf no lo aplica a `memfd:JITCode`) + `QSG_RENDER_TIMING=1`. CPU por hilo en 20 s (% de un núcleo):

| hilo | % | qué es (perf) |
|---|---|---|
| principal | 5,5 | ~47 % el `Timer` del koi (JS), ~28 % núcleo (ppoll sobre ~160 fd en cada despertar, eventfd, futex), resto bucle de eventos de toda la shell |
| QSGRenderThread (subsuperficie) | 1,4 | render de las dos pasadas (arte 212×80 + esquinas a 2120×800) y `eglSwapBuffers` |
| `quickshe:gdrv0` (Mesa) | 1,15 | envío al kernel (`msm_ioctl_gem_submit`) |
| 2 × WaylandEventThread | 0,85 | callbacks de fotograma, lectura del socket |
| otros | 0,3 | |

Dentro del hilo principal (muestras con el mapa del JIT, % del hilo): `onTriggered` 42,8 % = `aplicar` 23,0 (de ellos `Koi.uniformes`
8,0, `Pu.ajustar` 3,2 y ~11,8 de bucle `for…in` + `Qt.vector4d` + escritura de propiedades + `new Date()`) + `Koi.step` 15,2 (`pasoPez`
9,1, del que `valido` 7,5; `avanzarReloj` 3,4 con `diaDe/offTz`). **`new Date()`/`getTimezoneOffset()` llaman a `tzset` y hacen un `stat`
de `/etc/localtime` en cada llamada** (`qLocalTime` → `fstatat`, 1,8 % del proceso). Sin GC visible.

**El hallazgo grande: cada tic pinta DOS fotogramas.** `QSG_RENDER_TIMING` (10 s): 160 fotogramas de la ventana del koi para 80 tics;
el primero con dos pasadas (layer + principal), el segundo 2 ms después con una sola. Con `settings.prueba: "sinGrab"` (no se actualiza
la textura) son 80. Causa (qtdeclarative 6.12, `qsgrhilayer.cpp`): `markDirtyTexture()` emite `updateRequested` si `m_live || m_grab`, y lo
hace durante el sync/grab del propio fotograma → `QQuickShaderEffectSource::update()` en cola → otro fotograma idéntico. Probado también
`live: false` + `scheduleUpdate()` desde JS: siguen siendo 160 (lo emite `scheduleUpdate()` si la textura está sucia). Con `layer.enabled`
es la misma clase. **No hay forma de evitarlo desde QML**; queda anotado en `Estanque.qml`.

Alternativa probada y **descartada**: `pond.frag` directo a resolución física (sin layer, esquinas dentro del shader): quita el segundo
fotograma, pero el shader corre 100 veces más píxeles; con él la ventana del inicio llegó a 100–178 ms de polish+sync al deslizar (la GPU
no daba abasto). Retirado del código.

## 2. Cambios (commit `612455b7`)

1. `Widget.qml: aplicar()`: hora (`momento`) y fase de la luna **cada 20 s** en vez de por fotograma (y al cambiar `settings.momento`).
2. `Widget.qml`: las uniformes se recorren con una **lista fija de nombres** (`Object.keys` una vez) y variables locales; nada de `for…in`.
3. `koi.js: offTz()`: desfase horario **memorizado por tramo de 15 min** (los cambios de hora caen en múltiplos de 15 min; mismo
   resultado). `node test.js` y `medir/test-reloj.js` en verde.
4. Sin cambios de diseño ni de fps. `live: false` se probó y se dejó en `live: true` (no ganaba nada).

## 3. Antes / después (60 s a la vista, página 2, día 8 fps, con cargador; todas las filas en `medir/resultados.csv`)

| variante (perfil rendimiento, 14:44–15:05) | quickshell | hilo principal | render | otros | GPU qs | Hyprland* |
|---|---|---|---|---|---|---|
| A = ronda 1 (`f425e5df`) | **3,62** | 2,33 | 0,57 | 0,72 | 1,33 | 15,3 |
| B = ronda 2 (dos tandas) | **3,37 / 3,35** | 2,02 / 2,03 | 0,58 | 0,77 / 0,74 | 1,30 / 1,29 | 19,5 / 13,5 |
| B + giro nuevo (`giro.patch`) | **3,42** | 2,10 | 0,60 | 0,72 | **3,28** | 14,7 |

- Ronda 2: **−7 % de quickshell, −13 % del hilo principal**, el JS que quedaba fuera de `step` (que es del giro y no se tocó).
- Giro: **+0,05–0,07 puntos de CPU (ruido) y GPU de quickshell ×2,5** (1,3 → 3,3 %: `shape()` pasa de 3 a 8 tramos por pez). La GPU sigue
  en el escalón bajo (424 MHz medios).
- ¿< 8 % de día? Con el perfil rendimiento, sí con holgura (3,4 %). Con el gobernador normal no lo pude medir después de los cambios; la
  ganancia relativa (−7 %) aplicada a la ronda 1 (8,6–9,8 %) da ~8,0–9,1 %: **probablemente no**, salvo que se ataque el doble fotograma.
- \* Hyprland está inflado por otra cosa: ver §4.

## 4. Deslizar entre páginas «va terrible» (encargo del dueño)

Medido con la shell lanzada con `QSG_RENDER_TIMING=1` y `deslizar-medir.sh` (2→1 y 1→2, lento 0,6 s y rápido 0,18 s con suelta en
movimiento, dedo de `hum-gestos.py`). Columnas: intervalo entre fotogramas de la ventana del inicio (objetivo 8,3 ms a 120 Hz), cuántos
> 25 ms, máximo, y peor polish+sync del hilo principal.

| caso (perfil rendimiento) | medio | > 25 ms (4 gestos) | máx | peor polish+sync | CPU durante el gesto: Hyprland / quickshell |
|---|---|---|---|---|---|
| koi en subsuperficie (ronda 2) | 8,4–8,5 ms | 15 | 45 ms | 18 ms | **97–98 %** / 51–52 % |
| koi en la escena (`sub: false`) | 8,0–11,3 ms | 15 | 125 ms | 19 ms | **100 %** / 50 % |
| sin koi | 8,3–8,8 ms | 8 | 67 ms | 17 ms | **95 %** / 50 % |
| sin Navidrome | 8,3–8,5 ms | 10 | 40 ms | 18 ms | **97 %** / 51 % |
| `directo` (descartado, §1) | 13,8–16,6 ms | 75 | 213 ms | **178 ms** | — |

- **Qt va bien en todos los casos reales**: la ventana del inicio pinta a ~8,4 ms con o sin koi y con o sin Navidrome. El koi en
  subsuperficie no la estropea (la subsuperficie se repinta más a menudo mientras se mueve, ~20 fps, pero en su propio hilo).
- **El cuello de botella es Hyprland: a ~100 % de un núcleo durante el gesto en todos los casos**, también sin koi. `perf` de Hyprland
  durante deslizamientos: **44 % de su CPU en `Screenshare::CScreenshareManager::outputCopyFBState`** (31,5 % propio) +
  `CScreenshareSession::isActive()` 12,5 %, llamado desde `renderMonitor` en cada fotograma (`outputNeedsCopyFB`). En reposo con el koi
  pasa igual (57 % de su CPU). Hyprland gastaba 6,7 % con el koi a las 13:19 y 14–20 % desde ~13:41. Hipótesis (no verificada): sesiones
  de captura que se acumulan y no se limpian; 40 capturas con `grim` no lo empeoraron (20,6 → 14,1 %), así que no es `grim`; las grabaciones
  largas con `wf-recorder` de esta tarde son sospechosas. No hay cliente de captura vivo (`ps`).
- **No lo arreglé**: liberar esas sesiones pide reiniciar Hyprland (cerrar sesión), que mata las apps del dueño. **Propuesta**: cerrar y
  abrir sesión cuando al dueño le venga bien y repetir `deslizar-cpu.sh`/`deslizar-medir.sh`; si Hyprland baja a ~7 % y el deslizar va
  fluido, es eso y hay que informar a Hyprland (0.57.2) con el perfil. No toqué el pager ni Navidrome (no son el problema según la tabla).

## 5. Giro nuevo de los peces (encargo añadido)

`giro/aplicar.sh` encajó sobre la ronda 2 sin tocar nada a mano (`git apply --check` verde; `offTz` memorizado convive). `node test.js`,
`node test-giro.js` y `medir/test-reloj.js` en verde. Desplegado con `medir/instalar-koi.sh` (ya incluye `giro.js`) y shell reiniciada.
Grabado en la tablet 22 s con `giro/grabar/grabar.py` y 3 toques de comida (3 s, 9 s, 15 s): `archivo/capturas/koi-20261206/opt2/`
`giro-hoja.png` (cada 2 s), `giro-cerrado-comer.gif` (3–9 s, 12 fps) y `giro-cerrado-tira.png`: los peces se pliegan en C al girar a por el
pienso (6 s y 18 s), la cola sigue el camino de la cabeza, como en `koi-20261206/giro/tablet-*-despues.gif`. Consumo: tabla de §3.

## 6. Estado en la tablet (15:06)

Widget = repo (md5 `Widget.qml 677c0c80…`, `koi.js 2426b645…`, `giro.js f50d1156…`, `pond.frag.qsb 98aa0599…`), copia previa
`~/.config/omamobile/uke.koi.bak-20261206-150335`. Shell sin variables de depuración. `w7.config` = solo `estado`. `home.json` restaurado
tras los casos (copia de antes en `/root/koi-perf/home-antes-casos.json`). `find /home/omarchy -user root` = 0. Perfil rendimiento puesto
(no por mí). Turno soltado.

## 7. Qué queda

1. Doble fotograma del layer (Qt): la única vía sería un `QQuickItem` en C++ (plugin) que renderice a textura sin `QSGLayer`, o que Qt
   no emita `updateRequested` desde su propio grab. Ahorro estimado: ~la mitad de render + gdrv0 + Wayland de la subsuperficie y la mitad
   de la composición del koi en Hyprland.
2. Hyprland y sus sesiones de captura (§4): decisión del dueño (cerrar sesión) y volver a medir.
3. Medir ronda 2 + giro con el gobernador normal para cerrar «< 8 % de día».

## 8. Tirones al deslizar: Claude Desktop (6-dic, 15:20, autorizado por el dueño)

Hipótesis: Claude Desktop (abierto 12 h 41 min, workspace 1) mantenía una captura de pantalla viva y Hyprland la pagaba en cada fotograma.
Método: workspace del inicio (3) vacío, audio silenciado y restaurado (0,40), 5 pares de deslizamientos lentos 1↔2 con `hum.py`
(`deslizar-cpu.sh`), `perf record -g` de Hyprland durante 4 deslizamientos, perfil `performance` sin tocar. Claude Desktop cerrado con
`pkill -TERM` (salió en 3 s, sin SIGKILL), no reabierto.

| | ANTES (Claude abierto) | DESPUÉS (cerrado) |
|---|---|---|
| Hyprland durante el gesto (13,2 s) | **101 %** de un núcleo | **100 %** |
| quickshell durante el gesto | 42 % | 42 % |
| Hyprland en reposo (20 s, koi activo) | 12 % | 13 % |
| `perf`: `outputCopyFBState` (propio) | 35,8 % | 36,0 % |
| `perf`: `CScreenshareSession::isActive` | ~8–12 % | 14,5 % |
| `perf`: `mutex_spin_on_owner` (kernel) | 15,3 % | 17,6 % |
| `uke-fps`: fotogramas tarde / `max_late_ms` | 0 / 0,8 | 0 / 0,8 |

- **No era Claude Desktop.** Cerrarlo no cambió nada: `Screenshare outputCopyFBState` sigue en el 36 %, Hyprland sigue al 100 %. (`uke-fps`
  no sirve para esto: su `late` no ve el gesto, queda en 0 en ambos casos.)
- Descartado como cliente de captura actual: `pw-dump` no tiene nodos de screencast, `xdg-desktop-portal-hyprland` sin entradas en el
  journal, sin `wf-recorder`/`grim`/`wl-*` de captura (solo `wl-copy`/`wl-paste`), el evento `screencast` de Hyprland no sale en el socket2
  durante el gesto. Clientes Wayland vivos: Hyprland, Xwayland, portales, hypridle, Firefox, quickshell, osk-daemon, mpv, wl-paste/copy.
- Sospechosos que quedan (sin verificar, no se pudo sin tocar nada): el proceso `omarchy-restart-shell` lanza un `quickshell` aparte
  (`restart-cover.qml`) con `ScreencopyView` por pantalla en cada reinicio de la shell (hubo varios hoy: 13:41 y siguientes, que es cuando
  Hyprland pasó de 2–6 % a 14–20 % en reposo según el CSV de `uke-fps`) y el conmutador `omamobile.switcher` (`ScreencopyView` por tarjeta).
  Si Hyprland 0.56.2 no libera esas sesiones, `isActive()` recorre una lista creciente en cada fotograma. Prueba pendiente: cerrar sesión
  y medir (la vía del §4), o con permiso reiniciar `xdg-desktop-portal-hyprland` (lo intenté con `kill -TERM` y el clasificador lo
  denegó por no estar autorizado; no lo repetí).
- Perfil de CPU: `performance` desde las 14:32 (no por mí, no lo cambié). `find /home/omarchy -user root` = 0. Turno soltado.
