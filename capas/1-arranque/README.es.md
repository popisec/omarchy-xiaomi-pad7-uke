# Capa 1 — arranque

[English](README.md) · **Español**

Del kernel recién arrancado al escritorio: que el arranque no entre en bucle, que el slot A/B quede marcado como bueno, que
un cuelgue se recupere solo y que el escritorio se levante aunque el cmdline del boot.img diga `multi-user.target`.

El boot.img, el initramfs y los gates de flash viven en el taller: `build/bootimg/`, `build/init/` (`ukeinit-arch`,
initramfs), `build/slot/` (qbootctl aarch64), `build/gates/` (`flash-*-gated.sh`, `bcb-clean-8192.py`, pre-registros).
Teoría: `docs/base/B-arranque-arch-uke.md`; informes en `docs/informes/arranque-flash/`.

| Carpeta | Qué es | Cómo se despliega | Estado (fuente) |
|---|---|---|---|
| `arranque/` | `uke-bootguard` (guarda anti-bucle), `uke-desktop.service` + `uke-desktop-start` (levanta greetd), interruptores `/etc/uke/no-*` (`LEEME`) | `./deploy.sh check\|status\|verify\|apply\|revert\|safe-mode` (`check`/`verify` sin tablet); `test-bootguard.sh` | activo: el escritorio lo arranca `uke-desktop.service` → greetd (ESTADO-VIVO, 5-dic) |
| `arranque-slot/` | `uke-boot-ok.service`: `qbootctl -m` 90 s después de un arranque sano (si no, el ABL gasta `slot-retry-count` y a los 7 salta a Android) | copiar `root/` y `systemctl enable` | activo (ESTADO-VIVO: slot `_a`, `Successful 1`) |
| `watchdog/` | `50-uke-watchdog.conf`: systemd acaricia el watchdog de Gunyah (32 s); un cuelgue reinicia la tablet en ~45 s | copiar y `systemctl daemon-reexec` | activo desde 28-oct (ESTADO-VIVO) |

Ojo: un cambio aquí puede dejar la tablet sin escritorio o sin SSH. Antes, `safe-mode` y consola armada; ver
`docs/ledger/LECCIONES.md` (bucle por autoload: ronda 39).
