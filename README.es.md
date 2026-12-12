# Omarchy en la Xiaomi Pad 7 «uke» (Snapdragon 7+ Gen 3 / SM7675, aarch64)

[English](README.md) · **Español**

![Omarchy en la Xiaomi Pad 7 «uke»](docs/img/banner.png)

[![CI](https://github.com/popisec/omarchy-xiaomi-pad7-uke/actions/workflows/ci.yml/badge.svg)](https://github.com/popisec/omarchy-xiaomi-pad7-uke/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/popisec/omarchy-xiaomi-pad7-uke?label=release)](https://github.com/popisec/omarchy-xiaomi-pad7-uke/releases)
[![Licencia](https://img.shields.io/github/license/popisec/omarchy-xiaomi-pad7-uke)](LICENSE)

> **In English, in short.** A working port of [Omarchy](https://omarchy.org) (Arch Linux ARM + Hyprland + Quickshell)
> to the **Xiaomi Pad 7** (codename `uke`, Snapdragon 7+ Gen 3 / SM7675). It runs a custom mainline-based kernel
> (`7.2.9-senemos`) booted from Android's A/B `boot.img` (no UEFI, no U-Boot), and has been the author's daily tablet
> since October 2026: display, GPU, touch, pen, Wi-Fi, Bluetooth, speakers, mic, battery, suspend and cameras (stills)
> work. On top sits a touch layer: mobile-style home screen, quick settings, gestures, on-screen keyboard, notifications
> and a guarded updater. **This is a lab notebook, not an installer**: no vendor firmware or images are shipped, and
> reproducing it needs an unlocked tablet and firmware extracted from your own device. Docs are in Spanish.

> **Instantánea del 12-dic-2026** (cuaderno privado `d69f8dc9`). El estado del aparato está verificado en la tablet
> entre el 5 y el 10-dic; el repo público se actualiza a saltos. Proyecto **experimental y personal**, sin afiliación con
> Xiaomi ni con Omarchy (marcas de sus titulares). Seguir los pasos sin entenderlos puede dejar la tablet sin arrancar.

## Cómo se ve

| Inicio y apps | Ajustes rápidos |
|---|---|
| ![Cajón de apps](docs/img/apps.png) | ![Ajustes rápidos con perfiles de energía](docs/img/ajustes-rapidos.png) |
| **Teclado en pantalla** (español, dictado offline) | **Actualizador** (estados en la barra) |
| ![Teclado en pantalla](docs/img/teclado.png) | ![Estados del actualizador](docs/img/actualizador.png) |

## Qué funciona (dic-2026)

| Parte | Estado | Notas |
|---|---|---|
| Arranque | ✅ | `boot.img` de Android en el slot `_a` (rollback re-flasheando el par anterior), kernel `7.2.9-senemos` (`-ouke10`), greetd con autologin |
| Pantalla y GPU | ✅ | Panel o82 3200×2136 a 60 Hz, Adreno 732 con freedreno (Mesa 26.3) |
| Táctil | ✅ | Novatek NT36532 con driver propio; gestos de 1–4 dedos, rechazo de palma |
| Lápiz | ✅ | Xiaomi Focus Pen por BLE: presión, inclinación, botones configurables; se re-empareja solo |
| Wi-Fi | ✅ | WCN6750 (ath11k) |
| Bluetooth | ✅ | A2DP, auriculares y el lápiz |
| Audio | ✅ | Altavoces (FS19xx) y micrófono. El volumen máximo de los altavoces es bajo (arreglo sin probar) |
| Batería y carga | ✅ | Carga rápida, perfiles Ahorro / Equilibrado / Rendimiento |
| Suspensión | ⚠️ | s2idle por botón y funda; el SoC **no baja a su estado más profundo** (consume más de lo que debería) |
| Cámaras | ⚠️ | Trasera y frontal en Megapixels con autofoco por software; **sin vídeo** |
| Rotación y funda | ✅ | Rotación automática, sensor de tapa |
| Teclado físico | ✅ | El teclado en pantalla se esconde solo al conectarlo |
| Actualizar Omarchy | ⚠️ | Solo a través de `uke-update` / actualizador propio, que reaplica los parches de la tablet |
| Recuperación sin PC | ❌ | Si el slot se estropea hace falta fastboot desde un PC |

El detalle, con fechas y medidas: [`ESTADO.md`](ESTADO.md). Lo que hay en la tablet ahora mismo, en el cuaderno:
[`docs/proyecto/ESTADO-VIVO.md`](docs/proyecto/ESTADO-VIVO.md).

## Cómo reproducirlo en una Pad 7 (en parte)

> ⚠️ Requiere conocer fastboot y aceptar el riesgo. El repo **no** trae firmware ni imágenes del fabricante, y **no
> basta para llegar al escritorio desde cero**: el kernel que se reconstruye con lo publicado es el `-ouke5` de octubre
> (no el `-ouke10` que corre hoy) y faltan el `initramfs` y los paquetes de Omarchy. Lo que falta y por qué:
> [`BUILD.md`](BUILD.md) §2. Este es el orden en que se hizo aquí.

1. **Desbloquear el bootloader** con el proceso oficial de Xiaomi (Mi Unlock, con su espera). No toques `vbmeta`.
   Contexto: [`docs/base/B-arranque-arch-uke.md`](docs/base/B-arranque-arch-uke.md).
2. **Sacar el firmware de tu propia tablet / ROM oficial** (WPSS, ADSP, CDSP, GPU, ACDB…): cómo y con qué sha256 en
   [`BUILD.md`](BUILD.md) §«Qué NO hay» y en los `PKGBUILD` de [`build/pkg/`](build/pkg/).
3. **Compilar el kernel** en un PC: [`build/gates/senemos/`](build/gates/senemos/README.md) reconstruye el árbol
   (upstream [senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) + parches propios) y lo
   compila con la config publicada. El `boot.img` se monta sobre la base de tu propia tablet (`extraer-boot-base.sh`).
4. **Flashear con gates** (backup del par `boot`+`dtbo`, sha256 pre-registrado, un cambio por ciclo): los
   `build/gates/flash-*-gated.sh` sirven de modelo (esperan los sha de las imágenes del autor, que no se publican);
   reglas en [`docs/proyecto/REGLAS.md`](docs/proyecto/REGLAS.md).
5. **Instalar Arch + Omarchy** en el rootfs: [`build/gates/prepara/install-omarchy-uke.sh`](build/gates/prepara/install-omarchy-uke.sh).
6. **Desplegar las capas** de abajo arriba, cada una con su `deploy.sh check` antes de `apply`
   (`make themes` las lista; `make deploy-<tema>` pasa su check).

## Cómo está organizado

| Ruta | Qué hay |
|---|---|
| [`capas/`](capas/README.md) | Lo que se despliega, **de abajo arriba**, cada capa con su README |
| ├ [`0-kernel/`](capas/0-kernel/README.md) | Configs del kernel, árboles de medida, carga del ADSP, guarda de módulos |
| ├ [`1-arranque/`](capas/1-arranque/README.md) | Del kernel al escritorio: slot A/B, watchdog, `uke-desktop` → greetd |
| ├ [`2-sistema/`](capas/2-sistema/README.md) | Energía, red (Wi-Fi, BT, Tailscale), entrada (táctil, lápiz), audio y cámaras |
| ├ [`3-escritorio/`](capas/3-escritorio/README.md) | Shell táctil (omamobile, avisos, parches `uke-omarchy` + actualizador), teclado y gestos |
| └ [`4-apps/`](capas/4-apps/README.md) | Apps y ajustes para la tablet (Nextcloud, Grayjay, Steam/Claude Code, notas…) |
| [`build/gates/`](build/gates/) | Scripts de build, repack de `boot.img`/`dtbo`, flash con gates, parches del kernel |
| [`build/pkg/`](build/pkg/) | PKGBUILD que empaquetan el firmware **que extraes tú** |
| [`herramientas/`](herramientas/) | Turnos entre sesiones, consola y vigía de fastboot, registro largo |
| [`docs/base/`](docs/base/) | Informes de partida A–G (congelados): port, arranque, Hyprland, capa tablet, paquetes, plan, índice |
| [`docs/informes/`](docs/informes/) | Informes de cada sesión, por tema |
| [`docs/notas/`](docs/notas/NOTAS-OMARCHY.md) | La bitácora completa, por meses |
| [`docs/proyecto/`](docs/proyecto/) | El cuaderno: instrucciones de trabajo, estado vivo, reglas y objetivos |
| `deploy/<tema>` | Symlinks de compatibilidad a su sitio en `capas/` (los documentos antiguos citan esas rutas) |
| [`HARDWARE.md`](HARDWARE.md) · [`BUILD.md`](BUILD.md) · [`CHANGELOG.md`](CHANGELOG.md) | El aparato · qué se puede reconstruir · cronología |

## Notas sobre esta copia

- Se publica **por instantáneas** desde un cuaderno privado (más de 1500 commits); los hashes que citan los documentos
  no existen aquí. Lo que no se publica: binarios y firmware del fabricante, imágenes, volcados de Android, logs crudos,
  capturas personales y el ledger de flasheos. Por eso algunas referencias internas apuntan a ficheros ausentes
  (están listadas en `tools/link-baseline.txt`).
- Datos anonimizados con [`tools/redact.py`](tools/redact.py): IPs → `192.0.2.x` / `100.64.0.x`, MACs →
  `02:00:5e:00:00:xx`, redes Wi-Fi → `RED-EJEMPLO-n`, contraseñas → `<CONTRASEÑA…>`, nombres de máquina →
  `PC-PORTATIL` / `SERVIDOR-01`, usuario → `USUARIO` en los textos y `usuario` en el código (un nombre válido:
  `usuario-uke`, `usuario.serpbar`), proyectos hermanos → `~/proyectos/otro-proyecto`. El enlace USB `192.168.42.x` es el real.
- Lo que es vida privada del autor (cuentas, cómo guarda credenciales, estudios, servicios de terceros) se ha quitado
  de la bitácora y los informes: verás «Entrada omitida en la copia pública». Tampoco van extractos de desensamblado
  ni datos sacados de binarios del fabricante.
- Los ficheros idénticos (sobre todo `.config` de kernel de la bisección) son symlinks al canónico.
- Documentación escrita por el autor con ayuda de herramientas de IA; cada dato lleva su fuente y su fecha.
- La CI comprueba que no entren secretos (`gitleaks`), binarios ni ficheros de más de 10 MiB, que los manifiestos
  cuadren y que no se rompan referencias nuevas. `make ci` corre la parte local.

## Contribuir y seguridad

Las correcciones valen más que los informes nuevos: [`CONTRIBUTING.md`](CONTRIBUTING.md). Si ves un dato que no debería
ser público, no abras un issue: [`SECURITY.md`](SECURITY.md).

## Licencia

[GPL-2.0-or-later](LICENSE), por compatibilidad con el kernel. Lo que viene de otros proyectos conserva su licencia:
[`THIRD-PARTY.md`](THIRD-PARTY.md) manda sobre esta sección.
