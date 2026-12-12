# The boot chain

**English** · [Español](ARQUITECTURA-ARRANQUE.es.md)

How the tablet goes from "power on" to "Omarchy session". Each link says which
file implements it and what can stop it.

```mermaid
flowchart TD
    A["Power button"] --> B["ABL (Qualcomm bootloader)<br/>comes from the ROM, not modified"]
    B -->|"active slot (_a)"| C["boot.img<br/>header + kernel Image.gz + initramfs cpio.gz"]
    B -.->|"other slot"| X["rollback"]
    C --> D["initramfs (Arch init, rdinit= cmdline)"]
    D --> E["e2fsck of the rootfs<br/>REQUIRED before mounting"]
    E --> F["mount userdata (ext4) ro,noload<br/>-> checks /sbin/init -> remount,rw"]
    F --> G["switch_root into the rootfs"]
    G --> H["systemd"]
    H --> I["uke-carga.service<br/>loads ADSP, USB gadget"]
    H --> J["uke-wifi.service<br/>wlan0 (ath11k)"]
    H --> K["uke-bt.service<br/>patched hci_uart"]
    H --> L["uke-audio.service<br/>FS19xx / WCD9395"]
    H --> M["uke-tapa.service"]
    H --> N["uke-touch.service<br/>NT36532 touch"]
    H --> O["uke-desktop.service<br/>starts the Hyprland + Quickshell session"]
    H --> P["uke-bootguard.service<br/>skips what failed on 2 consecutive boots"]
    O --> Q["greetd -> autologin -> Hyprland 0.57 + Quickshell"]
```

## The links, in detail

### 1. ABL → slot

The ABL is Qualcomm's bootloader from the ROM: **it is not rewritten**. It picks
the active slot (`_a` as of 22-oct-2026) and loads that slot's `boot.img`. The
`misc` partition (BCB) holds the retry counter per slot; unless the slot is
marked with `qbootctl -m`, the ABL decrements a retry on every boot and, at 7,
marks the slot *unbootable* and falls back to the other slot. See
[`../build/slot/PROCEDIMIENTO-SLOT.md`](../build/slot/PROCEDIMIENTO-SLOT.md) §3.

### 2. `boot.img`

It is packed by the `repack-*.py` scripts in `build/gates/`. It carries the
Android header (`boot_img_hdr`), the kernel `Image.gz` and the initramfs
(`cpio.gz`).

> ⚠️ **Not reproducible from the repo**: the base is a `boot.img` from the ROM
> that today lives in the external tree `~/trabajo/`. See [`../BUILD.md`](../BUILD.md) §2.2.

### 3. initramfs: `ukeinit`

`build/gates/ukeinit` is the initramfs init. In this order, it does:

1. **`e2fsck` of the rootfs** before mounting. This is not optional: `userdata`
   carries ~908 ext4 errors (measured on 26-sep) and without this the mount fails.
2. Mounts the root as `ro,noload` (so the journal is not triggered), checks that
   `/sbin/init` exists, and does `remount,rw`.
3. `switch_root` into the Arch rootfs.

Everything has an explicit *fallback*: if something fails, it stays at the
console instead of leaving the tablet with a black screen. The `cmdline`
(`rdinit=`) lives in `boot.img`.

### 4. rootfs: Arch + Omarchy

The rootfs lives in `userdata` (ext4). It is built by `build/rootfs/mk-rootfs-l76.sh`
on top of an external base image, and the Omarchy layer
(`capas/3-escritorio/shell/omarchy/`) is applied on top of it, installing the 148
packages of `edge/aarch64` (Hyprland 0.56 with Lua configuration, Quickshell, the shell).

### 5. systemd: the units that matter

| Unit | What it does | Condition |
|---|---|---|
| `uke-carga.service` | Loads the charging chain (ADSP) and brings up the USB gadget | `*senemos*` |
| `uke-wifi.service` | `wlan0` with ath11k (WCN6750 + WPSS) | `*senemos*` |
| `uke-bt.service` | Patched `hci_uart` → `hci0` | `*senemos*` |
| `uke-audio.service` / `uke-audio-amps.service` | FS19xx speakers (TDM) + microphone (WCD9395) | `*senemos*` |
| `uke-tapa.service` | Cover sensor | `*senemos*` |
| `uke-usb-gadget-late.service` | Brings the USB gadget back up late in boot | `*senemos*` |
| `uke-touch.service` | NT36532 touch and BLE stylus | — |
| `uke-desktop.service` | **Starts the Omarchy session** | — |
| `uke-bootguard.service` | Skips what failed on 2 consecutive boots | — |

⚠️ **The 7 units with `ConditionKernelVersion=*senemos*` are silently skipped**
on a kernel from another lineage: the tablet boots and there is no WiFi, BT,
audio, charging or cover sensor, and no warning. (An eighth one,
`10-senemos-off.conf`, does the opposite: it disables the old adsp on senemos.)
See [`../HARDWARE.md`](../HARDWARE.md) §Kernel.

### 6. `uke-bootguard`: the boot guard

`capas/1-arranque/arranque/root/usr/local/sbin/uke-bootguard` is a per-component
state machine (`wifi`, `desktop`, `bt`, `audio`, `audio-amps`, `touch`):

- `begin <n>` (called by the `ExecCondition` of each unit) marks the attempt.
- If the boot does **not** reach `ok`, it counts a failure.
- After 2 consecutive failures, it writes `<n>.tripped` and that component **stops
  starting** until someone runs `uke-bootguard reset <n>`.
- `status` and `reset all` operate on the six names.

It protects the boot, not a late hang: a power cut in the middle of boot does
**not** disable anything (2 in a row are needed).

### 7. The session

`uke-desktop.service` → `uke-desktop-start` → greetd with autologin for the tablet user (since 5 Dec 2026;
sddm until Omarchy 4.6.0, now installed but disabled) → Hyprland 0.57.2 (Lua configuration) + the Quickshell shell.

## What is not in this diagram

- The **custom modules** (touch, stylus, cover sensor, BT, audio, cameras): they
  are built separately and loaded as `.ko` from `extra/`; each `deploy.sh` carries
  its vermagic gate.
- The **`dtbo`**: device tree overlays that are repacked with `fdtoverlay` before
  each flash (`docs/proyecto/REGLAS.md`, §1 «Método», point 1).
- The **tablet layer**: rotation, gestures, the on-screen keyboard and the touch
  desktop, which live in `capas/3-escritorio/teclado-y-gestos/touch-mode/` and `escritorio-tactil/`.
