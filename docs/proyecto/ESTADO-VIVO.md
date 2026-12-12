# ESTADO VIVO — 6-dic-2026 (encima, lo nuevo; debajo, el estado del 31-oct que sigue valiendo para kernel/slots)

> Fuentes: ledger `docs/ledger/FLASH-LEDGER.md` (última fila: **#681**, 28-oct, kernel v8e PASA),
> `docs/notas/NOTAS-OMARCHY.md` (hasta 26-oct 01:40) e informes de `docs/informes/` del 20 al 26-oct.
> Este fichero se reescribe cada vez que cambia el aparato. Lo anterior al 26-oct está al final.
> Reorganización del 26-oct: los informes de `build/gates/revision/` están en `docs/informes/<tema>/` (commit 3928aa8); ver `docs/proyecto/AGENTS.md`, «Estructura de carpetas».

## Lo que cambió el 5–6 de diciembre de 2026 (resumen; detalle en `docs/notas/NOTAS-2026-12.md`)

- **Omarchy 4.6.0** (subió el 5-dic sin `uke-update`: los parches no entraban desde 4.5.0, 12-nov). Hyprland **0.57.2**, Qt 6.12.1,
  mesa 26.3.1. Login **greetd** (autologin `USUARIO-uke`), lanzado por `uke-desktop.service`; sddm instalado y *disabled* (ledger #682).
- **uke-omarchy 0.3.x**: serie de parches rehecha para 4.6.0 (7/7, incluido 0030 selector de fondos táctil y animado) y **actualizador
  automático** en segundo plano (`uke-actualizador`, sudo acotado a uke-update, reparación por Claude Code si falla). Plan:
  `docs/planes/PLAN-ACTUALIZADOR-20261206.md`. La IA **no tiene sesión** en la tablet (falta `claude setup-token`).
- **Capa omamobile** (inicio con widgets, barra, ajustes rápidos, conmutador; instalada el 5-dic por sesiones en la tablet): versionada en
  `capas/3-escritorio/shell/omamobile-tablet/`. Ajustes rápidos fluidos, selector Ahorro/Equilibrado/Rendimiento (`uke-perfil`), avisos animados.
  **No redesplegar `capas/3-escritorio/shell/serpbar-tablet` (`apply`) sin revisar**: pisaría omamobile.
- **Widgets de inicio**: Navidrome (servicio sin barra + widget; lanzadera compacta en curso), Koi (`uke.koi` propio: F0–F7 hechas el 10-dic, instalado `c5bd7a15`,
  arreglos JS de F7b en git sin instalar; noche 8,9 % > 7,5; ver `docs/informes/apps-escritorio/KOI-REVISION-FINAL-20261211.md`;
  tablet suspendida desde 07:30 del 10-dic, cafeína perdida, 11 445 sesiones de captura colgadas hasta relogin), reloj, batería, Tutor. Chromium fuera del inicio. Iconos: juego **Original** (no Papercraft).
- **Sistema**: swappiness 60 gana a la migración de Omarchy (`zzz-uke-zram.conf`), earlyoom `-m 8` con greetd protegido, letra Inter,
  uke-zram sin ciclo de arranque, 0 ficheros de root en el home, `.pacnew` resueltos, «mantener despierta» quitado (vuelve el reposo).
- **Apps**: Grayjay (Flathub aarch64, `capas/4-apps/grayjay/`); flatpak instalado. Servidor **PC-PORTATIL**: Navidrome recreado, SoulSync
   levantados; falta el drop-in de Docker (sudo) para que sobrevivan a un reinicio (`capas/5-servidores/PC-PORTATIL/`).
- **Avisos (6-dic 14:06): `uke.avisos` 0.1.0 activo** en lugar de `omarchy.notifications` (clon; vuelta atrás: `uke-avisos off`). Táctil (deslizar, mantener, responder con el OSK), progreso, imágenes, reglas por app. Código `capas/3-escritorio/shell/uke-avisos/`, plan `docs/planes/PLAN-NOTIFICACIONES-20261206.md`. Catálogo de maquetas para el dueño (ronda 1): (maqueta privada)
  **10-dic: uke.avisos 0.2.0** (pila compacta, «+N más» abre el panel, «Copiado ✓», reglas unaFila/callar en `~/.config/uke-avisos/reglas.json`) + servicio de usuario **`uke-avisos-vigia`** (batería, Bluetooth, red, Tailscale, disco) + uke-omarchy **0.4.9** (el actualizador avisa solo errores y reinicio pendiente). Panel de avisos de omamobile agrupado por app (plegable, lee `notifications list`) y botón «Modo ahorro» en la tarjeta de batería (10-dic 03:50). Diseño final: (maqueta privada)
  **10-dic 15:00: botón «Grabar» con `gpu-screen-recorder` por el portal** (antes wf-recorder, que dejaba una sesión de captura por fotograma): 1 sola sesión, ~65 % de un núcleo a 720 px; `omamobile-share-picker` contesta al portal sin diálogo.
  **10-dic 17:20:** ajustes rápidos en una sola hoja con los avisos debajo; control de grabación en la barra (⏸/⏹); Tailscale 1×1 con hoja al tocar; Grayjay en el inicio; teclado automático otra vez + toque en campo activo + botón 󰌌 en la barra; Bluetooth como hoja. **17:45:** panel de avisos con el diseño final (tarjetas por app, «Avisos · N», «Borrar todo»), ajustes en español y un solo aviso «Grabación guardada».
- **10-dic 17:25: lápiz y Archivos.** El Focus Pen había olvidado el emparejamiento (`PIN or Key Missing`): re-emparejado y `uke-lapiz` ahora se re-empareja solo (`capas/2-sistema/entrada/lapiz/README.md`). Folio **0.8.4-1.1** propio (`capas/4-apps/folio-tactil/`): un toque ya no abre el menú (pulsación larga sí). Un folio nuevo del repo deshace el arreglo.
- **Repo reorganizado por capas (6-dic ~13:40):** `capas/0-kernel … 5-servidores` + `herramientas/`; `deploy/<x>` son symlinks de
  compatibilidad (git add por la ruta nueva). Estructura en `docs/proyecto/AGENTS.md`; tabla de equivalencias en `capas/README.md`.
- Pruebas y resultados: `docs/planes/PRUEBAS-20261205.md`. Plan de la noche: `docs/planes/PLAN-NOCHE-20261206.md`.
  Lo que tiene que probar el dueño: `docs/planes/PARA-EL-DUENO-20261206.md`.

## Aparato

- **Kernel:** `7.2.9-senemos` (release **`-ouke9`**), imagen **v8d** = `build/bootimg/boot-uke-senemos-7.2.9-v8d.img`,
  sha256 `8e31ef81…7f03`. Es v8c + Landlock (lsm `capability,landlock,selinux`), `PREEMPT_DYNAMIC` (modo `full`), `NR_CPUS=16`, `NUMA=n`,
  `ZRAM_MULTI_COMP` (sin configurar) y el parámetro `icc_core.uke_sync_nodrv` (**N**; no activar hasta explicar el cuelgue del 27-oct 10:39).
  Módulos en `/lib/modules/…-ouke9` y cámaras en `/usr/lib/uke-camaras/ouke9`; el árbol ouke8 sigue instalado para el rollback.
- **Slot:** `_a`, `Successful 1`, `Bootable 1`. `uke-boot-ok.service` lo marca 90 s después de cada arranque sano.
- **Par en la tablet:** `boot_a` = **v8e** (`61b2362b…`, release `-ouke10`: detectores de bloqueo con panic, hung task, watchdog de Gunyah rearmado tras suspender; rollback `flash-senemos-v8e-gated.sh --rollback v8d`) y `dtbo_a` = **ciclo A** (`1ac9c65f…`, 603417 B: stock + enfriamiento de CPU a cpufreq + ramoops `record-size` 256 KiB). Relectura verificada por sha256 (#680 PASA). Rollback del dtbo: `build/gates/flash-dtbo-A-gated.sh --rollback` (stock `27e61d21…`).
  Rollback: `bash build/gates/flash-senemos-v8d-gated.sh --rollback v8c` (`75842b16…1e6b`, módulos ouke8 intactos).
- **Última escritura:** #681, 28-oct ~21:03, `boot_a` (2.ª del día, tras #680 `dtbo_a` 17:31). Antes 3879 mV, `slot-retry-count` a:6 b:7. Watchdog de systemd armado (30 s, `capas/1-arranque/watchdog/`); v8e lleva el arreglo del rearme tras suspender (sin probar aún: necesita un reinicio con orden del dueño).
  1 escritura el 27-oct; el límite es ≤ 2 por día. Con el cable, `poweroff` vuelve a encenderla: el fastboot se pilla en ese rearranque.
- **Login (5-dic-2026):** Omarchy **4.6.0-1**; el escritorio lo arranca `uke-desktop.service` → **greetd** (autologin
  `USUARIO-uke` por `/etc/greetd/config.toml`); sddm instalado pero *disabled*. `uke-omarchy` **0.2.8**: serie de 7 parches (6-dic: 0030 selector de fondos táctil, sensibilidad ajustada)
  aplicada sobre 4.6.0 (`omarchy update` vuelve a pasar por `uke-update`). **6-dic 03:04: `uke-omarchy` 0.3.0** = actualizador automático (backend): `uke-update-root` (única regla sudo sin contraseña, `/etc/sudoers.d/uke-actualizador`), `uke-actualizador` + timer de usuario cada 6 h (solo comprueba), probado en ensayo; **falta** el widget de la barra (el dueño elige diseño: artefacto «Actualizador en la barra») y un token de Claude Code para la reparación por IA (la sesión de escritorio caducó). Plan `docs/planes/PLAN-ACTUALIZADOR-20261206.md`. Reinicio comprobado (ledger #682, NOTAS 5-dic).
  **Omamobile (UX móvil, 5-dic) activo y versionado** en `capas/3-escritorio/shell/omamobile-tablet/` (6-dic: voz por Hex, un solo vigía del teclado,
  folio, hook; salida de audio por defecto `uke-speakers`; **no** redesplegar serpbar con él activo). Cafeína activa desde ≥4-nov: decide el dueño.
  Hyprland 0.57.2: `workspace_swipe_distance` y `three_follow_units` bajados a 2000 (sin errores de config; falta probar 3 dedos a mano).
- **Userland (hasta 4.0.6, histórico):** Omarchy 4.0.6, Hyprland 0.56.2 (config Lua), Quickshell 0.3.2, Qt 6.12, systemd 262.1.
  `/etc/pacman.d/uke-hold.conf` ignora `linux-aarch64`, `linux-firmware*`, `mesa` y `quickshell`. No ejecutar
  `omarchy refresh pacman` ni `omarchy-upgrade-to-quattro` (ver docs/proyecto/AGENTS.md, reglas nuevas).
- **Registro largo EN MARCHA (27-oct 22:43): experimento `semana-20261027`** con `uke-registro` (`herramientas/registro/`). Cada 30 s:
  batería, CPU/GPU, 37 zonas térmicas, throttling, pantalla, memoria, PSI, red y disco; cada 5 min: procesos, GPU por proceso,
  residencias, reposo del SoC, despertares, reguladores y Wi-Fi; eventos (arranques/cuelgues, suspensiones, cargador) y journal
  ≤ warning + kernel. Journal ampliado a 2 GB mientras dure. Coste ≈ 0,1 % de un núcleo. **Lo para el dueño**: `uke-registro parar`
  (turno `sistema`), luego `herramientas/registro/deploy.sh traer semana-20261027` y `analiza-registro.py`. Anotar con `uke-registro marca "…"`.
- **Memoria:** zram 4 GiB zstd (prio 100, `mem_limit` 3 GiB, swappiness 100) y `earlyoom`. En 35 h de uptime,
  `oom_kill` 0; swap máxima 54 MiB. Censo en reposo (pantalla apagada, con cable): CPU 3,1 % de 8 núcleos, RAM disponible 5,2 GiB.
  **10-nov (rendimiento):** zram real 8 GiB con tope de 3.584 MiB de RAM y **`vm.swappiness` 100 → 60** +
  `vm.min_free_kbytes` 44 → 128 MiB (`/etc/sysctl.d/98-uke-vm.conf`, `99-uke-zram.conf`; copia y reversión en
  `/home/omarchy/backups/uke-perf-20261110/`). Motivo medido: en la partida del 10-nov el swap llegó a 3,7 GiB con
  4,7 GiB de caché retenida y **PSI de memoria 85,6 %**; el juego iba mal por thrash, no por GPU.
  Hay modo juego en caliente (`uke-juego on|off`) y sonda automática (`uke-juego-sonda`, graba en `/var/log/uke-perf/`).
  Informe: `docs/informes/rendimiento/RENDIMIENTO-20261110.md`. **Falta medir en caliente con el juego relanzado.**
- **Batería y suspensión:** el botón de encendido suspende aunque haya inhibidores `block` (polkit
  `suspend-ignore-inhibit`), salvo pacman, flash o medida en curso; con la pantalla atenuada solo la enciende.
  **Cafeína de la barra (26-oct):** con cafeína activa no se suspende (lo decide `/usr/local/bin/uke-suspender` en el
  timeout de hypridle); **desde el 27-oct (orden del dueño) con cafeína la pantalla tampoco se atenúa ni se apaga**
  (`uke-suspender --sin-cafeina`, commit f5fa668; falta ver un reposo real de 3 min); ver `docs/informes/bateria-energia/SUSPEND-CAFEINA-20261026.md`.
  Funda con debounce de 400 ms, **activo tras el próximo reinicio**. Log permanente en
  `/var/log/uke-bateria/suspensiones.csv`. Medidas sin cable aplazadas por el dueño.
  **Suspensión profunda (26-oct 19:10, solo lectura):** el SoC no llega a cxsd/ddr porque los proxy de `rpmh-regulator-{cx,mx,mmcx,mxc}lvl`
  votan TURBO en activo+sleep (sync_state pendiente para siempre) y `icc_sync_state` se queda en 12/14 (39 nodos icc a INT_MAX, DDR sin
  autorrefresco). Experimento en runtime preparado (`capas/2-sistema/energia/bateria/suspension-profunda/`), **pendiente del OK del dueño y de desenchufar**;
  ver `docs/informes/bateria-energia/SUSPENSION-PROFUNDA-20261026.md`.
- **Pantalla y táctil:** escritorio táctil (una app por escritorio, gestos de 3 dedos), serpbar (barra portada
  del portátil), lanzador `uke.launcher`. Lápiz Focus Pen: latencia medida y arreglada (25-oct); peines con la palma arreglados en `thp_pen` y palma ignorada por tamaño en el táctil (26-oct, verificado por el dueño).
  **27-oct 22:45: fuera de las apps de dibujo el lápiz es un dedo** (nodo `uke Focus Pen Touch`: toque = clic, arrastre = desplazar, sin cursor) y
  **los botones se configuran en `~/.config/uke-pen.conf`** (ayudante de usuario `uke-pen-mapper`; `uke-pen-mapper --check`). Probado con eventos
  sintéticos (5/5) y de punta a punta; **falta la prueba con el lápiz real**. Prefiltro de reposo del táctil arreglado (dedos escondidos por una
  base no plana; posible causa del táctil mudo de las 22:37) y el log de 30 s muestra `base min..max`.
  Informe `docs/informes/lapiz/LAPIZ-DEDO-BOTONES-20261027.md`.
  **Cerrar con 3 dedos abajo en Kavita/Jellyfin (27-oct 23:50):** la acción cierra las dos webapps (probado de punta a punta con `mt-inject`);
  el dueño lo confirmó a las 00:20. **28-oct 00:22: 3 dedos de lado rápidos** (<150 ms, antes de que arranque el follow) ya saltan de app
  (`three_flick`; probado con `mt-inject flick3_*`). **00:32: 4 dedos = la ventana sigue al dedo** (derecha = escritorio siguiente).
  Ojo: los 3/4 dedos también llegan a Chromium y pueden ampliar Kavita/Jellyfin (pellizco); pendiente decidir `--disable-pinch`.
  **Pulido 27-oct** (`PULIDO-SISTEMA-20261027.md`): sin dock, localsearch-3 enmascarado, bajar desde arriba = panel de notificaciones,
  letra Inter (fontconfig: `sans-serif` daba Noto Naskh Arabic), iconos Papirus-Dark, esquinas de 12 px al dividir; el lanzador coge Inter al reiniciar la shell.
  12:58: tema Omarchy **tokyo-night** (fondo sin cambiar), acentos de la barra Tokyo Night, Bitwarden fuera de la barra y **3 dedos en
  horizontal siguen al dedo** (touchpad virtual de uke-gestures → gesto nativo de Hyprland; `three_follow = 1`) — falta probarlo con
  dedos reales. quickshell subió a 492 MB PSS tras el cambio de tema; reiniciada la shell (13:10, sin coredump) vuelve a 335 MB.
  14:50: sin gesto de bajar 1 dedo (el dueño no lo quiere); cajón de apps y ajustes con animaciones nuevas (60 fps, cajón 220/150 ms,
  ajustes ~0,4 s); **serpbar se despliega solo desde `capas/3-escritorio/shell/serpbar-tablet`** (fuente única con las animaciones, la auditoría y
  los ajustes de la tablet; `deploy.sh comprobar` = 0 diferencias, gate QML + revert automático; 79a780e, de5d8de);
  iconos Steam/Claude de Tela círculo e Immich oficial. Falta la prueba con el dedo.
  **Pulido 27-oct noche** (`PULIDO-AJUSTES-NOTIF-20261027.md`): Ajustes cierran sin parón (100–180 ms), panel del sistema 300 ms, notificaciones
  se descartan con gesto rápido, 3 dedos cambian de escritorio a 1/5 de pantalla (`cancel_ratio` 0,2, curva `ukeSnap`) y el panel del monitor de
  sistema tiene la pestaña **Escritorios** (ir a / mover la app con flechas) en vez de Dibujo y Ventiladores. Falta la prueba con el dedo.
  **Widgets de serpbar probados tocándolos (28-oct, `PRUEBA-WIDGETS-SERPBAR-20261028.md`):** 19 funcionan; el panel de batería ya no
  tapa la barra (su Logout se armaba al tocar la píldora para cerrarlo; parche 06); el filtro de luz azul ya funciona (28-oct, parche 07: `hyprsunset` en vez de `wl-gammarelay-rs`, que no está en ALARM);
  a medias: menú de la bandeja al dedo, «Mover» de Escritorios (el foco se va a la otra app), Bienestar, Acerca de.
  **El teclado en pantalla se oculta solo con un teclado físico externo** (BT/USB, 26-oct); falta la prueba con el dedo.
- **Cámaras:** Megapixels 1.8.3 con trasera OV13B10 y frontal OV08D10, autofoco por software, carga al arranque
  habilitada. Sin grabación de vídeo.
- **Audio:** altavoces UKE con perfil y micro «siempre abierto» (`51-uke-mic.conf`, coste de batería sin medir).
  Volumen bajo de los altavoces: diagnóstico y arreglo preparados el 23-oct, **prueba con el dueño pendiente**.
- **Red:** Wi-Fi con perfiles normalizados; **Tailscale en modo TUN** (`tailscale0` = 100.64.0.3). Proxy HTTP/SOCKS5
  de tailscaled en `127.0.0.1:1055`.

- **Omarchy parcheado y `omarchy update` protegido (31-oct):** paquete `uke-omarchy` 0.1.0-1 (`capas/3-escritorio/shell/uke-omarchy/`). Un hook de pacman
  reaplica la serie tras cada actualización de omarchy; `omarchy update` pasa por **`uke-update`**, que se niega como root, con < 30 %,
  sin `uke-hold.conf`, con el turno `sistema` cogido o si subiría kernel/firmware/mesa/quickshell o **Qt/Hyprland** (hoy bloquea
  hyprland 0.57.0 + qt6-declarative). `omarchy refresh pacman`, `channel-set`, `reinstall-pkgs` y `upgrade-to-quattro` se niegan.
  Shell reiniciada 01:09: menú con flecha de atrás / deslizar = atrás y polkit usable con el OSK, **verificados con toques sintéticos**
  (falta el dedo del dueño; el OSK no sale solo en polkit: gesto del borde inferior). Herramientas nuevas en `herramientas/metodo/`
  (`uke-power-ab`, `uke-deadman`, `uke-espejo`); el reposo ya no suspende con audio sonando.

- **Actualizar con un clic (31-oct 19:58):** `[omarchy]` stable/aarch64 en pacman.conf antes de `[core]` (Omarchy, quickshell y su
  Hyprland 0.56.2 fijado vienen de ahí); `uke-hold.conf` solo retiene kernel y firmware. Icono amarillo «actualizar» en serpbar (centro,
  a la derecha del reloj) cuando hay algo; al tocarlo: terminal, sudo una vez y `uke-update` lo hace todo, con copia previa de los
  críticos, prueba de GPU (vuelta atrás sola de mesa) y `uke-update rollback`. **Primer update hecho 1-nov 02:24** (69 paquetes,
  todo en verde: Hyprland 0.56.2-7, mesa 26.2.6, claude-desktop 4.4212); reiniciado 02:26: arranque bueno (`uke-boot-ok`, slot `_a`),
  Hyprland 0.56.2-7 y mesa 26.2.6 en uso. systemd «degraded» sin unidades fallidas (sin explicar).

## Accesos

- **Por defecto:** `ssh -i build/rootfs/uke-arch-root -o BatchMode=yes root@uke` (Tailscale, 100.64.0.3).
- **Respaldo:** RNDIS por USB a `192.168.42.129`. Es también la vía de fastboot y de la consola ACM.
- **Claves:** SSH de host regenerada el 22-oct ~22:35 (aceptada por el dueño). Las claves de acceso están en
  `build/rootfs/uke-arch-root`, fuera de git.
- **Turnos:** `herramientas/turno/uke-turno` con dos recursos, `pantalla` y `sistema`. Ver `uke-turno estado`.

## Apps y servicios (26-oct)

| Área | Estado |
|---|---|
| Immich nativo 0.2.0 | instalado; paridad con la app móvil probada; pruebas reales contra el servidor |
| Super Productivity nativo (sp-nativo 0.2.0) | instalado; elegir entre sp-nativo y sp-web es decisión del dueño |
| Notas (`uke-notes`, 0.2.1-24) | **2-nov 19:23: 0.2.1-24** (notas-nueva bf78883: un solo botón «Tutor» que abre el chat; el chat manda todas las páginas, hasta 10, en `imagenes_b64`; pkg `51269389…`). Servidor con `imagenes_b64` (SERVIDOR-01 `9372506`, app-estudio-api reiniciado 19:3x con permiso del dueño): el tutor ve todas las páginas. **2-nov 19:03: 0.2.1-23** (notas-nueva 0c0fc05 sobre 48d3271 de notas-gestos: abrir el chat ya no cambia de página y la lista baja al último mensaje; pkg `83c772d7…`, copia en `~/builds/chat-tutor/`). **2-nov 18:51: chat del tutor integrado** (botón «Chat» del grupo Tutor → panel a la derecha que ve la página del cuaderno; una conversación por asignatura en `~/.local/share/uke-notes/tutor-chat/`; Ayuda, Revisar y el lazo escriben en él; notas-nueva fe35e26, pkg `20530da5…`, copia en `~/builds/chat-tutor/`). **2-nov 17:56: modo tutor libre** (Revisar, Ayuda y Preguntar en cuadernos sin lección; notas-nueva 2290ac3, pkg `a560876f…`). **28-oct: botón «Modo lápiz»** (solo escribe el lápiz; el dedo desplaza y amplía) y sin cursor con el lápiz; compilado en el PC (`capas/4-apps/uke-notes-cross/`); el dueño dio el OK sobre la instancia de prueba (21:15), falta verlo en el instalado. Sincroniza `~/Nextcloud`. **Xournal++ y el paquete viejo «notas» desinstalados (26-oct, orden del dueño)**; `~/Notas` sigue siendo `~/Nextcloud/Carpeta-sync` |
| Nextcloud | `nextcloudcmd` cada 3 min (`uke-nextcloud-sync.timer`) sobre **todo** `~/Nextcloud` (la blacklist selectiva está vacía, medido 26-oct); verificado en los dos sentidos, borrados incluidos; avisa de conflictos y de 3 fallos seguidos. Cliente gráfico fuera del autoarranque y de la activación D-Bus. **`~/Notas` es un enlace a `~/Nextcloud/Carpeta-sync`** y notas-sync está retirado (26-oct 12:00); la copia anterior (1,6 GB), apartada en `~/.local/share/notas-antes-unificar-20261026` hasta que el dueño confirme |
| Navidrome 0.3 (`uke.navidrome`) | Biblioteca nueva, cola editable, radio, descargas Opus 160, streaming Opus 128, caché de carátulas en disco; en la barra Navidrome sí y «media» no (decisión del dueño, 26-oct); todo probado con toques; CPU 0,68 % en reposo y 0,88 % sonando |
| Megapixels 1.8.3 | dos cámaras |
| Fractal (Matrix), Delfin (Jellyfin), Komikku, Foliate (OPDS) | instalados |
| Dictado | Parakeet offline (sherpa-onnx) |
| Bitwarden | `rbw` + plugin `USUARIO.bitwarden` (0.1.0-2); rellenado en Firefox verificado. **Extensión de Bitwarden 2026.10.0 en Firefox** (26-oct, OK del dueño): **passkeys funcionando**, comprobado por el dueño con Google. Informe `BITWARDEN-PASSKEYS-20261025.md` |
| Mejoras del registro semanal (28-oct) | táctil 40 % → 9 % de CPU, freno térmico `uke-termico`, límites de `user-0.slice`, brillo Equilibrado 35 %, SSH no impide apagar la pantalla, Nextcloud cada 10 min. Pendiente del dueño: registrador mejorado y sonda como servicio |
| Claude Desktop 4.29.0 (arm64 oficial, 28-oct) | instalado y con sesión iniciada; Claude Code de terminal quitado. OpenCode 2.1.2 instalado |
| Steam | cliente arm64 del Steam Frame, instalado el 23-oct |
| Kavita | accesible sin Authelia (orden del dueño) |
| Navegador | Firefox, único. Sin webapps ni Strawberry (orden del dueño) |
| Tutor | **`app-estudio 0.5.0-22`** (3-nov 14:3x: la -21 = `062a856` + botones grandes del lápiz que deslizan la página, rama `botones-lapiz-021` = `7040678`; pkg `6846df13…`, bin `c2553776…`; binario de la -21 en `tutor-f0/backup/app-estudio-0.5.0-21`; ver NOTAS 3-nov «botones del lápiz»). Antes: `app-estudio 0.5.0-19` (2-nov 17:42: 8fa6c12 + modo libre `aff71ec`, rama `modo-libre-main` de app-estudio SIN llevar a main; pkg `8a1e842b…`, bin `4fabb131…`; la -18 en `tutor-f0/backup`) (8fa6c12: arreglos del repaso crítico del 2-nov — cierre al reabrir la lección cargada, asignatura y lecciones sin red, guardado atómico, lápiz por eventos y tinta en lote; informe en app-estudio `docs/revisiones/REPASO-APP-20261102.md`) instalada el 2-nov 17:20, **app sin reiniciar**; encima va la 0.5.0-19 (modo libre, aff71ec) de la sesión del modo tutor; servidor SERVIDOR-01 `cab343d` (2-nov 18:54: quita los NUL antes de `claude -p`, que rompían /v1/chat con `asig=algebra`; app-estudio-api reiniciado con permiso del dueño; v3.py con cambios ajenos sin commit). **SERVIDOR-01 vuelve el 2-nov ~14:20, pero sin GPU local esta semana: `TUTOR_QWEN_BACKEND=claude` en `~/.config/app-estudio-api.env` manda el chat y todo lo que iba al Qwen a Sonnet (`claude -p`); quitar la línea y reiniciar app-estudio-api vuelve al Qwen. La BD y lo generado siguen sin copia fuera de SERVIDOR-01 (el dueño no quiso copiarlos el 2-nov)**. Copias de 0.5.0-7 a -17 en `/home/omarchy/tutor-f0/backup/` |

## Próximos 3 pasos

1. **v8d flasheado (27-oct 21:19, #679 PASA).** Medidas aparte, cada una con su orden: `preempt=lazy` por cmdline, recompresión de zram
   (lz4 + zstd), reactivar localsearch ahora que hay Landlock (decisión del dueño), y el consumo frente a v8c. `icc_core.uke_sync_nodrv=Y` y A1
   siguen **apagados**: el cuelgue del 27-oct ~10:39 con `uke_icc_sync` cargado está sin explicar; reproducirlo solo con doble captura.
2. **Prueba física del dueño del botón de encendido y la funda** (pasos en `docs/informes/bateria-energia/BOTON-ENCENDIDO-20261026.md`).
   El debounce de 400 ms ya está activo (DT vivo tras el arranque de v8d); falta ver con la funda real que no rebota.
3. **Cuelgue en s2idle (causa 2)**: solo con doble captura (consola ACM y `ssh … 'dmesg -w' > fichero`).
4. **Decisiones y medidas pendientes del dueño:** prueba de los altavoces (L/R y escalón 3 con el dueño presente),
   sp-nativo o sp-web, y medidas sin cable (coste del micro, s2idle, refresco en batería).

5. **Modo tutor libre (instalado 2-nov 17:42-17:56, probado en la uke):** llevar la rama `modo-libre-main` (aff71ec + 63692c1) a `main`
   de app-estudio antes del próximo paquete de app-estudio, o se pierde. Sin probar: el lápiz de app-estudio de esta -19 (335d42e, 53327ad).

**Kernel v8g de prueba (11-nov, autorizado): CONSTRUIDO, sin flashear.** `build/bootimg/boot-uke-senemos-7.2.9-v8g.img` (`eee75353…`), release `-ouke11`, K1 (GEM no intercambiable) + USB v2 + 0045/0046; gate de PC en verde. Flash: `build/gates/flash-senemos-v8g-gated.sh`; rollback `--rollback v8e`. Ver `build/gates/PRE-REGISTRO-v8g-20261111.md`.

**Kernel v8f (11-nov): NO construido.** Falta el árbol fuente `capas/0-kernel/pokes/optim-ouke6/linux-7.2.9-v8e`; la
reconstrucción desde senemos no reproduce v8e (`Image.gz` `e3dc636b…` ≠ `bde9052f…`). Scripts, parches de release y
pre-registro listos; **nada flasheado**. Ver `build/gates/PRE-REGISTRO-v8f-20261111.md` y
`build/gates/RECONSTRUCCION-V8E-NO-VALE-20261111.md`.

**Mantenimiento 6-dic (sesión mantenimiento-6dic):** swappiness 60 (`zzz-uke-zram.conf` gana a la migración de Omarchy),
earlyoom `-m 8` documentado + greetd en `--avoid`, home sin ficheros de root, `.pacnew` fusionados, Inter/Noto Serif vuelven a
`sans-serif`/`serif` (`49-uke-inter.conf`), uke-omarchy **0.2.6** (update de 4.6.0 revisado; 0.2.7 = +0030 selector táctil). **En el próximo arranque, mirar:**
`journalctl -b | grep -i 'ordering cycle'` vacío y `swapon` con zram (unidad `uke-zram` reordenada).

Otros pendientes sin fecha: prueba con el dedo del teclado externo y del OSK (LERK04 real); A/B de la RAM de quickshell (~595 MB
desde las 12:44 del 26-oct; ¿el dock y el lanzador de serpbar que activó la auditoría?); Nextcloud: el dueño confirma que sus apuntes abren desde `~/Notas` y se borra la copia apartada (1,6 GB); 
vídeo de Megapixels (sin probar); credenciales y modelo de Token Spy (IA de apuntes).

## Histórico (antes del 26-oct)

El detalle de sesiones anteriores está en `docs/notas/NOTAS-OMARCHY.md` (bitácora fechada) y en la versión de este fichero
de 26-oct de la mañana (`git show b151152:docs/proyecto/ESTADO-VIVO.md`). Hitos clave:

- 30-sep / 1-oct: el panel y el KMS salen en la tablet (card0 nacido), F9 cerrado, e2fsck reparado.
- 16-oct: L73 en slot A (panel composite). 14-oct: luz de la pantalla funciona (causa: `PWM_ENABLE` del KTZ8866).
- 20-oct: vuelta de Android a Linux con el BT, el WiFi y el audio íntegros (#672/#673).
- 22-oct: kernel v7 flasheado (#675) con Tailscale en TUN; userland a Qt 6.12 y `uke-hold.conf`.
- 23-oct: v8a (#676) y v8b (#677). 24-oct: v8c (#678).
