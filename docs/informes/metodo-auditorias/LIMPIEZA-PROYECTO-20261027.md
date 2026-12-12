# Limpieza del proyecto omarchy-uke: qué se puede borrar (27-oct-2026)

Auditoría **solo lectura**. No se ha borrado, movido ni cambiado nada; este fichero es lo único creado. Los comandos del final son una **propuesta**: decide el dueño. Medido el 27-oct-2026 con `du`, `find`, `git ls-files`, `git check-ignore` y `grep -r` sobre scripts y documentos vivos. Hipótesis y estimaciones van marcadas.

## 1. Resumen

- El proyecto ocupa **50 GB** (`.git` 2,6 GB). El disco `/` está al **100 %** (937 GB, 5,9 GB libres).
- Recuperable: **~7,9 GB seguros**, **~28,9 GiB más con confirmación del dueño**. Total ~36,8 GB.
- **Qué manda el espacio:** `build/` 23 GB (`bootimg` 15 GB, `rootfs` 6,4 GB) y `kernel/pokes` 22 GB.
- Los 6 árboles de `kernel/pokes` y sus `build*` suman 22 GB, y casi todo es regenerable con `build/gates/build-*.sh` y `kernel/pokes/senemos-7.2.9/reproducir-arbol.sh`.
- Hay **197 imágenes de arranque** de 96 MiB (14 GB). Solo 4 son «par vigente o de rescate»; el resto son intentos (k13 a L77, bisect, senemos antiguos).
- 181 de esas imágenes están ignoradas por git y 17 están **versionadas en HEAD** (1,4 GB), por un error de ignore anterior.

## 2. Tamaños por directorio (nivel 1 y 2)

| Ruta | Tamaño | En git (HEAD) |
|---|---|---|
| `build/` | 23 GB | `bootimg` 1,4 GB, `stage-escritorio` 634 MB, `backup` 464 MB, `pkg` 50 MB; `rootfs` y `backup-par-bueno` ignorados |
| `build/bootimg` | 15 GB | 17 `.img` versionadas (1,4 GB); 181 ignoradas |
| `build/rootfs` | 6,4 GB | ignorado (imágenes, `staging`, `dl`, `pkgs`); la clave `uke-arch-root` no se versiona |
| `build/backup-par-bueno` | 1,0 GB | ignorado |
| `build/stage-escritorio` | 635 MB | **versionado** (524 ficheros) |
| `build/backup` | 467 MB | versionado (`trees-historicos`, 2 `.tar.zst`) |
| `build/pkg` | 223 MB | parcial (`staging-p2-ctrl` 70 MB y `uke-fw-radio` 93 MB ignorados) |
| `kernel/` | 22 GB | solo `kernel/config` (18 MB) y `kernel/trees` (3 MB); `kernel/pokes` ignorado |
| `kernel/pokes/optim-ouke6` | 9,4 GB | ignorado |
| `kernel/pokes/senemos-ouke5` | 3,6 GB | ignorado |
| `kernel/pokes/senemos-ouke6` | 2,9 GB | ignorado |
| `kernel/pokes/senemos-build` | 2,1 GB | ignorado |
| `kernel/pokes/senemos-7.2.9` | 2,0 GB | ignorado |
| `kernel/pokes/k52L33-tree` | 1,8 GB | ignorado |
| `kernel/configs-k52` | 77 MB | **sin versionar** (82 ficheros, `build/kernel-configs-k52` es symlink también sin versionar) |
| `.git` | 2,6 GB | ver §6 |
| `android/` | 919 MB | `lapiz-20261019` 86 MB, `dt-full-uke-android.tar` 29 MB, etc.; blobs del fabricante ignorados |
| `deploy/` | 702 MB | `camaras` 633 MB (`out` 598 MB, solo 48 MB versionados), `carga-adsp` 39 MB |
| `archivo/` | 685 MB | `out` 206 MB (versionado), `evidencia` 400 MB (ignorado), `logs` 80 MB (ignorado), `capturas` 716 KB (sin versionar) |
| `docs/` | 57 MB | versionado |

Ficheros de más de 50 MB (sin contar `.git`): 3 imágenes de rootfs (8, 8 y 4 GiB aparentes, dispersas; 1,2 / 1,9 / 1,2 GB reales), `ArchLinuxARM-aarch64-latest.tar.gz` (829 MB), 2 `*-tree.tar.zst` (243 MB), `miui-notes-base.apk` (224 MB), `linux-7.2.9.tar.xz` (160 MB), `omarchy-4.0.4-2-aarch64.pkg.tar.zst` (120 MB), `archivo/out/acm-L45.log` (112 MB) y unas 195 imágenes `.img` de 96 MiB.

## 3. Seguro de borrar (regenerable o temporal): ~7,9 GB

| Ruta | Tamaño | Motivo / evidencia |
|---|---|---|
| `kernel/pokes/senemos-7.2.9/linux-7.2.9` | 1,8 GB | Árbol fuente regenerable: `senemos-7.2.9/reproducir-arbol.sh` + `deltas-omarchy*.sh` + el tarball de `dl/` (se conserva). v8d no lo usa (`SRC=optim-ouke6/linux-7.2.9-v8d`, `repack-senemos-v8d.py:72`). Lo citan solo informes. |
| `kernel/pokes/senemos-ouke5/linux-7.2.9` | 1,8 GB | Ídem. Las imágenes v6 y v7 ya existen con sha256 en el ledger (#674, #675). Solo se necesita `senemos-ouke5/build/config-senemos-ouke5` (`KCONFIG_REF`, `repack-senemos-v8d.py:112`), que **no** va en esta fila. |
| `kernel/pokes/senemos-ouke6/linux-7.2.9` | 1,8 GB | Ídem. Es copia independiente: `du --total` sobre los 4 `linux-7.2.9` suma 7,0 GB, no hay hardlinks. |
| `build/rootfs/staging` | 1,3 GB | Directorio extraído, ignorado por `.gitignore`. Se rehace con `mk-rootfs-l76.sh`. Contiene symlinks rotos y dirs vacíos (`proc`, `sys`, `dev`…). |
| `build/rootfs/dl` | 791 MB | `ArchLinuxARM-aarch64-latest.tar.gz`, re-descargable (ignorado, 26-sep). |
| `build/rootfs/pkgs` | 169 MB | Paquetes cacheados, ignorados; re-descargables. |
| `build/pkg/staging-p2-ctrl` | 70 MB | Cache de `.db` y `.pkg`; `.gitignore` dice «se regeneran con `stage-p2-ctrl.py --download`». |
| `build/bootimg/tmp` | 97 MB | `opencode/verify-l36.img` (12-oct), temporal; está versionado, saldrá como borrado en git. |
| `build/bootimg/out` | 16 MB | `kernel` y `ramdisk` vacío, del 2-oct, residuo. |
| `**/__pycache__/` | pocos KB | Ya en `.gitignore`. |
| `deploy/tapa/module/*.o`, `*.mod.o`, `.*.cmd` | ~0,4 MB | Productos de compilación **versionados** por error (`git ls-files deploy/tapa`); se rehacen con `deploy/tapa/build.sh`. Opcional: `git rm --cached`. |
| Directorios vacíos (`revision/`, `build/gates/sys/**`, `android/vendor-static-display-20261017/dt`, `docs/informes/lapiz/lapiz-capturas-20261019`, `…/RE-NOCTURNO-20261017/{touch,audio,folio-sensores,bt,wifi}`, `archivo/evidencia/pantalla-A-20261008`) | 0 | Git no los versiona. Ojo: `revision/` raíz está vacío y `build/gates/revision` es un symlink a `docs/informes`, no lo toques. |

Symlinks rotos del árbol propio: ninguno (solo los de `build/rootfs/staging`, ya cubiertos).

**Total seguro: ≈ 7,9 GB** (5,4 + 1,3 + 0,79 + 0,17 + 0,07 + 0,10 + 0,02).

## 4. Requiere confirmación del dueño: ≈ 28,9 GiB

### 4.1 Imágenes de arranque antiguas: ≈ 12,7 GiB (144 de 197)

Se **conservan** (13): v8b, v8c, v8d (pares del enunciado), v8a y v7 (anteriores flasheados, #675 y #676), y 8 «de rescate o de uso masivo en scripts»: `ukek13-dsid` (92 referencias en scripts, copia en `backup-par-bueno`), `ukek13` (91), `ukek18` (59), `k52b2-bateria` (81), `k52L11` (63), `k52L19` (18; ya duplicada en `backup-par-bueno`), `k52L22` (18) y `k52L56` (21). Ninguna del lote a borrar la cita `docs/proyecto/ESTADO-VIVO.md` ni `SHA-BUENOS.txt` ni las filas #670–#679 del ledger; las que salen en el ledger (#1 a #669) son flashes antiguos de la fase de pantalla.

| Grupo | Nº | Tamaño | Notas |
|---|---|---|---|
| `boot-uke-k52L*.img` (L0–L77) | 83 | 7,78 GiB | Cada una tiene su `repack-k52L*.py`, `build-*.sh` y `*-report.txt` (con sha), que se conservan. |
| `boot-uke-k53…k70` | 22 | 2,06 GiB | **13 están versionadas en git** (k56–k64): borrarlas sale como deleted. |
| `boot-ukek*` (k13…k51) | 15 | 1,41 GiB | |
| `boot-uke-bisect*`, `fix529` | 6 | 0,56 GiB | `fix529` aparece en un script de flasheo y en 3 filas del ledger. |
| `boot-uke-senemos-7.2.9`, v2…v6 | 6 | 0,56 GiB | v6 es #674. Reproducibles con `repack-senemos-v*.py` si se conserva `senemos-build` y `senemos-ouke5/6/build`. |
| `boot-uke-k52*-bateria` (3 sobrantes) | 3 | 0,28 GiB | |

Los `s2xx-boot-dtbo-*.img` (29 MB en total) y los `mkdtbo-s*.py` son pequeños: no merece la pena.

### 4.2 Resto

| Ruta | Tamaño | Motivo / riesgo |
|---|---|---|
| `build/rootfs/rootfs-uke-l76-8g.img` | 1,9 GB | Rootfs de la fase L76 (17-oct). El actual vive en la tablet y hay copias en `~/backups/uke-rootfs-20261020.tar.zst` (2,1 GB) y `…20261023.tar.zst` (5,7 GB). Citada solo en informes (`ROOTFS-L76-8G-20261017.md`, runbooks). |
| `build/rootfs/rootfs-uke-k521.img` | 1,2 GB | Ídem (5-oct). |
| `build/rootfs/arch-rootfs.img` | 1,2 GB | Citada en `SHA-BUENOS.txt` como artefacto F5; la nota «NO BORRAR rootfs.img.gz» apunta a un `.gz` que **ya no existe**. Si se borra, anotar en SHA-BUENOS. |
| `kernel/pokes/k52L33-tree` | 1,8 GB | Árbol del linaje k52 (12-oct), citado por informes y `PRE-REGISTRO-F3-L33.md`. Los parches están en `build/gates/patches/`, pero **no verificado** que se pueda regenerar entero. |
| `kernel/pokes/senemos-build` | 2,1 GB | Salida de ouke1–4. `repack-senemos-v8d.py:67` la cita como `SB4 … (intacto)`; sirve de base para reproducir v2–v6. |
| `kernel/pokes/senemos-ouke5/build` | 1,9 GB | Conservar solo `config-senemos-ouke5` (260 KB, `KCONFIG_REF`). |
| `kernel/pokes/senemos-ouke6/build` | 1,2 GB | Citada por `repack-senemos-v6.py` y `flash-senemos-v6-gated.sh`; v6 ya está flasheada. |
| `kernel/pokes/optim-ouke6/build` | 1,7 GB | No la cita ningún script (solo `OPTIMIZACION-KERNEL-PROPUESTA-20261021.md`). **Conservar** `build7`, `build8`, `build9`, `build10`, `linux-7.2.9`, `linux-7.2.9-v8d`, `v8a`, `v8*-propios` (las usa `repack-senemos-v8d.py:68-72`). |
| `build/stage-escritorio` | 634 MB | 483 `.pkg.tar.xz` versionados del escritorio de la tablet (omarchy-4.0.4; la tablet ya está en 4.0.6, 26-oct). Lo citan 8 informes de apps. Sirve para reinstalar offline. |
| `build/backup/trees-historicos` | 465 MB | `k13-tree` y `k18-tree` `.tar.zst`, versionados el 7-oct (commit `07a0a4e`). Citados en dos informes. |
| `build/backup-par-bueno` (duplicados) | ≈ 200 MB | **Es zona «Keep».** Solo propongo deduplicar: `vendor_boot_b-lee.img` = `vendor_boot-stock.img` (mismo sha), `init_boot_b-lee.img` = `init_boot-stock.img`, y `boot-uke-k52L19.img` = la de `build/bootimg`. Con `ln -f` no se pierde nada. |
| `archivo/out/acm-L45.log` y `acm-trigger-035245.log` | 112 + 71 MB | Consolas de pruebas antiguas (versionadas). Citadas por 3 informes. |
| `archivo/out/*` (resto) | 23 MB | `out -> archivo/out` es symlink que usan scripts; borra dentro, no el enlace. |
| `archivo/evidencia/` | 400 MB | Ignorado, con sha en `SHA-EVIDENCIA-28SEP.txt`; `android-snap` 111 MB, `android-full` 86 MB, `wedge-trigger-20261011` 83 MB. |
| `archivo/logs/` | 80 MB | Ignorado: logs de build, `uke-ftrace-panel.log` 18 MB. |
| `android/flash-b/` | 225 MB | Imágenes stock del fabricante (ignoradas). Los **6 sha256 coinciden** con `~/backups/uke-vendor-blobs-20261020/SHA256SUMS`, pero la carpeta mantiene los ficheros (303 MB), no se comprobó que estén todos como fichero. Las citan 2 informes y `build/gates/ida-android.sh`. |
| `android/lapiz-20261019/binarios` | 214 MB | Sobre todo `miui-notes-base.apk` (224 MB). **No** consta en `SHA256SUMS` del backup (búsqueda por nombre; no verificado por sha). No borrar sin copiar. |
| `android/dt-full-uke-android/` (ignorado) + `.tar` (versionado) | 107 + 29 MB | El `.gitignore` lo marca regenerable (sha en README). |
| `deploy/camaras/out/` | ≈ 550 MB | Capturas `.raw`/`.dng` (63, 32, 16 MB…) en gran parte ya ignoradas por patrón; 48 MB versionados. |
| `build/gates/build-k*.sh`, `repack-k*.py`, `flash-l*-gated.sh`, `auto-flash-s*.sh` (154 ficheros) | 3,4 MB | **Desorden, no espacio.** Obsoletos como flujo, pero son la receta registrada de los ciclos del ledger. Mejor mover a `build/gates/historico/` que borrar. |
| Sin versionar en `git status` (todo es trabajo nuevo) | | `archivo/capturas/` (716 KB), `auditoria/` (36 KB), `kernel/configs-k52` + symlink `build/kernel-configs-k52` (77 MB, 82 ficheros de config y `System.map.gz` de k52L*), `deploy/bateria/suspension-profunda/out/`, `deploy/optimizacion/perfiles-ab.sh`, `docs/informes/bateria-energia/MAPA-CONSUMO-LINUX-20261026.md`, y `M deploy/bt/MANIFEST.sha256`. **No borrar:** commitear. |

**Total con confirmación: ≈ 28,9 GiB** (imágenes de arranque 12,7 + rootfs 4,3 + builds/árboles de kernel 8,7 + stage-escritorio 0,6 + trees-historicos 0,45 + archivo ≈ 0,7 + android ≈ 0,56 + camaras ≈ 0,55 + dedupe 0,2 + varios).

## 5. Conservar (comprobado)

- `build/bootimg/boot-uke-senemos-7.2.9-v8b.img` (`28ce7ec3…`), `-v8c.img` (`75842b16…`, en la tablet) y `-v8d.img` (`8e31ef81…`), con sus `.sha256` y `repack-senemos-7.2.9-v8*-report.txt`.
- dtbo stock `27e61d21…` y `build/backup-par-bueno/` completo (`android-20261017` 510 MB, `historico/boot_b-lee.img.PAR-28SEP…`), más `build/gates/SHA-BUENOS.txt`.
- `build/rootfs/uke-arch-root` y `.pub` (clave SSH, fuera de git), `build/gates/` scripts y `lib/` (3,3 MB de libs aarch64 usadas por los gates).
- `kernel/pokes/optim-ouke6/{build7,build8,build9,build10,linux-7.2.9,linux-7.2.9-v8d,v8a,v8b-propios,v8c-propios,v8d-propios}` y `senemos-7.2.9/dl/linux-7.2.9.tar.xz` (160 MB, el tarball de origen; **no hay tarball duplicado**).
- `deploy/serpbar-tablet` y todo `deploy/`, `docs/`, el ledger del proyecto hermano y `~/backups/uke-vendor-blobs-20261020/` (303 MB, `SHA256SUMS`).

## 6. Historia de git

`git count-objects -vH`: 1464 objetos sueltos (474,5 MiB) + 2 packs (2,03 GiB) = `.git` 2,6 GB, 1243 commits. `prune-packable: 1`, basura 0.

- La historia pesa porque contiene blobs enormes ya eliminados del árbol: `build/rootfs/arch-rootfs.simg` (**1,15 GB**), `boot-pokes.img` y `boot_b-lee.img` (96 MB), docenas de `boot-uke-k*.img`, los `*-tree.tar.zst` y los blobs del fabricante (ver aviso de `.gitignore`). **No se debe publicar el repo tal cual.**
- Reescribir la historia (p. ej. `git filter-repo`) quedaría en ~0,5 GB estimado, **no lo hagas** sin orden expresa.
- Opción sin riesgo: `git gc` empaqueta los 474 MiB sueltos (ahorro típico 30–60 %, no medido). Cada borrado de §3 y §4 de ficheros **versionados** (las 17 imágenes, `stage-escritorio`, `trees-historicos`, `archivo/out`) no libera espacio en `.git`: solo en el árbol de trabajo.

## 7. Propuesta de comandos (NO ejecutados)

Ejecutar desde `/home/USUARIO/proyectos/otro-proyecto/omarchy-uke`. Revisar cada bloque antes. `df -h /` antes y después. Ninguno toca `.git`.

```bash
cd /home/USUARIO/proyectos/otro-proyecto/omarchy-uke

# ---- A. SEGURO (~7,9 GB) -------------------------------------------------
rm -rf kernel/pokes/senemos-7.2.9/linux-7.2.9 \
       kernel/pokes/senemos-ouke5/linux-7.2.9 \
       kernel/pokes/senemos-ouke6/linux-7.2.9
rm -rf build/rootfs/staging build/rootfs/dl build/rootfs/pkgs
rm -rf build/pkg/staging-p2-ctrl
rm -rf build/bootimg/tmp build/bootimg/out
find . -path ./.git -prune -o -name __pycache__ -type d -print0 | xargs -0 rm -rf
# productos de compilación versionados en deploy/tapa (opcional, tras ver git ls-files):
# git rm --cached deploy/tapa/module/*.o deploy/tapa/module/.*.cmd

# ---- B. CONFIRMACIÓN: imágenes de arranque antiguas (~12,7 GiB) ----------
# Lista de las que se CONSERVAN; borra todas las demás boot-*.img
cd build/bootimg
KEEP='boot-uke-senemos-7.2.9-v7.img boot-uke-senemos-7.2.9-v8a.img boot-uke-senemos-7.2.9-v8b.img boot-uke-senemos-7.2.9-v8c.img boot-uke-senemos-7.2.9-v8d.img boot-ukek13-dsid.img boot-ukek13.img boot-ukek18.img boot-uke-k52b2-bateria.img boot-uke-k52L11.img boot-uke-k52L19.img boot-uke-k52L22.img boot-uke-k52L56.img'
for f in boot-*.img; do case " $KEEP " in *" $f "*) ;; *) echo "rm -v $f";; esac; done   # revisar la lista y quitar el echo
cd ../..

# ---- C. CONFIRMACIÓN: builds y árboles de kernel viejos (~8,7 GB) --------
# (conserva config-senemos-ouke5)
cp -a kernel/pokes/senemos-ouke5/build/config-senemos-ouke5 /tmp/   # o a ~/backups; luego:
# find kernel/pokes/senemos-ouke5/build -mindepth 1 -maxdepth 1 ! -name 'config-senemos-ouke5' -exec rm -rf {} +
# rm -rf kernel/pokes/senemos-ouke6/build kernel/pokes/senemos-build kernel/pokes/k52L33-tree kernel/pokes/optim-ouke6/build

# ---- D. CONFIRMACIÓN: rootfs viejos (4,3 GB), tras confirmar backups ------
# sha256sum -c ~/backups/uke-rootfs-20261023.tar.zst.sha256   # comprobar antes
# rm -f build/rootfs/rootfs-uke-l76-8g.img build/rootfs/rootfs-uke-k521.img   # (y arch-rootfs.img si se decide; anotarlo en SHA-BUENOS)

# ---- E. CONFIRMACIÓN: dedupe de backup-par-bueno (~200 MB, sin perder datos)
ln -f build/backup-par-bueno/vendor_boot-stock.img build/backup-par-bueno/vendor_boot_b-lee.img
ln -f build/backup-par-bueno/init_boot-stock.img  build/backup-par-bueno/init_boot_b-lee.img
ln -f build/backup-par-bueno/boot-uke-k52L19.img  build/bootimg/boot-uke-k52L19.img

# ---- F. CONFIRMACIÓN: archivo, android, versionados -----------------------
# rm -f archivo/out/acm-L45.log archivo/out/acm-trigger-035245.log
# rm -rf archivo/logs/* ; rm -rf android/dt-full-uke-android
# (versionados; el commit posterior sí aparece:)
# git rm -r build/stage-escritorio build/backup/trees-historicos

# ---- G. git (sin reescribir historia) -------------------------------------
# git gc --prune=now
```

Cada línea de B a F está comentada o limitada a un `echo` a propósito: no ejecutes nada sin comprobar. Antes de B, C y D conviene confirmar que la tablet sigue arrancando con v8c y que existe copia de `build/backup-par-bueno/`.

## 8. Ejecutado (27-oct-2026, gestora, con OK del dueño)

Disco del PC: **5,9 GB libres → 35 GB** (`df -h /`).

- **§3 seguro (A)**: borrado entero (5,9 → 14 GB). Commit `1f10de9`.
- **B. Imágenes de arranque**: 135 borradas (13 de ellas versionadas, con `git rm`). Quedan las 13 de la lista KEEP. Corrección al §4.1: 11 de las borradas **sí** constaban en `SHA-BUENOS.txt` (bisectA, fix529, k47-pantalla, k56…k64; filas #505–#550). Son registros de sha de experimentos de la fase de pantalla, no pares a conservar; el sha queda en `SHA-BUENOS.txt` y en el ledger. Después: 27 GB libres.
- **C. Builds de kernel**: borrados `senemos-ouke5/build` (salvo `config-senemos-ouke5`, con copia en `~/backups/uke-kconfig/`), `senemos-ouke6/build` y `optim-ouke6/build`. Se conservan `senemos-build`, `k52L33-tree` y todo el linaje v8d de `optim-ouke6`. Después: 31 GB libres.
- **D. Rootfs viejos**: antes, `sha256sum -c` y `zstd -t` en verde para `~/backups/uke-rootfs-20261020.tar.zst` y `…20261023.tar.zst`. Borrados `rootfs-uke-l76-8g.img` y `rootfs-uke-k521.img` (quedan sus `.sha256`). Se conserva `arch-rootfs.img`. Después: 34 GB libres.
- **E. Dedupe + git gc**: 3 hardlinks verificados por sha (`vendor_boot_b-lee`, `init_boot_b-lee`, `boot-uke-k52L19` en `bootimg/`). `git gc --prune=now`: 1480 objetos sueltos (475 MiB) → 0; packs 2,03 GiB. Después: 35 GB libres.
- **Sin tocar**: el grupo F (archivo, android, `stage-escritorio`, cámaras) y los scripts viejos.
