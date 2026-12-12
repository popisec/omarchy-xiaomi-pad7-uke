# Plan de la noche del 6-dic-2026 (el dueño duerme) — sesión «Pruebas y coordinación uke»

Decidido con el dueño (6-dic ~04:15, respuestas a cuatro preguntas). Objetivo dicho por él: «el goal es que hagas todo».

## Qué está permitido esta noche (y qué no)

| Sí | No |
|---|---|
| Tocar la pantalla con dedo simulado (`mt-inject.py`) y capturas | **Reiniciar la tablet** (regla: nadie hace el reset físico de noche) |
| **Audio siempre silenciado** durante las pruebas; dejarlo como estaba | Pruebas que suenen |
| Reiniciar la shell (`omarchy-restart-shell`) | Kernel, firmware, `pacman.conf`, `uke-hold.conf` |
| Instalar paquetes (uke-omarchy, widgets) con turno `sistema` | `pacman -Syu` sin `uke-update`; compilar paquetes grandes en la tablet |
| Turnos `uke-turno` (`UKE_KEY=$PWD/build/rootfs/uke-arch-root`) | Dejar turnos cogidos o `systemd-inhibit` abiertos |

## Trabajo (sesiones)

| # | Qué | Sesión | Decisión del dueño |
|---|---|---|---|
| 1 | **Navidrome: lanzadera compacta** para elegir qué escuchar (no centrada en lo que suena; lo que suena = icono + ⏸ pequeño) | Navidrome widget | «botón aleatorio, Un álbum para ti, Artistas»; tamaño **2x2 o menor** si cabe |
| 2 | **Actualizador: widget de la barra** con el diseño que **ya eligió** en el artefacto de la ronda 1; motor probado con fallos simulados | Actualizador automático | «ya lo elegí» |
| 3 | **Koi en la tablet**: diseño elegido + ciclo de vida, en la página 2, medido (objetivo < 8 % de un núcleo) | Koi widget | elección final en `docs/planes/koi-ab/ELECCION-FINAL.md` |
| 3b | **Koi: consumo mínimo** — seguir optimizando batería y rendimiento hasta lo menor posible (fps adaptativos, pausa total fuera de la vista y con la pantalla apagada, shader más barato…), midiendo en la tablet | Koi widget (con subagentes/subsesiones sin límite) | «la optimización del widget del Koi para que gaste menos batería… no tiene límite de cantidad de trabajo; el objetivo es que la batería y el rendimiento sean lo menor posible» |
| 4 | **Reorganizar el repo por capas** (kernel y arranque → sistema → shell/escritorio → aplicaciones…), bien documentado | Reorganización (nueva) | «organizar todo el proyecto de la tablet por carpetas… separado, bien documentado y organizado» |
| 5 | Repaso final: ESTADO-VIVO, lista de pruebas al día, lista corta de lo que tiene que probar el dueño | esta sesión | — |

Orden: 1–3 en paralelo (se turnan la pantalla). **4 mueve ficheros: primero solo propone la estructura; mueve cuando 1–3 estén parados**
(si no, rompería rutas que otras sesiones están usando). 5 al final.

## Lo que NO se puede probar sin el dueño (queda para la mañana)

- Con el dedo real: selector de fondos (ya dijo que va bien), tira y lanzadera de Navidrome, subir/bajar ajustes rápidos y avisos,
  selector de rendimiento, Grayjay, Koi (comer, tocar peces).
- Oír: altavoces (K1), Navidrome, Grayjay.
- Claude Code de la tablet **sin sesión** (`claude auth status` → `loggedIn: false`, 04:15; no existe `~/.config/uke/claude-token`):
  sin eso la reparación por IA del actualizador no puede probarse de verdad. Pendiente: `claude setup-token` (pestaña abierta) y guardar
  el token en `~/.config/uke/claude-token` (0600).
- PC-PORTATIL: instalar los drop-ins de `capas/5-servidores/PC-PORTATIL/README.md` (sudo con contraseña).
- Lista larga: lápiz real, desenchufar, girar, funda, botón de encendido, reposo real con la tablet quieta, update real.
