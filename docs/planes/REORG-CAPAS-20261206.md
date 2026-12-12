# Reorganización por capas (6-dic-2026) — propuesta, fase 1

> **Estado: PROPUESTA. No se ha movido nada.** La fase 2 (mover) espera el visto bueno del dueño, dado
> cuando estén paradas las sesiones que escriben en `deploy/` esta noche (Navidrome widget,
> Actualizador, Koi). Inventario medido en el PC el 6-dic-2026 ~04:10 sobre el commit `721f4bdc`.

Petición del dueño: «organizar todo el proyecto de la tablet por carpetas … desde el trabajo de kernels y
el boot a la capa de software, la capa de la shell, la capa de aplicaciones… todo eso separado, bien
documentado y organizado».

## 1. Qué hay hoy (inventario)

| Raíz | Qué es | Ficheros en git | Tamaño | Lo citan |
|---|---|---:|---:|---|
| `deploy/` | **55 carpetas planas** mezclando kernel, arranque, drivers, shell, apps, servidor y herramientas | ~1 900 | ~720 MB (633 MB son `camaras/`) | 29 scripts por `$R/deploy/…`, 29 ficheros citan `deploy/turno/uke-turno`, la unidad de usuario `uke-sonda.service` del PC, ~110 informes |
| `kernel/` | `config/`, `configs-k52/`, `trees/` (versionados) y `pokes/` (árbol de build, 7,3 GB, ignorado) | 193 | 7,4 GB | **101 scripts** (`build/gates/build-k*.sh` sobre todo) por `$R/kernel/…`, 240 docs |
| `build/` | Taller: `bootimg/` (1,4 GB), `gates/` (539 ficheros), `rootfs/` (clave SSH), `init/`, `pkg/`, `slot/`, `backup*/`, `stage-escritorio/` | 1 372 | ~3,8 GB | **667 líneas** `$R/build/…` (la clave `build/rootfs/uke-arch-root` la usan ~140 scripts) |
| `android/` | Capturas y extractos de Android (referencia del fabricante) | 873 | 919 MB | 11 scripts, 108 docs |
| `archivo/` | `out/`, `logs/`, `evidencia/`, `capturas/`, `registro/`, `sonda/`, `consola/`, `revision-bisect/` | ~330 | ~750 MB | 63 scripts, 167 docs |
| `bin/` | 3 herramientas de flash: `uke-console-cap.sh`, `uke-fastboot-watch.sh`, `uke-dtbo-check.py` | 3 | — | 4 scripts, 43 docs (AGENTS: «Presupuesto de operación») |
| `docs/` | `base/` (A–G congelados), `informes/<tema>/` (14 temas), `notas/`, `planes/`, `dudas/`, `ledger/`, `diseno/` | ~1 600 | — | — |
| raíz | `docs/proyecto/AGENTS.md README.md docs/proyecto/ESTADO-VIVO.md docs/notas/NOTAS-OMARCHY.md docs/proyecto/OBJETIVOS.md docs/proyecto/REGLAS.md` | | | |
| symlinks | `out → archivo/out`, `charge → deploy/carga-adsp`, `build/rootfs/deploy → ../../deploy`, `build/{kernel-config,kernel-configs-k52,kernel-pokes,linux-*,android,vendor-re,logs,evidencia}`, `build/gates/revision → ../../docs/informes` | | | |
| basura | `-h-analisis/` y `revision/`: **vacías**, sin seguimiento (restos de un `mkdir` con mal argumento) | 0 | 0 | nadie |

**Diagnóstico:** `docs/`, `build/`, `archivo/` y `kernel/` ya se ordenaron el 26-oct (commit `3928aa8`) y
están bien. El desorden real está en **`deploy/`**: 55 hermanas sin capa, con nombres por fecha o por
tarea (`tablet-t1`…`tablet-t5`, `touch-mode`, `carga` vs `carga-adsp`, cuatro `wifi*`).

## 2. Propuesta

### 2.1 Decisiones de diseño

1. **Las capas son para lo que se despliega o se desarrolla** (`deploy/` + `kernel/`). Nueva raíz `capas/`.
2. **`build/` no se mueve.** Es el taller (salidas, gates de flash, backups del par bueno) y lo citan 667
   líneas de scripts históricos; el README de `capas/0-kernel` y `capas/1-arranque` lo indexan.
   Tampoco se mueven `android/` (referencia del fabricante), `archivo/` ni `docs/`.
3. **`kernel/` sí entra en la capa 0**, con symlink `kernel → capas/0-kernel` en la raíz: los 101 scripts
   que dicen `$R/kernel/config/…` siguen funcionando sin tocarlos (patrón del 26-oct).
4. **Los nombres de las carpetas-componente NO cambian** (solo su padre). Así un `deploy.sh` sigue
   llamándose igual, el historial (`git log --follow`) se sigue y los informes se entienden.
   Renombrar `tablet-t1…t5`/`touch-mode` sería una segunda reforma: la dejo como opción (§8).
5. **Dentro de cada capa, plano** (`capas/2-sistema/wifi`, no `capas/2-sistema/red/wifi`): los cruces
   relativos entre vecinas (`$HERE/../bateria`, `$HERE/../tactil`, `$HERE/../touch-mode`) se quedan en la
   misma capa y siguen valiendo. El README de cada capa agrupa por tema en una tabla.
6. **`deploy/` queda como carpeta de compatibilidad**: 55 symlinks versionados
   `deploy/<viejo> → ../capas/<N-capa>/<viejo>` + un `deploy/README.md` que lo explica. Con eso no se
   rompe nada que diga `deploy/turno/uke-turno`, `$R/deploy/carga-adsp`, `build/rootfs/deploy/…` ni la
   unidad `uke-sonda.service` del PC. Los symlinks se pueden retirar más adelante, cuando un `git grep`
   diga que nadie vivo los usa.
7. **Herramientas transversales fuera de las capas**: `herramientas/` (turnos, método, registro largo,
   sonda del PC y las 3 de flash de `bin/`), con symlink `bin → herramientas/flash`.

### 2.2 Árbol propuesto

```
capas/
  README.md                 mapa de capas, cómo se despliega cada una, quién manda (ESTADO-VIVO)
  0-kernel/                 kernel propio, módulos fuera de árbol de arranque, firmware de bajo nivel, dtbo
    README.md               qué kernel/dtbo está en la tablet (remite a ESTADO-VIVO y build/gates/SHA-BUENOS.txt)
    config/ configs-k52/ trees/ pokes/   (= antiguo kernel/; pokes sigue ignorado)
    carga-adsp/             firmware ADSP, mods palawan, mkdtbo-s28x, pre-registros (era charge →)
    guardas/                modprobe.d: guarda del kernel senemos
  1-arranque/               boot.img, initramfs, slots A/B, del kernel a greetd/escritorio
    README.md               indexa build/bootimg, build/init, build/slot, build/gates (flash-*-gated.sh)
    arranque/               uke-bootguard, uke-desktop.service, /etc/uke/no-*
    arranque-slot/          uke-boot-ok.service (marca el slot Successful)
    watchdog/               systemd watchdog
  2-sistema/                servicios y drivers en espacio de usuario: energía, red, E/S, multimedia
    README.md               tabla por tema (energía · red · entrada · multimedia · sistema)
    bateria/ carga/ suspension/ tapa/ termico/ brillo-dual/          energía
    wifi/ wifi-omarchy/ wifi-qr/ wifi-regdom/ bt/ bt-lapiz-reintentos/ tailscale/   red
    tactil/ lapiz/ autorotacion/                                     entrada
    audio/ camaras/                                                  multimedia
    hora/ limites/ optimizacion/ pulido-sistema/ rendimiento/ syu-qt612/ llavero/   sistema
  3-escritorio/             Hyprland, shell (Omarchy/omamobile/serpbar), capa táctil, parches de Omarchy
    README.md               orden: omarchy → uke-omarchy → omamobile-tablet → (serpbar NO pisar) → táctil
    omarchy/                instalación base del escritorio (stage-escritorio + manifest)
    uke-omarchy/            paquete de parches + actualizador
    omamobile-tablet/       UX móvil activa (incluye widgets/: uke.koi, navidrome…)
    serpbar-tablet/         barra serpbar (no redesplegar sobre omamobile)
    plugins-tablet/ escritorio-tactil/ touch-mode/ teclado-es/ dictado/
    tablet-t1/ tablet-t2-rotacion/ tablet-t3-osk/ tablet-t4-gestos/ tablet-t5/   (fases T1–T5, históricas)
  4-apps/                   apps propias y de terceros en la tablet
    README.md
    resto-apps/ grayjay/ nextcloud-cmd/ nextcloud-selectiva/ cc-oc-steam/ uke-notes-cross/
  5-servidores/             lo que vive fuera de la tablet pero le da servicio
    README.md
    PC-PORTATIL/               drop-ins de Docker/Tailscale (Navidrome, SoulSync)
herramientas/
  README.md
  flash/                    = antiguo bin/ (uke-console-cap.sh, uke-fastboot-watch.sh, uke-dtbo-check.py)
  turno/ metodo/ registro/ sonda/
deploy/                     SOLO compatibilidad: 55 symlinks + README «esto se mudó a capas/»
build/  android/  archivo/  docs/          sin cambios
kernel → capas/0-kernel     bin → herramientas/flash     charge → capas/0-kernel/carga-adsp     out → archivo/out
```

Criterio de frontera usado: **0** = lo que va dentro del kernel o se carga antes de que haya rootfs útil
(firmware, dtbo, modprobe de seguridad); **1** = lo que decide si arranca y hasta dónde (slot, guardas de
bucle, levantar el escritorio); **2** = servicios y drivers de usuario que no son la interfaz;
**3** = todo lo que se ve y se toca en la sesión gráfica; **4** = apps; **5** = otras máquinas.
Casos discutibles, con el porqué: `carga` va en 2 (servicio de usuario del stack de carga; los módulos y
firmware están en `0-kernel/carga-adsp`); `dictado` en 3 (sirve al teclado en pantalla); `llavero` en 2
(servicio de sesión que usan varias apps, no solo Nextcloud); `lapiz`/`tactil` en 2 (demonios y módulos;
la parte de gestos de la shell está en `3-escritorio/touch-mode`).

## 3. Tabla ruta vieja → ruta nueva

| Ruta vieja | Ruta nueva | Notas |
|---|---|---|
| `kernel/config/` | `capas/0-kernel/config/` | symlink raíz `kernel` |
| `kernel/configs-k52/` | `capas/0-kernel/configs-k52/` | |
| `kernel/trees/` | `capas/0-kernel/trees/` | |
| `kernel/pokes/` (ignorado, 7,3 GB) | `capas/0-kernel/pokes/` | se mueve con el directorio (mismo FS: rename, sin copiar) |
| `deploy/carga-adsp/` | `capas/0-kernel/carga-adsp/` | symlink `charge` reapuntado |
| `deploy/guardas/` | `capas/0-kernel/guardas/` | |
| `deploy/arranque/` | `capas/1-arranque/arranque/` | |
| `deploy/arranque-slot/` | `capas/1-arranque/arranque-slot/` | |
| `deploy/watchdog/` | `capas/1-arranque/watchdog/` | |
| `deploy/bateria/` | `capas/2-sistema/bateria/` | la citan `suspension/`, `optimizacion/` (misma capa) |
| `deploy/carga/` | `capas/2-sistema/carga/` | |
| `deploy/suspension/` | `capas/2-sistema/suspension/` | la cita `wifi-omarchy/` (misma capa) |
| `deploy/tapa/` | `capas/2-sistema/tapa/` | |
| `deploy/termico/` | `capas/2-sistema/termico/` | |
| `deploy/brillo-dual/` | `capas/2-sistema/brillo-dual/` | |
| `deploy/wifi/` | `capas/2-sistema/wifi/` | firmware ignorado dentro (`root/usr/lib/firmware/`) |
| `deploy/wifi-omarchy/` | `capas/2-sistema/wifi-omarchy/` | |
| `deploy/wifi-qr/` | `capas/2-sistema/wifi-qr/` | |
| `deploy/wifi-regdom/` | `capas/2-sistema/wifi-regdom/` | |
| `deploy/bt/` | `capas/2-sistema/bt/` | |
| `deploy/bt-lapiz-reintentos/` | `capas/2-sistema/bt-lapiz-reintentos/` | |
| `deploy/tailscale/` | `capas/2-sistema/tailscale/` | |
| `deploy/tactil/` | `capas/2-sistema/tactil/` | la cita `lapiz/` (misma capa) |
| `deploy/lapiz/` | `capas/2-sistema/lapiz/` | `analisis-pellizco/` cita `touch-mode` (capa 3): reescribir 1 línea |
| `deploy/autorotacion/` | `capas/2-sistema/autorotacion/` | |
| `deploy/audio/` | `capas/2-sistema/audio/` | |
| `deploy/camaras/` | `capas/2-sistema/camaras/` | 633 MB; `out/*.raw` ignorados se mueven con la carpeta |
| `deploy/hora/` | `capas/2-sistema/hora/` | |
| `deploy/limites/` | `capas/2-sistema/limites/` | |
| `deploy/optimizacion/` | `capas/2-sistema/optimizacion/` | |
| `deploy/pulido-sistema/` | `capas/2-sistema/pulido-sistema/` | |
| `deploy/rendimiento/` | `capas/2-sistema/rendimiento/` | |
| `deploy/syu-qt612/` | `capas/2-sistema/syu-qt612/` | lo cita un mensaje de `uke-omarchy/lib/update-bin/omarchy-migrate` |
| `deploy/llavero/` | `capas/2-sistema/llavero/` | |
| `deploy/omarchy/` | `capas/3-escritorio/omarchy/` | `out/` ignorado |
| `deploy/uke-omarchy/` | `capas/3-escritorio/uke-omarchy/` | **sesión Actualizador escribiendo** |
| `deploy/omamobile-tablet/` | `capas/3-escritorio/omamobile-tablet/` | **sesiones Navidrome y Koi escribiendo**; `uke.koi/diseno/c/*.py` cuentan 6 `../` hasta `docs/`: reescribir |
| `deploy/serpbar-tablet/` | `capas/3-escritorio/serpbar-tablet/` | **cambios sin commit de otra sesión**: se mueven tal cual, sin commitearlos |
| `deploy/plugins-tablet/` | `capas/3-escritorio/plugins-tablet/` | |
| `deploy/escritorio-tactil/` | `capas/3-escritorio/escritorio-tactil/` | cita `touch-mode` (misma capa) y `turno` (otra): reescribir `con-turno.sh` |
| `deploy/touch-mode/` | `capas/3-escritorio/touch-mode/` | |
| `deploy/teclado-es/` | `capas/3-escritorio/teclado-es/` | |
| `deploy/dictado/` | `capas/3-escritorio/dictado/` | |
| `deploy/tablet-t1/` | `capas/3-escritorio/tablet-t1/` | |
| `deploy/tablet-t2-rotacion/` | `capas/3-escritorio/tablet-t2-rotacion/` | |
| `deploy/tablet-t3-osk/` | `capas/3-escritorio/tablet-t3-osk/` | |
| `deploy/tablet-t4-gestos/` | `capas/3-escritorio/tablet-t4-gestos/` | |
| `deploy/tablet-t5/` | `capas/3-escritorio/tablet-t5/` | |
| `deploy/resto-apps/` | `capas/4-apps/resto-apps/` | |
| `deploy/grayjay/` | `capas/4-apps/grayjay/` | |
| `deploy/nextcloud-cmd/` | `capas/4-apps/nextcloud-cmd/` | |
| `deploy/nextcloud-selectiva/` | `capas/4-apps/nextcloud-selectiva/` | |
| `deploy/cc-oc-steam/` | `capas/4-apps/cc-oc-steam/` | |
| `deploy/uke-notes-cross/` | `capas/4-apps/uke-notes-cross/` | |
| `deploy/PC-PORTATIL/` | `capas/5-servidores/PC-PORTATIL/` | |
| `deploy/turno/` | `herramientas/turno/` | 29 ficheros citan `deploy/turno/uke-turno`: cubiertos por el symlink |
| `deploy/metodo/` | `herramientas/metodo/` | |
| `deploy/registro/` | `herramientas/registro/` | escribe en `archivo/registro/` (sin cambios) |
| `deploy/sonda/` | `herramientas/sonda/` | **la ejecuta `~/.config/systemd/user/uke-sonda.service` del PC** (activa): ver §5 |
| `bin/` | `herramientas/flash/` | symlink raíz `bin` |
| `-h-analisis/`, `revision/` | (se borran) | carpetas vacías sin seguimiento; `rmdir`, no `rm -r` |

Sin cambios: `build/` (y sus symlinks internos, que se reapuntan solo si apuntan a `kernel/` o `deploy/`:
`build/kernel-config`, `build/kernel-configs-k52`, `build/kernel-pokes`, `build/linux-*` siguen valiendo
por el symlink `kernel`; `build/rootfs/deploy` sigue valiendo por la carpeta de compatibilidad),
`android/`, `archivo/`, `docs/`, `out`.

## 4. Referencias que hay que reescribir (medido con `git grep` el 6-dic)

**Se rompen si no se tocan (rutas relativas que cruzan de capa o salen a la raíz):**

| Fichero (ruta vieja) | Qué cita | Arreglo |
|---|---|---|
| `deploy/omamobile-tablet/widgets/uke.koi/diseno/c/{agua,niebla,var-asagi,var-bekko}.py` | `AQUI + 6×"../" + docs/planes/koi-ab/c` | usar `git rev-parse --show-toplevel` o 7×`../` |
| `deploy/lapiz/analisis-pellizco/gestures-harness.py` | `../../touch-mode/uke-gestures.py` | `../../../3-escritorio/touch-mode/…` |
| `deploy/escritorio-tactil/con-turno.sh` | `$HERE/../turno/…` | `$R/herramientas/turno/uke-turno` |
| `.gitignore` | 20 reglas con `deploy/…` y `kernel/pokes/` | **crítico**: si no se reescriben, quedan sin ignorar firmware (`wifi/root/usr/lib/firmware/`, `carga-adsp/firmware/*.mdt|*.bNN`), `.raw` de cámaras, objetos de `tapa/module/` y el árbol `pokes/` (7,3 GB) ⇒ un `git add -A` los metería. Reescribir **en el mismo commit** que cada movimiento |

Los cruces entre vecinas que se quedan en la misma capa **no** se tocan: `escritorio-tactil → touch-mode`,
`lapiz → tactil`, `suspension → bateria|tapa`, `optimizacion/medidas → bateria`, `wifi-omarchy → suspension`.

**No se rompen (cubiertos por symlinks), pero se reescriben en los vivos para que el symlink se pueda
retirar algún día:** 29 scripts con `$R/deploy/<x>` (20 a `carga-adsp`, 6 a `turno`, 5 `lapiz`, 5
`arranque`…), los 29 con `deploy/turno/uke-turno`, `build/rootfs/mk-rootfs-l76.sh` (`$R/deploy/carga-adsp`).
Los 101 scripts con `$R/kernel/…` son casi todos `build/gates/build-k*.sh` **históricos**: no se tocan.

**Scripts que se resuelven solos:** la mayoría (`HERE=$(cd "$(dirname "$0")" && pwd)` y
`R=$(git … rev-parse --show-toplevel)`) no dependen de su profundidad. `herramientas/sonda/uke-sonda`
usa `readlink -f "$0"/../..` = raíz, igual que antes (misma profundidad).

**Docs vivos a reescribir:** `docs/proyecto/AGENTS.md` (Estructura de carpetas, 5 rutas `deploy/`, `bin/…`, regla 1),
`README.md` (1), `docs/proyecto/ESTADO-VIVO.md` (14), `docs/notas/NOTAS-OMARCHY.md` (índice), `build/README.md` (añadir puntero),
los `README.md` de cada componente que citen rutas de otros, los planes vivos de esta noche
(`docs/planes/PLAN-*-20261206.md`). **No** se reescriben: `docs/notas/NOTAS-2026-*.md`,
`docs/ledger/`, `docs/base/` (congelados) ni los informes cerrados de `docs/informes/` (~110 menciones):
para ellos va la tabla de equivalencias de §3, copiada en `capas/README.md` y en `deploy/README.md`.

## 5. Qué se rompe fuera del repo

- **En la tablet: nada funcional.** Lo instalado desde el repo solo guarda rutas del repo **en comentarios**
  («Instalado por deploy/arranque/deploy.sh», `/etc/uke/LEEME`, `uke-suspender`, `50-uke-power.rules`,
  `uke-resume-stamp`, `10-uke-usb0.conf`, `QuickSettings.qml`, `omamobile-voice`, `uke-carga-verify.sh`).
  Ningún servicio ni script de la tablet lee el repo. Los comentarios se arreglan solos en el siguiente
  despliegue de cada componente (no hace falta tocar la tablet esta noche). El mensaje de
  `omarchy-migrate` (`deploy/syu-qt612/README.md`) sigue siendo verdad gracias al symlink.
- **En el PC:** `~/.config/systemd/user/uke-sonda.service` → `ExecStart=%h/proyectos/otro-proyecto/omarchy-uke/deploy/sonda/uke-sonda`
  (activa ahora). Sigue funcionando por el symlink; en la fase 2 se cambia a `herramientas/sonda/uke-sonda`
  con `systemctl --user daemon-reload && systemctl --user restart uke-sonda` (es del PC, no de la tablet).
  No hay más referencias en `~/.local/bin`, `~/.config/systemd`, la memoria del proyecto ni crontab
  (comprobado con `grep -r`).
- **Otras sesiones:** cualquier sesión que tenga en contexto `deploy/omamobile-tablet/…` o
  `deploy/uke-omarchy/…` seguirá funcionando (symlinks), pero **si una sesión escribe mientras se mueve,
  sus ficheros acaban en la ruta equivocada o en conflicto**: por eso la fase 2 espera a que paren.

## 6. Plan de la fase 2 (cuando el dueño dé el visto bueno)

Sin `stash`, `reset` ni cambios de rama; los cambios sin commit de otras sesiones (`serpbar-tablet/`,
`uke-omarchy/`, `omamobile-tablet/paquete/…/Bar.qml`) y los ficheros sin seguimiento viajan con su carpeta
**sin commitearlos** (se prueba antes en un repo de prácticas que `git mv` de un directorio arrastra lo
sin seguimiento/ignorado y conserva lo modificado como modificado; si no, `mv` + `git add -u` solo de
las rutas movidas).

1. Prueba de `git mv` en `scratchpad` (directorio con fichero modificado, sin seguimiento e ignorado).
2. Commit «capas: esqueleto» — `capas/*/README.md`, `herramientas/README.md`, `capas/README.md` con la tabla.
3. Un commit por capa (0, 1, 2, 3, 4, 5, herramientas): `git mv`, symlink de compatibilidad en `deploy/`
   y reescritura de `.gitignore` de esa capa, más los arreglos de §4 que le toquen. Tras cada uno:
   `git status --ignored` de las rutas movidas para confirmar que ningún binario sale como «nuevo».
4. Commit «rutas vivas» — docs/proyecto/AGENTS.md, README.md, docs/proyecto/ESTADO-VIVO.md, docs/notas/NOTAS-OMARCHY.md, build/README.md,
   planes de la noche, `$R/deploy/…` y `deploy/turno/uke-turno` en scripts vivos.
5. `rmdir -- -h-analisis revision`; reapuntar `charge`; `uke-sonda.service` del PC.
6. Comprobaciones (abajo) + entrada en `docs/notas/NOTAS-2026-12.md` + informe final
   `docs/informes/metodo-auditorias/REORG-CAPAS-RESULTADO-20261206.md`.

**Comprobaciones:**
- `bash -n` de todos los `*.sh` y de los scripts con `#!/bin/bash` bajo `capas/` y `herramientas/`
  (antes y después: misma lista de fallos, idealmente ninguno).
- `python3 -m py_compile` de los `*.py` versionados movidos.
- Los modos de solo-PC que existan: `deploy.sh check` (touch-mode, escritorio-tactil, optimizacion,
  plugins-tablet…), `deploy.sh pc` (carga), `deploy.sh` sin `--go` (wifi, arranque), `test/` de
  `uke-omarchy`, `test.js` de `uke.koi`, `carga/tests/offline-test.sh`, `arranque/test-bootguard.sh`.
  Se corren **antes** de mover para tener la línea base (alguno puede fallar ya hoy), y después.
- `find -xtype l` para symlinks rotos y `git grep -nE '\$R/deploy/|deploy/turno'` para lo que quede.

## 7. Estimación

Unos 8–10 commits; ~1 h. Ningún fichero cambia de contenido salvo los de §4 y los docs vivos. Nada pasa
por la tablet.

## 8. Preguntas para el dueño (no bloquean la fase 2: hay respuesta por defecto)

1. **Nombres:** ¿`capas/0-kernel … 5-servidores` + `herramientas/` te valen? (por defecto: sí).
2. **Subcarpetas en `2-sistema`** (`energia/ red/ entrada/ multimedia/`): más bonito, pero rompe 5 cruces
   relativos más. Por defecto: **plano** con la tabla por tema en el README.
3. **Renombrar las fases T** (`tablet-t1`→`tamanos-dedo`, `tablet-t2-rotacion`→`rotacion-manual`,
   `tablet-t3-osk`→`osk-squeekboard`, `tablet-t4-gestos`→`gestos-borde`, `tablet-t5`→`lanzador-tactil`,
   `touch-mode`→`teclado-gestos`) o archivarlas en `archivo/fases-t/` si ya no se despliegan. Por defecto:
   **no**, en otra pasada.
4. **`deploy/` de compatibilidad:** ¿retirarlo dentro de un mes si `git grep` dice que nadie vivo lo usa?

## 9. Ensayo completo (6-dic, ~13:30) — listo para la fase 2

Hecho con `docs/planes/reorg-capas/mover.py` sobre un clon (`~/.cache/reorg-ensayo`) con los cambios sin commit de las
otras sesiones, sus ficheros sin seguimiento y los ignorados de `deploy/` (enlaces duros). Decisiones del dueño aplicadas:
subáreas en `2-sistema` (`energia red entrada multimedia base`) y, por la misma regla (>10 carpetas), en `3-escritorio`
(`shell teclado-y-gestos fases-t`); `tablet-t1…t5` con su nombre, explicadas en el README de la capa.

Orden: `linea-base esqueleto 0 1 2 3 4 5 h relativas licencias rutas final verificar` (13 commits). Resultado:
- 0 fallos de sintaxis antes y después (bash -n de 320→329 scripts, ast de 186→191 .py: los de más son de `kernel/`, que
  ahora entran en el barrido). 0 symlinks rotos. Ningún ignorado salió como nuevo.
- Comprobaciones de solo-PC (ssh/scp bloqueados): iguales antes y después, salvo `omarchy check`, que en el clon falla solo
  por la clave SSH (ignorada, no está en el clon); con la clave del repo real pasa.
- Los cambios sin commit de otras sesiones viajan con su carpeta y no entran en ningún commit; `rutas` no los toca (avisa).

Lo que el ensayo obligó a cambiar en el guion:
1. `relativas` exigía solo el primer tramo: reescribía un enlace de upstream (`../../../docs/RELEASES.md`). Ahora exige la ruta entera.
2. `rutas` tocaba material de build (`pokes/`, `trees/`) e históricos (`PRE-REGISTRO-*`, informes): ahora solo READMEs y,
   fuera de ellos, rutas del repo con prefijo (`$R/…`, `omarchy-uke/…`). Los comentarios de ficheros que se instalan en la
   tablet no se cambian: cambiarlos rompía `deploy/arranque check` (MANIFEST.sha256) y haría saltar los `comprobar`.
   Nunca toca un fichero fijado en un `MANIFEST.sha256`.
3. **Hallazgo:** la reorganización del 26-oct (`4647f2a3`, sed `charge` → `deploy/carga-adsp`) estropeó 10 textos de licencia
   MIT (quedaron como «free of» + la ruta de carga-adsp). Paso nuevo `licencias` que lo restaura.

Quedan citando `deploy/turno/uke-turno` (relativa a la raíz) unos 15 scripts y comentarios: los cubre el symlink.
Tras la fase 2, a mano: `docs/proyecto/AGENTS.md` «Estructura de carpetas», recargar `uke-sonda.service` del PC (`systemctl --user
daemon-reload && systemctl --user restart uke-sonda`; la unidad versionada ya apunta a `herramientas/sonda`), NOTAS e informe.
