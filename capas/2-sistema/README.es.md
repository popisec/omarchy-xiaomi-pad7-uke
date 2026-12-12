# Capa 2 — sistema

[English](README.md) · **Español**

Servicios, demonios y módulos fuera del boot.img que hacen funcionar el hardware y el sistema base, **sin interfaz propia**.
Se despliegan por SSH con el `deploy.sh` de cada componente y el turno `sistema` (`herramientas/turno/uke-turno pedir
--recurso sistema …`). Casi todos tienen un modo de comprobación local (`check`, `pc`, `--check`) que no toca la tablet:
pásalo antes de `apply`.

La columna «Estado» resume lo que dicen `docs/proyecto/ESTADO-VIVO.md` o el README del componente, con su fecha; si no coinciden, manda
ESTADO-VIVO. Muchos README de esta capa dicen «nada aplicado» porque se escribieron en la etapa de preparación (E0, B0, C0):
mira la fecha antes de creerlo.

## `energia/` — batería, carga, suspensión, temperatura

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `bateria/` | % exacto, perfiles de energía (`uke-perfil`), log de batería, `uke-suspender` (cafeína), `suspension-profunda/` (experimento) | `./deploy.sh check\|apply` | activo; suspensión profunda pendiente del dueño (ESTADO-VIVO) |
| `carga/` | Pila de carga del kernel senemos: `uke-carga.service`, gadget USB tardío, verificación de firmware | `./deploy.sh pc` (gates sin tablet) `\|check\|install\|verify` | ver README/ESTADO-VIVO |
| `suspension/` | s2idle por etapas, botón de encendido (`deploy-boton.sh`, polkit `50-uke-power.rules`), sello de reanudación | `deploy-boton.sh`, scripts de etapa | botón activo (ESTADO-VIVO, 26-oct) |
| `tapa/` | Funda = suspender: overlay `uke-tapa.dtso` + `uke_tapa.ko` (gpio-keys hall) | `./build.sh` (gate fdtoverlay) → `./deploy.sh --check\|--install\|--arm` | activo, debounce 400 ms (ESTADO-VIVO) |
| `termico/` | `uke-termico`: freno térmico de la CPU (el DT no enlaza su enfriamiento) | copiar `root/` | activo (ESTADO-VIVO, 28-oct) |
| `brillo-dual/` | Diagnóstico de los dos registros de brillo del panel | `./deploy.sh check` lee en la tablet | herramienta de medida |

## `red/` — Wi-Fi, Bluetooth, Tailscale

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `wifi/` | WCN6750 / ath11k_ahb: `uke-wifi-up.sh`, `.link`/`.network`, cierre de módulos (`modclosure.sh`); firmware fuera de git | `./deploy.sh` (sin `--go` solo verifica) | Wi-Fi en uso (ESTADO-VIVO, «Red») |
| `wifi-omarchy/` | NetworkManager solo para wlan0 (el panel de red de Omarchy) | `./deploy.sh check\|apply` (check lee la tablet) | activo (su README) |
| `wifi-qr/` | Botón «Escanear QR» en el panel Wi-Fi + claves de sistema | `./deploy.sh check\|test\|apply` | instalado |
| `wifi-regdom/` | Dominio regulador ES + red del portátil | ver README | instalado (su README) |
| `bt/` | Bluetooth WCN6750: overlays + cargador genérico `module/uke-ovl.h` (lo reutilizan `tapa`, `camaras`, `audio`) | `./build.sh`, `./deploy.sh check` | ver README (etapas B0→) |
| `bt-lapiz-reintentos/` | Backoff de reconexión al lápiz | `./deploy.sh comprobar` | preparado, NO aplicado (README, 1-nov) |
| `tailscale/` | Tailscale en modo TUN; proxy `127.0.0.1:1055` | ver README | aplicado (ESTADO-VIVO, «Red») |

## `entrada/` — táctil, lápiz, sensores de orientación

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `tactil/` | NT36532 en modo THP: `uke-touchd.py` + `thp_algo.py` (coordenadas desde la rejilla cruda), carga de firmware | `./deploy.sh check\|apply` | en uso (ESTADO-VIVO, «Pantalla y táctil») |
| `lapiz/` | Focus Pen M80P: `uke_pen.py`, enrutado, `uke-pen-mapper` (botones en `~/.config/uke-pen.conf`); pruebas offline | `install-lapiz.sh`, `desktop/install-pen-mapper.sh` | activo; falta prueba con el lápiz real (ESTADO-VIVO, 27-oct) |
| `autorotacion/` | Autorrotación por acelerómetro (T7) | `./deploy.sh check\|apply` | preparado, nada desplegado (README) |

Los gestos y el teclado en pantalla (lo que se ve) están en `3-escritorio/teclado-y-gestos/`.

## `multimedia/` — audio y cámaras

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `audio/` | ADSP/q6apm, amplificadores fs19xx, topología, ACDB (fuera de git), PipeWire, micro; módulos propios y sondas | `boot/deploy.sh` y los de cada etapa; `build-module.sh` | altavoces y micro activos; volumen bajo pendiente de prueba con el dueño (ESTADO-VIVO) |
| `camaras/` | OV13B10 trasera + OV08D10 frontal: overlays, 8 módulos, ciclos c5, `bajo-demanda/` (633 MB con salidas) | `./build.sh` → `./deploy.sh --go --push` | Megapixels 1.8.3 con las dos cámaras, sin vídeo (ESTADO-VIVO) |

## `base/` — hora, memoria, CPU, paquetes, llavero

| Carpeta | Qué es | Despliegue | Estado (fuente) |
|---|---|---|---|
| `hora/` | Hora correcta sin red (desfase RTC guardado en `/var/lib/uke/rtc-offset`) | ver README | ver README |
| `limites/` | Tope de memoria y CPU para `user-0.slice` (sesiones SSH de root) | copiar `root/` | activo (ESTADO-VIVO, 28-oct) |
| `optimizacion/` | journald, coredump, THP, zram, earlyoom, A/B de energía de kernels | `./deploy.sh check\|apply\|revert\|status` | activo (zram/earlyoom en ESTADO-VIVO) |
| `pulido-sistema/` | Pulido de la UI del 27-oct (dock, localsearch, letra, iconos) | pasos del README, con copias en la tablet | instalado |
| `rendimiento/` | Modo juego en caliente (`uke-juego`) y sonda de rendimiento | ficheros sueltos (sin `deploy.sh`, a propósito) | instalado (ESTADO-VIVO, 10-nov) |
| `syu-qt612/` | Preparación del `-Syu` a Qt 6.12 (fase 0) | `fase0.sh` | histórico: Qt 6.12 ya está (ESTADO-VIVO) |
| `llavero/` | gnome-keyring como servicio de usuario (lo usan Nextcloud y otras apps) | `./deploy.sh` | ver README |
