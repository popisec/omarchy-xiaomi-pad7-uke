# Capa 3 — escritorio y shell

[English](README.md) · **Español**

Todo lo que se ve y se toca en la sesión gráfica: Omarchy (Hyprland + Quickshell), los parches propios sobre Omarchy, la UX
móvil omamobile, la barra serpbar, el teclado en pantalla y los gestos. Se prueba **en la tablet, no en el PC** (regla 8),
con el turno `pantalla`, y comprobando con `hyprctl` que la ventana activa es la que toca (regla 9).

Orden de capas dentro del escritorio, de abajo arriba: `omarchy` (instalación) → `uke-omarchy` (parches y actualizador,
paquete pacman) → `omamobile-tablet` (UX activa) → teclado y gestos. **serpbar y omamobile no conviven**: no redesplegar
`serpbar-tablet` con omamobile activo (ESTADO-VIVO, 5-dic).

## `shell/`

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `omarchy/` | Instalación offline de Omarchy y la GPU (paquetes de `build/stage-escritorio` + `manifest/`) | `./deploy.sh check\|plan\|all --go` | base instalada; hoy Omarchy 4.6.0 (ESTADO-VIVO) |
| `uke-omarchy/` | Paquete pacman: serie de `parches/` sobre Omarchy (hook), `uke-update` (protege `omarchy update`), **actualizador automático** (`uke-actualizador`, widget de barra) | `./deploy.sh` (pide turno), `test/` | 0.3.x activo (ESTADO-VIVO, 6-dic) |
| `omamobile-tablet/` | UX móvil omamobile (barra 44 px, inicio con widgets, ajustes rápidos, conmutador) + `widgets/` propios (`uke.koi`, Navidrome…) | `./deploy.sh apply\|comprobar` | **activa** (ESTADO-VIVO, 5–6-dic) |
| `serpbar-tablet/` | Barra serpbar (`USUARIO.serpbar`) adaptada a la tablet; fuente única de serpbar | `./deploy.sh comprobar\|apply` | retirada de uso por omamobile; no redesplegar sin revisar |
| `plugins-tablet/` | Arreglos de la shell de Omarchy y plugins portados del portátil | `./deploy.sh check\|apply\|revert` | ver README (22-oct) |

## `teclado-y-gestos/`

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `touch-mode/` | Teclado flotante ES/US con predicción (fork `omarkyy.tablet`, `osk-daemon.c`) + demonio de gestos 2/3/4 dedos (`uke-gestures.py`) | `./deploy.sh check\|test\|apply` | en uso (ESTADO-VIVO: gestos de 3/4 dedos) |
| `escritorio-tactil/` | Escritorio cómodo con el dedo: `tablet.lua` de Hyprland, lanzador `uke.launcher`, pasos de ajuste del OSK, pruebas e2e (`mt-inject.py`) | `./deploy.sh check\|hypr\|…` (usa `../touch-mode`) | en uso (ESTADO-VIVO, «Pantalla y táctil») |
| `teclado-es/` | `input.lua`: distribución de teclado ES para Hyprland | copiar a `~/.config/hypr/` | ver ESTADO-VIVO |
| `dictado/` | Dictado offline para el teclado (sherpa-onnx + Parakeet TDT 0.6B; `uke-dictar`) | `./deploy.sh apply` | activo (ESTADO-VIVO, «Dictado») |

## `fases-t/` — las fases T1–T5 del 18-oct (históricas)

Primera adaptación táctil, por fases, antes de omamobile. Se conservan con su nombre porque las NOTAS de octubre las citan
así. Mucho de lo que hacían lo sustituyeron `touch-mode`, `escritorio-tactil` y omamobile: **no las reapliques sin leer
su README y el estado actual.**

| Carpeta | Fase | Qué hacía |
|---|---|---|
| `tablet-t1/` | T1 + T6a | Tamaños para el dedo (`shell.toml`, `looknfeel.lua`) y diario barato; `apply` con copia previa en `/root/backup-t1-*` |
| `tablet-t2-rotacion/` | T2 | Rotación manual (`uke-rotate`) y tecla de volumen (`uke-vol-key`) |
| `tablet-t3-osk/` | T3 | Teclado en pantalla squeekboard (`uke-osk-toggle`, `es_wide`); luego lo desactivó `touch-mode` |
| `tablet-t4-gestos/` | T4 | Gestos de borde (`uke-gestures.py` v1); lo sustituyó el demonio v2 de `touch-mode` |
| `tablet-t5/` | T5 | Lanzador táctil (nwg-drawer), apps táctiles (Firefox con políticas, nautilus, papers…), tamaños |
