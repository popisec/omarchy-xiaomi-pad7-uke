# CoreSight fuera del autoarranque (preparado el 1-nov-2026, NO aplicado)

## Por qué
Al reanudar, el kernel `7.2.9-senemos…-ouke10` deja en el journal el WARNING `qdss already disabled` (`clk.c:1190`) y `qdss already unprepared`
(`clk.c:1050`). La pila (archivo `archivo/logs/audio/e3c-20261018-dmesg.log`, líneas 2780-2814) es `clk_disable ← amba_pm_runtime_suspend ←
rpm_suspend ← pm_runtime_work`: lo dispara un dispositivo AMBA con driver enlazado, es decir CoreSight. En la tablet (1-nov, solo lectura)
hay cargados `coresight`, `coresight_cti`, `coresight_stm`, `coresight_tmc`, `coresight_replicator`, `stm_core`, `stm_p_basic`, y
`/sys/bus/amba/devices` lista decenas de `*.tpdm/*.cti/*.funnel/*.replicator`. Cuenta en `warn_count`: +2 por reanudación
(`ANALISIS-VIVO-20261101.md` §4).

## Quién los carga y quién los necesita (comprobado 1-nov, SSH solo lectura)
- **Los carga udev por alias AMBA** (`modinfo -F alias coresight_stm` = `amba:d???BB962/963`): no están en `/etc/modules-load.d/` (solo
  `uke-base`, `uke-fuse`, `uke-nf-tables`, `uke-qcom-stats`), ni en `/etc/modprobe.d/` salvo `blacklist coresight_funnel` de
  `uke-senemos-guard.conf`, ni en scripts de `/usr/local/{bin,sbin}`, `/etc/systemd` o `/usr/lib/systemd/system-sleep`. Con `CONFIG_CORESIGHT=m`
  y `CONFIG_STM=m` no hay nada integrado que los pida. (La nota «cargados a mano» del informe no se sostiene: salen en el journal a las 16:13:39,
  durante el arranque, como `cs_system_cfg … initialised`.)
- **Nadie los usa**: `holders` vacío en todos, ningún lector abierto de `/dev/stm0` ni `/dev/tmc_etf0` (`lsof`; sin `fuser` no se pudo repetir),
  sin referencias en el repo ni en la tablet. Sirven para trazar con CTI/STM/ETR desde el depurador; ni la GPU (freedreno, mainline) ni el audio
  los necesitan. El `qdss_apps_region` de memoria reservada es del device tree, no depende del módulo.

## Qué se prepara
`root/etc/modprobe.d/uke-coresight.conf`: `blacklist` de los 9 módulos `coresight_*`/`stm_p_basic` presentes en
`/lib/modules/<kernel>/kernel/drivers/hwtracing/coresight/`. Igual que la guardia existente: solo frena el autoload por alias,
`modprobe <nombre>` explícito sigue valiendo, así que se puede volver a cargar para depurar.

## Aplicar / revertir / probar
```
herramientas/turno/uke-turno pedir --recurso sistema <sesion> "blacklist coresight"
capas/2-sistema/energia/suspension/coresight/deploy.sh comprobar    # solo lectura; antes y después
capas/2-sistema/energia/suspension/coresight/deploy.sh apply        # copia previa en /root/coresight-backup-<fecha>/; efecto en el SIGUIENTE arranque
capas/2-sistema/energia/suspension/coresight/deploy.sh revert       # borra el fichero
```
Prueba (tras un reinicio normal, con el protocolo de arranque del proyecto): `lsmod | grep -E 'coresight|^stm'` vacío;
`ls /sys/bus/amba/devices` sigue listando los dispositivos (sin driver); tres suspensiones con cargador y `journalctl -k -b | grep -c 'qdss already'`
= 0; `cat /sys/kernel/debug/…/warn_count` no crece por reanudación. No se descargan módulos en caliente (riesgo de cuelgue; no hace falta).

## Riesgos / lo que NO está probado
- **Hipótesis**: que sin driver desaparezca el WARNING. Lo sostiene la pila (`amba_pm_runtime_suspend` solo corre con driver AMBA), pero no se ha
  probado con el blacklist. Si el WARNING sigue, viene de otro dispositivo AMBA (`/sys/bus/amba/devices/*/driver`) y este cambio es inocuo.
- **No relaciona con los reinicios**: el WARNING es ruido de `warn_count`, no hay evidencia de que cause los reinicios al suspender.
- El journal de esta sesión no conserva ninguna traza del WARNING en los dos últimos arranques (se buscó `already disabled|unprepared`),
  así que el recuento «+2 por reanudación» se toma del análisis del 1-nov y de la traza del 18-oct (ouke4).
