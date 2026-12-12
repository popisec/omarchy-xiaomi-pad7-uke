# Status

**English** · [Español](ESTADO.es.md)

What works on the tablet, what doesn't, and what is missing. **Date: 10 Dec 2026** (measured on the tablet between 5 and 10 Dec) ·
snapshot published on 12 Dec 2026.

The detail of each measurement, with its file and date, is in [`docs/proyecto/ESTADO-VIVO.md`](docs/proyecto/ESTADO-VIVO.md)
(the notebook status, which is authoritative) and in the log [`docs/notas/NOTAS-2026-12.md`](docs/notas/NOTAS-2026-12.md).

## Device

| | |
|---|---|
| **Kernel** | `7.2.9-senemos.1.4054.3-ouke10` (image v8e) in `boot_a`, slot `_a` marked `Successful`. Rollback to v8d. A v8g (`-ouke11`) is built and not flashed |
| **Userland** | Omarchy **4.6.0**, Hyprland **0.57.2**, Qt 6.12.1, Mesa 26.3.1, systemd 262 |
| **Login** | `uke-desktop.service` → **greetd** with autologin (sddm installed and disabled) |
| **Tablet patches** | `uke-omarchy` package 0.4.x: series of 7 patches on Omarchy 4.6.0, `uke-update` and automatic updater ([`capas/3-escritorio/shell/uke-omarchy/`](capas/3-escritorio/shell/uke-omarchy/)) |
| **Memory** | zram (capped at 3.5 GiB of RAM), swappiness 60, `earlyoom` |

## Works

| | |
|---|---|
| **Display and GPU** | o82 panel 3200×2136, Adreno 732 with freedreno |
| **Touch desktop** | **omamobile** layer: home screen with widgets (clock, battery, music, Koi), bar, quick settings with Power saver / Balanced / Performance profiles, app switcher, wallpaper picker |
| **Notifications** | Own `uke.avisos` (swipe to dismiss, reply with the keyboard, per-app rules) and a watcher for battery, Bluetooth, network, Tailscale and disk |
| **Gestures** | 1 finger from the edge = back; 3 fingers switch desktop following the finger; 4 fingers move the window |
| **Keyboard** | On-screen, in Spanish, with suggestions, offline dictation (Parakeet) and a button in the bar; hides when a physical keyboard is connected |
| **Pen** | Focus Pen over BLE with pressure and tilt; outside drawing apps it acts as a finger; configurable buttons; re-pairs automatically |
| **Network** | Wi-Fi (ath11k), Bluetooth (A2DP), Tailscale in TUN mode |
| **Audio** | Speakers and microphone, persistent from boot |
| **Battery** | Charging, power profiles, suspend by button and cover, log of each suspend |
| **Cameras** | Photos with the rear (OV13B10) and front (OV08D10) cameras in Megapixels, software autofocus |
| **Screen recording** | `gpu-screen-recorder` through the portal, with control in the bar |
| **Apps** | Immich, Super Productivity, Nextcloud, Navidrome (widget), Grayjay, Fractal, Foliate, Komikku, Bitwarden, Claude Code, OpenCode, Steam… |

## Doesn't work or is missing

| | |
|---|---|
| **Deep suspend** | The SoC does not reach its lowest state (the `rpmh` regulators vote TURBO and the interconnect stays at maximum). An experiment is prepared, not yet tested |
| **Video with the cameras** | Not supported |
| **Speaker volume** | Low; the fix is prepared and still needs testing |
| **Recovery without a PC** | If the slot is damaged, `fastboot` from a PC is required |
| **Reproducible kernel** | The published recipe ([`build/gates/senemos/`](build/gates/senemos/README.md)) rebuilds `-ouke5`. Kernels v8e–v8g come from a tree rebuilt by hand that does **not** fully reproduce from what is published (see [`build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md`](build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md)) |
| **Updating Omarchy** | Only through `uke-update`; a direct `omarchy update` or an unreviewed `pacman -Syu` can break the tablet |
| **AI in the updater** | Automatic repair by Claude Code needs a token that is not configured |

## Quick reference

| | |
|---|---|
| The device | [`HARDWARE.md`](HARDWARE.md) |
| What can and cannot be rebuilt | [`BUILD.md`](BUILD.md) |
| The chain from the button to the session | [`docs/ARQUITECTURA-ARRANQUE.md`](docs/ARQUITECTURA-ARRANQUE.md) |
| The layers and their deployment | [`capas/README.md`](capas/README.md) |
| The document map | [`docs/base/INDICE-DOCUMENTACION.md`](docs/base/INDICE-DOCUMENTACION.md) |
| The rules (backup, sha256, cycle budget) | [`docs/proyecto/REGLAS.md`](docs/proyecto/REGLAS.md) |
| Port timeline | [`CHANGELOG.md`](CHANGELOG.md) |
