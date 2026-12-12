# uke-avisos: el centro de avisos propio de la uke (camino C)

**Qué es.** Un plugin de Quickshell (`uke.avisos`) que hace de servidor `org.freedesktop.Notifications` en lugar de
`omarchy.notifications`, pensado para el dedo: deslizar para descartar, pulsación larga para opciones, responder con el
teclado en pantalla, progreso, imágenes grandes, agrupado y reglas por app. El dueño eligió este camino el 6-dic-2026;
plan, decisiones y resultados de las pruebas en `docs/planes/PLAN-NOTIFICACIONES-20261206.md`.

**Por qué esta carpeta.** Va en `capas/3-escritorio/shell/` porque es una pieza del shell (como `omamobile-tablet`,
`serpbar-tablet` o `uke-omarchy`), y aparte de esas porque no es un parche a Omarchy (eso es `uke-omarchy/parches`) ni
parte de la capa omamobile (que es un port de terceros y la trabaja otra sesión): es un plugin propio que sustituye a uno
de Omarchy y que omamobile usa sin saberlo. Si mañana se vuelve a serpbar, sigue valiendo.

## Qué hay

| Ruta | En la tablet | Qué es |
|---|---|---|
| `plugin/` | `~/.config/omarchy/plugins/uke.avisos/` | El plugin: `Service.qml`, `Popups.qml`, `Card.qml`, `Model.js`, `manifest.json` |
| `plugin/omarchy/` | (dentro del plugin) | `Store/Security/Markup/Detect/Delivery/Icons.js` de Omarchy 4.6.0 sin cambios (MIT, © Omarchy; el motor empezó como Omapager de Neil Jagdish Patel, MIT) |
| `bin/uke-avisos` | `~/.local/bin/uke-avisos` | Interruptor `status | on | off | prueba [casos]` |
| `deploy.sh` | — | Desde el PC: `estado`, `comprobar` (solo lectura), `instalar`, `on`, `off`, `prueba` (turno `pantalla`) |
| `plugin/Reglas.js` | (dentro del plugin) | Reglas por app (aparte de `Model.js` porque las bibliotecas `.pragma` no se recargan sin reiniciar el shell) |
| `config/reglas.json` | `~/.config/uke-avisos/reglas.json` | Reglas por defecto del diseño final; `deploy.sh reglas` solo lo copia si allí no hay ninguno |
| `vigia/uke-avisos-vigia` (+ `.service`) | `~/.local/bin/` + `~/.config/systemd/user/` | El vigía: batería (una fila), Bluetooth, red, Tailscale y disco; cada minuto, solo avisa al cambiar o fallar |
| `pruebas/model.test.js` | — | `node pruebas/model.test.js` |

## Cómo encaja con Omarchy y omamobile

- El manifest se declara **clon** de `omarchy.notifications` (`"omarchy": {"clonedFrom": …}`). Al activarlo, el shell pone
  el original en `disabledPlugins` y, al desactivarlo, lo restaura. Todo lo que nombraba al original (el DND de la barra,
  los atajos de teclado `notifications.*`, el IPC `notifications`) llega a este.
- Escribe **los mismos ficheros** que el original (`~/.local/state/omarchy/notifications/{live,history,quiet}.json`) con el
  `Store.js` de Omarchy: el panel de avisos de omamobile y el contador de la barra siguen funcionando sin cambios, y
  volver al original conserva el historial.
- Añade al IPC `forget` y `clear` (el panel de omamobile ya los llamaba; Omarchy 4.6.0 no los tiene) y `list` (JSON
  agrupado por app), `reply`, `action`, `tap`, `mute`, `backend`.
- Estado propio: reglas en `~/.config/uke-avisos/reglas.json` (ejemplo abajo), silencios temporales en
  `~/.local/state/uke-avisos/silencios.json`.

```json
{ "apps": { "Telegram": { "emergente": true, "historial": true, "duracion": 6000, "saltaNoMolestar": false },
            "Steam":    { "emergente": false } } }
```

Desde la 0.2 (10-dic): `"unaFila": true` hace que todos los avisos de esa app sean una misma tarjeta y una misma fila del
panel (la batería del vigía: baja → crítica → cargando), y `"callar": ["expresión", …]` tira sin historial los avisos cuyo
título casa (sin distinguir mayúsculas): así se calla el «¡Hora de recargar!» de Omarchy, que ya da el vigía.

## Pila, «+N más» y códigos (0.2, diseño final)

- La nueva va completa; las de debajo, **compactas** (título + 1 línea, sin botones ni imagen). Un código o un crítico, siempre completos.
- Lo que ya no cabe en la pila de 3 se cuenta en la píldora **«+N más»**: al tocarla abre el panel de avisos de omamobile
  (`omarchy-shell shell summon omamobile.quicksettings`) y quita la pila. Por IPC: `notifications more`.
- Un código se ve grande en la tarjeta; «Copiar» pasa a **«Copiado ✓»** en verde y la tarjeta se va sola al segundo.
- Con una app a pantalla completa lo crítico sí sale (con No molestar, no, salvo la regla `saltaNoMolestar`).

## El vigía (`uke-avisos-vigia`)

Servicio de usuario (`deploy.sh vigia`, turno `sistema`; `deploy.sh vigia off` lo para). Cada 60 s mira `/sys/class/power_supply`,
`bluetoothctl`, `nmcli`, `tailscale status --json` y `statvfs`, y avisa solo de cambios y fallos, nunca de lo que hace el dueño a
propósito: apagar el Wi-Fi o Tailscale (estado `Stopped`) no avisa. Estado en `~/.local/state/uke-avisos/vigia.json`.
`uke-avisos-vigia --una-vez --seco` imprime lo que avisaría sin mandarlo; `--prueba-bateria baja|critica` manda ese aviso ya.
Los de batería baja/crítica llevan el botón **«Modo ahorro»** (`uke-perfil set ahorro`, como el selector de los ajustes
rápidos), mandados con `omarchy-notification-send --action` (uke.avisos convierte esa acción en botón); si el perfil ya es
ahorro, sin botón. El panel de avisos de omamobile lee `notifications list` (que desde el 10-dic lleva `glyph` y `execArgv`).

## Usar

```bash
# desde el PC (turno pantalla: herramientas/turno/uke-turno pedir --recurso pantalla <sesion> "…")
capas/3-escritorio/shell/uke-avisos/deploy.sh instalar
capas/3-escritorio/shell/uke-avisos/deploy.sh on
capas/3-escritorio/shell/uke-avisos/deploy.sh prueba simple accion respuesta progreso imagen critico codigo grupo
capas/3-escritorio/shell/uke-avisos/deploy.sh off      # vuelta al de Omarchy, un paso
capas/3-escritorio/shell/uke-avisos/deploy.sh reglas   # reglas por defecto, si no hay
capas/3-escritorio/shell/uke-avisos/deploy.sh vigia    # turno sistema
```

En la tablet, como `USUARIO-uke`: `uke-avisos status|on|off|prueba`. Comprobar quién tiene los avisos:
`omarchy-shell notifications backend` (el nuestro responde `uke.avisos 0.2.0`; el de Omarchy no tiene ese método).

## Estilo

**Provisional.** La forma (tarjeta grande de esquinas 22 px, icono 48 px, botones de 44 px, sin sombras) sale de las
maquetas del camino C; los colores son los del tema de Omarchy (`Color.notifications.*`). El diseño final lo decide el
dueño sobre el catálogo de maquetas (artefacto enlazado en el plan, sección 4).

**Ojo al actualizar el plugin:** el shell guarda en caché el QML del plugin; ni `uke-avisos off/on` lo recarga
(comprobado el 10-dic: seguía respondiendo 0.1.0). Hace falta `omarchy-restart-shell` (turno `pantalla`).

**0.2.1 (10-dic-2026):** los emisores anónimos (`omarchy-notification-send`, `notify-send`) salen como **«Sistema»** y, sin imagen,
el cuadro del icono va del color de la app (misma paleta que el panel de omamobile; `Sistema` naranja, `Tutor` morado, `Grabación` rojo…).
