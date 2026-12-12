# Auditoría táctil de la pantalla de uke — 24-oct-2026 (sesión bitwarden-fix, orden del dueño)

Recorrido con toques uinput reales (`/root/utap.py`) y turno `pantalla`, capturas a 1600×1068 (mismo espacio
que los toques). Herramienta: `/root/bwfix/p.sh` (`tap`, `tapw CLASE` que solo toca si la ventana activa es esa
clase, `capa NS` que corta si falta la capa, `typel`/`keyl` solo con el lanzador abierto) y `/root/bwfix/app.sh`
(abre una app desde el lanzador, mide, captura y la cierra). Las capturas no se versionan (salen datos del dueño).

## Resultado por zona

| zona | prueba | resultado |
|---|---|---|
| Barra serpbar: engranaje | toque → Ajustes; navegar General/Theme; arrastre | abre ✓, páginas ✓; **se cierra tocando otra vez el engranaje** (toque fuera no cierra: es ventana flotante arrastrable por diseño, máscara solo del panel) |
| Lupa | toque → `uke.launcher` | ✓; buscador con OSK («fir» → Firefox), × cierra ✓ |
| Nota musical / Navidrome | paneles | ✓; buscador de Navidrome con OSK («al») ✓, Esc del OSK cierra ✓ |
| Indicadores (3 iconos) | toque | abren el cajón lateral «System» de serpbar (izquierda, por diseño) ✓ |
| Reloj | calendario + tiempo | ✓, flecha de mes ✓ |
| Puzle (OMAPLUG) / Tailscale (omascale) | paneles, deslizar lista | ✓ |
| Candado (Bitwarden) | abrir sin OSK, Esc | ✓ (ver BITWARDEN-FIX-20261023) |
| WiFi / BT / volumen | paneles, pestañas Ethernet/Wi-fi/Bluetooth, Outputs/Inputs/Streams | ✓ |
| Batería | **no se toca** (cambia el perfil de energía; Logout en la esquina) | — |
| Bandeja Nextcloud | toque → ventana del cliente | ✓ (ver §Nextcloud) |
| Notificaciones | `notify-send` + toque | se muestra y el toque la descarta ✓ |
| Apps | Komikku, Delfin, Immich, Super Productivity, Celluloid, Loupe, Papers, Fractal, Xournal++, Rnote, Foot, Apuntes, Foliate, Text Editor, Files | todas abren a 1600×1020 (RSS 46–279 MB); Text Editor saca el OSK solo y escribe |
| Gestos | 3 dedos ↓ cierra, ↑ pantalla completa, bordes = escritorios/OSK/power | probados de extremo a extremo por escritorio-tactil (no repetido) |

## Fallos encontrados y arreglados

1. **Llavero bloqueado tras reiniciar** («The login keyring did not get unlocked», gcr al tocar Nextcloud). Dos
   `gnome-keyring-daemon`: el `.service` de serie (activado por su `.socket`, sin `--start` en los args, invisible
   al `pkill` del helper) se quedaba con `org.freedesktop.secrets` y `login` locked=true; al pararlo, la
   activación D-Bus lanzaba otro `--start` en los 2 s del helper. **Arreglo** (`deploy/llavero/`,
   commit `5da61cf`): máscara del socket/servicio de serie, ficheros D-Bus de usuario
   (`org.freedesktop.secrets`, `org.gnome.keyring`) con `SystemdService=uke-gnome-keyring.service`, y el helper
   mata por nombre de proceso. **Medido**: 1 daemon (`--unlock`), `Locked=false`. **Sin verificar tras
   reiniciar** (necesita el OK del dueño).
2. **Files (Nautilus): un toque seleccionaba la carpeta, no la abría.** `click-policy` estaba en `double`;
   ahora `single` (`gsettings set org.gnome.nautilus.preferences click-policy single`; revertir con `double`).
   **Medido**: un toque abre «Notas».
3. **Lanzador `uke.launcher`: el teclado físico no escribía** (el buscador sin foco para no sacar el OSK; solo
   Esc funcionaba). El `FocusScope` reenvía letras/Retroceso, Intro lanza la primera, Esc limpia antes de cerrar
   (commit `7ea522a`, avisado a escritorio-tactil, que lo fusionó con su `59d7273`). **Medido** tras reiniciar el
   shell: «foli» + Intro abre Foliate.

## Pasados a sus dueños (no los toqué)

- **OSK tapa el texto**: en Text Editor, al escribir por debajo de y≈640 el cursor queda detrás del teclado (la
  ventana no encoge: `exclusionMode Ignore`). Propuesto reservar la zona; escritorio-tactil lo dejó como
  **duda 11 para el dueño** (coste de redimensionar en cada aparición).
- **OSK con sugerencias en campos que no las quieren** (buscador del lanzador): arreglado por escritorio-tactil
  (`59d7273`).
- **Ajustes de serpbar** sin × visible: plugins-tablet añadió una × de 48 px abajo del menú lateral (`766f560`); **probada con toque táctil** (01:17): cierra la guía.

## Nextcloud y Firefox (otra sesión trabajando)

El cliente de Nextcloud tiene la sesión cerrada («Signed out»; la colección del llavero se recreó el 24-oct
00:31) y **una sesión de opencode del PC** lo está arreglando: escribe la app-password en el llavero, mata y
relanza el cliente cada ~40 s; cada arranque abre una pestaña de login web en Firefox (hubo 10). No lo toqué.
**Error mío**: un toque de la auditoría cayó en la × de Firefox cuando la pestaña nueva le dio el foco
(00:49) y cerró Firefox (solo tenía esas pestañas de login; se restauran solas). Desde entonces todos los toques
en apps van con `tapw`, y el texto solo con la capa comprobada.

## Propuestas para el dueño (sin aplicar)

- **Idioma**: la sesión está en `LANG=C.UTF-8` (hay `es_ES.UTF-8` generado): casi todas las apps salen en inglés
  y «Apuntes» (Xournal++ con su lanzador) en español. Pasar la sesión a español es decisión tuya y puede cambiar
  la salida que leen los scripts de otras sesiones.
- **Duplicados en el lanzador**: «Xournal++» y «Apuntes» son la misma app; «Nuevo apunte» y «Text Editor»
  comparten icono.
- `~/bw-unlock-gui.sh` suelto en la carpeta personal (ayuda de la sesión de Bitwarden del 22-oct; sin secretos).
- Cuentas sin iniciar: Delfin (elegir servidor), Fractal (login).
