// Una tarjeta emergente, pensada para el dedo (estilo provisional del camino C:
// tarjeta grande, icono o avatar a la izquierda, botones de 44 px).
//   tocar            → abrir (acción default, ventana del emisor, enlace o app)
//   deslizar ← / →   → descartar (pasa al historial del panel)
//   pulsación larga  → opciones: silenciar la app 1 h, no molestar, copiar texto
//   «Responder»      → campo de texto + teclado en pantalla (sendInlineReply)
// Las de debajo de la primera van compactas (título + 1 línea, sin botones ni imagen);
// un código o un aviso crítico va siempre completo.
// Sin sombras, sin capas ni MultiEffect: solo rectángulos, texto e imágenes
// decodificadas a su tamaño de pantalla. Lo único que anima es x/opacity/height.
import QtQuick
import QtQuick.Controls
import Quickshell
import qs.Commons

import "omarchy/Security.js" as Security
import "omarchy/Icons.js" as Icons
import "omarchy/Delivery.js" as Delivery
import "Model.js" as Model

Item {
  id: card
  required property var service
  required property var row

  readonly property string key: String(row.key)
  readonly property bool critical: row.urgency === 2
  readonly property var deeds: { try { return JSON.parse(row.deedsJson || "[]") } catch (e) { return [] } }
  readonly property color fg: Color.notifications.text
  readonly property color dim: Qt.darker(fg, 1.45)
  readonly property color bg: Color.notifications.background
  readonly property color accent: critical ? Color.urgent : Color.notifications.countdown
  // uke (10-dic-2026, diseño final): los emisores anónimos (omarchy-notification-send, notify-send) son «Sistema»,
  // y el cuadro del icono, sin imagen, va del color de la app (la misma paleta que el panel de omamobile).
  readonly property bool anonymous: { var a = String(row.app || ""); return a === "" || a === "omarchy-action" || a === "notify-send" }
  readonly property string appName: anonymous ? "Sistema" : String(row.source || row.app || "Aviso")
  readonly property color appColor: {
    var known = { "Sistema": "#ff9e64", "Tutor": "#bb9af7", "app-estudio": "#bb9af7", "Batería": "#9ece6a", "Bluetooth": "#7aa2f7",
                  "Red": "#7dcfff", "Tailscale": "#7dcfff", "Nextcloud": "#7aa2f7", "Grabación": "#f7768e", "Actualizador": "#7dcfff",
                  "Capturas": "#2ac3de", "Firefox": "#ff9e64", "Disco": "#e0af68" }
    var pal = ["#7aa2f7", "#bb9af7", "#7dcfff", "#9ece6a", "#ff9e64", "#e0af68", "#2ac3de", "#f7768e"]
    var a = anonymous ? "Sistema" : String(row.app || "")
    if (known[a]) return known[a]
    var h = 0
    for (var i = 0; i < a.length; i++) h = (h * 31 + a.charCodeAt(i)) >>> 0
    return pal[h % pal.length]
  }
  readonly property real pad: Style.space(14)
  // La pila pone compact en las de debajo de la primera.
  property bool compact: false
  readonly property bool small: compact && !critical && !String(row.code || "") && !replying && !menuOpen && !expanded
  readonly property real slot: Style.space(small ? 34 : 48)
  // Código copiado: la tarjeta lo dice en verde y se va sola.
  property bool copied: false
  readonly property color okColor: "#3fa66b"
  Timer { id: copiedClose; interval: 1100; onTriggered: card.leave(1, "activated") }
  readonly property real touch: Style.space(44)

  property bool menuOpen: false
  property bool replying: false
  property bool expanded: false
  property bool leaving: false
  property real swipe: 0
  property real fold: 1
  property real enter: 0

  // El reloj de caducidad se para con el dedo encima, el menú o la respuesta.
  readonly property bool held: tap.pressed || drag.active || menuOpen || replying || expanded
  Timer {
    id: life
    interval: Math.max(1000, card.row.duration || 1)
    running: (card.row.duration || 0) > 0 && !card.held && !card.leaving
    onTriggered: card.leave(1, "expired")
  }
  // Una actualización (progreso, replaces_id) vuelve a dar vida entera.
  property double renewed: row.renewed || 0
  onRenewedChanged: if (life.running) life.restart()

  implicitHeight: (plate.height) * fold
  height: implicitHeight
  clip: fold < 1
  opacity: enter * (1 - 0.7 * Math.min(1, Math.abs(swipe) / Math.max(1, width)))

  Component.onCompleted: enterAnim.start()
  NumberAnimation { id: enterAnim; target: card; property: "enter"; from: 0; to: 1; duration: Style.duration(200); easing.type: Easing.OutCubic }

  function leave(direction, reason) {
    if (leaving) return
    leaving = true
    if (replying) { service.replyingKey = ""; service.keyboard(false) }
    outAnim.to = (direction < 0 ? -1 : 1) * (width + Style.space(40))
    outAnim.reason = reason
    outAnim.start()
  }

  SequentialAnimation {
    id: outAnim
    property real to: 0
    property string reason: "dismissed"
    NumberAnimation { target: card; property: "swipe"; to: outAnim.to; duration: Style.duration(160); easing.type: Easing.InQuad }
    NumberAnimation { target: card; property: "fold"; to: 0; duration: Style.duration(140); easing.type: Easing.OutCubic }
    ScriptAction { script: card.service.finishClose(card.key, outAnim.reason, false) }
  }

  NumberAnimation { id: snapBack; target: card; property: "swipe"; to: 0; duration: Style.duration(200); easing.type: Easing.OutBack }

  // ------------------------------------------------------------- la tarjeta
  Rectangle {
    id: plate
    width: parent.width
    height: content.implicitHeight + card.pad * 2
    x: card.swipe + (1 - card.enter) * Style.space(60)
    radius: Style.space(22)
    color: card.bg
    border.width: Math.max(1, Style.space(1))
    border.color: card.critical ? Color.urgent : Qt.rgba(card.fg.r, card.fg.g, card.fg.b, 0.14)

    // Franja de urgencia a la izquierda.
    Rectangle {
      visible: card.critical
      width: Style.space(5); radius: width / 2
      anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: Style.space(10) }
      color: Color.urgent
    }

    // Toque y pulsación larga: debajo de los botones, que ganan su propio toque.
    TapHandler {
      id: tap
      gesturePolicy: TapHandler.DragThreshold
      longPressThreshold: 0.5
      enabled: !card.leaving
      onTapped: {
        if (card.menuOpen) { card.menuOpen = false; return }
        if (card.replying) return
        card.service.activate(card.key)
      }
      onLongPressed: card.menuOpen = !card.menuOpen
    }

    DragHandler {
      id: drag
      target: null
      yAxis.enabled: false
      dragThreshold: Style.space(14)
      enabled: !card.leaving && !card.replying
      property real velocity: 0
      onActiveChanged: {
        if (active) { snapBack.stop(); velocity = 0; return }
        var way = Model.swipeOutcome(card.swipe, velocity, card.width, Style.space(900))
        if (way !== 0) card.leave(way, "dismissed")
        else snapBack.start()
      }
      onActiveTranslationChanged: {
        if (!active) return
        card.swipe = activeTranslation.x
        velocity = centroid.velocity.x
      }
    }

    Column {
      id: content
      x: card.pad + (card.critical ? Style.space(8) : 0)
      y: card.pad
      width: plate.width - x - card.pad
      spacing: Style.space(10)

      Row {
        id: head
        width: parent.width
        spacing: Style.space(12)

        // Icono, avatar o inicial.
        Item {
          id: thumb
          width: card.slot; height: card.slot
          readonly property string sent: /^image:\/\/qsimage\/[0-9]+\/[0-9]+$/.test(String(card.row.image || ""))
                                         ? String(card.row.image) : Security.localImageUrl(card.row.image)
          readonly property var sources: {
            var appsRevision = DesktopEntries.applications.values.length
            var want = Icons.candidates(card.row)
            var out = []
            if (sent && !wide.active) out.push(sent)
            for (var i = 0; i < want.themed.length; i++) {
              var p = Quickshell.iconPath(want.themed[i], true)
              if (p) { out.push(p); break }
            }
            for (var j = 0; j < want.entries.length; j++) {
              var e = DesktopEntries.heuristicLookup(want.entries[j])
              var q = e && e.icon ? Quickshell.iconPath(e.icon, true) : ""
              if (q) { out.push(q); break }
            }
            return out
          }
          property int failed: 0
          readonly property string best: sources[failed] || ""

          Rectangle {
            anchors.fill: parent
            radius: Style.space(14)
            visible: pic.status !== Image.Ready
            color: card.row.urgency === 2 ? Qt.rgba(card.accent.r, card.accent.g, card.accent.b, 0.22) : card.appColor
            Text {
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: card.row.glyph ? String(card.row.glyph)
                  : card.anonymous ? "󰒓" : card.appName.substring(0, 1).toUpperCase()
              color: card.row.urgency === 2 ? card.fg : "#1a1b26"
              font.family: Delivery.omarchyGlyph(card.row.glyph) ? "omarchy" : Style.font.family
              font.pixelSize: Style.font.title * 1.4
              font.weight: Font.DemiBold
            }
          }
          Image {
            id: pic
            anchors.fill: parent
            source: thumb.best
            asynchronous: true
            fillMode: thumb.best === thumb.sent ? Image.PreserveAspectCrop : Image.PreserveAspectFit
            sourceSize.width: card.slot * 2
            sourceSize.height: card.slot * 2
            onStatusChanged: if (status === Image.Error && thumb.failed < thumb.sources.length) thumb.failed += 1
          }
        }

        Column {
          width: head.width - thumb.width - head.spacing
          spacing: Style.space(3)

          Row {
            width: parent.width
            spacing: Style.space(6)
            Text {
              id: appLabel
              textFormat: Text.PlainText
              text: card.appName
              color: card.dim
              font.family: Style.font.family
              font.pixelSize: Style.font.caption * 1.15
              elide: Text.ElideRight
              width: Math.min(implicitWidth, parent.width - when.implicitWidth - stackBadge.width - Style.space(16))
            }
            Text {
              id: when
              textFormat: Text.PlainText
              text: "· " + Model.timeAgo(card.row.ts, card.service.nowMs)
              color: card.dim
              font.family: Style.font.family
              font.pixelSize: Style.font.caption * 1.15
            }
            Rectangle {
              id: stackBadge
              visible: (card.row.stack || 1) > 1
              width: visible ? badgeText.implicitWidth + Style.space(12) : 0
              height: badgeText.implicitHeight + Style.space(2)
              radius: height / 2
              color: Qt.rgba(card.accent.r, card.accent.g, card.accent.b, 0.3)
              Text {
                id: badgeText
                anchors.centerIn: parent
                textFormat: Text.PlainText
                text: "+" + ((card.row.stack || 1) - 1)
                color: card.fg
                font.family: Style.font.family
                font.pixelSize: Style.font.caption
              }
            }
          }

          Text {
            width: parent.width
            textFormat: Text.PlainText
            text: String(card.row.summary || "")
            visible: text.length > 0
            color: card.fg
            font.family: Style.font.family
            font.pixelSize: Style.font.title * 1.15
            font.weight: Font.DemiBold
            wrapMode: Text.Wrap
            maximumLineCount: card.small ? 1 : card.expanded ? 6 : 2
            elide: Text.ElideRight
          }

          Text {
            id: bodyText
            width: parent.width
            textFormat: Text.StyledText
            text: String(card.row.bodyRich || "")
            visible: String(card.row.body || "").length > 0
            color: Qt.darker(card.fg, 1.12)
            linkColor: card.accent
            font.family: Style.font.family
            font.pixelSize: Style.font.body * 1.15
            wrapMode: Text.Wrap
            maximumLineCount: card.small ? 1 : card.expanded ? 14 : 3
            elide: Text.ElideRight
            onLinkActivated: function(link) { Security.openExternalUrl(link) }
          }

          // Ver más / menos, solo si el texto no cabe.
          Text {
            visible: !card.small && (bodyText.truncated || card.expanded)
            textFormat: Text.PlainText
            text: card.expanded ? "Ver menos" : "Ver más"
            color: card.accent
            font.family: Style.font.family
            font.pixelSize: Style.font.caption * 1.15
            TapHandler { onTapped: card.expanded = !card.expanded }
          }
        }
      }

      // Imagen grande (captura, carátula apaisada): solo si el emisor mandó una imagen ancha.
      Item {
        id: wide
        property bool active: !card.small && probe.status === Image.Ready && Model.isWidePicture(probe.implicitWidth, probe.implicitHeight)
        width: parent.width
        height: active ? Math.min(Style.space(220), width * probe.implicitHeight / Math.max(1, probe.implicitWidth)) : 0
        visible: active
        clip: true
        Image {
          id: probe
          anchors.fill: parent
          source: thumb.sent
          asynchronous: true
          fillMode: Image.PreserveAspectCrop
          sourceSize.width: Math.round(wide.width * 1.5)
        }
      }

      // El código, grande, para leerlo de un vistazo.
      Text {
        visible: String(card.row.code || "").length > 0 && !card.small
        width: parent.width
        textFormat: Text.PlainText
        text: String(card.row.code || "").replace(/^(\d{3})(\d{3})$/, "$1 $2")
        color: card.copied ? card.okColor : card.fg
        font.family: "monospace"
        font.pixelSize: Style.font.title * 2.1
        font.weight: Font.DemiBold
        font.letterSpacing: Style.space(3)
      }

      // Progreso (hint value 0–100).
      Row {
        visible: card.row.progress >= 0
        width: parent.width
        spacing: Style.space(10)
        Rectangle {
          id: track
          width: parent.width - pct.implicitWidth - Style.space(10)
          height: Style.space(8)
          radius: height / 2
          anchors.verticalCenter: parent.verticalCenter
          color: Qt.rgba(card.fg.r, card.fg.g, card.fg.b, 0.14)
          Rectangle {
            height: parent.height; radius: parent.radius
            width: parent.width * Math.max(0, card.row.progress) / 100
            color: card.accent
            Behavior on width { NumberAnimation { duration: Style.duration(200) } }
          }
        }
        Text {
          id: pct
          textFormat: Text.PlainText
          text: Math.max(0, card.row.progress) + " %"
          color: card.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.caption * 1.15
        }
      }

      // Botones: códigos, --action de Omarchy, acciones del emisor y «Responder».
      Flow {
        visible: !card.small && !card.menuOpen && !card.replying && (card.deeds.length > 0 || card.row.hasReply)
        width: parent.width
        spacing: Style.space(8)
        Repeater {
          model: card.deeds
          delegate: Chip {
            required property var modelData
            required property int index
            label: modelData.kind !== "code" ? modelData.label : card.copied ? "Copiado ✓" : "Copiar " + modelData.value
            primary: index === 0
            ok: modelData.kind === "code" && card.copied
            onClicked: {
              if (modelData.kind === "code") {
                if (card.copied) return
                if (card.service.runDeed(card.key, index, true)) { card.copied = true; copiedClose.start() }
                return
              }
              card.service.runDeed(card.key, index)
            }
          }
        }
        Chip {
          visible: card.row.hasReply
          label: "Responder"
          primary: card.deeds.length === 0
          onClicked: card.startReply()
        }
      }

      // Respuesta en línea.
      Row {
        visible: card.replying
        width: parent.width
        spacing: Style.space(8)
        TextField {
          id: field
          width: parent.width - send.width - Style.space(8)
          height: card.touch
          placeholderText: card.row.replyHint || "Responder…"
          color: card.fg
          placeholderTextColor: card.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.body * 1.2
          background: Rectangle {
            radius: Style.space(14)
            color: Qt.rgba(card.fg.r, card.fg.g, card.fg.b, 0.08)
            border.width: 1
            border.color: field.activeFocus ? card.accent : "transparent"
          }
          onAccepted: card.service.sendReply(card.key, text)
          Keys.onEscapePressed: card.stopReply()
        }
        Chip {
          id: send
          label: "Enviar"
          primary: true
          onClicked: card.service.sendReply(card.key, field.text)
        }
      }

      // Pulsación larga: opciones.
      Flow {
        visible: card.menuOpen
        width: parent.width
        spacing: Style.space(8)
        Chip {
          label: "Silenciar " + card.appName.slice(0, 18) + " 1 h"
          onClicked: { card.service.muteApp(card.row.app, 60); card.leave(1, "dismissed") }
        }
        Chip {
          label: card.service.doNotDisturb ? "Quitar no molestar" : "No molestar"
          onClicked: { card.service.setDoNotDisturb(!card.service.doNotDisturb); card.menuOpen = false }
        }
        Chip {
          label: "Copiar texto"
          onClicked: { card.service.copyText(String(card.row.summary) + "\n" + String(card.row.bodyLine)); card.menuOpen = false }
        }
        Chip {
          label: "Cerrar"
          onClicked: card.leave(1, "dismissed")
        }
      }
    }
  }

  // Salvaguardas de la respuesta (la capa toma el teclado en exclusiva mientras tanto):
  // solo una tarjeta responde a la vez, y 60 s sin escribir la cancelan.
  Connections {
    target: card.service
    function onReplyingKeyChanged() {
      if (card.replying && card.service.replyingKey !== card.key) { card.replying = false; replyIdle.stop() }
    }
  }
  Timer { id: replyIdle; interval: 60000; onTriggered: card.stopReply() }
  Connections {
    target: field
    function onTextChanged() { if (card.replying) replyIdle.restart() }
  }
  Component.onDestruction: if (replying && service.replyingKey === key) { service.replyingKey = ""; service.keyboard(false) }

  function startReply() {
    replyIdle.restart()
    replying = true
    service.replyingKey = key
    field.forceActiveFocus()
    service.keyboard(true)
  }
  function stopReply() {
    replying = false
    replyIdle.stop()
    if (service.replyingKey === key) service.replyingKey = ""
    service.keyboard(false)
  }

  // Botón de dedo: 44 px de alto como mínimo.
  component Chip: Rectangle {
    id: chip
    property string label: ""
    property bool primary: false
    property bool ok: false
    signal clicked()
    height: card.touch
    width: Math.max(card.touch * 1.6, chipText.implicitWidth + Style.space(28))
    radius: height / 2
    color: ok ? Qt.rgba(0.25, 0.65, 0.42, 0.45) : primary ? Qt.rgba(card.accent.r, card.accent.g, card.accent.b, chipTap.pressed ? 0.55 : 0.35)
                   : Qt.rgba(card.fg.r, card.fg.g, card.fg.b, chipTap.pressed ? 0.2 : 0.09)
    Text {
      id: chipText
      anchors.centerIn: parent
      textFormat: Text.PlainText
      text: chip.label
      color: card.fg
      font.family: Style.font.family
      font.pixelSize: Style.font.body * 1.1
      font.weight: chip.primary ? Font.DemiBold : Font.Normal
    }
    TapHandler {
      id: chipTap
      gesturePolicy: TapHandler.WithinBounds
      grabPermissions: PointerHandler.CanTakeOverFromAnything
      onTapped: chip.clicked()
    }
  }
}
