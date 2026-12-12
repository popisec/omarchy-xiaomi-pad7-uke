// SPDX-License-Identifier: MIT
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.Commons

// Tailscale en el inicio (uke), a partir del widget de barra cjkaufman.omascale.
// 0.2 (6-dic-2026): diseño elegido por el dueño = «A · Lista pulida» (docs/diseno/20261206-tailscale-widget/ronda1/A.html)
// con un botón «Rutas» que abre la constelación de la propuesta B: cada máquina unida a la uke por una línea que dice por
// dónde va (directo por la red o por un relé DERP de Tailscale) y la salida a internet (directa o por un nodo de salida).
// Tocar una máquina en la constelación abre su ficha (IP, ruta, latencia, tráfico, visto, ofrece salida; Copiar IP, Usar
// como salida). En la lista, tocar copia la IP.
// Límite: Tailscale solo dice qué nodo de salida usa la propia uke; el de las otras máquinas no se publica en el tailnet.
// Estado y ping por el backend de OmaScale; conectar, nodo de salida y copiar, directos (sin avisos). Con host.run (una orden a la vez y una cada 2 s, con cola). Sondea cada 15 s
// mientras se ve. Desconectar pide un segundo toque: la tablet se administra por Tailscale.
// 0.5 (10-dic-2026, el dueño: «que sea un cuadradito»): a 1×1 es un icono con el estado (anillo verde/gris y «en línea»);
// a 1×1 y a 2×2 tocarlo abre la tarjeta entera (lista, rutas, salida, interruptor) en una hoja sobre el inicio.
Item {
  id: widget

  property var host: null
  property var settings: ({})
  property bool editing: false
  property bool shown: true
  property int cellsWide: 3
  property int cellsHigh: 3

  // ---------- colores (Tokyo Night, como la maqueta A)
  readonly property color cBg: "#1a1b26"
  readonly property color cLine: "#292e42"
  readonly property color cSurf: "#24283b"
  readonly property color cFg: "#c0caf5"
  readonly property color cDim: "#8a93bd"
  readonly property color cFaint: "#565f89"
  readonly property color cOk: "#9ece6a"
  readonly property color cBad: "#f7768e"
  readonly property color cBlue: "#7aa2f7"
  readonly property color cCyan: "#7dcfff"
  readonly property color cPurple: "#bb9af7"
  readonly property color cAmber: "#e0af68"
  readonly property int touch: Math.max(44, Style.space(44))
  readonly property string font: Style.font.family
  readonly property string bin: (Quickshell.env("HOME") || "/home/omarchy") + "/.config/omarchy/plugins/cjkaufman.omascale/bin/omascale"
  readonly property bool compact: cellsHigh < 2 || cellsWide < 3
  // Un icono: una sola columna (1×1, 1×2…).
  readonly property bool tiny: cellsWide < 2
  // La copia que va dentro de la hoja no abre otra hoja.
  property bool inPopup: false
  property bool popupOpen: false

  // ---------- estado
  // host.cached no avisa al cambiar: solo sirve para arrancar con el último estado tras reconstruir la página.
  property var st: ({})
  property bool loaded: false
  onHostChanged: if (host && host.cached && host.cached.self !== undefined && st.self === undefined) { st = host.cached; loaded = true }

  readonly property bool connected: st.connected === true
  readonly property var me: st.self || {}
  readonly property var peers: {
    var list = (st.peers || []).slice()
    list.sort(function(a, b) {
      if (!!a.online !== !!b.online) return a.online ? -1 : 1
      if (!!a.active !== !!b.active) return a.active ? -1 : 1
      return String(a.hostname).localeCompare(String(b.hostname))
    })
    return list
  }
  readonly property var online: peers.filter(function(p) { return p.online })
  readonly property var offline: peers.filter(function(p) { return !p.online })
  readonly property var exitNodes: st.exit_nodes || []
  readonly property string exitName: me.active_exit_node_name || ""

  property string view: "lista"        // "lista" | "rutas"
  property var detail: null            // equipo con la ficha abierta (en «rutas»)
  property var latency: ({})           // ip -> «12ms · directo»
  property string message: ""
  property bool messageBad: false
  property bool armed: false
  property bool picking: false
  property var queue: []
  // Informes de la central (PC-PORTATIL, capas/5-servidores/PC-PORTATIL/tailnet-informes): cada equipo con el chivato manda cada
  // hora su propio nodo de salida (Tailscale no lo publica a los demás). {equipo: {salida, mullvad, ciudad, recibido…}}
  property var informes: ({})
  property double informesAt: 0
  readonly property string clave: (Quickshell.env("HOME") || "/home/omarchy") + "/.ssh/tailnet-informe"
  property string busyAction: ""     // «Conectando…» / «Desconectando…» mientras corre la orden

  // ---------- tipos de equipo (Tailscale no distingue servidor de PC)
  // settings.tipos puede añadir {"nombre": "servidor|pc|movil|windows|tablet"}.
  readonly property var knownTypes: ({ "PC-PORTATIL": "servidor", "usuario-pc01": "pc" })
  function typeOf(p) {
    var name = String(p && p.hostname || "")
    var extra = settings && settings.tipos ? settings.tipos : {}
    if (extra[name]) return extra[name]
    if (knownTypes[name]) return knownTypes[name]
    var os = String(p && p.os || "")
    if (os === "android" || os === "iOS" || os === "ios") return "movil"
    if (os === "windows") return "windows"
    return "pc"
  }
  function glyphOf(t) {
    return t === "servidor" ? "󰒋" : t === "movil" ? "󰄜" : t === "windows" ? "󰍲" : t === "tablet" ? "󰓶" : "󰍹"
  }
  function tintOf(t) {
    return t === "servidor" ? cPurple : t === "movil" ? cOk : t === "windows" ? cCyan : cBlue
  }

  // ---------- textos
  function mb(n) {
    var v = Number(n) || 0
    if (v >= 1e9) return (v / 1e9).toFixed(1) + " GB"
    if (v >= 1e6) return Math.round(v / 1e6) + " MB"
    if (v >= 1e3) return Math.round(v / 1e3) + " kB"
    return v + " B"
  }
  function ago(iso) {
    var t = Date.parse(String(iso || ""))
    if (!isFinite(t) || t < 946684800000) return ""
    var s = Math.max(0, (Date.now() - t) / 1000)
    if (s < 3600) return "hace " + Math.max(1, Math.round(s / 60)) + " min"
    if (s < 86400) return "hace " + Math.round(s / 3600) + " h"
    var d = Math.round(s / 86400)
    return "hace " + d + (d === 1 ? " día" : " días")
  }
  // Por dónde va el tráfico con ese equipo, según tailscaled visto desde la uke.
  function routeOf(p) {
    if (!p || !p.online) return { kind: "off", label: "apagado", long: "Apagado" + (ago(p && p.last_seen) ? " · visto " + ago(p.last_seen) : "") }
    if (p.cur_addr) return { kind: "direct", label: "directo", long: "Directo por " + p.cur_addr }
    if (p.active) return { kind: "relay", label: "relé " + (p.relay || "?"), long: "Por el relé DERP «" + (p.relay || "?") + "» de Tailscale" }
    return { kind: "idle", label: "en reposo", long: "Sin tráfico ahora · su relé de casa es «" + (p.relay || "?") + "»" }
  }

  // ---------- órdenes
  // args: orden de OmaScale (status, ping…). raw: argv tal cual (tailscale/wl-copy directos, sin el aviso que OmaScale
  // manda en toggle/copy/exit-node: el dueño no quiere avisos de lo que acaba de hacer él).
  function enqueue(args, after, raw) {
    queue = queue.concat([{ argv: raw ? args : [bin].concat(args), after: after || null }])
    pump()
  }
  // Resultado de una orden directa: código de salida y stderr.
  function rawResult(r, okText) {
    if (r && r.code === 0) { if (okText) say(okText, false) }
    else {
      var err = String((r && (r.stderr || r.stdout)) || "")
      say(/access denied|permission|operator|prefs write/i.test(err) ? "Tailscale no deja cambiarlo: falta permiso de operador" : ("Error: " + err.split("\n")[0].slice(0, 80)), true)
    }
    refresh()
  }
  function pump() {
    if (!host || queue.length === 0 || host.busy) return
    var job = queue[0]
    var ok = host.run(job.argv, function(r) {
      var data = null
      try { data = JSON.parse(r.stdout) } catch (e) {}
      if (job.after) job.after(data, r)
      pumpTimer.restart()
    }, { timeout: 15 })
    if (ok) queue = queue.slice(1)
    else pumpTimer.restart()
  }
  Timer { id: pumpTimer; interval: 2100; onTriggered: widget.pump() }

  function readReports() {
    if (queue.some(function(j) { return j.argv[0] === "ssh" })) return
    enqueue(["ssh", "-i", clave, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=20",
             "usuario@100.64.0.120", "leer"], function(data, r) {
      if (data && typeof data === "object") { widget.informes = data; widget.informesAt = Date.now() }
    }, true)
  }
  // El informe de un equipo, si lo hay: {texto, salida, edad (s), viejo}.
  function reportOf(p) {
    var name = String(p && p.hostname || "").toLowerCase()
    var r = informes[name]
    if (!r) return null
    var edad = Math.max(0, Date.now() / 1000 - (Number(r.recibido) || 0))
    var salida = String(r.salida || "")
    var lugar = [r.ciudad, r.pais].filter(function(x) { return !!x }).join(", ")
    return { salida: salida, edad: edad, viejo: edad > 4 * 3600,
             corto: salida ? "→ " + salida : "sin salida",
             texto: (salida ? "Sale por " + salida + (r.mullvad ? " (Mullvad" + (lugar ? ", " + lugar : "") + ")" : "") : "Salida directa, sin nodo de salida")
                    + " · informe " + agoSecs(edad) }
  }
  function agoSecs(s) {
    if (s < 90) return "de ahora"
    if (s < 3600) return "de hace " + Math.round(s / 60) + " min"
    if (s < 86400) return "de hace " + Math.round(s / 3600) + " h"
    return "de hace " + Math.round(s / 86400) + " d"
  }

  function refresh() {
    if (queue.some(function(j) { return j.argv[1] === "status" })) return
    enqueue(["status"], function(data, r) {
      if (data && typeof data === "object" && data.self !== undefined) {
        widget.st = data
        widget.loaded = true
        if (widget.detail) {
          var again = (data.peers || []).filter(function(p) { return p.id === widget.detail.id })[0]
          if (again) widget.detail = again
        }
        if (host) host.setCached(data)
      } else if (r && r.code !== 0) {
        widget.say("No se pudo leer Tailscale", true)
      }
    })
  }
  function say(text, bad) { message = text; messageBad = !!bad; messageTimer.restart() }
  Timer { id: messageTimer; interval: 4500; onTriggered: widget.message = "" }

  function toggle() {
    if (editing) return
    if (connected && !armed) { armed = true; armTimer.restart(); return }
    armed = false
    busyAction = connected ? "Desconectando…" : "Conectando…"
    enqueue(["/usr/bin/tailscale", connected ? "down" : "up"], function(data, r) { widget.busyAction = ""; widget.rawResult(r, "") }, true)
  }
  Timer { id: armTimer; interval: 4000; onTriggered: widget.armed = false }
  function setExit(target, name) {
    picking = false
    enqueue(["/usr/bin/tailscale", "set", "--exit-node=" + (target || "")], function(data, r) {
      widget.rawResult(r, target ? "Saliendo por " + (name || target) : "Salida directa, sin nodo")
    }, true)
  }
  function copy(p) {
    if (!p || !p.ipv4) return
    if (!/^[0-9a-f.:]+$/i.test(String(p.ipv4))) return
    enqueue(["/usr/bin/wl-copy", "--", String(p.ipv4)], function(data, r) {
      if (r && r.code === 0) widget.say("IP copiada: " + p.ipv4, false)
      else widget.say("No se pudo copiar", true)
    }, true)
  }
  function measure(p) {
    if (!p || !p.ipv4) return
    var ip = p.ipv4
    var l = Object.assign({}, latency); l[ip] = "midiendo…"; latency = l
    enqueue(["ping", ip], function(data) {
      var m = Object.assign({}, widget.latency)
      m[ip] = data && data.success ? data.latency + (data.direct ? " · directo" : " · por relé") : "sin respuesta"
      widget.latency = m
    })
  }

  Timer {
    interval: 15000
    repeat: true
    triggeredOnStart: true
    running: widget.shown && !widget.editing && !!widget.host
    onTriggered: widget.refresh()
  }
  // Los informes llegan cada hora: se leen cada 10 min mientras se ve, y al abrir «Rutas».
  Timer {
    interval: 600000
    repeat: true
    triggeredOnStart: true
    running: widget.shown && !widget.editing && !!widget.host
    onTriggered: widget.readReports()
  }
  onViewChanged: if (view === "rutas" && Date.now() - informesAt > 120000) readReports()
  onEditingChanged: if (editing) { view = "lista"; detail = null; picking = false; popupOpen = false }

  // ---------- piezas
  component Label: Text {
    textFormat: Text.PlainText
    font.family: widget.font
    font.pixelSize: Style.font.body
    color: widget.cFg
    elide: Text.ElideRight
  }

  component Pill: Rectangle {
    id: pill
    property string glyph: ""
    property string text: ""
    property color tint: widget.cDim
    property bool strong: false
    property real size: widget.touch      // alto visible; la zona táctil es al menos widget.touch
    signal tapped()
    height: size
    width: pillRow.implicitWidth + Style.space(28)
    radius: height / 2
    color: pillTap.pressed ? Qt.rgba(tint.r, tint.g, tint.b, 0.32) : strong ? Qt.rgba(tint.r, tint.g, tint.b, 0.2) : widget.cSurf
    border.width: 1
    border.color: strong ? Qt.rgba(tint.r, tint.g, tint.b, 0.6) : widget.cLine
    Row {
      id: pillRow
      anchors.centerIn: parent
      spacing: Style.space(6)
      Label { text: pill.glyph; color: pill.tint; visible: text !== ""; anchors.verticalCenter: parent.verticalCenter }
      Label { text: pill.text; visible: text !== ""; color: pill.strong ? widget.cFg : widget.cDim; font.pixelSize: Style.font.caption * 1.15; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea { id: pillTap; anchors.centerIn: parent; width: parent.width; height: Math.max(parent.height, widget.touch); enabled: !widget.editing; onClicked: pill.tapped() }
  }

  // Mini-interruptor (cabecera elegida por el dueño, propuesta A de docs/diseno/20261206-tailscale-widget/cabecera/):
  // siempre la misma pieza de 54×30 con zona táctil de 72×48. Armado = pista roja que se vacía en 4 s y los segundos en
  // la bola; en curso = bola en medio con un arco ámbar que gira; desconectado = apagado. Nada aparece ni desaparece.
  component Switch: Item {
    id: sw
    property bool on: false
    property bool armedState: false
    property bool busy: false
    property real remaining: 1
    signal tapped()
    width: Style.space(54)
    height: Style.space(30)
    readonly property real knob: height - 8
    Rectangle {
      id: track
      anchors.fill: parent
      radius: height / 2
      color: sw.armedState ? Qt.rgba(widget.cBad.r, widget.cBad.g, widget.cBad.b, 0.25)
           : sw.busy ? widget.cSurf
           : sw.on ? Qt.rgba(widget.cOk.r, widget.cOk.g, widget.cOk.b, 0.85) : widget.cSurf
      border.width: 1
      border.color: sw.armedState ? widget.cBad : sw.busy ? widget.cAmber : sw.on ? "transparent" : widget.cLine
      clip: true
      Behavior on color { ColorAnimation { duration: 150 } }
      Rectangle {   // lo que queda de la cuenta atrás
        visible: sw.armedState
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
        width: parent.width * sw.remaining
        radius: parent.radius
        color: Qt.rgba(widget.cBad.r, widget.cBad.g, widget.cBad.b, 0.9)
      }
    }
    Rectangle {
      id: ball
      width: sw.knob; height: width; radius: width / 2
      y: 4
      x: sw.busy ? (sw.width - width) / 2 : (sw.on || sw.armedState) ? sw.width - width - 4 : 4
      color: sw.armedState ? widget.cBg : sw.busy ? widget.cBg : sw.on ? widget.cBg : widget.cDim
      border.width: sw.armedState ? 2 : 0
      border.color: widget.cBad
      Behavior on x { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
      Text {
        anchors.centerIn: parent
        visible: sw.armedState
        textFormat: Text.PlainText
        text: Math.max(1, Math.ceil(sw.remaining * 4))
        color: widget.cBad
        font.family: widget.font
        font.pixelSize: Math.round(sw.knob * 0.62)
        font.bold: true
      }
      Text {   // arco que gira mientras corre la orden
        id: spin
        anchors.centerIn: parent
        visible: sw.busy
        textFormat: Text.PlainText
        text: "󰑓"
        color: widget.cAmber
        font.family: widget.font
        font.pixelSize: Math.round(sw.knob * 0.7)
        RotationAnimator on rotation { running: sw.busy; from: 0; to: 360; duration: 900; loops: Animation.Infinite }
      }
    }
    NumberAnimation on remaining { running: sw.armedState; from: 1; to: 0; duration: 4000 }
    MouseArea {   // zona táctil mayor que el dibujo (72×48)
      anchors.centerIn: parent
      width: Math.max(parent.width, Style.space(72)); height: Math.max(parent.height, Style.space(48))
      enabled: !widget.editing && !sw.busy
      onClicked: sw.tapped()
    }
  }

  // Icono de equipo: círculo tintado con su glifo.
  component Badge: Rectangle {
    id: bd
    property string kind: "pc"
    property bool live: true
    property real size: Style.space(32)
    width: size; height: size; radius: size / 2
    readonly property color tint: widget.tintOf(kind)
    // Opaco: en la constelación las líneas no deben verse a través del círculo.
    color: live ? Qt.tint(widget.cBg, Qt.rgba(tint.r, tint.g, tint.b, 0.18)) : widget.cBg
    border.width: live ? 0 : 1
    border.color: widget.cLine
    Label { anchors.centerIn: parent; text: widget.glyphOf(bd.kind); color: bd.live ? bd.tint : widget.cFaint; font.pixelSize: bd.size * 0.5; elide: Text.ElideNone }
  }

  // Fila de equipo (vista lista).
  component PeerRow: Item {
    id: pr
    property var peer: ({})
    readonly property bool live: !!peer.online
    readonly property bool hot: !!peer.active && live
    readonly property var route: widget.routeOf(peer)
    width: parent ? parent.width : 0
    height: live ? (hot ? Style.space(58) : Style.space(48)) : Style.space(42)
    Rectangle {
      anchors.fill: parent
      radius: Style.space(14)
      color: prTap.pressed ? Qt.rgba(1, 1, 1, 0.08) : pr.hot ? Qt.rgba(widget.cBlue.r, widget.cBlue.g, widget.cBlue.b, 0.1) : "transparent"
    }
    Badge {
      id: prBadge
      anchors { left: parent.left; leftMargin: Style.space(8); verticalCenter: parent.verticalCenter }
      kind: widget.typeOf(pr.peer)
      live: pr.live
      size: pr.live ? Style.space(32) : Style.space(26)
    }
    Rectangle {   // punto de en línea
      visible: pr.live
      width: Style.space(9); height: width; radius: width / 2
      color: widget.cOk
      border.width: 2; border.color: widget.cBg
      x: prBadge.x + prBadge.width - width + 1; y: prBadge.y + prBadge.height - height + 1
    }
    Column {
      anchors { left: prBadge.right; leftMargin: Style.space(12); right: prIp.left; rightMargin: Style.space(8); verticalCenter: parent.verticalCenter }
      Label { width: parent.width; text: String(pr.peer.hostname || "?"); color: pr.live ? widget.cFg : widget.cFaint; font.pixelSize: pr.live ? Style.font.body : Style.font.caption * 1.1 }
      Label {
        width: parent.width
        visible: text !== ""
        readonly property var rep: widget.reportOf(pr.peer)
        text: pr.hot ? ("↓" + widget.mb(pr.peer.rx_bytes) + "  ↑" + widget.mb(pr.peer.tx_bytes) + " · " + pr.route.label + (rep && rep.salida ? "  " + rep.corto : ""))
            : !pr.live ? widget.ago(pr.peer.last_seen)
            : rep ? rep.corto : ""
        color: pr.hot ? widget.cCyan : widget.cFaint
        font.pixelSize: Style.font.caption
      }
    }
    Label {
      id: prIp
      anchors { right: parent.right; rightMargin: Style.space(10); verticalCenter: parent.verticalCenter }
      text: String(pr.peer.ipv4 || "")
      color: pr.live ? widget.cDim : widget.cFaint
      font.pixelSize: Style.font.caption * 1.1
    }
    Rectangle {   // separador estilo iOS (empieza tras el icono)
      anchors { left: prBadge.right; leftMargin: Style.space(12); right: parent.right; bottom: parent.bottom }
      height: 1
      color: widget.cLine
      visible: !pr.hot
    }
    MouseArea { id: prTap; anchors.fill: parent; enabled: !widget.editing; onClicked: widget.copy(pr.peer) }
  }

  // ---------- tarjeta
  Rectangle {
    id: card
    anchors.fill: parent
    radius: host && host.cornerRadius ? host.cornerRadius : Style.space(28)
    color: widget.cBg
    border.width: 1
    border.color: widget.cLine
  }

  // ---------- cabecera (común a las dos vistas)
  // Tocar la tarjeta pequeña (1×1, 2×2) abre la entera; lo que tiene su propio toque (interruptor) va encima.
  MouseArea {
    anchors.fill: parent
    enabled: widget.compact && !widget.editing && !widget.inPopup
    onClicked: widget.popupOpen = true
  }

  // ---------- icono (1×1)
  Item {
    visible: widget.tiny
    anchors.fill: parent
    readonly property color tone: !widget.loaded ? widget.cFaint : widget.connected ? widget.cOk : widget.cBad
    Item {
      id: tinyRing
      width: Math.min(parent.width, parent.height) * 0.56; height: width
      anchors.horizontalCenter: parent.horizontalCenter
      anchors.top: parent.top
      anchors.topMargin: (parent.height - height - tinyText.height - Style.space(4)) / 2
      Rectangle { anchors.fill: parent; radius: width / 2; color: "transparent"; border.width: 2; border.color: Qt.rgba(parent.parent.tone.r, parent.parent.tone.g, parent.parent.tone.b, 0.35) }
      Rectangle { anchors.fill: parent; anchors.margins: Style.space(5); radius: width / 2
                  color: Qt.rgba(parent.parent.tone.r, parent.parent.tone.g, parent.parent.tone.b, 0.15); border.width: 2; border.color: parent.parent.tone }
      Label { anchors.centerIn: parent; text: widget.connected ? "󰞀" : "󰒙"; color: parent.parent.tone; font.pixelSize: tinyRing.width * 0.42; elide: Text.ElideNone }
    }
    Label {
      id: tinyText
      anchors { top: tinyRing.bottom; topMargin: Style.space(4); left: parent.left; right: parent.right; leftMargin: Style.space(4); rightMargin: Style.space(4) }
      horizontalAlignment: Text.AlignHCenter
      text: !widget.loaded ? "Tailscale" : widget.connected ? widget.online.length + "/" + widget.peers.length + (widget.exitName !== "" ? " · 󰖟" : "") : "Apagado"
      color: widget.connected ? widget.cFg : widget.cBad
      font.pixelSize: Style.font.caption * 1.05
    }
  }

  Item {
    id: head
    visible: !widget.tiny
    anchors { left: parent.left; right: parent.right; top: parent.top; margins: Style.space(16) }
    height: widget.touch

    // Anillo doble con escudo: verde conectado, rojo armado, gris desconectado.
    Item {
      id: ring
      width: widget.touch; height: width
      anchors.verticalCenter: parent.verticalCenter
      readonly property color tone: widget.armed ? widget.cBad : !widget.loaded ? widget.cFaint : widget.connected ? widget.cOk : widget.cFaint
      Rectangle { anchors.fill: parent; radius: width / 2; color: "transparent"; border.width: 2; border.color: Qt.rgba(ring.tone.r, ring.tone.g, ring.tone.b, 0.35) }
      Rectangle { anchors.fill: parent; anchors.margins: Style.space(5); radius: width / 2; color: Qt.rgba(ring.tone.r, ring.tone.g, ring.tone.b, 0.15); border.width: 2; border.color: ring.tone }
      Label { anchors.centerIn: parent; text: widget.connected ? "󰞀" : "󰒙"; color: ring.tone; font.pixelSize: widget.touch * 0.4; elide: Text.ElideNone }
    }
    Column {
      anchors { left: ring.right; leftMargin: Style.space(12); right: headRight.left; rightMargin: Style.space(10); verticalCenter: parent.verticalCenter }
      Label { width: parent.width; text: "Tailscale"; font.pixelSize: Style.font.title * 1.05; font.bold: true }
      Label {
        width: parent.width
        text: widget.busyAction !== "" ? widget.busyAction
            : widget.armed ? "Toca otra vez para desconectar"
            : !widget.loaded ? "Leyendo…"
            : widget.connected ? (widget.compact ? widget.online.length + " de " + widget.peers.length + " en línea" : "Conectado · " + (widget.me.hostname || "") + " " + (widget.me.ipv4 || ""))
            : "Desconectado"
        color: widget.armed ? widget.cBad : widget.connected ? widget.cOk : widget.cBad
        font.pixelSize: Style.font.caption * 1.1
      }
    }
    Row {
      id: headRight
      anchors { right: parent.right; verticalCenter: parent.verticalCenter }
      spacing: Style.space(10)
      Pill {
        visible: !widget.compact && widget.connected
        anchors.verticalCenter: parent.verticalCenter
        size: Style.space(36)
        glyph: "󰖟"
        text: "Salida " + (widget.exitName !== "" ? widget.exitName : "directa") + (widget.exitNodes.length > 0 ? "  󰅀" : "")
        strong: widget.exitName !== ""
        tint: widget.exitName !== "" ? widget.cAmber : widget.cDim
        onTapped: if (widget.exitNodes.length > 0) widget.picking = !widget.picking; else widget.say("Ningún equipo del tailnet ofrece salida", false)
      }
      Switch {
        anchors.verticalCenter: parent.verticalCenter
        on: widget.connected
        armedState: widget.armed
        busy: widget.busyAction !== ""
        onTapped: widget.toggle()
      }
    }
  }

  // ---------- vista lista (A)
  Item {
    id: listView
    visible: !widget.compact && widget.loaded && widget.view === "lista"
    anchors { left: parent.left; right: parent.right; top: head.bottom; bottom: foot.top; leftMargin: Style.space(12); rightMargin: Style.space(12); topMargin: Style.space(10) }

    Item {
      id: listHead
      width: parent.width
      height: widget.touch
      Label { anchors { left: parent.left; leftMargin: Style.space(6); verticalCenter: parent.verticalCenter }
              text: "EN LÍNEA  " + widget.online.length + " de " + widget.peers.length; color: widget.cFaint; font.pixelSize: Style.font.caption; font.letterSpacing: 1 }
      Pill {
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        glyph: "󰒍"
        text: "Rutas"
        strong: true
        tint: widget.cBlue
        onTapped: { widget.view = "rutas"; widget.detail = null; widget.picking = false }
      }
    }
    Flickable {
      anchors { left: parent.left; right: parent.right; top: listHead.bottom; bottom: parent.bottom; topMargin: Style.space(4) }
      contentHeight: listCol.implicitHeight
      clip: true
      interactive: contentHeight > height && !widget.editing
      boundsBehavior: Flickable.StopAtBounds
      Column {
        id: listCol
        width: parent.width
        spacing: Style.space(2)
        Repeater { model: widget.online; delegate: PeerRow { required property var modelData; peer: modelData } }
        Label { visible: widget.offline.length > 0; topPadding: Style.space(10); bottomPadding: Style.space(4); leftPadding: Style.space(6)
                text: "APAGADOS  " + widget.offline.length; color: widget.cFaint; font.pixelSize: Style.font.caption; font.letterSpacing: 1 }
        Repeater { model: widget.offline; delegate: PeerRow { required property var modelData; peer: modelData } }
      }
    }
  }

  // ---------- vista rutas (constelación de B)
  Item {
    id: mapView
    visible: !widget.compact && widget.loaded && widget.view === "rutas"
    anchors { left: parent.left; right: parent.right; top: head.bottom; bottom: foot.top; leftMargin: Style.space(12); rightMargin: Style.space(12); topMargin: Style.space(6) }

    readonly property var shownPeers: widget.peers.slice(0, 8)
    readonly property real cx: width * 0.5
    readonly property real cy: height * 0.55
    readonly property real rx: Math.max(60, width * 0.5 - Style.space(64))
    readonly property real ry: Math.max(40, height * 0.5 - Style.space(46))
    // Huecos en elipse, en línea primero, dejando libre arriba a la izquierda para «internet».
    function slot(i) {
      var n = shownPeers.length
      var a = n <= 1 ? 0 : (-55 + i * (290 / (n - 1))) * Math.PI / 180
      return { x: cx + rx * Math.cos(a), y: cy + ry * Math.sin(a) }
    }
    readonly property point inet: Qt.point(Style.space(52), Style.space(40))
    readonly property var exitPeer: widget.peers.filter(function(p) { return p.is_active_exit })[0] || null

    Canvas {
      id: lines
      anchors.fill: parent
      // Solo se repinta cuando cambian los datos o el tamaño: nada por fotograma.
      onPaint: {
        var g = getContext("2d")
        g.reset()
        var mv = mapView
        function line(x1, y1, x2, y2, color, w, dash) {
          g.beginPath(); g.setLineDash(dash || []); g.lineWidth = w; g.strokeStyle = color
          g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke()
        }
        // salida a internet: uke → (nodo de salida →) internet
        if (mv.exitPeer) {
          var ix = mv.shownPeers.indexOf(mv.exitPeer)
          var e = ix >= 0 ? mv.slot(ix) : { x: mv.cx, y: mv.cy }
          line(e.x, e.y, mv.inet.x, mv.inet.y, String(widget.cAmber), 3, [])
        } else {
          line(mv.cx, mv.cy, mv.inet.x, mv.inet.y, widget.connected ? String(widget.cDim) : String(widget.cFaint), 1.5, [5, 5])
        }
        for (var i = 0; i < mv.shownPeers.length; i++) {
          var p = mv.shownPeers[i], s = mv.slot(i), r = widget.routeOf(p)
          if (r.kind === "off") line(mv.cx, mv.cy, s.x, s.y, String(widget.cLine), 1.5, [4, 6])
          else if (r.kind === "direct") line(mv.cx, mv.cy, s.x, s.y, String(widget.cOk), p.is_active_exit ? 3.5 : 2.5, [])
          else if (r.kind === "relay") line(mv.cx, mv.cy, s.x, s.y, String(widget.cAmber), 2.5, [10, 5])
          else line(mv.cx, mv.cy, s.x, s.y, Qt.rgba(widget.cBlue.r, widget.cBlue.g, widget.cBlue.b, 0.55).toString(), 1.5, [])
        }
      }
      Connections { target: widget; function onStChanged() { lines.requestPaint() } function onViewChanged() { lines.requestPaint() } }
      onWidthChanged: requestPaint()
      onHeightChanged: requestPaint()
      onVisibleChanged: if (visible) requestPaint()
    }

    // Etiquetas de ruta sobre la mitad de cada línea (solo las que dicen algo: directo / relé).
    Repeater {
      model: mapView.visible ? mapView.shownPeers : []
      delegate: Rectangle {
        required property var modelData
        required property int index
        readonly property var r: widget.routeOf(modelData)
        readonly property var s: mapView.slot(index)
        visible: r.kind === "direct" || r.kind === "relay"
        x: (mapView.cx + s.x) / 2 - width / 2
        y: (mapView.cy + s.y) / 2 - height / 2
        width: rl.implicitWidth + Style.space(12); height: rl.implicitHeight + Style.space(4)
        radius: height / 2
        color: widget.cBg
        border.width: 1
        border.color: r.kind === "relay" ? widget.cAmber : widget.cOk
        Label { id: rl; anchors.centerIn: parent; text: parent.r.label; color: parent.r.kind === "relay" ? widget.cAmber : widget.cOk; font.pixelSize: Style.font.caption * 0.95; elide: Text.ElideNone }
      }
    }

    // internet
    Column {
      x: mapView.inet.x - width / 2; y: mapView.inet.y - Style.space(18)
      spacing: Style.space(2)
      Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: Style.space(36); height: width; radius: width / 2
        color: widget.cSurf; border.width: 1; border.color: mapView.exitPeer ? widget.cAmber : widget.cLine
        Label { anchors.centerIn: parent; text: "󰖟"; color: mapView.exitPeer ? widget.cAmber : widget.cDim; elide: Text.ElideNone }
      }
      Label { anchors.horizontalCenter: parent.horizontalCenter; text: mapView.exitPeer ? "internet vía " + mapView.exitPeer.hostname : "internet · directa"
              color: mapView.exitPeer ? widget.cAmber : widget.cFaint; font.pixelSize: Style.font.caption * 0.95; elide: Text.ElideNone }
    }

    // uke en el centro
    Column {
      x: mapView.cx - width / 2; y: mapView.cy - Style.space(30)
      spacing: Style.space(2)
      Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: Style.space(60); height: width; radius: width / 2
        color: Qt.tint(widget.cBg, Qt.rgba(widget.cBlue.r, widget.cBlue.g, widget.cBlue.b, 0.18))
        border.width: 2; border.color: widget.connected ? widget.cBlue : widget.cFaint
        Label { anchors.centerIn: parent; text: "󰓶"; color: widget.cBlue; font.pixelSize: Style.space(26); elide: Text.ElideNone }
      }
      Label { anchors.horizontalCenter: parent.horizontalCenter; text: "uke"; font.bold: true; font.pixelSize: Style.font.caption * 1.1; elide: Text.ElideNone }
      Label { anchors.horizontalCenter: parent.horizontalCenter; text: String(widget.me.ipv4 || ""); color: widget.cDim; font.pixelSize: Style.font.caption * 0.95; elide: Text.ElideNone }
    }

    // equipos: tocar abre su ficha
    Repeater {
      model: mapView.visible ? mapView.shownPeers : []
      delegate: Item {
        id: node
        required property var modelData
        required property int index
        readonly property var s: mapView.slot(index)
        readonly property bool live: !!modelData.online
        readonly property bool picked: !!widget.detail && widget.detail.id === modelData.id
        width: Math.max(Style.space(64), nodeName.implicitWidth); height: Style.space(70)
        x: s.x - width / 2; y: s.y - Style.space(22)
        Rectangle {   // halo de seleccionado
          visible: node.picked
          anchors.horizontalCenter: parent.horizontalCenter
          y: -Style.space(4)
          width: Style.space(52); height: width; radius: width / 2
          color: "transparent"; border.width: 2; border.color: widget.cCyan
        }
        Badge {
          anchors.horizontalCenter: parent.horizontalCenter
          kind: widget.typeOf(node.modelData); live: node.live; size: Style.space(44)
        }
        Rectangle {   // insignia «ofrece salida»
          visible: !!node.modelData.is_exit_node
          x: parent.width / 2 + Style.space(12); y: -Style.space(4)
          width: Style.space(18); height: width; radius: width / 2
          color: widget.cAmber
          Label { anchors.centerIn: parent; text: "󰖟"; color: widget.cBg; font.pixelSize: Style.space(11); elide: Text.ElideNone }
        }
        Label { id: nodeName; anchors.horizontalCenter: parent.horizontalCenter; y: Style.space(47)
                text: String(node.modelData.hostname || "?"); color: node.live ? widget.cFg : widget.cFaint; font.pixelSize: Style.font.caption; elide: Text.ElideNone }
        Label {   // por dónde sale, según su informe
          readonly property var rep: widget.reportOf(node.modelData)
          visible: !!rep
          anchors.horizontalCenter: parent.horizontalCenter; y: nodeName.y + nodeName.implicitHeight
          text: rep ? rep.corto + (rep.viejo ? " ?" : "") : ""
          color: !rep ? widget.cFaint : rep.viejo ? widget.cFaint : rep.salida ? widget.cAmber : widget.cDim
          font.pixelSize: Style.font.caption * 0.9; elide: Text.ElideNone
        }
        MouseArea { anchors.fill: parent; enabled: !widget.editing; onClicked: widget.detail = node.picked ? null : node.modelData }
      }
    }

    Pill {
      anchors { right: parent.right; top: parent.top }
      glyph: "󰁍"
      text: "Lista"
      onTapped: { widget.view = "lista"; widget.detail = null }
    }
    Label { anchors { left: parent.left; bottom: parent.bottom; leftMargin: Style.space(4) }
            visible: !widget.detail && widget.peers.length > 8
            text: "+" + (widget.peers.length - 8) + " más en la lista"; color: widget.cFaint; font.pixelSize: Style.font.caption }
  }

  // ---------- ficha del equipo (sobre la constelación)
  Rectangle {
    id: sheet
    visible: mapView.visible && widget.detail !== null
    readonly property var p: widget.detail || ({})
    readonly property var r: widget.routeOf(p)
    anchors { left: parent.left; right: parent.right; bottom: foot.top; margins: Style.space(12) }
    height: sheetCol.implicitHeight + Style.space(28)
    radius: Style.space(20)
    color: widget.cSurf
    border.width: 1
    border.color: widget.cLine
    MouseArea { anchors.fill: parent }   // que el toque no pase a los nodos de debajo

    Column {
      id: sheetCol
      anchors { left: parent.left; right: parent.right; top: parent.top; margins: Style.space(14) }
      spacing: Style.space(8)
      Item {
        width: parent.width
        height: Math.max(Style.space(40), sheetClose.height)
        Badge { id: sheetBadge; anchors.verticalCenter: parent.verticalCenter; kind: widget.typeOf(sheet.p); live: !!sheet.p.online; size: Style.space(40) }
        Column {
          anchors { left: sheetBadge.right; leftMargin: Style.space(12); right: sheetClose.left; rightMargin: Style.space(12); verticalCenter: parent.verticalCenter }
          Label { width: parent.width; text: String(sheet.p.hostname || ""); font.bold: true }
          Label { width: parent.width; text: String(sheet.p.ipv4 || "") + " · " + widget.typeOf(sheet.p) + " · " + String(sheet.p.os || ""); color: widget.cDim; font.pixelSize: Style.font.caption * 1.05 }
        }
        Pill {
          id: sheetClose
          anchors { right: parent.right; verticalCenter: parent.verticalCenter }
          glyph: "󰅖"
          onTapped: widget.detail = null
        }
      }
      Grid {
        width: parent.width
        columns: 2
        columnSpacing: Style.space(12)
        rowSpacing: Style.space(4)
        Label { text: "Ruta"; color: widget.cFaint; font.pixelSize: Style.font.caption * 1.05 }
        Label { width: sheetCol.width * 0.75; text: sheet.r.long; color: sheet.r.kind === "relay" ? widget.cAmber : sheet.r.kind === "direct" ? widget.cOk : widget.cDim; font.pixelSize: Style.font.caption * 1.05 }
        Label { text: "Latencia"; color: widget.cFaint; font.pixelSize: Style.font.caption * 1.05 }
        Label { width: sheetCol.width * 0.75; text: widget.latency[sheet.p.ipv4] || "toca «Medir»"; color: widget.cDim; font.pixelSize: Style.font.caption * 1.05 }
        Label { text: "Tráfico"; color: widget.cFaint; font.pixelSize: Style.font.caption * 1.05 }
        Label { width: sheetCol.width * 0.75; text: "↓ " + widget.mb(sheet.p.rx_bytes) + "   ↑ " + widget.mb(sheet.p.tx_bytes); color: widget.cCyan; font.pixelSize: Style.font.caption * 1.05 }
        Label { text: "Salida"; color: widget.cFaint; font.pixelSize: Style.font.caption * 1.05 }
        Label { width: sheetCol.width * 0.75
                readonly property var rep: widget.reportOf(sheet.p)
                text: rep ? rep.texto
                    : (sheet.p.is_active_exit ? "La uke sale a internet por este equipo" : sheet.p.is_exit_node ? "Ofrece salida a internet" : "No ofrece salida")
                      + ". Sin informe: este equipo no tiene el chivato tailnet-informe."
                wrapMode: Text.Wrap; maximumLineCount: 2
                color: rep && rep.salida ? widget.cAmber : widget.cDim; font.pixelSize: Style.font.caption * 1.05 }
      }
      Row {
        spacing: Style.space(8)
        Pill { glyph: "󰆏"; text: "Copiar IP"; strong: true; tint: widget.cBlue; onTapped: widget.copy(sheet.p) }
        Pill { glyph: "󰓅"; text: "Medir"; visible: !!sheet.p.online; onTapped: widget.measure(sheet.p) }
        Pill { glyph: "󰖟"; visible: !!sheet.p.is_exit_node
               text: sheet.p.is_active_exit ? "Dejar de salir por aquí" : "Usar como salida"; tint: widget.cAmber; strong: true
               onTapped: widget.setExit(sheet.p.is_active_exit ? "" : (sheet.p.ipv4 || ""), sheet.p.hostname) }
      }
    }
  }

  // ---------- menú del nodo de salida (anclado bajo la cabecera)
  Rectangle {
    visible: widget.picking
    z: 10
    anchors { right: parent.right; top: head.bottom; rightMargin: Style.space(16); topMargin: Style.space(4) }
    width: Math.min(parent.width - Style.space(32), Style.space(320))
    height: pickCol.implicitHeight + Style.space(16)
    radius: Style.space(18)
    color: widget.cSurf
    border.width: 1; border.color: widget.cLine
    Column {
      id: pickCol
      anchors { left: parent.left; right: parent.right; top: parent.top; margins: Style.space(8) }
      Label { leftPadding: Style.space(8); text: "NODO DE SALIDA"; color: widget.cFaint; font.pixelSize: Style.font.caption; font.letterSpacing: 1 }
      Repeater {
        model: widget.picking ? [{ ipv4: "", hostname: "Ninguno (salida directa)" }].concat(widget.exitNodes) : []
        delegate: Rectangle {
          required property var modelData
          readonly property bool current: modelData.ipv4 === "" ? widget.exitName === "" : modelData.hostname === widget.exitName
          width: pickCol.width; height: widget.touch; radius: Style.space(12)
          color: pkTap.pressed ? Qt.rgba(1, 1, 1, 0.08) : current ? Qt.rgba(widget.cAmber.r, widget.cAmber.g, widget.cAmber.b, 0.12) : "transparent"
          Label { anchors { left: parent.left; leftMargin: Style.space(10); verticalCenter: parent.verticalCenter }
                  text: (parent.current ? "● " : "○ ") + String(parent.modelData.hostname || parent.modelData.ipv4); color: parent.current ? widget.cAmber : widget.cFg }
          MouseArea { id: pkTap; anchors.fill: parent; onClicked: widget.setExit(parent.modelData.ipv4 || "", parent.modelData.hostname) }
        }
      }
    }
  }

  // ---------- pie: mensajes o ayuda
  Item {
    id: foot
    visible: !widget.compact
    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: Style.space(14) }
    height: visible ? Style.space(26) : 0
    Rectangle {
      visible: widget.message !== ""
      anchors.centerIn: parent
      width: Math.min(parent.width, footMsg.implicitWidth + Style.space(24)); height: parent.height
      radius: height / 2
      color: widget.messageBad ? Qt.rgba(widget.cBad.r, widget.cBad.g, widget.cBad.b, 0.15) : Qt.rgba(widget.cOk.r, widget.cOk.g, widget.cOk.b, 0.15)
      Label { id: footMsg; anchors.centerIn: parent; width: Math.min(implicitWidth, foot.width - Style.space(24))
              text: (widget.messageBad ? "󰀦  " : "󰄬  ") + widget.message; color: widget.messageBad ? widget.cBad : widget.cOk; font.pixelSize: Style.font.caption * 1.05 }
    }
    Label {
      visible: widget.message === ""
      anchors.centerIn: parent
      width: Math.min(implicitWidth, parent.width)
      text: !widget.loaded ? "" : widget.view === "rutas" ? "Verde: directo · ámbar: por relé · azul: en reposo · toca un equipo para su ficha"
                                                       : "Toca un equipo para copiar su IP · «Rutas» enseña por dónde va cada uno"
      color: widget.cFaint
      font.pixelSize: Style.font.caption
    }
  }

  // ---------- compacto (2×2): cabecera y una fila de iconos de los que están en línea
  Row {
    visible: widget.compact && widget.loaded && widget.connected && widget.cellsHigh >= 2
    anchors { left: parent.left; top: head.bottom; margins: Style.space(16); topMargin: Style.space(12) }
    spacing: Style.space(8)
    Repeater {
      model: widget.online.slice(0, Math.max(1, widget.cellsWide * 2))
      delegate: Badge { required property var modelData; kind: widget.typeOf(modelData); live: true; size: Style.space(34) }
    }
  }

  // ---------- hoja con la tarjeta entera (desde 1×1 o 2×2)
  PanelWindow {
    id: popup
    visible: widget.popupOpen && !widget.inPopup
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "uke-tailscale-hoja"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: 0.45 }
    MouseArea { anchors.fill: parent; onClicked: widget.popupOpen = false }
    Item {
      width: Math.min(parent.width - Style.space(64), Style.space(920))
      height: Math.min(parent.height - Style.space(96), Style.space(700))
      anchors.centerIn: parent
      MouseArea { anchors.fill: parent }   // que un toque dentro no cierre la hoja
      Loader {
        anchors.fill: parent
        active: popup.visible
        source: Qt.resolvedUrl("Widget.qml")
        onLoaded: {
          item.inPopup = true
          item.cellsWide = 5
          item.cellsHigh = 4
          item.settings = Qt.binding(function() { return widget.settings })
          item.host = Qt.binding(function() { return widget.host })
        }
      }
      // Cerrar
      Rectangle {
        width: widget.touch; height: width; radius: width / 2
        anchors { right: parent.right; top: parent.top; margins: -Style.space(14) }
        color: widget.cSurf; border.width: 1; border.color: widget.cLine
        Label { anchors.centerIn: parent; text: "󰅖"; color: widget.cFg; font.pixelSize: widget.touch * 0.45; elide: Text.ElideNone }
        MouseArea { anchors.fill: parent; onClicked: widget.popupOpen = false }
      }
    }
  }
}
