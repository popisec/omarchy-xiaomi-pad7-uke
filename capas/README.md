# capas/ — the tablet project, layer by layer

**English** · [Español](README.es.md)

Everything that is **developed or deployed** on the Xiaomi Pad 7 "uke" tablet, ordered from the bottom (kernel) to the top
(apps). Reorganized on 6-Dec-2026 (plan `docs/planes/REORG-CAPAS-20261206.md`); previously there were 55 flat folders in
`deploy/`.

| Layer | What is in it | How it reaches the tablet | README |
|---|---|---|---|
| `0-kernel/` | Own kernel `7.2.9-senemos` (configs, trees, build `pokes/`), ADSP firmware and its dtbo, module guard | Build on the PC → `build/bootimg` → **flash with gate** (`build/gates/flash-*-gated.sh`) | [0-kernel](0-kernel/README.md) |
| `1-arranque/` | From kernel to desktop: anti-loop guard, good A/B slot, watchdog, `uke-desktop.service` → greetd | `deploy.sh` over SSH (`tar \| ssh`) | [1-arranque](1-arranque/README.md) |
| `2-sistema/` | User-space services and drivers: power, network, input (touch, pen), audio and cameras, base settings | `deploy.sh` of each component, `sistema` turn | [2-sistema](2-sistema/README.md) |
| `3-escritorio/` | What is seen and touched: Omarchy, `uke-omarchy` patches + updater, omamobile, serpbar, keyboard and gestures | `deploy.sh` / pacman package, `pantalla` turn | [3-escritorio](3-escritorio/README.md) |
| `4-apps/` | Own and third-party apps (Nextcloud, Grayjay, Steam/Claude, notes…) | `deploy.sh` or by hand according to their README | [4-apps](4-apps/README.md) |
| `5-servidores/` | Other machines that serve the tablet (PC-PORTATIL: Navidrome, SoulSync) | SSH to that machine | [5-servidores](5-servidores/README.md) |

Outside the layers:

- `herramientas/` — the cross-cutting tools: turns between sessions, fastboot console and watcher, long log, PC probe.
- `build/` — the workshop: images, flash gates, backups of the known-good pair, rootfs and the SSH key (`build/rootfs/uke-arch-root`).
- `android/` — screenshots and extracts from Android (manufacturer reference). `archivo/` — outputs, logs, evidence, screenshots.
- `docs/` — reports by topic, notes (log), plans, ledger. **The authority on the device is `docs/proyecto/ESTADO-VIVO.md`.**

## Rules that do not change

One change per cycle; turn with `herramientas/turno/uke-turno` before writing to the tablet; nothing is flashed without a gate and
a pre-registered sha256; nothing is compiled on the tablet. Everything is in `docs/proyecto/AGENTS.md`.

## Old paths

`deploy/<x>` still exists as a **symlink** to its new location (see `deploy/README.md`), in the same way as `kernel` →
`capas/0-kernel`, `bin` → `herramientas/flash` and `charge` → `capas/0-kernel/carga-adsp`. The NOTES, the ledger and the old
reports cite the old paths and **are not rewritten**: use this table.

| Old path | New path |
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
| `build/gates/revision/<x>` (already in 26-oct) | `docs/informes/<tema>/<x>` |

## Adding something new

Choose the layer by what it does, not by when it was made: if it goes inside the kernel or before the rootfs, 0; if it decides
whether the device boots, 1; if it is a service with no interface, 2 (and its area); if it is seen in the graphical session, 3;
if it is an app, 4; if it lives on another machine, 5. Each component carries its `README.md` (what it is, how it is deployed,
status with a date) and, if it is deployed, a `deploy.sh` with a check mode that does not touch the tablet. Add it to the table
in its layer's README.
