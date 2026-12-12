# Instalar Claude Code, OpenCode y Steam en uke — 23-oct-2026

Sesión `instalar-cc-oc-steam` (lanzada desde la principal por orden del dueño). Kernel en la tablet
`7.2.9-senemos.1.4054.3-ouke5`, Omarchy 4.0.6, aarch64, páginas de 4 KB. Todo medido el 23-oct-2026 entre 00:05 y
las horas que se indican. Turnos: `sistema` para pacman/makepkg, `pantalla` para las pruebas.

Nada de esto toca mesa, linux-aarch64, linux-firmware ni quickshell (`uke-hold.conf` intacto; `pacman -Q mesa` =
`1:26.2.4-1` antes y después). Sin reinicios, sin flasheos.

## Resumen

| | Versión | Vía | Ubicación | Estado |
|---|---|---|---|---|
| **Claude Desktop** (app con la pestaña Code) | 3.6556.1 | `.deb` arm64 oficial de Anthropic reempaquetado como paquete pacman (§Claude Desktop) | `/usr/lib/claude-desktop` | ver §Claude Desktop |
| Claude Code (CLI) | 2.1.308 | instalador oficial `claude.ai/install.sh` (nativo `linux-arm64`) | `~omarchy/.local/bin/claude` | `claude --version` OK; login: el dueño |
| OpenCode | 2.1.2 | `pacman -S opencode` (ALARM `extra`) | `/usr/bin/opencode` | `opencode --version` OK; login: el dueño |
| Steam | cliente arm64 `r1790377368+bffc849f` | paquete `deckard-steam-rel` de Valve (Steam Frame), extraído en el home | `~omarchy/.local/share/Steam` | ver §Steam |

## Claude Desktop (corrección del dueño, 23-oct 02:3x)

El dueño pedía **la app de escritorio** (Chat, Cowork y Claude Code; la del PC es `claude-desktop 2.42304.2-1`
x86_64, reempaquetada por Garuda), no el CLI. El CLI se deja instalado.

- Anthropic publica la app para Linux **también en arm64**: repo apt `https://downloads.claude.ai/claude-desktop/apt/stable`
  (docs `code.claude.com/docs/en/desktop-linux`, leídas el 23-oct). Cadena verificada en el PC: `InRelease` con firma
  correcta de «Anthropic Claude Code Release Signing» (huella `31DD DE24 DDFA B679 F42D 7BD2 BAA9 29FF 1A7E CACE`) →
  sha256 de `main/binary-arm64/Packages` (`02d1e83d…8b39`) = el de `InRelease` → `.deb` 3.6556.1 (versión más alta)
  sha256 `488aff13…dcda` = el de `Packages`; el `.deb` bajado en la tablet da el mismo sha256.
- PKGBUILD propio (`deploy/cc-oc-steam/claude-desktop-arm64/PKGBUILD`): extrae `data.tar`, mantiene
  `chrome-sandbox` 4755 y registra los tipos MIME. Del `postinst` de Debian no se rehacen AppArmor, la fuente apt ni el
  buscador de GNOME (no aplican a Arch). Dependencias: todas ya instaladas salvo `libayatana-appindicator` (opcional).
- **Incidente**: el primer `makepkg` se hizo en la tablet y la tablet dejó de responder a las 02:23 mientras comprimía
  con xz (613 MB sin comprimir). **No fue falta de memoria**: según la sesión principal, hypridle la suspendió 5 min
  después del último SSH (`uptime` 02:40 = 3:06, sin reinicio). Aun así, la regla es **empaquetar lo pesado en el PC**. Rehecho en el PC con `CARCH=aarch64` y `zstd -T0 -6` (es reempaquetar, no
  compilar): `claude-desktop-3.6556.1-1-aarch64.pkg.tar.zst`, 211 MB, sha256 `aace0a08…4dcb`, `usr/lib` idéntico al
  `.deb` (`diff -rq`). En la tablet solo `pacman -U` (con `--print` antes): `MemAvailable` 3,7 → 3,6 GiB.
- Lanzador: `~/.local/share/applications/com.anthropic.Claude.desktop` (mismo id que el del sistema, lo tapa) con
  `--ozone-platform=wayland --password-store=gnome-libsecret`, los flags que el PC pone en `claude-desktop-flags.conf`
  (el binario oficial no lee ese fichero; sin el segundo, en Hyprland Chromium guarda la clave en texto plano).

- **Prueba en pantalla (23-oct 02:52, turno)**: `gtk-launch com.anthropic.Claude` → ventana `com.anthropic.Claude`
  nativa Wayland (`xwayland: false`), 9 procesos, RSS 796 MiB, ventana principal creada a los 6,4 s. **Pero queda en
  blanco y Hyprland la marca «Application Not Responding»**: `main.log` → `[hybrid] boot: the cookie jar did not answer
  in time`. Causa: `~omarchy/.local/share/keyrings/` está **vacío** (no hay llavero; la colección `login` no existe por
  D-Bus) y gnome-keyring abre `gcr-prompter` «Choose password for new keyring "Default Keyring"». El `gcr-prompter` que
  salió con Steam a las 00:40 era probablemente esto mismo. **Bloqueado en el dueño**: elegir la contraseña del llavero
  (o vacía, sin cifrar) — no se teclean credenciales. Tras crearlo, «Wait» en el diálogo de Hyprland y la app sigue.

## Claude Code (CLI)

- El instalador (260 líneas, leído antes de ejecutarlo) descarga de `downloads.claude.ai/claude-code-releases`, detecta
  `aarch64 → arm64` y comprueba el sha256. Se ejecutó como `omarchy` (no root), con `setpriv`.
- `file -L ~/.local/bin/claude` → `ELF 64-bit LSB executable, ARM aarch64`; `claude --version` → `2.1.308 (Claude Code)`.
- `~/.local/bin` ya está en el PATH del login de omarchy (`bash -lic 'echo $PATH'`).
- Lanzador `uke-claude-code.desktop`: `xdg-terminal-exec --app-id=TUI.claude -e ~/.local/bin/claude` (mismo patrón que
  `Docker.desktop` de Omarchy), icono propio `~/.local/share/icons/uke-claude-code.svg`.

## OpenCode

- «opencode 2» existe: OpenCode **2.1.2** está en ALARM `extra` (`pacman -Si opencode`, 65,7 MiB de descarga, 189 MiB
  instalado). En el PC el dueño tiene la 2.0.30. No hacía falta el binario de GitHub ni AUR.
- `pacman -S --print` → solo `ripgrep-15.2.0-1` + `opencode-2.1.2-1`. Instalado; `/usr/bin/opencode` es ELF aarch64;
  `opencode --version` → `v2.1.2`.
- **Ojo**: la TUI de OpenCode 2.x arranca un `opencode serve --service` aparte. Al matar la TUI de mi prueba (00:37), el
  servidor siguió vivo con 213 MiB residentes, hasta que ram-optim lo paró a las 02:58 con el OK del dueño. Si se
  cierra OpenCode de golpe, comprobar con `pgrep -af 'opencode serve'`.
- Lanzador `uke-opencode.desktop` (`xdg-terminal-exec --app-id=TUI.opencode -e /usr/bin/opencode`).

## Steam

### Opción elegida (OK del dueño en esta sesión, 23-oct)

«Cliente arm64 + FEX». Al investigarla resultó **mejor de lo previsto**: no hace falta compilar FEX.

- Valve publica el cliente **arm64 nativo** del Steam Frame como paquete pacman aarch64 en
  `https://steamdeck-packages.steamos.cloud/archlinux-deckard-hotfixes/release/0.4.x/` (listado el 23-oct: versiones
  `deckard-steam-rel-r1789506314…` a `r1792099137…`, ~671 MiB cada una), y el runtime `steamrt3c` arm64 en
  `https://repo.steampowered.com/steamrt3c/images/latest-public-beta/` (consultado el 23-oct).
- El paquete Nix `github.com/kossLAN/steam-aarch64-nix` (push 5-oct-2026) usa ese mismo paquete y fija
  `r1790377368+bffc849f` con hash `sha256-pa/nEtT4…`. Se bajó esa versión: **sha256
  `a5afe712d4f870c385c9c164135bdcdfb4e630380a8fc942816a40609110b11a` = el del pin de Nix**.
- FEX-Emu lo baja **el propio Steam** como herramienta de compatibilidad (`steamapps/common/FEX-Emu/fex-compat-tool`,
  citado en `usr/share/deckard/RUNSTEAM.sh` del paquete). Por eso la fase 2 (compilar FEX-2610, clang, swapfile) **no se
  ejecutó**: no hacía falta.

### Qué se instaló

- `~omarchy/.cache/uke-steam-pkg/deckard-steam-rel-…aarch64.pkg.tar.zst` (703 MB, se puede borrar al final) → solo se
  extrajo `usr/lib/steam/steam.tar.zst` en `~/.local/share/Steam` (2,5 GB). **No se instaló con pacman** (el paquete trae
  units de systemd y reglas de SteamOS que no aplican).
- Dependencias del sistema que faltaban (`ldd` de `steamrtarm64/*`): `libibus` (steamwebhelper) y **gtk2**
  (`steamui.so`, `vgui2_s.so`), más `lsof` y `xorg-xwininfo` (los añade el paquete Nix). Con pacman (`--print` antes):
  `libibus lsof xorg-xwininfo` + herramientas de build `glib2-devel gobject-introspection gtk-doc autoconf automake patch`
  (y sus python-*, docbook-*, m4). Ninguna toca mesa ni el kernel.
- **gtk2 ya no está en ALARM**: se compiló el PKGBUILD de AUR (`gtk2 2.24.33-5`, commit AUR `19829b4…`, fuente
  `gitlab.gnome.org` con b2sums) con `makepkg -A` en la tablet.
  - **Incidencia**: `package()` falló con `ld: … libgtk-x11-2.0.so: ELF section name out of range`. El `.so` relinkado
    estaba sano pero **su copia con `install` no** (sha256 distintos). Es el fallo ya documentado en
    `NOTA-COPIA-CEROS-20261022.md` (copiar un fichero recién escrito deja la cola a ceros en este kernel). Remedio: en la
    copia local del PKGBUILD, `make install INSTALL="$startdir/sync-install -c"`, un envoltorio que hace `sync -f` de los
    orígenes antes de `/usr/bin/install`. Paquete verificado: 22 ELF, 0 con errores de `readelf -d`. Instalado con
    `pacman -U`. Tras eso, `ldd`: 0 librerías ausentes en `steam`, `steamwebhelper`, `steamui.so`, `vgui2_s.so`.
  - Quedan ausentes `libavcodec.so.61`/`libavutil.so.59` (ffmpeg 7) para las variantes sin versión de `libav*.so` del
    bundle; el bundle trae sus propias `libavcodec.so.62`, etc. Solo afecta a grabación/retransmisión. Sin arreglar.
- Lanzador `~/.local/bin/uke-steam` (fuente: `deploy/cc-oc-steam/uke-steam`): enlaces `~/.steam/*` como
  `RUNSTEAM.sh`, `LD_LIBRARY_PATH=steamrtarm64`, `STEAM_RUNTIME_LIBRARY_PATH` vía FEX si ya está, bucle de relanzado con
  código 42 (auto-actualización), `--bigpicture` → `-gamepadui`. Sin los flags de SteamOS (`-deckard -steamos3
  -steamdeck`).
- Lanzadores `uke-steam.desktop` (con acción «Big Picture») y `uke-steam-bigpicture.desktop` (la interfaz táctil).

### Datos de la tablet relevantes

- RAM 7,3 GiB, ~4,2 GiB disponibles con la sesión gráfica y las otras sesiones; sin swap (`CONFIG_SWAP=y`, zram es
  módulo).
- **`CONFIG_BINFMT_MISC` no está en el kernel** (`/proc/config.gz`). FEX no puede registrarse para ejecutar x86 de
  forma transparente; el `fex-compat-tool` de Steam lanza los juegos explícitamente, así que no debería hacer falta, pero
  es un riesgo abierto hasta probar un juego x86.
- 89 GB libres en `/`.

### Prueba en pantalla (23-oct 00:36–00:42, turno `pantalla`)

Lanzado cada `.desktop` con `gtk-launch <id>` como omarchy en la sesión Hyprland (entorno sacado de
`systemctl --user show-environment`), comprobado con `hyprctl -j activewindow` y `grim`. Capturas en
`capturas-cc-oc-steam-20261023/` (las del login de Steam en escritorio no se versionan: muestran de fondo la URL de la
tailnet y el usuario de Nextcloud de otra sesión).

| Lanzador | Ventana | Resultado |
|---|---|---|
| `uke-claude-code` | `TUI.claude` (foot) | arranca el asistente de primer uso de Claude Code 2.1.308 (elegir tema). `claude-code.png` |
| `uke-opencode` | `TUI.opencode` | pantalla de inicio de OpenCode con el campo «Ask anything». `opencode.png` |
| `uke-steam` | `steam`, «Sign in to Steam» | login con cuenta o QR. La 1.ª vez salió a **la mitad** (350×220 lógicos): Omarchy pone `xwayland { force_zero_scaling = true }` (`/usr/share/omarchy/default/hypr/envs.lua:43`) y uke va a escala 2. Arreglado en `uke-steam` con `STEAM_FORCE_DESKTOPUI_SCALING=2` (+ `GDK_SCALE=2`): ya sale a 700×440, usable con el dedo |
| `uke-steam-bigpicture` | `steam`, «Steam Big Picture Mode», `fullscreen: 2` | login táctil a pantalla completa (QR + cuenta). `steam-bigpicture.png` |

- Arranque del cliente: ~60 s hasta la ventana de login la 1.ª vez (se actualiza solo y se relanza, código 42); ~5 s en
  el siguiente arranque.
- RAM con Big Picture abierto: **11 procesos, PSS 1209 MiB** (RSS 1821 MiB); `MemAvailable` bajó a 1,9 GiB con Firefox
  y Nextcloud de otras sesiones abiertos. Steam se cerró al acabar (0 procesos), y volvió a 3,3 GiB.
- Avisos del log (`~/.local/share/Steam/logs/uke-steam-output.log`), ninguno impide el login: `BInit - Unable to
  initialize Vulkan!` (pide `VK_KHR_xlib_surface`; el UI va por GL/EGL), falta `steamrtarm32/{gl,vulkan}driverquery`
  (no existe en arm64), `steam-runtime-launcher-service: not found`, `XRRGetOutputInfo() is not available`.
- Mientras Steam arrancaba apareció un `gcr-prompter` (petición de desbloqueo del llavero, padre `systemd`). Por la
  hora coincide con el cliente de Nextcloud de otra sesión; no se tocó.

### Lo que NO se pudo probar

- **Un juego**: hace falta iniciar sesión en Steam, y eso es del dueño (no se teclean credenciales). FEX-Emu aún **no
  está descargado** (`steamapps/common` no existe): Steam lo baja como herramienta la primera vez que se instala o lanza
  un juego x86.
- Riesgos abiertos para el juego: (1) sin `CONFIG_BINFMT_MISC`; (2) con 7,4 GiB y Steam gastando ~1,2 GiB, solo juegos
  ligeros; (3) el cliente es una beta del Steam Frame sin soporte oficial en escritorio.

## Qué queda en la tablet

- Paquetes nuevos (pacman): `opencode ripgrep libibus lsof xorg-xwininfo gtk2(local)` + herramientas de build
  `glib2-devel glib2-docs gobject-introspection gtk-doc autoconf automake m4 patch python-{markupsafe,mako,markdown,
  autocommand,jaraco.text,jaraco.collections,platformdirs,wheel,setuptools,pygments} docbook-{xml,xsl}`. Las de build se
  pueden quitar con `pacman -Rns glib2-devel gobject-introspection gtk-doc autoconf automake` (no se quitaron: el dueño
  decide).
- `~omarchy/.local/share/Steam` 3,1 GB; `~omarchy/.cache/uke-steam-pkg/` 1,4 GB (paquete de Valve verificado + paquete
  gtk2; borrable, pero `uke-steam` usa el bootstrap de ahí si `~/.local/share/Steam` se borra).
- Ficheros en `~omarchy`: `.local/bin/{claude,uke-steam}`, `.local/share/applications/uke-{claude-code,opencode,steam,
  steam-bigpicture}.desktop`, `.local/share/icons/uke-*.svg`. Fuentes en `deploy/cc-oc-steam/`.
- `/` pasó de 12 a 17 GB usados (83 GB libres).

## Para el dueño

1. Abrir **Claude Code** y **OpenCode** desde el lanzador e iniciar sesión.
2. Abrir **Steam Big Picture** (táctil) o **Steam**, iniciar sesión (el QR con la app del móvil evita teclear), instalar
   un juego ligero y lanzarlo. Si falla, el log está en `~/.local/share/Steam/logs/`; avisa y lo miro.
