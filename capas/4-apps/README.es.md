# Capa 4 — aplicaciones

[English](README.md) · **Español**

Apps propias y de terceros en la tablet, y lo que hace falta para que vayan bien con el dedo y por la tailnet. El estado de
cada app (versiones, paquetes, shas) está en `docs/proyecto/ESTADO-VIVO.md` → «Apps y servicios». **No se compila en la tablet** (regla 6):
lo propio se compila en el PC (ver `uke-notes-cross/`) y se copia por sha256.

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `resto-apps/` | `uke-tailnet` (salida a la tailnet por app), lanzadores para el tacto, reenvío a Navidrome (`uke-navidrome-fwd`), `uke-movil` | `./deploy.sh apply\|navidrome` | ver cabecera de `deploy.sh` |
| `grayjay/` | Grayjay desde Flathub aarch64 | pasos del README (turno `sistema`) | instalado (6-dic) |
| `nextcloud-cmd/` | `nextcloudcmd` + timer, sin ventana | ver README | activo (ESTADO-VIVO, «Nextcloud») |
| `nextcloud-selectiva/` | Sincronización selectiva con el cliente gráfico (solo `Carpeta-sync`) | `./deploy.sh` | sustituida por `nextcloud-cmd` (ESTADO-VIVO: cliente gráfico fuera del autoarranque) |
| `cc-oc-steam/` | `uke-steam` (cliente arm64 nativo del Steam Frame) y su Big Picture, Claude Desktop (PKGBUILD arm64), lanzadores e iconos de OpenCode; parche de gtk2 de AUR | a mano según cada subcarpeta | instalados (ESTADO-VIVO) |
| `uke-notes-cross/` | Compilar `uke-notes` (repo `notas-nueva`) para aarch64 en el PC: toolchain CMake, sysroot, gestos | `./build.sh` → paquete → copiar | ver ESTADO-VIVO («Notas») |

Las apps con repositorio propio (Immich nativo, sp-nativo, app-estudio, notas-nueva) viven en sus repos, no aquí; esta capa
solo guarda cómo se integran en la uke.
