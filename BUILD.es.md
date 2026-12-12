# Build

[English](BUILD.md) · **Español**

Qué se puede reconstruir desde este repo, qué no, y qué hace falta.

> El repo contiene el **código** y los **informes**, no los
> artefactos. Lo que se reproduce aquí es el **árbol de fuentes del kernel** (con
> su config y sus parches); lo que **no** se reproduce es el `boot.img`, la
> imagen base del rootfs, el initramfs y los paquetes de Omarchy, porque son
> material del fabricante o material que pesa demasiado y lleva datos que no
> deben publicarse (ver §2).

## 1. Lo que sí es reproducible

| Qué | Cómo | Notas |
|---|---|---|
| Rootfs de Arch ARM + Omarchy | `build/rootfs/mk-rootfs-l76.sh`, `capas/3-escritorio/shell/omarchy/deploy.sh` | Necesita el rootfs base y los blobs del fabricante (ver §4) |
| Módulos propios (táctil, lápiz, tapa, BT, audio, cámaras) | `build/gates/compilar-panel-o82.sh` y hermanos | Compilan contra el árbol de kernel; salen `.ko` fuera de git |
| Overlays DT (`dtbo`) | `capas/0-kernel/carga-adsp/mkdtbo-s28*.py` | La **base** del overlay (un `dtbo` de Android) no se publica: ver §2 |
| `boot.img` | `build/gates/repack-*.py` | Parte de un `boot.img` **externo** (ver §2), no del repo |
| Plugin de la shell (teclado en pantalla, barra, cargador) | `capas/3-escritorio/shell/plugins-tablet/deploy.sh`, `.../touch-mode/deploy.sh` | QML + Python, sin dependencias del fabricante |

## 2. Lo que NO es reproducible (y por qué)

> **Resumen, para el que solo quiere saber si puede arrancar su tablet: casi, pero no.**
> El **árbol de fuentes del kernel ya es reproducible** (tarball oficial + upstream público +
> parches propios; 78 parches aplicados limpios, config válida con `olddefconfig`). Faltan
> **cuatro** cosas para llegar al escritorio, y el kernel que se reconstruye es el `-ouke5` de octubre:
>
> 1. el **`initramfs`** de la variante viva (su generador no está versionado; `build-ouke5.sh` compila con `--sin-initramfs`),
> 2. la **base del `boot.img`**, que es material del fabricante (se publica cómo sacarla: `extraer-boot-base.sh`),
> 3. los **.pkg de la capa Omarchy** (342), que no se publican,
> 4. el **firmware de carga** (56 blobs), que es del fabricante y no se redistribuye.
>
> Los kernels de diciembre (v8e `-ouke10`, v8g `-ouke11`) salen de un árbol reconstruido a mano que **no** se
> reproduce entero con lo publicado: [`build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md`](build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md).

### 2.1 El kernel: dos linajes

| Linaje | Qué es | Estado |
|---|---|---|
| **palawan** (26-sep → 17-oct) | Rama `palawan/v7.2-rc2` de [palawan-mainline](https://codeberg.org/palawan-mainline/linux) + los parches de `build/gates/patches/`. Sus scripts de build son los `build/gates/build-k*.sh` y su receta forense, `BUILD-RECIPE-DORADA.md` | **Histórico** |
| **senemos** (17-oct → hoy) | [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) (MIT) @ `43e4036e`: Linux 7.2.9 + 78 parches, con **display DPU/DSI nativo** para el panel o82. Los scripts son los `build/gates/flash-senemos-v*.sh` | **Vigente** |

El kernel que arrancaba el 22-oct-2026 era `7.2.9-senemos.1.4054.3-ouke5` (v6), en el slot `_a` (en dic-2026 corre `-ouke10`, v8e, que no se reproduce entero con lo publicado: ver [`ESTADO.md`](ESTADO.md)).

**Del linaje vigente sí se publica**: su `.config` (`capas/0-kernel/config/senemos-ouke5.config`),
sus **parches propios** sobre ese árbol (`build/gates/senemos/patches/0001-*`,
`capas/2-sistema/multimedia/camaras/patches/0045-*`, `0046-*`, y los de audio en
`capas/2-sistema/multimedia/audio/kernel/`) y la **receta para reconstruir el árbol**:
[`build/gates/senemos/reproducir-arbol.sh`](build/gates/senemos/reproducir-arbol.sh).

⚠️ **Lo que NO llega hasta el final**: el árbol se reconstruye y `build/gates/senemos/build-ouke5.sh`
lo compila, pero **empaquetarlo** en un `boot.img` arrancable necesita el `initramfs` de la variante viva
(no publicado) y la base del `boot.img` del fabricante. Ver §2.4.

**El linaje palawan tampoco era reproducible desde el repo**, y su análisis forense lo explica:
la build «dorada» salía de `build/kernel-pokes/k18-tree/`, un árbol **gitignored** sin `.git` propio
con el acumulado de pokes K18→K49, y `palawan-mainline` **no** es el mismo código (diff de 23
ficheros). El banner `7.2.0-rc2-palawan+` tampoco era una diferencia de configuración: el `+` lo
añadía `scripts/setlocalversion` porque el árbol era un repo git **sucio**. Está en
[`build/gates/BUILD-RECIPE-DORADA.md`](build/gates/BUILD-RECIPE-DORADA.md) y en
`docs/informes/kernel/FORENSE-BUILD-20261006.md`.

### 2.2 Las otras tres entradas que faltan

| Falta | De dónde sale hoy | Por qué no está en el repo |
|---|---|---|
| Árbol de fuentes del kernel | ✅ **ya es reproducible**: `build/gates/senemos/reproducir-arbol.sh` (tarball oficial de kernel.org + upstream público + parches propios) | — |
| `.config` del kernel vigente | ✅ **ya está versionado**: `capas/0-kernel/config/senemos-ouke5.config` (pasa `olddefconfig` sin cambiar una línea) | — |
| **Compilar el kernel** | ✅ `build/gates/senemos/build-ouke5.sh` produce un `Image.gz` con el vermagic `7.2.9-senemos.1.4054.3-ouke5` | hace falta el initramfs, o compilar con `--sin-initramfs` |
| Imagen base del rootfs | ❌ **no se publica**: lleva dentro el firmware del fabricante (adsp, cdsp, wpss), el hash de la contraseña de root, las claves SSH de host y rutas del entorno de quien la construyó — justo lo que la política de este repo declara no redistribuir. Se publica **la receta** (§2.4) | — |
| Base del `boot.img` | ❌ **no se publica**: se saca de la propia tablet con `build/gates/senemos/extraer-boot-base.sh` (`fastboot fetch boot`) | Material del fabricante |

### 2.3 Lo que sí está y sí funciona

- Los **parches** del kernel, con su contexto y su historia.
- Los **overlays DT** (`capas/0-kernel/carga-adsp/mkdtbo-*.py`), salvo la imagen base.
- Todos los **despliegues** sobre la tablet (audio, bt, táctil, lápiz, cámaras, batería, carga,
  suspensión, tapa, wifi, omarchy, plugins), con sus `deploy.sh` y sus manifiestos de sha256.
- Los **servicios** y el `bootguard`, que son lo que hace que la sesión Omarchy levante sola.
- La **documentación** de cada ciclo, con la evidencia.

### 2.4 Qué haría falta para que un tercero lo reprodujera

1. ✅ **Hecho**: el árbol de fuentes del kernel se reproduce con
   [`build/gates/senemos/reproducir-arbol.sh`](build/gates/senemos/reproducir-arbol.sh)
   (tarball oficial de kernel.org + upstream público + parches propios), y el `.config`
   está versionado. Verificado: 11 diferencias de ~80.000 ficheros.
2. La **imagen base del rootfs**: se *construye*, no se publica. Publicar la imagen lleva dentro
   el firmware del fabricante, el hash de la contraseña de root, las claves SSH de host y rutas
   del entorno de quien la hizo. Lo que se publica es la receta (`build/rootfs/mk-rootfs-l76.sh` y
   `build/gates/prepara/install-omarchy-uke.sh`).
3. El `boot.img` base **tampoco se publica** (material del fabricante; la CI lo bloquea). Se publica
   `build/gates/senemos/extraer-boot-base.sh`, que lo saca de la tablet con `fastboot fetch boot`.
4. Fijar la toolchain (ver §3) con su procedencia. ⚠️ La config del kernel lleva
   `CONFIG_CC_VERSION_TEXT="clang version 23.1.3"`, pero la build de referencia se hizo con
   **23.1.1**: el banner (y con él los sha que comparan los gates de flasheo) cambia.
5. Versionar el generador del initramfs de la variante viva (`mkcpio-k52b2`). El script de build de la
   ouke5 ya está (`build/gates/senemos/build-ouke5.sh`).

## 3. Requisitos del host

Para los builds de kernel (el host de referencia es un x86_64 con Arch):

| Herramienta | Versión | Para qué |
|---|---|---|
| `clang` + `lld` | **23.1.1** (la de referencia) | Compilar el kernel. ⚠️ La versión **cambia el banner** (`CONFIG_CC_VERSION_TEXT`) y con ella los gates que comparan sha. En Arch actual ya viene 23.1.3: o se instala 23.1.1 aparte, o se ajustan los gates |
| `make`, `bc`, `flex`, `bison`, `libelf`, `openssl` | — | Kbuild |
| `dtc`, `fdtoverlay` | — | Device trees y overlays |
| `abootimg`, `mkbootimg` | — | Empaquetar `boot.img` |
| `e2fsprogs` (`debugfs`, `e2fsck`) | — | Montar y reparar el rootfs |
| `python3` | 3.11+ | Los scripts de análisis y de despliegue |
| `qemu-user-static` (aarch64) | — | Ejecutar herramientas ARM en el host |

Regla del proyecto: **los builds se lanzan siempre desprendidos**
(`setsid nohup … &`) con `MAKE=/usr/bin/make` y `ARCH=` explícitos, porque en
primer plano el `make` puede ser un no-op silencioso y un «build OK» vacío es
indistinguible de uno bueno.

## 4. Los blobs que hay que traer de fuera

Ninguno se versiona. Cada script que los necesita cita **sha256 y origen**:

| Qué | De dónde |
|---|---|
| Firmware WPSS / ADSP / CDSP | `NON-HLOS.bin` de la fastboot ROM HyperOS `OS3.0.303.0.WOZEUXM` (partición `modem`, FAT16, se abre con `7z`) |
| ACDB de audio, `.fsm` de los FS19xx, configs de cámara, calibración de sensores | `vendor`, `odm` y `/vendor/firmware_mnt` de la tablet |
| `qca/msbtfw11.mbn`, `ath11k/WCN6750/hw1.0/board-2.bin` | `linux-firmware` de Arch (ya es libre) |
| `boot.img`, `dtbo.img`, `vendor_boot` | La propia tablet o su ROM |

Y los `PKGBUILD` de `build/pkg/`, que llevan el sha256 de cada blob.

### Qué NO hay en el repo (y de dónde sacarlo)

Ni firmware (`.mdt/.bNN/.mbn/.bin`), ni ACDB de audio, ni el `.fsm` de los amplificadores, ni módulos `.ko`, ni
`boot.img`/`dtbo.img`/`vendor_boot`, ni volcados de Android. Para reproducirlo:

1. **ROM oficial de Xiaomi** para la Pad 7 (fastboot ROM HyperOS de la variante `uke`; la usada aquí es
   `OS3.0.303.0.WOZEUXM`). De `NON-HLOS.bin` (partición `modem`, FAT16, se abre con `7z`) salen WPSS (Wi-Fi), ADSP y
   CDSP. Ver la cabecera de `build/pkg/uke-fw-radio/PKGBUILD` y `build/pkg/uke-gpu-firmware/PKGBUILD`.
2. **Tu propia tablet en Android** (con `adb` y, para algunas rutas, root): `vendor`, `odm` y `/vendor/firmware_mnt`
   dan el resto (ACDB, `.fsm` de FS19xx, configs de cámara, calibración de sensores). Los README de
   `capas/2-sistema/multimedia/audio/` y `camaras/` dicen qué fichero exacto y con qué sha256.
3. **linux-firmware** de Arch para lo que ya es libre (`qca/msbtfw11.mbn`, `ath11k/WCN6750/hw1.0/board-2.bin`).
4. **Omarchy para aarch64**: el repo de `pkgs.omarchy.org` (ver `docs/base/A-port-omarchy-aarch64.md` y
   `docs/base/G-auditoria-documental.md` §3.1).

## 5. Verificar el clon sin la tablet

```sh
make check        # referencias a ficheros, duplicados y sintaxis de los scripts
make help         # todos los atajos
```

Y la CI (`.github/workflows/ci.yml`) comprueba en cada push que no entren secretos, que no se
versionen blobs del fabricante, que el árbol respete el `.gitignore`, que ninguna referencia a un
fichero del repo se rompa y que no haya ficheros duplicados.

## 5-bis. Lo que un tercero SÍ puede hacer hoy

- **Leer y entender el port**: los 7 informes de partida, el plan por fases, la bitácora y los
  informes por ciclo.
- **Auditar los parches** del kernel y los overlays DT.
- **Revisar y reejecutar los despliegues** sobre una tablet que ya tenga Arch instalado: los
  `deploy.sh` llevan sus gates (sha256 de lo que instalan, vermagic del módulo, firmware presente).
- **Reconstruir y compilar el kernel `-ouke5`** con `build/gates/senemos/` y los módulos propios contra él.

Lo que **no** puede es arrancar la tablet desde cero con lo que hay aquí: faltan el `initramfs` de
la variante viva, la base del `boot.img`, los 342 `.pkg` de la capa de Omarchy y los 56 blobs de
firmware de carga (§2), y el kernel de diciembre no se reproduce entero.

## 6. Fases del port

El plan ejecutable, con el orden y los criterios de «hecho» medibles, está en
[`docs/base/F-plan-por-fases.md`](docs/base/F-plan-por-fases.md) (F0–F8, 32 riesgos, 20 decisiones (D1–D20)
del dueño) y su índice en [`docs/base/G-auditoria-documental.md`](docs/base/G-auditoria-documental.md).
