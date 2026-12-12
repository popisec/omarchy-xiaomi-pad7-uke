// SPDX-License-Identifier: MIT
// El actualizador de la uke en la barra (uke-omarchy, 6-dic-2026): propuesta B «Un obrerito que trabaja», elegida por
// el dueño. Un robotito pixel-art de 32×16 píxeles de arte pintado a ×2 (64×32) que hace cada fase, con el número al
// lado. Lee $XDG_RUNTIME_DIR/uke-actualizador/estado.json (lo escribe uke-actualizador) con aviso de cambios, sin sondeo.
// Toque: en «disponible» empieza (systemctl --user start uke-actualizador.service); en lo demás, un globo con la fase
// dentro de la barra durante 4 s. Pulsación larga: comprobar ahora. Nada abre ventanas.
// Lo carga omamobile.bar con un Loader (source file:///usr/share/uke-omarchy/actualizador/BarItem.qml).
import QtQuick
import Quickshell
import Quickshell.Io
import "Sprites.js" as Sprites

Item {
  id: root

  // del Loader de la barra
  property int barSize: 44
  property color textColor: "#a9b1d6"
  property string fontFamily: "sans-serif"
  property string monoFamily: "JetBrainsMono Nerd Font"

  readonly property var palette: ({ acento: "#7aa2f7", apagado: "#565f89", amarillo: "#e0af68", cian: "#0db9d7",
    magenta: "#bb9af7", verde: "#9ece6a", rojo: "#f7768e", claude: "#d97757", otro: "#3fbf9f" })

  property var st: null                 // estado.json
  property double now: Date.now()
  readonly property string scene: sceneFor(st, now)
  property bool arriving: false         // the mascot's arrival, played once when a repair starts
  property string lastScene: ""
  readonly property string shown: arriving ? "llegada-" + family(st) : scene
  readonly property var sprite: Sprites.S[shown] || null
  property int frame: 0
  property int loops: 0
  // States that can last hours (waiting for a tap, up to date, blocked, failed): two loops, then still for 30 s,
  // so the bar isn't repainted at 4 fps all day (measured 6-dic: 2.4 % of a core at 4 fps against 0.7 % still).
  readonly property bool resting: ["al-dia", "disponible", "sin-red", "bloqueado", "reinicio", "error"].indexOf(shown) >= 0
                                  || shown.indexOf("rendido") === 0 || shown.indexOf("reparado") === 0
  property bool bubble: false
  property string bubbleText: ""

  visible: scene !== ""
  implicitWidth: visible ? row.implicitWidth : 0
  implicitHeight: barSize
  width: implicitWidth
  height: barSize

  function family(s) { return s && s.ia && s.ia.familia === "claude" ? "claude" : "otro" }
  function age(s, t) { return s && s.actualizado ? (t - Date.parse(s.actualizado)) / 1000 : 1e9 }

  function sceneFor(s, t) {
    if (!s || !s.fase) return ""
    var f = s.fase
    // Only when there is something to do or see (owner, 6-dic): updates pending, working, a failure or a reboot to do.
    // Up to date: nothing in the bar. «listo» stays one minute after finishing, then goes.
    if (f === "hecho") return age(s, t) < 60 ? "hecho" : (s.reinicio ? "reinicio" : "")
    if (f === "al-dia") return s.reinicio ? "reinicio" : ""
    if ((f === "comprobando" || f === "sin-red" || f === "bloqueado") && !(s.pendientes > 0))
      return s.reinicio ? "reinicio" : ""
    if (f === "reparando") {
      if (!s.ia) return "error"
      var r = s.ia.resultado
      if (r === "reintentar") return "reparado-" + family(s)
      if (r) return "rendido-" + family(s)
      return "reparando-" + family(s)
    }
    if (f === "error") return s.ia && s.ia.resultado ? "rendido-" + family(s) : "error"
    if (f === "volviendo") return "instalando"
    return Sprites.S[f] ? f : ""
  }

  function label(s, sc) {
    if (!s) return ""
    var n = (s.total > 0) ? s.hechos + "/" + s.total : ""
    switch (sc) {
    case "al-dia": return ""
    case "comprobando": return "busca"
    case "disponible": return String(s.pendientes || "")
    case "sin-red": return "sin red"
    case "bloqueado": {
      var m = /bater[ií]a al (\d+)%/i.exec(s.mensaje || "")
      return m ? "bat " + m[1] + "%" : (/turno/.test(s.mensaje || "") ? "ocupada" : "espera")
    }
    case "preparando": return "copia"
    case "verificando": return "revisa"
    case "hecho": return "listo"
    case "reinicio": return "reiniciar"
    case "error": return "error"
    }
    if (sc.indexOf("reparando") === 0) return family(s) === "claude" ? "Claude" : "IA"
    if (sc.indexOf("reparado") === 0) return "listo"
    if (sc.indexOf("rendido") === 0) return "falló"
    return n
  }

  function colorFor(sc) {
    if (sc === "disponible" || sc === "descargando" || sc === "instalando" || sc === "configurando" || sc === "verificando") return palette.acento
    if (sc === "comprobando" || sc === "sin-red") return palette.apagado
    if (sc === "bloqueado" || sc === "reinicio") return palette.amarillo
    if (sc === "preparando" || sc === "extras") return palette.cian
    if (sc === "apps") return palette.magenta
    if (sc === "hecho" || sc.indexOf("reparado") === 0) return palette.verde
    if (sc === "error" || sc.indexOf("rendido") === 0) return palette.rojo
    if (sc.indexOf("reparando") === 0) return family(st) === "claude" ? palette.claude : palette.otro
    return textColor
  }

  onSceneChanged: {
    var was = lastScene
    lastScene = scene
    if (scene.indexOf("reparando-") === 0 && was.indexOf("reparando-") !== 0) arriving = true
    frame = 0
    loops = 0
  }
  onShownChanged: { frame = 0; loops = 0 }

  FileView {
    id: file
    path: (Quickshell.env("XDG_RUNTIME_DIR") || "/run/user/1001") + "/uke-actualizador/estado.json"
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: {
      try { root.st = JSON.parse(text()) } catch (e) { /* half-written: the next change brings it */ }
      root.now = Date.now()
    }
    onLoadFailed: root.st = null
  }

  // Only while estado.json is missing (before the first check): look again every minute. While «listo» shows,
  // every 5 s, so it goes a minute after finishing.
  Timer {
    interval: root.scene === "hecho" ? 5000 : 60000
    repeat: true
    running: root.st === null || root.scene === "hecho"
    onTriggered: { if (root.st === null) file.reload(); root.now = Date.now() }
  }

  // The animation: only when there is more than one frame and the widget is on screen. «hecho» plays three
  // times and stays still; the arrival plays once.
  Timer {
    interval: root.sprite ? Math.round(1000 / root.sprite.fps) : 1000
    repeat: true
    running: root.visible && root.sprite !== null && root.sprite.frames > 1 && !(root.shown === "hecho" && root.loops >= 3)
             && !(root.resting && root.loops >= 2)
    onTriggered: {
      var n = root.sprite.frames
      if (root.frame + 1 >= n) {
        if (root.arriving) { root.arriving = false; return }
        root.loops++
        if (root.shown === "hecho" && root.loops >= 3) return
        if (root.resting && root.loops >= 2) { root.frame = 0; return }
      }
      root.frame = (root.frame + 1) % n
    }
  }

  Timer {
    interval: 30000
    running: root.visible && root.resting && root.loops >= 2
    onTriggered: root.loops = 0
  }

  Timer { id: bubbleTimer; interval: 4000; onTriggered: root.bubble = false }

  function say(text) { bubbleText = text; bubble = true; bubbleTimer.restart() }

  function bubbleFor(s) {
    if (!s) return ""
    var m = s.mensaje || ""
    if (s.actual && (s.fase === "descargando" || s.fase === "instalando" || s.fase === "apps")) m += " · " + s.actual
    if (s.fase === "reparando" && s.ia) m = (family(s) === "claude" ? "Claude" : "La IA") + " " + ({ llegando: "llega", leyendo: "lee el registro",
      ejecutando: "prueba algo", pensando: "piensa", escribiendo: "escribe el informe", volviendo: "vuelve atrás", fin: "termina" }[s.ia.haciendo] || "trabaja")
    if (s.ia_sin_sesion) m += " · sin reparación: " + (/no tiene un token/.test(s.ia_motivo || "") ? "el token guardado no vale" : "Claude Code no tiene sesión")
    if (s.reinicio && (s.fase === "al-dia" || s.fase === "hecho" || s.fase === "reinicio"))
      m = "Reinicia cuando quieras" + (s.motivos_reinicio && s.motivos_reinicio.length ? " (" + s.motivos_reinicio.join(", ") + ")" : "")
    if (s.fase === "al-dia" && !s.reinicio) m = "Todo al día" + (s.comprobado ? " · " + s.comprobado.substr(11, 5) : "")
    return m
  }

  Row {
    id: row
    anchors.verticalCenter: parent.verticalCenter
    spacing: 6

    Item {
      id: viewport
      width: 64
      height: 32
      anchors.verticalCenter: parent.verticalCenter
      clip: true
      Image {
        source: root.shown ? Qt.resolvedUrl("sprites/" + root.shown + ".png") : ""
        smooth: false
        mipmap: false
        cache: true
        width: root.sprite ? root.sprite.frames * 64 : 64
        height: 32
        sourceSize.height: 16
        x: -root.frame * 64
      }
    }

    Text {
      anchors.verticalCenter: parent.verticalCenter
      visible: text !== ""
      textFormat: Text.PlainText
      text: root.label(root.st, root.scene)
      color: root.colorFor(root.scene)
      font.family: root.monoFamily
      font.pixelSize: root.scene === "disponible" ? 15 : 12
      font.bold: true
    }

    // the tap's bubble, inside the bar
    Rectangle {
      visible: root.bubble
      anchors.verticalCenter: parent.verticalCenter
      height: 24
      width: Math.min(bubbleLabel.implicitWidth + 20, 420)
      color: "#24283b"
      border.width: 2
      border.color: root.scene === "error" || root.scene.indexOf("rendido") === 0 ? root.palette.rojo
                    : root.scene === "reinicio" ? root.palette.amarillo : root.palette.apagado
      Text {
        id: bubbleLabel
        anchors.verticalCenter: parent.verticalCenter
        x: 10
        width: parent.width - 20
        elide: Text.ElideRight
        textFormat: Text.PlainText
        text: root.bubbleText
        color: "#c0caf5"
        font.family: root.fontFamily
        font.pixelSize: 12
        font.bold: true
      }
    }
  }

  MouseArea {
    anchors.fill: parent
    pressAndHoldInterval: 700
    onClicked: {
      if (root.bubble) { root.bubble = false; return }
      if (root.st && root.st.fase === "disponible") {
        Quickshell.execDetached(["systemctl", "--user", "start", "--no-block", "uke-actualizador.service"])
        root.say("Empieza: " + (root.st.pendientes || "") + " actualizaciones")
        return
      }
      root.say(root.bubbleFor(root.st))
    }
    onPressAndHold: {
      Quickshell.execDetached(["systemctl", "--user", "start", "--no-block", "uke-actualizador-check.service"])
      root.say("Comprobando ahora")
    }
  }
}
