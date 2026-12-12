import QtQuick
import QtQuick.Layouts
import qs.Commons

// Cover that follows the finger: swipe left = next, right = previous, down = swipedDown (closes the
// full player), tap = tapped. Nothing animates while idle; the snap-back is a single 150 ms move.
Item {
  id: root
  property var nd: null
  property string coverId: ""
  property real size: 52
  property int decode: 128
  property color foreground: Color.foreground
  property string fontFamily: Style.font.family
  property bool allowDown: false

  signal tapped()
  signal swipedDown()

  implicitWidth: size
  implicitHeight: size
  Layout.preferredWidth: size
  Layout.preferredHeight: size

  CoverArt {
    id: art
    width: root.size
    height: root.size
    size: root.size
    nd: root.nd
    coverId: root.coverId
    decode: root.decode
    foreground: root.foreground
    fontFamily: root.fontFamily
    opacity: 1 - Math.min(0.6, Math.abs(x) / (root.size * 1.5))
    Behavior on x { enabled: !area.pressed; NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
  }

  MouseArea {
    id: area
    anchors.fill: parent
    preventStealing: true
    property real sx: 0
    property real sy: 0
    property bool moved: false
    readonly property real threshold: Math.max(40, root.size * 0.25)

    onPressed: function(m) { sx = m.x; sy = m.y; moved = false }
    onPositionChanged: function(m) {
      var dx = m.x - sx, dy = m.y - sy
      if (Math.abs(dx) > 10 || Math.abs(dy) > 10) moved = true
      art.x = Math.abs(dx) > Math.abs(dy) ? dx : 0
      art.y = root.allowDown && dy > 0 && Math.abs(dy) > Math.abs(dx) ? dy * 0.5 : 0
    }
    onReleased: function(m) {
      var dx = m.x - sx, dy = m.y - sy
      art.x = 0
      art.y = 0
      if (!moved) { root.tapped(); return }
      if (Math.abs(dx) > Math.abs(dy) && Math.abs(dx) > threshold) {
        if (!root.nd) return
        if (dx < 0) root.nd.next(); else root.nd.previous()
      } else if (root.allowDown && dy > threshold * 1.5 && dy > Math.abs(dx)) root.swipedDown()
    }
    onCanceled: { art.x = 0; art.y = 0 }
  }
}
