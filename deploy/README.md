# deploy/ — compatibility only (since 6-Dec-2026)

**English** · [Español](README.es.md)

Each `deploy/<x>` is now a **symlink** to its place in `capas/` or `herramientas/` (full table in `capas/README.md`).
They exist so that nothing breaks that cites the old paths: the old NOTES and reports, `build/rootfs/deploy`,
`$R/deploy/…` in scripts of `build/gates/`, sessions with the old path in their head, and the `uke-sonda.service` unit of the PC.

**Do not create anything new here.** New things go in their layer. They may be removed when
`git grep -nE '(\$R|toplevel\))/deploy/|deploy/turno/'` finds nothing live outside `docs/notas`, `docs/ledger`,
`docs/informes` and `build/`.
