# Cámara trasera bajo demanda (26-oct-2026, ram-optim) — PREPARADO, NO INSTALADO

**Por qué.** Desde el arranque, `uke-camaras-lente.service` deja abierto el VCM (`sleep infinity`) y `uke-camaras-up.sh:42` pone el ISP en
`power/control=on`. Así el sensor ov13b10, sus raíles y `cam_cc_titan_top_gdsc` quedan encendidos aunque nadie use la cámara. El subagente
de suspensión (RAM-OPTIM §23) lo señala como sospechoso de mantener votos de CX en suspensión y de gastar despierta. El coste no está medido:
el A/B del 26-oct 18:46 se paró porque el dueño estaba usando la tablet, y además con cargador de pared la medida no sirve.

**Cambio.**
1. `uke-megapixels` (este directorio) sustituye a `/usr/local/bin/uke-megapixels`: enciende el ISP y la lente al abrir y los suelta al cerrar.
2. `50-uke-camaras.rules` → `/etc/polkit-1/rules.d/`: omarchy puede hacer start y stop solo de `uke-camaras-lente.service`.
3. Al arrancar: `systemctl disable uke-camaras-lente.service` y `touch /etc/uke/camaras-isp-auto` (el interruptor que ya existe en
   `uke-camaras-up.sh:41-42`).

**Riesgo conocido.** Según `uke-camaras-up.sh:41`, con el ISP en `auto` la frontal deja de dar buffers tras un runtime suspend hasta recargar el
driver. Por eso el lanzador lo pone en `on` **antes** de abrir Megapixels. Hay que comprobar que eso basta tras horas en `auto`.

**Prueba (con turno de pantalla y sistema, y OK del dueño):**
1. Medir desenchufada, 2+2 ventanas de 90 s: lente+ISP encendidos frente a lente parada e ISP en auto (`deploy/optimizacion/ab-lente-wifi.sh`, adaptado).
2. Instalar y reiniciar; dejar la cámara sin usar más de 30 min; abrir Megapixels: preview trasera y frontal, foto y enfoque.
3. Una suspensión sin cable de 15 min: comparar `cam_cc_titan_top_gdsc` y las líneas de `qcom_stats` con `suspensiones.csv`.
**Revertir:** reinstalar el `uke-megapixels` del 22-oct (`deploy/camaras/megapixels/`), `systemctl enable uke-camaras-lente`,
`rm /etc/uke/camaras-isp-auto` y borrar la regla de polkit.
