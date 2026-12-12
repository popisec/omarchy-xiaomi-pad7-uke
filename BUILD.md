# Build

**English** · [Español](BUILD.es.md)

What can be rebuilt from this repo, what cannot, and what is needed.

> The repo contains the **code** and the **reports**, not the artifacts. What is reproduced here is the
> **kernel source tree** (with its config and its patches); what is **not** reproduced is the `boot.img`, the
> base image of the rootfs, the initramfs and the Omarchy packages, because they are manufacturer material or
> material that is too heavy and contains data that must not be published (see §2).

## 1. What is reproducible

| What | How | Notes |
|---|---|---|
| Arch ARM rootfs + Omarchy | `build/rootfs/mk-rootfs-l76.sh`, `capas/3-escritorio/shell/omarchy/deploy.sh` | Needs the base rootfs and the manufacturer blobs (see §4) |
| Own modules (touch, stylus, lid, BT, audio, cameras) | `build/gates/compilar-panel-o82.sh` and siblings | They build against the kernel tree; the `.ko` files are produced outside git |
| DT overlays (`dtbo`) | `capas/0-kernel/carga-adsp/mkdtbo-s28*.py` | The **base** of the overlay (an Android `dtbo`) is not published: see §2 |
| `boot.img` | `build/gates/repack-*.py` | Starts from an **external** `boot.img` (see §2), not from the repo |
| Shell plugin (on-screen keyboard, bar, charger) | `capas/3-escritorio/shell/plugins-tablet/deploy.sh`, `.../touch-mode/deploy.sh` | QML + Python, no manufacturer dependencies |

## 2. What is NOT reproducible (and why)

> **Summary, for anyone who only wants to know whether they can boot their tablet: almost, but not quite.**
> The **kernel source tree is already reproducible** (official tarball + public upstream + own patches; 78 patches
> applied cleanly, config valid with `olddefconfig`). **Four** things are still missing to reach the desktop, and the
> kernel that is rebuilt is the `-ouke5` from October:
>
> 1. the **`initramfs`** of the live variant (its generator is not versioned; `build-ouke5.sh` builds with `--sin-initramfs`),
> 2. the **base of the `boot.img`**, which is manufacturer material (how to extract it is published: `extraer-boot-base.sh`),
> 3. the **.pkg files of the Omarchy layer** (342), which are not published,
> 4. the **loading firmware** (56 blobs), which is manufacturer material and is not redistributed.
>
> The December kernels (v8e `-ouke10`, v8g `-ouke11`) come from a tree rebuilt by hand that is **not** reproduced in full
> from what is published: [`build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md`](build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md).

### 2.1 The kernel: two lineages

| Lineage | What it is | Status |
|---|---|---|
| **palawan** (26 Sep → 17 Oct) | Branch `palawan/v7.2-rc2` of [palawan-mainline](https://codeberg.org/palawan-mainline/linux) + the patches in `build/gates/patches/`. Its build scripts are `build/gates/build-k*.sh` and its forensic recipe is `BUILD-RECIPE-DORADA.md` | **Historical** |
| **senemos** (17 Oct → today) | [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) (MIT) @ `43e4036e`: Linux 7.2.9 + 78 patches, with **native DPU/DSI display** for the o82 panel. The scripts are `build/gates/flash-senemos-v*.sh` | **Current** |

The kernel that was booting on 22 Oct 2026 was `7.2.9-senemos.1.4054.3-ouke5` (v6), in slot `_a` (in Dec 2026 it runs `-ouke10`, v8e, which is not reproduced in full from what is published: see [`ESTADO.md`](ESTADO.md)).

**What is published from the current lineage**: its `.config` (`capas/0-kernel/config/senemos-ouke5.config`),
its **own patches** on top of that tree (`build/gates/senemos/patches/0001-*`,
`capas/2-sistema/multimedia/camaras/patches/0045-*`, `0046-*`, and the audio ones in
`capas/2-sistema/multimedia/audio/kernel/`) and the **recipe to rebuild the tree**:
[`build/gates/senemos/reproducir-arbol.sh`](build/gates/senemos/reproducir-arbol.sh).

⚠️ **What does NOT get all the way through**: the tree is rebuilt and `build/gates/senemos/build-ouke5.sh`
compiles it, but **packaging** it into a bootable `boot.img` needs the `initramfs` of the live variant
(not published) and the base of the manufacturer's `boot.img`. See §2.4.

**The palawan lineage was not reproducible from the repo either**, and its forensic analysis explains why:
the «golden» build came from `build/kernel-pokes/k18-tree/`, a **gitignored** tree with no `.git` of its own
holding the accumulated K18→K49 pokes, and `palawan-mainline` is **not** the same code (a diff of 23
files). The `7.2.0-rc2-palawan+` banner was not a configuration difference either: the `+` was added by
`scripts/setlocalversion` because the tree was a **dirty** git repo. This is documented in
[`build/gates/BUILD-RECIPE-DORADA.md`](build/gates/BUILD-RECIPE-DORADA.md) and in
`docs/informes/kernel/FORENSE-BUILD-20261006.md`.

### 2.2 The other three missing items

| Missing | Where it comes from today | Why it is not in the repo |
|---|---|---|
| Kernel source tree | ✅ **already reproducible**: `build/gates/senemos/reproducir-arbol.sh` (official kernel.org tarball + public upstream + own patches) | — |
| Current kernel `.config` | ✅ **already versioned**: `capas/0-kernel/config/senemos-ouke5.config` (passes `olddefconfig` without changing a line) | — |
| **Compiling the kernel** | ✅ `build/gates/senemos/build-ouke5.sh` produces an `Image.gz` with the vermagic `7.2.9-senemos.1.4054.3-ouke5` | needs the initramfs, or build with `--sin-initramfs` |
| Base rootfs image | ❌ **not published**: it contains the manufacturer's firmware (adsp, cdsp, wpss), the root password hash, the SSH host keys and paths from the environment of whoever built it — exactly what this repo's policy says not to redistribute. The **recipe** is published (§2.4) | — |
| Base of the `boot.img` | ❌ **not published**: it is extracted from the tablet itself with `build/gates/senemos/extraer-boot-base.sh` (`fastboot fetch boot`) | Manufacturer material |

### 2.3 What is there and does work

- The kernel **patches**, with their context and history.
- The **DT overlays** (`capas/0-kernel/carga-adsp/mkdtbo-*.py`), except the base image.
- All the **deployments** to the tablet (audio, bt, touch, stylus, cameras, battery, charging,
  suspend, lid, wifi, omarchy, plugins), with their `deploy.sh` and their sha256 manifests.
- The **services** and the `bootguard`, which is what makes the Omarchy session start on its own.
- The **documentation** of each cycle, with the evidence.

### 2.4 What a third party would need in order to reproduce it

1. ✅ **Done**: the kernel source tree is reproduced with
   [`build/gates/senemos/reproducir-arbol.sh`](build/gates/senemos/reproducir-arbol.sh)
   (official kernel.org tarball + public upstream + own patches), and the `.config`
   is versioned. Verified: 11 differences across ~80,000 files.
2. The **base rootfs image**: it is *built*, not published. Publishing the image would include
   the manufacturer's firmware, the root password hash, the SSH host keys and paths from the environment of whoever made it. What is published is the recipe (`build/rootfs/mk-rootfs-l76.sh` and
   `build/gates/prepara/install-omarchy-uke.sh`).
3. The base `boot.img` is **also not published** (manufacturer material; the CI blocks it). What is published is
   `build/gates/senemos/extraer-boot-base.sh`, which extracts it from the tablet with `fastboot fetch boot`.
4. Pin the toolchain (see §3) with its provenance. ⚠️ The kernel config contains `CONFIG_CC_VERSION_TEXT="clang version 23.1.3"`, but the reference build was made with
   **23.1.1**: the banner (and with it the sha values that the flashing gates compare) changes.
5. Version the initramfs generator of the live variant (`mkcpio-k52b2`). The build script for ouke5
   is already there (`build/gates/senemos/build-ouke5.sh`).

## 3. Host requirements

For kernel builds (the reference host is an x86_64 machine running Arch):

| Tool | Version | Purpose |
|---|---|---|
| `clang` + `lld` | **23.1.1** (the reference one) | Compiling the kernel. ⚠️ The version **changes the banner** (`CONFIG_CC_VERSION_TEXT`) and with it the gates that compare sha values. Current Arch already ships 23.1.3: either install 23.1.1 separately, or adjust the gates |
| `make`, `bc`, `flex`, `bison`, `libelf`, `openssl` | — | Kbuild |
| `dtc`, `fdtoverlay` | — | Device trees and overlays |
| `abootimg`, `mkbootimg` | — | Packaging `boot.img` |
| `e2fsprogs` (`debugfs`, `e2fsck`) | — | Mounting and repairing the rootfs |
| `python3` | 3.11+ | Analysis and deployment scripts |
| `qemu-user-static` (aarch64) | — | Running ARM tools on the host |

Project rule: **builds are always launched detached**
(`setsid nohup … &`) with `MAKE=/usr/bin/make` and `ARCH=` set explicitly, because in
the foreground `make` can be a silent no-op, and an «OK» build that is empty is
indistinguishable from a good one.

## 4. The blobs to bring in from outside

None of them are versioned. Each script that needs them cites the **sha256 and origin**:

| What | Where it comes from |
|---|---|
| WPSS / ADSP / CDSP firmware | `NON-HLOS.bin` from the HyperOS fastboot ROM `OS3.0.303.0.WOZEUXM` (`modem` partition, FAT16, opened with `7z`) |
| Audio ACDB, FS19xx `.fsm`, camera configs, sensor calibration | `vendor`, `odm` and `/vendor/firmware_mnt` of the tablet |
| `qca/msbtfw11.mbn`, `ath11k/WCN6750/hw1.0/board-2.bin` | Arch `linux-firmware` (already free software) |
| `boot.img`, `dtbo.img`, `vendor_boot` | The tablet itself or its ROM |

And the `PKGBUILD` files in `build/pkg/`, which carry the sha256 of each blob.

### What is NOT in the repo (and where to get it)

No firmware (`.mdt/.bNN/.mbn/.bin`), no audio ACDB, no amplifier `.fsm`, no `.ko` modules, no
`boot.img`/`dtbo.img`/`vendor_boot`, no Android dumps. To reproduce it:

1. **Official Xiaomi ROM** for the Pad 7 (HyperOS fastboot ROM for the `uke` variant; the one used here is
   `OS3.0.303.0.WOZEUXM`). From `NON-HLOS.bin` (`modem` partition, FAT16, opened with `7z`) come WPSS (Wi-Fi), ADSP and
   CDSP. See the header of `build/pkg/uke-fw-radio/PKGBUILD` and `build/pkg/uke-gpu-firmware/PKGBUILD`.
2. **Your own tablet running Android** (with `adb` and, for some paths, root): `vendor`, `odm` and `/vendor/firmware_mnt`
   provide the rest (ACDB, FS19xx `.fsm`, camera configs, sensor calibration). The READMEs in `capas/2-sistema/multimedia/audio/` and `camaras/`
   state which exact file and with which sha256.
3. **Arch `linux-firmware`** for what is already free (`qca/msbtfw11.mbn`, `ath11k/WCN6750/hw1.0/board-2.bin`).
4. **Omarchy for aarch64**: the `pkgs.omarchy.org` repo (see `docs/base/A-port-omarchy-aarch64.md` and
   `docs/base/G-auditoria-documental.md` §3.1).

## 5. Verifying the clone without the tablet

```sh
make check        # file references, duplicates and script syntax
make help         # all the shortcuts
```

And the CI (`.github/workflows/ci.yml`) checks on every push that no secrets get in, that no manufacturer blobs are versioned, that the tree respects `.gitignore`, that no reference to a repo file breaks, and that there are no duplicate files.

## 5-bis. What a third party CAN do today

- **Read and understand the port**: the 7 starting reports, the phased plan, the working log and the reports per cycle.
- **Audit the kernel patches** and the DT overlays.
- **Review and re-run the deployments** on a tablet that already has Arch installed: the `deploy.sh` files carry their gates (sha256 of what they install, module vermagic, firmware present).
- **Rebuild and compile the `-ouke5` kernel** with `build/gates/senemos/` and the own modules built against it.

What it **cannot** do is boot the tablet from scratch with what is here: the initramfs of the live variant, the base of the `boot.img`, the 342 `.pkg` files of the Omarchy layer and the 56 loading-firmware blobs (§2) are missing, and the December kernel is not reproduced in full.

## 6. Phases of the port

The executable plan, with the order and the measurable «done» criteria, is in
[`docs/base/F-plan-por-fases.md`](docs/base/F-plan-por-fases.md) (F0–F8, 32 risks, 20 owner decisions (D1–D20)),
and its index is in [`docs/base/G-auditoria-documental.md`](docs/base/G-auditoria-documental.md).
