# Changelog

**English** · [Español](CHANGELOG.es.md)

The repo is published **without history** (it is a snapshot of a private repo with
more than 1500 commits), so this file is the chronology of the port. The dates are those of the
cited reports, not those of the commits.

Format: dates as `YYYY-MM-DD`. «Closure» = the phase is verified on the tablet, not just planned.

## 2026-09

- **26 Sep** — First audit of the working notebook. The starting reports `A`–`G` are written (port to aarch64, boot,
  Hyprland/Quickshell, tablet layer, SoC packages) and the phased plan `F` (F0–F8, 32 risks; the owner's decisions are
  D1–D20, 20 in total).
- **27 Sep** — The private repo is initialised. Work starts under strict rules: backup of the `boot`+`dtbo` pair and a
  pre-registered sha256 **before** each flash, one change per cycle, and reading `/dev/ttyACM0` with a single
  reader. Several rules come from what the sibling project `ubuntu-permanente` cost (see `docs/proyecto/REGLAS.md`).
- **28 Sep** — Blocker no. 1 is detected: slot A does not boot new images.
- **29 Sep** — Work on touch and stylus (Novatek NT36532). The stylus path is prepared (`build/gates/prepara/novatek/`).
- **30 Sep** — First measurements of the `o82` panel.

## 2026-10

- **05 Oct** — **K49**: the «golden» kernel build (palawan lineage) (`boot-ukek49-esd-plyoff.img`,
  sha256 `6988dc7b…`, clang 23.1.1 / LLD 23.1.1) is the one that boots. The forensic analysis is documented in
  `build/gates/BUILD-RECIPE-DORADA.md`.
- **06 Oct** — Forensic audit of the build (banner, `setlocalversion`, why the `+` is in the release string).
- **08 Oct** — GPU routes; the DPU, the DSI and the GMU are attacked.
- **12 Oct** — Panel review: DSI with DSC, dual link and IOPHY commands.
- **14 Oct** — **First light**: panel backlight (KTZ8866) and the Omarchy desktop up, but **the image was still black**. Report in
  `docs/informes/pantalla-gpu/PIPELINE-PANEL-20261014/`.
- **17 Oct** — **Change of kernel lineage and first panel image**: the port moves from the own «palawan» tree to the third-party
  [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) tree
  (Linux 7.2.9 + 78 patches, native DPU/DSI display), with the project's own patches on top. With that tree the panel **shows an image** (#658) and USB/SSH works
  (#659). Also **Bluetooth**: `hci0` + A2DP/AAC with the patched `hci_uart`, and the Android reference capture for comparison.
- **17 Oct ~23:2x** — **First Arch boot** with a desktop (Hyprland
  0.56 with Lua + Quickshell) and an Omarchy session, now with an image.
- **18 Oct** — **WiFi closure**: `wlan0` with ath11k (WCN6750 + WPSS), and the desktop persists after boot.
- **19 Oct** — On-screen keyboard with prediction; capture over WiFi (SSID QR).
- **20 Oct** — **Audio closure**: internal speakers (FS19xx) and microphone working and persistent from boot; critical audio review.
  Fast charging and battery profile; lid sensor.
- **21 Oct** — **Camera closure**: rear **OV13B10** (13 MP) with
  software autofocus (VCM `dw9714`) and front OV08D10, in patched Megapixels 1.8.3.
  The tablet is left with a slab oops in the kernel (pending a reboot with someone present).
- **22 Oct** — **Touch desktop**: on-screen keyboard with suggestions and autocorrection in Spanish (11/11 tests with real touches),
  automatic rotation, gestures, and `uke.launcher` instead of `nwg-drawer`.
  **Shell plugins** fixed (hot reload, Powerbar widgets reachable by finger, world clock). Offline dictation with Parakeet v3 (WER
  2.4 %). Qt 6.12 session + `omarchy 4.0.6-1` (4.0.4 gave a blank screen due to a quickshell bug). Last session before publishing.

## 2026-10-23 — The kernel can now be rebuilt and compiled

- `build/gates/senemos/reproducir-arbol.sh` rebuilds the kernel tree from the official kernel.org tarball and the public upstream, with the signature verified.
- `build/gates/senemos/deltas-senemos.sh` applies the project's own patches.
- `build/gates/senemos/build-ouke5.sh` compiles: `olddefconfig` with no changes and an `Image.gz` with the vermagic
  `7.2.9-senemos.1.4054.3-ouke5`, with the ABL verdict inside.
- The new work in the working notebook is published: kernel v8, RAM optimisation, fsck+journal,
  the initramfs generators, the manifest of the 56 firmware blobs and the downloader for the
  342 packages of the Omarchy layer.
- New `ESTADO.md` (one page) and the working material moved to `docs/proyecto/`.
- `tools/publicar.sh`: the public repo is generated from the private working notebook, anonymised and verified.

## 2026-10-22 — Publication

- The working notebook is published as a public repo (`popisec/omarchy-xiaomi-pad7-uke`):
  a single snapshot, no history, with the network and device data anonymised, no manufacturer binaries, and CI that checks that no secrets,
  blobs or broken references get in.

## 2026-10 (rest) and 2026-11

- **24/31 Oct** — Stylus: latency fixed, palm rejection, the stylus acting as a finger outside drawing apps, and configurable buttons. Kernels v8d (`-ouke9`) and **v8e** (`-ouke10`, lock-up detectors and watchdog re-armed after suspend) in `boot_a`; `dtbo` with CPU cooling and ramoops.
- **31 Oct** — `uke-omarchy` package: tablet patches on Omarchy and `omarchy update` guarded by `uke-update`.
- **10/11 Nov** — Performance: zram and swappiness tuned after measuring thrash in a game; kernel v8g (`-ouke11`)
  compiled, not flashed.

## 2026-12-12 — Snapshot v0.2

- **5/6 Dec** — Omarchy **4.6.0** (Hyprland 0.57.2) with **greetd** login; `uke-omarchy` 0.3: patches redone and an
  **automatic updater**. Mobile layer **omamobile** (home with widgets, quick settings, switcher).
- **6 Dec** — The working notebook is reorganised **by layers** (`capas/0-kernel` … `4-apps`, `herramientas/`); `deploy/<tema>`
  remains as a compatibility symlink.
- **6/10 Dec** — Own notices (`uke.avisos` 0.2 and watcher), screen recording with `gpu-screen-recorder`, Koi widget,
  automatic stylus re-pairing.
- Publication: the public structure becomes that of the working notebook (`capas/`); the working material leaves the root
  (`docs/proyecto/`, `docs/notas/`). `tools/redact.py` also anonymises Wi-Fi networks, LAN IPs and emails, and no longer skips
  files with multibyte characters; `tools/publicar.sh` uses a real allow-list (`tools/seleccionar.py`).
  The manifests are regenerated for the anonymised files.

## Still open

- Software autofocus not yet validated with a detailed scene (measured: 946 and
  805 of difference on a plain wall).
- The camera slab oops (21 Oct) and kernel stability.
- Kernel reproducibility: the recipe in `build/gates/senemos/` rebuilds `-ouke5`; kernels v8e–v8g
  come from a tree rebuilt by hand that is not reproduced in full (see [`BUILD.md`](BUILD.md) §2).
- Deep suspend (the SoC does not drop to its lowest state) and camera video.
- `nwg-drawer` disabled in favour of `uke.launcher`: it is still to be decided whether it returns.
