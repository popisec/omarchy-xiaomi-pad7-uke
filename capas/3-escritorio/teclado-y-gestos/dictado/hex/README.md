# Hex (dictado) a demanda en la uke

Copia versionada (6-dic-2026) de lo que hay en la tablet desde el **10-nov-2026** (mtime de los ficheros;
no había nota ni commit). Destino: `/home/omarchy/.local/bin/` y `/home/omarchy/.config/systemd/user/`,
dueño `USUARIO-uke`.

**Diseño: `hex.service` está `disabled` a propósito.** Hex ocupa ~1,5 GB de RAM (pico medido 5-dic:
`Consumed … 1.5G memory peak`; el 22-nov earlyoom lo mató con VmRSS 1470 MiB). Por eso no arranca con la
sesión:

- `bin/uke-hex-toggle`: lo que llama el botón pequeño del lápiz (`~/.config/uke-pen.conf`, `pequeno =
  comando …/uke-hex-toggle`). Si Hex no corre, `systemctl --user start hex.service`, espera a que
  `hex status` responda (≤10 s) y hace `hex dictation toggle`; apunta la hora en
  `~/.local/state/hex-last-use`.
- `systemd/hex-idle.timer` (habilitado en `timers.target.wants`) → `hex-idle.service` →
  `bin/uke-hex-idle`: cada minuto, si Hex está activo, en reposo (`capture.state == idle`) y lleva
  ≥ 300 s sin uso, lo para.
- `systemd/hex.service`: la unidad que escribe Hex (`X-Hex-Managed=true`; Hex puede reescribirla al
  actualizarse). `hex.service.d/arena.conf`: `MALLOC_ARENA_MAX=2`.

Comprobado 6-dic: `hex-idle.timer` activo; `systemctl --user start hex` → `hex status` «Hex 3.6.1 …
Capture idle, Model Parakeet v3 (es)» en < 4 s; stop limpio. Un `disabled`/`inactive` tras reiniciar
**no es fallo** (prueba de 5/6-dic).

Instalar a mano (como `USUARIO-uke`, nunca copiar como root dentro del HOME, regla 10):

```bash
install -m755 bin/uke-hex-* ~/.local/bin/
install -m644 -D systemd/hex-idle.service systemd/hex-idle.timer -t ~/.config/systemd/user/
install -m644 -D systemd/hex.service.d/arena.conf ~/.config/systemd/user/hex.service.d/arena.conf
systemctl --user daemon-reload && systemctl --user enable --now hex-idle.timer
```
