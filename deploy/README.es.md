# deploy/ — solo compatibilidad (desde el 6-dic-2026)

[English](README.md) · **Español**

Cada `deploy/<x>` es ahora un **symlink** a su sitio en `capas/` o `herramientas/` (tabla completa en `capas/README.md`).
Existen para que no se rompa lo que cita las rutas viejas: las NOTAS y los informes antiguos, `build/rootfs/deploy`,
`$R/deploy/…` en scripts de `build/gates/`, sesiones con la ruta vieja en la cabeza y la unidad `uke-sonda.service` del PC.

**No crees nada nuevo aquí.** Lo nuevo va en su capa. Se podrán retirar cuando
`git grep -nE '(\$R|toplevel\))/deploy/|deploy/turno/'` no encuentre nada vivo fuera de `docs/notas`, `docs/ledger`,
`docs/informes` y `build/`.
