# Medir el desplazamiento, la inercia y el pellizco de uke-notes en la uke (2-nov-2026)

Todo con una instancia APARTE de uke-notes (`~omarchy/.cache/uke-notes-gestos`, sync apagado): no toca los cuadernos del
dueño. Turno `pantalla` (`herramientas/turno/uke-turno pedir --recurso pantalla …`). Copiar a `/root/gestos/` en la tablet
(con `rayas8.pdf`, que sale de `python3 mkpdf.py rayas8.pdf`).

| Fichero | Dónde | Qué hace |
|---|---|---|
| `medir.sh BIN ETIQUETA PENMODE GESTO…` | tablet (root) | Lanza la instancia con `UKE_GESTURE_LOG=1` y el registro de Qt del Flickable, comprueba que la ventana activa es la suya, graba una franja con wf-recorder (`NOREC=1` para no grabar: la grabación sola ya hace perder fotogramas) y ejecuta los gestos. `PDF=…`, `EXTRA_ENV='VAR=…'`, `EXTRA_CONF=$'clave=valor\n'`. Salida en `out/ETIQUETA/` (app.log, gestos.txt, video.mkv, capturas). |
| `gestos.py` | tablet (omarchy) | Dedos sintéticos con `mt-inject.py` a 120 Hz: `flick`, `flickfast`, `flickdown`, `drag`, `pinch`, `pinchin`, `pinchmove`, `pan2`, `pinchlift` (pellizco y levantar un dedo), `dragpen`/`flickpen` (el lápiz de `pen-inject.py` se acerca), `waitN`. |
| `dueno.sh BIN ETIQUETA SEGUNDOS` | tablet (root) | La instancia aparte para que el dueño haga gestos reales mientras `graba-tactil.py` graba el táctil y el lápiz en pasivo. |
| `frames.py app.log gestos.txt` | PC | Por gesto: fotogramas, cuántos > 20 ms, inercia tras soltar, desplazamiento. |
| `suavidad.py app.log` | PC | Velocidad por fotograma frente a la media local durante la inercia. |
| `analiza.py video.mkv` | PC | Desplazamiento vertical por fotograma del vídeo (correlación del perfil de la franja). |

Registro siempre activo de la app (desde 0.2.1-22): `~/.local/state/uke-notes/gestos.log`, una línea por gesto (dedos,
contacto, toques/s y hueco máximo, fotogramas > 12,5 ms y > 25 ms, inercia, desplazamiento, zoom). `UKE_GESTURE_STATS=0`
lo apaga. Detalle por fotograma y por toque: `UKE_GESTURE_LOG=1` (stderr). Resultados del 2-nov: `docs/notas/NOTAS-2026-11.md`.
