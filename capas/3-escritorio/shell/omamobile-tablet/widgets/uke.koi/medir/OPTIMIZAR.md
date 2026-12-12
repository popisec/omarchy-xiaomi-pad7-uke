# uke.koi: optimizaciones de batería (propuesta, 6-dic-2026)

Nada de esto está aplicado a `Widget.qml`/`koi.js`: son diffs para quien lo aplique. Código nuevo y probado en esta carpeta: `reloj.js` (cuantización, `cambia()`, `plan()`, `msHastaPaso()`), `test-reloj.js`, `simular.js` (+ `simulacion.csv`, 3 semillas × 120 s) y el medidor `medir-koi.sh` (+ `medir-remoto.py`, `resultados.csv`).

## 0. Qué se midió
- **Medidor** (`./medir-koi.sh -s 60 -e "etiqueta"`, solo lectura por ssh). Prueba con el koi a 8 fps (por defecto) en la página 2, 60 s, con cargador: quickshell **12,12 %** de un núcleo (uke-fps, mismas 60 s: 12,24 %), Hyprland **10,88 %** (uke-fps 11,03 %), GPU 457 MHz de media, `gpu-irq` 60/s (= un fotograma de GPU cada 2 repintados... coherente con 8 fps+agua), 508 cambios de contexto/s de quickshell, 149/s de Hyprland. Cuadra con KOI-G1 (8 fps: 11,5 + 9,2) dentro del ruido (±1,5 puntos). Con cargador no hay vatios válidos (el script lo avisa y marca `bat_valida=0`).
- Modelo de coste (KOI-G1 y esta medida): **≈ 2,5 puntos de núcleo (quickshell + Hyprland) por fps + 0,5** → 4 fps ≈ 10,5; 6 ≈ 15,5; 8 ≈ 20,5-23; 10 ≈ 25,5; 12 ≈ 30. Fuera de vista: 1,2 en total.
- **Pantalla a 60 Hz con batería** (`uke-refresco auto`): todas las medidas hasta ahora son con cargador (120 Hz). Falta medir con la tablet descargando: el coste de Hyprland por fotograma puede bajar. `medir-koi.sh` ya lo recoge (W de batería y `cargador`).

## (a) Repintar solo si cambia algo a resolución de arte: **no rinde con peces nadando**
`reloj.js: cambia(r, u, pasosAgua)` cuantiza las uniformes (cabeza y puntos de espina a 1 px de arte, ángulo del alevín a 16 pasos, fase a enteros, alfa de onda a 0,05…) y compara con lo último **pintado**. Simulación (koi.js en node, 318×120, media de 3 semillas, 120 s, fps = 4/6/8/12):

| escena | 4-12 fps (rejilla 0,5 y 1 px) | 24 fps, 1 px | demanda real a 60 fps, 1 px |
|---|---|---|---|
| calma (día) | **0 %** fotogramas idénticos | 1,8 % | 46 repintados/s |
| noche | 0 % (0,1 % a 8 fps) | 16,4 % | 31 repintados/s |
| comiendo (toque cada 7 s) | 0 % | 0,3 % | 55 repintados/s |
Idéntico «exacto» (lo que ya hace `prev`) también 0 %. La causa: `f0a/f0b/f1a/f1b` (cabeza y cuerpo de cada pez) cambian en el 99-100 % de los fotogramas de día y 75-87 % de noche, y `time` (4 pasos/s) en el 50 % a 8 fps. Un pez a 8,5 px/s con la cola ondulando cruza un píxel casi cada fotograma: el estanque ya está **sub-muestreado** (la demanda es 30-55 repintados/s y damos 8), así que cada fotograma pintado aporta algo visible. Esta técnica solo ayudaría con todos los peces parados (`quieto`, pausas de viejos, siesta con `vel`≈0) o a ≥ 24 fps. **Ganancia a 6-12 fps: ≈ 0 %. Riesgo: bajo. No la apliques salvo como parte de (b) para la siesta**: en siesta usa `cambia()` y no pintes si `false` (los peces a medio ritmo siguen cruzando píxel, así que sigue ahorrando poco: ver (b)).

Conclusión de la tarea: **la palanca es el calendario de fps, no la deduplicación.**

## (b) fps adaptativos (`reloj.js: plan()`, probado en `test-reloj.js`)
Criterio: una cabeza no salta más de ~1,5 px de arte por fotograma → fps = ceil(vmax/1,5), entre 4 y 8; 7→6 (7 no divide 60/120 Hz; y 8 tampoco divide 60 Hz: con batería a 60 Hz, 8 fps = 7,5 vsyncs, irregular; 6, 10 y 12 sí).

| estado | fps | agua | puntos (qs+Hypr) | frente a hoy (8 fps = 20,5-23) |
|---|---|---|---|---|
| reposo, adultos (vmax 8,5) | 6 | 4/s | ≈ 15,5 | −25 % |
| reposo con jóvenes (vmax 14) | 8 | 4/s | ≈ 20,5 | 0 |
| noche (vmax 3,4) | **4** | 4/s (= cada fotograma) | ≈ 10,5 | **−49 %** |
| tras toque: onda 1,5 s | 10 | 4/s | ≈ 25,5 durante 1,5 s | hoy: 15 fps durante 6 s (≈ 38) |
| comiendo (hay granos; hasta 40 s) | 8 | 4/s | ≈ 20,5 | = hoy tras el `boost` |
| hundimiento / cortejo | 10 / 8 | 4/s | 25,5 / 20,5 | = |
| siesta (≥ 90 s sin tocar el inicio) | **2** | **2/s** (`paso` 0,5 s) | ≈ 5,5 | **−73 %** |
| fuera de vista / pantalla apagada | 0 (Timer parado) | | 1,2 | ya está |
La siesta empieza a los 90 s porque hypridle atenúa a los 120 s (5 % de brillo) y apaga a los 180 s: así no hace falta leer el marcador `/run/user/1001/uke-reposo`. Con un toque vuelve a `plan()` al instante. Estimación de una sesión típica de 3 min en la página 2 (60 s reposo día, 30 s toques, 90 s siesta): hoy ≈ 3 min × 21 = 63 punto·min; con el calendario ≈ 60×15,5 + 30×~20 + 90×5,5 = 2025/60 → **≈ 34 punto·min (−46 %)**. De noche el reposo cae a 10,5 puntos (objetivo < 8 % solo de quickshell: ≈ 6,3 % → **cumple**; de día 6 fps ≈ 8,3-9,2 % solo quickshell queda justo por encima: 5 fps cumpliría (≈ 7,3 %) pero 5 no divide 120/60 igual de limpio salvo 60 Hz (12 vsyncs): válido si se acepta).
**Riesgo**: peces algo menos fluidos de día (6 fps con 1,4 px/fotograma máx.); cambio de intervalo en caliente (QML lo admite: reasignar `interval` reinicia el temporizador). Subir al instante en un toque evita el retardo percibido.

Cambio exacto (pseudo-diff):
```
// koi.js: nada (reloj.js se importa aparte; si se prefiere, pegar plan/cuantiza dentro de koi.js)
// Widget.qml
+ import "medir/reloj.js" as Reloj      // o "reloj.js" una vez movido junto a koi.js
+ property real ultimoToque: Date.now()
+ property real paso: 0.25
+ property int fpsAct: fpsCfg
- Timer { id: reloj1; interval: Math.round(1000 / (root.boost ? Math.max(15, root.fpsCfg) : root.fpsCfg)) ...
+ Timer { id: reloj1; interval: Math.round(1000 / root.fpsAct) ...
  onTriggered: {
    ...
    Koi.step(root.st, dt)
+   var vmax = 0; for (var i = 0; i < root.st.peces.length; i++) vmax = Math.max(vmax, Math.abs(root.st.peces[i].vel))
+   var o = root.st.ondas.length ? root.st.ondas[root.st.ondas.length - 1].edad : -1
+   var p = Reloj.plan({ cfg: root.fpsCfg, vmax: vmax, granos: root.st.granos.length, onda: o, hundiendo: !!root.st.hundiendo,
+                        cortejo: !!root.st.cortejo, ocio: (ahora - Math.max(root.ultimoToque, host && host.lastTouch ? host.lastTouch : 0)) / 1000 })
+   root.fpsAct = p.fps; root.paso = p.paso
    root.aplicar()
  }
// aplicar(): const tw = Math.floor(reloj * 4) / 4   ->   const tw = Math.floor(reloj / root.paso) * root.paso
// TapHandler.onTapped: - root.boost = true; boostOff.restart()   ->   root.ultimoToque = Date.now()   (y quitar boost/boostOff)
// Home.qml (opcional, para que un deslizamiento por el inicio tambien despierte): en el root
+ property real lastTouch: Date.now()
+ PointHandler { target: null; acceptedButtons: Qt.NoButton; onActiveChanged: root.lastTouch = Date.now() }   // pasivo, no roba toques
// y pasar a las casillas con el patron de `shown` (UserWidgetCell: host.lastTouch). Sin Home.qml, el widget solo ve sus propios toques: la siesta empezaria a los 90 s de no tocar el *estanque* aunque se desplace por el inicio (aceptable, pero entonces N = 180 s).
```
Al apagar el `boost` de 15 fps durante 6 s se ahorran ≈ 6 s × (38−25) por toque.

## (c) Qué cubre `host.shown` y qué falta
Cubre (Home.qml 617-660, HomeModel.js 940-952): pantalla apagada **por `bl_power`** (sondeo de 2 s), cualquier ventana en el workspace activo (`appOnScreen`), capas `omamobile-switcher` y `omamobile-call` (HomeModel `COVERING_LAYERS`), cajón completo (`drawerProgress ≥ 1`), página distinta de la actual (la vecina solo mientras se desliza) y modo edición (`!editing` en el Timer). Medido con koi fuera de vista: 0,8 + 0,4 % (G1).
Faltan (ninguna verificada en la tablet: lectura solamente en esta tarea):
1. **DPMS off de hypridle (180 s)**: `hyprctl dispatch dpms off` puede dejar `bl_power=0` (no hay evidencia de que el driver lo toque); Hyprland deja de dar frame callbacks, pero el `Timer` y `Koi.step`/uniformes siguen corriendo (JS sin render). Solución: leer `/sys/class/drm/card1-DSI-1/dpms` (existe, hoy `On`) junto a `bl_power` en el sondeo de 2 s de Home.qml (`FileView` extra) y añadirlo a `owlPanelOff`. Ganancia: solo entre 180 s y la suspensión (900 s): ~1 punto sostenido de JS; riesgo bajo. **A verificar con turno** (cambiar dpms con `hyprctl` no se hizo aquí).
2. **Pantalla atenuada** (120 s, 5 % de brillo): cubierto por la siesta de (b) a los 90 s sin tocar.
3. **Bloqueo**: hypridle no tiene `lock_cmd`; no hay bloqueo de pantalla en uso. Sin hueco hoy.
4. **Hojas parciales encima** (ajustes rápidos, menú de Omarchy, polkit, hoja de actualización): `layersOver` ya existe en Home.qml pero no pausa; el estanque sigue visible por los lados. Propuesta: `fps = min(fps, 4)` cuando `Object.keys(layersOver).length > 0` (pasar como `host.over`). Ganancia pequeña (ratos cortos).
5. **Suspensión**: el sistema duerme, no hay que hacer nada. **Perfil Ahorro** (`/var/lib/uke-bateria/perfil`): sin enlace; propuesta: tope `fps ≤ 4` si `ahorro`; ganancia ≈ −25 % en ese perfil, riesgo bajo (3 líneas con `FileView` en el widget, si `Quickshell.Io` está disponible a un widget de usuario; no comprobado).
6. **Cambio de página al deslizar**: la página vecina se pinta mientras se desliza: es lo correcto, solo dura < 1 s.

## (d) `Timer` vs `FrameAnimation` vs `NumberAnimation`; agrupar despertares
- **Timer (actual): el correcto.** `FrameAnimation` dispara por cada vsync (120 o 60 veces/s) y habría que descartar fotogramas a mano: cada despertar cuesta (quickshell ya hace ~500 cambios de contexto/s a 8 fps, 149/s Hyprland; el idle del shell son ~20/s). `NumberAnimation` impulsa por el animation driver al ritmo del vsync igual. Para pocos fps, `Timer` con `interval` dinámico es lo mínimo. Usa `triggeredOnStart: false`.
- Los ~63 cambios de contexto por fotograma son del hilo de render y del compositor, no del `Timer`; **la medida de hilos** (`qs_main` / `qs_render` / `qs_otros` en el CSV) dirá cuánto es JS y cuánto grafo de escena la próxima vez que el koi esté en vista (hoy estaba apagado: 1,0 + 0,1 + 0,4 de reposo).
- **Agrupar**: elige fps que dividan 60 y 120 Hz (4, 6, 10, 12; evita 7, 8 solo con batería a 60 Hz): el fotograma cae siempre en el mismo vsync y no se pinta dos veces para el mismo. Alinea el `time` del agua al fotograma (a 4 y 2 fps cada fotograma es un paso de agua; a 6 fps solo dos de cada tres). `reloj.js: msHastaPaso(reloj)` da los ms hasta el siguiente paso de agua, por si en una escena sin peces (`quieto`) se quiere dormir un `Timer` único de 250 ms con `cambia()` en lugar de fps fijos.
- El sondeo de 2 s de `bl_power` y los demás timers de Home no se tocan: < 1 punto.

## (e) Shader más barato: no hace falta (ganancia ≤ 1 punto)
Con el shader trivial el coste era casi igual (KOI-G1); la GPU sale barata (quickshell GPU 2,9 %, 457 MHz, mucho `gpu-irq` pero 56 % del tiempo sobre el escalón mínimo con Hyprland a 6,5 %). Ya está a resolución de arte (318×120 con `layer.textureSize`; quitar `layer` haría correr el shader a 3200×2136: **25× más**, no lo hagas). Reasignar solo uniformes cambiadas ya está hecho (−1 punto, en el ruido). Lo que sí es caro es **cada commit de la superficie `omamobile-home` (3200×2136 completa)**: Hyprland cuesta ≈ 1,1 puntos por fps. Experimento (no propuesta de aplicación): medir con `medir-koi.sh` el mismo koi 8 fps con un `layerrule` de sin-blur sobre `omamobile-home` si lo hubiera, o con el widget en una superficie propia pequeña; la hipótesis es que el daño y la composición escalan con el área. No hay evidencia todavía: **hipótesis no verificada**.

## Ranking (ganancia / riesgo)
1. **Calendario de fps (b)**: noche 4 fps (−49 %), siesta 2 fps (−73 %), reposo 6 fps (−25 %), boost 15→10 fps/1,5 s; ≈ −46 % de energía en una sesión típica. Riesgo bajo-medio (fluidez de día).
2. **Perfil Ahorro / hojas encima → tope 4 fps (c.4, c.5)**: −25 % en ese perfil; bajo.
3. **DPMS en `owlPanelOff` (c.1)**: ~1 punto entre 180 s y 900 s; bajo; verificar antes.
4. **fps que dividan 60/120 Hz (d)**: evita doble pintado/irregularidad con batería a 60 Hz; gratis.
5. **Superficie propia / reducir daño (e)**: potencialmente grande en Hyprland, hipótesis; riesgo alto.
6. **Deduplicar por cuantización (a)**: ≈ 0 % con peces nadando; solo en estados parados.
