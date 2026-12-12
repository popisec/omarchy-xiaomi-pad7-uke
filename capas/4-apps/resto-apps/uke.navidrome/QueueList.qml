import QtQuick
import QtQuick.Controls
import qs.Commons
import qs.Ui
import "Library.js" as Lib

// The play queue: tap = play that song, swipe the row left = remove, drag the ≡ grip = reorder.
ListView {
  id: root
  property var nd: null
  property color foreground: Color.foreground
  property color dim: Qt.darker(foreground, 1.55)
  property string fontFamily: Style.font.family
  property real rowHeight: Style.space(56)
  property real fontSize: Style.font.body

  property int dragFrom: -1
  property int dragTo: -1

  clip: true
  reuseItems: true
  boundsBehavior: Flickable.StopAtBounds
  flickableDirection: Flickable.VerticalFlick
  interactive: dragFrom < 0
  model: nd ? nd.queue : []
  ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

  // Brings the playing song into view when it changes (not on every queue edit).
  readonly property int playing: nd ? nd.index : -1
  onPlayingChanged: if (playing >= 0 && dragFrom < 0) positionViewAtIndex(playing, ListView.Contain)

  // Children of a ListView land in its contentItem: these two are reparented to the view itself.
  Text {
    Component.onCompleted: parent = root
    anchors.centerIn: parent
    visible: root.count === 0
    textFormat: Text.PlainText
    text: "La cola está vacía"
    color: root.dim
    font.family: root.fontFamily
    font.pixelSize: Style.font.body
  }

  // Where the dragged row will land.
  Rectangle {
    Component.onCompleted: parent = root
    visible: root.dragFrom >= 0
    z: 10
    width: root.width
    height: Math.max(2, Style.space(3))
    color: Color.accent
    y: (root.dragTo > root.dragFrom ? root.dragTo + 1 : root.dragTo) * root.rowHeight - root.contentY - height / 2
  }

  delegate: Item {
    id: row
    required property var modelData
    required property int index
    readonly property bool isCurrent: !!root.nd && index === root.nd.index
    width: ListView.view.width
    height: root.rowHeight
    opacity: root.dragFrom === index ? 0.4 : 1

    // Revealed while swiping left.
    Text {
      anchors.right: parent.right
      anchors.rightMargin: Style.space(16)
      anchors.verticalCenter: parent.verticalCenter
      visible: surface.x < -Style.space(8)
      textFormat: Text.PlainText
      text: String.fromCodePoint(0xF01B4) + "  Quitar"    // nf-md-delete
      color: surface.x < -row.width * 0.35 ? Color.urgent || "#e06c75" : root.dim
      font.family: root.fontFamily
      font.pixelSize: Style.font.body
    }

    CursorSurface {
      id: surface
      width: parent.width
      height: parent.height
      foreground: root.foreground
      current: row.isCurrent
      Behavior on x { enabled: !swipe.pressed; NumberAnimation { duration: 150 } }

      MouseArea {
        id: swipe
        anchors.fill: parent
        property real sx: 0
        property real sy: 0
        property bool horizontal: false
        property bool moved: false
        onPressed: function(m) { sx = m.x; sy = m.y; horizontal = false; moved = false; preventStealing = false }
        onPositionChanged: function(m) {
          var dx = m.x - sx, dy = m.y - sy
          if (!moved && (Math.abs(dx) > 12 || Math.abs(dy) > 12)) {
            moved = true
            horizontal = Math.abs(dx) > Math.abs(dy)
            preventStealing = horizontal
          }
          if (horizontal) surface.x = Math.min(0, dx)
        }
        onReleased: {
          var gone = horizontal && surface.x < -row.width * 0.35
          surface.x = 0
          if (gone) root.nd.removeAt(row.index)
          else if (!moved) root.nd.jumpTo(row.index)
        }
        onCanceled: surface.x = 0
      }

      Row {
        anchors.fill: parent
        anchors.leftMargin: Style.space(4)
        anchors.rightMargin: Style.space(10)
        spacing: Style.space(10)

        // Grip: big touch target, owns the press so the list does not scroll while reordering.
        Item {
          width: Style.space(40)
          height: parent.height
          Text {
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: String.fromCodePoint(0xF01DB)   // nf-md-drag
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Style.font.icon
          }
          MouseArea {
            anchors.fill: parent
            preventStealing: true
            onPressed: { root.dragFrom = row.index; root.dragTo = row.index }
            onPositionChanged: function(m) {
              var p = mapToItem(root.contentItem, m.x, m.y)
              root.dragTo = Math.max(0, Math.min(root.count - 1, Math.floor(p.y / root.rowHeight)))
            }
            onReleased: {
              var f = root.dragFrom, t = root.dragTo
              root.dragFrom = -1
              root.dragTo = -1
              if (f >= 0 && t >= 0 && f !== t) root.nd.moveQueue(f, t)
            }
            onCanceled: { root.dragFrom = -1; root.dragTo = -1 }
          }
        }

        CoverArt {
          anchors.verticalCenter: parent.verticalCenter
          size: root.rowHeight - Style.space(16)
          decode: 96
          nd: root.nd
          coverId: row.modelData.coverArt || ""
          foreground: root.foreground
          fontFamily: root.fontFamily
        }

        Column {
          anchors.verticalCenter: parent.verticalCenter
          width: parent.width - Style.space(40) - (root.rowHeight - Style.space(16)) - durationText.width - Style.space(40)
          Text {
            width: parent.width
            textFormat: Text.PlainText
            text: row.modelData.title || ""
            color: root.foreground
            font.family: root.fontFamily
            font.pixelSize: root.fontSize
            font.bold: row.isCurrent
            elide: Text.ElideRight
          }
          Text {
            width: parent.width
            textFormat: Text.PlainText
            text: (row.modelData.artist || "") + (root.nd && root.nd.localSong[row.modelData.id] ? "  " + String.fromCodePoint(0xF01DA) : "")
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Style.font.caption
            elide: Text.ElideRight
          }
        }

        Text {
          id: durationText
          anchors.verticalCenter: parent.verticalCenter
          textFormat: Text.PlainText
          text: Lib.clock(row.modelData.duration)
          color: root.dim
          font.family: root.fontFamily
          font.pixelSize: Style.font.caption
        }
      }
    }
  }
}
