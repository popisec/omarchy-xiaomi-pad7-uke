# Layer 4 — applications (`4-apps/`)

**English** · [Español](README.es.md)

Own and third-party apps on the tablet, and what is needed for them to work well with a finger and over the tailnet. The status of
each app (versions, packages, shas) is in `docs/proyecto/ESTADO-VIVO.md` → "Apps y servicios" (apps and services). **Nothing is compiled on the tablet** (rule 6):
our own apps are compiled on the PC (see `uke-notes-cross/`) and copied by sha256.

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `resto-apps/` | `uke-tailnet` (per-app tailnet egress), launchers for touch, forwarding to Navidrome (`uke-navidrome-fwd`), `uke-movil` | `./deploy.sh apply\|navidrome` | see the header of `deploy.sh` |
| `grayjay/` | Grayjay from Flathub aarch64 | steps in the README (`sistema` turn) | installed (6-dic) |
| `nextcloud-cmd/` | `nextcloudcmd` + timer, no window | see README | active (ESTADO-VIVO, "Nextcloud") |
| `nextcloud-selectiva/` | Selective sync with the graphical client (only `Carpeta-sync`) | `./deploy.sh` | replaced by `nextcloud-cmd` (ESTADO-VIVO: graphical client removed from autostart) |
| `cc-oc-steam/` | `uke-steam` (native arm64 client of the Steam Frame) and its Big Picture, Claude Desktop (arm64 PKGBUILD), OpenCode launchers and icons; gtk2 patch from AUR | by hand according to each subfolder | installed (ESTADO-VIVO) |
| `uke-notes-cross/` | Compile `uke-notes` (repo `notas-nueva`) for aarch64 on the PC: CMake toolchain, sysroot, gestures | `./build.sh` → package → copy | see ESTADO-VIVO ("Notas") |

Apps with their own repository (native Immich, sp-nativo, app-estudio, notas-nueva) live in their repos, not here; this layer
only keeps how they are integrated into the uke.
