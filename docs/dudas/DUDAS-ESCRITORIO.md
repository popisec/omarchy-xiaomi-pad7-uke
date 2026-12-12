# Dudas para el dueño — escritorio táctil (sesión escritorio-tactil, 22-oct-2026)

Cada duda lleva lo que se hizo mientras tanto (por defecto reversible). Contesta en el chat de la sesión o aquí mismo.

**Respuestas del dueño (23-oct, en el chat):** 1 clic apagado y el botón sin emoji («Clic sí/no») · 2 autocorrección igual de
prudente · 3 swipe ligero basta · 4 acoplado está bien · 5 una app por escritorio, así · 9 **1 dedo desde el borde = Atrás**
(ambos bordes, como Android; cambiar de app con 3 dedos) · 10 doble espacio se queda · 6 **borrar hyprmoncfg y omafind** (hecho)
· 7 omaplug sin cambios · 8 abierta como propuesta de sesión aparte · 11 (24-oct) **reservar zona como opción en la cabecera, apagada por defecto** (hecho: botón «Tapar app / Subir app»).

1. **Clic sonoro del teclado: ¿encendido por defecto?** La tablet **no tiene motor de vibración** (estudio de cámaras:
   `ro.odm.mm.vibrator.motor_not_support=true`, ningún dispositivo de entrada con force-feedback; comprobado en
   `/sys/class/input/*/device/capabilities/ff` = 0). Hay clic sonoro opcional (botón 🔇/🔊 en la cabecera del teclado).
   **Por defecto: apagado**, porque cada pulsación despierta la cadena de audio (PipeWire + amplificadores) y carga QtMultimedia
   en el proceso del shell (medido: **+22 MB** de RSS al activarlo). No lo he oído yo: pruébalo con 🔊. ¿Lo quieres encendido?
2. **Autocorrección: ¿tan conservadora?** Solo corrige (a) tildes que faltan cuando la forma con tilde es ≥ 10× más
   frecuente («tambien» → «también», «cancion» → «canción», «aqui» → «aquí», «ano» → «año») y (b) palabras inexistentes de
   ≥ 4 letras con un único candidato claro a una letra («hloa» → «hola», «graicas» → «gracias»). Retroceso justo después la
   deshace y esa palabra no se vuelve a corregir. Botón «Abc✓/✗» para apagarla. Nunca actúa en terminales, contraseñas, URL ni
   correos (lo dice el propio campo). ¿Más agresiva, igual o apagada por defecto?
3. **Escribir deslizando (swipe): HECHO en versión ligera** (22-oct, 3.ª ronda; 10/10 con trazos táctiles en la tablet). Sin
   modelo de lenguaje: elige por frecuencia de palabra, no por contexto. ¿Te basta o quieres un proyecto aparte con un modelo
   (n-gramas) para frases?
4. **Teclado siempre acoplado.** He quitado mover/redimensionar (cabecera arrastrable y asa ◢) para dar ese alto a las
   teclas (40 % de la pantalla en horizontal, 34 % en vertical). ¿Echas de menos el modo flotante?
5. **Una app por escritorio.** Cada app nueva se abre en su escritorio y ocupa toda la pantalla; dividir = pellizco de 3
   dedos hacia dentro (repite para volver a separarlas). Abrir una 2.ª ventana de la misma app (otra ventana de Firefox) también
   va a su propio escritorio. ¿Te vale o prefieres que las ventanas de la misma app compartan escritorio?
6. **Plugins quitados/desactivados** (reversibles con `deploy/escritorio-tactil/deploy.sh plugins-revert`):
   `crmne.hyprmoncfg` (ya estaba desactivado y daba errores; un solo monitor) se ha **movido** a
   `~omarchy/.local/share/uke-escritorio/plugins/`; `radimsem.omafind` **desactivado** (18 avisos QML por arranque, y su búsqueda
   necesita el modelo EmbeddingGemma, que no está instalado). ¿Borro ambos del todo?
7. **`omaplug` (gestor de plugins) busca actualizaciones solo** (`autoCheckUpdates: true`, sale a la red). Lo he dejado como
   está. ¿Lo apago para ahorrar batería y red?
8. **Fuera de mi encargo, pero lo he medido**: el demonio del táctil/lápiz `uke-touchd-pen.py` (root) gasta **~6–12 % de
   un núcleo en reposo** (190 s de CPU en 26 min). Es el mayor consumidor del escritorio en reposo. ¿Abro una sesión para
   revisarlo?
9. **1 dedo desde el borde izquierdo/derecho = app anterior/siguiente** (antes no hacía nada: el gesto nativo de Hyprland no arranca
   con este táctil). ¿Te vale o lo prefieres como «atrás» de Android? El «atrás» sigue en 2 dedos desde el borde.
10. **Doble espacio = «. »** y la puntuación tras una sugerencia quita el espacio sobrante (como Gboard). ¿Lo dejo?
11. **El teclado tapa el cursor en apps altas** (lo midió bitwarden-fix el 24-oct en gnome-text-editor: si escribes por debajo de y≈640, el texto
    queda detrás del teclado; la ventana no encoge porque el teclado no reserva zona). Me dijiste que taparla no era prioridad.
    Arreglarlo es reservar la zona del teclado mientras se ve (como `adjustResize` en Android): la app encoge y lleva el cursor a la vista,
    a cambio de redimensionar la app en cada aparición (más CPU y latencia). ¿Lo hago, o lo dejo como opción en la cabecera del teclado?
