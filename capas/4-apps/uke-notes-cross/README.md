# uke-notes compilado en el PC (aarch64) — 28-oct-2026

Regla 6: no se compila en la tablet. Esto empaqueta `~/proyectos/otro-proyecto` (HEAD, `git archive`) para la uke desde el PC x86_64.

| Fichero | Qué es |
|---|---|
| `aarch64-uke.cmake` | Toolchain de CMake: clang `--target=aarch64-unknown-linux-gnu`, lld, sysroot copiado de la tablet, herramientas de Qt del PC (`QT_HOST_PATH=/usr`). |
| `build.sh sysroot` | Copia de la tablet (solo lectura) `/usr/include`, `/usr/lib/{gcc,cmake,pkgconfig,qt6}` y las `.so` de `/usr/lib` a `~/builds/uke-sysroot` (~1,5 GB; sin LLVM, webkit, mozjs ni gallium). Repetir cuando la tablet actualice Qt o gcc. |
| `build.sh paquete [REPO]` | `makepkg` con `CARCH=aarch64` y una `makepkg.conf` propia (sin `-march` de x86) → `~/builds/uke-notes-pkg/*.pkg.tar.zst`. Comprueba que el Qt del PC y el del sysroot son la misma versión (6.12.0 el 28-oct). Imprime el sha256. |
| `prueba-modo-lapiz.sh` | Prueba en la tablet (turno `pantalla`) con una instancia APARTE de uke-notes (`XDG_*` en `~omarchy/.cache/uke-notes-prueba`, sync apagado): lápiz y dedo sintéticos, capturas y `UKE_PEN_LOG=1`. |
| `pinch2.py` | Pellizco y arrastre de **dos** dedos con `mt-inject.py` (su `pinch_*` es de tres). |

Instalar: copiar el paquete a `/root`, comprobar el sha256 y `pacman -U` con turno `sistema`. Ver
`docs/informes/lapiz/MODO-LAPIZ-UKE-NOTES-20261028.md`.

La compilación de un cambio pequeño tarda ~1 min (el paquete entero, ~3 min con el arnés y los tests).
