// SPDX-License-Identifier: MIT
import QtQuick
import qs.Commons
import qs.Commons as Commons
import "NotificationsModel.js" as NotificationsModel
import "Readable.js" as Readable

// A row of the notification shade (QuickSettings.qml): the sender's glyph,
// app and age, summary, and two lines of the body. A tap runs what a tap on
// the toast would have. A sideways swipe moves the row with the finger and
// fades it; let go past 35% of the width, or flick it, and it flies off that
// side, the gap closes, and the host forgets that one notification (a toast
// still on screen goes with it). Short of that it springs back. Both
// gestures start only past a drag threshold, so a tap still taps, and the
// swipe takes sideways movement only, so the list still scrolls.
Item {
  id: row

  // The quick-settings sheet: foreground, nowMs, openNotification(entry)
  // and forgetNotification(entry).
  property var host: null
  property var entry: ({})
  // Off while the list is scrolling.
  property bool swipeEnabled: true
  readonly property bool actionable: !!NotificationsModel.tapArgv(entry)
  readonly property color foreground: host ? host.foreground : Commons.Color.popups.text

  // How far the row has been swiped sideways (px), and the finger's speed
  // when it was let go (px/s).
  property real swipeOffset: 0
  property real swipeVelocity: 0
  property bool dismissing: false
  // 1 in the list; down to 0 as the gap closes after a swipe away.
  property real fold: 1
  readonly property bool swiping: swipeHandler.active || swipeAnimation.running || dismissing

  // uke (10-dic-2026, diseño final de avisos, estilo C): dentro de la tarjeta de su app, una fila con
  // avatar redondo del color de la app (el glifo del emisor o las iniciales), título en negrita, una
  // línea de cuerpo, la hora a la derecha y, si trae progreso (descargas), una barra fina.
  readonly property color appColor: NotificationsModel.appColor(entry.app)
  readonly property bool hasProgress: typeof entry.progress === "number" && entry.progress >= 0
  readonly property real naturalHeight: Math.max(Style.space(56), rowText.implicitHeight + Style.spacing.md * 2)
  height: naturalHeight * fold
  visible: fold > 0
  clip: fold < 1

  function finishSwipe() {
    var way = NotificationsModel.swipeOutcome(swipeOffset, swipeVelocity, width, Style.space(900))
    swipeAnimation.dismiss = way !== 0
    swipeAnimation.to = way * (width + Style.space(24))
    if (way !== 0) dismissing = true
    swipeAnimation.restart()
  }

  // Lo que asoma al deslizar: fondo rojo con la papelera.
  Rectangle {
    anchors.fill: parent
    radius: Style.space(12)
    visible: row.swipeOffset !== 0
    color: Qt.rgba(0.97, 0.46, 0.56, 0.20)
    Text {
      anchors.verticalCenter: parent.verticalCenter
      anchors.right: row.swipeOffset < 0 ? parent.right : undefined
      anchors.left: row.swipeOffset > 0 ? parent.left : undefined
      anchors.margins: Style.spacing.lg
      textFormat: Text.PlainText
      text: "󰆴"
      color: "#f7768e"
      font.family: Style.font.family
      font.pixelSize: Style.font.iconLarge
    }
  }

  Item {
    id: card
    width: row.width
    height: row.naturalHeight
    transform: Translate { x: row.swipeOffset }

    Rectangle {
      anchors.fill: parent
      radius: Style.space(12)
      color: rowTap.pressed ? Style.pressedFillFor(row.foreground, Commons.Color.accent)
           : row.swipeOffset !== 0 ? (row.host ? row.host.cardColor : "transparent") : "transparent"
    }
    // separador fino arriba, como en la maqueta
    Rectangle {
      anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: Style.spacing.md; rightMargin: Style.spacing.md }
      height: 1
      color: Qt.rgba(row.foreground.r, row.foreground.g, row.foreground.b, 0.08)
    }

    Rectangle {
      id: avatar
      anchors.left: parent.left
      anchors.leftMargin: Style.spacing.md
      anchors.verticalCenter: parent.verticalCenter
      width: Style.space(34); height: width; radius: width / 2
      color: row.entry.urgency === 2 ? Commons.Color.urgent : row.appColor
      Text {
        anchors.centerIn: parent
        textFormat: Text.PlainText
        readonly property string ini: NotificationsModel.initials(row.entry.summary || row.entry.body)
        text: row.entry.glyph ? row.entry.glyph : (ini !== "" ? ini : "󰂚")
        color: Commons.Color.popups.background
        font.family: Style.font.family
        font.pixelSize: row.entry.glyph || ini === "" ? Style.space(18) : Style.space(14)
        font.bold: true
      }
    }

    Text {
      id: rowAge
      anchors.right: parent.right
      anchors.rightMargin: Style.spacing.md
      anchors.top: rowText.top
      textFormat: Text.PlainText
      text: NotificationsModel.ago(row.entry.timestamp, row.host ? row.host.nowMs : Date.now())
      color: Qt.darker(row.foreground, 1.45)
      font.family: Style.font.family
      font.pixelSize: Readable.px(Style.font.caption)
    }

    Column {
      id: rowText
      anchors.left: avatar.right
      anchors.leftMargin: Style.spacing.lg
      anchors.right: rowAge.left
      anchors.rightMargin: Style.spacing.md
      anchors.verticalCenter: parent.verticalCenter
      spacing: Style.spacing.xxs

      Text {
        visible: text !== ""
        width: parent.width
        textFormat: Text.PlainText
        text: row.entry.summary || ""
        color: row.foreground
        font.family: Style.font.family
        font.pixelSize: Style.font.body
        font.bold: true
        elide: Text.ElideRight
      }

      Text {
        visible: text !== ""
        width: parent.width
        textFormat: Text.PlainText
        text: row.entry.body || ""
        color: Qt.darker(row.foreground, 1.18)
        font.family: Style.font.family
        font.pixelSize: Style.font.body
        wrapMode: Text.Wrap
        maximumLineCount: 2
        elide: Text.ElideRight
      }

      Rectangle {
        visible: row.hasProgress
        width: parent.width
        height: Style.space(4)
        radius: height / 2
        color: Qt.rgba(row.foreground.r, row.foreground.g, row.foreground.b, 0.12)
        Rectangle {
          width: parent.width * Math.max(0, Math.min(100, row.entry.progress || 0)) / 100
          height: parent.height
          radius: parent.radius
          color: row.appColor
        }
      }
    }
  }

  // A tap, not a drag: the tap is cancelled once the finger moves past the
  // threshold, and the swipe or the list's scroll takes over.
  TapHandler {
    id: rowTap
    enabled: row.actionable && !row.dismissing
    gesturePolicy: TapHandler.DragThreshold
    onTapped: if (row.host) row.host.openNotification(row.entry)
  }

  HoverHandler {
    enabled: row.actionable
    cursorShape: Qt.PointingHandCursor
  }

  // Sideways only: a vertical drag is left to the list, which scrolls.
  DragHandler {
    id: swipeHandler
    target: null
    yAxis.enabled: false
    dragThreshold: Style.space(12)
    enabled: row.swipeEnabled && !row.dismissing
    onActiveChanged: {
      if (active) {
        swipeAnimation.stop()
        row.swipeVelocity = 0
      } else {
        row.finishSwipe()
      }
    }
    onActiveTranslationChanged: {
      if (!active) return
      row.swipeOffset = activeTranslation.x
      row.swipeVelocity = centroid.velocity.x
    }
  }

  SequentialAnimation {
    id: swipeAnimation
    property real to: 0
    property bool dismiss: false
    NumberAnimation {
      target: row
      property: "swipeOffset"
      to: swipeAnimation.to
      duration: Style.duration(swipeAnimation.dismiss ? 140 : 200)
      easing.type: swipeAnimation.dismiss ? Easing.InQuad : Easing.OutBack
    }
    ScriptAction {
      script: if (swipeAnimation.dismiss) foldAnimation.start()
    }
  }

  // The gap closes, then the host takes the entry out of the list (which
  // replaces this row) and forgets the notification.
  SequentialAnimation {
    id: foldAnimation
    NumberAnimation {
      target: row
      property: "fold"
      to: 0
      duration: Style.duration(160)
      easing.type: Easing.OutCubic
    }
    ScriptAction {
      script: if (row.host) row.host.forgetNotification(row.entry)
    }
  }
}
