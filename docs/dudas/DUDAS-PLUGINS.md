# Dudas de la sesión plugins-tablet (22-oct-2026, 22:45)

Informe completo: `docs/informes/apps-escritorio/BARRA-PORTATIL-TABLET-20261022.md` (§8 es la ronda final). Ya respondidas en el chat:
quitar powerbar, uke.apps, hyprmoncfg, el tiempo, el Navidrome viejo, uke.network, uke.bateria y omafind; quitar de la barra
el teclado, el lanzador y el reloj mundial; aceptar la clave SSH nueva; confirmar el «Sign out» de Navidrome; QR con cámara.

## Abiertas

1. **QR de Wi-Fi con la cámara: falta probarlo con un QR de verdad.** Se probó la foto («no pude leer el QR», era el techo).
   Prueba: Wi-Fi de la barra → «Add by QR» → Cámara → foto del QR del router.
2. **OmaScale (Tailscale)**: su botón ON/OFF apagaría Tailscale y cortaría el acceso remoto a la tablet. Además, los nodos de salida no
   hacen nada con `userspace-networking`. ¿Los oculto?
3. **Bitwarden**: la bóveda no está configurada en la tablet. El candado abre el alta (correo, servidor y contraseña maestra), que tienes que hacer tú.
4. **El primer toque tras reiniciar la shell a veces no abre nada** (visto con el toque simulado). ¿Te pasa con el dedo?
5. **La shell se cayó una vez** (22:21, al recargar justo tras copiar los plugins). Si vuelve a pasar, se reinicia sola y queda el informe en
   `~/.cache/quickshell/crashes/`.
6. Las píldoras miden unos 40 px de alto con la barra a 48. ¿Te resultan cómodas con el dedo?

## Dejados fuera para siempre (no existen en el Omarchy 4.0.6 de la tablet)

- `omarchy.dock`: solo aparece en escritorios flotantes de Omarchy `dev`. En la tablet cada app va a pantalla completa.
- `omarchy.remote-session`: indicador de sesiones remotas «gliff» de Omarchy `dev`.
- `gpu-screen-recorder`: da 404 en los espejos de ALARM. Sí están `wf-recorder`, `cava`, `matugen` y `ddcutil`.

## Guía de ajustes de la barra (23:28)
- El selector de fondos me funciona (guía → Theme → Select wallpaper, un toque aplica, deslizar recorre). ¿Qué te fallaba
  exactamente: no abría, no cambiaba el fondo, o volvía al de antes? Ojo: si cambias el fondo de Omarchy, pisa al de serpbar.
- ~~¿Añado un botón ✕ para cerrar la guía?~~ **Hecho 24-oct** (adapt-serpbar 1o, abajo del menú lateral; BARRA-PORTATIL-TABLET §15).
- ¿Quito el botón «Reset» de la barra? Pondría el layout del portátil.
