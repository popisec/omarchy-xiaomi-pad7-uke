# Arreglo del selector de Bitwarden en la tablet — 23-oct-2026 (sesión bitwarden-fix)

Plugin `USUARIO.bitwarden` + ayudante `omarchy-bitwarden` (repo `~/proyectos/otro-proyecto`, commit
`1884edc`). Todo medido en uke con toques uinput (`/root/utap.py`) y turno `pantalla`; capturas solo en el
scratchpad de la sesión (salen nombres de entradas del vault real: no se versionan).

## 1. El teclado en pantalla salía al abrir y escribir cerraba el selector — ARREGLADO

**Causas (medidas):**

| síntoma | causa | evidencia |
|---|---|---|
| OSK sale al abrir | el selector daba el foco al buscador al cargar la lista → text-input-v3 activo → el OSK (modo automático) aparece | `omarkyy.tablet status` → `keyboard:true imActive:true` a los 3 s de abrir |
| idem al reabrir | Qt conserva el foco del buscador de la apertura anterior mientras carga la lista | 2.ª apertura tras usar el buscador: `keyboard:true` |
| un toque en el OSK cierra el selector | el panel pedía `WlrKeyboardFocus.Exclusive`: Hyprland no entrega los toques a otra capa (el OSK, `omarchy-keyboard`, también en Overlay) y el toque caía en el `MouseArea` de fondo que cierra al tocar fuera de la tarjeta | traza `dismiss ← onClicked (Bitwarden.qml:443)`; con solo la máscara, el OSK seguía sin recibir nada (`via:""`) |

La lista `no-auto` de escritorio-tactil no sirve aquí: funciona por *app id* de la ventana activa, y el
selector es una capa layer-shell sin app id (la ventana activa sigue siendo Firefox). No se tocó el OSK.

**Arreglo (solo en el plugin):**
- Foco inicial en un captador de teclas (Item sin método de entrada): el teclado físico escribe en el
  buscador a través de él (letras, Retroceso, flechas, Intro, Ctrl+U/P/T/C, Esc) y el OSK no se activa.
  Tocar el buscador lo enfoca y entonces sí sale el OSK (decisión explícita del dueño).
- `keyboardFocus: OnDemand` (como `uke.launcher`), máscara de entrada = pantalla − rectángulo del OSK
  (`hyprctl layers -j`, namespace `omarchy-keyboard`; refresco con los eventos `openlayer/closelayer` y
  sondeo de 1,5 s solo con el selector abierto), velo y tarjeta por encima del OSK.

**Comprobado en uke (15:5x–16:1x):**
- Abrir con Firefox activo → `keyboard:false imActive:false` (1.ª y 2.ª apertura).
- Toque en el buscador → sale el OSK; toques en «a» y «s» → el buscador muestra `as`, la lista filtra,
  `via:"ime"`, **selector sigue abierto**.
- Teclado (wtype por virtual-keyboard, equivalente a un teclado físico) con el selector recién abierto:
  `z z q ⌫` llegan al buscador, Esc limpia, segundo Esc cierra; OSK oculto.
- Nota: requiere `omarchy-restart-shell` al desplegar; la recarga en caliente del shell no sustituye la
  instancia del overlay (`keepLoaded`), y la vieja siguió activa hasta reiniciar el shell.

## 2. «El autocompletado no detecta» en Firefox

**Cómo funciona.** Al abrir, el ayudante lee la ventana activa (`hyprctl activewindow`: clase, título,
dirección). Las sugerencias ★ salen de comparar los hosts de las URIs de cada entrada con el **título**;
al rellenar, el selector se cierra, el ayudante reenfoca esa ventana por dirección (y aborta si no lo
consigue) y escribe con `wtype` (virtual-keyboard) usuario, Tab y contraseña — en Chromium/Electron pega
con el portapapeles sensible. No detecta campos: escribe donde esté el cursor de la web.

**Causa de que no sugiera nada:** Firefox pone en el título solo el de la página («Nextcloud — Mozilla
Firefox»), sin dominio, y en Wayland no hay forma estándar de leer la URL.

**Arreglo:** `omarchy-bitwarden context` añade `url` para Firefox leyendo el sessionstore del perfil
(`sessionstore-backups/recovery.jsonlz4`, mozlz4 con un decodificador LZ4 propio en Python, sin
dependencias), eligiendo la ventana cuya pestaña activa tiene el título de la ventana de Hyprland. El
emparejamiento usa la URL: host exacto 150, subdominio 120, misma etiqueta (otro TLD) 80.
Limitación: Firefox escribe el sessionstore cada 15 s (`browser.sessionstore.interval`); una web
abierta hace menos puede salir con la URL anterior (entonces solo cuenta el título).

**Comprobado:** con la pestaña de Nextcloud de SERVIDOR-01, el selector propone 5 entradas ★ de
`tailnet-ejemplo.ts.net` (antes: ninguna). Tests en el PC: `make test` (nuevo `tests/ffurl.test.sh`
con un sessionstore sintético).

**Hecho tras varios intentos (ver abajo):** la prueba de rellenado extremo a extremo en un formulario de prueba con rbw **simulado**
(`/tmp/bwfake/rbw`, valores inventados) quedó a medias: la ventana de Firefox de prueba no apareció en
20 s y luego el dueño paró la tablet para el fsck en frío.

## 3. Propuesta: extensión de Bitwarden en Firefox

Para Firefox es más fiable la **extensión oficial de Bitwarden** (detecta los campos del formulario,
empareja por URL real al instante, menú de autorrelleno en línea al tocar el campo — cómodo con el dedo —
y no depende de wtype ni del foco). Coste: iniciar sesión en la extensión con la cuenta (es otro cliente,
con su propio desbloqueo) y apuntarla al servidor propio. El selector del shell seguiría para las apps
nativas.

**Decisión del dueño (23-oct): NO.** Se sigue solo con el selector del shell; no se instala la extensión.

**Intentos de la prueba de rellenado (23-oct 18:0x):** dos intentos con turno; en ambos Firefox estaba activo
pero la ventana «Login de prueba» no apareció en 45 s. Hipótesis sin verificar: `firefox --new-window` lanzado con
`setpriv` sin `DBUS_SESSION_BUS_ADDRESS` no llega al Firefox en marcha (el perfil está bloqueado). Entre medias la
tablet se apagó con el botón de encendido (18:04:37, ajeno a esta sesión) y ram-optim pidió parar para un segundo
fsck en frío.

**3.er intento (18:17, con `DBUS_SESSION_BUS_ADDRESS` en el lanzador): rellenado OK a la vista.** Ventana
«Login de prueba - localhost:8765» activa; `omarchy-bitwarden type … login <ventana>` con rbw simulado → rc=0; la
«ñ» y «!»). El envío no llegó al servidor: el aviso «Translate this page?» de Firefox tenía el foco y se quedó el
Intro. La comprobación carácter a carácter (el servidor compara sin registrar valores) quedó sin hacer: el 4.º
intento no encontró la ventana (el shell/la tablet se reiniciaron) y ram-optim paró la tablet para flashear v8b.
`context` dio `url:""` en una ventana recién abierta (el sessionstore aún no la había guardado: lo esperado; el
título traía `localhost`).

**5.º intento (18:58, kernel v8b, con turno): VERIFICADO.** Ventana «Login de prueba» activa; `context` →
`url: "http://localhost:8765/login.html"`; `omarchy-bitwarden type … login <ventana>` con rbw simulado → rc=0;
tras cerrar el aviso de traducción con Esc e Intro, el servidor registra **`user=OK pass=OK totp=vacío`**
(compara con `hmac.compare_digest`, sin registrar valores: la clave de prueba con «ñ» y «!» llega exacta).
Limpieza: ventana de prueba cerrada, servidor parado, `/var/tmp/bwfix` y capturas borradas.

## Estado en la tablet

- Instalado el paquete **`omarchy-bitwarden-0.1.0-2-aarch64`** (sha256 `fd3225ec…dcdd5`, construido en el PC con
  `CARCH=aarch64 makepkg`; `pacman -Qkk` → 0 alterados) y el plugin copiado con `omarchy-bitwarden plugin-install`
  (md5 del `Bitwarden.qml` igual al del repo, versión sin trazas). Originales de 0.1.0-1 en `/root/bwfix/bak/`.
- Ayudas de prueba en `/root/bwfix/` (`uu`, `abrir.sh`, `tocar.sh`, `rellenar.sh`).
