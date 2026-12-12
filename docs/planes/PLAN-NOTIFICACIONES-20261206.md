# Plan: centro de avisos propio de la uke (camino C) — 6-dic-2026

Decisión del dueño (6-dic): **camino C**, «el centro propio en Quickshell», inspirado en end-4/caelestia (tarjetas
grandes, miniaturas, música en el panel). Antecedentes y alternativas: `docs/informes/notificaciones/ALTERNATIVAS-20261206.md`.
Orden pedido: primero la base técnica, luego un catálogo de avisos típicos con maquetas para que el dueño proponga
cambios; **el diseño visual no se fija hasta que responda** (la base usa un estilo provisional).

## 1. Cómo se engancha (hallazgos en el código de Omarchy 4.6.0 de la tablet, leído el 6-dic)

- `omarchy.notifications` 2.0.0 es un plugin `service` (`/usr/share/omarchy/shell/plugins/notifications/Service.qml`,
  `NotificationServer` de Quickshell). Solo un proceso puede tener `org.freedesktop.Notifications`.
- El shell de Omarchy admite **clones**: un plugin de usuario con `"omarchy": {"clonedFrom": "omarchy.notifications"}` en
  su `manifest.json`. `PluginRegistry.setEnabled(clon, true)` mete el clon en `plugins[]`, pone el original en
  `disabledPlugins[]` y lo apunta en `cloneSourceRestores`; `setEnabled(clon, false)` lo restaura
  (`services/PluginRegistry.qml` 441–600). `resolveEnabledId("omarchy.notifications")` devuelve entonces el clon, así que
  **todo lo que nombraba al original le llega al nuestro**: el proxy de DND que usa la barra (`firstPartyServiceFor`,
  `shell.qml` 498–538), los atajos `notifications.*` (`ipcShortcutServices`, `shell.qml` ~1795) y el IPC.
- Interruptor de un paso: `omarchy-shell shell setPluginEnabled uke.avisos true|false` (IPC `shell`, `shell.qml` 2052).
- omamobile no habla con el servicio por API: el panel (`omamobile.quicksettings`) **lee** `~/.local/state/omarchy/
  notifications/{live,history}.json` y llama por IPC a `notifications forget <key>`, `dismissAll`, `clear`, `setDnd`,
  `isDnd`; la barra cuenta los no leídos de `history.json` y lee el DND por el proxy. Omarchy 4.6.0 **no tiene** `forget`
  ni `clear` (el parche 0019 de omamobile era para 4.5): hoy deslizar una fila del panel no borra nada de verdad.

## 2. Diseño del plugin `uke.avisos` 0.1.0

Código: `capas/3-escritorio/shell/uke-avisos/` (README allí). En la tablet: `~/.config/omarchy/plugins/uke.avisos/`.

| Pieza | Qué hace |
|---|---|
| `manifest.json` | `service`, `keepLoaded`, clon de `omarchy.notifications` |
| `Service.qml` | `NotificationServer` (acciones, imágenes, markup, persistencia, **`inlineReplySupported`**) creado 1,5 s después de cargar (que el original suelte el nombre D-Bus); modelo de tarjetas; reglas por app; DND; ficheros; IPC |
| `Popups.qml` | Una capa `uke-avisos` arriba a la derecha de la pantalla con foco, **solo mientras hay tarjetas** (`LazyLoader`): sin tarjetas no hay superficie que componer |
| `Card.qml` | La tarjeta: icono/avatar 48 px, app · hace X, título, cuerpo (3 líneas, «Ver más»), imagen grande si es apaisada, barra de progreso, botones de 44 px, campo de respuesta, menú de pulsación larga |
| `Model.js` | Funciones puras (duraciones, progreso, deslizar, «hace X», reglas, silencios, lista agrupada). Pruebas: `pruebas/model.test.js` (node) |
| `omarchy/*.js` | `Store`, `Security`, `Markup`, `Detect`, `Delivery`, `Icons` de Omarchy 4.6.0 **sin cambios** (MIT). Mismo formato de ficheros, misma detección de códigos y enlaces, mismas reglas de DND |

Lo que se conserva del original: historial (mismos `live/history/quiet.json`, retención 24 h/100), no molestar compartido
con la barra, códigos de verificación (botón «Copiar 482913», `wl-copy --sensitive`, el historial los guarda redactados),
pantalla completa = callado, `omarchy-notification-send` (`omarchy-exec-argv`, `omarchy-actions`, glifos), los métodos IPC
del original (`ping isDnd toggleDnd setDnd act dismissOne dismissAll invokeLast invokeAction dismiss count probe…`).

Lo nuevo:
- **Táctil**: deslizar a cualquier lado (35 % del ancho o un lanzamiento) descarta; tocar abre (acción `default` → ventana
  del emisor por pid → web del origen → enlace → `omarchy-hyprland-focus-app`); **pulsación larga** (0,5 s) = opciones:
  silenciar la app 1 h, no molestar, copiar texto, cerrar. El reloj de caducidad se para con el dedo encima.
- **Respuesta en línea**: botón «Responder» → campo de texto, la capa pide teclado (`OnDemand` solo mientras se escribe) y se
  abre el OSK (`omarchy-shell -q omarkyy.tablet show`); Enviar → `sendInlineReply`.
- **Progreso** por el hint `value` (0–100), actualizado en sitio con `replaces_id` (`notify-send -r`).
- **Imágenes**: `image-data`/`image-path`/`-i` en el hueco del icono; si es una imagen apaisada ≥ 200 px se enseña grande
  debajo (capturas, carátulas).
- **Agrupado** en pantalla: un aviso nuevo de la misma app funde los anteriores en él (insignia «+N»); máximo 3 tarjetas (decisión del dueño, 6-dic; ver `docs/diseno/20261206-avisos/DECISIONES-ronda1.md`).
- **Reglas por app** en `~/.config/uke-avisos/reglas.json` (`emergente`, `historial`, `duracion`, `saltaNoMolestar`;
  idea de Noctalia) y silencios temporales en `~/.local/state/uke-avisos/silencios.json`.
- **IPC nuevo** (target `notifications`): `forget <key>` y `clear` (los que ya llama el panel de omamobile), `list` (JSON
  agrupado por app: la API viva que le faltaba al panel), `reply <key> <texto>`, `action <key> <n>`, `tap <key>`,
  `mute <app> <min>`, `backend`.
- **GPU (Adreno 732)**: sin sombras, sin `MultiEffect`, sin `layer.enabled`; imágenes decodificadas al tamaño de pantalla;
  animaciones solo de x/opacidad/alto (≈200 ms) y la ventana desaparece al vaciarse.

## 3. Volver atrás (un paso)

```bash
uke-avisos off        # en la tablet, como USUARIO-uke  (= omarchy-shell shell setPluginEnabled uke.avisos false)
```
Desde el PC: `capas/3-escritorio/shell/uke-avisos/deploy.sh off`. El historial se conserva (mismos ficheros).

## 4. Fases

1. **Base técnica (este turno, 6-dic)**: plugin 0.1.0, interruptor, pruebas con `notify-send`/`gdbus` y el dedo simulado
   (`capas/3-escritorio/teclado-y-gestos/escritorio-tactil/mt-inject.py`). Resultado en la sección 6.
2. **Catálogo y maquetas** para el dueño (6-dic, ronda 1): (maqueta privada) — 13 maquetas con
   campo de nota (db del artefacto, colección `notas`); fragmentos en `docs/diseno/20261206-avisos/ronda1/`. Sin fijar el estilo.
3. Tras la respuesta del dueño: estilo definitivo; **panel propio** (grupos plegables por app, acciones y respuesta en las
   filas, tarjeta de música MPRIS arriba) dentro del shade de omamobile usando `notifications list` en vez de leer ficheros
   (cambio en `omamobile.quicksettings`, coordinado con la sesión omamobile-arreglos); sonido/vibración por categoría
   (`canberra-gtk-play`, ya instalado) con regla por app; avisos en la pantalla de bloqueo.
4. Pendiente de medir: RAM/CPU del plugin frente al original (`/proc/<qs>/status` antes/después, 20 avisos seguidos).

## 5. Riesgos

- Una actualización de Omarchy que cambie `Store.js` o el formato de los ficheros: vendemos la copia de 4.6.0, así que
  seguimos escribiendo el formato de 4.6.0; el panel de omamobile lee ese mismo. El hook post-update de omamobile avisa si
  un plugin deja de cargar.
- Si el original no suelta el nombre D-Bus a tiempo, nuestro servidor no registra. `GetServerInformation` responde
  «quickshell» con los dos, así que se comprueba con `omarchy-shell notifications backend` y con `GetCapabilities`
  (el nuestro anuncia `inline-reply`). Remedio: `uke-avisos off && uke-avisos on`. En las pruebas no pasó nunca.
- Las bibliotecas `.pragma library` (Model.js y omarchy/*.js) **no se recargan en caliente**: el motor QML las guarda en
  caché. Tras cambiar un `.js` hace falta `omarchy-restart-shell` (turno `pantalla`); los `.qml` sí se recargan solos.
- La respuesta en línea depende de que la app la ofrezca (acción `inline-reply`): Fractal/Matrix lo hace en GNOME, sin
  comprobar aquí.

## 6. Resultado de las pruebas en la tablet (6-dic, 13:57–14:06, turno `pantalla`, sin reiniciar la tablet)

Instalado con `deploy.sh instalar` y activado con `deploy.sh on`. Dedo simulado: `mt-inject.py` (copiado a `/tmp` de la
tablet; `path:` para deslizar y para mantener, `tap1:` para tocar). Capturas con `grim -s 1` (1600×1068 lógicos).

| Prueba | Cómo | Resultado |
|---|---|---|
| Cambio de dueño de los avisos | `uke-avisos on` | `shell.json`: `omarchy.notifications` en `disabledPlugins`, `cloneSourceRestores: ["uke.avisos"]`; `notifications backend` → `uke.avisos 0.1.0`; `GetCapabilities` añade `inline-reply`. Sin errores en el log del shell |
| Vuelta atrás | `uke-avisos off` y luego `on` | Un paso cada uno: vuelve el original (6 capacidades, sin `backend`) y su `notify-send` sale; `on` lo devuelve al nuestro |
| Arranque en frío | `omarchy-restart-shell` | El plugin sube y registra el servidor solo (con el retraso de 1,5 s) |
| Tarjetas | `prueba simple accion` | Se ven arriba a la derecha bajo la barra; icono de la app por la entrada de escritorio (Fractal) o la inicial |
| Deslizar | `path:` de 2300 a 3150 px | Tarjeta fuera; historial `closed_reason: dismissed` |
| Botón de acción | `notify-send -A … -w` + toque en «Más tarde» | El emisor recibe `luego`; la tarjeta se cierra |
| Pulsación larga | 45 puntos iguales (~1,6 s) | Se abre el menú (Silenciar Telegram 1 h / No molestar / Copiar texto / Cerrar) |
| Silenciar app | toque en «Silenciar Telegram 1 h» y otro aviso | `silencios.json` con la hora; el aviso no sale y va al historial como `silenced`; `notifications mute Telegram 0` lo quita |
| Respuesta en línea | `gdbus` Notify con acción `inline-reply` → toque en «Responder» → `wtype` → toque en «Enviar» | Se abre el teclado de la uke, el texto entra y D-Bus emite `NotificationReplied(10, 'Vale, nos vemos alli')` |
| Progreso | `notify-send -p -h int:value:N` + `-r` | Barra que avanza en la misma tarjeta (70 % en la captura) y «Descarga terminada» al final |
| Imagen | `notify-send -i captura.png` | Captura apaisada a todo el ancho de la tarjeta |
| Crítico | `-u critical` | Borde rojo, `duration 0` (no caduca) |
| Agrupado | 3 de Telegram seguidas | Una tarjeta con «+2» (`stack: 3`) |
| Código | «Tu código es 482913» | Botón «Copiar 482913», `wl-copy --sensitive`, historial «Verification notification / [redacted]» |
| No molestar | `notifications setDnd on` | `quiet.json {"dnd":true}`, el aviso no sale; el indicador de la barra de omamobile **no se comprobó a ojo** |
| Panel de omamobile | contador de la barra | La barra cuenta los nuevos (lee `history.json`); `forget <key>` borra la entrada (antes no existía en 4.6.0) |
| `list` | `notifications list` | JSON agrupado por app |
| Consumo | `ps` del quickshell tras reiniciar | RSS 394 MB (el informe medía ~400 MB con el original); falta la medida limpia con/sin (fase 4) |

Fallos encontrados y arreglados en la prueba:
1. **La respuesta no recibía el texto**: la capa pasaba a `OnDemand` después del toque y el foco no llegaba. Ahora es
   `Exclusive` solo mientras se responde.
2. **Una tarjeta podía quedarse «respondiendo» para siempre** (y con el teclado en exclusiva). Ahora solo una responde a
   la vez y 60 s sin escribir la cancelan.
3. **Los códigos en español no se detectaban** (`Detect.js` de Omarchy solo tiene palabras en inglés). Se añadieron
   «código, verificación, clave, un solo uso, confirmación» (único cambio sobre el original); «pedido 482913» sigue sin
   detectarse.

Los 20 avisos de prueba se borraron del historial con `forget` al acabar.
