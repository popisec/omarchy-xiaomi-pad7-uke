# Layer 0 — kernel, firmware and dtbo (`0-kernel/`)

**English** · [Español](README.es.md)

What lives **inside the kernel** or is loaded before there is a useful rootfs. It is the most expensive layer: a mistake here
burns slot attempts. Before touching anything, read `docs/proyecto/AGENTS.md` → "Reglas de trabajo", "Reglas de método" and "Presupuesto de operación"
(work rules, method rules and operation budget).

**What is on the tablet now:** see `docs/proyecto/ESTADO-VIVO.md` (section "Aparato"), not this file. The shas of the good pairs
are in `build/gates/SHA-BUENOS.txt` and their copies in `build/backup-par-bueno/`.

| Folder | What it is | Notes |
|---|---|---|
| `config/` | Kernel configs for `senemos` per version (`.config`, fragments) | `build/kernel-config` points here |
| `configs-k52/` | Configs of the k52 series (L0–L29 bisection, historical) | `build/kernel-configs-k52` |
| `trees/` | Light source trees/patches (`linux-senemos-20261017`, `linux-l76r-20261017`) | `build/linux-*` |
| `pokes/` | Real build tree (7.3 GB, **outside git**: derived; rebuilt with `build/gates/build-pokes.sh`) | `build/kernel-pokes` |
| `carga-adsp/` | ADSP firmware (blobs outside git, cited by sha in `adsp-fw.sha256`), modules `mods-7.2.0-rc2-palawan`, generators `mkdtbo-s28x.py`, pre-registrations L43–L48/S282–S286, `uke-adsp-load.sh` + `uke-adsp.service` | formerly `charge` → here |
| `guardas/` | `etc/modprobe.d/uke-senemos-guard.conf`: blacklist of modules not yet tested on the current kernel (prevents boot loops from autoload) | installed by hand |

## How it is built and flashed

1. Compile on the PC, **detached** (`setsid nohup … &`, `env MAKE=/usr/bin/make ARCH=arm64`): scripts `build/gates/build-*.sh`.
2. Package: `build/gates/repack-*` → `build/bootimg/boot-uke-senemos-<ver>.img` (+ `.sha256` and report).
3. Pre-register the sha in `docs/ledger/FLASH-LEDGER.md` (new row) **before** flashing.
4. Flash with gate: `build/gates/flash-senemos-<ver>-gated.sh` (it includes its own `--rollback`). dtbo: `fdtoverlay` + `herramientas/flash/uke-dtbo-check.py`.
5. Console armed beforehand (`herramientas/flash/uke-console-cap.sh`) and watcher (`herramientas/flash/uke-fastboot-watch.sh`).

Modules that do not go in the boot.img (audio, BT, cameras, lid…) are in layer 2, in the component that uses them.
