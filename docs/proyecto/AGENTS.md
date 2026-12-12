# Omarchy en la Xiaomi Pad 7 «uke» (SM7675, aarch64)

Instrucciones para cualquier sesión de opencode abierta en este directorio.

> **CONEXIÓN (actualizada 26-oct-2026).** Vía por defecto: **Tailscale**, tablet `uke` (100.64.0.3):
> `ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke`. Las claves SSH se rotaron el 22-oct
> (clave de host nueva desde ~22:35, aceptada por el dueño): si ssh avisa de host cambiado, es eso.
> Respaldo: **RNDIS por USB a `192.168.42.129`** (también para fastboot y la consola ACM).
> El proxy HTTP/SOCKS5 de tailscaled escucha en `127.0.0.1:1055` (en la tablet): rbw y los servidores
> del tailnet lo necesitan como `HTTPS_PROXY=http://127.0.0.1:1055`. Ver `capas/2-sistema/red/tailscale/`.
> No uses IPs mDNS ni de LAN: caducan con la red.
>
> **ESTADO DEL APARATO: SOLO `docs/proyecto/ESTADO-VIVO.md` MANDA.** Los pares y kernels citados en este fichero
> o en README son históricos salvo que coincidan con él. A 27-oct el par en la tablet es
> `boot_a` = v8d (`8e31ef81…`) con `dtbo_a` stock (`27e61d21…`), slot `_a`, `Successful 1`;
> rollback a v8c (`75842b16…`) con `build/gates/flash-senemos-v8d-gated.sh --rollback v8c`.
> Las copias de los pares de referencia están en `build/backup-par-bueno/` con shas en
> `build/gates/SHA-BUENOS.txt`. Los scripts `bin/…` citados viven en `herramientas/flash/` (`bin` es un symlink)
> (importados del proyecto hermano el 10-nov-2026).

## Qué es este proyecto

Llevar **Omarchy** (Arch + Hyprland 0.56 + shell Quickshell) a la tablet **uke**, en
x86→aarch64, sobre un kernel propio derivado de mainline 7.2 (`7.2.9-senemos`, «palawan» en el
origen) y arrancando por `boot.img` de Android (slots A/B). pmOS queda como **referencia técnica y red de seguridad**, no como
destino. La vía buena es el repo `edge/aarch64` de Omarchy (148 paquetes, ya incluye
`omarchy-4.0.4-1`); **`stable/aarch64` da 404** para el paquete de escritorio.

**Estado (27-oct-2026):** Omarchy **ya corre en la tablet**: Omarchy 4.0.6, Hyprland 0.56.2 (config
Lua), Quickshell 0.3.2, Qt 6.12, systemd 262.1, kernel propio `7.2.9-senemos` (release `-ouke9`,
imagen v8d, ledger **#679** del proyecto de origen, 27-oct). Apps nativas, shell táctil, cámaras y
suspensión por botón están instalados y probados en la tablet; el detalle, en `docs/proyecto/ESTADO-VIVO.md`.
⚠️ El proyecto de origen `~/proyectos/otro-proyecto` **se retiró el 10-nov-2026** (carpeta
borrada; su historia queda en `docs/ledger/` y en el bundle `_respaldo-borrado-20261110/`). Este
repo es la única copia viva de la tablet; el turno es el de omarchy-uke (ver «Turnos» abajo).

## Mapa de documentos

| Fichero | KB | Contenido |
|---|---|---|
| `docs/base/A-port-omarchy-aarch64.md` | 59 | Qué recompilar/parchear para aarch64; el árbol de Omarchy es agnóstico de arquitectura |
| `docs/base/B-arranque-arch-uke.md` | 95 | initramfs, cmdline `rdinit`, BCB, contador de slots, sin UEFI/Limine |
| `docs/base/C-hyprland-quickshell-aarch64.md` | 64 | Hyprland con API Lua, Quickshell, shell en aarch64, Adreno 732 |
| `docs/base/D-capa-tablet-fallback.md` | 67 | Qué de `texp-*` (Bash/Python + `hyprctl`) funciona sin el shell de Omarchy |
| `docs/base/E-paquetes-aarch64-soc.md` | 42 | `pacman`/AUR en la tablet: kernel, firmware WCN6750 + gen71100, mesa/freedreno, libwacom, qbootctl |
| `docs/base/F-plan-por-fases.md` | 87 | **El plan ejecutable**: F0–F8 con criterio de «hecho» medible, camino crítico, 32 riesgos, 14 decisiones del dueño |
| `docs/base/G-auditoria-documental.md` | 28 | **Índice maestro**: inventario, contradicciones verificadas en vivo, cobertura temática, huecos y los 17 arreglos pendientes (§6) |
| `docs/notas/NOTAS-OMARCHY.md` | — | **Índice de la bitácora**; las entradas viven por meses en `docs/notas/NOTAS-AAAA-MM.md` (lee el mes en curso primero, escribe al final de él) |

Los **7 informes (A–G) están cerrados** y verificados por md5 entre las dos copias. Pendientes
de escribir (huecos declarados por `G`): `H-backup-restauracion-uke.md`,
`I-lapiz-uke.md` (NT36532 → kernel → libinput → libwacom → Hyprland tablet-v2 → app) y la
parte operativa de recuperación fastboot/brick.

**Al empezar una tarea de ejecución, lee `F` primero**: es el plan con el orden y los criterios
de «hecho». **`G` es el índice maestro**: si buscas algo, empieza por ahí. Ojo con `G §3.1`,
que **corrige a `E`** en el punto del repo `edge` vs `stable`.

### Estructura de carpetas (por capas desde el 6-dic-2026)

```
raíz         docs/proyecto/AGENTS.md, README.md, docs/proyecto/ESTADO-VIVO.md, docs/notas/NOTAS-OMARCHY.md, docs/proyecto/OBJETIVOS.md, docs/proyecto/REGLAS.md
capas/       lo que se desarrolla y se despliega, de abajo arriba (cada capa con su README: qué hay, cómo se despliega, estado)
  0-kernel/      config/ · configs-k52/ · trees/ · pokes/ (build, fuera de git) · carga-adsp/ · guardas/
  1-arranque/    arranque/ (bootguard, uke-desktop → greetd) · arranque-slot/ · watchdog/
  2-sistema/     energia/ · red/ · entrada/ · multimedia/ · base/   (bateria, wifi, bt, tactil, lapiz, audio, camaras…)
  3-escritorio/  shell/ (omarchy, uke-omarchy, omamobile-tablet, serpbar-tablet, plugins-tablet)
                 teclado-y-gestos/ (touch-mode, escritorio-tactil, teclado-es, dictado) · fases-t/ (tablet-t1…t5, históricas)
  4-apps/        resto-apps · grayjay · nextcloud-cmd · nextcloud-selectiva · cc-oc-steam · uke-notes-cross
  5-servidores/  PC-PORTATIL/
herramientas/ turno/ (uke-turno) · flash/ (antes bin/: console-cap, fastboot-watch, dtbo-check) · metodo/ · registro/ · sonda/
docs/        base/ (A–G, congelados) · planes/ · dudas/ · informes/<tema>/ · notas/ (bitácora por meses) · ledger/
build/       el taller, sin cambios: bootimg/ · init/ · gates/ (flash-*-gated.sh, repack-*, PRE-REGISTRO-*, SHA-BUENOS.txt)
             backup-par-bueno/ · backup/ · rootfs/ (con la clave uke-arch-root) · pkg/ · stage-escritorio/
android/     capturas y extractos de Android (los binarios del fabricante no se versionan)
archivo/     out/ · logs/ · evidencia/ · revision-bisect/ · capturas/ · registro/ · sonda/
symlinks     deploy/<x> → su sitio en capas/ o herramientas/ (solo compatibilidad: no crees nada en deploy/)
             kernel → capas/0-kernel · bin → herramientas/flash · charge → capas/0-kernel/carga-adsp · out → archivo/out
```

**Dónde va algo nuevo:** por lo que hace, no por cuándo se hizo (criterio en `capas/README.md`). Tabla ruta vieja → nueva
en `capas/README.md`; las NOTAS, el ledger y los informes antiguos citan las rutas viejas y no se reescriben. Para hacer
`git add` usa la ruta nueva: git no añade ficheros a través del symlink `deploy/<x>`. Plan y resultado:
`docs/planes/REORG-CAPAS-20261206.md`.

Los informes de sesión van en `docs/informes/<tema>/` (audio, camaras, pantalla-gpu, tactil-osk,
wifi-bluetooth, bateria-energia, kernel, android, arranque-flash, apps-escritorio, lapiz,
metodo-auditorias, reverse-ingenieria). Las rutas viejas de la reorganización siguen funcionando por
symlink (`out`, `charge`, `build/rootfs/deploy`, `build/kernel-config`…). **Excepción:**
`build/gates/revision` apunta al directorio de temas, así que `build/gates/revision/<nombre>` ya no
resuelve: cita siempre `docs/informes/<tema>/<nombre>`.

## Reglas de trabajo (no negociables)

- **Nunca romper el arranque bueno.** Todo experimento con backup del par, **sha256
  pre-registrado en el ledger ANTES de flashear** y verificación por sha256 de lectura vuelta
  **hasheando al tamaño exacto de la imagen** (anula el pad de ceros de los 96 MB; patrón
  ledger #241).
- **La tablet no está para experimentos destructivos**: hay `misc` BCB en
  `reboot-bootloader`, ext4 con ~880 errores y no carga en fastboot. Antes de tocar nada:
  `e2fsck` en frío + backup + limpiar BCB.
- **Solo lectura** al inspeccionar la tablet. `/dev/ttyACM0`: **un solo lector a la vez**, y en
  modo lectura es **imprescindible** tener uno abierto (si el buffer se llena, los `write()` del
  kernel se bloquean y el cuelgue no se puede ni registrar).
  > **Corrección 1-oct-2026 (decisión del dueño).** Esta regla decía antes "**No leer
  > `/dev/ttyACM0`**", y el 1-oct bloqueó con ella justo cuando la tablet arrancaba sin
  > levantar sshd (el "zombi" #450): **no leer la consola es lo que hace perder el diagnóstico**.
  > La prohibición era una lectura equivocada de su propio motivo: el bloqueo del kernel ocurre
  > al **escribir** sin lector, así que **leer es lo que lo previene**. Queda: **nunca dos lectores
  > a la vez** y nunca dejar la sesión sin lector durante un arranque.
- **Un cambio por ciclo**, con fila pre-registrada en `docs/ledger/FLASH-LEDGER.md`.
- ⚠️ **Semáforo**: ya no hay proyecto hermano. Antes de flashear, comprobar que no hay otra sesión
  viva con la tablet (últimas filas del ledger y `docs/ledger/ESTADO-ACTUAL.md`); un solo
  mecanismo de slot por sesión.
- **Todo hallazgo con URL o con evidencia del dispositivo. Nada de memoria.**
- **Nunca versionar binarios del fabricante** (firmware `.mdt/.bNN/.mbn/.bin`, `.ko`/`.so`/ejecutables de Android, imágenes
  de particiones, ACDB): van a carpetas ignoradas o a `~/backups/`, citados por sha256. El 20-oct-2026 se sacaron 223 que se
  habían colado (copia en `~/backups/uke-vendor-blobs-20261020/`); siguen en el historial antiguo: **no publicar el repo tal cual**.

### Reglas nuevas (aprendidas del 20 al 26-oct-2026)

Cada una con su origen (informe o nota con fecha) para poder verificarla.

1. **Turnos con `uke-turno`, dos recursos.** `herramientas/turno/uke-turno` tiene dos cerrojos:
   `pantalla` (toques, capturas, apps en la sesión gráfica, reinicio de la shell) y `sistema` (pacman,
   insmod/rmmod, servicios del sistema, suspender, medidas de batería). Pide solo el recurso que
   necesitas (`pedir --recurso pantalla|sistema <sesion> "<qué>"`); sin `--recurso` pide los dos y
   bloquea a todos. Un turno de más de 45 min se da por abandonado (`pedir --forzar` lo rompe).
   Leer (cat, journalctl, ps) no necesita turno. Origen: `herramientas/turno/README.md`.
2. **`/etc/pacman.d/uke-hold.conf` manda.** `IgnorePkg`: `linux-aarch64`, `linux-firmware*` (desde el 31-oct mesa y quickshell
   ya no: vienen del repo `[omarchy]` stable, que va antes de `[core]`); el firmware propio va en `NoUpgrade`. **Prohibido** en la tablet: `omarchy-upgrade-to-quattro`,
   `omarchy refresh pacman`, `omarchy-reinstall-pkgs`, `pacman -S` explícito de mesa o del kernel y
   cualquier `-Syu` sin comprobar antes ese fichero. Las 14 migraciones de Omarchy están marcadas como
   hechas **sin ejecutarse**: no pulses «migraciones pendientes». Desde el 31-oct lo hace cumplir el paquete `uke-omarchy`
   (`capas/3-escritorio/shell/uke-omarchy/`): `omarchy update` pasa por `uke-update` (lánzalo como omarchy, nunca como root; `uke-update check`
   solo consulta) y las cuatro órdenes prohibidas se niegan solas. Origen: `docs/informes/metodo-auditorias/PENDIENTES-INDICE-20261022.md`,
   `ESTABILIDAD-REGLAS-20261022.md`, NOTAS 22-oct 02:12 y 02:22.
3. **`setpriv`, no `runuser` en bucle.** `runuser` falla por PAM («manipulation error») cuando se
   llama en bucle o desde un servicio. Usa `setpriv --reuid=… --regid=… --init-groups env HOME=… XDG_RUNTIME_DIR=…`.
   Origen: NOTAS 22-oct 22:55 y 23-oct (`uke-bateria-log`).
4. **No tocar la esquina de Logout.** El panel de batería de serpbar cubre su píldora y en ese panel
   está Logout (Reboot y Shutdown son submenús con «Cancel» primero): en pruebas, nunca tocar esa esquina.
   Origen: `AUDITORIA-TACTIL-20261024.md` («batería: no se toca») y NOTAS 22-oct 22:55 (punto 5).
5. **No volcar rangos de MMIO ni instrumentar SMMU en runtime**: ya era la regla 3 de «método» (abajo);
   se repite aquí porque es la de mayor coste. Solo se instrumenta en el arranque.
6. **No compilar paquetes grandes en la tablet.** Un `makepkg` dejó la tablet al 98 % de CPU con
   1,6 GiB libres (ninja con ~10 `cc1plus` de 300–500 MB, 25-oct 02:12, `RAM-OPTIM-LOGS-20261023.md` §Validación).
   Compila en el PC y copia el paquete por sha256. Excepción ya usada:
   Megapixels 1.8.3 se compiló en la tablet el 22-oct (parches 0001–0007); no repetirla sin motivo.
7. **No dejar `systemd-inhibit … sleep 3600` abiertos.** Un inhibidor de suspensión deja la tablet
   despierta una hora; los trabajos en segundo plano se envuelven en `systemd-inhibit` y se cierran al
   acabar. Origen: NOTAS 23-oct 02:45 (una suspensión de hypridle cortó un trabajo sin SSH abierto).
8. **Probar en la tablet, no en el PC.** Toques, apps, temas y UI se prueban en la uke con turno
   `pantalla`; el PC sirve para compilar y analizar. Origen: NOTAS 25-oct («verificado en la tablet, no en el PC»).
9. **Clics sintéticos: la ventana activa debe ser la app.** Antes de cada toque uinput, comprueba con
   `hyprctl` que la ventana activa es la que quieres; un toque puede caer en otra app (un toque cerró
   Firefox el 24-oct). Origen: NOTAS 24-oct 01:15.
10. **El home de `omarchy` nunca es `root:root`.** No copies como root dentro del HOME (un `cp -a` dejó
    `~` como root el 26-oct). Comprobación: `find /home/omarchy -user root` debe dar 0. Origen: NOTAS 22-oct y 26-oct.
11. **Nunca interpolar listas de rutas en un `ssh` desde zsh.** zsh manda los saltos de línea y el
    comando se ejecuta a trozos: pasa la lista como un único argumento o un fichero. Origen: memoria
    del proyecto «zsh + ssh + listas».
12. **El usuario se llama `USUARIO-uke` desde el 31-oct-2026** (uid 1001, home sigue en `/home/omarchy`). `omarchy` queda como
    **alias bloqueado del mismo uid** (segunda línea en passwd/group/shadow) para que los scripts que usan el nombre sigan
    funcionando; `getpwuid(1001)` = `USUARIO-uke`. Lo que compara el **nombre** (sudoers, reglas de polkit, autologin de greetd en `/etc/greetd/config.toml`; sddm hasta Omarchy 4.6.0, 5-dic-2026)
    tiene que aceptar `USUARIO-uke` (o usar `#1001` en sudoers). Origen: NOTAS 31-oct «renombrar usuario».

### Reglas de método pagadas por el proyecto hermano (añadidas 27-sep-2026)

Estas costaron ciclos reales en el proyecto hermano `ubuntu-permanente` (retirado el 10-nov-2026;
las lecciones siguen en `docs/ledger/LECCIONES.md`). **No las repitas.** Cada una con su
origen para que puedas verificarla:

1. **Gate `fdtoverlay` antes de flashear cualquier `dtbo`**: `fdtoverlay -i <base.dtb> -o <merged>
   <overlay.dtbo>` en verde, y `herramientas/flash/uke-dtbo-check.py`. Un overlay con un phandle por etiqueta o un
   `__local_fixups__` colgado wedgea el arranque (LECCIONES.md ronda 35.7/36.2).
2. **`dmesg -n 7` antes de cualquier evidencia de KERN_INFO**: los `UKE-CM3DBG` son nivel 6 y
   desaparecen con el nivel por defecto. Sin esto se concluye «no hay evidencia» en vez de «fallo».
3. **Nunca instrumentar SMMU en runtime, nunca volcar rangos de registros de MMIO/regmap**:
   cuelga la tablet (LECCIONES.md ronda 33). Instrumentar solo en el arranque.
4. **Doble captura obligatoria antes de declarar algo ausente**: consola ACM **y**
   `ssh … 'dmesg -w' > fichero`. La consola a 115200 **pierde la cola de líneas** cuando el reset la
   corta, y eso ya produjo un «sin errores» falso (ledger #428 → #429).
5. **`sync` antes de `sysrq-b`/`reboot`**; `/tmp` es tmpfs (las imágenes van a `/root`); prohibido
   `reboot -f` y `systemctl reboot` sin sync.
6. **Builds siempre desprendidos** (`setsid nohup … &`) y con `env MAKE=/usr/bin/make` / `ARCH=`
   explícitos: en primer plano el `make` es un **no-op silencioso** y un build «OK» vacío es
   indistinguible.
7. **`fastboot boot` usa el `dtbo` del slot activo** (REFUTADO R-12): un fallo estéril se leerá
   como «el kernel no arranca». Y su techo real (~64 MiB) no tiene fuente primaria.
8. **Cambios de runtime en la tablet NO persisten** tras reinicio salvo que hornees en la imagen
   (el rootfs es ext4 persistente, pero los cambios en `/etc` los revierte el arranque si el
   sistema los regenera; y los módulos en `extra/` sí sobreviven).
9. **Cuidado con scripts que borran cosas y no las restauran** (`uke-wifi-trace.sh:46` borra la
   blacklist de ath11k y no la vuelve a poner ⇒ el módulo se autocarga por modalias y **gasta
   reintentos de slot**; pasó en la ronda 10, ledger #441).
10. **Identificar `/dev/sdX` por contenido, no por letra**; gates `[ -f ]` y de magia de partición
    antes de cualquier `dd` (REFUTADO R-49: `dd if=<un directorio>` escribe basura).
11. **Antes de hipotetizar, lee `REFUTADO.md` y `LECCIONES.md`** del proyecto hermano: ya hay ~56
    refutaciones y 37+ rondas. **Techo de 3 ciclos por hipótesis**: al tercero sin movimiento en
    `dmesg`, la hipótesis se anota como refutada, no se intenta un cuarto flash.

### Presupuesto de operación (gate por ciclo, añadido 27-sep-2026)

Un ciclo **no** es gratis. Antes de la primera escritura de cada sesión, y en la fila del ledger:

- **Batería**: `fastboot getvar battery-voltage` ≥ **3700 mV** para flashear; con el display
  experimental, **cargador de pared** (en fastboot no carga); registrar mV inicial y final.
- **Slots**: leer y registrar `fastboot getvar all` (los 4 `slot-retry-count`) antes y después;
  **≤ 2 escrituras por día**; si `slot-retry-count:b` < 3, ese día solo lectura.
- **Consola**: `herramientas/flash/uke-console-cap.sh` armado **antes** del flash + el vigía
  `herramientas/flash/uke-fastboot-watch.sh` apuntando al par vigente (`boot_a` v8d + dtbo stock), con
  `touch /tmp/uke-fastboot-watch.pause` mientras flashes y `rm -f` al terminar. (`/tmp` es tmpfs: el
  pausa vale; las imágenes van a `/root`.)
- **Red de recuperación**: el watchdog del `s229` (R-42) **no consta arreglado** en ningún fichero
  del proyecto ⇒ un cuelgue del CM3 exige reset físico. **No cuentes con recuperación automática.**

## Protocolo de notas (obligatorio)

Este proyecto no guarda memoria entre sesiones; el knowledge vive en los ficheros. Al
**empezar** una tarea: lee `docs/proyecto/ESTADO-VIVO.md`, las últimas entradas de `docs/notas/NOTAS-AAAA-MM.md` (el mes en curso; índice en `docs/notas/NOTAS-OMARCHY.md`) y el informe(s) implicado(s)
antes de proponer nada. Al **terminar**:

1. **Commit**. Todo cambio va con commit y mensaje que diga qué se corrigió y con qué
   evidencia. El repo se inicializó el 27-sep-2026 y **esta carpeta es la única copia**: no
   hay taller remoto ni sincronización por `md5sum` entre máquinas (G §5.2 queda obsoleto).
2. Actualiza `docs/proyecto/ESTADO-VIVO.md` (una página: par vigente, slot, mV, última entrada de
   `docs/ledger/FLASH-LEDGER.md`, próximos 3 pasos). Es el **único fichero que se edita a menudo**.
3. Añade una entrada fechada **al final de `docs/notas/NOTAS-AAAA-MM.md`** (el mes en curso, no en el índice) con: qué se hizo, qué se comprobó
   (comando + salida o URL), qué quedó pendiente.
4. Si el hallazgo contradice algo escrito en un informe `A`–`G`, **corrige el informe** y
   anótalo en la bitácora; no lo dejes solo en el chat. Los arreglos que `G §6` dejó
   pendientes se marcan como aplicados **en el propio `G §6`** (o se añade una sección
   «arreglos aplicados»). **Aplicados a 27-sep-2026: 1–11, 14.**
5. Si algo es hipótesis no verificada, márcalo como tal en la entrada.
6. **Toda afirmación externa lleva fecha de medición.** Lo que no se re-mida en 14 días pasa
   a «caducado». Esto habría evitado el error de `E` (cita de terceros de ago-2026 dada por
   buena el 26-sep).

### Informes A–G: congelados

Desde el 27-sep-2026 los informes `A`–`G` son **material de referencia, no documentos vivos**.
No se editan para añadir hallazgos: se corrigen **solo** erratas factuales (con commit que
cite la evidencia) o se anota la corrección en `docs/notas/NOTAS-OMARCHY.md` y en el propio informe con
un aviso al principio. El estado que manda es `docs/proyecto/ESTADO-VIVO.md` + `F` (que es lo ejecutable).

## Contexto externo (no está aquí)

- **Todo vive en esta carpeta.** No hay taller de investigación remoto, ni segunda copia, ni
  sincronización entre máquinas: se trabaja y se versiona aquí con git.
- ⚠️ **Documentación base heredada: NO disponible.** Los informes A–G citan `tablet-lapiz-2026/`
  (portabilidad, lápiz, escritorios, distros ARM, dotfiles de Omarchy), pero **esa carpeta no existe
  en esta máquina** (comprobado 27-sep-2026). No cuentes con ella: lo que hay es `docs/ledger/`
  (lo importado del proyecto hermano, retirado el 10-nov-2026).
- Historia de la tablet en esta máquina: `docs/ledger/` (ledger, estado y lecciones importados del
  proyecto hermano) y `~/proyectos/otro-proyecto/` (archivo de intentos de arranque).
- Rama de GPU/SMMU: `~/trabajo/`.
