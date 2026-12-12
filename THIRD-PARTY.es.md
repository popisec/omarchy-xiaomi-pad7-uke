# Trabajos de terceros

[English](THIRD-PARTY.md) · **Español**

Este repo es mayoritariamente trabajo propio, pero incluye ficheros que vienen de
otros proyectos. Esos **conservan su licencia original** y no se re-licencian con la
del proyecto. Esta tabla es la referencia; si un fichero no aparece aquí y lleva
cabecera `SPDX-License-Identifier`, esa cabecera manda.

| Qué | De dónde | Licencia | Dónde está |
|---|---|---|---|
| **Kernel en uso: árbol «senemos»** | [MCC45TR/senemos-uke-kernel-mainline](https://github.com/MCC45TR/senemos-uke-kernel-mainline) @ `43e4036e` (Linux 7.2.9 + 78 parches, display DPU/DSI nativo para el panel o82) | **MIT** (empaquetado y scripts) / **GPL-2.0-only** (los ficheros C derivados del kernel, que llevan su propio SPDX) | Base del kernel desde el 17-oct. Sus fuentes **no** se versionan aquí; los parches propios del proyecto, sí (`build/gates/senemos/patches/`, `capas/2-sistema/multimedia/camaras/patches/`, `capas/2-sistema/multimedia/audio/kernel/`) |
| Linux kernel del linaje **histórico** «palawan» (fuentes y parches) | [palawan-mainline/linux](https://codeberg.org/palawan-mainline/linux), rama `palawan/v7.2-rc2` | **GPL-2.0-only** | `build/gates/patches/`, `build/gates/patches/k47-fuentes/`, `build/gates/patches/k52L33-fuentes/`, `build/gates/patches/k52L39-fuentes/`, `capas/2-sistema/multimedia/audio/kernel/`, `capas/2-sistema/red/bt/`, `capas/2-sistema/multimedia/camaras/patches/`, `capas/2-sistema/energia/tapa/` |
| Configuraciones de kernel (`.config`) | cada build del proyecto | GPL-2.0-only (siguen al kernel) | `capas/0-kernel/config/` |
| Topologías de audio AudioReach | [linux-msm/audioreach-topology](https://github.com/linux-msm/audioreach-topology), commit `35e482d` | **BSD-3-Clause** (© 2021-2024 Linaro Ltd) | `capas/2-sistema/multimedia/audio/topology/src/` (texto de `UPSTREAM.txt`, sha256 en `UPSTREAM.sha256`, licencia en `LICENSE.BSD-3-Clause`) |
| Módulos de topología derivados de AudioReach | ídem, modificados | **BSD-3-Clause** (conservan el aviso de Linaro) | `capas/2-sistema/multimedia/audio/topology/uke/` |
| Megapixels 1.8.3 (parches) | [megapixels-org/Megapixels](https://gitlab.com/megapixels-org/Megapixels), tag `1.8.3` | **GPL-3.0-or-later** | `capas/2-sistema/multimedia/camaras/megapixels/000{1..7}-*.patch` (cabecera SPDX en cada parche) |
| Plugin de teclado en pantalla | [alertxsto/omarchy-touch-mode](https://github.com/alertxsto/omarchy-touch-mode) (id `omarkyy.tablet` 1.0.0) | **MIT** | `capas/3-escritorio/teclado-y-gestos/touch-mode/fork/`, `capas/3-escritorio/teclado-y-gestos/touch-mode/upstream/` |
| Lista de frecuencias del español | [hermitdave/FrequencyWords](https://github.com/hermitdave/FrequencyWords), OpenSubtitles 2018 | **CC-BY-SA-4.0** (© Hermit Dave) | `capas/3-escritorio/teclado-y-gestos/touch-mode/fork/dict/es.txt` (atribución en `dict/README`, texto legal en <https://creativecommons.org/licenses/by-sa/4.0/legalcode>) |
| Parches propios sobre el árbol «senemos» (`0045`, `0046`, `0001` del ABL) | de este proyecto, sobre ficheros GPL-2.0-only del upstream | **GPL-2.0-only** | `build/gates/senemos/patches/`, `capas/2-sistema/multimedia/camaras/patches/` |
| Derivados de Omarchy (ficheros de shell, QML de la barra y el lanzador) | [omarchy](https://omarchy.org) (`edge/aarch64`) | **MIT** | `capas/3-escritorio/shell/omarchy/files/`, `capas/3-escritorio/teclado-y-gestos/escritorio-tactil/uke.launcher/`, `capas/3-escritorio/fases-t/tablet-t5/` |
| Paquetes de Arch Linux ARM del rootfs | Arch Linux ARM | **variada** (GPL-2.0/3.0, LGPL, MIT…) | no se publican; sus textos de licencia van en `/usr/share/licenses` de la imagen |
| Plugin Navidrome para la barra | [backmeupplz/omarchy-navidrome](https://github.com/backmeupplz/omarchy-navidrome) 0.2.1 | **MIT** | `capas/4-apps/resto-apps/uke.navidrome/` |
| XML de protocolos Wayland | upstream de Wayland / wlroots | **MIT** | `capas/3-escritorio/teclado-y-gestos/touch-mode/*/virtual-keyboard-unstable-v1.xml`, `input-method-unstable-v2.xml` |
| Shell móvil **omamobile** (barra, ajustes rápidos, inicio, conmutador) | [derekross/omamobile](https://github.com/derekross/omamobile) @ `c6d21721` (paquete) y `b5baaea7` (plugins copiados, ver su `SOURCE.md`) | **MIT** (© 2026 Derek Ross) | `capas/3-escritorio/shell/omamobile-tablet/paquete/`, `.../paquete/vendor/omdroid/omamobile/` |
| Paquete `uke-omarchy` (parches sobre Omarchy, `uke-update`, actualizador) | trabajo propio sobre ficheros de Omarchy y omamobile | **MIT** (lleva el `LICENSE` de omamobile; los parches siguen la licencia de Omarchy) | `capas/3-escritorio/shell/uke-omarchy/` |
| Driver del táctil Novatek NT36xxx | reimplementación propia sobre el driver *in-tree* del kernel | **GPL-2.0-or-later** | `build/gates/prepara/novatek/`, `capas/2-sistema/entrada/lapiz/` |

## Licencia de este repo

El trabajo propio del proyecto está bajo **GPL-2.0-or-later** (`LICENSE`), por
compatibilidad con el kernel, del que derivan buena parte de los parches. Los
ficheros de la tabla de arriba conservan su licencia y **no** se re-licencian.

Una consecuencia práctica, y un matiz que conviene no saltarse: hay ficheros
**GPL-2.0-only** (los derivados del kernel: `uke-abl.c`, `arm-smmu-qcom.c`,
`qcom-rpmh-regulator-uke.c`…) y otros **GPL-3.0-or-later** (los parches de
Megapixels). La GPL-2.0-only **no** puede relicenciarse a la v3, así que quien
redistribuya **el conjunto** debe hacerlo bajo la GPL-2.0 (la v3 no cubre lo
GPL-2.0-only) y tratar los ficheros GPL-3.0-or-later como una agregación
separada, cada uno con su licencia. En la práctica, el conjunto se
distribuye por tanto bajo la GPL-2.0: los ficheros propios son GPL-2.0-or-later
(compatibles con eso) y las excepciones se **declaran fichero por fichero**, que es
lo que hace esta tabla.

## Qué NO está aquí

Ni firmware, ni ACDB, ni `.fsm`, ni módulos `.ko`, ni imágenes de partición, ni
volcados de `vendor`/`odm` de Android. Son material del fabricante y no se
redistribuyen: los scripts los citan por **sha256** y su origen. Ver la sección
«Qué NO hay en el repo» de [`BUILD.md`](BUILD.md).

## Procedencia de lo que es dato y no código

Algunos valores del aparato (secuencias de registro, timings, calibraciones) se
transcribieron del driver del fabricante o de volcados de Android. Son **datos
funcionales**, no código del fabricante, y el código que los usa es propio: está
documentado en las cabeceras de cada fichero. Los ficheros de origen no se
versionan.
