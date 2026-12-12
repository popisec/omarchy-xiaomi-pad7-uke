# termico: freno térmico provisional de la CPU (28-oct-2026)

**Por qué:** el DT de Xiaomi enlaza el enfriamiento de la CPU a `qcom,thermal-pause`, un driver de Android que mainline no tiene,
así que ninguna zona de CPU tiene cooling device y el kernel no limita la CPU a ninguna temperatura. El 28-oct a las 15:22 el núcleo
prime llegó a 100 °C compilando. La GPU sí está enlazada. Detalle: `docs/informes/bateria-energia/registro-semana-20261028/termico.md`.

**Qué hace:** `uke-termico` lee cada segundo la zona más caliente de cada grupo y escribe `cur_state` en `cpufreq-cpu7/3/0`. Eso
pone un tope de frecuencia por QoS que se combina con el del perfil; gana el más bajo. Escalones: prime 85/92/97/104 °C → estados
5/8/11/15; gold 88/96/105 → 5/10/17; little 92/100 → 6/13. Histéresis de 5 °C. Al pararse deja todo a 0.

**Es provisional:** el arreglo de verdad son `cooling-maps` a cpufreq en el DT, y eso necesita un ciclo de flash.

`./deploy.sh apply | revert | estado` (turno `sistema`).
