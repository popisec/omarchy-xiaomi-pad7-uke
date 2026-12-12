# Layer 3 — desktop and shell (`3-escritorio/`)

**English** · [Español](README.es.md)

Everything that is seen and touched in the graphical session: Omarchy (Hyprland + Quickshell), the own patches on top of Omarchy, the
omamobile mobile UX, the serpbar bar, the on-screen keyboard and the gestures. It is tested **on the tablet, not on the PC** (rule 8),
with the `pantalla` turn, and by checking with `hyprctl` that the active window is the one being touched (rule 9).

Layer order within the desktop, from bottom to top: `omarchy` (installation) → `uke-omarchy` (patches and updater,
pacman package) → `omamobile-tablet` (active UX) → keyboard and gestures. **serpbar and omamobile do not coexist**: do not redeploy
`serpbar-tablet` while omamobile is active (ESTADO-VIVO, 5-dic).

## `shell/`

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `omarchy/` | Offline installation of Omarchy and the GPU (packages from `build/stage-escritorio` + `manifest/`) | `./deploy.sh check\|plan\|all --go` | base installed; today Omarchy 4.6.0 (ESTADO-VIVO) |
| `uke-omarchy/` | Pacman package: series of `parches/` on top of Omarchy (hook), `uke-update` (protects `omarchy update`), **automatic updater** (`uke-actualizador`, bar widget) | `./deploy.sh` (requests the turn), `test/` | 0.3.x active (ESTADO-VIVO, 6-dic) |
| `omamobile-tablet/` | omamobile mobile UX (44 px bar, home with widgets, quick settings, switcher) + own `widgets/` (`uke.koi`, Navidrome…) | `./deploy.sh apply\|comprobar` | **active** (ESTADO-VIVO, 5–6-dic) |
| `serpbar-tablet/` | serpbar bar (`USUARIO.serpbar`) adapted to the tablet; single source of serpbar | `./deploy.sh comprobar\|apply` | withdrawn from use by omamobile; do not redeploy without review |
| `plugins-tablet/` | Fixes to the Omarchy shell and plugins ported from the laptop | `./deploy.sh check\|apply\|revert` | see README (22-oct) |

## `teclado-y-gestos/` (keyboard and gestures)

| Folder | What it is | Deployment | Status (source) |
|---|---|---|---|
| `touch-mode/` | Floating ES/US keyboard with prediction (fork `omarkyy.tablet`, `osk-daemon.c`) + 2/3/4-finger gesture daemon (`uke-gestures.py`) | `./deploy.sh check\|test\|apply` | in use (ESTADO-VIVO: 3/4-finger gestures) |
| `escritorio-tactil/` | Finger-friendly desktop: Hyprland `tablet.lua`, `uke.launcher` launcher, OSK adjustment steps, e2e tests (`mt-inject.py`) | `./deploy.sh check\|hypr\|…` (uses `../touch-mode`) | in use (ESTADO-VIVO, "Pantalla y táctil") |
| `teclado-es/` | `input.lua`: ES keyboard layout for Hyprland | copy to `~/.config/hypr/` | see ESTADO-VIVO |
| `dictado/` | Offline dictation for the keyboard (sherpa-onnx + Parakeet TDT 0.6B; `uke-dictar`) | `./deploy.sh apply` | active (ESTADO-VIVO, "Dictado") |

## `fases-t/` — phases T1–T5 of 18-oct (historical)

First touch adaptation, in phases, before omamobile. They are kept under their names because the October NOTES cite them
that way. Much of what they did was replaced by `touch-mode`, `escritorio-tactil` and omamobile: **do not reapply them without reading
their README and the current state.**

| Folder | Phase | What it did |
|---|---|---|
| `tablet-t1/` | T1 + T6a | Sizes for the finger (`shell.toml`, `looknfeel.lua`) and a cheap diary; `apply` with a prior copy in `/root/backup-t1-*` |
| `tablet-t2-rotacion/` | T2 | Manual rotation (`uke-rotate`) and volume key (`uke-vol-key`) |
| `tablet-t3-osk/` | T3 | On-screen keyboard squeekboard (`uke-osk-toggle`, `es_wide`); later disabled by `touch-mode` |
| `tablet-t4-gestos/` | T4 | Edge gestures (`uke-gestures.py` v1); replaced by the v2 daemon of `touch-mode` |
| `tablet-t5/` | T5 | Touch launcher (nwg-drawer), touch apps (Firefox with policies, nautilus, papers…), sizes |
