# Herramientas de método (31-oct-2026)

Tomadas de [derekross/omarchy-mobile](https://github.com/derekross/omarchy-mobile) `tools/` (MIT, revisado el 30-oct) y
adaptadas a la uke.

| Herramienta | Dónde corre | Qué hace |
|---|---|---|
| `uke-power-ab` | tablet (`/usr/local/bin`, sha `55a73d1e…`) | Consumo A/B alternado en rondas, sin cable, desprendido y con `systemd-inhibit`. Pruebas `baseline`, `units`, `cmd` (`--a`/`--b`/`--restaurar`) y `s2idle` (bloqueado salvo `--acepto-s2idle`). Salida en `/var/lib/uke-bateria/power-ab/`. El contador de carga de qcom-battmgr va a saltos gruesos (10 mAh en 5 s): fases de ≥ 10 min. |
| `uke-deadman` | PC | Paso arriesgado con deshacer automático: temporizador de systemd en la tablet, paso desprendido y confirmación solo por una conexión SSH **nueva**. `paso`, `estado`, `desarmar`, `deshacer`. Registro `/var/log/uke-deadman.log`. |
| `uke-espejo` | PC | La pantalla de la tablet en TigerVNC por un túnel SSH. wayvnc (instalado el 31-oct) escucha solo en 127.0.0.1 de la tablet y se para al cerrar el visor. Por defecto solo mira; `--control` manda ratón y teclado. |

Ejemplos:

```bash
# coste del micro siempre abierto (pendiente del dueño), en la tablet y SIN cable (wpctl como omarchy, regla 3):
W='setpriv --reuid=omarchy --regid=omarchy --init-groups env XDG_RUNTIME_DIR=/run/user/$(id -u omarchy) wpctl set-mute @DEFAULT_SOURCE@'
uke-power-ab --desprender --fase 600 --rondas 3 cmd --a "$W 1" --b "$W 0" --restaurar "$W 0"
# un cambio de red con vuelta atrás si se pierde la tablet:
herramientas/metodo/uke-deadman paso --confirmar 120 --nombre wifi-ps --deshacer 'iw dev wlan0 set power_save on' -- 'iw dev wlan0 set power_save off'
herramientas/metodo/uke-espejo
```

Las órdenes de `cmd` corren como root: lo que toque la sesión del usuario (audio, Hyprland) va envuelto en `setpriv`.
