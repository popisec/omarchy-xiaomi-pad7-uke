# S1 — Puntos nuevos salidos de la documentación (5-dic-2026)

Fuente: docs/proyecto/ESTADO-VIVO.md, docs/notas/NOTAS-2026-{10,11,12}.md, docs/planes/*, docs/dudas/*, docs/informes/*, `git status`
del repo. No repite nada de A1–I4 de `docs/planes/PRUEBAS-20261205.md`. Solo lectura: no se tocó ni el repo ni la tablet.

**Dato de contexto que cambia la lista:** las notas se cortan el **11-nov** y vuelven el **5-dic**. En medio, el **12-nov**
se instaló Omarchy 4.5.0-3 **sin `uke-update`** (el hook falló en 0012, NOTAS-2026-12.md:16-20). Ese update no pasó las
comprobaciones de la tablet: Qt/quickshell/mesa/Hyprland sin control, sin `uke-gpu-check` ni copia para el rollback, y
con todas las migraciones de Omarchy. Muchos puntos de abajo salen de ahí.

## 0. Correcciones a lo que esperan los puntos de la lista inicial
- **C2: los bordes no cambian de app.** Desde el 23-oct (respuesta 9 del dueño) y el 31-oct, 1 dedo desde el borde =
  **Atrás** (`alt+left`, en los dos lados); 2 dedos desde el borde = alt+left/alt+right. Fuentes: DUDAS-ESCRITORIO.md:5,
  NOTAS-2026-10.md:5801, `deploy/touch-mode/uke-gestures.conf` [actions]. Prueba: en Firefox, abre un enlace y
  desliza 1 dedo desde el borde → vuelve a la página anterior.
- **D4: el teclado no sale solo.** Desde el 28-oct, por orden del dueño, el teclado automático está apagado en todas las
  apps (`auto:false`, `~/.local/state/uke-touch-mode/auto` = 0). Se abre deslizando desde el borde inferior (`edge_bottom`).
  Fuente: NOTAS-2026-10.md:5570. Prueba: `omarchy-shell omarkyy.tablet status` → `auto:false`; toca un campo (no sale) y
  desliza desde abajo (sale).
- **B2: el icono de actualizar ya no está en la barra.** El 8-nov se quitó el módulo `update` de serpbar («barra limpia»,
  NOTAS-2026-11.md:445-452). Hay que decidir qué icono se espera: el de serpbar (`UpdateFace`) o el de 4.6.0/0021.

## 1. Lo que puede haber roto el update del 12-nov que nadie vigiló
1. **Las retenciones de pacman siguen en su sitio.** El repo `[omarchy]` stable va antes de `[core]`, se incluye `uke-hold.conf` y
   kernel y firmware siguen retenidos. Las migraciones de 4.1–4.6 pudieron reescribir `pacman.conf`. Fuente: docs/proyecto/ESTADO-VIVO.md:89-93,
   NOTAS-2026-12.md:16. Prueba: `grep -n -A3 '^\[omarchy\]\|Include.*uke-hold' /etc/pacman.conf; cat /etc/pacman.d/uke-hold.conf;
   grep -E 'upgraded (linux-aarch64|linux-firmware|mesa|quickshell|qt6-base|hyprland) ' /var/log/pacman.log | tail -20`.
2. **Qt, quickshell y mesa: comprobar que casan.** Desde el 31-oct `uke-update` ya no retiene ni mesa ni quickshell, y el 12-nov
   no pasó por él. Fuente: NOTAS-2026-10.md:5859-5860, uke-omarchy README:54. Prueba:
   `pacman -Q qt6-base qt6-declarative quickshell mesa hyprland aquamarine`, `uke-gpu-check` y
   `journalctl --user -b | grep -ci 'qt.*version\|cannot load'`.
3. **De dónde viene Hyprland 0.57.2-12.** `uke-update` bloqueaba un Hyprland que no viniera de `[omarchy]` (0.2.1), y
   el 4-nov difería toda la familia por aquamarine 0.16. Fuente: NOTAS-2026-11.md:380-397. Prueba:
   `pacman -Si hyprland | grep -E 'Repo|Version'; pacman -Qi aquamarine hyprgraphics hyprlock hypridle | grep -E 'Name|Version'`.
4. **El rollback ya no vale.** `uke-update rollback` y `last.json` son del 1-nov (Hyprland 0.56.2 y config Lua de 0.56).
   Volver a esos paquetes con la config ya adaptada a 0.57 podría dejar la sesión sin arrancar. Fuente: NOTAS-2026-11.md:41-47,
   NOTAS-2026-10.md:5859. Prueba: `uke-update status; ls /var/cache/pacman/pkg/hyprland-*`. Anotar que el rollback no debe usarse
   tal cual.
5. **Qué migraciones de Omarchy tocaron la config del usuario.** Pasaron de golpe todas las de 4.0.6 → 4.6.0. Las que
   reescriban `~/.config/hypr/{bindings,input,looknfeel}.lua` o hypridle rompen cosas de la tablet. Fuente: NOTAS-2026-12.md:6-8,
   T1-TAMANOS-DIARIO-20261018.md:14. Prueba: `ls -t ~/.local/state/omarchy/migrations | head -40`; diff de
   `~/.config/hypr/*.lua` contra `/root/backup-*` y contra `deploy/escritorio-tactil/tablet.lua`, `deploy/teclado-es/input.lua`.
6. **earlyoom: el ajuste del 11-nov se perdió.** El 11-nov se puso `-m 20` y la pila del juego primera en `--prefer`. El 5-dic
   la tablet tiene `-m 8`. Hay que saber qué lo cambió (¿.pacnew o migración?), aparte del desfase con el repo que ya recoge I2.
   Fuente: NOTAS-2026-11.md:576-578, NOTAS-2026-12.md:52. Prueba: `ls /etc/default/earlyoom*;
   grep earlyoom /var/log/pacman.log; ls /home/omarchy/backups/uke-perf-20261110/antes-20261111/`.
7. **Memoria virtual del 10-nov.** Comprobar que siguen swappiness 60, `min_free_kbytes` de 128 MiB y zram de 8 GiB con tope
   de 3,5 GiB (Omarchy puede traer su propio zram-generator). Fuente: docs/proyecto/ESTADO-VIVO.md:44-47. Prueba: `sysctl vm.swappiness
   vm.min_free_kbytes; zramctl; ls /etc/sysctl.d/9*-uke-* /etc/systemd/zram-generator.conf*`.

## 2. greetd: lo que colgaba de la sesión de sddm
8. **Servicios de usuario con greetd.** Al entrar por greetd, ¿llegan a `graphical-session.target` `uke-gestures`,
   `uke-pen-mapper`, `hex`, `uke-gnome-keyring` y `uke-nextcloud-sync.timer`? Hasta ahora solo se ha visto que
   `uke-gestures` está activo. Fuente: NOTAS-2026-10.md:4751, NOTAS-2026-12.md:66. Prueba: tras reiniciar,
   `systemctl --user -M USUARIO-uke@ list-units --state=active | grep -E 'uke|hex|keyring|nextcloud'` y
   `systemctl --user -M USUARIO-uke@ is-active graphical-session.target`.
9. **Llavero con el PAM nuevo (`omarchy-login`).** El llavero desbloqueado depende de que solo haya un `gnome-keyring-daemon`
   (`--unlock` y `--start` no se mezclan). Si el PAM de greetd arranca otro, Nextcloud, Fractal o Claude pedirán la contraseña.
   Fuente: NOTAS-2026-10.md:4731-4760. Prueba: `cat /etc/pam.d/omarchy-login`; `pgrep -a gnome-keyring`; `deploy/llavero/deploy.sh
   status` (`login locked=false`); `journalctl --user -u uke-nextcloud-sync -b | tail`.
10. **No arrancar dos veces el escritorio.** `display-manager.service` apunta a greetd y `uke-desktop` lanza greetd a mano.
    Si el target por defecto pasa a ser `graphical.target`, puede salir greetd dos veces o una carrera con `uke-bt-wait`.
    Fuente: NOTAS-2026-12.md:9-13. Prueba: `systemctl get-default; systemctl is-enabled greetd display-manager;
    cat /proc/cmdline | tr ' ' '\n' | grep systemd.unit`.
11. **`systemctl is-system-running` = degraded sin unidades fallidas.** Viene sin explicar desde el 1-nov. Hay que mirarlo
    ahora con greetd. Fuente: NOTAS-2026-11.md:65-67, docs/proyecto/ESTADO-VIVO.md:97. Prueba: `systemctl is-system-running;
    systemctl list-jobs; systemctl --failed --all; systemctl --user -M USUARIO-uke@ --failed`.
12. **Modo carga: apagarse al desenchufar.** Desde el 1-nov, con el cable puesto, el modo carga fuerza el brillo a 0 cada 2 s
    y se apaga a los 6 s de quitar el cable. Ahora cuelga del drop-in nuevo de greetd y no se ha visto en un apagado real.
    Fuente: NOTAS-2026-10.md:5902-5906. Prueba: `poweroff` con el cable puesto → pantalla a 0 → desenchufar → se apaga
    sola en unos 6 s (`journalctl -b -1 -t uke-modo-carga`).
13. **Rearme del watchdog de Gunyah tras suspender (v8e).** Necesitaba un reinicio y ya lo ha habido. Fuente:
    docs/proyecto/ESTADO-VIVO.md:21. Prueba: suspender 1 minuto, despertar y mirar `dmesg | grep -i -E 'gunyah|wdt|watchdog'`;
    `cat /sys/class/watchdog/watchdog*/state`.

## 3. Hyprland 0.57 y la config Lua de la tablet
14. **Una app por escritorio y foco al cerrar.** Comprobar que siguen la regla `workspace = "empty"`, la regla `w[tv1]` sin
    huecos ni esquinas y el gancho `hl.on("window.close")`, que da el foco a la vecina. Fuente:
    `deploy/escritorio-tactil/tablet.lua:8-16,76-86`. Prueba: abrir Foot y luego Nautilus (cada uno en su escritorio) y
    cerrar uno (el foco salta al otro): `hyprctl -j clients | jq '.[]|{class,workspace}'`.
15. **Dividir y unir con pellizco de 3 dedos.** El pellizco hacia dentro llama a `uke_dividir()` con `hyprctl eval`. Hacia fuera
    pone pantalla completa. Fuente: tablet.lua:45-70, uke-gestures.conf `three_pinch_*`. Prueba: dos apps abiertas,
    `hyprctl eval 'uke_dividir()'` (y luego con los dedos) → comparten escritorio; repetir → se separan.
16. **La API `hl.dsp.*` en 0.57.** Todas las acciones de uke-gestures usan `hl.dispatch(hl.dsp.window.move/close/fullscreen)` y
    `hl.dsp.focus`, y AppsFace usa `hl.dsp.focus({window="address:…"})`. Si 0.57 ha renombrado alguna, el gesto no hace nada y
    no da error. Fuente: uke-gestures.conf [actions], `deploy/serpbar-tablet/qml/AppsFace.qml:11-13`. Prueba:
    `hyprctl eval 'hl.dispatch(hl.dsp.focus({ workspace = "r-1" }))'` y `…window.move({ workspace = "r+1", follow = true })`
    sobre una app de prueba; `journalctl --user -u uke-gestures -b | grep -i error`.
17. **El gesto nativo de 3 dedos vive en `looknfeel.lua` de Omarchy.** El escritorio que sigue al dedo usa el `hl.gesture`
    de 3 dedos de `looknfeel.lua`, más el touchpad virtual con `accel_profile=flat`. Si 4.6.0 cambió o quitó ese fichero, el
    seguimiento desaparece aunque `configerrors` esté vacío. Fuente: PULIDO-SISTEMA-20261027.md:116, tablet.lua:21-33.
    Prueba: `grep -n gesture ~/.config/hypr/looknfeel.lua /usr/share/omarchy/default/hypr/*.lua`;
    `hyprctl -j devices | jq '.mice[]|select(.name|test("uke-gestures"))'`.
18. **Las opciones de `uke-juego` y `uke-refresco`.** Cambian `direct_scanout` y la frecuencia (60/120 Hz) con
    `hyprctl eval 'hl.config…'`, porque `keyword` no funciona con la config Lua. Hay que ver si en 0.57 cambió algún nombre
    o límite (como pasó con `workspace_swipe_distance`). Fuente: NOTAS-2026-11.md:533-535, PENDIENTES-INDICE-20261026 BAT-06.
    Prueba: `uke-juego on; hyprctl getoption render:direct_scanout; uke-juego off`; desenchufar el cable y en menos de 15 s
    `hyprctl monitors -j | jq '.[].refreshRate'` (60), enchufar (120).
19. **Atajos de `bindings.lua` de la tablet.** El botón de encendido va a `uke-power-button` (`locked=true`), y también están las
    teclas de volumen (`uke-vol-key`) y la rotación. 4.6.0 puede haber reasignado XF86PowerOff a su menú. Fuente:
    BOTON-ENCENDIDO-20261026.md:9, T2-ROTACION-20261018.md:14. Prueba: `grep -n -E 'PowerOff|Volume|uke-' ~/.config/hypr/bindings.lua`.
    Luego una pulsación corta del botón (suspende) y despertar → pulsar a los 2-3 s (espera de 12-30 s, sin probar desde el
    1-nov: `journalctl -t uke-power-button`).
20. **El teclado físico en español.** `input.lua` lleva `hl.device({name="lerk04-keyboard", kb_layout="es"})` y el teclado en
    pantalla se esconde con un teclado externo conectado. Fuente: NOTAS-2026-10.md:4932, docs/proyecto/ESTADO-VIVO.md:79. Prueba: conectar
    el LERK04 y escribir «ñ á ¿?» en Foot; `omarchy-shell omarkyy.tablet status` → `extKbd:true`.

## 4. Shell: serpbar, plugins e IPC
21. **Cambios de serpbar sin commit y quizá sin desplegar.** El repo tiene en marcha la barra de ventanas `AppsFace.qml` (10-nov),
    un solo acento de color, la bandeja de nuevo a la izquierda, la barra de 64 px y OmaScale (9-nov, «sin desplegar»).
    No se sabe qué hay en la tablet. Fuente: `git status` (deploy/serpbar-tablet/*), NOTAS-2026-11.md:489-497. Prueba:
    `deploy/serpbar-tablet/deploy.sh comprobar` (solo lectura) y hacer commit o descartar antes de cualquier `apply`.
22. **Que serpbar cargue con la shell de 4.6.0.** Buscar `bar option USUARIO.serpbar failed to load` y contar los avisos: lo normal
    eran 52-76 WARN en 20 s y 24 «Binding loop glassBackdropItem». Fuente: NOTAS-2026-11.md:449-460, serpbar README paso 4.
    Prueba: `journalctl --user -b | grep -c 'WARN'; journalctl --user -b | grep -i 'serpbar.*fail'`.
23. **Los nombres IPC de la shell.** Los gestos y las herramientas llaman a `omarchy-shell omarkyy.tablet keyboard|rotate`,
    `uke.launcher toggle`, `serp.main handleCommand toggle volume` y `uke.actualizar refresh`. En octubre, un nombre que
    no existía daba «Target not found» sin aviso (`omarchy.power`). Desde SSH hacen falta `OMARCHY_PATH` y `LANG`. Fuente:
    PULIDO-SISTEMA-20261027.md:65, NOTAS-2026-10.md:5402. Prueba: lanzar cada uno con setpriv como 1001 y mirar el rc; con los dedos:
    3 hacia arriba (lanzador), 2 desde arriba (volumen), 2 desde abajo (girar).
24. **Que no haya dos teclados, dos lanzadores ni dos manejadores de gestos.** Los `omamobile.*` (de derekross/omarchy-mobile)
    traen teclado, landscape y hoja de permisos. El 31-oct se dejaron fuera a propósito. Fuente: NOTAS-2026-10.md:5804, 5795.
    Prueba: `hyprctl -j layers | jq '..|.namespace? // empty' | sort | uniq -c`; abrir el teclado y el lanzador y que salga una
    sola capa de cada uno (`omarchy-keyboard`, `uke-launcher`).
25. **La barra deja de responder tras usar el lápiz.** Pasó el 3-nov, con `Can't send tablet event with no proximity surface`, y
    se arregló reiniciando la shell. Hay que ver si sigue con la quickshell nueva. Fuente: NOTAS-2026-11.md:258-265. Prueba: usar
    el lápiz cerca de la barra y luego tocarla con el dedo; si no responde, antes de reiniciar capturar
    `journalctl --user -b | grep 'tablet event'`, `hyprctl layers` y `hyprctl cursorpos`.
26. **OmaScale puede cortar el acceso remoto.** Su botón ON/OFF apaga Tailscale (en modo TUN es la vía SSH por defecto). Se
    preparó para la barra el 9-nov. Fuente: DUDAS-PLUGINS.md:11, NOTAS-2026-11.md:491-493. Prueba: si está desplegado,
    comprobar que no hay un toque fácil que lo apague (o esconder el ON/OFF) antes de tocarlo con el dedo.
27. **Los widgets que se quedaron a medias el 28-oct.** El menú de la bandeja con el dedo, «Mover» de Escritorios (el foco se va
    a la otra app), Bienestar sin datos, y Acerca de con CPU «Desconocido» y «Unknown GPU». Fuente:
    PRUEBA-WIDGETS-SERPBAR-20261028.md:22-23, 40, 52. Prueba: los mismos toques de ese informe (tabla, filas 40/52/111/112).
28. **La guía o bienvenida de serpbar no debe salir en cada reinicio de la shell.** Fuente: NAVIDROME-PLUGIN-20261026.md:159.
    Prueba: `ls ~/.local/state/omarchy/serpbar/first_launch.done`; `omarchy-restart-shell` → no aparece la bienvenida.

## 5. Lápiz, táctil y dictado
29. **Hex con el botón pequeño después de reiniciar.** Quedó sin arreglo el 3-nov. Hipótesis: `uke-lapiz` arranca antes que
    bluetoothd y no vuelve a hacer `notify on`. Se acaba de reiniciar, así que es el momento de probarlo. Fuente:
    NOTAS-2026-11.md:354-361. Prueba: pulsar el botón pequeño sin tocar nada más y mirar
    `journalctl -b -u uke-lapiz -u bluetooth | head -40` y `journalctl --user -b | grep 'boton small'`.
30. **El repo y la tablet no tienen el mismo `uke_lapiz_ble.py`.** El de la tablet (`8a799b5e…`, con el backoff del 1-nov) es más
    nuevo que el del repo (`1bb2c28b…`). Si se reinstala desde el repo, se pierde el backoff. Fuente: NOTAS-2026-11.md:361.
    Prueba: `sha256sum /usr/local/share/uke/lapiz/uke_lapiz_ble.py deploy/lapiz/uke_lapiz_ble.py` y traer al repo el de la tablet.
31. **Escribir con el lápiz junto a la barra.** Desde el 3-nov, el imán solo cuenta como «pegado» tras 10 s; falta que el dueño
    lo confirme. Fuente: NOTAS-2026-11.md:333-345. Prueba: escribir en uke-notes justo debajo de la barra 1 minuto
    sin cortes; en el log de estadísticas de uke-touch, `hall_rebotes` sube y no hay «desactivar».
32. **Botones grandes del lápiz = deslizar en app-estudio.** Solo se probó con un teclado uinput que imita al del lápiz, nunca con el
    BLE real. Fuente: NOTAS-2026-11.md:303. Prueba: abrir una lección en app-estudio; toque corto en el botón grande abajo (baja 1/4) y
    mantenerlo 1,5 s (baja seguido).
33. **Táctil sin cargador.** El 2-nov la masa cambiaba según hubiera cargador o no, y quedó pendiente la histéresis.
    Fuente: NOTAS-2026-11.md:221-224. Prueba: desenchufar y probar toques y arrastres flojos en los bordes; si fallan,
    `LAPIZ_RAWDUMP` con y sin cable.
34. **Dictado de Hex en GPU tras el cambio de mesa.** Hex usa Vulkan (Turnip) y mesa pudo cambiar sin `uke-gpu-check`. Fuente:
    NOTAS-2026-11.md:348-350. Prueba: `hex status`; dictar 5 s con el botón pequeño en app-estudio (sin verificar desde 0.5.0-20)
    y mirar que el log diga `backend="vulkan"`.

## 6. Apps propias frente a la pila nueva
35. **Las apps locales con el Qt nuevo.** Comprobar que abren y funcionan uke-notes (Qt, con «Modo lápiz» sin verificar en la
    instalada y el chat del tutor), immich-nativo, sp-nativo y omarchy-bitwarden. Ninguna está en la lista H. Fuente:
    docs/proyecto/ESTADO-VIVO.md tabla de apps, MODO-LAPIZ-UKE-NOTES-20261028.md:79. Prueba: `ldd $(which uke-notes) | grep 'not found'`;
    abrir cada una, activar «Modo lápiz» en uke-notes, cerrarla y reabrirla (que lo recuerde), y abrir el chat del Tutor.
36. **Firefox, el único navegador del dueño, no está en la lista.** Hay que ver que abre, que el rellenado de rbw y la extensión
    de Bitwarden (passkeys) siguen bien y que se desplaza con el dedo. Fuente: docs/proyecto/ESTADO-VIVO.md tabla (Navegador, Bitwarden).
    Prueba: abrir el login de Nextcloud y rellenarlo con el plugin `USUARIO.bitwarden`.
37. **Pellizco en las webapps de Kavita y Jellyfin.** Los 3 o 4 dedos llegan también a Chromium y ampliaban la página
    (`--disable-pinch` sin decidir). Fuente: docs/proyecto/ESTADO-VIVO.md:70-72, NOTAS-2026-10.md:5516-5518. Prueba: en Kavita, deslizar con
    3 dedos y ver si la página se amplía.

## 7. Mantenimiento y procesos largos
38. **¿Sigue grabando el registro semanal del 27-oct?** Lleva más de 5 semanas, con el journal a 2 GB. La sonda
    `uke-juego-sonda` también graba. Fuente: docs/proyecto/ESTADO-VIVO.md:28-32, NOTAS-2026-11.md:530-531. Prueba:
    `systemctl is-active uke-registro uke-juego-sonda; du -sh /var/log/uke-* /var/log/journal`; decidir con el dueño si se
    para (`uke-registro parar`).
39. **Abrir el visor de `uke-espejo` (wayvnc).** Está pendiente desde el 31-oct y serviría para hacer toda esta lista viendo la
    pantalla. Hay que ver si arranca con Hyprland 0.57. Fuente: NOTAS-2026-10.md:5803, 5816. Prueba: túnel SSH a 127.0.0.1 y
    abrir un visor VNC en el PC.
40. **Cafeína y reposo de 3 minutos.** Con cafeína no debería atenuar, apagar ni suspender. Con hypridle quizá actualizado,
    falta ver un reposo real. Fuente: docs/proyecto/ESTADO-VIVO.md:52-54, SUSPEND-CAFEINA-20261026.md. Prueba: activar la cafeína, no
    tocar 4 minutos (sigue encendida), quitarla y esperar (atenúa y luego suspende);
    `journalctl -b | grep uke-suspender`; `pacman -Q hypridle`.
