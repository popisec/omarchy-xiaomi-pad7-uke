// Las tarjetas emergentes: una capa arriba a la derecha de la pantalla con foco,
// que solo existe mientras hay tarjetas (sin tarjetas no hay ventana, ni
// buffer, ni nada que pinte la Adreno). Sin sombras ni desenfoque.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.Commons

Item {
  id: root
  required property var service

  readonly property var targetScreen: {
    var name = Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : ""
    var list = Quickshell.screens
    for (var i = 0; i < list.length; i++) if (list[i].name === name) return list[i]
    return list.length ? list[0] : null
  }

  // Se queda un poco tras vaciarse, para que la última tarjeta termine de irse.
  property bool shown: service.popupModel.count > 0
  Timer { id: linger; interval: 400 }
  onShownChanged: if (!shown) linger.restart()

  LazyLoader {
    active: root.shown || linger.running
    PanelWindow {
      id: win
      screen: root.targetScreen
      anchors { top: true; right: true }
      margins { top: Style.space(52); right: Style.space(12) }
      exclusionMode: ExclusionMode.Ignore
      WlrLayershell.layer: WlrLayer.Overlay
      WlrLayershell.namespace: "uke-avisos"
      // Solo pide teclado mientras se escribe una respuesta, y entonces lo toma ya
      // (con OnDemand el foco llegaba al siguiente toque, no al de «Responder»: probado el 6-dic).
      WlrLayershell.keyboardFocus: root.service.replyingKey !== "" ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
      color: "transparent"

      readonly property real cardWidth: Math.min(Style.space(460), (screen ? screen.width : 1200) - Style.space(24))
      implicitWidth: cardWidth + Style.space(24)   // aire para el gesto de deslizar
      implicitHeight: Math.max(1, column.implicitHeight + Style.space(8))

      Column {
        id: column
        x: Style.space(24)
        width: win.cardWidth
        spacing: Style.space(10)
        move: Transition { NumberAnimation { properties: "y"; duration: Style.duration(180); easing.type: Easing.OutCubic } }

        Repeater {
          model: root.service.popupModel
          delegate: Card {
            required property var model
            required property int index
            width: column.width
            service: root.service
            row: model
            compact: index > 0
          }
        }

        // «+N más»: los que ya no caben en la pila; al tocarla se abre el panel de avisos.
        Item {
          width: column.width
          height: more.height
          visible: root.service.overflow > 0
          Rectangle {
            id: more
            anchors.right: parent.right
            height: Style.space(44)
            width: moreText.implicitWidth + Style.space(32)
            radius: height / 2
            color: Qt.rgba(Color.notifications.background.r, Color.notifications.background.g, Color.notifications.background.b, moreTap.pressed ? 0.8 : 0.96)
            border.width: Math.max(1, Style.space(1))
            border.color: Qt.rgba(Color.notifications.text.r, Color.notifications.text.g, Color.notifications.text.b, 0.14)
            Text {
              id: moreText
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: "+" + root.service.overflow + " más"
              color: Color.notifications.text
              font.family: Style.font.family
              font.pixelSize: Style.font.body * 1.1
              font.weight: Font.DemiBold
            }
            TapHandler { id: moreTap; gesturePolicy: TapHandler.WithinBounds; onTapped: root.service.openPanel() }
          }
        }
      }
    }
  }
}
