# herramientas/ — lo que sirve a todas las capas

[English](README.md) · **Español**

| Carpeta | Dónde corre | Qué es | Uso |
|---|---|---|---|
| `turno/` | PC | `uke-turno`: cerrojos `pantalla` y `sistema` entre sesiones que tocan la tablet (regla 1 de AGENTS) | `herramientas/turno/uke-turno estado\|pedir --recurso pantalla\|sistema <sesión> "<qué>"\|soltar <sesión>` |
| `flash/` | PC | Antes `bin/`: `uke-console-cap.sh` (consola ACM, un solo lector), `uke-fastboot-watch.sh` (vigía del par vigente), `uke-dtbo-check.py` (gate de dtbo) | ver «Presupuesto de operación» en AGENTS; `bin` sigue siendo un symlink aquí |
| `metodo/` | PC y tablet | `uke-power-ab` (consumo A/B en rondas, en la tablet), `uke-deadman` (paso arriesgado con deshacer automático si no se confirma por un SSH nuevo), `uke-espejo` (la pantalla de la tablet en TigerVNC por túnel SSH) | ver README |
| `registro/` | tablet → PC | `uke-registro`: registro largo (batería, CPU, térmicas, suspensiones, journal…) y `analiza-registro.py`; los datos traídos van a `archivo/registro/` (fuera de git) | `./deploy.sh check\|apply\|traer <experimento>` |
| `sonda/` | PC | `uke-sonda`: vigila si la tablet está viva (TCP 22 cada 5 s, ssh cada 60 s) y escribe en `archivo/sonda/` | servicio de usuario `~/.config/systemd/user/uke-sonda.service` |

Para la sesión que llega nueva: lee `docs/proyecto/AGENTS.md`, `docs/proyecto/ESTADO-VIVO.md` y la última entrada de `docs/notas/`, pide turno y
trabaja en la capa que toque (`capas/README.md`).
