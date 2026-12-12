# earlyoom en la uke

`deploy.sh comprobar | apply | revert | revert-ultimo | status`. Ficheros: `root/etc/default/earlyoom` (único). Comentarios de motivo en el propio fichero.

## Cambio de 1-nov-2026 (PREPARADO, NO APLICADO): compiladores en `--prefer`
- **Evidencia**: `docs/informes/bateria-energia/registro-semana-20261028/ANALISIS-VIVO-20261101.md` §3. OOM del 28-oct 00:13 con 10 `cc1plus` + rustc del uid 1001;
  entonces earlyoom iba con `-m 5 -s 10` y no actuó; mató el kernel (steamwebhelper). Hoy (1-nov, `ps`) corre con `-m 12 -s 100`.
- **Qué**: `--prefer` añade `cc1plus|cc1|rustc|cargo|ld|ld.bfd|ld.lld|lld|rust-lld|collect2|ninja|make` (se mantiene todo lo anterior y el `--avoid`).
  earlyoom 1.9 compara con el nombre del proceso (`comm`) y suma +300 al `oom_score` de los que casan. Con `uke-compilar` (capas/2-sistema/base/limites) además
  llevan `oom_score_adj=500`.
- **Salvedad**: matar `cargo`/`make`/`ninja` libera poco y deja a los hijos huérfanos un ciclo más; el siguiente barrido (≤1 s) mata el `rustc`/`cc1plus`.
  Si molesta, quita esos tres y deja solo compiladores y enlazador.
- **`-s` no cambia (100)**: earlyoom exige RAM **y** swap bajo mínimo (AND, lo dice `earlyoom -h`), así que bajar `-s` solo haría que actuase menos; con 100 actúa solo por RAM
  (<12 % ≈ 890 MB, SIGKILL a <6 %). `-p` tampoco: la unidad ya trae `Nice=-20` y `OOMScoreAdjust=-100`. Subir `-m` (p. ej. 15) es la palanca si aún llegase tarde: sin datos, no se toca.
  Nota: el kernel de la tablet ya tiene `CONFIG_PSI=y` (comprobado 1-nov), el comentario antiguo «sin PSI» ya no vale; `systemd-oomd` sería otra vía (no estudiada).

## Aplicar / probar / revertir
- `./deploy.sh comprobar` (solo lectura: valida las regex y enseña si el remoto difiere). `./deploy.sh apply` (turno `sistema`): guarda `/etc/default/earlyoom.prev`
  (lo previo al apply; `.orig` sigue siendo el del paquete), instala y reinicia el servicio. `./deploy.sh status` → debe verse `--prefer` con `cc1plus`.
- Probar: tras el apply, `./deploy.sh status` debe mostrar `--prefer` con `cc1plus`. Ensayo con presión real (turno `sistema`, con la tablet en reposo y cargador): lanzar una compilación pequeña
  con `uke-compilar --mem-max 6G --mem-high 6G -- make -j8` en `/root` y comprobar con `journalctl -u earlyoom -f` que, al bajar de 12 %, el SIGTERM va a un `cc1plus` y no a Firefox.
  Ensayo sintético: `stress-ng --vm 2 --vm-bytes 5G --vm-keep -t 60s` (el proceso se llama `stress-ng-vm`: no está en `--prefer`; añádelo un momento a mano o no se verá el efecto).
- Revertir: `./deploy.sh revert-ultimo` (a la versión previa al último apply) o `./deploy.sh revert` (desactiva y vuelve al fichero del paquete).
