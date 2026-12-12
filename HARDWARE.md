# Hardware

**English** · [Español](HARDWARE.es.md)

Reference for the device the port was done on. Everything here is
**verified** on the device; the source of each datum is given.

## Identity

| | |
|---|---|
| Model | Xiaomi Pad 7 |
| Codename | `uke` (the device name and the partition name) |
| SoC | Qualcomm **SM7675** (Snapdragon 7+ Gen 3), aarch64 |
| GPU | Adreno 732 (Mesa/freedreno) |
| RAM | 8 GB nominal (measured `MemTotal` 7.2 GiB) |
| Storage | UFS (SK hynix) |
| Display | 3200×2136 (portrait: 2136×3200), `o82` TDDI panel with dual DSI |
| Touch | Novatek **NT36532** (SPI, QUP0 SE4) |
| Pen | Xiaomi Focus Pen (BLE, HID) |
| Wi-Fi | Qualcomm **WCN6750** (ath11k) |
| Bluetooth | WCN6750 (uart) |
| Speakers | **FourSemi FS19xx** amplifiers (TDM, SoundWire) |
| Cameras | rear **OV13B10** (13 MP, 4208×3120, chip-id `0x560d42`) with `dw9714` VCM and autofocus; front **OV08D10** (`0x5608`) |

## Partitions and boot

The device **does not boot with UEFI or U-Boot**: it boots with the Android
`boot.img` in the A/B slots, and from there the Arch rootfs is chained.

```
ABL (Qualcomm bootloader)
  └─ boot_a / boot_b        (Android boot.img; the kernel and initramfs go here)
       └─ initramfs         (Arch init, cmdline rdinit=)
            └─ rootfs        (ext4 on userdata; the Omarchy system)
                 └─ Hyprland + Quickshell
```

| Partition | Purpose |
|---|---|
| `boot_a` / `boot_b` | A/B slots. Each holds a `boot.img` with the kernel and the initramfs |
| `dtbo` | Device tree overlays (panel, touch, audio…). The project repacks them with `fdtoverlay` |
| `userdata` | ext4 rootfs with Arch + Omarchy. This is what gets restored when flashing |
| `misc` | BCB (boot control block): the slot counter and the boot flag |
| `vbmeta_boot` | Boot verification (the project works with the unverified image) |

The project **does not rewrite the ABL**: it uses the one shipped in the ROM and flashes only
`boot`/`dtbo`/`userdata`. The `misc` in `reboot-bootloader` and the ext4 with ~908 errors
(measured on 26 Sep, see `docs/base/B-arranque-arch-uke.md`) are the reason for the rules in `docs/proyecto/REGLAS.md`.

## Slots

The `misc` (BCB) holds the retry counter for each slot. The project's rule:
**≤ 2 writes per day**, and if the counter of the **active slot** (not of a specific one) drops below 3,
that day is read-only. The slot state is read with `qbootctl` (`Successful N`), not by reading
`slot-retry-count` by hand. Active slot on 22 Oct: **`_a`**, with `boot_b` as rollback.

## Base ROM

The project's reference image is the **HyperOS fastboot ROM** for the
`uke` variant, version `OS3.0.303.0.WOZEUXM`. From it come:

- `NON-HLOS.bin` (`modem` partition, FAT16) → WPSS (Wi-Fi), ADSP, CDSP.
- `vendor`, `odm` and `/vendor/firmware_mnt` → audio ACDB, `.fsm` files for the FS19xx amplifiers, camera configs, sensor calibration.

**None of that is versioned in this repo.** The scripts cite each file by its
sha256 and its origin; see the "What is NOT in this repo" section of [`BUILD.md`](BUILD.md).

## Kernel

There are **two lineages**, and it is worth not confusing them:

| Lineage | Base | When | Status |
|---|---|---|---|
| **palawan** | [palawan-mainline/linux](https://codeberg.org/palawan-mainline/linux), branch `palawan/v7.2-rc2` | 26 Sep → 17 Oct | **Historical.** Its patches are in `build/gates/patches/` and its recipe in `build/gates/BUILD-RECIPE-DORADA.md` |
| **senemos** | [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) (MIT), commit `43e4036e`: Linux 7.2.9 + 78 patches, native DPU/DSI display for the o82 panel | 17 Oct → today | **Current.** The project's own patches are added on top |

On 22 Oct the `7.2.9-senemos.1.4054.3-ouke5` variant (v6) was running; in Dec 2026 `-ouke10` (v8e, see [`ESTADO.md`](ESTADO.md)) is running. The exact state of each
build is in [`docs/proyecto/ESTADO-VIVO.md`](docs/proyecto/ESTADO-VIVO.md) and in
[`docs/informes/`](docs/informes/).

⚠️ **7 units are conditioned on `ConditionKernelVersion=*senemos*`** (`uke-wifi`, `uke-carga`,
`uke-bt`, `uke-audio`, `uke-audio-amps`, `uke-tapa` and `uke-usb-gadget-late`), and an eighth
(`10-senemos-off.conf`) does the opposite: it disables the old `adsp` on senemos. With a kernel from
another lineage they are **silently skipped**: the tablet boots, but without Wi-Fi, BT, audio, charging or the cover.

## Modules

The project's own modules (touch, pen, cover, BT, audio, cameras) are **out of tree**:
they are built separately and loaded as `.ko` from `extra/`. Their sources
are in `deploy/<tema>/`, their build scripts in
`build/gates/`, and the `.ko` files **are not versioned**.

## Interfaces

| Interface | Purpose |
|---|---|
| `wlan0` | Wi-Fi (ath11k) |
| `hci0` | Bluetooth (uart, with a patched `hci_uart`) |
| `usb0` / RNDIS | Backup SSH over USB (`192.168.42.x`, the standard Android range) |
| Tailscale | Remote access to the tablet (node `uke`) |
| `hw:UKE,2` | Capture PCM for the internal microphone (SoundWire WCD9395) |

## Sources for this data

- `docs/base/A-port-omarchy-aarch64.md` — what to rebuild for aarch64.
- `docs/base/B-arranque-arch-uke.md` — initramfs, cmdline, BCB, slots.
- `docs/base/E-paquetes-aarch64-soc.md` — SoC packages and their sources.
- `docs/informes/` — reports per cycle, with the evidence for each measurement.
