# Nextcloud sin ventana: nextcloudcmd + timer (26-oct-2026)

El dueño no quiere la ventana del cliente gráfico; solo que `~/Nextcloud` se sincronice y abrirlo con su gestor de archivos.
Mismo motor y mismo journal (`.sync_41619dc8c477.db`) que el cliente oficial, sin interfaz ni icono.

| Fichero | Va a |
|---|---|
| `uke-nextcloud-sync` | `/usr/local/bin/` (no hace nada si el cliente gráfico está abierto o falta `~/.netrc`) |
| `uke-nextcloud-sync.service` / `.timer` | `~omarchy/.config/systemd/user/` (cada 10 min desde que acaba la pasada anterior; 3 min hasta el 28-oct) |
| `com.nextcloudgmbh.Nextcloud.service` | `~omarchy/.local/share/dbus-1/services/` (anula la activación por D-Bus que relanzaba el cliente gráfico) |

- **Credencial:** `~omarchy/.netrc` (600) con la app-password `tablet-uke` (la del vault «Nextcloud tablet uke»; copiada del llavero
  sin mostrarla). Nunca en git.
- **Cliente gráfico:** el paquete `nextcloud-client` sigue instalado. Se ha quitado del autoarranque (`nextcloud-desktop.service` deshabilitado,
  `~/.config/autostart/Nextcloud.desktop` → `.Nextcloud.desktop.off-nextcloudcmd`) y de la activación por D-Bus.
- **Proxy:** no hace falta (TUN de Tailscale desde v7). Si hiciera falta, pon `NC_HTTPPROXY=http://127.0.0.1:1055` en `~/.config/uke-nextcloud-sync.env`.
- `deploy.sh apply|status|revert` (`revert` devuelve el cliente gráfico tal como estaba). Antes, pide turno de sistema.

## 26-oct: avisos, unificación de ~/Notas y limpieza
- `uke-nextcloud-sync` avisa de las copias en conflicto nuevas y de 3 fallos seguidos (`NC_FALLOS_AVISO`). Estado en `~/.local/state/uke-nextcloud-sync/`.
- `unificar-notas.sh apply|revert`: `~/Notas` → enlace a `~/Nextcloud/Carpeta-sync`; notas-sync deshabilitado; overrides de los `.desktop`.
- `limpiar-marcadores.sh simular|borrar`: borra del servidor los marcadores `*.nextcloud` de 1 B que subió notas-sync (hecho: 176).

## Omitir la pasada si no hay ruta al servidor (preparado el 1-nov-2026, NO aplicado)
Tras reanudar de la suspensión Tailscale tarda en volver y `uke-nextcloud-sync.service` salía en rojo (`ANALISIS-VIVO-20261101.md` §4, «nextcloud-sync tras reanudar sin Tailscale»).
La unidad lleva ahora `ExecCondition=/usr/local/bin/uke-nextcloud-sync --condicion`: sale 0 si `tailscale status` va bien (si está instalado) y el servidor contesta a
`$NC_URL/status.php` por HTTP(S) (con `NC_HTTPPROXY` si está definido; `-k` porque solo importa la ruta); si no, sale 1 y systemd **omite** la pasada sin marcarla como fallida
(el log dice `Tailscale no esta activo…` o `sin ruta a …`). La pasada omitida no suma al contador de «fallos seguidos» del script, así que el aviso de «Nextcloud no sincroniza»
solo salta cuando el servidor SÍ es alcanzable y nextcloudcmd falla (contrapartida: una caída larga del servidor ya no avisa; el timer sigue cada 10 min).
Aplicar: `./deploy.sh apply` (copia script y unidades y activa el timer; es idempotente) y `systemctl --user daemon-reload` ya lo hace el propio `apply`. Revertir solo esto: quitar la línea
`ExecCondition` de `~/.config/systemd/user/uke-nextcloud-sync.service` y `daemon-reload` (el script con `--condicion` es inofensivo). `./deploy.sh revert` deshace todo el despliegue.
Prueba local hecha: `bash test-condicion.sh` (8 comprobaciones con `tailscale` y `curl` falsos). En la tablet: con `tailscale down`,
`systemctl --user start uke-nextcloud-sync` → `Condition check resulted in … being skipped`, estado `inactive` y no `failed`; con Tailscale arriba sincroniza como antes.
**No probado en la tablet** (en el momento de prepararlo la tablet no respondía por SSH; `curl` y `tailscale` sí existen según la sesión anterior: `which tailscale` = `/usr/bin/tailscale`, `curl` sin verificar).
