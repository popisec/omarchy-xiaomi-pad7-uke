import QtQuick
import QtQuick.Layouts
import qs.Commons

// Album cover (server or downloaded copy) with a music-note placeholder. Decodes at `decode` px only.
Rectangle {
  id: root
  property var nd: null
  property string coverId: ""
  property real size: 40
  property int decode: 128
  property color foreground: Color.foreground
  property string fontFamily: Style.font.family

  implicitWidth: size
  implicitHeight: size
  Layout.preferredWidth: size
  Layout.preferredHeight: size
  radius: Style.cornerRadius
  color: Style.selectedFillFor(foreground, Color.accent)
  clip: true

  Text {
    textFormat: Text.PlainText
    anchors.centerIn: parent
    visible: img.status !== Image.Ready
    text: String.fromCodePoint(0xF075A)
    color: Qt.darker(root.foreground, 1.55)
    font.family: root.fontFamily
    font.pixelSize: root.size * 0.42
  }

  Image {
    id: img
    anchors.fill: parent
    source: root.nd && root.coverId ? root.nd.coverUrl(root.coverId, root.decode) : ""
    sourceSize.width: root.decode
    sourceSize.height: root.decode
    fillMode: Image.PreserveAspectCrop
    asynchronous: true
    cache: true
  }
}
