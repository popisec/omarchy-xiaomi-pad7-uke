# Suspensión en la uke (kernel senemos v3) — 18-oct-2026

Validada por etapas (orden del dueño), con `uke-pmtest.sh` (desacoplado con systemd-run; log en /var/log/uke-pmtest.log):

| Etapa | Resultado |
|---|---|
| `pm_test=freezer` + freeze | rc 0 en 5 s |
| `pm_test=devices` + freeze (todos los drivers suspenden/reanudan) | rc 0, dmesg sin errores; WiFi, táctil (recarga gen 3), carga, ADSP/WPSS, display (underrun 0) y Hyprland de vuelta |
| s2idle real, `rtcwake -m freeze -s 20` | dormida 22 s, despertar por IRQ 184 `pm8xxx_rtc_alarm`; todo de vuelta |
| `systemctl suspend` (con `MemorySleepMode=s2idle`) + alarma RTC 30 s | `PM: suspend entry (s2idle)` → despertar a los 32 s; suspend_stats 4 OK / 0 fallos |

Configuración (en la tablet y en `root/`):
- `/etc/systemd/sleep.conf.d/10-uke-s2idle.conf`: solo s2idle; el `deep` del kernel (PSCI SYSTEM_SUSPEND) NO está probado.
  Hibernación prohibida y sus targets enmascarados (sin swap, sin probar).
- `omarchy-sleep-lock.service` enmascarado para el usuario omarchy (`~/.config/systemd/user/… -> /dev/null`): la cuenta no
  tiene contraseña y no hay teclado ni teclado en pantalla → el bloqueo dejaría la sesión atascada. Revertir:
  `systemctl --user unmask omarchy-sleep-lock.service` cuando haya forma de desbloquear.
- Fuentes de despertar con wakeup=enabled: `pmic_pwrkey` (botón de encendido; logind HandlePowerKey=ignore), `gpio-keys`,
  alarma RTC.

**Despertar con el botón de encendido: OK** (18-oct 01:38, IRQ 120 `pmic_pwrkey`, `systemctl suspend` sin alarma RTC).
**Botón = suspender (bind de Hyprland → uke-power-button): confirmado por el dueño** — suspende, despierta y se queda despierta.
No verificado: consumo en reposo (no hay `qcom_stats`; medir con una suspensión larga y la caída de capacidad),
suspensiones largas, hypridle (no corre; su config suspende a los 30 min y
bloquea a los 5) y la tapa/funda (hall).

## WiFi tras suspender (18-oct 10:35)
Al suspender, mac80211 desconecta (`reason=3 locally_generated`, sin WoWLAN). Normalmente reconecta en ~5 s, pero tras 3
suspensiones seguidas (01:45) el escaneo de wpa_supplicant quedó atascado 9 h en SCANNING sin resultados hasta un
`wpa_cli scan` manual. Arreglo: el gancho `uke-resume-stamp` lanza (desacoplado) un escaneo a los 3 s y `reassociate` si a los
20 s no está COMPLETED. Probado: `systemctl suspend` + alarma 15 s → CONNECTED 5 s tras reanudar, ping OK.
(La traza `qdss already disabled` de clk.c al reanudar es del reloj de coresight; inocua para el WiFi, pendiente aparte.)

## Botón de encendido y funda, arreglos 1–3 (26-oct-2026)
Suspende ignorando los inhibidores `block` (con regla de polkit), salvo pacman, flash, fsck o una medida en curso (`uke-suspension-critica`).
Con la pantalla atenuada o apagada solo la enciende. Ignora las pulsaciones a menos de 1,5 s de reanudar y a menos de 2 s de su propia
suspensión, y lo registra todo en el journal (`-t uke-power-button`). Hypridle: `after_sleep_cmd` (enciende la pantalla al despertar por la funda)
y el marcador `uke-reposo`. Despliegue: `deploy-boton.sh`. Informe: `docs/informes/bateria-energia/BOTON-ENCENDIDO-20261026.md`.

## Espera tras reanudar antes de suspender (preparado el 1-nov-2026, NO aplicado) — MITIGACIÓN, no arreglo probado
**Por qué.** Dos reinicios justo al entrar en suspensión (30-oct 00:10 y 1-nov 16:12; `docs/informes/bateria-energia/registro-semana-20261028/ANALISIS-VIVO-20261101.md` §1).
Patrón común: el dueño pulsando Encendido en cadena (suspender/despertar con 1-10 s entre pasos); la entrada fatal llegó **9,1 s (30-oct) y 3,4 s (1-nov)**
tras la reanudación anterior, con el WCN6750 reasociando, el firmware BT recién recargado (`uke-bt-resume`, 8 s y 2,4 s antes) y el gancho WiFi
(`uke-wifi-resume-*`: escaneo a los 3 s) a punto de disparar. Las re-suspensiones que salieron bien estaban casi siempre a ~30 s; hubo éxitos a 3,5 s y 5,2 s,
así que no hay un umbral limpio. Hipótesis (sin probar): H1 cuelgue al entrar con el WCN6750 recién recargado; H2 carrera con una pulsación.

**Qué hace** (`root/usr/local/bin/uke-power-button`, punto 4 de la cabecera): tras las comprobaciones de siempre (parejas con Vol+, debounce, pantalla en
reposo, `uke-suspension-critica`) y **antes** de pedir la suspensión, espera hasta que se cumplan las tres cosas:
1. han pasado `HOLD_MIN` = **12 s** desde `/run/uke-last-resume` (cubre el peor fallo, 9,1 s, con 3 s de margen y el escaneo WiFi de los 3 s);
2. no hay unidad `uke-bt-resume-*` activa;
3. `wlan0` no está en transición de NetworkManager (estados 40-90: prepare/config/auth/ip-config/ip-check/secondaries; 30 y 100 son «asentado»).
Tope `HOLD_MAX` = 30 s desde la reanudación: pasado eso suspende igual y lo registra (`espera agotada … suspende igual`), para que un `uke-bt-resume` colgado
(la recuperación puede durar minutos) no deje la tablet despierta. No espera a que termine la unidad WiFi entera (20 s): su parte arriesgada es el escaneo a los 3 s.
Si el dueño pulsa y se espera, **la pulsación cuenta**: sale un aviso «Se suspende en cuanto termine de reanudar…», la pantalla se queda encendida (no se apaga
a medias: con DPMS off la siguiente pulsación solo encendería, y el dueño vería una tablet «muerta» durante la espera) y se suspende sola. Mientras espera, otras pulsaciones se
ignoran (cerrojo `flock` en `$XDG_RUNTIME_DIR/uke-power-button.hold`, log `ya hay una suspension en espera`), así no se encolan suspensiones; antes de suspender
se vuelve a llamar a `uke-suspension-critica` por si apareció pacman/flash/medida durante la espera. Sin reanudación previa (`/run/uke-last-resume` ausente) no espera.
Ajuste: `UKE_PB_HOLD_MIN` o `/etc/uke/power-button-holdoff` (un número; `0` = sin espera, vuelve al comportamiento anterior sin tocar el script).
Todo va a `journalctl -t uke-power-button`. No cubre otras vías de suspensión (hypridle a los 30 min, tapa/hall): si los reinicios aparecen por ahí, habría que
mover la espera a un gancho `pre` de `system-sleep` (no se prepara: bloquear ahí es más arriesgado).

**Pruebas locales (hechas).** `bash test-power-button.sh` (23 comprobaciones con órdenes falsas: sin espera a >12 s, debounce de 1,5 s intacto, espera y suspende,
`HOLD_MIN=0`, `uke-bt-resume` activo → tope, termina durante la espera, wlan0 en transición/asentada, dos pulsaciones = una suspensión, algo crítico durante la espera).
`bash -n` de todo; `shellcheck` no está instalado en el PC. **No probado en la tablet.**

**Aplicar / revertir** (turno `sistema`; no hay reinicio, `bind` de Hyprland llama al script en cada pulsación):
`capas/2-sistema/energia/suspension/deploy-boton.sh --check` · `--install` (copia previa en `/root/boton-backup-<fecha>/`) · `--revert <fecha>`. OJO: `--install` también reinstala el resto de
ficheros de la carpeta y reinicia `uke-hypridle`; si solo se quiere el script: `scp` del fichero a `/usr/local/bin/uke-power-button` (modo 0755) y para quitar la espera
`echo 0 > /etc/uke/power-button-holdoff`.
**Prueba en la tablet** (turno `pantalla`+`sistema`, consola ACM y `dmesg -w` por SSH abiertos antes, con cargador): reanudar y pulsar Encendido a los 2-3 s → debe salir el aviso y
suspender a los ~12 s (`journalctl -t uke-power-button`: `reanudo hace … ms: espero…`, `espera terminada…`, `suspender: rc=0`); repetir la cadena
pulsar-despertar-pulsar 10 veces. Criterio de éxito real: ninguna entrada en suspensión a <12 s de una reanudación en `suspensiones.csv` y 0 reinicios en una semana
(la muestra anterior: 2 en 116 h, así que una semana limpia es poca evidencia).
