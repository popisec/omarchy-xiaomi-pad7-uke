# serpbar-tablet: la barra de la tablet (`USUARIO.serpbar`)

**Esta carpeta es la ÚNICA fuente de verdad de serpbar en la uke** (desde el 27-oct-2026).
`./deploy.sh apply` reproduce exactamente la barra de la tablet: plugin, `~/.config/omarchy/serpbar/settings.json` y
`~/.config/omarchy/shell.json`. **No se parchea nada a mano en la tablet**: el cambio se hace aquí y se despliega.
Un parche a mano se pierde en el siguiente `apply` (y `comprobar` lo delata).

> ⚠️ **Desde el 5-dic-2026 la tablet usa Omamobile, no serpbar** (`deploy/omamobile-tablet/`). Mientras esté activo
> (`omamobile-tablet status` → «ACTIVO»), **no hagas `apply` ni `revert`**: `merge-shell.py` vuelve a poner
> `USUARIO.serpbar` como barra y desactiva `omarchy.background` y `omarchy.notifications`, así que el inicio de
> `omamobile.home` se queda sin fondo y sin avisos (K9 de `docs/planes/PRUEBAS-20261205.md`). `deploy.sh` lo comprueba
> y **aborta** (sale con 3) si encuentra `~/.local/state/omamobile-tablet/prior.json`. Para volver a serpbar:
> `omamobile-tablet off` en la tablet (como `USUARIO-uke`) y luego `comprobar` + `apply`. `comprobar` sigue siendo de
> solo lectura y puede usarse. Forzar (sabiendo lo que rompe): `UKE_SERPBAR_CON_OMAMOBILE=1 ./deploy.sh apply`.

## Qué hay

| Fichero | Qué hace |
|---|---|
| `deploy.sh` | `comprobar` (solo lectura), `backup`, `apply`, `revert` y utilidades (`pkgs`, `hyprmoncfg`, `limpiar`, `menu`, `bundle`) |
| `adapt-serpbar.py` | Adapta la copia del portátil a la tablet: pasos 1a–1x (táctil, consumo, cafeína `--what=sleep`, paneles…), 1ab/1ac/1ad (carga, actualizar, barra de tareas), luego 1y y 1z |
| `parches/*.patch` | 1y: arreglos de la auditoría del 26-oct (notificaciones, sonidos, I18n, dock/lanzador, avisos QML) y las horas traducidas del 27-oct. `diff -u` sobre la copia adaptada, idempotentes |
| `serpbar-animaciones.py` | 1z: animaciones de Ajustes y botón con IPC directo (pulido-sistema 27-oct; antes vivía en `deploy/pulido-sistema/`) |
| `ajustes-tablet.json` | Ajustes propios de la tablet encima de los del portátil: idioma, dock (apagado) y sus apps, sonido de notificaciones, letra Inter, acentos Tokyo Night, widgets de escritorio. Cada bloque con su `_por_que` |
| `idiomas-extra.json` | Claves de traducción que faltan en serpbar (se rellenan, nunca se pisan) |
| `merge-shell.py` | `shell.json`: `bar` del portátil + widgets de la tablet; quita lo que no está instalado; `omarchy.notifications` y `omarchy.background` desactivados |
| `tactil-plugins.py` | Ajustes táctiles en plugins de terceros (omaplug, uke.navidrome, omafind) |

Lo que **no** se pisa en la tablet: el estado de la cafeína (`idle.manualInhibit`, `caffeineStartTime/EndTime`, lo lee
`apply` de la tablet), `idle` y lo demás de `shell.json` (de la tablet), y el estado de `~/.local/state/omarchy/serpbar`
que solo existe allí (`widgets/DSI-1`, `bluelight`, `sounds`): `apply` copia encima, no borra.

## Cómo se cambia algo

1. Cambio en el script que toca (o un `parches/NN-tema.patch` nuevo, generado con `diff -u` entre la copia adaptada y la buena).
2. `./deploy.sh comprobar`: lista lo que cambiaría en la tablet. Sin cambios pendientes debe decir «EXACTAMENTE».
3. Turno: `deploy/turno/uke-turno pedir --recurso pantalla <sesion> "serpbar: ..."` (si el dueño está usando la tablet,
   preguntar antes: `apply` reinicia la shell).
4. `./deploy.sh apply`: hace `backup` solo, genera el bundle, **valida la sintaxis de todos los QML (hoy 305) con el `qmllint` de Qt 6**
   (solo cuentan los errores `syntax`; los avisos de tipos de Quickshell no) y no toca la tablet si falla. Tras reiniciar
   la shell vigila el journal 20 s: si aparece `bar option USUARIO.serpbar failed to load` (lo que pasó el 27-oct a las
   09:25 con un `Timer {` sin cerrar en `dock/DockWindow.qml`), hace `revert` solo.
5. `./deploy.sh comprobar` otra vez, liberar el turno, commit y entrada en `docs/notas/NOTAS-OMARCHY.md`.

Si el portátil actualiza serpbar y un ancla de `adapt-serpbar.py` o un parche ya no aplica, el script **aborta** diciendo
cuál: se arregla el ancla/parche, nunca se despliega a medias.

## Barra de tareas de ventanas (`apps`, 10-nov-2026)

`qml/AppsFace.qml` (paso 1ad de `adapt-serpbar.py`, que también registra el módulo `apps` en
`BarModuleRegistry.qml`) pone un chip por ventana abierta a la derecha de los escritorios. Usa el
`WindowTracker` del plugin para la lista (eventos de Hyprland, sin poller propio); la ventana activa la
pregunta a `hyprctl -j activewindow` **una vez por evento** (WindowTracker marca `focused` mal:
`Hyprland.activeToplevel` sale `null` en Quickshell 0.3.2). No recrea los iconos al cambiar de foco
(por eso cada chip lee `focusedAddress`/`currentWs`, no lleva el foco copiado):

- **Toque**: `hl.dsp.focus({ window = "address:0x…" })` — enfoca *esa* ventana y, si está en otro
  escritorio, cambia a él. No usa `WindowTracker.focusWindow`: en Quickshell 0.3.2 `Hyprland.usingLua`
  es `false` (medido en el PC) y manda `focuswindow address:…`, que Hyprland 0.56 (config Lua) rechaza
  (`'(' expected`, medido en la tablet).
- **Mantener pulsado 700 ms**: cierra la ventana (`hl.dsp.window.close(...)`), con barra de progreso.
- **Varias ventanas de la misma app**: un chip por ventana, con su número (1, 2…) para saber cuál se
  enfoca; agrupar con contador obligaría a tocar dos veces.
- **Otros escritorios**: chips atenuados; el de la ventana activa va con el azul del tema.
- **Sin ventanas** mide 0 px (no ocupa barra). Tope de 8 chips + `+N`, priorizando el escritorio actual.

Se activa con `"apps"` en `bar.modules.left` de `ajustes-tablet.json`. El nombre de la guía va en
`idiomas-extra.json` (`guide.bar.modules.apps.name`). Para desplegar y revertir, los comandos de
siempre: `./deploy.sh comprobar && ./deploy.sh apply`, y `./deploy.sh revert` para volver al backup
que crea `apply` (restaura el estado anterior completo de la barra).
