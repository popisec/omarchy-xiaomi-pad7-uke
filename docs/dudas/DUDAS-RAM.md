# Dudas y respuestas — sesión ram-optim (23-oct-2026)

Respuestas del dueño (02:50, antes de dormir; objetivo: optimizar RAM y CPU sin perder calidad; lo que necesite kernel, solo preparado):
- **Reinicios**: solo **uno al final**, cuando todo esté acabado y todas las sesiones hayan terminado.
- **uke-touchd adaptativo**: sí, **si no se nota** (prueba de latencia del primer toque; revertir si empeora).
- **Apps**: cerrar el cliente Nextcloud (bucle de login), parar `opencode serve` y cerrar las apps de pruebas. Hecho a las 02:58: disponible 3 197 → 4 336 MiB.
- **Turno de pantalla**: solo cuando acaben las otras sesiones.

Cerradas el 23-oct por la tarde: fsck en frío + journal (activo desde las 18:15), v8a (#676) y v8b (#677) flasheados, MGLRU activo.

## 23-oct ~19:10 — bloqueado hasta que vuelvas (segunda tanda de optimización)
Respuestas: un solo reinicio al final; pacman permitido (instalar y quitar, siempre con `--print` antes).
Dos bloqueos que no puedo resolver solo:
1. **La herramienta Bash de esta sesión está rota.** El hook SessionStart del plugin de OpenCode reescribió
   `~/.claude/session-env/7a929c3b-…/sessionstart-hook-0.sh` con cientos de bytes nulos. Cada orden falla con
   «args[1] must be a string without null bytes», y a los subagentes les pasa lo mismo. Ya limpié el fichero desde el panel de
   terminal (copia en `/tmp/claude-1000/sessionstart-hook-0.sh.bak`), pero el harness tiene cargada en memoria la versión
   corrupta. **Solución: reiniciar esta sesión de Claude Code** (cerrarla y reabrirla, o `/resume`). Mientras tanto solo puedo
   ejecutar cosas tecleándolas en el panel de terminal. Posible causa: el hook del plugin `opencode` (opencode-inline) hace append
   en cada reanudación y en una de ellas escribió ceros; habría que avisar al autor del plugin.
2. **La tablet está suspendida.** Alguien la reinició a las 19:03, y a las 19:08 hypridle la suspendió (300 s sin tocar y sin
   SSH; `uke-idle-guard` solo inhibe mientras hay un SSH abierto). No responde ni por USB ni por Tailscale. Para trabajar sin ti
   delante haría falta despertarla con el botón y que no vuelva a dormirse.
   **Pregunta:** ¿te parece bien un interruptor temporal (`/etc/uke/no-suspender-mientras-carga`, o alargar el tiempo de
   hypridle solo con el cargador puesto)? Es reversible.

Plan en cuanto se desbloquee (exploración ya lanzada, que falló por el punto 1): A/B de swappiness y MGLRU en un cgroup, systemd-oomd
frente a earlyoom (ahora hay PSI), TRIM/planificador de E/S/noatime en el UFS, quitar herramientas de build y huérfanos con pacman,
CPU en reposo y residencias de cpuidle, arranque (uke-camaras 27 s, uke-boot-ok como timer) y un único reinicio de verificación al final.
