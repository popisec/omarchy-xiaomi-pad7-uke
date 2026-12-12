# ÍNDICE DE DOCUMENTACIÓN — omarchy-uke (13-oct-2026)

> **Dónde está cada cosa.** Este fichero es el mapa. Si buscas algo, empieza aquí.
> ⚠️ Lee primero `docs/proyecto/ESTADO-VIVO.md` (estado del aparato) y `ROADMAP-PANTALLA-20261013.md` (el camino).

## 0. Los cuatro ficheros que mandan

| Fichero | Para qué | Estado |
|---|---|---|
| **`docs/proyecto/ESTADO-VIVO.md`** | Estado del aparato ahora mismo. Fuente de verdad del hardware | ✅ vigente (actualizado 13-oct 00:4x) |
| **`docs/informes/pantalla-gpu/ROADMAP-PANTALLA-20261013.md`** | **El camino a encender la pantalla.** 7 pasos, fases 0-5, coste por tramo | ✅ vigente — **manda sobre cualquier otro plan** |
| `docs/notas/NOTAS-OMARCHY.md` | Bitácora viva. Toda medición fechada | ✅ vigente (~2.900 líneas) |
| `~/proyectos/otro-proyecto/docs/FLASH-LEDGER.md` | Ledger de flashes (proyecto hermano, solo lectura) | ✅ vigente (#553–#612) |
| **`build/gates/PRE-REGISTRO-F9-L38.md`** | ⭐ **Hoja de ejecución del flash PENDIENTE** (L38 construido, verificado, sin flashear) | ✅ listo para ejecutar |

---

## 1. Diagnóstico de la pantalla

| Fichero | Qué aporta |
|---|---|
| **`ANDROID-POWER-DPU-20261013.md`** | ⭐ **El mecanismo exacto** de por qué Android sobrevive: siembra el SRC con `set_rate` a clocks OFF (solo cachea `parked_cfg`), luego `enable` sin `set_rate` ⇒ el primer `shared_enable` restaura el rate del ABL. Mainline no siembra ⇒ escribe 0 |
| `ROADMAP-PANTALLA-20261013.md` | Las 7 cosas que hacen falta para encender un panel + fases 0-5 |
| `ANDROID-DSI-PROFUNDO-20261013.md` | Secuencia de enable verificada instrucción a instrucción. **108/108 DCS idénticos** ⇒ nada que añadir ahí |
| `ANDROID-SISTEMA-INIT-20261013.md` | Ningún firmware de display falta. El splash sobrevive por **ausencia de reset**, no por un servicio |
| `ANDROID-DSI-ENABLE-COMPARISON-20261013.md` | Comparación de enable Android vs mainline |
| `SECUENCIA-ENCENDIDO-ANDROID-O82-20261012.md` | Secuencia del panel extraída del `msm_drm.ko`: 15 pasos, 108 DCS byte a byte, off-sequence, ESD |
| `ESD-MASK-TEST-20261012.md` | Las ESD del TDDI son **síntoma**, no causa |
| `CRITICA-CLOCKS-DPU-20261012.md` | Crítica de la teoría de clocks (parcialmente superada) |
| `PANEL-INHERIT-20261012.md` | Diseño del hunk de herencia. **Enfoque SUPERSEDIDO** (ver ROADMAP §"Lo que NO es el camino") |

---

## 2. Reverse engineering del vendor (13-oct)

| Fichero | Qué aporta |
|---|---|
| **`GAPLIST-VENDOR-MAINLINE-20261013.md`** | ⭐ **10 gaps vendor→mainline**, por relación valor/riesgo. Complementa la FASE 1 del ROADMAP |
| `PLAN-RE-VENDOR-20261012.md` | Plan del RE (F0-F4). F0-F3 **ejecutados** |
| `ANDROID-GPU-ARRANQUE-20261010.md` | GPU en el arranque |
| `GPU-ANDROID-INV-20261006.md` | Inventario de GPU en Android |

### Material del RE

| Qué | Dónde |
|---|---|
| **Tablas/valores en C compilable** | `android/vendor-re/vendor-o82-dsi4nm.h` |
| C decompilado (3.327 funciones, 19 MB) | `android/vendor-re/decomp/` — git-ignored, derivado |
| Script de exportación | `build/tools/ghidra/ExportAllDecompiled.java` |
| Proyecto Ghidra | `~/trabajo/uke-msm_drm` |

### Herramientas (instaladas 13-oct)

| Herramienta | Estado | Nota |
|---|---|---|
| **Ghidra 12.1.4** | ✅ `~/tools/ghidra_12.1.4_PUBLIC` | **ya estaba instalado**, fuera del PATH. `JAVA_HOME=/usr/lib/jvm/java-27-openjdk` |
| **REA** (`rea-agents`) | ✅ en `~/.config/opencode/opencode.jsonc` | requiere `GHIDRA_INSTALL_DIR` + `JAVA_HOME` en el bloque `mcp.rea` |
| `llvm-objdump` | ✅ | `objdump` **no** soporta aarch64 en esta máquina |
| `e2fsprogs`, `fastboot`, `adb` | ✅ | |

**Reproducir el RE**:
```bash
export JAVA_HOME=/usr/lib/jvm/java-27-openjdk
~/tools/ghidra_12.1.4_PUBLIC/support/analyzeHeadless ~/trabajo uke-msm_drm \
  -import /home/USUARIO/proyectos/otro-proyecto/stock/modules/msm_drm.ko \
  -processor AARCH64:LE:64:v8A -noanalysis -overwrite \
  -scriptPath build/tools/ghidra -postScript ExportAllDecompiled.java <outdir>
```

---

## 3. Informes y auditorías

| Fichero | Qué aporta |
|---|---|
| `V1-critica-plan-v3.md`, `V2-critica-k23b.md`, `V3-huellas-docales.md`, `V4-panel-dpu.md` | Críticas del plan v3 y del panel |
| `T1-dpu-iommu-estados.md`, `T2-estrategia-pantalla.md` | Estados IOMMU del DPU / estrategia de display. ⚠️ T2 **superado por T1** |
| `U1-firmware-gpu.md`, `U2-postfw-muerte.md` | Carga de firmware GPU / muerte post-fw |
| `REV-*.md` (5 ficheros) | Auditorías de 5-oct: applied, energía, GPU/display, KCONFIG, pendientes |
| `RE-*.md`, `R9-busqueda-errores.md` | Reports de error de las rondas del 10-oct |
| `SESION-20261012-RESUMEN.md` | Crónica de la sesión 12-oct |
| **`RESUMEN-SESION-20261012.md`** | ⭐ Traspaso de la sesión 12-oct (⚠️ contiene conclusiones **superadas**: ver §5) |
| `PLAN-FUERZA-BRUTA-20261012.md` | BF-1..BF-4 evaluados. **BF-3 y BF-4 vetados; BF-2 ya estaba hecha** |
| `RUNBOOK-*.md`, `PLAN-SIGUIENTE-v*.md` | Runbooks de las rondas anteriores |

---

## 4. Planes y procedimientos operativos

| Fichero | Qué aporta |
|---|---|
| `build/gates/PRE-REGISTRO-F3b-L25.md`, `-F3c-L26.md`, `-F3-L24.md` | Pre-registros con criterios de lectura previos al flash |
| `build/gates/PRE-REGISTRO-PANTALLA.md` | Pre-registro antiguo (termina en #P52; los shas viven en el ledger) |
| `build/gates/PROCEDIMIENTO-SLOT.md` | Cómo manejar los slots A/B |
| `build/gates/PLAN-PANTALLA-20261012.md` | Plan F0-F5 del 12-oct. **Superado por ROADMAP-PANTALLA-20261013** |
| `docs/planes/RUNBOOK-MAÑANA.md`, `docs/planes/RUNBOOK-SIGUIENTE.md`, `docs/planes/PLAN-PANTALLA.md` | Runbooks antiguos |

---

## 5. ⚠️ Documentos SUPERADOS (no los tomes como estado)

| Documento | Por qué caducó |
|---|---|
| `RESUMEN-SESION-20261012.md` | Su conclusión **"`:d` exonerado" es FALSA**. Medido después: `:d` se aplica a 3,960546 s, **40 ms ANTES** de la muerte, y decide vida/muerte **7/7** |
| `GAPLIST-VENDOR-MAINLINE-20261013.md` — **G1** | **REFUTADO como causa.** El skip de VBIF es una divergencia real, pero el rewrite ocurre a ~207,91 s y la muerte llega después; la firma es de **capa de enlace DSI** (FIFO/PLL), no de VBIF. Queda como *hardening* |
| `ROADMAP-PANTALLA-20261013.md` — **FASE 1a/1c** | **CANCELADAS.** La premisa (mainline no siembra) es falsa: `dpu_kms.c:1304` siembra vía OPP a 514 MHz, y `kms_init` corre **antes** que `hw_init` (`msm_kms.c:294` vs `:307`) |
| `docs/proyecto/ESTADO-VIVO.md` §"En una frase" y §"Estado del aparato" (capas del 12-oct) | Descriten L19/L25. El par vigente es **L33** |
| `PANEL-INHERIT-20261012.md`, `PLAN-FUERZA-BRUTA` BF-1 | Enfoques vetados por el ROADMAP |

---

## 5b. ESTADO CONSOLIDADO (13-oct 00:4x) — antes de mirar nada más

| Artefacto | Flashado? | Resultado |
|---|---|---|
| L31/L32 | sí | mueren 3,966 / 4,092 s (`msm.fbdev=0` = knob equivocado) |
| **L33** | sí | **vive, SSH 20 s.** El commit automático era `drm_fb_helper_single_fb_probe → drm_client_modeset_commit` |
| L34 | sí | muerte 10,7 s autoinfligida (sddm auto-arrancaba) |
| L35 | sí | muerte 149 s en `K48-w4-done` |
| L36 | sí | muerte 98 s |
| L37 | sí | muerte 29,4 s. `L37-pps` x0 => PPS nunca enviadas |
| **L38** | **NO** | ⭐ **pendiente**: construido, sha `338d921cb620…`, verificado 2x, hoja en `PRE-REGISTRO-F9-L38.md` |

**Punto de muerte actual**: `K48-w4-done` (dentro de `o82_reset`, antes del primer DCS).
**Refutado**: FIFO 8->12 (son 10/10/10 + `pr_err_ratelimited`), "muerte en el reset" (hueco de 100 ms
sin lineas no es prueba), "ningun DCS llega", L37-`NON_CONTINUOUS` (sheng lo usa y vive).
Ojo: el punto es **blando**: L33 llego mas lejos que L34+.

**Del RE, estado auditado 13-oct tarde** (ver `AUDITORIA-METODO-20261013.md`):
**G4** lane map → **REFUTADO con control** (`archivo/evidencia/G4/`) ·
**G7** SSC → **REFUTADO con control** (`archivo/evidencia/G7/`) ·
**G5/G6** → inertes en paquete L39, sin señal para re-probar ·
**G1** skip VBIF → **refutado como causa** (la muerte-4 s era fbdev; firma actual de enlace) ·
**G8** orden CTRL_ENABLE + pulso → **abierto** (no refutado; el reset GPIO completo no lo excluye) ·
siguiente observación: **I2C bus a bus** (`archivo/evidencia/WEDGE/`, peldaño s286).
La lista anterior a este aviso (G4→G8→G5→G6→NON_CONTINUOUS→vci-supply) queda sustituida por esta.

## 6. Planes A-G (referencia congelada, 27-sep)

`docs/base/A-port-omarchy-aarch64.md` · `docs/base/B-arranque-arch-uke.md` · `docs/base/C-hyprland-quickshell-aarch64.md` ·
`docs/base/D-capa-tablet-fallback.md` · `docs/base/E-paquetes-aarch64-soc.md` · `docs/base/F-plan-por-fases.md` ·
`docs/base/G-auditoria-documental.md` — **cerrados y congelados**. Son material de referencia, no estado.

---

## 7. Reglas del proyecto

| Fichero | Qué aporta |
|---|---|
| **`docs/proyecto/AGENTS.md`** | Instrucciones para cualquier sesión. Empieza aquí si eres un agente nuevo |
| **`docs/proyecto/REGLAS.md`** | Las reglas de trabajo (un cambio por ciclo, techo de 3, etc.) |
| `README.md` | Qué es el proyecto y su objetivo |
| `docs/proyecto/OBJETIVOS.md` | Objetivos |

---

## 8. Conectar con la tablet

```bash
cd ~/proyectos/otro-proyecto/omarchy-uke/build/rootfs
ssh -i uke-arch-root -o BatchMode=yes root@192.168.42.129
```
RNDIS sobre USB. La IP de mDNS que citaba `docs/proyecto/AGENTS.md` caducó (la red pasó a `192.168.0.x`;
el PC está en `192.0.2.23/24`).

**Clave SSH**: `build/rootfs/uke-arch-root` (**no** está en `~/.ssh`).
**Pares buenos**: `SHA-BUENOS.txt` en `build/gates/`.
**Recovery**: `fastboot flash boot_a <L19> && fastboot set_active a && fastboot reboot` (probado).