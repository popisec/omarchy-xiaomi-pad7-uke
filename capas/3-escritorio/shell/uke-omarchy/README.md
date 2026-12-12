# uke-omarchy (31-oct-2026; 0.2.0: actualizar con un clic)

Paquete pacman (`arch=any`) con dos cosas tomadas de [derekross/omarchy-mobile](https://github.com/derekross/omarchy-mobile)
(MIT, revisado el 30-oct, commit `9332a78`) y adaptadas a la uke:

1. **`uke-omarchy-parches`** + hook `95-uke-omarchy-parches.hook`: mantiene aplicada la serie de `parches/` sobre
   Omarchy tras cada actualización de `omarchy`. Siempre parte de los ficheros originales (sha256 del mtree de pacman,
   copia guardada en `/var/lib/uke/omarchy-parches/pristine` o caché de pacman), aplica en una copia aparte con
   `patch --fuzz=0`, verifica que al revertir queda igual byte a byte y solo entonces sustituye. Si algo falla, Omarchy
   se queda como lo dejó pacman y llega un aviso. `status`, `verify`, `restore`. Registro `/var/log/uke/omarchy-parches.log`.
2. **`uke-update`**: `omarchy update` (orden, menú y botón de la barra; parche 0012) pasa por aquí. Se niega como root
   (las migraciones de Omarchy van por usuario y las de root están sin sellar), con < 30 % de batería sin cargador, si
   `pacman.conf` no incluye `uke-hold.conf` o el hold no retiene `linux-aarch64 linux-firmware*` (mesa y quickshell ya no se retienen desde el 31-oct), si otra
   sesión tiene el turno `sistema`, con < 10 GiB libres, si instalaría kernel/arranque/firmware/mesa/quickshell, y si
   subiría Qt 6 o la pila de Hyprland (`--permitir-escritorio`; quickshell retenido muere con un Qt nuevo). Luego ejecuta
   el `omarchy-update` de siempre con sustitutos (`lib/update-bin/`): sin snapshot, sin AUR, sin fwupd, huérfanos solo
   listados, reinicio sin preguntas, migraciones de riesgo retenidas (`uke-update run-migration N.sh`). `uke-update check`
   solo consulta.

## 0.2.0: actualizar con un clic

Objetivo del dueño (31-oct): «que salte en la barra un icono de actualizar, lo pulse, ponga sudo y se actualice todo».

- La uke sigue el repositorio **stable/aarch64 de Omarchy**, puesto en `/etc/pacman.conf` **antes** de los de Arch Linux ARM.
  De ahí salen Omarchy, quickshell (Omarchy lo recompila para cada Qt) y Hyprland (Omarchy lo fija a la versión de su
  config). `uke-hold.conf` solo retiene `linux-aarch64` y `linux-firmware*` (kernel y firmware propios de la uke).
- **Icono:** el widget `omarchy.system-update` de la barra (centro-derecha) ejecuta `omarchy-update-available` cada 6 h;
  el parche 0021 lo pasa a `uke-update available`, que sale con 0 si hay **cualquier** actualización.
- **Al pulsarlo:** terminal flotante con `omarchy update` → `uke-update`: lista lo que trae, pide sudo **una vez** y actualiza
  sin más preguntas. Antes copia a la caché de pacman las versiones instaladas de los paquetes críticos (`uke-repaquetar`,
  hace de bacman). Después: si cambió mesa, `uke-gpu-check` (EGL surfaceless en un proceso nuevo) y si falla vuelve sola a
  la mesa anterior; comprueba que la barra arranca y que Hyprland no da errores. `uke-update rollback` devuelve todo lo que
  cambió el último update.
- **Bloqueos que quedan:** Qt cambia de versión sin quickshell nuevo de Omarchy en el mismo update (se espera a que lo
  publique), Hyprland desde fuera de `[omarchy]`, kernel/arranque, firmware, batería < 30 % sin cargador, turno `sistema`
  cogido, < 10 GiB libres, ejecutarlo como root.
- **Parches esenciales:** si un Omarchy nuevo no admite la serie entera, el hook aplica solos 0012, 0016 y 0021
  (`parches/ESENCIALES`), así `omarchy update` sigue pasando por `uke-update`; el estado queda en `partial` y llega aviso.

## 0.2.3: la pila de Hyprland espera sola (4-nov-2026)

Arch Linux ARM publicó `aquamarine` 0.16 y `hyprgraphics` 0.6 (su Hyprland 0.57.1) antes de que Omarchy recompile su
Hyprland 0.56.2: `pacman -Sup` se negaba («installing aquamarine (0.16.0-1) breaks dependency 'libaquamarine.so=14-64'
required by hyprland») y uke-update bloqueaba las 35 actualizaciones con un «no dio un plan» que no decía por qué.

- Ahora, si pacman se niega porque un paquete nuevo rompe uno instalado (o le falta uno que espera), esos paquetes se
  dejan **para otro día** y el resto sigue. Si alguno es de la familia de Hyprland (`aquamarine`, `hypr*`,
  `xdg-desktop-portal-hyprland`) espera toda la familia: Arch ARM la recompila entera y un rebuild puede enlazar las
  librerías nuevas sin declararlo. Nunca se deja atrás nada de `NOT_DEFERRABLE` (Omarchy, uke-*, quickshell, Qt, glibc,
  systemd, pacman, mesa, kernel): ahí la negativa se queda y se enseña lo que dice pacman.
- `uke-update check` y el update listan «Para otro día» con las líneas de pacman; el update las pasa a `pacman --ignore`
  con el sustituto `lib/update-bin/omarchy-update-system-pkgs` (idéntico al de Omarchy salvo `--ignore`; sin nada que
  dejar, ejecuta el original). El manejador de conflictos de Omarchy lo vuelve a llamar por PATH, así que sigue valiendo.
- 4-nov en la tablet: 35 pendientes → 26 instalables, 9 para otro día (aquamarine hyprgraphics hyprland-guiutils hyprlock
  hyprpaper hyprpicker hyprpolkitagent hyprtoolkit xdg-desktop-portal-hyprland).

## 0.2.4: Omarchy 4.6.0 (5-dic-2026)

Desde Omarchy 4.5.0 (12-nov) la serie **no estaba aplicada**: 0012 no entraba (tras `set -e` vino `authorize_update`) y
el hook se quedó en `failed`, así que `omarchy update` corrió sin pasar por `uke-update` y el 5-dic subió a 4.6.0 con sus
migraciones (entre ellas la de sddm → greetd). En 0.2.4 la serie está rehecha contra **4.6.0-1**: 0010, 0012 y 0016 con el
mismo contenido en el sitio nuevo; 0018 queda solo en el deslizamiento a la derecha (4.6.0 ya trae botón de atrás en la
cabecera); el puente `bridge-4.0.6` se retira a `parches/retirados/` (el menú es ya un `OverlayWindow`). Depende de
`omarchy>=4.6.0`. Ojo: los sustitutos de `lib/update-bin/` siguen copiados de 4.0.6 (ver NOTAS 5-dic).

## 0.2.5: selector de imágenes táctil (6-dic-2026)

Parche 0030 sobre `shell/plugins/image-picker/ImagePicker.qml` (fondos con `omarchy.background` → «elegir fondo», y temas).
En 4.6.0 el carrusel solo se desplazaba con el ratón por encima (`HoverHandler`), saltaba de golpe al cambiar de imagen y
no enseñaba el fondo actual si era de otra carpeta (pruebas F5/F8/F9 de `docs/planes/PRUEBAS-20261205.md`).

- **Arrastre:** `DragHandler` (táctil/lápiz/touchpad; el ratón sigue con su hover) en la banda del carrusel. Mueve una
  imagen por **dos** pasos de tira (156 px lógicos, ~2,2 cm; 0.2.8: con uno el dueño la encontró «altísima»), con un tercio
  de resistencia pasados los extremos; al soltar conserva la velocidad ~0,15 s (máx. 4 imágenes, nada por debajo de
  1 imagen/s) y encaja en la más cercana. Tabla de gestos medida en NOTAS 6-dic. Hasta pasar
  el umbral de arrastre no roba el toque: tocar una tira la selecciona y tocar la seleccionada aplica, como antes.
  Pasado un extremo la tira entera se desliza un tercio de lo que va el dedo, sin encoger, y vuelve al soltar (0.2.7).
- **Animación:** el carrusel se dibuja desde `visualPos` (posición continua) que sigue a la selección con un
  `NumberAnimation` OutCubic de 220–520 ms según la distancia, con `Style.duration` (0 con las animaciones de Hyprland
  apagadas). Entre dos imágenes la que sale encoge y la que entra crece con el solape de tiras constante; al abrir o al
  cambiar la lista (filtro, recarga) va sin animación. La ventana de delegados cubre selección y posición dibujada.
  Ojo (0.2.7): dentro de `onSelectedIndexChanged` la propiedad `selectedPos` todavía valía la anterior, así que el toque y
  las flechas saltaban sin animar; las funciones leen `positionOfSelection()` en el momento.
- **Fondo actual:** si `readlink -f ~/.local/state/omarchy/current/background` no está en las carpetas del tema
  (`current/theme/backgrounds` y `~/.config/omarchy/backgrounds/<tema>`), se añade **el primero** y sale seleccionado.
  Deja de salir en cuanto se aplica otro fondo del tema (no es una carpeta más que listar).
- **Elegido parche y no clon** (`omarchy-plugin-clone`): el clon copiaría el selector entero (1100 líneas + modelo) y
  desactivaría el original, así que cada arreglo de Omarchy en fondos/temas se perdería en silencio; el parche se
  reaplica tras cada update con `--fuzz=0` y, si deja de entrar, el hook avisa y deja el de Omarchy (no es esencial).

## 0.2.6: update de 4.6.0 revisado (6-dic-2026)

Lectura de `omarchy-update` 4.6.0 frente a los sustitutos (que no son copias de 4.0.6: están adaptados y siguen
interceptando, porque ningún ayudante que los llama reescribe PATH; `omarchy-update-stay-awake` sí, pero no llama a
ninguno). Lo nuevo de 4.6.0, en la uke:

- `omarchy-update-boot`: **no-op** (`omarchy-lifecycle-dispatch --resolve update-verify` vacío: la uke no registra
  paquete de arranque). `omarchy-update-qualcomm-device-trees` solo lo llaman limine y `omarchy-boot-sync`: no corre.
- `omarchy-update-pkg-prune`: `paccache -rk2` **antes** de `system-pkgs`; la copia de `uke-repaquetar` es la versión
  instalada (la más nueva de la caché), así que la vuelta atrás sigue teniendo su paquete.
- `omarchy-update-keyring`: `pacman -Sy --needed archlinux-keyring omarchy-keyring archlinuxarm-keyring` (los tres
  instalados; no están retenidos). `omarchy-update-mise`: `mise up` (mise-bin instalado; si falla, solo avisa).
- `omarchy-update-restart --reboot-only` va por **ruta absoluta** (`$OMARCHY_PATH/bin`, el original): como pacman no es
  dueño de los módulos del kernel de la uke, dirá siempre «kernel actualizado, reinicia luego» (con `-y` no reinicia).
  `uke-update` termina ahora diciendo que ese aviso no aplica cuando su propia comprobación no pide reiniciar.
- Cambiado: el sustituto `omarchy-update-system-pkgs` (con paquetes «para otro día») llama a `omarchy-update-pacman`
  como el de 4.6.0 (sudo + `OMARCHY_UPDATE_PACMAN=1` + su propio scope de systemd) en vez de `sudo pacman`. Test nuevo.

## 0.3.0: actualizador automático en segundo plano (6-dic-2026)

Pedido del dueño: actualizar «como Android», desde un widget pixel-art de la barra, sin terminal ni contraseña.
Plan completo y decisiones citadas: `docs/planes/PLAN-ACTUALIZADOR-20261206.md`. El widget (visual) está en rondas de diseño.

- **`uke-update-root ORDEN`** (`/usr/lib/uke-omarchy/`, root): lo único que `/etc/sudoers.d/uke-actualizador` deja sin
  contraseña (`#1001`, ruta absoluta, una orden de `plan|descargar|instalar|flatpak|volver|turno-soltar|estado`, `env_reset`,
  `!setenv`). Carga la lógica de `/usr/bin/uke-update` (de root) y decide el plan él mismo con su copia de las bases de datos
  (`/var/lib/uke/actualizador/db`): kernel, arranque, firmware, Qt sin quickshell e Hyprland de fuera se niegan igual que en
  la terminal. `instalar` coge el turno `sistema`, guarda `antes.json`, copia los críticos, pone al día las llaves, recomprueba
  el plan contra las bases reales y hace `pacman -Su` en un scope de systemd. Nunca toca `pacman.conf` ni `uke-hold.conf`.
  Eventos `@@UKE {json}` en la salida; registro `/var/log/uke/actualizador/AAAAMMDD.log`.
- **`uke-actualizador`** (usuario): `check` (timer de usuario cada 6 h de reloj, OnCalendar: recupera la comprobación al despertar o arrancar; descarga previa solo con cargador y red no medida),
  `run` (servicio `uke-actualizador.service`: descargar → preparar → instalar → migraciones con el sustituto → flatpak → mise →
  verificar), `estado`, `cancelar`, `reparar`, `simular GUION`. Estado para la barra: `$XDG_RUNTIME_DIR/uke-actualizador/estado.json`.
  Reinicio: deja `~/.local/state/omarchy/reboot-required` y `reinicio` en el estado; nunca reinicia.
- **Reparación por IA**: si `run` falla (no si está bloqueado), Claude Code de la tablet (`claude -p`, modelo en
  `~/.config/uke/actualizador.toml`, por defecto `claude-sonnet-5-5`) con `actualizador-ia.settings.json` (`dontAsk`, solo
  lectura, `journalctl`, `pacman -Q`, `uke-update-root volver|plan|estado`, escribir en `informes/`), `--safe-mode`, 20 min,
  40 turnos, 3 USD, 2 al día. Veredicto `reintentar` → un reintento; si no, error con resumen e informe.
- **Pruebas**: `test/actualizador` (en `test/all`). En la tablet, `/etc/uke/actualizador-simular` (de root) con `ensayo` y
  `falla=<orden>` simula sin instalar nada.

## Serie de parches (contra Omarchy 4.6.0-1 desde 0.2.4; antes 4.0.6-1)

| Parche | Qué hace | Origen |
|---|---|---|
| 0010 | polkit en la capa Top con foco OnDemand: el teclado en pantalla queda encima y recibe los toques | omarchy-mobile 0010, tal cual |
| 0012 | `omarchy-update` → `uke-update` | omarchy-mobile 0012, adaptado |
| 0016 | `omarchy-channel-set`, `omarchy-refresh-pacman`, `omarchy-reinstall-pkgs`, `omarchy-upgrade-to-quattro` se niegan (`UKE_PERMITIR_OMARCHY=1` para forzar) | omarchy-mobile 0016, ampliado a las 4 órdenes prohibidas de AGENTS |
| 0018 | menú: deslizar a la derecha = atrás (la flecha de la cabecera ya es de Omarchy) | omarchy-mobile 0018, solo el deslizamiento |
| 0020 | avisos: «Click to» → «Tap to», sin pistas de «Super + …» | omarchy-mobile 0020, sin Voxtype |
| 0021 | `omarchy-update-available` → `uke-update available`: el icono sale con cualquier actualización | propio |
| 0030 | selector de imágenes (fondos/temas): arrastrar con el dedo mueve el carrusel (inercia + encaje), el cambio de selección se anima, el fondo actual de otra carpeta entra y sale marcado | propio (0.2.5) |
| ~~bridge-4.0.6~~ | retirado en 0.2.4: el menú de 4.6.0 es un `OverlayWindow` | `parches/retirados/` |

No se tomaron (31-oct): los del bloqueo con PIN (0003, 0007, 0009, 0011, 0013, 0014, 0022, 0023; decisión del dueño),
los de notificaciones 0015/0017/0019 (en la uke `omarchy.notifications` está desactivado: las da serpbar), 0006
(squeekboard; la uke usa el OSK de omarkyy.tablet), 0005 (fondo desactivado), 0008 (brillo propio) y 0001.

## Uso

```bash
capas/3-escritorio/shell/uke-omarchy/deploy.sh build     # en el PC: makepkg -d + test/all
capas/3-escritorio/shell/uke-omarchy/deploy.sh apply     # turno sistema, scp + sha256, pacman -U
capas/3-escritorio/shell/uke-omarchy/deploy.sh status    # verify + uke-update check (como omarchy)
capas/3-escritorio/shell/uke-omarchy/deploy.sh revert    # pacman -R (pre_remove repone los originales)
UKE_OMARCHY_FIXTURE=<raíz con el Omarchy de la uke> capas/3-escritorio/shell/uke-omarchy/test/all
```

Para añadir un parche: escríbelo contra el árbol de Omarchy (`i/bin/…`, `w/shell/…`, `-p1`), ponlo en `parches/`,
sube `version`, `build` y `apply`. Los QML parcheados (menú, polkit) entran al **reiniciar la shell**.
