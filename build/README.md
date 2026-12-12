# build/ — artefactos de F5 (primer boot de Arch)

Salidas de los subagentes, una carpeta por flujo. **Nada aquí se flashea sin pasar los gates.**

| Carpeta | Flujo | Contenido esperado |
|---|---|---|
| `init/` | A1 | `ukeinit-arch`, `gadget-setup-arch.sh`, initramfs `cpio.gz`, informe de cambios |
| `rootfs/` | A2 | `arch-rootfs.img`, `.img.gz`, `SHA-ARCH.txt`, `INFORME.md` |
| `bootimg/` | A3 | herramienta de repack, `boot-arch-uke.img`, informe de aserciones |
| `gates/` | A4 | `SHA-BUENOS.txt`, `pre-registro-ledger.md`, `check-session-b.sh` |

**Entorno (verificado 27-sep-2026):** host **x86_64 EndeavourOS** (`uname -m` = x86_64, NO aarch64).
`sudo` **pide contraseña** (no disponible). `qemu-aarch64` user-mode **funciona** (verificado).
`mkfs.ext4 -d <dir>` **funciona sin root** (verificado: crea la imagen y `debugfs` lee el contenido).
**NO hay binfmt para aarch64** y `docker --platform linux/arm64` **no emula** (`exec format error`)
⇒ `pacstrap` en contenedor no vale. `abootimg`, `pacstrap` y `busybox` **no están instalados**.
Base de Arch ARM: `http://os.archlinuxarm.org/os/ArchLinuxARM-aarch64-latest.tar.gz` → **200**;
`.sig` y `.md5` también 200. Los **mirrors de paquetes de ALARM no responden** desde esta máquina
(probados: mirror.archlinuxarm.org, archlinuxarm.org, os.archlinuxarm.org, dogado, babylon) — que
cada flujo lo verifique por su cuenta y no dé por hecho que hay red de paquetes.
