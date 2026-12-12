# Reorganización por capas — resultado (6-dic-2026)

Petición del dueño: separar el proyecto por capas, del kernel y el arranque a la shell y las apps, bien documentado.
Plan y ensayo: `docs/planes/REORG-CAPAS-20261206.md`; guion: `docs/planes/reorg-capas/mover.py` + `MAPA.tsv`.

## Estructura final

```
capas/
  0-kernel/       config/ configs-k52/ trees/ pokes/(fuera de git) carga-adsp/ guardas/
  1-arranque/     arranque/ arranque-slot/ watchdog/
  2-sistema/      energia/   bateria carga suspension tapa termico brillo-dual
                  red/       wifi wifi-omarchy wifi-qr wifi-regdom bt bt-lapiz-reintentos tailscale
                  entrada/   tactil lapiz autorotacion
                  multimedia/ audio camaras
                  base/      hora limites optimizacion pulido-sistema rendimiento syu-qt612 llavero
  3-escritorio/   shell/            omarchy uke-omarchy omamobile-tablet serpbar-tablet plugins-tablet
                  teclado-y-gestos/ escritorio-tactil touch-mode teclado-es dictado
                  fases-t/          tablet-t1 tablet-t2-rotacion tablet-t3-osk tablet-t4-gestos tablet-t5
  4-apps/         resto-apps grayjay nextcloud-cmd nextcloud-selectiva cc-oc-steam uke-notes-cross
  5-servidores/   PC-PORTATIL
herramientas/     turno flash(=bin) metodo registro sonda
build/ android/ archivo/ docs/   sin cambios
deploy/<x> → symlink a su sitio · kernel → capas/0-kernel · bin → herramientas/flash · charge → capas/0-kernel/carga-adsp
```

README en `capas/`, en cada capa y en `herramientas/` (qué hay, cómo se despliega, estado con su fuente); tabla ruta vieja →
nueva en `capas/README.md` y `deploy/README.md`. Decisiones del dueño: subáreas donde hay más de ~10 carpetas; las fases T
conservan su nombre (las citan las NOTAS) y se explican en el README de la capa 3.

## Commits (12)

`d1dc2fbf` esqueleto · `f8cd9b8d` 0 · `0d0f6c37` 1 · `df484830` 2 · `10f3ccfc` 3 · `58960abc` 4 · `2a6cb65f` 5 · `afa4df52`
herramientas · `db3cc0d3` relativas (14 ficheros) · `f3864396` licencias · `d6439974` rutas vivas (98 ficheros) · `e52da0b3`
final, más el de AGENTS/NOTAS/este informe. Todo con `git mv` (historial seguible con `--follow`); solo se commiteó el índice:
los cambios sin commit de las sesiones Koi, serpbar y Actualizador viajaron con su carpeta y siguen sin commit.

## Comprobado (mismo método antes y después; `ssh`/`scp`/`fastboot`/`adb` bloqueados)

- `bash -n`: 320 scripts antes, 329 después (los de más son de `kernel/`, que ahora entran en el barrido): **0 fallos**.
  `ast.parse` de 187 → 192 `.py`: 0 fallos.
- 17 comprobaciones de solo-PC (`deploy.sh check` de autorotacion, bateria, optimizacion, registro, t2, t4, tactil, touch-mode,
  escritorio-tactil, arranque, omarchy; `test-bootguard.sh`; `carga pc` y `tests/offline-test.sh`; `wifi` sin `--go`;
  `test/` de uke-omarchy; `test.js` de uke.koi): **mismo resultado**. `wifi` ya fallaba antes (árbol ≠ `MANIFEST.sha256`).
  `test/actualizador` falló después por cambios **sin commit** hechos a las 13:33 por la sesión Actualizador durante la
  mudanza; la versión commiteada pasa antes (`9b57f5d4`) y después (`HEAD`), probadas con `git archive` en un directorio aparte.
- 0 symlinks rotos (fuera de `.git` y `pokes/`). Ningún fichero ignorado (firmware, `.raw`, `pokes/`) salió como nuevo.
- PC: `uke-sonda.service` apunta a `herramientas/sonda/uke-sonda`, recargada y `active`.
- Tablet: no se tocó. Lo instalado solo cita rutas del repo en comentarios; no se reescribieron (romperían `comprobar` y los
  `MANIFEST.sha256`): se corregirán en el próximo despliegue de cada componente.

## Hallazgo de paso

La reorganización del 26-oct (`4647f2a3`, sed `charge` → `deploy/carga-adsp`) había estropeado 10 textos de licencia MIT
(touch-mode: fork, upstream, backup, protocolos XML y el `.patch`; `uke.navidrome`): decían «free of deploy/carga-adsp».
Restaurados en `f3864396`. Lección: un sed de nombres cortos sobre todo el repo necesita límites de palabra y un ensayo.

## Pendiente

- Unos 15 scripts y comentarios aún dicen `deploy/turno/uke-turno` (relativo a la raíz) y `camaras/build.sh` usa
  `$R/deploy/bt/module` (fichero fijado en su manifiesto): funcionan por los symlinks. `serpbar-tablet/README.md` tiene cambios
  sin commit de otra sesión y no se reescribió.
- Retirar `deploy/` cuando `git grep` no encuentre usos vivos (decisión del dueño, §8.4 del plan).
