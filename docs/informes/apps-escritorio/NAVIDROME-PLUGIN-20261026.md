# Navidrome en la barra, rehecho — 25/26-oct-2026 (sesión navidrome-plugin)

Plugin `uke.navidrome` 0.3 (fork de backmeupplz.navidrome 0.2.1, MIT) en `deploy/resto-apps/uke.navidrome/`.
Desplegado y probado en la tablet con toques uinput reales, turno `pantalla`, y con música real. Capturas en `capturas-navidrome-20261026/`.

## 1. Lo que pidió el dueño (25-oct, preguntas en la sesión)

- **Funciones:**
  - cola de reproducción;
  - buscar artistas, álbumes y canciones;
  - aleatorio y radio;
  - descargar álbumes a mano para escucharlos sin conexión;
  - gestos táctiles;
  - en la barra, icono + play/pausa.
- **Forma:** las dos cosas. Panel en la barra + reproductor a pantalla completa, como **ventana del propio plugin** (mismo
  proceso, mismo mpv, misma cola), no como app aparte.
- **No elegidos:** listas y favoritos, scrobbling explícito, ecualizador, temporizador, MPRIS y bloqueo.
- **Después (26-oct):** «la parte de biblioteca no me gusta, es difícil de navegar» → se rehízo la Biblioteca (§3).

## 2. Qué hay

- **Barra (serpbar):** la píldora muestra la nota y, si hay canción, ⏸/▶.
  - Tocar la nota abre el panel; tocar la mitad derecha pausa o reanuda.
  - Es el parche **1t** de `serpbar-tablet/adapt-serpbar.py`. El glifo está en el caso `uke.navidrome` de 1b y la zona de
    toque en 1t. Lo acordé con plugins-tablet.
  - Probado en seco: dos pasadas, la segunda dice «ya adaptado». En la tablet solo se copió `PluginFace.qml`; la copia
    anterior está en `/root/PluginFace.qml.antes-1t-*`.
  - Con la barra estándar de Omarchy, el widget dibuja él mismo nota + play/pausa.
- **Panel, pestaña Cola:**
  - tocar una canción la reproduce;
  - deslizarla a la izquierda la quita;
  - arrastrar el asa ≡ la reordena;
  - botones *Todo al azar*, *Radio* y *Vaciar* (este último con dos toques).
- **Panel, pestaña Biblioteca:** ver §3.
- **Panel, pestaña Buscar:** `search3` con espera de 300 ms tras teclear, en tres secciones (Artistas, Álbumes, Canciones).
  - Cada canción tiene ⤵ (a continuación) y + (al final).
  - El artista tiene *Radio del artista*.
- **Carátula del panel:** deslizar a la izquierda o a la derecha cambia de canción; tocarla abre la pantalla completa.
- **Pantalla completa** (`FullPlayer.qml`, capa `uke-navidrome-full`; solo existe mientras está abierta):
  - carátula grande: deslizar = siguiente o anterior; hacia abajo = cerrar; tocar = pausa;
  - controles de 76–91 px;
  - barra de avance con tirador de 26 px;
  - la cola editable al lado.
- **Sin conexión:** `nd-dl.py` (solo biblioteca estándar de Python) descarga a `~/Music/navidrome/<albumId>/`.
  - Escribe primero `.part` y lo renombra; reanuda lo que quedó a medias.
  - `album.json` se escribe al final: si existe, el álbum está completo.
  - Lo descargado suena siempre desde el disco. Sin servidor, la Biblioteca y la búsqueda tiran de las descargas.
- **Modos sin fin:** aleatorio (álbumes marcados), todo al azar y radio rellenan la cola cuando se acaba.
  - La radio pide primero `getSimilarSongs`. En este servidor responde «data not found» (no tiene Last.fm).
  - Si no hay similares, usa las canciones más escuchadas del artista y, si tampoco, canciones al azar.
- **Scrobble:** «sonando ahora» al empezar y la reproducción a mitad de canción (como mucho a los 4 min).

## 3. Biblioteca nueva (26-oct, subagente Sonnet, `LibraryView.qml`)

- Selector **Álbumes · Artistas · Recientes · Descargas**:
  - **Álbumes:** cuadrícula de carátulas de 3 columnas, ordenada por artista o por nombre.
  - **Artistas:** lista A–Z sacada de `getArtists`.
  - **Recientes:** reproducidos o añadidos.
  - **Descargas:** los álbumes descargados.
- **Tira A–Z** de 40 px en el borde derecho: se toca o se arrastra y salta. Probado: la «M» lleva a su fila.
- El filtro actúa sobre la sección abierta.
- *Aleatorio* siempre a mano. *Editar* muestra las marcas del aleatorio (Todos / Ninguno).
- ⋮ guarda *Recargar* y *Cerrar sesión* (dos toques).
- Cada sección se carga la primera vez que se abre y queda en caché. Las respuestas viejas se descartan.
- Capturas: `20-biblioteca.png`, `mosaico-21-23.png`, `24-descargas.png`, `25-album-descargado.png`.

## 4. Pruebas en la tablet (26-oct 00:16–01:25, toques uinput)

| Prueba | Resultado |
|---|---|
| Búsqueda «mina» con el OSK | álbum + 2 canciones; tocar la canción → suena (02–04) |
| Álbum → Reproducir; Descargar | cola de 21, descarga 0/21 → 21/21 y `album.json` (08, 09) |
| Cola: deslizar «yes LOvELy» a la izquierda | quitada; cola y mpv pasan de 21 a 20 (11) |
| Cola: arrastrar el asa de «L'Eggo» 2 filas arriba | queda 2.ª; la actual sigue (12) |
| Barra: toque en la mitad derecha de la píldora | pausa y reanuda (con el panel abierto, el 1.er toque solo lo cierra: lo hace Omarchy) |
| Carátula del panel: deslizar a la izquierda / derecha | playlist-pos 0→1→0 |
| Tocar la carátula → pantalla completa; deslizar hacia abajo | se abre la capa y se cierra (16, 26) |
| Radio desde la cola | modo radio, cola de 10 coherente con mpv (17) |
| Álbum descargado → Reproducir | mpv lee `…/01-….opus` del disco, empieza enseguida |

## 5. Hallazgos medidos y decisiones

- **Red:**
  - Medido el 26-oct, `tailscale ping`: 800 ms de ida y vuelta hasta PC-PORTATIL.
  - Cada petición a la API tarda ~1,7 s (`ping` 1,62 s, `search3` 1,76 s).
  - Bajada: ~50 kB/s, igual con el reenvío socat que directo por TUN.
- **FLAC original:** ~10 s hasta sonar, y mpv con solo 3,5 s de búfer.
  - **Decisión:** streaming en **Opus 128 kbit/s** (el servidor transcodifica; `audio/ogg`): suena en ~3 s.
  - Las descargas van en **Opus 160** (~4,5 MB por canción): unos 35 min para un álbum de 21 canciones.
  - La duración se toma de los metadatos, porque mpv estimaba 0:11 en el flujo transcodificado. El salto (seek) funciona.
- **MPRIS cuesta CPU en la shell.**
  - A/B el 26-oct, 40 s, panel cerrado y reproduciendo: con mpv-mpris, quickshell al **3,67 %**; sin él, al **1,25 %**.
    En pausa está al 1,27 %.
  - Lo gasta algún consumidor MPRIS de la shell (píldora de música de serpbar o servicio media de Omarchy), no el plugin.
  - **Decisión:** `--load-scripts=no` por defecto. `"mpris": true` en `navidrome.json` lo vuelve a activar.
  - Avisado a plugins-tablet: pasaría igual con Firefox o YouTube.
- **Repintar el panel abierto es caro:** con un sondeo de 1 s, quickshell al 6,7 % frente a 0,9 % en pausa.
  - **Decisión:** el panel sondea la posición cada **2 s** y la pantalla completa cada 1 s.
  - Con el panel y la pantalla completa cerrados no hay ningún sondeo, ni observación de `time-pos`. La v0.2 la
    observaba siempre.
- **Cuelgue al reiniciar la shell:** a las 00:18:57 hubo un SIGSEGV en `QQmlTypeLoader::networkReplyFinished`. Es el
  conocido de `QUICKSHELL-CRASH-REINICIO-20261024.md`; la shell volvió sola. No es del plugin.

## 6. CPU y RAM (`navidrome-medida/mide.sh`: % de un núcleo, ventanas de 40–60 s)

| Estado | quickshell | mpv |
|---|---|---|
| v0.2, reposo sin música | 0,80 % | 0,07 % |
| v0.2, reproduciendo FLAC, panel cerrado | **3,80 %** | 2,47 % |
| v0.3, reproduciendo, panel cerrado, con mpris (A/B) | 3,67 % | 6,17 % |
| v0.3, reproduciendo, panel cerrado, sin mpris | **0,75–1,25 %** | 5,4–7,7 % (Opus por red) |
| v0.3, en pausa, panel cerrado | 0,9–1,3 % | 0,00 % |
| v0.3, local, panel abierto (sondeo 2 s) | 3,10 % | 5,5 % |
| v0.3, local, pantalla completa (sondeo 1 s) | 4,15 % | 2,7 % |
| v0.3, local, panel cerrado (con swap lleno, ruidoso) | 0,42 % / 2,08 % | 1,9–6,6 % |

- **RAM, PSS+swap:**
  - quickshell ~295 MB (con la v0.2, 298–324 MB de PSS);
  - mpv ~87 MB (v0.2: 67–99 MB).
  - La pantalla completa no deja memoria al cerrarse: es un LazyLoader.
- **Ojo:** desde las 01:20 otra sesión llenó la swap (2,8 GB), y las cifras de esa hora tienen ruido.
- **mpv:** decodificar Opus cuesta más que FLAC (~5–6 % frente a ~2,5 %). Es el precio de que suene con este enlace;
  lo local cuesta ~2–3 %.

## 6b. Ajuste tras probarlo el dueño (26-oct ~02:05)

- «No se puede deslizar»: con toques uinput la cuadrícula y Artistas se desplazan, tanto rápido como despacio (1,8 s)
  (`mosaico-30-31.png`, `mosaico-32-33.png`). Tras reiniciar la shell el dueño confirma «ya funciona».
- «Los iconos pueden ser más pequeños» (las carátulas de la cuadrícula): 4 columnas en vez de 3, decodificadas a 160 px.

## 6c. Caché de carátulas en disco (26-oct ~11:10, pedido del dueño)

- **Qué hace.**
  - `Service.coverUrl` lee las carátulas de `~/.cache/uke-navidrome/covers/<200|640>/<id>.img`.
  - Si una falta, devuelve la nota de relleno y la encola en `CoverQueue.js`. Es estado de módulo, para que pedirla no
    vuelva a evaluar toda la cuadrícula.
  - `nd-dl.py covers` las descarga de 4 en 4. El repintado se agrupa en tandas de 400 ms.
  - Solo se descargan las que se llegan a ver. Una que falla se reintenta más tarde.
  - Los álbumes descargados siguen usando su `cover.jpg`.
- **En frío (caché vacía):** a los 2 s se ven casi todas las visibles y el resto llega después. 19 ficheros, 372 kB, dueño
  `omarchy` (`mosaico-41-42.png`).
- **En caliente (tras reiniciar la shell):** a 1,5 s de abrir, las 12 visibles ya están y no se descarga ninguna nueva
  (19 → 19) (`43-caliente-1s.png`).
- **Incidencia en serpbar, ajena al plugin (anotada para plugins-tablet, que está archivada):**
  - A las 11:00 `serpbar/settings.json` se regeneró con `bar.modules` por defecto, sin Navidrome, Bitwarden, OmaScale ni
    omaplug. Coincide con el SIGSEGV conocido al reiniciar la shell (crash `a1xoabeint`, 11:00:50).
  - ram-optim no fue, y el dueño tampoco.
  - Con el OK del dueño restauré solo `bar.modules` desde `/root/cafeina-backup-20261026-102631/settings.json`. Lo
    regenerado está guardado en `/root/serpbar-settings.regenerado-1100-*.json`.
  - A las 11:06:40 serpbar volvió a escribir el fichero y añadió `workspacesStyle=pacman`, `timeStyle=badge` y
    `batStyle=minimal`. Siguen así.

## 6d. serpbar arreglada (26-oct 11:23, orden del dueño)

- **Causa:** entre las 10:48 y las 11:13 alguien copió ficheros de serpbar a la tablet sin dejar commit. No fueron
  nextcloud-clientes, notas-nueva ni ram-optim.
  - Copió recursos, `GuidePopup.qml` (pestañas nuevas) y `FirstLaunch.qml`. En este último arregló la ruta de la bienvenida:
    `../serp/Start.qml` pasó a `../../serp/Start.qml`.
  - Faltaba `~/.local/state/omarchy/serpbar/first_launch.done`. Con eso, cada reinicio de la shell lanzaba la bienvenida.
  - La bienvenida regeneró los ajustes (11:00) y creó widgets de demostración (`widgets/DSI-1/layout.json`, nacido a las
    10:55:01).
  - Los cambios de estilo de las 11:06 y 11:10 encajan con esa misma bienvenida o con la guía. Esto último es hipótesis.
- **Arreglo:**
  - creado `first_launch.done` (dueño `omarchy`);
  - `layout.json` → `layout.json.creado-hoy-1055`;
  - restaurado `bar.monitors.ANMITE` (`left`, 28);
  - copias en `/root/serpbar-arreglo-1123/`.
- **Comprobado:** tras reiniciar la shell, `settings.json` no cambia (mismo md5), no hay widgets y el `layout.json` no se
  vuelve a crear. La barra queda como antes (`52-serpbar-arreglada.png`).
- **Pendiente para quien llevara serpbar:** los cambios de `GuidePopup.qml`, `FirstLaunch.qml` y los recursos no están en el
  repositorio (`deploy/serpbar-tablet/`).
  - Cada reinicio de la shell provoca el SIGSEGV conocido de `QQmlTypeLoader` (3 veces hoy: 00:18, 11:00 y 11:24).

## 6e. Navidrome desaparecía de la barra (26-oct 12:42 y 13:09) — decisión del dueño: Navidrome sí, «media» no

- **Quién lo quitaba:** una «auditoría» de serpbar que entra desde el PC (`USUARIO-pc01`, 100.64.0.10) y deja sus notas en
  `/home/omarchy/auditoria/`. No es ninguna de las sesiones de Claude.
  - Su agente A guardó `backups/A/settings.json.antes-navbar` (12:42:47) y quitó `omarchy:uke.navidrome`.
  - Lo volvió a quitar a las 13:09, después de que yo lo repusiera.
  - Motivo, según `B-barra.md`: había dos ♪ en la barra, y «media» no veía Navidrome porque su mpv va sin MPRIS.
  - Sus pruebas de los 15 módulos y variantes explican también los cambios de estilo de las 11:00–11:17 (§6c y §6d).
- **Decisión del dueño (13:12):** Navidrome sí, «media» no.
  - Aplicado en la tablet: `left = [left, workspaces, omarchy:uke.navidrome, tray]` (`66-navidrome-sin-media.png`). Copias en
    `/root/serpbar-settings.*`.
  - Fijado en `adapt-serpbar.py` (dos pasadas en seco correctas).
  - Dejado un aviso a la auditoría en `/home/omarchy/auditoria/notas/AVISO-NAVIDROME-DEL-DUENO.md`.
- **Comprobado con toques aislados:** el 1.er toque en la nota abre el panel, el 2.º lo cierra, el 3.º lo abre.
  - El reproductor propio de serpbar («Nothing is playing», con ecualizador) que salió una vez lo abrió la auditoría mientras
    revisaba los popouts. No lo abre el plugin.

## 6f. Últimas pruebas (26-oct 13:16–13:25, turno de pantalla, toques uinput)

- **Editar:** salen las marcas en cada carátula, el contador «744/744 marcados» y los botones Todos, Ninguno y Listo.
  - Tocar DOLCE DONCELLA la quita del aleatorio: el IPC pasa de `excluded` 0 a 1. Otro toque la devuelve (0).
  - «Listo» cierra el modo (`mosaico-71-72.png`).
- **Menú ⋮:** muestra Recargar y Cerrar sesión (`73-menu.png`). «Recargar» deja 744 álbumes, en línea y sin errores. «Cerrar
  sesión» no se tocó.
- **CPU sin presión de memoria** (swap 1,0 GB, ventanas de 60 s, panel cerrado):

| Estado | quickshell | mpv |
|---|---|---|
| reposo, sin música | 0,68 % | 0,00 % |
| sonando (Opus por red) | 0,88 % | 5,08 % |

- **RAM, PSS+swap:** quickshell ~595 MB (por la mañana ~295 MB) y mpv 56–100 MB.
  - La subida de quickshell no viene de reproducir: es igual en reposo que sonando.
  - Desde las 12:44 la shell carga además el lanzador y el dock de serpbar que añadió la auditoría (`PopoutManager.qml`).
    **Hipótesis sin A/B.**

## 7. Pendiente / dudas

- Las listas de reproducción, los favoritos y la cola persistente entre reinicios no se pidieron.
- El primer toque en la barra con el panel abierto solo lo cierra (comportamiento de los paneles de Omarchy).
- La RAM de quickshell se ha duplicado desde las 12:44 (~595 MB): falta un A/B con y sin el dock y el lanzador de serpbar
  que añadió la auditoría.
