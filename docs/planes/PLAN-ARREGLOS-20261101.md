# Plan de arreglos tras el análisis en vivo del registro (1-nov-2026)

Preparado el 1-nov; **aplicado el 1-nov 19:51-19:54 salvo 8 y 9** (orden del dueño «aplica todo»; detalle en NOTAS 1-nov).
Evidencia: `docs/informes/bateria-energia/registro-semana-20261028/ANALISIS-VIVO-20261101.md`.
Cada paso se aplica por separado, con turno (`deploy/turno/uke-turno pedir --recurso sistema gestora "…"`), primero
`comprobar` (solo lectura) y con su vuelta atrás. Orden recomendado: de menor a mayor riesgo.

| # | Qué arregla | Dónde | Aplicar | Volver atrás | Riesgo | Cuándo |
|---|---|---|---|---|---|---|
| 1 | Builds sin tope de memoria (OOM 28-oct) | `deploy/limites/` (`uke-compilar`, slice `ukecompilar`) | `deploy-compilar.sh apply todo`; probar `uke-compilar --probar` | `deploy-compilar.sh revert todo` | Bajo: solo afecta a lo que se lance con `uke-compilar` | Ya |
| 2 | earlyoom no mataba compiladores | `deploy/optimizacion/earlyoom/` | `deploy.sh apply` (reinicia earlyoom) | `deploy.sh revert-ultimo` | Bajo | Ya |
| 3 | zram lleno con 4 GiB | `deploy/optimizacion/zram/` (8 GiB, tope de RAM 3,5 GiB) | `deploy-tamano.sh apply` y reiniciar (o `ahora` con el swap vacío) | `deploy-tamano.sh revert` | Medio: más swap = más tiempo «atascada» antes de matar; va con 1 y 2 | Tras 1 y 2 |
| 4 | Reinicios al volver a dormir enseguida (30-oct, 1-nov) | `deploy/suspension/` (`uke-power-button`: espera ≥ 12 s tras reanudar y a BT/Wi-Fi, tope 30 s) | copiar `uke-power-button` (0755) o `deploy-boton.sh --install` (reinstala más cosas y reinicia hypridle) | `deploy-boton.sh --revert <fecha>` o `echo 0 > /etc/uke/power-button-holdoff` | Bajo; es mitigación, no causa probada. No cubre tapa ni hypridle | Ya |
| 5 | Aviso qdss al reanudar (coresight) | `deploy/suspension/coresight/` (blacklist de 9 módulos) | `deploy.sh apply`, efecto al reiniciar | `deploy.sh revert` | Bajo; el aviso no se vio en los dos últimos arranques (hipótesis) | Opcional |
| 6 | Nextcloud «falla» sin Tailscale | `deploy/nextcloud-cmd/` (`ExecCondition … --condicion`) | `deploy.sh apply` | quitar la línea `ExecCondition` + `daemon-reload` | Bajo; deja de avisar en caídas largas del servidor | Ya |
| 7 | Ráfaga de reconexión del lápiz | `deploy/bt-lapiz-reintentos/` (espera 2→30 s si el connect falla rápido) | `deploy.sh apply` + `systemctl restart uke-lapiz` | `deploy.sh revert` + restart | Bajo; ahorro pequeño (41 min de ráfaga en la semana) | Ya |
| 8 | Registro y analizador v2 | `deploy/registro/` | analizador: ya (lo usa el PC); registrador: **solo al empezar el próximo experimento** | `git revert` | Nulo | Al parar el experimento |
| 9 | Megapixels: SIGSEGV al cerrar | `deploy/camaras/megapixels/0008-…patch` | compilar (en la tablet rompe la regla 6: decide el dueño) | volver al binario anterior | Medio (sin probar) | Decisión del dueño |
| 10 | Megapixels: SIGABRT tras `uke-refresco auto` | `deploy/camaras/megapixels/propuestas/*.diff` (flock + no cambiar de modo con la cámara abierta; stderr al journal) | `git apply` y desplegar `uke-refresco` y `uke-megapixels` | `git revert` | Bajo (hipótesis) | Ya |

Fuera de este plan (riesgo alto, decisión aparte): reposo profundo del SoC (A1/A2 de
`SUSPENSION-PROFUNDA-20261026.md`), carga: probar el cargador de 33 W con cable C-C (sin cambios), `--collect` en
`deploy/bateria/carga-rapida/medir-linux-descarga.sh:18` y `deploy/metodo/uke-deadman:42`.
