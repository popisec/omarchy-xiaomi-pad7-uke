# Estado

[English](ESTADO.md) · **Español**

Qué funciona en la tablet, qué no y qué falta. **Fecha: 10-dic-2026** (medido en la tablet entre el 5 y el 10-dic) ·
instantánea publicada el 12-dic-2026.

El detalle de cada medida, con su fichero y su fecha, está en [`docs/proyecto/ESTADO-VIVO.md`](docs/proyecto/ESTADO-VIVO.md)
(el estado del cuaderno, que manda) y en la bitácora [`docs/notas/NOTAS-2026-12.md`](docs/notas/NOTAS-2026-12.md).

## Aparato

| | |
|---|---|
| **Kernel** | `7.2.9-senemos.1.4054.3-ouke10` (imagen v8e) en `boot_a`, slot `_a` marcado `Successful`. Rollback a v8d. Un v8g (`-ouke11`) está compilado y sin flashear |
| **Userland** | Omarchy **4.6.0**, Hyprland **0.57.2**, Qt 6.12.1, Mesa 26.3.1, systemd 262 |
| **Login** | `uke-desktop.service` → **greetd** con autologin (sddm instalado y desactivado) |
| **Parches de la tablet** | paquete `uke-omarchy` 0.4.x: serie de 7 parches sobre Omarchy 4.6.0, `uke-update` y actualizador automático ([`capas/3-escritorio/shell/uke-omarchy/`](capas/3-escritorio/shell/uke-omarchy/)) |
| **Memoria** | zram (tope 3,5 GiB de RAM), swappiness 60, `earlyoom` |

## Funciona

| | |
|---|---|
| **Pantalla y GPU** | Panel o82 3200×2136, Adreno 732 con freedreno |
| **Escritorio táctil** | Capa **omamobile**: inicio con widgets (reloj, batería, música, Koi), barra, ajustes rápidos con perfiles Ahorro / Equilibrado / Rendimiento, conmutador de apps, selector de fondos |
| **Avisos** | `uke.avisos` propio (deslizar, responder con el teclado, reglas por app) y un vigía de batería, Bluetooth, red, Tailscale y disco |
| **Gestos** | 1 dedo desde el borde = atrás; 3 dedos cambian de escritorio siguiendo al dedo; 4 dedos mueven la ventana |
| **Teclado** | En pantalla, en español, con sugerencias, dictado offline (Parakeet) y botón en la barra; se esconde con un teclado físico |
| **Lápiz** | Focus Pen por BLE con presión e inclinación; fuera de las apps de dibujo actúa como un dedo; botones configurables; se re-empareja solo |
| **Red** | Wi-Fi (ath11k), Bluetooth (A2DP), Tailscale en modo TUN |
| **Audio** | Altavoces y micrófono, persistentes desde el arranque |
| **Batería** | Carga, perfiles de energía, suspensión por botón y funda, registro de cada suspensión |
| **Cámaras** | Fotos con la trasera (OV13B10) y la frontal (OV08D10) en Megapixels, autofoco por software |
| **Grabar pantalla** | `gpu-screen-recorder` por el portal, con control en la barra |
| **Apps** | Immich, Super Productivity, Nextcloud, Navidrome (widget), Grayjay, Fractal, Foliate, Komikku, Bitwarden, Claude Code, OpenCode, Steam… |

## No funciona o falta

| | |
|---|---|
| **Suspensión profunda** | El SoC no llega a su estado más bajo (los reguladores `rpmh` votan TURBO y el interconnect queda a tope). Hay un experimento preparado, sin probar |
| **Vídeo con las cámaras** | No soportado |
| **Volumen de los altavoces** | Bajo; el arreglo está preparado y falta probarlo |
| **Recuperación sin PC** | Si el slot se estropea hace falta `fastboot` desde un PC |
| **Kernel reproducible** | La receta publicada ([`build/gates/senemos/`](build/gates/senemos/README.md)) reconstruye `-ouke5`. Los kernels v8e–v8g salen de un árbol reconstruido a mano que **no** se reproduce entero con lo publicado (ver [`build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md`](build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md)) |
| **Actualizar Omarchy** | Solo a través de `uke-update`; un `omarchy update` directo o un `pacman -Syu` sin revisar pueden romper la tablet |
| **IA del actualizador** | La reparación automática por Claude Code necesita un token que no está configurado |

## Referencia rápida

| | |
|---|---|
| El aparato | [`HARDWARE.md`](HARDWARE.md) |
| Qué se puede reconstruir y qué no | [`BUILD.md`](BUILD.md) |
| La cadena del botón a la sesión | [`docs/ARQUITECTURA-ARRANQUE.md`](docs/ARQUITECTURA-ARRANQUE.md) |
| Las capas y su despliegue | [`capas/README.md`](capas/README.md) |
| El mapa de documentos | [`docs/base/INDICE-DOCUMENTACION.md`](docs/base/INDICE-DOCUMENTACION.md) |
| Las reglas (backup, sha256, presupuesto de ciclos) | [`docs/proyecto/REGLAS.md`](docs/proyecto/REGLAS.md) |
| Cronología del port | [`CHANGELOG.md`](CHANGELOG.md) |
