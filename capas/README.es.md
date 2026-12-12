# capas/ — el proyecto de la uke por capas

[English](README.md) · **Español**

Todo lo que se **desarrolla o se despliega** en la tablet Xiaomi Pad 7 «uke», ordenado de abajo (kernel) a arriba
(apps). Reorganizado el 6-dic-2026 (plan `docs/planes/REORG-CAPAS-20261206.md`); antes eran 55 carpetas planas
en `deploy/`.

| Capa | Qué hay | Cómo llega a la tablet | README |
|---|---|---|---|
| `0-kernel/` | Kernel propio `7.2.9-senemos` (configs, árboles, `pokes/` de build), firmware del ADSP y sus dtbo, guarda de módulos | Compilar en el PC → `build/bootimg` → **flash con gate** (`build/gates/flash-*-gated.sh`) | [0-kernel](0-kernel/README.md) |
| `1-arranque/` | Del kernel al escritorio: guarda anti-bucle, slot A/B bueno, watchdog, `uke-desktop.service` → greetd | `deploy.sh` por SSH (`tar \| ssh`) | [1-arranque](1-arranque/README.md) |
| `2-sistema/` | Servicios y drivers de usuario: energía, red, entrada (táctil, lápiz), audio y cámaras, ajustes base | `deploy.sh` de cada componente, turno `sistema` | [2-sistema](2-sistema/README.md) |
| `3-escritorio/` | Lo que se ve y se toca: Omarchy, parches `uke-omarchy` + actualizador, omamobile, serpbar, teclado y gestos | `deploy.sh` / paquete pacman, turno `pantalla` | [3-escritorio](3-escritorio/README.md) |
| `4-apps/` | Apps propias y de terceros (Nextcloud, Grayjay, Steam/Claude, notas…) | `deploy.sh` o a mano según su README | [4-apps](4-apps/README.md) |
| `5-servidores/` | Otras máquinas que dan servicio a la tablet (PC-PORTATIL: Navidrome, SoulSync) | SSH a esa máquina | [5-servidores](5-servidores/README.md) |

Fuera de las capas:

- `herramientas/` — lo transversal: turnos entre sesiones, consola y vigía de fastboot, registro largo, sonda del PC.
- `build/` — el taller: imágenes, gates de flash, backups del par bueno, rootfs y la clave SSH (`build/rootfs/uke-arch-root`).
- `android/` — capturas y extractos de Android (referencia del fabricante). `archivo/` — salidas, logs, evidencia, capturas.
- `docs/` — informes por tema, notas (bitácora), planes, ledger. **Lo que manda sobre el aparato es `docs/proyecto/ESTADO-VIVO.md`.**

## Reglas que no cambian

Un cambio por ciclo; turno con `herramientas/turno/uke-turno` antes de escribir en la tablet; nada se flashea sin gate y
sha256 pre-registrado; no se compila en la tablet. Todo en `docs/proyecto/AGENTS.md`.

## Rutas viejas

`deploy/<x>` sigue existiendo como **symlink** a su sitio nuevo (ver `deploy/README.md`), igual que `kernel` →
`capas/0-kernel`, `bin` → `herramientas/flash` y `charge` → `capas/0-kernel/carga-adsp`. Las NOTAS, el ledger y los
informes antiguos citan las rutas viejas y **no se reescriben**: usa esta tabla.

| Ruta vieja | Ruta nueva |
|---|---|
| `kernel/{config,configs-k52,trees,pokes}` | `capas/0-kernel/…` |
| `deploy/carga-adsp`, `deploy/guardas` | `capas/0-kernel/…` |
| `deploy/arranque`, `deploy/arranque-slot`, `deploy/watchdog` | `capas/1-arranque/…` |
| `deploy/{bateria,carga,suspension,tapa,termico,brillo-dual}` | `capas/2-sistema/energia/…` |
| `deploy/{wifi,wifi-omarchy,wifi-qr,wifi-regdom,bt,bt-lapiz-reintentos,tailscale}` | `capas/2-sistema/red/…` |
| `deploy/{tactil,lapiz,autorotacion}` | `capas/2-sistema/entrada/…` |
| `deploy/{audio,camaras}` | `capas/2-sistema/multimedia/…` |
| `deploy/{hora,limites,optimizacion,pulido-sistema,rendimiento,syu-qt612,llavero}` | `capas/2-sistema/base/…` |
| `deploy/{omarchy,uke-omarchy,omamobile-tablet,serpbar-tablet,plugins-tablet}` | `capas/3-escritorio/shell/…` |
| `deploy/{escritorio-tactil,touch-mode,teclado-es,dictado}` | `capas/3-escritorio/teclado-y-gestos/…` |
| `deploy/{tablet-t1,tablet-t2-rotacion,tablet-t3-osk,tablet-t4-gestos,tablet-t5}` | `capas/3-escritorio/fases-t/…` |
| `deploy/{resto-apps,grayjay,nextcloud-cmd,nextcloud-selectiva,cc-oc-steam,uke-notes-cross}` | `capas/4-apps/…` |
| `deploy/PC-PORTATIL` | `capas/5-servidores/PC-PORTATIL` |
| `deploy/{turno,metodo,registro,sonda}` | `herramientas/…` |
| `bin/` | `herramientas/flash/` |
| `build/gates/revision/<x>` (ya en 26-oct) | `docs/informes/<tema>/<x>` |

## Añadir algo nuevo

Elige la capa por lo que hace, no por cuándo se hizo: si va dentro del kernel o antes del rootfs, 0; si decide si arranca,
1; si es un servicio sin interfaz, 2 (y su área); si se ve en la sesión gráfica, 3; si es una app, 4; si vive en otra
máquina, 5. Cada componente lleva su `README.md` (qué es, cómo se despliega, estado con fecha) y, si se despliega, un
`deploy.sh` con un modo de comprobación que no toque la tablet. Apúntalo en la tabla del README de su capa.
