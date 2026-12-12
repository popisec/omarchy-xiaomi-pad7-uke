import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower
import Quickshell.Services.Mpris
import "koi.js" as Koi
import "pondu.js" as Pu
import "reloj.js" as Reloj
import "clima.js" as Clima
import "criaturas.js" as Cr
import "reacciones.js" as Re
import "album.js" as Al

// uke.koi (G3): estanque pixel-art por ShaderEffect (diseno final). La logica (movimiento + ciclo de vida) vive en koi.js; las
// uniformes extra, en pondu.js; el dibujo, en pond.frag(.qsb) con sprites de atlas.png (generado por atlas.py).
// Optimizacion (KOI-OPTIMIZACION-20261206): el estanque se pinta en su propia subsuperficie (WindowContainer + Window sin entrada),
// asi cada fotograma solo repinta y compone su caja, no todo el inicio; con lo que el inicio pinta encima (modo edicion, hojas,
// aviso: host.covered) se vuelve a pintar dentro de la escena, quieto. fps (reloj.js: plan): 8 de dia en calma, 12 al tocar/comer,
// 6 de noche; siesta (2 fps tras 90 s sin tocar el inicio) solo con settings.siesta; parado si nadie lo ve (shown).
// settings: fps (8, dia en calma), fpsToque (12, tocar/comer), fpsNoche (6), siesta (false), momento ("auto"|"dia"|"tarde"|"noche"),
//           demo (escena de final.py), quieto (peces parados), t0 (segundos iniciales del reloj, para capturas), luna (fase 0..1 forzada),
//           sub (true; false = pintar dentro de la escena del inicio como G3), radio (esquinas; por defecto host.cornerRadius o 12).
// Estaciones y clima (KOI-T1-ESTACIONES-20261206; clima.js): la estacion sale de la fecha real y el clima de host.weather() (el tiempo que ya
// obtuvo el inicio; sin dato 15 °C y despejado). Para forzar en pruebas: estacion ("primavera"|"verano"|"otono"|"invierno"|"ninguna"),
// temp (°C), cielo ("despejado"|"nublado"|"cubierto"|"niebla"|"lluvia"|"nieve" o 0..1), viento (km/h), vientoDir (grados de donde viene),
// hora (0..24, niebla de la manana y mediodia del calor). F2 (KOI-F2-AGUA-20261210): cielo tambien "llovizna" | "tormenta" (relampagos);
// con viento > 40 km/h crestas; >= 28 °C peces a la sombra a mediodia, besos y loto cerrado; verano con 2 nenufares mas; lotos de recuerdo 30 dias.
// Criaturas, toques y secretos (KOI-T2-CRIATURAS-20261206; criaturas.js): rana (sale sola; tocar su nenufar la hace saltar), renacuajos (primavera, 3 semanas),
// garza (su sombra, como mucho una vez al mes), tocar un pez (burbuja con nombre y edad), tocar un nenufar, piedrecita (5 toques en una orilla),
// pez fantasma (3 toques en la luna, de noche) y estrella fugaz (10-14 de agosto). Para forzar en pruebas: garza (true), fugaz (true | "siempre"),
// rana (true | segundos que se queda), renacuajos (true | n).
// Reacciones a la tablet (F4, KOI-F4-REACCIONES-20261210; reacciones.js): gota con cada aviso nuevo de uke.avisos (live.json, solo lectura; la primera
// carga solo memoriza), agua calida + luciernagas mientras carga (UPower: estado Charging, no «lleno y enchufado»), nenufares que cabecean + anillo cada 2 s
// + cola +30 % con musica sonando (MPRIS), farolillos C2 todo el dia en las fechas de Re.FECHAS_FAROLILLOS (D4) y fuegos C el 1-ene 00:00-00:10.
// Lapiz cerca: no disponible (la shell no da la proximidad del lapiz). Para forzar en pruebas: avisosRuta (otro fichero con el formato de live.json),
// pruebaAviso (al cambiar de valor, una gota), cargando (true | false), musica (true | "pausa"), fecha ("dd-mm"), fuegos (true).
// F7 (KOI-F7-ARREGLOS-20261211): los farolillos derivan con el viento y van en el shader completo (sus 4 fechas); farolillos: false los quita.
// Album (F5, KOI-F5-ALBUM-20261210; album.js): pulsacion larga (>= 0,6 s) en el agua lo abre (el agua baja al 55 %, peces y criaturas quietos detras,
// shader completo a 12 fps); toque a la izquierda/derecha pasa de ficha; en el centro, pulsacion larga o 30 s sin tocar lo cierra; fuera de la vista se
// cierra. Para que el inicio no entre en edicion con esa pulsacion, el widget la reserva con host.claimHold (parche omamobile-tablet de WidgetHost/
// LongPressEdit; sin el, el album sigue funcionando pero el inicio pasa antes a edicion). Para probar: albumPrueba (true = historia simulada de 6 meses
// de album.js en vez del estanque guardado; con ella no se guarda nada ni se toca la cache).
Item {
  id: root

  property var host: null
  property var settings: ({})
  property bool editing: false
  property int cellsWide: 4
  property int cellsHigh: 2
  property bool shown: true

  readonly property int px: 5
  readonly property int artW: Math.floor(width / px)
  readonly property int artH: Math.floor(height / px)
  readonly property real escala: artW > 0 ? width / artW : 5
  function cfg(k, d, a, b) { var v = settings && settings[k] !== undefined ? Number(settings[k]) : d; return Math.max(a, Math.min(b, v)); }
  readonly property real fpsCfg: cfg("fps", 8, 1, 30)
  readonly property real fpsToque: cfg("fpsToque", 12, 1, 30)
  readonly property real fpsNoche: cfg("fpsNoche", 6, 1, 30)
  readonly property string momentoCfg: settings && settings.momento ? String(settings.momento) : "auto"
  readonly property bool demo: !!(settings && settings.demo)
  // lo que el inicio pinta encima de la casilla y una subsuperficie taparia (WidgetHost, parche omamobile-tablet)
  readonly property bool cubierto: editing || !!(host && host.covered)
  readonly property bool conSub: !(settings && settings.sub === false)
  // F9: la subsuperficie solo toma el relevo cuando ya entrego fotogramas con el estanque (subListo); hasta entonces (casilla recien
  // creada tras rehacerse la pagina, o al destaparse) pinta el ShaderEffect de la escena, debajo. Antes la casilla salia ~0,7 s vacia (negra:
  // la tarjeta) y ~0,3 s con agua sin peces (KOI-F9-NEGRO-Y-CRIAS-20261210).
  readonly property bool subQuiere: conSub && !cubierto
  property bool subEscrito: false   // ya se le escribieron las uniformes
  property int subFotos: 0          // fotogramas entregados desde entonces
  property bool subListo: false
  readonly property bool enSub: subQuiere && subListo
  onSubQuiereChanged: if (!subQuiere) { subListo = false; subEscrito = false; subFotos = 0 }
  function subEntrego() { if (subEscrito && !subListo && ++subFotos >= 2) subListo = true }
  readonly property real radio: settings && settings.radio !== undefined ? cfg("radio", 12, 0, 40) : (host && host.cornerRadius !== undefined ? Number(host.cornerRadius) : 12)
  // ultimo toque en el inicio (host.lastTouch) o en el estanque: la siesta empieza 90 s despues
  readonly property real toqueInicio: host && host.lastTouch ? Number(host.lastTouch) : 0
  property real ultimoToque: Date.now()
  readonly property bool siesta: !!(settings && settings.siesta)
  property int fpsAct: 8
  property real paso: 0.25
  property var sh: null
  property bool noche: false
  property var st: null
  property bool completo: true       // shader completo (T2) mientras haya una animacion que lo necesite; al arrancar 3 s para calentarlo
  property real pesadoHasta: 0
  property var cr: null   // criaturas.js (T2); null en demo y con quieto
  property real reloj: 0
  property real ultimo: 0
  property var prev: ({})
  property real ultimoGuardado: 0
  property real sucioGuardado: 0
  property var marcaMayor: [0, 1, 1]
  // F4: reacciones (reacciones.js). Se crea ya: el vigia de avisos puede cebarse antes que el estanque
  property var re: Re.crear({ semilla: Math.floor(Math.random() * 1e9) })
  readonly property var bateria: UPower.displayDevice
  readonly property bool cargaReal: !!bateria && bateria.isPresent === true && bateria.state === UPowerDeviceState.Charging
  readonly property bool cargando: forzado("cargando") ? (settings.cargando === true || settings.cargando === "true") : cargaReal
  readonly property var reproductores: Mpris.players ? Mpris.players.values : []
  readonly property bool musicaReal: { var p = reproductores; for (var i = 0; i < p.length; i++) if (p[i] && p[i].isPlaying) return true; return false }
  readonly property bool musica: forzado("musica") ? settings.musica === true : musicaReal
  readonly property string rutaAvisos: settings && settings.avisosRuta ? String(settings.avisosRuta).replace(/^~/, Quickshell.env("HOME"))
                                                                       : Quickshell.env("HOME") + "/.local/state/omarchy/notifications/live.json"
  property var pruebaVista: null
  // F5: album abierto (album.js) o null; albumPrueba = historia simulada, sin guardar
  property var al: null
  readonly property bool albumPrueba: !!(settings && settings.albumPrueba)

  clip: true
  Accessible.role: Accessible.Graphic
  Accessible.name: "Estanque de koi"

  function crear() {
    if (artW < 60 || artH < 30) return   // el tamano inicial de la casilla puede llegar a medias: se espera al definitivo
    if (!st) {
      var o = { W: artW, H: artH, temp: 15, semilla: Math.floor(Math.random() * 1e9), quieto: !!(settings && settings.quieto), demo: demo }
      var cache = host && host.cached ? host.cached : null
      if (demo) {
        st = Koi.crear(artW, artH, o)
        // escena por defecto de final.py: alevines kohaku/ogon/bekko/kohaku y huevos junto al nenufar grande
        var bases = [0, 3, 6, 0]
        for (var i = 0; i < st.alevines.length && i < 4; i++) st.alevines[i].base = bases[i]
        st.huevos = { dx: -15, dy: 5, n: 6, seed: 3 }
        for (var j = 0; j < st.peces.length; j++) st.peces[j].k = 1   // tamano completo como en la maqueta
      } else if (albumPrueba) {
        st = Al.historiaPrueba(Koi, Date.now(), artW, artH)
        st.albumPrueba = true
      } else if (cache && cache.peces && cache.W && !cache.albumPrueba) {
        st = cache
        if (st.W !== artW || st.H !== artH) Koi.redimensionar(st, artW, artH)
        Koi.ponerAlDia(st, Date.now())
      } else {
        st = Koi.cargar(settings && settings.estado ? settings.estado : null, Date.now(), o)
      }
      if (host && host.weather) host.weather()   // arranca la lectura del fichero del tiempo (si lo hay) antes del primer calculo
      Koi.mostrar(st, shown)
      ultimoGuardado = Date.now(); sucioGuardado = st.sucio; marcaMayor = [st.muertes, st.nextId, st.generaciones]
      reloj = settings && settings.t0 ? Number(settings.t0) : 0
      if (reloj > 0) st.t = reloj
    } else Koi.redimensionar(st, artW, artH)
    crearCr()
    if (!sh) rehacerDestino()   // F9: si el ShaderEffect ya existe, que reciba las uniformes ya
    aplicar()
  }
  function crearCr() {
    if (!st || demo || (settings && settings.quieto)) { cr = null; return }
    var f = {}
    if (forzado("garza")) f.garza = true
    if (forzado("fugaz")) f.fugaz = settings.fugaz === "siempre" ? "siempre" : true
    if (forzado("rana")) f.rana = settings.rana
    if (forzado("renacuajos")) f.renacuajos = settings.renacuajos
    if (!cr || JSON.stringify(cr.forzar) !== JSON.stringify(f)) cr = Cr.crear({ semilla: Math.floor(Math.random() * 1e9), forzar: f })
  }
  function ctxRe() {
    var fe = lento.fe
    return { reloj: reloj, cargando: cargando, musica: musica, farolillos: !!(fe && fe.far) && !(settings && settings.farolillos === false), fuegos: !!(fe && fe.fue), viento: lento.clima ? lento.clima.ven : null }
  }
  // live.json (o el fichero de avisosRuta) cambio: gotas por los avisos nuevos (reacciones.js: avisos)
  function leerAvisos(texto) {
    if (!re) return
    var n = Re.avisos(re.vigia, texto, Date.now())
    if (n <= 0 || !st) return
    for (var i = 0; i < n; i++) Re.gota(re, st)
    var ahora = Date.now()
    actualizarShader(ahora); planificar(ahora)
  }
  FileView {
    id: avisosVista
    path: root.rutaAvisos
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.leerAvisos(text())
    onLoadFailed: root.leerAvisos("")
    onPathChanged: if (root.re) root.re.vigia = Re.vigia()   // otro fichero: se vuelve a cebar
  }
  function ctxCr() {
    var c = lento.clima
    return { ahora: Date.now(), noche: st ? st.noche : 0, lluvia: !!(c && c.lluvia), temp: tempSuave === null ? 15 : tempSuave,
             verano: !!(c && c.pesos && c.pesos.verano > 0.5), estacionForzada: forzado("estacion") ? String(settings.estacion) : "",
             calor: !!(c && c.calor), mediodia: !!(c && c.mediodia) }
  }
  onSettingsChanged: {
    var pa = settings && settings.pruebaAviso !== undefined ? String(settings.pruebaAviso) : ""
    if (pruebaVista !== null && pa !== "" && pa !== pruebaVista && re && st) { Re.gota(re, st); planificar(Date.now()) }
    pruebaVista = pa
    if (st && (st.demo !== demo || st.quieto !== !!(settings && settings.quieto) || !!st.albumPrueba !== albumPrueba)) { al = null; st = null }
    else crearCr()
    tamano.restart()
  }
  // el tamano de la casilla llega a trozos al montar el widget: se crea el estado cuando lleva 300 ms estable
  Timer { id: tamano; interval: 300; onTriggered: root.crear() }
  // F9: con la cache (pagina rehecha) no se espera: el primer fotograma ya lleva los peces (antes ~0,3 s de agua vacia)
  function crearYa() { if (!st && artW >= 60 && artH >= 30 && host && host.cached && host.cached.peces) crear() }
  onArtWChanged: { crearYa(); tamano.restart() }
  onArtHChanged: { crearYa(); tamano.restart() }
  // F9: con la cache (pagina rehecha) se crea ya, sin los 300 ms de espera del tamano (si el tamano cambia luego, tamano redimensiona)
  Component.onCompleted: { if (shown) { calentado = true; pesadoHasta = Date.now() + 3000 } crearYa(); tamano.restart() }
  Component.onDestruction: { if (st && !demo && !st.albumPrueba && host && host.setCached) host.setCached(st) }

  property bool calentado: false
  onShownChanged: {
    if (shown) ultimoToque = Date.now()
    if (shown && !calentado) { calentado = true; pesadoHasta = Date.now() + 2500 }   // primera vez a la vista: shader completo 2,5 s (se compila ya)
    if (!shown) cerrarAlbum(false)
    if (!st) return
    Koi.mostrar(st, shown)
    if (shown) { guardarOculto.stop(); Koi.ponerAlDia(st, Date.now()) }
    else guardarOculto.restart()
  }

  // persistencia: saveSettings -> Home.setConfig -> commit -> `layout` nuevo -> el Repeater de la pagina rehace TODAS sus casillas (este widget
  // tambien: subsuperficie, ShaderEffect y estado desde la cache). Con la casilla a la vista eso es el pantallazo negro de F9
  // (KOI-F9-NEGRO-Y-CRIAS-20261210): por eso solo se guarda cuando nadie la ve, y tras OCULTO_MS ocultos (un vistazo a los ajustes rapidos no
  // rehace la pagina). Nunca durante un hundimiento. Poco ritmo (>= 3 min) salvo eventos mayores (muerte, cria, generacion).
  readonly property int ocultoMs: 8000
  Timer { id: guardarOculto; interval: root.ocultoMs; onTriggered: root.guardar(true) }
  function guardar(alOcultar) {
    if (!st || demo || st.albumPrueba || !host || !host.saveSettings) return
    var mayor = st.muertes !== marcaMayor[0] || st.nextId !== marcaMayor[1] || st.generaciones !== marcaMayor[2]
    if (!Koi.tocaGuardar({ visible: shown, hundiendo: !!st.hundiendo, sucio: st.sucio !== sucioGuardado, mayor: mayor, alOcultar: alOcultar,
                           desde: Date.now() - ultimoGuardado })) return
    if (host.setCached) host.setCached(st)
    ultimoGuardado = Date.now(); sucioGuardado = st.sucio; marcaMayor = [st.muertes, st.nextId, st.generaciones]
    host.saveSettings({ estado: Koi.guardar(st) })
  }
  Timer { interval: 30000; repeat: true; running: root.st !== null && !root.demo; onTriggered: { root.guardar(false); if (root.host && root.host.setCached && root.shown && !root.st.albumPrueba) root.host.setCached(root.st) } }

  // la hora (momento dia/tarde/noche) y la fase de la luna cambian despacio: se recalculan cada 20 s, no en cada fotograma
  // (new Date() + getHours() hacia tzset y un stat de /etc/localtime por fotograma; KOI-OPTIMIZACION2)
  property var lento: ({ t: -1e15, cfg: "", m: [0, 0], fase: 0, clima: null })
  property var tempSuave: null   // °C, media de la ultima hora (suavizado exponencial); null hasta la primera lectura
  readonly property string claveClima: settings ? [settings.temp, settings.cielo, settings.estacion, settings.viento, settings.vientoDir, settings.hora, settings.fecha, settings.fuegos].join("|") : ""
  function forzado(k) { return settings && settings[k] !== undefined && settings[k] !== "" && settings[k] !== null; }
  property var claves: null   // nombres de las uniformes (fijos): se recorren con un for, sin for-in

  function aplicar() {
    if (!st || !sh) return
    const ahora = Date.now(), L = lento
    if (ahora - L.t > 20000 || L.cfg !== momentoCfg + claveClima) {
      const d = new Date(ahora)
      L.m = Koi.momento(momentoCfg, d.getHours() + d.getMinutes() / 60)
      L.fase = settings && settings.luna !== undefined ? Number(settings.luna) : (demo ? 0.5 : Pu.faseLuna(ahora))
      // clima: temperatura, cielo y viento (settings = forzado; si no, el tiempo real de host.weather(); sin dato 15 °C y despejado)
      const real = Clima.lectura(demo && !forzado("temp") ? null : (host && host.weather ? host.weather() : null), ahora)
      const dtc = Math.min(120, Math.max(1, (ahora - Math.max(L.t, ahora - 120000)) / 1000))
      tempSuave = forzado("temp") ? Number(settings.temp) : Clima.suavizar(tempSuave, real.temp, dtc, 1800)
      const hora = forzado("hora") ? Number(settings.hora) : d.getHours() + d.getMinutes() / 60
      const nombreEst = forzado("estacion") ? String(settings.estacion) : (demo ? "ninguna" : "")
      const kmh = forzado("viento") ? Number(settings.viento) : real.kmh
      const cie = forzado("cielo") ? Clima.cieloForzado(settings.cielo) : real.cielo
      L.clima = Clima.calcular({ ms: ahora, hora: hora, temp: tempSuave, cielo: cie || real.cielo, estacion: nombreEst, kmh: kmh,
                                  viento: Clima.viento(kmh, forzado("vientoDir") ? Number(settings.vientoDir) : real.dir) })
      st.temp = tempSuave
      st.viento = L.clima.ven   // F7b: el pienso deriva con el viento (koi.js)
      // F4 (D4): farolillos todo el dia en las fechas fijas; fuegos el 1-ene 00:00-00:10 (pueden empezar hasta 20 s tarde)
      L.fe = { far: Re.farolillos(d, forzado("fecha") ? String(settings.fecha) : ""), fue: forzado("fuegos") ? !!settings.fuegos : Re.fuegos(d) }
      if (L.t > 0) avisosVista.reload()   // red de seguridad por si el reemplazo atomico de live.json se come la vigilancia
      L.t = ahora; L.cfg = momentoCfg + claveClima
      claves = null
    }
    const m = L.m
    st.noche = m[1]
    const n = m[1] > 0.5
    if (noche !== n) noche = n
    let u = Koi.uniformes(st, m[0], m[1])
    u = Pu.ajustar(u, st, Koi, { fijo: demo || !!(settings && settings.quieto), reloj: reloj, faseLuna: L.fase, clima: L.clima, temp: tempSuave })
    if (cr) u = Cr.uniformes(cr, st, u, ctxCr())
    if (re) u = Re.uniformes(re, st, u, ctxRe())
    u = Al.uniformes(al, st, u, Koi)   // F5: siempre las mismas claves (ceros con el album cerrado)
    // settings.prueba (solo para medir): "sinPintar" calcula todo y no toca el shader; "soloTiempo" solo cambia `time`
    const prueba = settings && settings.prueba ? String(settings.prueba) : ""
    if (prueba === "sinPintar") return
    // solo se reasignan las uniformes que cambian (cada asignacion cuesta un recorrido del grafo de escena)
    const s = sh, pv = prev
    if (!claves) claves = Object.keys(u)
    const ks = claves
    if (prueba !== "soloTiempo") for (let i = 0; i < ks.length; i++) {
      const k = ks[i], a = u[k], p = pv[k]
      if (!a || (p && p[0] === a[0] && p[1] === a[1] && p[2] === a[2] && p[3] === a[3])) continue
      pv[k] = a
      s[k] = Qt.vector4d(a[0], a[1], a[2], a[3])
    }
    const tw = prueba === "soloTiempo" ? reloj : Math.floor(reloj / paso) * paso
    if (s.time !== tw) s.time = tw
    // F9: la subsuperficie que aun no ha tomado el relevo recibe todo (sin filtrar por cambios: dura pocos fotogramas)
    const sp = subQuiere && !subListo && subLoader.item ? subLoader.item.pond.sh : null
    if (sp && sp !== s) {
      for (let i = 0; i < ks.length; i++) { const a = u[ks[i]]; if (a) sp[ks[i]] = Qt.vector4d(a[0], a[1], a[2], a[3]) }
      sp.time = tw
      if (!subEscrito) subEscrito = true
    }
  }

  // shader completo solo mientras hace falta (y 1,5 s despues); calentado 3 s al arrancar para que el cambio no tire de la pipeline en caliente
  function actualizarShader(ahora) {
    if ((cr && Cr.pesado(cr)) || (re && Re.pesado(re))) pesadoHasta = Math.max(pesadoHasta, ahora + 1500)
    if (al) pesadoHasta = Math.max(pesadoHasta, ahora + 500)   // F5: el album solo esta en el shader completo
    var c = ahora < pesadoHasta
    if (c !== completo) completo = c
  }

  // fps del siguiente fotograma (reloj.js: plan)
  function planificar(ahora) {
    if (!st) return
    // la onda mas reciente que pide fps (los «besos» del calor, F2, llevan `calma` y se pintan a los fps de siempre)
    var o = -1
    for (var i = st.ondas.length - 1; i >= 0; i--) if (!st.ondas[i].calma) { o = st.ondas[i].edad; break }
    var p = Reloj.plan({ cfg: fpsCfg, noche: noche, fpsNoche: fpsNoche, fpsToque: fpsToque, siesta: siesta,
                         granos: st.granos.length, onda: o, hundiendo: !!st.hundiendo, cortejo: !!st.cortejo, corto: (!!cr && Cr.corto(cr)) || (!!re && Re.corto(re)),
                         ocio: (ahora - Math.max(ultimoToque, toqueInicio)) / 1000 })
    var fps = al ? 12 : p.fps   // F5: 12 fps con el album abierto; al cerrarse, el ritmo de siempre
    if (fps !== fpsAct) fpsAct = fps
    paso = p.paso
  }
  onToqueInicioChanged: if (st) planificar(Date.now())

  Timer {
    id: reloj1
    interval: Math.round(1000 / root.fpsAct)
    repeat: true
    running: root.shown && !root.cubierto && root.st !== null
    onRunningChanged: if (running) { root.ultimo = Date.now(); root.planificar(root.ultimo) }
    onTriggered: {
      if (root.settings && root.settings.prueba === "vacio") return   // solo para medir: el Timer sin trabajo
      var ahora = Date.now()
      var dt = (ahora - root.ultimo) / 1000
      root.ultimo = ahora
      if (dt > 0.75) dt = interval / 1000
      root.reloj += dt
      if (root.al) {   // F5: con el album abierto el agua sigue (reloj) pero peces, criaturas y reacciones se quedan quietos
        if (!Al.step(root.al, dt)) root.al = null
      } else {
        Koi.step(root.st, dt, ahora)
        if (root.cr) Cr.step(root.cr, root.st, dt, root.ctxCr())
        if (root.re) Re.step(root.re, root.st, dt, root.ctxRe())
      }
      root.actualizarShader(ahora)
      root.planificar(ahora)
      root.aplicar()
    }
  }

  // ---- F5: album. En el agua = ni pez ni nenufar (esos ya tienen su toque)
  function enAgua(tx, ty) {
    if (!st) return false
    if (cr && Cr.sobreNenufar(cr, st, tx, ty) >= 0) return false
    return !Cr.pezEn(st, Koi, tx, ty)
  }
  function abrirAlbum() {
    if (!st || al) return
    al = Al.crear(Koi, st, Date.now())
    var ahora = Date.now()
    ultimoToque = ahora; actualizarShader(ahora); planificar(ahora); aplicar()
  }
  // con fundido (toque, pulsacion, 30 s) o de golpe (fuera de la vista, pantalla apagada, edicion/hojas)
  function cerrarAlbum(fundido) {
    if (!al) return
    if (fundido) { Al.cerrar(al); return }
    al = null
    if (st && sh) aplicar()   // que el ultimo fotograma no se quede con la ficha
  }
  onCubiertoChanged: if (cubierto) cerrarAlbum(false)
  // el inicio pasa a edicion con una pulsacion de 0,5 s en cualquier sitio (LongPressEdit): una pulsacion que empieza en el agua (o con el
  // album abierto) se reserva para el album (host.claimHold, parche omamobile-tablet); fuera del agua el inicio sigue entrando en edicion
  function reservar(pos) {
    if (!host || !host.claimHold) return
    var tx = pos.x / escala, ty = pos.y / escala
    host.claimHold(al || enAgua(tx, ty) ? 900 : 0)
  }

  // toque -> coordenadas de arte: nenufar / pez / luna / piedrecita (criaturas.js) o, si no es nada de eso, pienso + onda (koi.js)
  TapHandler {
    id: toques
    enabled: !root.editing && root.st !== null
    longPressThreshold: 0.6
    onPressedChanged: if (pressed) root.reservar(point.position); else if (root.host && root.host.claimHold) root.host.claimHold(0)
    onLongPressed: {
      var p = point.position
      if (root.al) root.cerrarAlbum(true)
      else if (root.enAgua(p.x / root.escala, p.y / root.escala)) root.abrirAlbum()
    }
    onTapped: function (ep) {
      var tx = ep.position.x / root.escala, ty = ep.position.y / root.escala
      if (root.al) {   // F5: tercio izquierdo/derecho pasa de ficha, el centro cierra
        if (root.al.abierto) Al.tocar(root.al, tx, root.artW)
        root.ultimoToque = Date.now()
        root.aplicar()
        return
      }
      var r = root.cr ? Cr.tocar(root.cr, root.st, tx, ty, Koi, root.ctxCr()) : { comer: true }
      if (r.comer) Koi.tocar(root.st, tx, ty)
      root.ultimoToque = Date.now()
      root.actualizarShader(root.ultimoToque)
      root.planificar(root.ultimoToque)
      root.aplicar()
    }
  }

  // ---- dibujo: en la subsuperficie (normal) o dentro de la escena (cubierto, o settings.sub false)
  // Al cambiar de destino se reescriben todas las uniformes en el nuevo ShaderEffect.
  function rehacerDestino() {
    var d = enSub ? (subLoader.item ? subLoader.item.pond.sh : null) : (enEscena.item ? enEscena.item.sh : null)
    if (d === sh) return
    sh = d
    claves = null
    prev = ({})
    aplicar()
  }
  onEnSubChanged: Qt.callLater(rehacerDestino)

  Loader {
    id: subLoader
    anchors.fill: parent
    active: root.conSub
    onLoaded: root.rehacerDestino()
    sourceComponent: Component {
      // wl_subsurface (desync) hija de la superficie del inicio: sigue a la pagina al deslizar; sin entrada (los toques van al TapHandler).
      WindowContainer {
        property alias pond: sp
        visible: root.subQuiere
        window: Window {
          color: "transparent"
          flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput
          onFrameSwapped: root.subEntrego()
          Estanque {
            id: sp
            anchors.fill: parent
            visible: root.subEscrito   // transparente (se ve la escena de debajo) hasta tener uniformes
            artW: Math.max(1, root.artW)
            artH: Math.max(1, root.artH)
            escala: root.escala
            redondear: true
            radio: root.radio
            completo: root.completo
          }
        }
      }
    }
  }

  Loader {
    id: enEscena
    anchors.fill: parent
    active: !root.enSub
    onLoaded: root.rehacerDestino()
    sourceComponent: Component {
      Estanque {
        artW: Math.max(1, root.artW)
        artH: Math.max(1, root.artH)
        escala: root.escala
        redondear: false
        completo: root.completo
      }
    }
  }
}
