import QtQuick

// Prueba G0 (6-dic-2026): ¿puede un widget de usuario dibujar con ShaderEffect a resolucion de pixel de arte?
// settings.variant: "a" = ShaderEffect pequeno (layer.textureSize) escalado sin suavizado; "b" = ShaderEffect a
// tamano completo que cuantiza con floor(uv * artSize) en el shader. Reloj de 12 fps solo si `shown`.
Item {
  id: root

  property var host: null
  property var settings: ({})
  property bool editing: false
  property int cellsWide: 4
  property int cellsHigh: 2
  property bool shown: true

  readonly property string variant: settings && settings.variant ? settings.variant : "a"
  readonly property int px: 5
  readonly property int artW: Math.max(8, Math.floor(width / px))
  readonly property int artH: Math.max(8, Math.floor(height / px))
  property real t: 0

  clip: true

  Timer {
    interval: 83
    repeat: true
    running: root.shown && !root.editing
    onTriggered: root.t += 0.083
  }

  // variante a: lienzo de arte y escalado entero sin suavizado
  Item {
    visible: root.variant === "a"
    width: root.artW
    height: root.artH
    transformOrigin: Item.TopLeft
    scale: root.width / root.artW
    ShaderEffect {
      anchors.fill: parent
      smooth: false
      layer.enabled: true
      layer.smooth: false
      layer.textureSize: Qt.size(root.artW, root.artH)
      property real time: root.t
      property vector2d artSize: Qt.vector2d(root.artW, root.artH)
      fragmentShader: Qt.resolvedUrl("pond.frag.qsb")
    }
  }

  // variante b: tamano completo, cuantizado en el shader
  ShaderEffect {
    visible: root.variant === "b"
    anchors.fill: parent
    property real time: root.t
    property vector2d artSize: Qt.vector2d(root.artW, root.artH)
    fragmentShader: Qt.resolvedUrl("pond.frag.qsb")
  }
}
