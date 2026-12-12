# Layer 2 — system (`2-sistema/`)

**English** · [Español](README.es.md)

Services, daemons and modules outside the boot.img that make the hardware and the base system work, **with no interface of their own**.
They are deployed over SSH with each component's `deploy.sh` and the `sistema` turn (`herramientas/turno/uke-turno pedir
--recurso sistema …`). Almost all have a local check mode (`check`, `pc`, `--check`) that does not touch the tablet:
run it before `apply`.

The "Estado" (Status) column summarizes what `docs/proyecto/ESTADO-VIVO.md` or the component's README say, with its date; if they do not match, ESTADO-VIVO
prevails. Many READMEs in this layer say "nada aplicado" (nothing applied) because they were written in the preparation stage (E0, B0, C0):
check the date before believing it.

## `energia/` — battery, charging, suspend, temperature

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `bateria/` | Exact %, power profiles (`uke-perfil`), battery log, `uke-suspender` (caffeine), `suspension-profunda/` (experiment) | `./deploy.sh check\|apply` | active; deep suspend pending the owner's decision (ESTADO-VIVO) |
| `carga/` | Kernel charging stack senemos: `uke-carga.service`, late USB gadget, firmware verification | `./deploy.sh pc` (gates without the tablet) `\|check\|install\|verify` | see README/ESTADO-VIVO |
| `suspension/` | s2idle in stages, power button (`deploy-boton.sh`, polkit `50-uke-power.rules`), resume stamp | `deploy-boton.sh`, stage scripts | button active (ESTADO-VIVO, 26-oct) |
| `tapa/` | Cover = suspend: overlay `uke-tapa.dtso` + `uke_tapa.ko` (gpio-keys hall) | `./build.sh` (fdtoverlay gate) → `./deploy.sh --check\|--install\|--arm` | active, debounce 400 ms (ESTADO-VIVO) |
| `termico/` | `uke-termico`: CPU thermal brake (the DT does not link its cooling) | copy `root/` | active (ESTADO-VIVO, 28-oct) |
| `brillo-dual/` | Diagnostics of the panel's two brightness registers | `./deploy.sh check` reads on the tablet | measurement tool |

## `red/` — Wi-Fi, Bluetooth, Tailscale

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `wifi/` | WCN6750 / ath11k_ahb: `uke-wifi-up.sh`, `.link`/`.network`, module closure (`modclosure.sh`); firmware outside git | `./deploy.sh` (without `--go` it only verifies) | Wi-Fi in use (ESTADO-VIVO, "Red") |
| `wifi-omarchy/` | NetworkManager for wlan0 only (Omarchy's network panel) | `./deploy.sh check\|apply` (check reads the tablet) | active (its README) |
| `wifi-qr/` | "Scan QR" button in the Wi-Fi panel + system keys | `./deploy.sh check\|test\|apply` | installed |
| `wifi-regdom/` | Regulatory domain ES + laptop network | see README | installed (its README) |
| `bt/` | WCN6750 Bluetooth: overlays + generic loader `module/uke-ovl.h` (reused by `tapa`, `camaras`, `audio`) | `./build.sh`, `./deploy.sh check` | see README (stages B0→) |
| `bt-lapiz-reintentos/` | Reconnection backoff for the pen | `./deploy.sh comprobar` | prepared, NOT applied (README, 1-nov) |
| `tailscale/` | Tailscale in TUN mode; proxy `127.0.0.1:1055` | see README | applied (ESTADO-VIVO, "Red") |

## `entrada/` — touch, pen, orientation sensors

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `tactil/` | NT36532 in THP mode: `uke-touchd.py` + `thp_algo.py` (coordinates from the raw grid), firmware loading | `./deploy.sh check\|apply` | in use (ESTADO-VIVO, "Pantalla y táctil") |
| `lapiz/` | Focus Pen M80P: `uke_pen.py`, routing, `uke-pen-mapper` (buttons in `~/.config/uke-pen.conf`); offline tests | `install-lapiz.sh`, `desktop/install-pen-mapper.sh` | active; test with the real pen still missing (ESTADO-VIVO, 27-oct) |
| `autorotacion/` | Auto-rotation via accelerometer (T7) | `./deploy.sh check\|apply` | prepared, nothing deployed (README) |

Gestures and the on-screen keyboard (what is seen) are in `3-escritorio/teclado-y-gestos/`.

## `multimedia/` — audio and cameras

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `audio/` | ADSP/q6apm, fs19xx amplifiers, topology, ACDB (outside git), PipeWire, mic; own modules and probes | `boot/deploy.sh` and each stage's scripts; `build-module.sh` | speakers and mic active; low volume pending a test with the owner (ESTADO-VIVO) |
| `camaras/` | OV13B10 rear + OV08D10 front: overlays, 8 modules, c5 cycles, `bajo-demanda/` (633 MB with outputs) | `./build.sh` → `./deploy.sh --go --push` | Megapixels 1.8.3 with both cameras, no video (ESTADO-VIVO) |

## `base/` — time, memory, CPU, packages, keyring

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `hora/` | Correct time without network (RTC offset stored in `/var/lib/uke/rtc-offset`) | see README | see README |
| `limites/` | Memory and CPU cap for `user-0.slice` (root SSH sessions) | copy `root/` | active (ESTADO-VIVO, 28-oct) |
| `optimizacion/` | journald, coredump, THP, zram, earlyoom, energy A/B of kernels | `./deploy.sh check\|apply\|revert\|status` | active (zram/earlyoom in ESTADO-VIVO) |
| `pulido-sistema/` | UI polish of 27-oct (dock, localsearch, font, icons) | steps in the README, with copies on the tablet | installed |
| `rendimiento/` | Live game mode (applied without reboot) (`uke-juego`) and performance probe | loose files (no `deploy.sh`, on purpose) | installed (ESTADO-VIVO, 10-nov) |
| `syu-qt612/` | Preparation of the `-Syu` to Qt 6.12 (phase 0) | `fase0.sh` | historical: Qt 6.12 is already there (ESTADO-VIVO) |
| `llavero/` | gnome-keyring as a user service (used by Nextcloud and other apps) | `./deploy.sh` | see README |
