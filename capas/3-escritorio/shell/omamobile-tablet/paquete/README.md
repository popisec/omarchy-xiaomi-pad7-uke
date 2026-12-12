# omamobile-port: UI móvil de Omamobile para tu Omarchy 4.5 (Xiaomi Pad)

Plugins de [derekross/omamobile](https://github.com/derekross/omamobile) (MIT), copiados **sin modificar**
(commit en `UPSTREAM-COMMIT.txt`). Son los originales, no los parcheados de Omdroid: tu Omarchy es
nativo (4.5.0-3, con systemd), así que no necesitan los arreglos de proot.

## Qué incluye

| Plugin | Qué ves |
|---|---|
| `omamobile.back` | Deslizar desde el borde izquierdo/derecho = atrás (Escape a la ventana enfocada) |
| `omamobile.launcher` | Píldora inferior: swipe arriba = inicio / cajón de apps; arriba y mantener = recientes |
| `omamobile.switcher` | Recientes como tarjetas; flick arriba cierra |
| `omamobile.quicksettings` | Hoja que baja: tiles, brillo, volumen, notificaciones, música, Wi‑Fi/Bluetooth |
| `omamobile.bar` | (opcional) barra de estado de 44 px que sustituye a tu `USUARIO.serpbar` |

`bin/`: `omamobile-launch` y `omamobile-home` (reales), `omamobile-screenrecord` (real, usa `gpu-screen-recorder` por el portal desde el 10-dic-2026; antes `wf-recorder`, que deja sesiones de captura colgadas en Hyprland 0.57.2), `omamobile-share-picker` (contesta al portal la pantalla que pide el botón Grabar, sin diálogo; `omamobile-tablet on` lo pone en `~/.config/hypr/xdph.conf`),
y stubs vacíos para modem/llamadas (`cell-watch`, `call-watch`, `browser-setup`).

Verificado contra tu máquina: las APIs de `qs.Commons` (`Style`, `Border`, `Color`) que usan los
plugins existen en tu `/usr/share/omarchy/shell`, y tienes las herramientas (`wtype`, `jq`, `nmcli`,
`bluetoothctl`, `brightnessctl`, `powerprofilesctl`, `wpctl`, `playerctl`, `uwsm-app`).
**No lo he ejecutado en el shell**: todo esto sigue sin probar.

## Interruptor

```bash
omamobile-tablet status          # qué está activo
omamobile-tablet on --dry-run    # enseña qué haría
omamobile-tablet on              # activa
omamobile-tablet off             # deshace exactamente lo que hizo `on`
```

`try.sh` y `revert.sh` se han retirado: la prueba anterior la ha adoptado el interruptor
(`~/.local/state/omamobile-tablet/prior.json`). Plan completo en `PLAN-MIGRACION.md`.
Copia de seguridad previa: `~/omamobile-backups/antes-omamobile-*.tar.gz`.
Referencias de upstream y Omdroid en `vendor/` (las copias de /tmp se pierden al reiniciar).

## Avisos antes de probar

- **Conflictos probables con lo tuyo:** `uke.launcher` (cajón) y `omamobile.launcher` hacen lo mismo; el
  dock de Omamobile reserva espacio abajo. Pruébalos uno a uno si se pisan. `omarkyy.tablet` (teclado)
  no choca: Omamobile solo llama a un teclado externo.
- **Modelo "una app por workspace":** `omamobile-launch` abre cada app en su propio workspace y "inicio"
  es `focus workspace empty`. En el original va con reglas de Hyprland (`hypr/phone.lua`: ventanas
  maximizadas, sin gaps). **No las apliqué**, para no cambiar tu escritorio; sin ellas las apps no
  salen a pantalla completa. Mira `omamobile-shell/hypr/phone.lua` del repo original si las quieres.
- Sin voz, teclado en pantalla ni pantalla de inicio con widgets (plugins `voice`, `keyboard`, `home`):
  no están incluidos.
- Los gestos de borde usan zonas de 14 px: en un tablet con funda o marco grueso puede costar acertar.

## Cómo añadir lo vuestro

- Los plugins son QML puros con `manifest.json`; `Launcher.qml` (cuadrícula, búsqueda) y `LauncherModel.js`
  son el sitio para enchufar vuestro lanzador/atajos.
- Gestos: `HomeSwipe` en `Launcher.qml` (umbrales −24 px, −120 px y 350 ms) y `BackModel.js`.
- Si vuestro código vive en `uke.launcher`, lo más limpio es dejarlo como plugin aparte y que
  `omamobile.launcher` solo ponga la píldora y los gestos.

## Dónde está esto

`~/.local/share/omamobile-tablet/` (permanente). El interruptor está enlazado en `~/.local/bin/omamobile-tablet`.
