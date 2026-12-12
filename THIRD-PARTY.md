# Third-party works

**English** · [Español](THIRD-PARTY.es.md)

This repo is mostly the project's own work, but it includes files that come from other projects. Those
**keep their original licence** and are not re-licensed under the project's licence. This table is the reference; if a
file does not appear here and carries an `SPDX-License-Identifier` header, that header governs.

| What | From where | Licence | Where it is |
|---|---|---|---|
| **Kernel in use: «senemos» tree** | [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) @ `43e4036e` (Linux 7.2.9 + 78 patches, native DPU/DSI display for the o82 panel) | **MIT** (packaging and scripts) / **GPL-2.0-only** (the C files derived from the kernel, which carry their own SPDX) | Kernel base since 17 Oct. Its sources are **not** versioned here; the project's own patches are (`build/gates/senemos/patches/`, `capas/2-sistema/multimedia/camaras/patches/`, `capas/2-sistema/multimedia/audio/kernel/`) |
| Linux kernel of the **historical** «palawan» lineage (sources and patches) | [palawan-mainline/linux](https://codeberg.org/palawan-mainline/linux), branch `palawan/v7.2-rc2` | **GPL-2.0-only** | `build/gates/patches/`, `build/gates/patches/k47-fuentes/`, `build/gates/patches/k52L33-fuentes/`, `build/gates/patches/k52L39-fuentes/`, `capas/2-sistema/multimedia/audio/kernel/`, `capas/2-sistema/red/bt/`, `capas/2-sistema/multimedia/camaras/patches/`, `capas/2-sistema/energia/tapa/` |
| Kernel configurations (`.config`) | each build of the project | GPL-2.0-only (they follow the kernel) | `capas/0-kernel/config/` |
| AudioReach topologies | [linux-msm/audioreach-topology](https://github.com/linux-msm/audioreach-topology), commit `35e482d` | **BSD-3-Clause** (© 2021-2024 Linaro Ltd) | `capas/2-sistema/multimedia/audio/topology/src/` (text of `UPSTREAM.txt`, sha256 in `UPSTREAM.sha256`, licence in `LICENSE.BSD-3-Clause`) |
| Topology modules derived from AudioReach | same, modified | **BSD-3-Clause** (they keep the Linaro notice) | `capas/2-sistema/multimedia/audio/topology/uke/` |
| Megapixels 1.8.3 (patches) | [megapixels-org/Megapixels](https://gitlab.com/megapixels-org/Megapixels), tag `1.8.3` | **GPL-3.0-or-later** | `capas/2-sistema/multimedia/camaras/megapixels/000{1..7}-*.patch` (SPDX header in each patch) |
| On-screen keyboard plugin | [alertxsto/omarchy-touch-mode](https://github.com/alertxsto/omarchy-touch-mode) (id `omarkyy.tablet` 1.0.0) | **MIT** | `capas/3-escritorio/teclado-y-gestos/touch-mode/fork/`, `capas/3-escritorio/teclado-y-gestos/touch-mode/upstream/` |
| Spanish word-frequency list | [hermitdave/FrequencyWords](https://github.com/hermitdave/FrequencyWords), OpenSubtitles 2018 | **CC-BY-SA-4.0** (© Hermit Dave) | `capas/3-escritorio/teclado-y-gestos/touch-mode/fork/dict/es.txt` (attribution in `dict/README`, licence text: <https://creativecommons.org/licenses/by-sa/4.0/legalcode>) |
| Own patches on the «senemos» tree (`0045`, `0046`, `0001` of the ABL) | this project, on GPL-2.0-only files from upstream | **GPL-2.0-only** | `build/gates/senemos/patches/`, `capas/2-sistema/multimedia/camaras/patches/` |
| Derivatives of Omarchy (shell files, bar QML and launcher) | [omarchy](https://omarchy.org) (`edge/aarch64`) | **MIT** | `capas/3-escritorio/shell/omarchy/files/`, `capas/3-escritorio/teclado-y-gestos/escritorio-tactil/uke.launcher/`, `capas/3-escritorio/fases-t/tablet-t5/` |
| Arch Linux ARM rootfs packages | Arch Linux ARM | **varied** (GPL-2.0/3.0, LGPL, MIT…) | not published; their licence texts go in `/usr/share/licenses` of the image |
| Navidrome plugin for the bar | [backmeupplz/omarchy-navidrome](https://github.com/backmeupplz/omarchy-navidrome) 0.2.1 | **MIT** | `capas/4-apps/resto-apps/uke.navidrome/` |
| Wayland protocol XML | upstream Wayland / wlroots | **MIT** | `capas/3-escritorio/teclado-y-gestos/touch-mode/*/virtual-keyboard-unstable-v1.xml`, `input-method-unstable-v2.xml` |
| **omamobile** mobile shell (bar, quick settings, home, switcher) | [derekross/omamobile](https://github.com/derekross/omamobile) @ `c6d21721` (package) and `b5baaea7` (plugins copied, see its `SOURCE.md`) | **MIT** (© 2026 Derek Ross) | `capas/3-escritorio/shell/omamobile-tablet/paquete/`, `.../paquete/vendor/omdroid/omamobile/` |
| `uke-omarchy` package (patches on Omarchy, `uke-update`, updater) | own work on Omarchy and omamobile files | **MIT** (carries omamobile's `LICENSE`; the patches follow Omarchy's licence) | `capas/3-escritorio/shell/uke-omarchy/` |
| Novatek NT36xxx touch driver | own reimplementation on top of the kernel's *in-tree* driver | **GPL-2.0-or-later** | `build/gates/prepara/novatek/`, `capas/2-sistema/entrada/lapiz/` |

## This repo's licence

The project's own work is under **GPL-2.0-or-later** (`LICENSE`), for
compatibility with the kernel, from which much of the patches derive. The files in the table above keep their licence and are **not** re-licensed.

A practical consequence, and a nuance not to skip: some files are
**GPL-2.0-only** (those derived from the kernel: `uke-abl.c`, `arm-smmu-qcom.c`,
`qcom-rpmh-regulator-uke.c`…) and others are **GPL-3.0-or-later** (the Megapixels
patches). GPL-2.0-only **cannot** be relicensed to v3, so anyone redistributing **the whole set** must do so under GPL-2.0 (v3 does not cover
GPL-2.0-only files) and treat the GPL-3.0-or-later files as a separate aggregation, each under its own licence. In practice the whole set is
therefore distributed under GPL-2.0: the project's own files are GPL-2.0-or-later (compatible with that), and the exceptions are
**declared file by file**, which is what this table does.

## What is NOT here

No firmware, no ACDB, no `.fsm`, no `.ko` modules, no partition images, and no
dumps of Android `vendor`/`odm`. They are manufacturer material and are not redistributed: the scripts cite them by **sha256** and their origin. See the
«What is NOT in the repo» section of [`BUILD.md`](BUILD.md).

## Provenance of data that is not code

Some device values (register sequences, timings, calibrations) were transcribed from the manufacturer's driver or from Android dumps. They are **functional data**,
not manufacturer code, and the code that uses them is the project's own: it is documented in
the header of each file. The source files are not versioned.
