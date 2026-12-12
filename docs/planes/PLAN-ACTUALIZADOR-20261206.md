# Plan: actualizador automático de la uke «como Android» (6-dic-2026)

Sesión `actualizador` (lanzada por la del arranque). Estado (6-dic 03:05): **F2–F4 hechas en `uke-omarchy` 0.3.0** y probadas en
la tablet en ensayo (§13); la parte visual (widget y mascotas) **espera a que el dueño elija** (ronda 1 publicada, §9.4).

## 0. Lo que pidió el dueño (6-dic, sus respuestas, citadas)

- **Contraseña:** «Regla solo para uke-update». Una regla de sudoers que deja ejecutar SOLO el actualizador sin
  contraseña; el resto de sudo la sigue pidiendo.
- **Cuándo y cómo se ve:** «quiero que en la barra haya un mini widget, que sea animación, que le doy y empieza; tipo algo
  pixel art, que me diga cuántas cosas hay que actualizar y que se le vea trabajando; todo en segundo plano, no se me abre
  nada, solo dentro de la barra, esos pocos píxeles, y que yo vaya viendo la siguiente fase: descargar, instalar,
  compilar…». Y: «si hay un error y tenéis la sesión de Claude, se ve cómo aparece el de Claude, que es una cosa con dos
  patas a los lados y patas por debajo, un pulpo naranja, y que se le ve trabajando; si no usa el modelo de Claude, es
  otro diseño».
- **Alcance:** «Debe actualizar todo en la tablet, todos mis paquetes, todo lo que se pueda».
- **Reinicios:** «Si hace falta un reinicio, lo deja marcado para que lo reinicie después».
- **Errores:** «En la tablet»: reparación con una sesión headless de Claude Code en la propia tablet, que lo intente
  arreglar y relance sola, con límites.

## 1. Lo que hay hoy (medido el 6-dic, solo lectura)

- `uke-update` (paquete `uke-omarchy` 0.2.8, `capas/3-escritorio/shell/uke-omarchy/`): comprobaciones de batería, hold, turno, espacio, Qt y
  Hyprland, plan con `pacman -Sup` sobre la copia de `checkupdates`, paquetes «para otro día», copia de los críticos a la
  caché (`uke-repaquetar`), `omarchy-update -y` con sustitutos en `PATH`, prueba de GPU tras mesa, `rollback`. **Interactivo**:
  corre en una terminal, `sudo` pide contraseña y el `omarchy-update` de 4.6.0 la vuelve a pedir en cada `sudo` interno
  (`omarchy-update-pacman`, `-keyring`, `-orphan-pkgs`…). Un servicio en segundo plano no puede usarlo tal cual.
- La entrada a `uke-update` depende del **parche 0012** sobre `omarchy-update`, que el 12-nov y el 5-dic no entró
  (Omarchy se actualizó sin las protecciones). **El actualizador nuevo no depende de ningún parche de Omarchy** (§8).
- En la tablet (6-dic): `sudo` 1.9.17p2 (admite reglas con `^regex$`, ya se usan en `omarchy-tzupdate`), `bwrap` instalado,
  flatpak con instalación de sistema (`/var/lib/flatpak`: Grayjay + runtimes), `mise` del usuario (node 26.13.1),
  `pnpm` global en `/usr/local/lib/node_modules` (instalado a mano el 12-nov), 6 paquetes de fuera de los repos
  (`pacman -Qm`: immich-nativo, omarchy-bitwarden, sp-nativo, app-estudio, uke-notes, uke-omarchy; todos se compilan en el PC).
  Claude Code: el binario que trae Claude Desktop (`~/.config/Claude/claude-code/<versión>/<hash>/claude`, 2.1.334 la más nueva)
  con credenciales en `~/.claude/.credentials.json`. Omarchy marca los reinicios en `~/.local/state/omarchy/reboot-required`
  (existe hoy).
- La barra es `omamobile.bar` (`capas/3-escritorio/shell/omamobile-tablet/paquete/plugins/omamobile.bar/Bar.qml`, de la sesión
  `omamobile-arreglos`): no se toca sin coordinarlo (§9.3).

## 2. Arquitectura

```
 timer (usuario)          toque en la barra
      │                          │
      ▼                          ▼
 uke-actualizador check   systemctl --user start uke-actualizador.service
      │                          │  (proceso de usuario, sin terminal)
      │                          ├── sudo -n /usr/lib/uke-omarchy/uke-update-root <orden fija>   ← única regla NOPASSWD
      │                          │       (root: plan propio, pacman, flatpak de sistema, copias, vuelta atrás, turno)
      │                          ├── pasos de usuario: migraciones (sustituto omarchy-migrate), hook post-update, mise
      │                          └── si falla: uke-actualizador-ia (claude -p, acotado) → reintento único → aviso
      ▼                          ▼
   $XDG_RUNTIME_DIR/uke-actualizador/estado.json   ← lo único que lee el widget (inotify, sin sondeo)
```

Piezas nuevas (todas en `capas/3-escritorio/shell/uke-omarchy/`, mismo paquete, versión 0.3.0):

| Pieza | Dónde en la tablet | Quién | Qué |
|---|---|---|---|
| `uke-update-root` | `/usr/lib/uke-omarchy/uke-update-root` (root:root 0755) | root vía sudo | órdenes fijas, sin argumentos libres (§4) |
| `uke-actualizador` | `/usr/bin/uke-actualizador` | usuario | `check`, `run`, `estado`, `cancelar`, `simular <guion>` (solo UI), `reparar` |
| units de usuario | `/usr/lib/systemd/user/uke-actualizador{.service,-check.service,-check.timer}` | usuario | servicio de una pasada + comprobación periódica |
| sudoers | `/etc/sudoers.d/uke-actualizador` (0440) | — | §4 |
| widget | plugin `uke.actualizador` (§9) | shell | lee `estado.json`, toque = `start` |
| `uke-actualizador-ia` | `/usr/lib/uke-omarchy/uke-actualizador-ia` | usuario | §6 |

`uke-update` (terminal) sigue igual. En vez de sacar un módulo aparte, `uke-update-root` **carga `/usr/bin/uke-update`** (de root,
comprobado: dueño root y no escribible por otros; sin bytecode) con el entorno `UKE_*` borrado: terminal y actualizador deciden lo mismo.

## 3. Cuándo comprueba y qué hace solo

- **`uke-actualizador-check.timer`** (usuario): `OnBootSec=10min`, `OnUnitActiveSec=6h`, `RandomizedDelaySec=20min`,
  `Persistent=true`. Ejecuta `uke-actualizador check`: `checkupdates` (no necesita root; base de datos aparte) +
  `pacman -Sup` del plan + `flatpak remote-ls --updates` + extras (§5). Escribe `estado.json` con `fase: "disponible"` y
  el número. **No instala nada**. Sin red → `fase: "sin-red"` y reintenta en el siguiente disparo.
- **Descarga previa (opcional, por defecto activada solo con cargador y con Wi-Fi no medida):** tras una comprobación con
  novedades, `uke-update-root descargar` (= `pacman -Sw` del plan, sin instalar). Así el toque solo instala. Ajuste
  `descarga_previa = "cargando" | "siempre" | "nunca"` en `~/.config/uke/actualizador.toml`. Decisión del dueño (§11).
- **Instalar:** solo con el toque (o `uke-actualizador run`). Nunca de noche por su cuenta; nunca reinicia.

## 4. Permisos: la regla de sudoers

```
# /etc/sudoers.d/uke-actualizador — solo el actualizador de la uke, sin contraseña (decisión del dueño, 6-dic-2026)
Cmnd_Alias UKE_UPD = /usr/lib/uke-omarchy/uke-update-root ^(plan|descargar|instalar|claves|flatpak|copias|volver|turno-coger|turno-soltar|estado)$
Defaults!UKE_UPD env_reset, !setenv, secure_path=/usr/bin, !requiretty, umask=0022, log_output=false
#1001 ALL=(root) NOPASSWD: UKE_UPD
```

- **Ruta absoluta, sin comodines**: la expresión regular admite exactamente un argumento de una lista cerrada; cualquier
  otro argumento, ninguno o dos → sudo pide contraseña (y como el servicio usa `sudo -n`, falla sin preguntar).
  `#1001` por la regla 12 (el uid de `USUARIO-uke`/`omarchy`).
- **Sin entorno heredado**: `env_reset` + `!setenv`; el ayudante además ignora todo el entorno (`python3 -I -E`, `PATH`
  fijo, `LC_ALL=C`), no lee ficheros del usuario para decidir nada y se niega si su propio fichero o su directorio no son
  de root y no escribibles por otros.
- **El ayudante decide su plan él mismo** (`ukeupd.py` con la base de datos que crea root en `/var/lib/uke/actualizador/db`),
  no recibe listas de paquetes del usuario: lo que el usuario puede pedir es «instala lo que *tú* decidas que es seguro».
  `volver` lee `/var/lib/uke/actualizador/antes.json`, escrito por root en `instalar`.
- **Lo que el ayudante nunca hace**: tocar `/etc/pacman.conf` ni `uke-hold.conf` (los lee y se niega si no están bien),
  instalar kernel/arranque/firmware (BOOT/NEVER de hoy, sin `--permitir-arranque`: esa opción solo existe en la terminal),
  `pacman -R`, ejecutar nada que diga el usuario. `visudo -cf` antes de instalar el fichero (en el `.install` del paquete).
- `verifypw`: sudo con `-n` y regla NOPASSWD no pide nada; `sudo true` sigue pidiendo contraseña (se prueba, §10).

## 5. Fases y alcance

| # | Fase (`fase`) | Quién | Qué hace | Progreso |
|---|---|---|---|---|
| 0 | `comprobando` | usuario | checkupdates, plan, flatpak, extras; batería, hold, turno, espacio | — |
| 1 | `descargando` | root | `pacman -Sw --noprogressbar` del plan (si no estaba ya) + `flatpak update --no-deploy` | `n/m` paquetes y bytes |
| 2 | `preparando` | root | coge el turno `sistema` (dueño «uke-actualizador»), `antes.json`, copias de los críticos (`uke-repaquetar`), llaves (`claves` = el `--needed` de keyrings de `omarchy-update-keyring`) | `n/m` copias |
| 3 | `instalando` | root | `systemd-run --scope pacman -Su --noconfirm --noprogressbar --ignore <diferidos>` (como `omarchy-update-pacman`) | `(n/m) upgrading x` |
| 4 | `configurando` | usuario | sustituto `omarchy-migrate` (retiene las de riesgo), estado de los parches de la uke, reinicio de la shell si cambió Omarchy/quickshell/Qt | `n/m` migraciones |
| 5 | `apps` | root | `flatpak update --noninteractive --system` (y `--user` si hubiera) | `n/m` refs |
| 6 | `extras` | usuario | `mise up` (como `omarchy-update-mise`); el resto solo se **comprueba y avisa** (abajo) | — |
| 7 | `verificando` | usuario | `uke-gpu-check` si cambió mesa (vuelta sola a la anterior), barra viva, `hyprctl configerrors`, `pacman -Dk` | — |
| 8 | `hecho` / `reinicio` / `error` / `bloqueado` | — | resultado; `reinicio` si hace falta (§7) | — |
| — | `reparando` | usuario | sesión de IA (§6) | intento `k/K` |
| — | `compilando` | — | **nunca en la tablet** (regla 6): un paquete que pida compilar (AUR, `-Qm`) se marca «del PC» y se salta con aviso | — |

**Alcance «todo lo que se pueda»**:
- pacman de los repos (con el hold de kernel y firmware intacto) — sí.
- flatpak (sistema y usuario) — sí.
- `mise up` (node del usuario) — sí, sin root.
- Paquetes de fuera (`pacman -Qm`): se compilan en el PC desde este repo (`deploy/*/`). El actualizador los **lista** y, si el
  PC dejó uno más nuevo en `/var/cache/uke/pc-pkgs/` (copiado por sha256 desde `deploy.sh`), lo instala en la fase 3 como uno más.
  Propuesta, no hecho hoy: cada `deploy.sh apply` seguiría como ahora.
- `pnpm` global en `/usr/local` (a mano, 12-nov) y el Claude Code de Claude Desktop (se actualiza solo): **solo aviso**.
- Firmware y kernel: nunca (retenidos; se actualizan por `build/gates`).

`cancelar`: se puede durante `comprobando`/`descargando` (mata la descarga; nada instalado). Desde `preparando` no: el
widget lo enseña como «no se puede parar ahora».

## 6. Reparación por IA (en la tablet)

Cuándo entra: el run acaba en `error` **de ejecución** (pacman falló, una migración falló, la verificación falló tras
la vuelta automática, conflicto de ficheros, firma). No entra en `bloqueado` (batería, turno cogido, hold mal puesto,
kernel/firmware en el plan): eso lo decide el dueño, no una IA.

Cómo (proceso de usuario, nunca root):

```
timeout 20m claude -p "$PROMPT" --model "$MODELO" --output-format json --max-turns 40 \
    --settings /usr/lib/uke-omarchy/actualizador-ia.settings.json --permission-mode dontAsk \
    --add-dir ~/.local/state/uke/actualizador
```

- **Modelo modular**: `~/.config/uke/actualizador.toml` → `[ia] activa = true`, `modelo = "claude-sonnet-5-5"`,
  `motor = "claude-code"` (ruta del binario: la versión más nueva de `~/.config/Claude/claude-code/*/*/claude`, o `binario = …`).
  `familia` se deriva: `claude` si el modelo empieza por `claude-` o es un alias (`sonnet`, `opus`, `haiku`, `fable`); si no, `otro`
  → el widget saca la otra mascota.
- **Permisos** (`actualizador-ia.settings.json`, `defaultMode: dontAsk` = lo no permitido se niega sin preguntar):
  - permitido: `Read`, `Grep`, `Glob` (todo lectura); `Bash` solo para `journalctl …`, `pacman -Q…`/`-Si`/`-Dk`,
    `uke-update status|check`, `uke-actualizador estado|run --reintento`, `sudo -n /usr/lib/uke-omarchy/uke-update-root volver`
    (y las demás órdenes del ayudante, que ya están acotadas por sudoers), `cat`/`tail` de `/var/log/uke/*` y `/tmp/omarchy-update.log`;
    `Write` solo en `~/.local/state/uke/actualizador/informes/**`.
  - negado: `Edit`, cualquier otro `Write`, `WebFetch`/`WebSearch`, `sudo` con otra cosa (sudoers lo negaría igual: pediría
    contraseña y `-n` falla), `pacman -S/-U/-R`, `systemctl`, `reboot`.
  - `sandbox` de Claude Code con bwrap (red solo a la API) si la versión de la tablet lo acepta; si no, se queda en los permisos.
- **Lo que no puede tocar aunque quiera**: kernel, firmware, `pacman.conf`, `uke-hold.conf`: el único camino a root es el ayudante,
  y el ayudante no sabe hacerlo.
- **Límites**: 20 min por intento, **1 intento de reparación + 1 reintento del run** por fallo, **2 por día**. Con la batería
  < 30 % sin cargador no se lanza. Un fichero de bloqueo evita dos a la vez.
- **Salida**: el informe en `~/.local/state/uke/actualizador/informes/AAAAMMDD-HHMM.md` + una copia en `/var/log/uke/actualizador/`
  (la escribe el ayudante con la orden `estado`, que solo copia ficheros de ese directorio). El JSON final de `claude -p` dice
  `{"veredicto": "reintentar|volver|rendirse", "resumen": "…"}`.
- **Si no lo arregla**: `fase: "error"`, el widget enseña la mascota «rendida» y un toque muestra el resumen (una línea en un
  aviso de Omarchy, `notify-send` con el resumen y la ruta del informe). Nada más: queda para el dueño o una sesión del PC.
- Este es el diseño; el dueño ha dicho que se intente arreglar y relance solo, con estos límites.

## 7. Reinicios

Si en la fase 7 hace falta reiniciar (cambió systemd/glibc/Hyprland/mesa en uso, o Omarchy lo marca), el actualizador
**escribe `~/.local/state/omarchy/reboot-required`** (el indicador de Omarchy; existe y lo lee su `omarchy-update-restart`)
y `reinicio: true` con el motivo y el `boot_id` en `estado.json`. El widget queda en «reinicia cuando quieras». **Nunca reinicia.**
En el siguiente arranque (otro `boot_id`) se borra solo. El aviso de «kernel actualizado» de Omarchy no aplica a la uke (README 0.2.6).

## 8. Robustez frente a Omarchy (lo del 12-nov y el 5-dic)

- No llama a `omarchy-update` ni depende de 0012/0021: hace los pasos él mismo con lo que sí es estable (pacman, el sustituto
  de migraciones, el hook). Si Omarchy añade un paso nuevo a su update, el actualizador lo **nota**: guarda el sha256 de
  `/usr/bin/omarchy-update` revisado (4.6.0) y, si cambia, `estado.json` lleva `aviso: "omarchy-update cambió: revisar"` y el
  widget un punto de aviso. Sigue funcionando; el aviso es para que una sesión revise.
- Si los parches de la uke no están aplicados (`/var/lib/uke/omarchy-parches/status.json` ≠ `ok`), aviso igual: «`omarchy
  update` de terminal no pasa por uke-update».

## 9. El widget (visual: lo elige el dueño)

### 9.1 Protocolo de estado

`$XDG_RUNTIME_DIR/uke-actualizador/estado.json` (tmpfs del usuario; escritura atómica con `rename`; el widget usa `FileView`
con `watchChanges`, sin sondeo). Ejemplo:

```json
{"v": 1, "fase": "instalando", "paso": 3, "pasos": 7, "pendientes": 26, "hechos": 11, "total": 26,
 "actual": "qt6-base", "progreso": 0.42, "mensaje": "Instalando 11 de 26",
 "ia": null, "reinicio": false, "aviso": null, "error": null,
 "comprobado": "2026-12-06T09:10:00+01:00", "actualizado": "2026-12-06T09:20:31+01:00"}
```

`ia` cuando hay reparación: `{"familia": "claude", "modelo": "claude-sonnet-5-5", "intento": 1, "max": 1, "haciendo": "leyendo el registro"}`.
`fase` ∈ `al-dia, comprobando, disponible, sin-red, bloqueado, descargando, preparando, instalando, configurando, apps, extras,
verificando, reparando, hecho, reinicio, error`. Un histórico persistente va a `~/.local/state/uke/actualizador/historial.jsonl`.

### 9.2 Comportamiento (independiente del dibujo)

- `al-dia`: el widget **no se ve** (o un píxel discreto, lo decide el dueño). `disponible`: icono quieto + número.
  Trabajando: animación a **pocos fotogramas (6–8 fps)** con un `Timer` que solo corre en fases de trabajo y con la pantalla
  encendida; quieto en cuanto acaba. Sprites PNG diminutos con `smooth: false` (pixel art nítido), nada de `Canvas` ni shaders:
  coste de GPU ≈ un `Image` que cambia de recorte. Se mide en la tablet (CPU de quickshell en 30 s, como el koi: objetivo < 2 %).
- Toque en `disponible` → empieza. Toque trabajando → un globo mínimo dentro de la barra con la fase (no abre ventanas).
  Toque en `error`/`reinicio` → la línea de resumen. Pulsación larga → «comprobar ahora».
- Mascotas: pulpo naranja de Claude (dos patas a los lados, patas por debajo) cuando `ia.familia == "claude"`; otra criatura
  si no. Animaciones: aparece, trabaja (teclea/lee), lo arregla (celebra), se rinde.

### 9.3 Dónde va en la barra

`omamobile.bar` no tiene huecos para widgets de terceros. Propuesta a la sesión `omamobile-arreglos`: un `Loader` en la fila
derecha (junto a la batería) que cargue `~/.config/omarchy/plugins/uke.actualizador/BarItem.qml` si existe, y nada si no.
El widget vive en su propio plugin (`capas/3-escritorio/shell/uke-omarchy/widget/` o `deploy/actualizador/`), así cada sesión toca sus ficheros.

### 9.4 Rondas de diseño

Con la skill `rondas-de-diseno`: maquetas HTML animadas (pixel art a escala real de la barra de 44 px de la uke y ampliada)
del indicador en cada fase y de las dos mascotas; el dueño elige o mezcla. **No se implementa lo visual hasta que elija.**

## 10. Pruebas

En el PC (`test/all`, sin tablet): `ukeupd.py` con las fixtures de hoy (plan, diferidos, BOOT/NEVER); el ayudante con
`UKE_ROOT_FIXTURE` (pacman y flatpak falsos); parser de progreso con salidas reales de pacman; máquina de fases; `visudo -cf`.

En la tablet (turno `sistema` para lo de root, `pantalla` para la barra):
1. Sudoers: `sudo -n …uke-update-root plan` funciona; `sudo -n …uke-update-root instalar x`, `sudo -n …uke-update-root`,
   `sudo -n true`, `sudo -n pacman -Q` → fallan; `sudo -n env X=1 …` → falla.
2. `check` real: número igual al de `uke-update check`.
3. **Fallos simulados** (nunca paquetes rotos de verdad): fichero root `/etc/uke/actualizador-simular` (solo root puede
   crearlo; el ayudante lo lee) con `descarga|instalar|migracion|gpu|verificar`: el ayudante finge el fallo en esa fase
   **sin ejecutar pacman** (modo ensayo: `pacman -Sup --print`). Así se prueba la IA de punta a punta: lee el log simulado,
   llama a `volver` (también en ensayo), escribe el informe y decide.
4. `uke-actualizador simular <guion>`: escribe `estado.json` pasando por todas las fases sin tocar nada (para el widget).
5. Widget con `mt-inject.py` (toque, pulsación larga), capturas por fase, CPU de quickshell en reposo y animando.
6. Un update real cuando haya novedades, con el dueño avisado, comparando con `uke-update check`.

## 11. Decisiones que quedan para el dueño

1. Diseño del widget y de las dos mascotas (rondas).
2. Descarga previa en segundo plano: ¿con cargador (propuesta), siempre, o nunca?
3. ¿Se ve algo cuando todo está al día? (propuesta: nada).
4. Diseño de la mascota «no Claude» (sale en las rondas).
5. Hueco en `omamobile.bar` (con la sesión `omamobile-arreglos`).

## 12. Fases de implementación

- **F1** módulo `ukeupd.py` + `uke-update` usándolo (sin cambio de comportamiento; tests iguales).
- **F2** `uke-update-root` + sudoers + tests (ensayo y simulación) → tablet (turno `sistema`).
- **F3** `uke-actualizador` (check/run/estado/simular) + units + timer → tablet; prueba de check y de un run en ensayo.
- **F4** reparación por IA con fallos simulados.
- **F5** widget (tras la elección del dueño) + hueco en la barra → tablet con `mt-inject`.
- **F6** update real con el dueño; NOTAS, README, ESTADO-VIVO.

## 13. Hecho y probado (6-dic, 02:50–03:05)

- `uke-omarchy` 0.3.0 en la tablet (sha256 `1f56a8c0…e155`): `bin/uke-actualizador`, `lib/uke-update-root`, `actualizador/`
  (sudoers, ajustes de la IA, units, ejemplo de toml), `test/actualizador` (22 pruebas; `test/all` 48 ok).
- **sudoers en la tablet** (`visudo -c` ok): `sudo -n …uke-update-root estado` → rc 0; sin orden, con dos argumentos, `"plan x"`,
  `instalarx`, `sudo -n true`, `sudo -n pacman -Q`, `sudo -n env X=1 …` → «a password is required»; `UKE_PACMAN=` y `PYTHONPATH=`
  → «not allowed to set the following environment variables».
- `uke-actualizador check` real: 1 pendiente (`claude-desktop 18.35363.2-1`), igual que `uke-update check`; 3,5 s.
- `run` por el servicio de usuario con `/etc/uke/actualizador-simular` = `ensayo`: comprobando → descargando 1/1 → (preparando) →
  instalando 1/1 con el turno `sistema` a nombre de «uke-actualizador (dueño)» → configurando → apps → hecho en 7 s; turno soltado.
- Con `falla=instalar`: error → `reparando` con `familia: claude` → Claude Code **no pudo autenticarse** («this login reached its time
  limit and cannot be renewed… use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs») → `rendirse`. Arreglado
  después: el resumen lo dice claro y `ia.token_fichero` (por defecto `~/.config/uke/claude-token`, 0600) pasa el token por
  `CLAUDE_CODE_OAUTH_TOKEN`. **Pendiente del dueño**: `claude setup-token` en la tablet (o iniciar sesión) y guardar el token ahí.
  La reparación real (leer registros, informe, veredicto) aún **no se ha visto** funcionar.
- Simulación quitada; timer `uke-actualizador-check.timer` activo (solo comprueba). `descarga_previa = "nunca"` hasta que el dueño decida (§11.2).
- **Ronda 1 de diseño** (4 direcciones, A caja-icono, B obrerito, C píldora 8-bit, D fábrica): artefacto «Actualizador en la barra»
  (maqueta privada); fragmentos y capturas en `docs/diseno/20261206-actualizador/ronda1/`.

## 14. 0.3.1 (6-dic 03:12): sin sesión de Claude y tablet que duerme

Aviso de la sesión de coordinación: a las 03:09 la tablet enseñaba «Actualización: no se pudo arreglar — Failed to authenticate…»
(de mi prueba de las 03:02, con 0.3.0), y ssh daba `Connection timed out` hacia las 03:00 (la tablet ya entra en reposo).
- **Antes de llamar a la IA**, `claude auth status` (con el token de `ia.token_fichero` si lo hay). Con `loggedIn: false`: no sale la
  mascota (`ia: null`, `ia_sin_sesion: true`; el widget puede enseñar un aviso pequeño), no se intenta nada, y el aviso dice qué falta y
  cómo (`claude setup-token` → `~/.config/uke/claude-token`, chmod 600, o volver a entrar en Claude). Comprobado en la tablet: `loggedIn: False`.
- **Avisos una vez al día** por tipo (`aviso-<tipo>` en `~/.local/state/uke/actualizador/`), también los de fallo normal y los de la IA.
- **Reposo:** el timer no despierta la tablet (`WakeSystem` no está puesto) y `Persistent=true` hace la comprobación perdida al despertar.
  Si al despertar aún no hay red, el `check` queda en `sin-red` y programa **un** reintento a los 15 min (`systemd-run --user --on-active=15min`).
  El `run` (y la IA, que va dentro) corre bajo `systemd-inhibit --what=sleep:idle`; el botón de encendido de la uke suspende aunque haya
  inhibidores salvo pacman, así que un reposo a mano a mitad de la IA la corta: `TimeoutStartSec` y el límite de 20 min lo acotan, y al
  volver el estado queda en `error` (sin reintentos a ciegas). **Sin probar con reposo real.**
