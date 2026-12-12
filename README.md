# Omarchy on the Xiaomi Pad 7 «uke» (Snapdragon 7+ Gen 3 / SM7675, aarch64)

**English** · [Español](README.es.md)

![Omarchy on the Xiaomi Pad 7 «uke»](docs/img/banner.png)

[![CI](https://github.com/popisec/omarchy-xiaomi-pad7-uke/actions/workflows/ci.yml/badge.svg)](https://github.com/popisec/omarchy-xiaomi-pad7-uke/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/popisec/omarchy-xiaomi-pad7-uke?label=release)](https://github.com/popisec/omarchy-xiaomi-pad7-uke/releases)
[![License](https://img.shields.io/github/license/popisec/omarchy-xiaomi-pad7-uke)](LICENSE)

A working port of [Omarchy](https://omarchy.org) (Arch Linux ARM + Hyprland + Quickshell) to the **Xiaomi Pad 7**
(codename `uke`, Snapdragon 7+ Gen 3 / SM7675). It runs a custom mainline-based kernel (`7.2.9-senemos`) booted from
Android's A/B `boot.img` (no UEFI, no U-Boot). It has been the author's daily tablet since October 2026, and display,
GPU, touch, pen, Wi-Fi, Bluetooth, speakers, microphone, battery, suspend and cameras (stills) work, some with limits (see the table below). On top sits a
touch layer with a mobile-style home screen, quick settings, gestures, an on-screen keyboard, notifications and a
guarded updater.

> ⚠️ **This is a lab notebook, not an installer.** It is experimental and personal. No vendor firmware or images are
> shipped, and reproducing it requires an unlocked tablet and firmware extracted from your own device. Following the
> steps without understanding them can leave the tablet unable to boot. The main docs are in English; the lab notebook
> (`docs/base/`, `docs/notas/`, `docs/informes/`, `docs/proyecto/`) stays in Spanish.

> **Snapshot of 12-Dec-2026** (private notebook `d69f8dc9`). The device status was verified on the tablet between
> 5 and 10 December. The public repo is updated in jumps. No affiliation with Xiaomi or Omarchy (trademarks of their
> respective owners).

## Highlights

- **Full Omarchy desktop** on Arch Linux ARM: Hyprland 0.57.2 (Lua config) and the Quickshell shell, Omarchy 4.6.0.
- **Custom kernel** `7.2.9-senemos`, mainline-based, booted from Android's A/B `boot.img` slots.
- **Touch-first layer**: mobile-style home screen, quick settings with power profiles, gestures, on-screen keyboard.
- **Pen support**: Xiaomi Focus Pen with pressure, tilt and configurable buttons.
- **Guarded updater** that reapplies the tablet-specific patches after each Omarchy update.
- **Fully documented**: every fact carries a source and a date.

## How it looks

| Home and apps | Quick settings |
|---|---|
| ![App drawer](docs/img/apps.png) | ![Quick settings with power profiles](docs/img/ajustes-rapidos.png) |
| **On-screen keyboard** (Spanish, offline dictation) | **Updater** (status in the bar) |
| ![On-screen keyboard](docs/img/teclado.png) | ![Updater states](docs/img/actualizador.png) |

## What works (Dec 2026)

| Area | Status | Notes |
|---|---|---|
| Boot | ✅ | `boot.img` from Android in slot `_a` (rollback by reflashing the previous pair), kernel `7.2.9-senemos` (`-ouke10`), greetd with autologin |
| Display and GPU | ✅ | o82 panel, 3200×2136 at 60 Hz; Adreno 732 with freedreno (Mesa 26.3) |
| Touch | ✅ | Novatek NT36532 with its own driver; 1–4 finger gestures, palm rejection |
| Pen | ✅ | Xiaomi Focus Pen over BLE: pressure, tilt, configurable buttons; re-pairs automatically |
| Wi-Fi | ✅ | WCN6750 (ath11k) |
| Bluetooth | ✅ | A2DP, headphones and the pen |
| Audio | ✅ | Speakers (FS19xx) and microphone. Maximum speaker volume is low (fix not yet tested) |
| Battery and charging | ✅ | Fast charging; Power saver / Balanced / Performance profiles |
| Suspend | ⚠️ | s2idle via the power button and the cover; the SoC **does not reach its deepest state**, so it uses more power than it should |
| Cameras | ⚠️ | Rear and front cameras in Megapixels with software autofocus; **no video** |
| Rotation and cover | ✅ | Automatic rotation, lid sensor |
| Physical keyboard | ✅ | The on-screen keyboard hides itself when one is connected |
| Updating Omarchy | ⚠️ | Only through `uke-update` / the custom updater, which reapplies the tablet patches |
| Recovery without a PC | ❌ | If the slot is damaged, you need fastboot from a PC |

Details with dates and measurements are in [`ESTADO.md`](ESTADO.md). For what is on the tablet right now, see the
notebook: [`docs/proyecto/ESTADO-VIVO.md`](docs/proyecto/ESTADO-VIVO.md).

## How to reproduce it on a Pad 7 (partially)

> ⚠️ Requires knowledge of fastboot and acceptance of the risk. The repo does **not** include vendor firmware or images,
> and **it is not enough to reach the desktop from scratch**: the kernel rebuilt from what is published is the `-ouke5`
> from October (not the `-ouke10` running today), and the `initramfs` and the Omarchy packages are missing. For what is
> missing and why, see [`BUILD.md`](BUILD.md) §2. The steps below follow the order used here.

1. **Unlock the bootloader** with Xiaomi's official process (Mi Unlock, including its waiting period). Do not touch `vbmeta`.
   Context: [`docs/base/B-arranque-arch-uke.md`](docs/base/B-arranque-arch-uke.md).
2. **Extract the firmware from your own tablet / official ROM** (WPSS, ADSP, CDSP, GPU, ACDB…). How, and with which
   sha256 values, is in [`BUILD.md`](BUILD.md) under «What is NOT in the repo» and in the `PKGBUILD` files in
   [`build/pkg/`](build/pkg/).
3. **Build the kernel** on a PC: [`build/gates/senemos/`](build/gates/senemos/README.md) rebuilds the tree (upstream
   [senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) plus our own patches) and
   compiles it with the published config. The `boot.img` is assembled on top of the base from your own tablet
   (`extraer-boot-base.sh`).
4. **Flash with gates** (backup of the `boot` + `dtbo` pair, pre-registered sha256, one change per cycle). The
   `build/gates/flash-*-gated.sh` scripts serve as a model; they expect the author's image hashes, which are not
   published. Rules: [`docs/proyecto/REGLAS.md`](docs/proyecto/REGLAS.md).
5. **Install Arch + Omarchy** into the rootfs: [`build/gates/prepara/install-omarchy-uke.sh`](build/gates/prepara/install-omarchy-uke.sh).
6. **Deploy the layers** from the bottom up, running each one's `deploy.sh check` before `apply`
   (`make themes` lists them; `make deploy-<tema>` runs its check).

## Repository layout

| Path | Contents |
|---|---|
| [`capas/`](capas/README.md) (layers) | What gets deployed, **from the bottom up**, each layer with its own README |
| ├ [`0-kernel/`](capas/0-kernel/README.md) | Kernel configs, measurement trees, ADSP loading, module guard |
| ├ [`1-arranque/`](capas/1-arranque/README.md) (boot) | From kernel to desktop: A/B slot, watchdog, `uke-desktop` → greetd |
| ├ [`2-sistema/`](capas/2-sistema/README.md) (system) | Power, network (Wi-Fi, BT, Tailscale), input (touch, pen), audio and cameras |
| ├ [`3-escritorio/`](capas/3-escritorio/README.md) (desktop) | Touch shell (omamobile, notices, `uke-omarchy` patches + updater), keyboard and gestures |
| └ [`4-apps/`](capas/4-apps/README.md) | Apps and settings for the tablet (Nextcloud, Grayjay, Steam/Claude Code, notes…) |
| [`build/gates/`](build/gates/) | Build scripts, `boot.img`/`dtbo` repacking, gated flashing, kernel patches |
| [`build/pkg/`](build/pkg/) | PKGBUILDs that package the firmware **you extract yourself** |
| [`herramientas/`](herramientas/) (tools) | Session turns, console and fastboot watcher, long-form log |
| [`docs/base/`](docs/base/) | Starting reports A–G (frozen, in Spanish): port, boot, Hyprland, tablet layer, packages, plan, index |
| [`docs/informes/`](docs/informes/) | Reports from each session, by topic |
| [`docs/notas/`](docs/notas/NOTAS-OMARCHY.md) (notes) | The full logbook, by month |
| [`docs/proyecto/`](docs/proyecto/) (project) | The notebook: working instructions, live status, rules and goals |
| `deploy/<tema>` | Compatibility symlinks to their place in `capas/` (older documents cite those paths) |
| [`HARDWARE.md`](HARDWARE.md) · [`BUILD.md`](BUILD.md) · [`CHANGELOG.md`](CHANGELOG.md) | The device · what can be rebuilt · timeline |

## About this copy

- It is published **in snapshots** from a private notebook (more than 1500 commits). The commit hashes cited in the
  documents do not exist here. Not published: vendor binaries and firmware, images, Android dumps, raw logs, personal
  screenshots and the flashing ledger. That is why some internal references point to files that are not present
  (they are listed in `tools/link-baseline.txt`).
- Data is anonymized with [`tools/redact.py`](tools/redact.py): IPs → `192.0.2.x` / `100.64.0.x`, MACs →
  `02:00:5e:00:00:xx`, Wi-Fi networks → `RED-EJEMPLO-n`, passwords → `<CONTRASEÑA…>`, machine names →
  `PC-PORTATIL` / `SERVIDOR-01`, user → `USUARIO` in prose and `usuario` in code (a valid name: `usuario-uke`,
  `usuario.serpbar`), sibling projects → `~/proyectos/otro-proyecto`. The USB link `192.168.42.x` is the real one.
- The author's private life (accounts, how credentials are stored, studies, third-party services) has been removed from
  the logbook and reports. You will see «Entrada omitida en la copia pública» ("entry omitted from the public copy").
  Disassembly excerpts and data taken from vendor binaries are not included either.
- Identical files (mostly the kernel `.config` files from the bisection) are symlinks to the canonical copy.
- The documentation was written by the author with the help of AI tools; every data point carries its source and date.
- CI checks that no secrets (`gitleaks`), binaries or files over 10 MiB get in, that manifests match, and that no new
  references break. `make ci` runs the local part.

## Contributing and security

Fixes are worth more than new reports: see [`CONTRIBUTING.md`](CONTRIBUTING.md). If you spot data that should not be
public, do not open an issue; see [`SECURITY.md`](SECURITY.md).

## License

[GPL-2.0-or-later](LICENSE), for compatibility with the kernel. Code from other projects keeps its own license:
[`THIRD-PARTY.md`](THIRD-PARTY.md) takes precedence over this section.
