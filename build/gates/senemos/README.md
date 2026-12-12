# `build/gates/senemos/` — reproducing the port's kernel

**English** · [Español](README.es.md)

The kernel the tablet runs **is not a blob**: it is rebuilt from public, verified
sources. Here is the recipe, and it is **tested**: it was run from scratch and the
resulting tree matches the one used to compile.

## Where each piece comes from

| Piece | Source | Verification |
|---|---|---|
| Kernel base code | `https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.2.9.tar.xz` | sha256 `b4c5dfbe51a364a6c7f03869200f88c8e1f77403539005f14b7fc6bc91b8d8ba`, **identical to the official, signed kernel.org release**, and the same one declared by the upstream manifest |
| Project display patches and sources | [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) (MIT), commit `43e4036e` | The script checks the sha256 of the **44 patches in the series and 3 configs** against the upstream's own `manifests/linux-7.2.9.json`. The **34 boot/display patches** that the upstream applies afterwards are checked with `git apply --check` first, but **without sha check** |
| Kernel config | [`../../kernel-config/senemos-ouke5.config`](../../kernel-config/senemos-ouke5.config) | Its sha **changes with every edit** (the initramfs path is relative to the repo); check it with `sha256sum`. `instalar-config.sh` says so when it installs it |
| The project's own patches | this directory and `deploy/*/kernel/` | see below |

## How to reproduce it

```sh
# 1) the source tree (downloads the official tarball and clones the upstream)
bash build/gates/senemos/reproducir-arbol.sh --dest build/kernel-pokes/senemos-7.2.9

# 2) the project's OWN patches
bash build/gates/senemos/deltas-senemos.sh

# 3) put the published config in the build directory
bash build/gates/senemos/instalar-config.sh build/kernel-pokes/senemos-build

# 4) compile (see capas/2-sistema/multimedia/audio/kernel/build-senemos-v4.sh)
```

The versioned config has the initramfs path **relative** to the repo
(`build/init/uke-k34-fw-k52b2-initramfs.cpio.gz`) so that the file is the same on
any machine and does not carry the path of whoever compiled it;
`instalar-config.sh` copies it into the build directory and turns it into an
absolute path, which is how kbuild resolves it.

`reproducir-arbol.sh` **does not run any upstream script**: it manually replicates
its preparation steps (those of the spec's `%prep` and the three `prepare-*.sh`),
checking the sha of each file against the upstream manifest. It is the same
precaution taken when the clone was first inspected.

## Reproduction status (verified on 23-oct-2026)

Run from scratch on this repo, the resulting tree was compared with the port's
local tree (`build/kernel-pokes/senemos-ouke5/linux-7.2.9`, which is on the
author's machine and **is not published**):

| | |
|---|---|
| Files in the tree that differ | **11 of 94,889** |

> ⚠️ **This comparison cannot be verified from the repo**: the reference tree was never
> published (it is GBs of compilable tree, and `.gitignore` excludes it). What **can** be
> verified by a third party is what the table below shows: that the reproduction applies
> 78 clean patches and produces a `config` that `olddefconfig` does not change.

| File | Result |
|---|---|
| `arch/arm64/kernel/uke-abl.c` | **identical** (with `patches/0001-uke-abl-verdict-panic.patch`) |
| `drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c` | **identical** (with the audio patches 0002+0004) |
| `drivers/regulator/qcom-rpmh-regulator-uke.c` | **identical** (with the camera patch 0045) |
| `panel-xiaomi-o82.c`, `o82-data.h`, `dpu_10_1_sm7675.h`, `uke-display-smmu.c`, `cliffs-display-icc.h`, `qcom-uke-display.h`, `uke-abl-native.h`, `uke-native-display.h` | **identical** |
| The 4 generated `.dts` files | Differ **only in the clone path** that appears in their `cpp` comments |

The 11 remaining differences, and why:

1. `uke-abl-overlays.h` — 45 bytes of the **USB** overlay (the author's `dtc` was
   a different version). The **UFS** blob matches byte for byte.
2. `native-generated/display*.dts`, `ufs.dts`, `usb.dts` — only the clone path
   in the `cpp` comments.
3. `native-generated/reproducir-SHA256SUMS` — the sums, logically.
4. `native-generated/ouke1/`, `native-generated-v2/` — the author's iterations
   that are not rebuilt (history).
5. `senemos-adaptation/patches/series` — the author added 0045 to the series.
6. `senemos-adaptation/patches/0045-uke-rpmh-camera-rails.patch` — the camera patch,
   which is **already versioned** in `capas/2-sistema/multimedia/camaras/patches/`;
   here it is only copied into the tree.

⚠️ **A caveat about 0046** (camera IFE SMMU): the local tree `senemos-ouke5` is
**from 17-oct** and **does not include it** — the patch is from 20-oct and was
applied to a later tree. That is why the reproduced tree, with 0046 applied, has
*more* camera code than the author's. It is not a discrepancy.

## The project's own patches

| Patch | What it is | Where |
|---|---|---|
| `0001-uke-abl-verdict-panic.patch` | **The ABL's silent hang**: if the bootloader hands over a foreign device tree, upstream spins forever in `cpu_relax()` before any console exists (a silent hang that only ends with a physical reset). This patch records the verdict and calls `panic()` from an `early_initcall`, so the tablet reboots and the slot counter records the failure | `build/gates/senemos/patches/` |
| `0002` + `0004` | SIDs for LPASS and for the ADSP's FastRPC compute-cb | `capas/2-sistema/multimedia/audio/kernel/` |
| `0045` + `0046` | Camera rails and the IFE SMMU | `capas/2-sistema/multimedia/camaras/patches/` |

`0001` was **only in the port's local tree**: nobody else could reproduce it
without the tablet. It is now versioned and applies cleanly on the reproduced tree.

## What stays outside the repo

- The **`initramfs`** (`build/init/uke-*-initramfs.cpio.gz`): it is generated by
  `build/gates/mkcpio-*.py`, which are **not** versioned today (`mkcpio-k50` and
  `mkcpio-k51` are, but `k52b2` is not).
- The **base rootfs image** (4 GB): **not published**. It contains the vendor
  firmware, the root password hash, the SSH host keys and paths from the environment
  of whoever built it. The recipe is published instead (`../../../BUILD.md` §2.4).

## The base `boot.img`: how to extract it, and why it is not here

The `boot.img` is **vendor material**: the project's policy ([`BUILD.md`](../../../BUILD.md), "What is NOT
in the repo") is not to redistribute it, and CI blocks it. What is published is **how to
extract it** and which sha to check it against:

```sh
# with the tablet in fastboot
bash build/gates/senemos/extraer-boot-base.sh --out build/bootimg/boot-base.img
```

The expected sha256 (the one for the base used by the port's repack) is
`e3c60969269c0b36f23a37db5b1772128891232517c8d7979bd967b88acab206`, and the script
checks it. Note: what comes off the tablet is the **original** Android `boot`; the
port's intermediate (`boot-s240-mem2g.img`, with the reduced-memory kernel) is
generated with the repack scripts.
