# Cafeína de la barra y suspensión (26-oct-2026, sesión `suspend-cafeina`)

Encargo: con la **cafeína de serpbar ACTIVA** la tablet no debe suspenderse, pero **la pantalla sí debe apagarse**
(3 min). Con la cafeína **INACTIVA** todo igual que antes (suspender a los 15 min). El arreglo tiene que sobrevivir
a reinicios y a que `uke-perfil` regenere `hypridle.conf`, sin romper `uke-reposo`, `uke-pantalla-encender`,
`uke-idle-guard` ni los perfiles, y dejando una forma explícita de suspender a mano.

## Causa raíz (confirmada con journal y con el código de hypridle)

Son **tres** cosas encadenadas, no una:

### 1. hypridle v0.1.8 frena **todos** sus listeners con un inhibidor «idle» bloqueante

`Hypridle.cpp:handleDbusBlockInhibits()` lee la propiedad `BlockInhibited` de logind y, si contiene `:idle:`,
llama a `onInhibit(true)`; entonces `onIdled()` sale con `if (m_iInhibitLocks > 0 && !pListener->ignoreInhibit)`.
No distingue listeners: **el mismo inhibidor frena atenuar, DPMS y suspender**.

Evidencia en la tablet (cafeína `--what=idle` activa, tablet inactiva):

```
Oct 26 03:07:21 hypridle[429317]: [LOG] Idled: rule aaab217afa90
Oct 26 03:07:21 hypridle[429317]: [LOG] Ignoring from onIdled(), inhibit locks: 1      <- los 120 s, ignorados
Oct 26 03:08:21 hypridle[429317]: [LOG] Idled: rule aaab217afb20
Oct 26 03:08:21 hypridle[429317]: [LOG] Ignoring from onIdled(), inhibit locks: 1      <- los 180 s, ignorados
```

O sea: **con cafeína la pantalla no se apagaba nunca** (lo contrario de lo pedido también estaba roto).

### 2. La cafeína pedía justo ese tipo: `systemd-inhibit --what=idle`

`/home/omarchy/.config/omarchy/plugins/USUARIO.serpbar/Bar.qml:89` (antes línea 94):

```
command: ["systemd-inhibit", "--what=idle", "--who=serpbar-cafeina", "--why=Cafeina de la barra", "--mode=block", "sleep", "infinity"]
```

Consecuencias:

- **No protege de una suspensión explícita**: logind solo cuenta inhibidores `sleep` para `Suspend()`; un `idle`
  no frena `systemctl suspend`. El listener de 15 min lo llama explícito (`hypridle-normal.conf`, antes
  `on-timeout = systemctl suspend`), así que la cafeína no tenía nada que decir ahí.
- **Sí frena los listeners de pantalla** (punto 1).
- **El inhibidor no es continuo**: es un `Process` hijo de quickshell (`running: root.ukeCafeina`). Si la shell se
  reinicia, o caduca el temporizador de la cafeína, el inhibidor desaparece; con la tablet ya inactiva, hypridle
  dispara **de golpe** el listener de 15 min. Eso es el «se suspende igualmente a los 15 min» del encargo.
  Evidencia del disparo inmediato tras soltar el inhibidor:

```
Oct 24 01:23:37 hypridle[2282]: [LOG] Running systemctl suspend        <- justo tras el baile de inhibidores 01:18:37
Oct 26 10:43:52 hypridle[860872]: [LOG] Running /usr/local/bin/uke-suspender
Oct 26 10:43:52 uke-suspender[946594]: sin cafeina: suspendiendo
Oct 26 10:43:52 systemd-logind[676]: suspend requested from client PID 946591 ('systemctl') (unit user@1001.service)...
Oct 26 10:43:52 kernel: PM: suspend entry (s2idle)
Oct 26 10:47:18 kernel: PM: suspend exit
```

### 3. `systemctl suspend` lanzado por omarchy **ignora** los inhibidores `block`

La regla `/etc/polkit-1/rules.d/50-uke-power.rules` (del 26-oct, para el botón de encendido) autoriza a omarchy
`login1.suspend-ignore-inhibit`. Medido:

```
# su - omarchy -c 'pkcheck --action-id org.freedesktop.login1.suspend-ignore-inhibit --process $$'
polkit\56result=yes
```

Por eso **no basta** con que la cafeína pase a inhibir `sleep`: logind preguntaría a polkit y suspendería igual.
La decisión tiene que tomarla el que pide la suspensión.

### Descartados (investigados y no son la causa)

- **`uke-idle-guard`**: mantiene un único `idle:sleep` `block` mientras hay una conexión establecida al puerto 22.
  Su parte `idle` frena hypridle igual que la cafeína (es el mismo mecanismo del punto 1) y su parte `sleep` **no**
  frena un `systemctl suspend` de omarchy (punto 3). No se ha tocado.
- **Servicio idle de Omarchy** (`/usr/share/omarchy/shell/plugins/services/idle/Service.qml`): el marcador
  `~/.local/state/omarchy/indicators/stay-awake` solo desactiva **sus** temporizadores de salvapantallas y bloqueo,
  que en la tablet están a 1 año (`shell.json`: `{"lock":31536000,"screensaver":31536000}`). No pone inhibidores.
  (Detalle: ese marcador **se queda viejo**: el 26-oct a las 03:05 quedó puesto con la cafeína ya apagada. No se usa
  para decidir nada.)
- **logind**: no hay `IdleAction` configurada (solo `HandleLidSwitch`/`HandlePowerKey`/`InhibitDelayMaxSec` en
  `/etc/systemd/logind.conf.d/`), así que logind nunca suspende por inactividad propia.

## Cambios

| Fichero en la tablet | Fuente en el repo | Qué |
|---|---|---|
| `/usr/local/bin/uke-suspender` (nuevo, 0755) | `deploy/bateria/root/usr/local/bin/uke-suspender` | Decide en el momento del timeout: si hay cafeína, sale sin suspender; si no, `exec systemctl suspend`. `--simular` (no suspende) y `--estado` para probar/diagnosticar. |
| `/etc/uke/hypridle-normal.conf:26-31` | `deploy/bateria/root/etc/uke/hypridle-normal.conf` | Listener de 900 s: `on-timeout = /usr/local/bin/uke-suspender` (antes `systemctl suspend`). Sigue **sin** `ignore_inhibit`. |
| `/etc/uke/hypridle-ahorro.conf:26-31` | `deploy/bateria/root/etc/uke/hypridle-ahorro.conf` | Igual, listener de 300 s. |
| `/home/omarchy/.config/hypr/hypridle.conf` | generado por `uke-perfil` | Copia del perfil activo (normal) ya actualizada. |
| `…/plugins/USUARIO.serpbar/Bar.qml:89` | `deploy/serpbar-tablet/adapt-serpbar.py` (§1p y §1p-bis) | `--what=idle` → **`--what=sleep`**: hypridle ya no se inhibe (atiende atenuar/DPMS) y la cafeína aparece como lo que es, un bloqueo de suspensión. |
| `deploy/bateria/deploy.sh:13,20` | — | `uke-suspender` entra en `BINS` y en el `chmod 755` del `apply`. |

Cadena de persistencia (lo importante): `uke-perfil user_part()` copia `/etc/uke/hypridle-<perfil>.conf` a
`~/.config/hypr/hypridle.conf` **solo si difiere**, y las dos fuentes gestionadas están parcheadas; el lado de la
cafeína se regenera con `deploy/serpbar-tablet/deploy.sh apply`, que reaplica `adapt-serpbar.py` (parcheado).
`/usr/local/bin/uke-suspender` es un fichero del rootfs, así que sobrevive a reinicios; `deploy/bateria/deploy.sh
apply` lo reinstala.

### Diseño: por qué así

- **Comprobar la cafeína en el momento de suspender** (no confiar en el estado de inhibidores de hypridle) es lo
  único que cubre los tres fallos: el tipo de inhibidor, el disparo inmediato al soltarlo y el `systemctl suspend`
  explícito que ignora inhibidores.
- Se mira el **WHO** (`serpbar-cafeina`) y no el `what`, para que siga valiendo si el plugin vuelve a `idle` o pasa a
  otro tipo: si el WHO está, no se suspende (y se ve en `systemd-inhibit --list`).
- **No** se pone `ignore_inhibit = true` en los listeners de atenuar/DPMS: eso apagaría la pantalla también con el
  inhibidor de un reproductor de vídeo (justo lo que esos inhibidores evitan). Con la cafeína en `sleep`, hypridle
  no se inhibe y no hace falta.
- **No** se usa el marcador `stay-awake` como fuente de verdad: se queda viejo (ver arriba) y dejaría la tablet sin
  suspender para siempre.

## Verificación

Todo en la tablet (`ssh -i build/rootfs/uke-arch-root root@uke`), 26-oct-2026. Turnos `sistema` y `pantalla` pedidos
con `deploy/turno/uke-turno`.

### A. Cafeína ACTIVA (la real del panel, `idle.manualInhibit: true`)

1. Antes del arreglo, reproducido: `Ignoring from onIdled(), inhibit locks: 1` (03:07:21 y 03:08:21) → ni atenuar ni
   DPMS ni suspender.
2. Tras el arreglo (`grep what= Bar.qml` → `--what=sleep`) y reiniciar la shell:

```
# systemd-inhibit --list --mode=block
WHO              UID  USER    PID    COMM            WHAT   WHY                  MODE
serpbar-cafeina  1001 omarchy 702494 systemd-inhibit sleep  Cafeina de la barra  block

# journalctl -u ... (hypridle al arrancar)
Oct 26 10:28:24 hypridle[429317]: [LOG] systemd idle inhibit inactive    <- antes decía «active»
Oct 26 10:28:24 hypridle[429317]: [LOG] Inhibit locks: 0
```

3. **La pantalla se sigue atenuando y apagando** (config real, timeouts reales de 120/180 s):

```
Oct 26 10:30:24 hypridle[429317]: [LOG] Idled: rule aaab217afa90
Oct 26 10:30:24 hypridle[429317]: [LOG] Running /usr/local/bin/uke-reposo atenuar
Oct 26 10:30:24 hypridle[739207]: Current brightness: 102 (5%) / Max brightness: 2047
# hyprctl monitors -j  →  {"name":"DSI-1","dpmsStatus":false}     (listener de 180 s, "ok")
```

4. **No suspende**: con una copia de prueba de la config a 10/20/40 s (mismos comandos, `timeout` recortado;
   `hypridle -c …` lanzado con `systemd-run --user` para tener la sesión del usuario):

```
10:34:30 hypridle[820252]: uke-suspender: cafeina activa: no se suspende (la pantalla sigue apagandose por el listener de DPMS)
# journalctl --since -12min | grep -E "suspend requested|PM: suspend"   → (vacío)
```

5. **Observación de reloj de pared con la config real** (cafeína activa, `uke-hypridle` reiniciado a las 10:48:16):

```
10:50:16.427  Idled: rule aaaac3527ab0  → Running /usr/local/bin/uke-reposo atenuar   (120 s; brillo 102/2047 = 5 %)
10:51:16.427  Idled: rule aaaac3527b40  → Running hyprctl dispatch 'hl.dsp.dpms({ action = "off" })'  (180 s; «ok»)
# journalctl --since 10:48 | grep -E "suspend requested|PM: suspend"  → (vacío)
```

   A las 10:51:37 se reanudó sola (un evento de entrada del panel al volver del DPMS: es lo que hace
   `uke-touchd` al recargar el táctil), lo que reinicia los 900 s de hypridle; por eso no se llegó a los 15 min
   seguidos en esa ventana. Se intentaron dos ventanas más, **sin conseguirlas** (se anotan porque son la prueba que
   falta):
   - **10:52:21 → 10:56:19**, copia de test con **solo** el listener de suspensión a 240 s (para no tocar el panel y
     no reiniciar la inactividad): a las 10:54:54 otra sesión (`tutor-build`) puso un inhibidor `sleep:idle` `block`
     («compilando»); con un inhibidor «idle» hypridle se frena entero (punto 1 de la causa raíz) y la prueba deja de ser
     válida (`systemd idle inhibit active`).
   - **11:01:49 → 11:06:09**, la misma copia con `ignore_inhibit = true` en el listener (solo test) para inmunizarla al
     inhibidor ajeno: tampoco disparó en 260 s. No se llegó a saber si fue otro evento de entrada del panel (los 120/180 s
     de 10:50/10:51 sí disparon puntuales) o el inhibidor de Wayland de la sesión; no se siguió por no seguir tocando la
     tablet con otras sesiones trabajando en ella.
   **Conclusión:** la medida limpia de 15 min no se pudo hacer por concurrencia; el listener y su veredicto quedan
   verificados en el punto 4 y en el journal (`Registered timeout rule for 900s → on-timeout: /usr/local/bin/uke-suspender`,
   `10:48:16`).

### B. Cafeína INACTIVA (suspende como antes)

Estado real apagado desde el panel: `settings.json` con `"manualInhibit": false` + reinicio de la shell (sin
inhibidor `serpbar-cafeina`, sin marcador).

```
Oct 26 10:43:52 hypridle[860872]: [LOG] Running /usr/local/bin/uke-suspender
Oct 26 10:43:52 uke-suspender[946594]: sin cafeina: suspendiendo
Oct 26 10:43:52 systemd-logind[676]: suspend requested from client PID 946591 ('systemctl') (unit user@1001.service)...
Oct 26 10:43:52 kernel: PM: suspend entry (s2idle)
Oct 26 10:47:18 kernel: PM: suspend exit
Oct 26 10:47:18 systemd-logind[676]: Operation 'suspend' finished.
```

### C. Persistencia

- `uke-perfil set equilibrado` (regenera desde `/etc/uke/hypridle-normal.conf`):
  `cmp -s /etc/uke/hypridle-normal.conf ~/.config/hypr/hypridle.conf` → iguales; `grep on-timeout` →
  `/usr/local/bin/uke-suspender` sigue ahí.
- `systemctl --user restart uke-hypridle.service` → nuevo PID y en el journal las tres reglas con
  `on-timeout: /usr/local/bin/uke-suspender` (900 s) e `ignore_inhibit: false`.
- Reinicio de la tablet: **no probado en esta sesión** (no se reinicia la tablet sin nadie delante, regla del
  proyecto). Persistencia por construcción: los tres ficheros que mandan (`/etc/uke/hypridle-*.conf`,
  `/usr/local/bin/uke-suspender`, `Bar.qml`) están en el rootfs persistente, y el repo los reinstala con
  `deploy/bateria/deploy.sh apply` y `deploy/serpbar-tablet/deploy.sh apply`.

### D. Suspensión manual (sigue disponible, sin estorbos)

- `systemctl suspend` como omarchy: funciona con cafeína activa o sin ella (omarchy está autorizado a ignorar
  inhibidores; evidencia de §B). Es la vía para medir consumo en suspensión.
- Botón de encendido: `uke-power-button` → `systemctl suspend --check-inhibitors=no` (sin cambios).
- Cerrar la funda: logind `HandleLidSwitch=suspend` (sin cambios; logind ignora inhibidores para la tapa).

### E. Comprobación rápida en cualquier momento

```bash
/usr/local/bin/uke-suspender --estado     # inhibidores + veredicto de la cafeína
/usr/local/bin/uke-suspender --simular    # «NO suspendería» / «suspendería», sin suspender
```

## Rollback

1. Restaurar los ficheros previos (copia hecha antes de tocar nada):
   `ls /root/cafeina-backup-20261026-102631/` → `hypridle-normal.conf`, `hypridle-ahorro.conf`,
   `hypridle.conf` (activo), `Bar.qml`, `settings.json`.
   ```bash
   ssh -i build/rootfs/uke-arch-root root@uke '
     D=/root/cafeina-backup-20261026-102631
     cp -a $D/hypridle-normal.conf $D/hypridle-ahorro.conf /etc/uke/
     install -o omarchy -g omarchy -m 0644 $D/hypridle.conf /home/omarchy/.config/hypr/hypridle.conf
     install -o omarchy -g omarchy -m 0644 $D/Bar.qml /home/omarchy/.config/omarchy/plugins/USUARIO.serpbar/Bar.qml
     uid=1001; setpriv --reuid=omarchy --regid=omarchy --init-groups env HOME=/home/omarchy USER=omarchy \
       XDG_RUNTIME_DIR=/run/user/$uid DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus \
       systemctl --user restart uke-hypridle.service'
   ```
   y reiniciar la shell (`omarchy-restart-shell` como omarchy) para que vuelva `--what=idle`.
2. Opcional: `rm /usr/local/bin/uke-suspender` (el `.conf` viejo ya no lo llama).
3. En el repo, revertir el commit de esta sesión (`git revert <sha>`): vuelve a `systemctl suspend` y a
   `--what=idle` en `deploy/`.

## Notas y pendientes

- **Si se redespliega la barra sin el adaptador parcheado** (`deploy/serpbar-tablet/deploy.sh apply` con un
  `adapt-serpbar.py` viejo), la cafeína vuelve a `--what=idle` y la pantalla deja de apagarse con cafeína. Chequeo:
  `grep 'what=' ~/.config/omarchy/plugins/USUARIO.serpbar/Bar.qml` debe decir `--what=sleep`. El `uke-suspender`
  seguiría sin suspender (mira el WHO), así que el fallo sería «pantalla encendida», no «se suspende».
- Otra sesión editó `Bar.qml` mientras se hacía esto (quitó widgets de la barra, 10:33). Solo se tocó la línea de la
  cafeína.
- `uke-idle-guard` sigue igual: con una sesión SSH abierta inhibe `idle:sleep`, lo que **frena hypridle** (pantalla
  encendida) pero **no** un `systemctl suspend` explícito. Fuera del alcance de este encargo; si se quiere que el
  SSH impida de verdad la suspensión automática, el patrón sería el mismo (`uke-suspender` consultando también ese
  inhibidor).
- El marcador `~/.local/state/omarchy/indicators/stay-awake` se queda viejo; no se usa para decidir. Se dejó vacío.
