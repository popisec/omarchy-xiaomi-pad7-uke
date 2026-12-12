import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.Commons
import qs.Ui
import "Library.js" as Lib

// Full-screen player: big cover (swipe left/right = next/previous, down = close, tap = pause), big
// controls, seek bar and the editable queue beside it (below it in portrait). Created by Panel.qml's
// LazyLoader only while open, so it costs nothing closed; it uses the panel's Service (same mpv, same queue).
PanelWindow {
  id: root
  property var nd: null
  signal closeRequested()

  readonly property var song: nd ? nd.current : null
  readonly property bool playing: !!song && !nd.paused
  readonly property color fg: Color.foreground
  readonly property color dim: Qt.darker(fg, 1.55)
  readonly property string fontFamily: Style.font.family
  readonly property bool landscape: width >= height
  readonly property real big: Style.space(76)
  readonly property real mid: Style.space(60)

  anchors { top: true; bottom: true; left: true; right: true }
  exclusionMode: ExclusionMode.Ignore
  WlrLayershell.layer: WlrLayer.Overlay
  WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
  WlrLayershell.namespace: "uke-navidrome-full"
  color: Color.background

  Item {
    anchors.fill: parent
    focus: true
    Keys.onPressed: function(e) {
      e.accepted = true
      if (e.key === Qt.Key_Escape || e.text === "f") root.closeRequested()
      else if (e.key === Qt.Key_Space || e.text === "p") root.nd.togglePause()
      else if (e.key === Qt.Key_Right || e.text === "n") root.nd.next()
      else if (e.key === Qt.Key_Left || e.text === "b") root.nd.previous()
      else e.accepted = false
    }

    GridLayout {
      anchors.fill: parent
      anchors.margins: Style.space(28)
      columns: root.landscape ? 2 : 1
      columnSpacing: Style.space(36)
      rowSpacing: Style.space(20)

      // --- now playing -------------------------------------------------------
      ColumnLayout {
        // Landscape: fixed half for the player, the queue takes the rest (both fillWidth gave the queue ~290 px).
        Layout.fillWidth: !root.landscape
        Layout.fillHeight: root.landscape
        Layout.preferredWidth: root.landscape ? Math.round(root.width * 0.52) : -1
        spacing: Style.space(14)

        Item { Layout.fillHeight: true; visible: root.landscape }

        SwipeCover {
          Layout.alignment: Qt.AlignHCenter
          size: Math.min(root.landscape ? root.height * 0.52 : root.width * 0.62, root.landscape ? root.width * 0.42 : root.height * 0.38)
          decode: 640
          nd: root.nd
          coverId: root.song ? root.song.coverArt || "" : ""
          foreground: root.fg
          fontFamily: root.fontFamily
          allowDown: true
          onTapped: root.nd.togglePause()
          onSwipedDown: root.closeRequested()
        }

        Text {
          Layout.fillWidth: true
          horizontalAlignment: Text.AlignHCenter
          textFormat: Text.PlainText
          text: root.song ? root.song.title : "Nada sonando"
          color: root.fg
          font.family: root.fontFamily
          font.pixelSize: Style.font.display
          font.bold: true
          elide: Text.ElideRight
        }
        Text {
          Layout.fillWidth: true
          horizontalAlignment: Text.AlignHCenter
          textFormat: Text.PlainText
          text: root.song ? root.song.artist + " · " + root.song.album : ""
          color: root.dim
          font.family: root.fontFamily
          font.pixelSize: Style.font.title
          elide: Text.ElideRight
        }

        RowLayout {
          Layout.fillWidth: true
          spacing: Style.space(10)
          Text { textFormat: Text.PlainText; text: Lib.clock(root.nd ? root.nd.position : 0); color: root.dim; font.family: root.fontFamily; font.pixelSize: Style.font.body }
          PanelSlider {
            Layout.fillWidth: true
            Layout.preferredHeight: Style.space(48)
            minimum: 0
            maximum: Math.max(1, root.nd ? root.nd.duration : 1)
            step: 1
            value: root.nd ? root.nd.position : 0
            trackHeight: Style.space(8)
            knobSize: Style.space(26)
            enabled: !!root.song
            onReleased: function(v) { root.nd.seek(v) }
          }
          Text { textFormat: Text.PlainText; text: Lib.clock(root.nd ? root.nd.duration : 0); color: root.dim; font.family: root.fontFamily; font.pixelSize: Style.font.body }
        }

        RowLayout {
          Layout.alignment: Qt.AlignHCenter
          spacing: Style.space(18)
          PanelActionButton {
            size: root.mid; fontSize: Style.font.icon * 1.6
            iconText: String.fromCodePoint(0xF049F)
            tooltipText: "Todo al azar"
            foreground: root.nd && root.nd.mode === "random" ? Color.accent : root.dim
            onClicked: root.nd.startRandom()
          }
          PanelActionButton { size: root.big; fontSize: Style.font.icon * 2.2; iconText: String.fromCodePoint(0xF04AE); foreground: root.fg; enabled: !!root.song; onClicked: root.nd.previous() }
          PanelActionButton {
            size: root.big * 1.2; fontSize: Style.font.icon * 3
            bordered: true
            iconText: String.fromCodePoint(root.playing ? 0xF03E4 : 0xF040A)
            foreground: root.fg
            enabled: !!root.song
            onClicked: root.nd.togglePause()
          }
          PanelActionButton { size: root.big; fontSize: Style.font.icon * 2.2; iconText: String.fromCodePoint(0xF04AD); foreground: root.fg; enabled: !!root.song; onClicked: root.nd.next() }
          PanelActionButton {
            size: root.mid; fontSize: Style.font.icon * 1.6
            iconText: String.fromCodePoint(0xF0439)
            tooltipText: "Radio de esta canción"
            foreground: root.nd && root.nd.mode === "radio" ? Color.accent : root.dim
            enabled: !!root.song
            onClicked: root.nd.startRadio(null)
          }
        }

        Item { Layout.fillHeight: true; visible: root.landscape }
      }

      // --- queue ---------------------------------------------------------------
      ColumnLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: Style.space(8)

        RowLayout {
          Layout.fillWidth: true
          Text {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            readonly property string m: !root.nd ? "" : root.nd.mode === "radio" ? " · Radio" : root.nd.mode === "random" ? " · Todo al azar" : root.nd.mode === "shuffle" ? " · Aleatorio" : ""
            text: "Cola · " + (root.nd ? root.nd.queue.length : 0) + m
            color: root.fg
            font.family: root.fontFamily
            font.pixelSize: Style.font.title
            font.bold: true
          }
          Text {
            visible: !!root.nd && !root.nd.online
            textFormat: Text.PlainText
            text: String.fromCodePoint(0xF05AA) + " sin conexión"
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Style.font.body
          }
          PanelActionButton {
            size: root.mid; fontSize: Style.font.icon * 1.6
            iconText: String.fromCodePoint(0xF0156)   // nf-md-close
            tooltipText: "Cerrar  ( Esc )"
            foreground: root.fg
            onClicked: root.closeRequested()
          }
        }

        QueueList {
          Layout.fillWidth: true
          Layout.fillHeight: true
          nd: root.nd
          foreground: root.fg
          fontFamily: root.fontFamily
          rowHeight: Style.space(64)
          fontSize: Style.font.title
        }
      }
    }
  }
}
