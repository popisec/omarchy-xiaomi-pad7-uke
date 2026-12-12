# uke.tailscale: Tailscale en el inicio (6-dic-2026)

Widget de la pantalla de inicio de omamobile, a partir del widget de barra `cjkaufman.omascale`. Lo que pidió el dueño:
estado y nodo de salida, equipos del tailnet y un interruptor.

- Arriba: punto de estado, «Conectado · uke 100.64.0.3» y el interruptor. **Desconectar pide un segundo toque** (4 s): la
  tablet se administra por Tailscale, y desconectar corta el SSH (queda el RNDIS por USB).
- Nodo de salida (tocar abre la lista si hay alguno en el tailnet) y los equipos, en línea primero; **tocar uno copia su IP**.
- Todo pasa por el backend de OmaScale (`~/.config/omarchy/plugins/cjkaufman.omascale/bin/omascale status|toggle|exit-node|copy`)
  con `host.run` (una orden a la vez, una cada 2 s; hay cola). Sondea cada 15 s solo mientras se ve.
- En la tablet: `~/.config/omamobile/widgets/uke.tailscale/`, colocado en la página 1 (`w11`, 3×3 arriba a la derecha).
  Copia de `home.json` antes de tocarlo: `~/backups/home.json.antes-tailscale-20261206-*`.
- Tras cambiar el QML hace falta `omarchy-restart-shell` (turno `pantalla`): el inicio no recarga el componente en caliente.

**Permiso de operador (6-dic 15:10, autorizado por el dueño):** `tailscale set --operator=USUARIO-uke` como root;
`tailscale debug prefs` → `OperatorUser: USUARIO-uke`. Desde entonces el widget (y el OmaScale de la barra) pueden conectar,
desconectar y cambiar el nodo de salida. Comprobado con `tailscale set --exit-node-allow-lan-access=false` como USUARIO-uke (sin cambio real).
Para quitarlo: `tailscale set --operator=` como root.

**Diseño (0.2, 6-dic):** el dueño eligió la propuesta **A · Lista pulida** con un botón **«Rutas»** que abre la
constelación de la **B** (`docs/diseno/20261206-tailscale-widget/ronda1/`, artefacto (maqueta privada)).
- Lista: anillo de estado con escudo, píldora «Salida …» (menú de nodos si los hay), interruptor que al armarse pasa a
  «¿Desconectar? · N s»; equipos en línea con icono por tipo (PC, servidor, móvil, Windows) y el activo con su tráfico y ruta;
  apagados abajo con «hace N h». Tocar copia la IP.
- Rutas: la uke en el centro y una línea por equipo: **verde = directo** (con su dirección), **ámbar discontinua = por relé
  DERP**, azul = en reposo, punteada = apagado; insignia ámbar si ofrece salida; línea a «internet» directa o por el nodo de salida.
  Tocar un equipo abre su **ficha**: ruta, latencia («Medir» = `tailscale ping`), tráfico, si ofrece salida; Copiar IP, Usar como salida.
- **Límite:** Tailscale solo publica el nodo de salida de la propia uke; el de las demás máquinas no se puede ver desde aquí.
- Tipo de equipo: Tailscale no distingue servidor de PC; tabla `knownTypes` (PC-PORTATIL = servidor, USUARIO-pc01 = PC) y
  `settings.tipos` para añadir más.
- Capacidades: `commands` y `network` (el ping). Canvas que solo se repinta al cambiar los datos; sin animación continua.

**0.3 (6-dic):** cabecera **A · Mini-interruptor** (`docs/diseno/20261206-tailscale-widget/cabecera/`, artefacto
(maqueta privada)): interruptor de 54×30 (zona táctil 72×48) que es siempre la misma pieza:
armado = pista roja que se vacía y los segundos en la bola; en curso = bola en medio con un arco ámbar girando. La píldora de
salida baja a 36 px y no se esconde al armar. **Sin avisos** de lo que hace el dueño: conectar, salida y copiar van directos a
`tailscale`/`wl-copy` (el backend de OmaScale mandaba un `notify-send` en cada uno). El nodo de salida de los otros equipos no
se puede saber (informe `docs/informes/apps-escritorio/TAILSCALE-NODO-SALIDA-20261206.md`, netmap comprobado).

**0.5 (10-dic-2026, el dueño: «que ocupe menos, que sea un cuadradito»):** colocado a **1×1** en la página 1. A 1×1 es un icono
con el anillo de estado (verde conectado, rojo apagado) y «en línea/total» (󰖟 si hay nodo de salida). A 1×1 y 2×2, **tocar abre
la tarjeta entera** (lista, rutas, salida e interruptor) en una hoja sobre el inicio; se cierra con la ✕ o tocando fuera.
La hoja es otra copia de `Widget.qml` cargada con `inPopup` (no abre otra hoja).
