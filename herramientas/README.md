# herramientas/ — tools that serve all layers

**English** · [Español](README.es.md)

| Folder | Where it runs | What it is | Usage |
|---|---|---|---|
| `turno/` | PC | `uke-turno`: `pantalla` and `sistema` locks between sessions that touch the tablet (rule 1 of AGENTS) | `herramientas/turno/uke-turno estado\|pedir --recurso pantalla\|sistema <session> "<what>"\|soltar <session>` |
| `flash/` | PC | Formerly `bin/`: `uke-console-cap.sh` (ACM console, one reader only), `uke-fastboot-watch.sh` (watcher of the current pair), `uke-dtbo-check.py` (dtbo gate) | see "Presupuesto de operación" (operation budget) in AGENTS; `bin` is still a symlink here |
| `metodo/` | PC and tablet | `uke-power-ab` (A/B consumption in rounds, on the tablet), `uke-deadman` (risky step with automatic undo if not confirmed by a new SSH session), `uke-espejo` (tablet screen in TigerVNC over an SSH tunnel) | see README |
| `registro/` | tablet → PC | `uke-registro`: long log (battery, CPU, thermals, suspends, journal…) and `analiza-registro.py`; the data pulled goes to `archivo/registro/` (outside git) | `./deploy.sh check\|apply\|traer <experimento>` |
| `sonda/` | PC | `uke-sonda`: checks whether the tablet is alive (TCP 22 every 5 s, ssh every 60 s) and writes to `archivo/sonda/` | user service `~/.config/systemd/user/uke-sonda.service` |

For the session that arrives new: read `docs/proyecto/AGENTS.md`, `docs/proyecto/ESTADO-VIVO.md` and the latest entry in `docs/notas/`, request a turn,
and work in the layer concerned (`capas/README.md`).
