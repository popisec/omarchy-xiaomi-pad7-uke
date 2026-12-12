# KOI F3 — tiempo real con viento (10-dic-2026, sesión koi-f3)

Decisión D1 del plan `docs/planes/PLAN-KOI-NOCHE-20261210.md`; receta de `docs/planes/koi-noche/FUENTES-F3-F4.md` §1.

> Nota F7 (10-dic): las capturas `f3/…` se movieron del widget a `archivo/capturas/koi-20261206/f3/` (no se despliegan).

## Cambios (todo bajo `capas/3-escritorio/shell/omamobile-tablet/`)
- `paquete/bin/omamobile-weather`: pide además `wind_speed_10m, wind_direction_10m, wind_gusts_10m, precipitation` y guarda en `weather.json`
  `wind` (km/h), `windDir` (grados, de dónde viene), `gust`, `precip` (mm) y `code` (WMO), solo si son números. El bloqueo y el widget del tiempo
  siguen leyendo `temperature/unit/text`; `HomeModel.js` usa su propia petición y no se toca.
- `paquete/plugins/omamobile.home/WidgetHost.qml` `host.weather()`: la rama del fichero añade `code, wind, windDir, gust, precip` (retrocompatible).
- `paquete/systemd/omamobile-weather.{service,timer}`: oneshot + `OnCalendar=*:00/30`, `Persistent=true`, `RandomizedDelaySec=60`.
- `paquete/omamobile-tablet` (`on`/`off`) y `deploy.sh` (`mapa`, `comprobar`, `instalar`): ahora también `*.timer`; `enable --now` solo si la unidad tiene `[Install]`.
  `deploy.sh instalar` copia el timer pero **no lo activa** (por diseño): se activó a mano con `systemctl --user enable --now omamobile-weather.timer`.
- `widgets/uke.koi/clima.js` `lectura()`: si el código no dice lluvia/nieve pero `precip >= 0,1 mm` cuenta como lluvia (0,3–0,9 según mm); el código manda.
  El mapeo WMO → lluvia/tormenta/niebla/nieve/nubes y viento → crestas (>40 km/h) ya existía de F2 y solo faltaba el dato. `test-clima.js`: 9 casos nuevos.

## En la tablet (turno `pantalla`+`sistema` de koi-f3, soltados)
- `~/.config/omamobile/weather.json` = `{"latitude":42.24,"longitude":-8.72,"unit":"C","location":"fixed"}` (como 1001 con setpriv; sin GeoClue).
- Servicio lanzado a mano 04:39: `~/.local/state/omamobile/weather.json` = 8 °C, Clear, viento 7,4 km/h, 104°, ráfaga 14,4, 0 mm, código 0, `source: setting`.
  Timer activo, siguiente a las 05:00:28.
- Koi (`w7.config = {}`, sin ajustes forzados) con ese fichero: `f3/real-vigo-8c.png` (banda fría 3–9 °C, de noche).
- Mapeo de punta a punta (se escribió un `weather.json` falso con `at` = ahora y se restauró lanzando el servicio): código 95 + 60 km/h → anillos de gotas
  y crestas (`f3/tormenta-60-codigo95.gif`, `f3/tormenta-60-muestra.png`); código 73 → copos (`f3/nieve-codigo73.png`); código 45 → `f3/niebla-codigo45.png`.
- Cero peticiones de red del koi: el manifest no declara `network` (`capabilities: null`) y el código del widget no tiene XMLHttpRequest/fetch; solo lee `host.weather()`.
- `m_sessions` de Hyprland: 11 443 antes y 11 443 después (grabaciones con `grim -g`, sin wf-recorder). `find /home/omarchy -user root` = 0. Audio no tocado.

## Pendiente / no medido
- No se midió consumo (F3 no cambia shader ni uniformes). Que el bloqueo de Omarchy ignore las claves nuevas es hipótesis (lee solo temperature/unit/text).
- Con `omamobile-tablet off` los `.timer` se quitan (cambio del `off`); una instalación hecha antes de este commit solo recibe el timer con `deploy.sh instalar` + `enable`.
- La niebla real de las 8 °C nocturnas apenas se distingue de noche; no se toca (F7).
