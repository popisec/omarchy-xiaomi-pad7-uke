import QtQuick
import Quickshell
import Quickshell.Io
import "../../../reusables"
import "../../../"

// uke-tablet (1ac, 31-oct): icono de «hay actualizaciones» en la barra. Pregunta a `uke-update available` al arrancar y
// cada 6 h; mide 0 (no se ve) si el sistema está al día. Al tocarlo abre `omarchy update` en un terminal flotante, que
// pasa por uke-update (lista, sudo una vez y actualiza todo). Tras el toque vuelve a mirar cada minuto hasta que se
// queda al día (30 min como mucho); uke-update también avisa al terminar (IPC uke.actualizar refresh).
// 4-nov: tras arrancar la tablet la primera consulta llega antes que la Wi-Fi («no pude comprobar… ¿sin red?») y el icono
// no volvía hasta 6 h después; si la consulta falla, se repite cada 5 min (12 veces como mucho).
Item {
    id: root

    property var module: null
    property var widget: module
    property string orientation: module ? module.orientation : "horizontal"
    readonly property bool isVertical: orientation === "vertical"
    readonly property var barWindow: module ? module.barWindow : null

    property bool available: false
    property string summary: ""

    implicitWidth: available ? (isVertical ? (parent ? parent.width : 0) : icon.implicitWidth + (barWindow ? barWindow.cs(14) : 14)) : 0
    implicitHeight: available ? (isVertical ? icon.implicitHeight + (barWindow ? barWindow.cs(10) : 10) : (parent ? parent.height : icon.implicitHeight)) : 0

    function refresh() {
        if (!checkProc.running) checkProc.running = true
    }

    Text {
        id: icon
        anchors.centerIn: parent
        visible: root.available
        text: String.fromCodePoint(0xF06B0)
        font.family: ThemeBackend.fontFamily
        font.pixelSize: barWindow ? barWindow.cs(16) : 16
        color: ThemeBackend.yellow !== undefined ? ThemeBackend.yellow : "#e0af68"
    }

    MouseArea {
        anchors.fill: parent
        enabled: root.available
        onClicked: {
            Quickshell.execDetached(["omarchy-launch-floating-terminal-with-presentation", "omarchy-update"])
            afterClick.n = 0
            afterClick.restart()
        }
    }

    Process {
        id: checkProc
        command: ["uke-update", "available"]
        stdout: StdioCollector { id: checkOut }
        onExited: function(exitCode) {
            root.available = exitCode === 0
            root.summary = checkOut.text.trim()
            if (exitCode !== 0 && root.summary.indexOf("no pude comprobar") === 0 && retry.n < 12) {
                retry.n += 1
                retry.restart()
            } else if (exitCode === 0 || root.summary.indexOf("no pude comprobar") !== 0) {
                retry.n = 0
            }
        }
    }

    Timer {
        id: retry
        property int n: 0
        interval: 300000
        onTriggered: root.refresh()
    }

    Timer {
        interval: 21600000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: root.refresh()
    }

    Timer {
        id: afterClick
        property int n: 0
        interval: 60000
        repeat: true
        onTriggered: {
            root.refresh()
            n += 1
            if (n >= 30 || !root.available) stop()
        }
    }

    IpcHandler {
        target: "uke.actualizar"
        function refresh(): void { root.refresh() }
    }
}
