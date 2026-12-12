# Capa 0 — kernel, firmware y dtbo

[English](README.md) · **Español**

Lo que vive **dentro del kernel** o se carga antes de que haya un rootfs útil. Es la capa más cara: un error aquí gasta
intentos de slot. Antes de tocar nada, `docs/proyecto/AGENTS.md` → «Reglas de trabajo», «Reglas de método» y «Presupuesto de operación».

**Qué hay en la tablet ahora:** lo dice `docs/proyecto/ESTADO-VIVO.md` (apartado «Aparato»), no este fichero. Los shas de los pares buenos
están en `build/gates/SHA-BUENOS.txt` y sus copias en `build/backup-par-bueno/`.

| Carpeta | Qué es | Notas |
|---|---|---|
| `config/` | Configs del kernel `senemos` por versión (`.config`, fragmentos) | `build/kernel-config` apunta aquí |
| `configs-k52/` | Configs de la serie k52 (bisección L0–L29, histórica) | `build/kernel-configs-k52` |
| `trees/` | Árboles fuente ligeros/parches (`linux-senemos-20261017`, `linux-l76r-20261017`) | `build/linux-*` |
| `pokes/` | Árbol de build real (7,3 GB, **fuera de git**: derivado; se rehace con `build/gates/build-pokes.sh`) | `build/kernel-pokes` |
| `carga-adsp/` | Firmware ADSP (blobs fuera de git, citados por sha en `adsp-fw.sha256`), módulos `mods-7.2.0-rc2-palawan`, generadores `mkdtbo-s28x.py`, pre-registros L43–L48/S282–S286, `uke-adsp-load.sh` + `uke-adsp.service` | antes `charge` → aquí |
| `guardas/` | `etc/modprobe.d/uke-senemos-guard.conf`: blacklist de módulos aún no probados en el kernel actual (evita bucles de arranque por autoload) | se instala a mano |

## Cómo se construye y se flashea

1. Compilar en el PC, **desprendido** (`setsid nohup … &`, `env MAKE=/usr/bin/make ARCH=arm64`): scripts `build/gates/build-*.sh`.
2. Empaquetar: `build/gates/repack-*` → `build/bootimg/boot-uke-senemos-<ver>.img` (+ `.sha256` y informe).
3. Pre-registrar el sha en `docs/ledger/FLASH-LEDGER.md` (fila nueva) **antes** de flashear.
4. Flash con gate: `build/gates/flash-senemos-<ver>-gated.sh` (lleva su `--rollback`). dtbo: `fdtoverlay` + `herramientas/flash/uke-dtbo-check.py`.
5. Consola armada antes (`herramientas/flash/uke-console-cap.sh`) y vigía (`herramientas/flash/uke-fastboot-watch.sh`).

Los módulos que no van en el boot.img (audio, BT, cámaras, tapa…) están en la capa 2, en el componente que los usa.
