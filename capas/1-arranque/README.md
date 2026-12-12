# Layer 1 — boot (`1-arranque/`)

**English** · [Español](README.es.md)

From the freshly booted kernel to the desktop: the boot must not loop, the A/B slot must be marked as good, a hang must recover
on its own, and the desktop must come up even if the boot.img cmdline says `multi-user.target`.

The boot.img, the initramfs and the flash gates live in the workshop: `build/bootimg/`, `build/init/` (`ukeinit-arch`,
initramfs), `build/slot/` (qbootctl aarch64), `build/gates/` (`flash-*-gated.sh`, `bcb-clean-8192.py`, pre-registrations).
Theory: `docs/base/B-arranque-arch-uke.md`; reports in `docs/informes/arranque-flash/`.

| Folder | What it is | How it is deployed | Status (source) |
|---|---|---|---|
| `arranque/` | `uke-bootguard` (anti-loop guard), `uke-desktop.service` + `uke-desktop-start` (starts greetd), switches `/etc/uke/no-*` (`LEEME`) | `./deploy.sh check\|status\|verify\|apply\|revert\|safe-mode` (`check`/`verify` without the tablet); `test-bootguard.sh` | active: the desktop is started by `uke-desktop.service` → greetd (ESTADO-VIVO, 5-dic) |
| `arranque-slot/` | `uke-boot-ok.service`: `qbootctl -m` 90 s after a healthy boot (otherwise the ABL burns `slot-retry-count` and at 7 falls back to Android) | copy `root/` and `systemctl enable` | active (ESTADO-VIVO: slot `_a`, `Successful 1`) |
| `watchdog/` | `50-uke-watchdog.conf`: systemd pets the Gunyah watchdog (32 s); a hang reboots the tablet in ~45 s | copy and `systemctl daemon-reexec` | active since 28-oct (ESTADO-VIVO) |

Warning: a change here can leave the tablet without a desktop or without SSH. Beforehand, use `safe-mode` and an armed console; see
`docs/ledger/LECCIONES.md` (boot loop from autoload: round 39).
