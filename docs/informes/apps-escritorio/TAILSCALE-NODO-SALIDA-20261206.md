# Tailscale: ¿puede la uke saber qué nodo de salida usa cada OTRO equipo del tailnet?

Fecha de consulta de todas las fuentes: **6-dic-2026**. Solo investigación (web y código fuente); no se ha tocado ningún equipo ni Tailscale.

## Resumen (respuesta corta)

- **Directamente por las vías oficiales y documentadas: no.** `tailscale status --json` solo marca `ExitNode` para la salida de la propia uke. La API de administración (`/tailnet/-/devices`) no tiene ningún campo de «salida en uso», y el panel de administración solo marca qué equipos *ofrecen* salida, no quién la usa.
- **Hay un dato sin documentar que puede cambiarlo:** desde el cliente 1.86 (capver 122, 21-jul-2025) cada cliente le cuenta a control su salida elegida en `Hostinfo.ExitNodeID`. `Hostinfo` va dentro de cada peer del netmap, así que `tailscale debug netmap` de la uke *podría* traerlo para los demás peers. **No verificado en Tailscale SaaS**: la prueba es de una línea y de solo lectura (abajo). Es una API no estable: el mantenedor de Headscale dice que ese campo «no debe considerarse salida/API estable» para el cliente ni SaaS, y Headscale lo dejó de enviar a los peers (5-nov-2026).
- **Vía fiable y barata:** que cada equipo publique su propio `ExitNodeID` (preguntar a cada equipo). Funciona bien en Linux y Windows. En Android no hay CLI, así que ahí solo queda la vía del netmap o la deducción desde el nodo de salida.
- Los *network flow logs* (pagados, no en plan gratuito) no resuelven esto de forma directa.

## 1. Estado del cliente: `status`, `debug netmap`, LocalAPI

Hallazgos del código fuente (rama `main`, leído el 6-dic-2026):

- `ipn/ipnstate/ipnstate.go`: `PeerStatus` solo tiene `ExitNode bool` («true if this is the currently selected exit node», relativo al nodo local) y `ExitNodeOption bool` («offered && approved»). `Status.ExitNodeStatus` describe la salida del nodo local. No hay nada sobre la salida de otro peer. https://raw.githubusercontent.com/tailscale/tailscale/main/ipn/ipnstate/ipnstate.go
- `ipn/prefs.go`: `ExitNodeID`, `ExitNodeIP`, `AutoExitNode` son preferencias del cliente local. https://raw.githubusercontent.com/tailscale/tailscale/main/ipn/prefs.go
- **`tailcfg/tailcfg.go`**: `Hostinfo.ExitNodeID StableNodeID` «the client's selected exit node, empty when unselected»; el historial de capacidades dice «122: 2025-07-21: Client sends Hostinfo.ExitNodeID to report which exit node it has selected, if any». Y `tailcfg.Node` contiene `Hostinfo HostinfoView` (el mismo struct que se envía a los peers: OS, hostname, servicios…). https://raw.githubusercontent.com/tailscale/tailscale/main/tailcfg/tailcfg.go
- `ipn/ipnlocal/local.go` (~l. 7213): el cliente rellena `hi.ExitNodeID` al construir el Hostinfo («tells control which exit node was selected»), salvo si la salida está sin resolver. https://raw.githubusercontent.com/tailscale/tailscale/main/ipn/ipnlocal/local.go
- `tailscale status --json` **no** vuelca el Hostinfo ajeno de esa forma (`PeerStatus` no lo trae), pero `tailscale debug netmap` imprime el netmap completo con `Peers[].Hostinfo`.
- Qué hace control (SaaS) con ese campo para los peers: **sin documentar**. Evidencia indirecta: en Headscale (que imita a control) el campo sí llegaba a los peers en un envío completo del netmap, pero no se actualizaba con el cambio; issue #3643 (1-nov-2026, cerrado el 5-nov-2026 con «pin ExitNodeID as not peer-visible»; el mantenedor lo declara no estable). https://github.com/juanfont/headscale/issues/3643 y https://github.com/juanfont/headscale/pull/3654. Otro proyecto lo usa en el servidor (slopscale PR #32): https://github.com/aislopware/slopscale/pull/32.

**Prueba de solo lectura, desde la uke (a ejecutar por el dueño, no se hizo):**

```
tailscale debug netmap | jq '.Peers[] | {n: .Name, exit: .Hostinfo.ExitNodeID}'
```

Si aparece un `exit` no vacío para un peer que sabes que usa salida, hay chivato directo. Si sale vacío o ausente para todos, la vía queda descartada en SaaS. Además, aunque salga, **puede ir desfasado** (según el caso de Headscale, los cambios pueden no propagarse hasta un netmap completo), y puede desaparecer en cualquier actualización. `StableNodeID` hay que casarlo con `.StableID` de los peers.

Coste: nada. En la uke: un `tailscale debug netmap` por ciclo de refresco (es pesado, con todo el netmap; usarlo con tope de frecuencia, p. ej. cada 30–60 s o por evento con `tailscale debug watch-ipn`). Con usuario operador funciona si la LocalAPI deja leer; si `debug` pide root, sería un servicio aparte.

## 2. API de administración (api.tailscale.com)

- Lista de campos del dispositivo (según el cliente Go oficial `tailscale-client-go-v2/devices.go`, leído 6-dic-2026): `addresses, name, id, nodeId, authorized, user, tags, keyExpiryDisabled, blocksIncomingConnections, clientVersion, created, expires, hostname, isEphemeral, isExternal, connectedToControl, lastSeen, machineKey, nodeKey, os, tailnetLockError/Key, updateAvailable, postureIdentity, sshEnabled, advertisedRoutes, enabledRoutes, clientConnectivity (endpoints, derp, latency, clientSupports), distro`. **Ninguno es la salida en uso.** `advertisedRoutes/enabledRoutes` con `0.0.0.0/0` solo dicen quién *ofrece* salida (equivale a `ExitNodeOption`). https://raw.githubusercontent.com/tailscale/tailscale-client-go-v2/main/devices.go
- No pude leer la referencia web oficial (https://tailscale.com/api es JS y la página vuelve vacía), así que **«ningún campo nuevo desde esa versión» queda sin confirmar en la doc oficial**. El changelog y los docs de exit nodes (https://tailscale.com/changelog, https://tailscale.com/docs/features/exit-nodes) no mencionan una columna o campo de «salida en uso» (búsquedas del 6-dic-2026).
- Permisos: clave de API (caduca ≤ 90 días) o cliente OAuth con scope de solo lectura de dispositivos (`devices:core:read`). Está disponible en el plan gratuito (la API de dispositivos no es de pago), pero habría que **crear una clave**, lo que no se ha hecho. El token se pondría en la uke (secreto) o en un servicio intermedio (PC-PORTATIL).
- Viabilidad para este fin: **no**, salvo que Tailscale añada el campo.

## 3. Deducirlo

a) **Desde el nodo de salida.** Solo sirve si el tailnet tiene uno (PC-PORTATIL u otro) y aporta «este peer manda tráfico de internet por mí», no «qué salida usa». Opciones en el nodo de salida (Linux, ssh como USUARIO; coste: lectura, sin cambios):
- `conntrack -L` / `ss`/`nft` filtrando por origen `100.64.0.0/10` y destino fuera de `100.64.0.0/10`: da los peers con flujos de salida activos ahora mismo.
- `tailscale status --json` en la salida: `RxBytes/TxBytes` por peer, pero mezcla tráfico a la propia máquina y de salida.
- Limitación: no distingue «usa mi salida en reposo» de «ahora no hay flujos»; y hay que repetirlo en cada nodo ofrecedor. Para 1–2 salidas es asumible.

b) **IP pública de cada equipo**: exige ejecutar algo en cada equipo (`curl ifconfig.me`), con lo que es más complicado que preguntar directamente `ExitNodeID`; y los móviles caen en el mismo problema.

c) **Desde la uke** con `RxBytes/TxBytes/Active` de peers: solo ve el tráfico propio hacia ese peer; no sirve.

## 4. Preguntar a cada equipo

La salida elegida es preferencia local, así que el origen fiable es cada cliente:

| Equipo | Cómo leerlo | Notas |
|---|---|---|
| Linux (USUARIO-pc01, PC-PORTATIL) | `tailscale debug prefs` → `ExitNodeID`/`ExitNodeIP`/`AutoExitNode`; o `tailscale status --json` → `ExitNodeStatus` (null si no hay) | Por ssh (PC-PORTATIL: `USUARIO@100.64.0.120`) o con un pequeño timer. Solo lectura. |
| Windows | CLI `tailscale.exe status --json` / `debug prefs` en PowerShell (https://tailscale.com/docs/reference/tailscale-cli, consulta 6-dic-2026) | Habría que tener SSH o un agente en el PC Windows. |
| Android | **Sin CLI** (los docs lo dicen). La LocalAPI está en el propio móvil y no hay acceso de terceros documentado (hilo del foro: https://forum.tailscale.com/t/how-to-discover-other-tailscale-devices-on-android-and-ios/1139) | La vía realista aquí es la 1 (netmap) o la 3a (desde el nodo de salida). Alternativa: Termux no puede hablar con la app de Tailscale. |

Mecanismos para que los equipos publiquen su estado y lo recoja la uke, de menos a más trabajo:
1. **Pull por ssh** desde la uke (o desde PC-PORTATIL) cada N s: simple, usa claves que ya existen; requiere ssh con ACL entre equipos.
2. **Push**: un script/timer por equipo que escribe `{host, exitNodeId, ts}` en un fichero servido con `tailscale serve` o en Syncthing/Nextcloud; la uke lo lee. Con `tailscale serve` el equipo expone un JSON en `https://tailnet-ejemplo.ts.net/…` solo para el tailnet.
3. **Taildrop** (`tailscale file cp`): posible, pero mete ficheros en la bandeja del receptor y es incómodo para estado periódico.
4. Para los móviles: solo si el usuario acepta un cliente adicional (p. ej. una automatización) que lea la salida desde la app; no existe vía limpia.

## 5. Network flow logs y logs de auditoría

- **Flow logs**: planes **Premium y Enterprise** (no en Personal/gratuito); 30 días de retención; API `/api/v2/tailnet/{tailnet}/logging/network` con scope `logs:network:read`, o streaming a SIEM; no hay visor en la consola. Registran el tráfico de salida («exitTraffic») agregado por nodo; el destino público solo si se activa Destination Logging. Sirven para saber qué nodo origen manda tráfico de salida, no para saber «qué salida elige». Inviable en plan gratuito. https://tailscale.com/docs/features/logging/network-flow-logs , https://tailscale.com/pricing (consulta 6-dic-2026).
- **Logs de configuración/auditoría**: registran cambios de admin (ACL, aprobación de rutas…), no la selección de salida de un cliente (preferencia local). No encontré evidencia de lo contrario (búsqueda 6-dic-2026), así que no lo doy por posible.

## Recomendación

1. **Probar primero la vía 1** (netmap, un comando de solo lectura en la uke). Si `Hostinfo.ExitNodeID` viene poblado y actualiza razonablemente, es la única opción que cubre también los móviles Android sin instalar nada. Hay que tratarla como **best-effort**: marcar el widget «según el netmap, puede ir desfasado» y degradar con gracia si desaparece.
2. **Si no viene o va desfasado:** vía 4 (preguntar a cada equipo) para los Linux y el Windows, más vía 3a (conntrack en PC-PORTATIL) para saber quién *usa realmente* una salida alojada allí; los móviles Android quedarían como «desconocido» salvo que la 3a los vea.
3. No merece la pena ni la API de administración (no tiene el dato) ni flow logs (de pago).

Qué exige en la uke: `jq` y acceso de lectura a `debug netmap` (puede pedir root o ser operador); mapear `StableNodeID` → nombre usando `Peer[].ID`; un tope de frecuencia. En cada equipo (vía 4): un timer o acceso ssh de solo lectura; claves y ACL a decidir por el dueño.

## Fuentes (consultadas el 6-dic-2026)

- https://raw.githubusercontent.com/tailscale/tailscale/main/tailcfg/tailcfg.go (Hostinfo.ExitNodeID, capver 122)
- https://raw.githubusercontent.com/tailscale/tailscale/main/ipn/ipnstate/ipnstate.go
- https://raw.githubusercontent.com/tailscale/tailscale/main/ipn/prefs.go
- https://raw.githubusercontent.com/tailscale/tailscale/main/ipn/ipnlocal/local.go
- https://raw.githubusercontent.com/tailscale/tailscale-client-go-v2/main/devices.go
- https://github.com/juanfont/headscale/issues/3643 y https://github.com/juanfont/headscale/pull/3654
- https://github.com/aislopware/slopscale/pull/32
- https://tailscale.com/docs/features/logging/network-flow-logs
- https://tailscale.com/docs/features/exit-nodes , https://tailscale.com/changelog , https://tailscale.com/docs/reference/tailscale-cli
- https://forum.tailscale.com/t/how-to-discover-other-tailscale-devices-on-android-and-ios/1139

## Comprobación en la uke (6-dic-2026, ~15:45, solo lectura)

`tailscale debug netmap | jq '.Peers[]|{n:.Name,os:.Hostinfo.OS,e:.Hostinfo.ExitNodeID,v:.Hostinfo.IPNVersion}'` como root en la uke:
los 10 peers traen `ExitNodeID: null` y también `IPNVersion: null` (Tailscale SaaS recorta el `Hostinfo` de los peers y solo deja
datos como `OS`). **La vía del netmap queda descartada**: desde la uke no se puede saber el nodo de salida de otros equipos.
Queda preguntárselo a cada equipo (ssh a los Linux/Windows) o deducirlo en el nodo de salida (`conntrack`), si algún día lo hay.
