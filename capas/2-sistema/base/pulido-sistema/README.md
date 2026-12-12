# pulido-sistema (27-oct-2026)

Pulido de la UI de la tablet. Copias previas en la tablet: `~omarchy/.local/share/uke-pulido/backup-20261027/`.
Informe: `docs/informes/apps-escritorio/PULIDO-SISTEMA-20261027.md`.

| Paso | Qué | Revertir |
|---|---|---|
| 1 | Dock de serpbar quitado: `settings.json` → `dock.enabled = false` (se aplica en vivo, sin reiniciar la shell) | `dock.enabled = true` o copiar `settings.json.antes-dock` |
| 2 | Indexador `localsearch-3` enmascarado (servicio de usuario) | `systemctl --user unmask localsearch-3.service` (como omarchy) |
| 3 | Gestos: `edge_top` y `two_edge_top` apuntaban a `omarchy.power` / `omarchy.audio`, que con serpbar no existen («Target not found»). Ahora abren el panel de batería/notificaciones y el de volumen de serpbar (`capas/3-escritorio/teclado-y-gestos/touch-mode/uke-gestures.conf`) | copiar `uke-gestures.conf.antes` y `kill -HUP` al demonio |

Despliegue de la conf de gestos: copiar como omarchy a `~/.config/uke-gestures.conf` y `kill -HUP $(pgrep -f uke-gestures.py)`.
| 4 | Letra: serpbar `theme.fontFamily = "Inter"`; `~/.config/fontconfig/fonts.conf` = `fonts.conf` de aquí; GTK `font-name` Inter 11 | `settings.json.antes-fuente`; borrar `fonts.conf`; `gsettings set org.gnome.desktop.interface font-name 'Adwaita Sans 11'` |
| 5 | Iconos: `pacman -S papirus-icon-theme`; `icon-theme` Papirus-Dark; lanzador prefiere Papirus 64×64 (`escritorio-tactil/uke.launcher/Service.qml`) | `icon-theme.antes` (Yaru-purple, no instalado); `Service.qml.antes` |
| 6 | Esquinas de 12 px al dividir (`escritorio-tactil/tablet.lua`) | `tablet.lua.antes` |
| 7 | Bitwarden fuera de la barra (`bar.layout.right`, quitado `omarchy:USUARIO.bitwarden`; quedan omaplug + omascale juntos) | `settings.json.antes-bitwarden` |
| 8 | (6-dic) Omarchy 4.6.0 trae `/etc/fonts/conf.d/50-omarchy.conf`, que convierte `sans-serif`→Liberation Sans y `serif`→Liberation Serif **antes** de leer el `fonts.conf` del usuario (fila 4 dejó de valer). `49-uke-inter.conf` de aquí, en `/etc/fonts/conf.d/` (root 644): antepone Inter y Noto Serif. Comprobado: `fc-match sans-serif` = Inter, `serif` = Noto Serif, Arial/Times siguen en Liberation | `rm /etc/fonts/conf.d/49-uke-inter.conf` |
| 8 | Tema Omarchy catppuccin → **tokyo-night** sin tocar el fondo: `OMARCHY_THEME_SKIP_BACKGROUND=1 omarchy-theme-set tokyo-night` (como omarchy, con DBUS). Antes, `themes/tokyo-night/icons.theme` de aquí → `~/.config/omarchy/themes/tokyo-night/` para que `omarchy-theme-set-gnome` no ponga Yaru-magenta (no instalado) | `omarchy theme set catppuccin` con la misma variable, o `state-current-antes-tokyo.tgz` (copia de `~/.local/state/omarchy/current`) |
| 9 | Acentos de grupo de serpbar a Tokyo Night (`bar.groupColors`: timedate #bb9af7, kb #ff9e64, wifi #7aa2f7, tray #7dcfff, omaplug #9ece6a) | `settings.json.antes-acentos` |
| 10 | **3 dedos siguen al dedo**: `uke-gestures.py` crea un touchpad virtual y le reenvía los 3 dedos en horizontal (`three_follow = 1`); Hyprland desliza con su gesto nativo. `tablet.lua`: `workspace_swipe_distance = 3000` y el touchpad virtual en perfil plano | `three_follow = 0` + `kill -HUP`; el `.py` previo está en `/root/uke-gestures.py.antes-3dedos`; `tablet.lua.antes-3dedos`, `uke-gestures.conf.antes-3dedos` |
| 11 | Gesto de bajar 1 dedo desde arriba quitado (`edge_top =` vacío; el dueño no lo quiere) | volver a poner `omarchy-shell serp.main handleCommand toggle system ""` + `kill -HUP` |
| 12 | **Animaciones del cajón** (`uke.launcher`: sube 48 px + fundido 220 ms, sale 150 ms; `Service.qml` mantiene la ventana hasta acabar la salida) y `tablet.lua` `no_anim` para la capa `uke-launcher`. **Ajustes**: `serpbar-animaciones.py` (entrada 650→280 ms, salida 200→150, botón con IPC directo). Desde el 27-oct tarde vive en `capas/3-escritorio/shell/serpbar-tablet/` y lo aplica `deploy.sh apply` (no hay que ejecutarlo aparte); los pasos 1, 4, 7 y 9 (dock, letra, Bitwarden, acentos) también están ya en `capas/3-escritorio/shell/serpbar-tablet/` (`ajustes-tablet.json`, `TABLET_IDS`) | `Launcher.qml.antes-anim`, `Service.qml.antes-anim`, `tablet.lua.antes-anim`, `LeftFace.qml.antes-anim`, `GuidePopup.qml.antes-anim` |
| 13 | Iconos del cajón (decisión del dueño: mezcla actual + 3 cambios): `iconos/uke-steam.svg` y `iconos/uke-claude-code.svg` = Tela circle (paquete `tela-circle-icon-theme-blue` 2026_07_07-1 de Arch, firma verificada) → `~/.local/share/icons/`; `iconos/immich-nativo.svg` = logo oficial (`immich-app/immich` `design/immich-logo.svg`) → `~/.local/share/icons/hicolor/scalable/apps/` (gana al del paquete `immich-nativo`). El lanzador se recarga solo al tocar un fichero del plugin | `uke-steam.svg.antes`, `uke-claude-code.svg.antes`; borrar el `immich-nativo.svg` de `~/.local/share/icons/hicolor` |

gsettings como omarchy necesita `DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus` (sin él, `gsettings set` no falla pero no guarda).
