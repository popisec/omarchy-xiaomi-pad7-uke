# Omarchy en la Xiaomi Pad 7 «uke» (SM7675, aarch64)

## Qué es

Llevar **Omarchy** (Arch + Hyprland 0.56 + shell Quickshell) a la tablet **uke** (Xiaomi Pad 7, SoC
Qualcomm SM7675), en aarch64. El kernel es propio (derivado de mainline 7.2, «palawan» en el origen) y la
tablet arranca por `boot.img` de Android con slots A/B, sin UEFI ni Limine. La base de paquetes es el
repo `edge/aarch64` de Omarchy.

El proyecto se trabaja aquí y se versiona con git. Es la única copia: no hay taller remoto ni
sincronización entre máquinas.

## Estado actual (27-oct-2026)

Omarchy **ya corre en la tablet** y se usa a diario. Resumen (detalle y cifras en `docs/proyecto/ESTADO-VIVO.md`):

- **Arranque:** kernel `7.2.9-senemos` (release `-ouke9`), imagen v8d en `boot_a`, slot `_a` con
  `Successful 1`. Ledger del proyecto de origen: #679 (27-oct). Rollback: v8c.
- **Sistema:** Omarchy 4.0.6, Qt 6.12, systemd 262.1. Los paquetes del kernel, firmware, mesa y
  quickshell están fijados en `/etc/pacman.d/uke-hold.conf`. Memoria con zram 4 GiB y earlyoom.
- **Pantalla y táctil:** escritorio táctil con gestos, serpbar (barra portada del portátil), lanzador
  propio y teclado en pantalla. Ese teclado se oculta solo con un teclado físico conectado.
- **Lápiz:** latencia medida y arreglada (Focus Pen).
- **Cámaras:** Megapixels con la trasera y la frontal, autofoco por software. Sin vídeo.
- **Audio:** altavoces y micro. El volumen de los altavoces está pendiente de una prueba con el dueño.
- **Red:** Wi-Fi y Tailscale en modo TUN.
- **Batería:** suspensión por el botón de encendido y la funda. Mide y registra cada suspensión.
- **Apps:** Immich y Super Productivity nativos, notas con Nextcloud, Navidrome 0.3, Fractal, Delfin,
  Komikku, Foliate, dictado offline (Parakeet), Bitwarden, Claude Code, OpenCode y Steam.

Lo que falta y los próximos pasos están al final de `docs/proyecto/ESTADO-VIVO.md`.

## Cómo empezar

1. Lee `docs/proyecto/AGENTS.md`: conexión, reglas no negociables y reglas aprendidas esta semana.
2. Lee `docs/proyecto/ESTADO-VIVO.md` (el estado del aparato) y las últimas entradas de la bitácora del mes (`docs/notas/NOTAS-AAAA-MM.md`; índice en `docs/notas/NOTAS-OMARCHY.md`).
3. Para tocar la tablet, pide turno: `herramientas/turno/uke-turno estado`, y después
   `pedir --recurso pantalla|sistema`. Lectura sin turno.
4. Conexión por defecto: `ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke` (Tailscale).
   Respaldo por USB: `root@192.168.42.129`.
5. Antes de flashear: fila pre-registrada en el ledger del proyecto hermano
   (`docs/ledger/FLASH-LEDGER.md`), backup del par y sha256 verificado.
6. Al terminar: commit, actualizar `docs/proyecto/ESTADO-VIVO.md` y añadir una entrada fechada al final de `docs/notas/NOTAS-AAAA-MM.md`.

## Mapa de carpetas

**Documentos de referencia (raíz):**

| Fichero | Para qué |
|---|---|
| `docs/proyecto/AGENTS.md` | Instrucciones de trabajo, conexión, reglas no negociables y reglas nuevas |
| `docs/proyecto/ESTADO-VIVO.md` | Estado actual del aparato (par, slot, kernel, apps, accesos, próximos pasos) |
| `docs/notas/NOTAS-OMARCHY.md` | Índice de la bitácora; las entradas, por meses en `docs/notas/` (leer el mes en curso, escribir al final de él) |
| `docs/proyecto/REGLAS.md` | Reglas de trabajo y de flasheo |
| `docs/proyecto/OBJETIVOS.md`, `docs/planes/PLAN-SIGUIENTE-v4.md`, `docs/planes/RUNBOOK-MAÑANA.md` | Objetivos y planes vigentes; los `PLAN-SIGUIENTE-v1..v3` son históricos |
| `docs/base/INDICE-DOCUMENTACION.md` | Mapa de documentos (de 13-oct; algunos enlaces están superados) |
| `A-…` a `G-…` | Informes de 27-sep (port, arranque, Hyprland, capa tablet, paquetes, plan F0–F8, auditoría). **Congelados**: material de referencia |
| `DUDAS*.md` | Preguntas abiertas para el dueño por área (batería, cámaras, escritorio, plugins, RAM) |

**Carpetas de trabajo:**

| Carpeta | Contenido |
|---|---|
| `build/rootfs/` | Rootfs del Arch de la tablet, `deploy/` con un script por área (`turno`, `suspension`, `camaras`, `escritorio-tactil`, `plugins-tablet`, `serpbar-tablet`, `nextcloud-cmd`, `nextcloud-selectiva`, `tailscale`, `optimizacion`, `cc-oc-steam`, `wifi`, `audio`, `bt`, `lapiz`, `tapa`, `touch-mode`…) |
| `build/gates/` | Puertas de verificación: `PRE-REGISTRO-PANTALLA.md`, `SHA-BUENOS.txt`, scripts `flash-*-gated.sh` |
| `build/bootimg/` | Imágenes `boot.img` por versión, con su `.sha256` y su informe de repack |
| `build/kernel-*`, `build/init/`, `build/cm3-ladder/` | Configs, parches y árboles de kernel y de initramfs |
| `build/backup-par-bueno/` | Copias del par de arranque de referencia |
| `archivo/logs/`, `archivo/evidencia/` | Logs y evidencias de medidas |
| `out/` | Salidas de build (fuera de git en lo grande) |

Los informes de sesión están en `docs/informes/<tema>/` (antes `build/gates/revision/`, que ya no resuelve por nombre). Estructura completa en `docs/proyecto/AGENTS.md`, «Estructura de carpetas».

## Qué no está en git

Los binarios del fabricante (firmware, `.ko` y `.so` de Android, imágenes de particiones, ACDB), los
rootfs, las imágenes grandes y la clave SSH de la tablet no se versionan. Se citan por sha256 en
`build/gates/SHA-BUENOS.txt` o se guardan en `~/backups/`. Ver `.gitignore`.
