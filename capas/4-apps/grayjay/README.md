# Grayjay en la uke (6-dic-2026)

Reproductor de YouTube (y otras plataformas por plugins) de FUTO. **El zip oficial y el AUR `grayjay-bin` son solo x86_64**,
pero **Flathub publica `app.grayjay.Grayjay` para aarch64** (API `https://flathub.org/api/v2/summary/app.grayjay.Grayjay` →
`arches: ['aarch64','x86_64']`; su receta descarga CEF `…linuxarm64_minimal` y `libcurl-impersonate …aarch64`). No hace falta compilar.

## Instalado así (turno `sistema`)

```bash
pacman -S --needed flatpak            # 18 paquetes nuevos de [extra]; nada de mesa/kernel/retenidos
flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --system -y flathub app.grayjay.Grayjay   # en /root/instalar-grayjay.sh dentro de systemd-inhibit
```

- Versión: Grayjay **25** (aarch64), runtime `org.freedesktop.Platform` 26.08 + `GL.default` (Mesa 26.2.8 propia de Flatpak)
  + `codecs-extra`. Ocupa ~1,9 GB en total; tardó ~3,5 min (02:15→02:19).
- Copia del log de pacman previo: `/root/pacman.log.antes-flatpak-20261206-*`; log de la instalación: `/root/instalar-grayjay.log`.
- Lanzador: la sesión actual no tiene las rutas de Flatpak en `XDG_DATA_DIRS` (las pone `/etc/profile.d/flatpak.sh` al
  iniciar sesión), así que se copió el `.desktop` a `~/.local/share/applications/app.grayjay.Grayjay.desktop` (mismo id, no
  duplica) con el icono en ruta absoluta.
- Fuentes: solo **YouTube** (oficial), activada. Las demás (PeerTube, Odysee, SoundCloud…) se añaden desde Sources.

## Probado en la tablet (dedo simulado, `mt-inject.py`)

- Abre en ~4 s, nativo Wayland (`com.futo.grayjay.desktop`, `xwayland: false`). Primer arranque: aviso de Widevine → reiniciar.
- Home vacío sin cuenta (normal: YouTube no recomienda sin sesión). **Búsqueda** funciona («blender open movie»).
- **Reproduce**: «Spring» se ve (captura `archivo/capturas/pruebas-20261206/gj-11.png`) y hay flujo de audio en PipeWire
  (sale como «Chromium», el CEF). CPU durante la carga/reproducción ≈ 1,4 núcleos (justcef 67 % + Grayjay 25 % + …); falta medir
  a régimen y con la pantalla en reposo.
- Pendiente: manejo con el dedo real (la interfaz es de escritorio), pantalla completa y giro, consumo de batería con un vídeo largo.

## Quitarlo

```bash
flatpak uninstall --system -y app.grayjay.Grayjay && flatpak uninstall --system -y --unused
rm -f /home/omarchy/.local/share/applications/app.grayjay.Grayjay.desktop
pacman -Rns flatpak    # solo si no se usa para nada más
```
