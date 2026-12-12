# Diagnóstico 27-oct-2026 (solo lectura): timeout SPI y fallos de uke-nextcloud-sync

## 1. `spidev spi0.0: SPI transfer timed out` (21:11:28)
- **Dispositivo:** `spi0.0` = `modalias spi:NVT-ts-spi`, driver `spidev`: es el **chip táctil/lápiz NT36532**. Lo tiene abierto en exclusiva
  `uke-touchd-pen.py --pen` (PID 1541, unidad `uke-touch.service`, `NRestarts=0`, vivo desde las 17:00:43).
- **Qué pasó:** durante la espera del `spi.read` el DMA del GPI (`a00000.qcom,gpi-dma`) no completó; el kernel intentó `CH STOP` (ret -5, canales 0 y 1)
  y abortó la transferencia. El demonio lo registró (`SPI: TimeoutError(110) (1 seguidos): se reintenta`), reintentó y a los 20 s volvía a 1800 frames/30 s
  (1756 en la ventana del fallo, luego 1800 normales, cabecera mala 0–2). **No hubo reinicio del servicio ni pérdida de modo lápiz.**
- **Contexto:** pantalla en reposo (frames «reposo rápido», lápiz fuera de rango, sin toque); no coincide con suspensión ni con la sync de Nextcloud (terminó a las 21:11:08).
  La CPU estaba a carga ~3,5, pero no se ha correlacionado con ella (no medido).
- **Frecuencia:** 1 en este arranque; 0 en el anterior (-1); **12 en el arranque -2** (25-oct 12:48 → 27-oct 03:02, ~1 cada 4–5 h, a veces dos en 2 min).
  Es el mismo fallo de NOTAS 25-oct 23:20 «Causa 2» (ya mitigado: antes mataba el demonio y se relanzaba a los 5 s; el parche captura el `OSError` y reintenta a los 20 ms).
- **Veredicto:** inocuo con el parche actual; el fallo de raíz (DMA GPI de spi0 que se queda sin completar) sigue siendo un problema del kernel/SMMU o del firmware,
  **no se toca en runtime** (regla: no instrumentar SMMU ni volcar MMIO). Si se quisiera atacar: `v8d` o posterior, instrumentando solo en el arranque.
  Vigilar que `SPI: … (N seguidos)` no pase de 1–2 seguidos y que `NRestarts` siga en 0.

## 2. `uke-nextcloud-sync`: fallos 20:12–20:45
- **No fue un fallo, fueron 13 en dos días y 5 seguidos hoy** (20:12, 20:20, 20:28 y de 20:33 a 20:45, «fallo 5 seguido»); antes: 26-oct 13:41 y 17:05; 27-oct 04:20, 11:42, 13:42, 13:46.
  Desde las 20:48 todas las pasadas terminan bien (2 s).
- **Causa: red, no conflicto ni bug.** Mensaje siempre `Error connecting to server for status` (nextcloudcmd no llega a `tailnet-ejemplo.ts.net:9454`);
  no hay copias en conflicto ni aviso de ellas. En el rato fallido `systemd-resolved` degradó el DNS de MagicDNS (100.64.0.100, a las 20:36) y el tailnet pasó a ruta
  directa `198.51.100.7` (ping a SERVIDOR-01 55 ms ahora). Es una caída intermitente del camino Tailscale/servidor, no del script.
- **Aviso:** al 3.er fallo seguido (20:37) el script ya mandó la notificación «Nextcloud no sincroniza» y no mandó la de recuperación hasta la primera pasada buena (20:48).
- **Arreglo:** ninguno aplicado. Un reintento dentro del script no habría salvado una caída de ~30 min y la unidad ya reintenta cada ~3 min con aviso a los 3. Si molesta el ruido,
  subir `NC_FALLOS_AVISO` a 5 en `~/.config/uke-nextcloud-sync.env`.
