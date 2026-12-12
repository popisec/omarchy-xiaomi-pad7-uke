// uke.avisos — servidor de avisos táctil de la uke (Xiaomi Pad 7).
//
// Es un clon de omarchy.notifications (manifest: omarchy.clonedFrom): al
// activarlo, el shell apaga el original y le pasa todo lo que lo nombraba
// (el DND de la barra, los atajos `notifications.*`). Solo un proceso puede
// tener org.freedesktop.Notifications, así que el NotificationServer se crea
// un momento después de cargar, cuando el original ya se ha ido.
//
// Estado en los mismos ficheros que Omarchy (~/.local/state/omarchy/
// notifications/{live,history,quiet}.json, con Store.js de Omarchy, MIT): el
// panel de omamobile y el contador de la barra siguen leyendo lo de siempre, y
// volver al original conserva el historial. Plan:
// docs/planes/PLAN-NOTIFICACIONES-20261206.md.

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Services.Notifications
import qs.Commons

import "omarchy/Store.js" as Store
import "omarchy/Security.js" as Security
import "omarchy/Markup.js" as Markup
import "omarchy/Delivery.js" as Delivery
import "Model.js" as Model
import "Reglas.js" as Reglas

Item {
  id: service

  // Inyectados por omarchy-shell.
  property var shell: null
  property var manifest: null

  readonly property string backend: "uke.avisos"
  readonly property string version: "0.2.0"

  // ------------------------------------------------------------- no molestar
  property bool doNotDisturb: false
  function setDoNotDisturb(value) {
    var on = !!value
    if (on === doNotDisturb) return
    doNotDisturb = on
    saveSoon("quiet")
  }

  // ------------------------------------------------------------- estado vivo
  //
  // Los objetos Notification viven en un mapa JS, nunca en el modelo: un QObject
  // en un rol de ListModel queda colgando cuando el servidor lo destruye.
  property var refs: ({})
  property int keySeed: 0
  property double nowMs: Date.now()
  // Tarjetas en pantalla como máximo (3: decisión del dueño, 6-dic); la más vieja pasa al historial.
  readonly property int maxVisible: 3
  // Avisos que salieron de la pila por arriba de 3 desde que se vació (la píldora «+N más»).
  property int overflow: 0
  // Una tarjeta con el dedo encima, el menú abierto o escribiendo: no caduca.
  property string replyingKey: ""

  ListModel { id: popups }
  readonly property alias popupModel: popups

  function nextKey() {
    keySeed += 1
    return "u" + Date.now().toString(36) + keySeed.toString(36)
  }

  function indexOfKey(key) {
    for (var i = 0; i < popups.count; i++) if (popups.get(i).key === key) return i
    return -1
  }

  function keyForOriginal(id) {
    if (!id) return ""
    for (var k in refs) if (refs[k] && refs[k].id === id) return k
    return ""
  }

  function keyForApp(app) {
    for (var i = 0; i < popups.count; i++) if (popups.get(i).app === app) return String(popups.get(i).key)
    for (var j = 0; j < liveEntries.length; j++) if (liveEntries[j].app === app) return String(liveEntries[j].key)
    return ""
  }

  // «+N más»: abre el panel de avisos de la derecha (la hoja de ajustes rápidos de omamobile,
  // que lleva el historial y la tarjeta de música) y quita la pila: lo que había queda en el panel.
  // Con shell.summon desde el plugin el panel no llegaba a abrirse (probado el 10-dic: summon existe y no abría);
  // por el IPC del shell, sí.
  function openPanel() {
    while (popups.count > 0) finishClose(String(popups.get(0).key), "expired", true)
    Quickshell.execDetached(["omarchy-shell", "-q", "shell", "summon", "omamobile.quicksettings", JSON.stringify({ source: "uke.avisos" })])
    return true
  }

  function rowOf(key) {
    var i = indexOfKey(key)
    return i >= 0 ? popups.get(i) : null
  }

  // Lo que la tarjeta necesita además de lo que guarda Store.js. Todas las filas
  // llevan todos los roles (un ListModel fija sus roles con la primera fila).
  function extend(row, n) {
    var hints = n && n.hints ? n.hints : {}
    var actions = senderActions(n)
    var deeds = Delivery.deeds(row, actions)
    row.progress = Model.progressOf(hints)
    row.category = Model.hintText(hints, "category", 48)
    row.hasDefault = hasDefaultAction(n)
    row.hasReply = !!(n && n.hasInlineReply)
    row.replyHint = n && n.inlineReplyPlaceholder ? String(n.inlineReplyPlaceholder).slice(0, 80) : ""
    row.resident = !!(n && n.resident)
    row.deedsJson = JSON.stringify(deeds)
    row.stack = 1
    row.live = !!n
    row.renewed = 0
    return row
  }

  function senderActions(n) {
    var out = []
    if (!n || !n.actions) return out
    for (var i = 0; i < Math.min(n.actions.length, Security.MAX_ACTIONS); i++) {
      var a = n.actions[i]
      var id = String(a.identifier || "")
      if (!id || id === "default" || id.length > Security.MAX_ACTION_ID) continue
      var label = Security.bounded(String(a.text || id), Security.MAX_ACTION_LABEL)
      if (/^settings$/i.test(label) || /^settings$/i.test(id)) continue
      // inline-reply es la respuesta en línea, no un botón.
      if (id === "inline-reply") continue
      out.push({ id: id, text: label })
    }
    return out
  }

  function hasDefaultAction(n) {
    if (!n || !n.actions) return false
    for (var i = 0; i < n.actions.length; i++) if (String(n.actions[i].identifier) === "default") return true
    return false
  }

  // ------------------------------------------------------------- pantalla completa
  readonly property bool fullscreenNow: {
    var mon = Hyprland.focusedMonitor
    var ws = mon ? mon.activeWorkspace : null
    return !!(ws && ws.hasFullscreen === true)
  }

  // ------------------------------------------------------------- llegada
  function handleNotification(n) {
    nowMs = Date.now()
    var known = keyForOriginal(n.id)
    var row = Store.snapshot(n, known, NotificationUrgency)
    var rule = Reglas.ruleFor(rules, row.app)
    // Regla «unaFila» (batería): todos los avisos de esa app son la misma tarjeta y la misma fila del panel.
    if (!known && rule.unaFila) known = keyForApp(row.app)
    var key = known || nextKey()
    row.key = key
    row.groupKey = Markup.regroup(row)
    extend(row, n)

    row.duration = rule.duracion > 0 && row.urgency !== 2 ? rule.duracion
                 : Model.durationFor(row.urgency, row.expireTimeout, row.sticky, row.resident, row.hasReply)

    // Sin esto el objeto se destruye al volver de este manejador.
    n.tracked = true
    var previous = refs[key]
    var next = Object.assign({}, refs)
    next[key] = n
    refs = next
    if (previous !== n) {
      // «unaFila»: el aviso anterior de la app queda sustituido por este.
      if (previous) { try { previous.tracked = false } catch (e) {} }
      watch(n, key)
    }

    var at = indexOfKey(key)
    // Regla «callar»: fuera del todo (ni tarjeta ni historial). Lo usa la batería de Omarchy, que ya avisa el vigía.
    if (Reglas.silenced(rule, row.summary) && !row.code && indexOfKey(key) < 0) {
      storeDrop(key)
      release(key, "")
      return
    }
    var quiet = Delivery.quietReason(row, doNotDisturb && !rule.saltaNoMolestar, fullscreenNow)
    // Con una app a pantalla completa (Tutor, vídeo) lo crítico (batería al 5 %) sí sale; con No molestar, no.
    if (quiet === "fullscreen" && row.urgency === 2) quiet = ""
    if (!quiet && Model.isMuted(mutes, row.app, Date.now() / 1000) && !row.code) quiet = "muted"
    if (!quiet && !rule.emergente && !row.code) quiet = "rule"

    if (quiet && at < 0) {
      // Callado: al historial (salvo efímeros o regla), sin tarjeta.
      if (!Delivery.isEphemeral(row) && rule.historial) storeRecord(row, quiet === "rule" || quiet === "muted" ? "silenced" : quiet)
      storeDrop(key)
      release(key, "")
      return
    }

    if (rule.historial && !row.transient) storePut(row)
    else storeDrop(key)

    if (at >= 0) {
      applyRow(at, row)            // actualización en sitio (progreso, replaces_id)
      return
    }

    // Agrupado: otra tarjeta de la misma app en pantalla se funde en esta.
    var stack = 1
    for (var i = popups.count - 1; i >= 0; i--) {
      var other = popups.get(i)
      if (other.groupKey === row.groupKey && !other.hasReply && !other.resident && other.progress < 0
          && !row.hasReply && row.progress < 0 && !other.code && other.urgency !== 2) {
        stack += other.stack
        finishClose(other.key, "replaced", true)
      }
    }
    row.stack = stack
    Qt.callLater(function() {
      if (service.indexOfKey(key) >= 0 || !service.refs[key]) return
      popups.insert(0, row)
      while (popups.count > service.maxVisible) {
        var old = popups.get(popups.count - 1)
        service.finishClose(old.key, "expired", true)
        service.overflow += 1
      }
    })
  }

  function applyRow(at, row) {
    var current = popups.get(at)
    for (var role in row) {
      if (role === "stack") continue
      if (current[role] !== row[role]) popups.setProperty(at, role, row[role])
    }
    popups.setProperty(at, "renewed", Date.now())
  }

  function watch(n, key) {
    n.closed.connect(function() {
      if (service.refs[key] !== n) return
      var next = Object.assign({}, service.refs)
      delete next[key]
      service.refs = next
      // El emisor la retira: fuera de la pantalla, al historial como cerrada.
      if (service.indexOfKey(key) >= 0) service.finishClose(key, "closed", false)
    })
    // Un replaces_id cambia este mismo objeto: se vuelve a leer una vez por ráfaga.
    var queued = false
    var again = function() {
      if (queued) return
      queued = true
      Qt.callLater(function() {
        queued = false
        if (service.refs[key] === n) service.handleNotification(n)
      })
    }
    var signals = [n.summaryChanged, n.bodyChanged, n.appNameChanged, n.appIconChanged, n.imageChanged,
                   n.urgencyChanged, n.expireTimeoutChanged, n.hintsChanged, n.actionsChanged,
                   n.hasInlineReplyChanged]
    for (var i = 0; i < signals.length; i++) signals[i].connect(again)
  }

  // Soltar el objeto del emisor (avisa al emisor con el motivo).
  function release(key, reason) {
    var ref = refs[key]
    if (!ref) return
    var next = Object.assign({}, refs)
    delete next[key]
    refs = next
    try {
      if (reason === "expired") ref.expire()
      else if (reason) ref.dismiss()
      else ref.tracked = false
    } catch (e) {}
  }

  // ------------------------------------------------------------- salida
  //
  // La tarjeta anima su salida y luego llama aquí. Nunca se borra la fila desde
  // dentro del delegado que la pide: Qt.callLater.
  function finishClose(key, reason, now) {
    var go = function() {
      var at = service.indexOfKey(key)
      if (at >= 0) popups.remove(at)
      if (popups.count === 0) service.overflow = 0
      if (reason === "forget") service.storeDrop(key)
      else service.storeClose(key, reason)
      service.release(key, reason === "closed" ? "" : (reason === "forget" ? "dismissed" : reason))
    }
    if (now) go()
    else Qt.callLater(go)
  }

  function dismissKey(key) { finishClose(String(key), "dismissed", false) }

  // Tocar la tarjeta: --exec de Omarchy, la acción default, la ventana, el enlace, la app.
  function activate(key) {
    var row = rowOf(key)
    if (!row) return false
    var argv = Security.parseExecArgv(row.execArgv)
    var ref = refs[key]
    if (argv) {
      Util.execArgv(argv)
    } else if (ref && invokeOn(ref, "default")) {
      // hecho
    } else {
      var win = windowForPid(row.senderPid)
      if (win) focusWindow(win)
      else if (Markup.hostname(row.source)) Security.openExternalUrl("https://" + Markup.hostname(row.source) + "/")
      else if (String(row.link || "")) Security.openExternalUrl(String(row.link))
      else if (String(row.app || "") && row.app !== "notify-send" && row.app !== "omarchy-action")
        Util.execArgv(["omarchy-hyprland-focus-app", String(row.app)])
    }
    if (!row.resident) finishClose(key, "activated", false)
    return true
  }

  function invokeOn(ref, identifier) {
    if (!ref || !ref.actions) return false
    for (var i = 0; i < ref.actions.length; i++) {
      if (String(ref.actions[i].identifier) === identifier) {
        try { ref.actions[i].invoke(); return true } catch (e) { return false }
      }
    }
    return false
  }

  // Botón n de la tarjeta (código, --action de Omarchy o acción del emisor).
  function runDeed(key, index, keep) {
    var row = rowOf(key)
    if (!row) return false
    var deeds = []
    try { deeds = JSON.parse(row.deedsJson || "[]") } catch (e) {}
    var d = deeds[index]
    if (!d) return false
    if (d.kind === "code") {
      copySecret(d.value)
      // keep: la tarjeta enseña «Copiado» un momento y se cierra ella sola.
      if (!keep) finishClose(key, "activated", false)
      return true
    }
    if (d.kind === "exec") {
      var list = Security.parseExecActions(row.execActions) || []
      var item = list[d.value]
      if (!item) return false
      Util.execArgv(item.argv)
      finishClose(key, "activated", false)
      return true
    }
    var ok = invokeOn(refs[key], String(d.value))
    if (ok && !row.resident) finishClose(key, "activated", false)
    return ok
  }

  // Respuesta en línea (hasInlineReply / sendInlineReply).
  function sendReply(key, text) {
    var ref = refs[key]
    var value = String(text || "").trim()
    if (!ref || !value) return false
    try { ref.sendInlineReply(value) } catch (e) { console.warn("uke.avisos: reply falló: " + e); return false }
    replyingKey = ""
    keyboard(false)
    finishClose(key, "activated", false)
    return true
  }

  function keyboard(show) {
    Quickshell.execDetached(["omarchy-shell", "-q", "omarkyy.tablet", show ? "show" : "hide"])
  }

  // ------------------------------------------------------------- ventanas
  function windowForPid(pid) {
    var p = Number(pid) || 0
    if (p <= 0) return null
    var list = Hyprland.toplevels ? Hyprland.toplevels.values : []
    for (var i = 0; i < list.length; i++) {
      var o = list[i] && list[i].lastIpcObject
      if (o && Number(o.pid) === p) return o
    }
    return null
  }

  function focusWindow(win) {
    if (!win || !/^0x[0-9a-f]+$/i.test(String(win.address || ""))) return
    Hyprland.dispatch('hl.dsp.focus({window = hl.get_window("address:' + win.address + '")})')
  }

  // ------------------------------------------------------------- portapapeles
  Process { id: clipProc }
  function copySecret(text) {
    var v = String(text || "")
    if (!v || v.length > 64) return
    clipProc.running = false
    clipProc.command = ["wl-copy", "--sensitive", "--", v]
    clipProc.running = true
  }
  function copyText(text) {
    var v = String(text || "").slice(0, 8192)
    if (!v) return
    clipProc.running = false
    clipProc.command = ["wl-copy", "--", v]
    clipProc.running = true
  }

  // ------------------------------------------------------------- reglas y silencios
  readonly property string configDir: Quickshell.env("HOME") + "/.config/uke-avisos"
  readonly property string ownStateDir: Quickshell.env("HOME") + "/.local/state/uke-avisos"
  property var rules: ({ apps: {} })
  property var mutes: ({})

  FileView {
    id: rulesFile
    path: service.configDir + "/reglas.json"
    watchChanges: true
    printErrors: false
    onLoaded: service.rules = Reglas.parseRules(text())
    onLoadFailed: service.rules = ({ apps: {} })
    onFileChanged: reload()
  }

  FileView {
    id: mutesFile
    path: service.storeReady ? service.ownStateDir + "/silencios.json" : ""
    atomicWrites: true
    printErrors: false
    onLoaded: service.mutes = Model.parseMutes(text(), Date.now() / 1000)
  }

  function muteApp(app, minutes) {
    mutes = Model.withMute(mutes, app, minutes, Date.now() / 1000)
    mutesFile.setText(JSON.stringify(mutes) + "\n")
  }

  // ------------------------------------------------------------- servidor
  //
  // Se crea 1,5 s después de cargar: al activar el clon, el shell destruye el
  // original en el mismo ciclo y su nombre D-Bus tarda un poco en soltarse.
  property bool serverWanted: false
  Timer { interval: 1500; running: true; onTriggered: service.serverWanted = true }

  LazyLoader {
    id: serverLoader
    active: service.serverWanted
    NotificationServer {
      keepOnReload: false
      imageSupported: true
      actionsSupported: true
      bodyMarkupSupported: true
      bodyHyperlinksSupported: true
      persistenceSupported: true
      inlineReplySupported: true
      onNotification: function(n) { service.handleNotification(n) }
    }
  }

  // ------------------------------------------------------------- tarjetas
  Popups { service: service }

  Timer {
    // Solo para el «hace X min» de las tarjetas abiertas.
    interval: 30000
    repeat: true
    running: popups.count > 0
    onTriggered: service.nowMs = Date.now()
  }

  // ------------------------------------------------------------- ficheros (formato de Omarchy)
  readonly property string stateDir: Quickshell.env("HOME") + "/.local/state/omarchy/notifications"
  property bool storeReady: false
  property bool liveLoaded: false
  property bool historyLoaded: false
  property bool quietLoaded: false
  property var liveEntries: []
  property var historyEntries: []
  property var unsaved: ({})

  function storePut(row) {
    if (row.transient) { storeDrop(row.key); return }
    liveEntries = Store.putLive(liveEntries, Store.persistable(row))
    saveSoon("live")
  }
  function storeClose(key, reason) {
    var entry = Store.liveEntry(liveEntries, key)
    if (!entry) return
    storeDrop(key)
    storeRecord(entry, reason)
  }
  function storeDrop(key) {
    if (!Store.liveEntry(liveEntries, key)) return
    liveEntries = Store.dropLive(liveEntries, key)
    saveSoon("live")
  }
  function storeRecord(row, reason) {
    var now = Date.now() / 1000
    historyEntries = Store.addHistory(historyEntries, Store.closedEntry(row, reason, now), now)
    saveSoon("history")
  }
  function forgetHistory(key) {
    var before = historyEntries.length
    historyEntries = historyEntries.filter(function(e) { return e.key !== key })
    if (historyEntries.length !== before) saveSoon("history")
    return historyEntries.length !== before
  }
  function currentHistory() {
    var kept = Store.retain(historyEntries, Date.now() / 1000)
    if (kept.length !== historyEntries.length) { historyEntries = kept; saveSoon("history") }
    return kept
  }
  function saveSoon(file) {
    var u = Object.assign({}, unsaved)
    u[file] = true
    unsaved = u
    if (!saveTimer.running) saveTimer.start()
  }
  Timer { id: saveTimer; interval: 250; onTriggered: service.flushStore() }
  function flushStore() {
    var u = Object.assign({}, unsaved)
    if (u.live && liveLoaded) { delete u.live; liveFile.setText(Store.serialise(liveEntries)) }
    if (u.history && historyLoaded) { delete u.history; historyFile.setText(Store.serialise(historyEntries)) }
    if (u.quiet && quietLoaded) { delete u.quiet; quietFile.setText(Store.serialiseQuiet({ dnd: doNotDisturb })) }
    unsaved = u
  }

  // Lo que quedó «en pantalla» de la sesión anterior (de este plugin o del de
  // Omarchy) pasa al historial: sus emisores ya no están para responder.
  function loadLive(text) {
    if (liveLoaded) return
    var stored = Store.parseLive(text)
    liveLoaded = true
    var now = Date.now() / 1000
    for (var i = 0; i < stored.length; i++)
      historyEntries = Store.addHistory(historyEntries, Store.closedEntry(stored[i], "expired", now), now)
    liveEntries = liveEntries.filter(function(e) { return !!service.refs[e.key] })
    saveSoon("live")
    if (stored.length) saveSoon("history")
  }
  function loadHistory(text) {
    if (historyLoaded) return
    historyEntries = Store.retain(historyEntries.concat(Store.parseHistory(text)), Date.now() / 1000)
    historyLoaded = true
    saveSoon("history")
  }
  function loadQuiet(text) {
    if (quietLoaded) return
    var read = Store.parseQuiet(text)
    if (read) doNotDisturb = read.dnd
    quietLoaded = true
  }

  FileView {
    id: liveFile
    path: service.storeReady ? service.stateDir + "/live.json" : ""
    atomicWrites: true
    printErrors: false
    onLoaded: service.loadLive(text())
    onLoadFailed: service.loadLive("")
  }
  FileView {
    id: historyFile
    path: service.storeReady ? service.stateDir + "/history.json" : ""
    atomicWrites: true
    printErrors: false
    onLoaded: service.loadHistory(text())
    onLoadFailed: service.loadHistory("")
  }
  FileView {
    id: quietFile
    path: service.storeReady ? service.stateDir + "/quiet.json" : ""
    atomicWrites: true
    printErrors: false
    onLoaded: service.loadQuiet(text())
    onLoadFailed: service.loadQuiet("")
  }

  Process {
    id: storePrepare
    command: ["bash", "-c",
      "umask 077\n" +
      "for dir in \"$1\" \"$2\"; do mkdir -p -- \"$dir\" && chmod 700 -- \"$dir\" || exit 1; done\n" +
      "for name in live.json history.json quiet.json; do f=$1/$name\n" +
      "  [[ -L $f ]] && rm -f -- \"$f\"\n" +
      "  if [[ -f $f ]]; then chmod 600 -- \"$f\"; elif [[ ! -e $f ]]; then : >\"$f\"; fi\n" +
      "done\n" +
      "[[ -e $2/silencios.json ]] || echo '{}' >\"$2/silencios.json\"\n",
      "uke-avisos-state", service.stateDir, service.ownStateDir]
    onExited: function(code) { service.storeReady = code === 0 }
  }

  Component.onCompleted: storePrepare.running = true
  Component.onDestruction: {
    flushStore()
    // Al apagar el plugin (vuelta a Omarchy), lo que estaba en pantalla queda en live.json
    // y el original lo restaura.
  }

  // ------------------------------------------------------------- IPC
  //
  // El mismo target que el original («notifications»), con sus métodos, más
  // los nuevos: forget, clear, list, reply, action, mute, backend.
  function runShortcut(method) {
    if (typeof ipc[method] !== "function") return false
    ipc[method]()
    return true
  }

  function newestKey() { return popups.count > 0 ? String(popups.get(0).key) : "" }

  function listJson() {
    var live = []
    for (var i = 0; i < popups.count; i++) {
      var r = popups.get(i)
      live.push({ key: r.key, app: r.app, appIcon: r.appIcon, summary: r.summary, bodyLine: r.bodyLine,
                  urgency: r.urgency, ts: r.ts, progress: r.progress, glyph: r.glyph, execArgv: r.execArgv })
    }
    return JSON.stringify({ backend: backend, dnd: doNotDisturb, groups: Model.grouped(live, currentHistory()) })
  }

  ShellIpc {
    id: ipc
    target: "notifications"

    function ping(): string { return "ok" }
    function backend(): string { return service.backend + " " + service.version }
    function isDnd(): string { return service.doNotDisturb ? "on" : "off" }
    function toggleDnd(): string { service.setDoNotDisturb(!service.doNotDisturb); return isDnd() }
    function setDnd(value: string): string {
      var v = String(value || "").toLowerCase()
      service.setDoNotDisturb(v === "true" || v === "1" || v === "on" || v === "yes")
      return isDnd()
    }
    function act(): string {
      var k = service.newestKey()
      if (!k) return "none"
      service.activate(k)
      return "ok"
    }
    function dismissOne(): string {
      var k = service.newestKey()
      if (!k) return "none"
      service.finishClose(k, "dismissed", true)
      return "ok"
    }
    function dismissAll(): string {
      while (popups.count > 0) service.finishClose(String(popups.get(0).key), "dismissed", true)
      return "ok"
    }
    function invokeLast(): string { return act() }
    function invokeAction(n: int): string {
      var k = service.newestKey()
      return k && service.runDeed(k, n - 1) ? "ok" : "none"
    }
    function keyboard(): string { return "none" }
    function showHistory(): string { return "none" }
    function dismiss(summary: string): string {
      var needle = String(summary || "")
      if (!needle) return "none"
      var keys = []
      for (var i = 0; i < popups.count; i++)
        if (String(popups.get(i).summary).indexOf(needle) !== -1) keys.push(String(popups.get(i).key))
      for (var j = 0; j < keys.length; j++) service.finishClose(keys[j], "dismissed", true)
      return keys.length ? "ok" : "none"
    }
    function count(): string { return String(popups.count) }
    function more(): string { return service.overflow > 0 || popups.count > 0 ? (service.openPanel() ? "ok" : "none") : "none" }
    function expand(): string { return "collapsed" }

    // Nuevos (el panel de omamobile ya llama a forget y clear).
    function forget(key: string): string {
      var k = String(key || "")
      if (service.indexOfKey(k) >= 0) { service.finishClose(k, "forget", true); return "ok" }
      return service.forgetHistory(k) ? "ok" : "none"
    }
    function clear(): string {
      service.historyEntries = []
      service.saveSoon("history")
      return "ok"
    }
    function list(): string { return service.listJson() }
    function reply(key: string, text: string): string { return service.sendReply(String(key), text) ? "ok" : "none" }
    function action(key: string, n: int): string { return service.runDeed(String(key), n - 1) ? "ok" : "none" }
    function tap(key: string): string { return service.activate(String(key || service.newestKey())) ? "ok" : "none" }
    function mute(app: string, minutes: int): string { service.muteApp(app, minutes); return JSON.stringify(service.mutes) }
    function probe(): string {
      var rows = []
      for (var i = 0; i < popups.count; i++) {
        var r = popups.get(i)
        rows.push({ key: r.key, app: r.app, summary: r.summary, progress: r.progress, hasReply: r.hasReply,
                    stack: r.stack, deeds: r.deedsJson, image: r.image ? "sí" : "", duration: r.duration })
      }
      return JSON.stringify({ backend: service.backend, version: service.version, server: serverLoader.active,
        dnd: service.doNotDisturb, fullscreen: service.fullscreenNow, toasts: popups.count, overflow: service.overflow, rows: rows,
        shellSummon: !!(service.shell && typeof service.shell.summon === "function"),
        live: service.liveEntries.length, history: service.historyEntries.length, mutes: service.mutes })
    }
  }
}
