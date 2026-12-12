# Bitácora viva — Omarchy uke (índice)

Conocimiento acumulado entre sesiones. **Se lee al empezar una tarea y se actualiza al
terminarla** (ver protocolo en `docs/proyecto/AGENTS.md`). Lo que no está aquí, en la bitácora mensual ni en los
informes no existe: nada de memoria.

Desde el 27-oct-2026 la bitácora está **partida por meses** en `docs/notas/`. Este fichero solo es el
índice; el texto de las entradas no se ha cambiado al partirla, solo se ha movido (comprobado: 0 líneas
perdidas y 0 sobrantes).

## Dónde escribir

**Las entradas nuevas van al final del fichero del mes en curso** (`docs/notas/NOTAS-AAAA-MM.md`;
si no existe, créalo con la misma cabecera que los demás). No añadas entradas aquí.
Formato del título: `## AAAA-MM-DD HH:MM · <tema> — sesión <nombre>`.

## Ficheros

| Mes | Fichero | Contenido |
|---|---|---|
| septiembre 2026 | [`docs/notas/NOTAS-2026-09.md`](docs/notas/NOTAS-2026-09.md) | 26–30 sep: arranque de Arch, GPU con DRM, Omarchy 4.0.4 instalado, qbootctl, auditorías |
| octubre 2026 | [`docs/notas/NOTAS-2026-10.md`](docs/notas/NOTAS-2026-10.md) | 1–27 oct: panel y KMS, carga por ADSP, kernels senemos v6–v8d, escritorio táctil, apps, batería, serpbar |
| noviembre 2026 | [`docs/notas/NOTAS-2026-11.md`](docs/notas/NOTAS-2026-11.md) | 1 nov: app-estudio 0.5.0-8 y servidor del Mapa; primer update con el icono de la barra (69 paquetes) |
| diciembre 2026 | [`docs/notas/NOTAS-2026-12.md`](docs/notas/NOTAS-2026-12.md) | 5 dic: Omarchy 4.6.0, login sddm → greetd, uke-omarchy 0.2.4 |

En octubre, el bloque inicial de entradas `###` (13, 15/16 y 17-oct) estaba en la sección «Entradas»
del fichero viejo y se ha dejado delante, en el mismo orden; el resto sigue la cronología.

## Últimas entradas (27-oct-2026)

- 21:13–21:30 · Kernel v8d flasheado (ledger #679, PASA) — sesión flash-v8d
- 21:20 · Diagnóstico solo lectura: timeout SPI (21:11) y fallos de Nextcloud — sesión diag-spi
- 19:10 y 19:40 · Gestos: 4 dedos = llevar la ventana al escritorio de al lado
- tarde · Rotación de pantalla: investigación solo lectura
- 17:10 · `analiza-reposo.py --panel` — sesión v8d
- 16:50 · serpbar: `capas/3-escritorio/shell/serpbar-tablet/` es la única fuente de verdad
- 14:30 · A1 medido sin querer y cuelgue con el módulo cargado — sesión v8d
- 13:00 y 14:50 · Pulido (2.ª y 3.ª tanda)
- Cafeína: tampoco atenúa ni apaga la pantalla (gestora)
- 10:00 · v8d listo para flashear — sesión kernel-v8d

## Sesiones dedicadas

| Sesión | Ámbito | Fichero que mantiene |
|---|---|---|
| A · Puerto aarch64 | Recompilar/parchear Omarchy para aarch64 | `docs/base/A-port-omarchy-aarch64.md` |
| B · Arranque Arch | `boot.img` + slots A/B + initramfs + BCB | `docs/base/B-arranque-arch-uke.md` |
| C · Hyprland+Quickshell | Hyprland 0.56 con Lua, Quickshell, shell, GPU | `docs/base/C-hyprland-quickshell-aarch64.md` |
| D · Capa tablet | Qué de `texp-*` sobrevive sin el shell de Omarchy | `docs/base/D-capa-tablet-fallback.md` |
| E · Paquetes SoC | `pacman`/AUR/firmware/mesa/libwacom en SM7675 | `docs/base/E-paquetes-aarch64-soc.md` |
| F/G · Estado y huecos | Plan F0–F8, índice maestro, huecos H/I, arreglos §6 | la bitácora mensual |

Huecos declarados que siguen sin escribir (27-oct): `H-backup-restauracion-uke.md` e
`I-lapiz-uke.md` (hay un informe parcial en `docs/informes/lapiz/LAPIZ-20261018.md`).
