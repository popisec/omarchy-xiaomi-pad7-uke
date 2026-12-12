import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import "../../"
import "../../reusables"

// uke-tablet (27-oct, orden del dueño): pestaña «Escritorios» del panel que abre el monitor de sistema de la barra.
// Sustituye a Dibujo y Ventiladores. Botones grandes para el dedo:
//   - Ir a: escritorio anterior / siguiente (los que tienen apps, como el deslizamiento de 3 dedos)
//   - Mover esta app: lleva la app activa al escritorio de al lado y la sigue (como 4 dedos)
//   - fila de escritorios: tocar uno = ir
// Hyprland 0.56: `hyprctl dispatch` esta roto (parsea Lua); todo va por `hyprctl eval "hl.dispatch(...)"`.
// Lo instala deploy/serpbar-tablet/serpbar-pulido-tactil.py (fuente: deploy/serpbar-tablet/qml/Escritorios.qml).
Item {
    id: root

    property string safeActiveEdge: typeof activeEdge !== "undefined" ? activeEdge : "left"

    function s(val) {
        return typeof scaleFunc === "function" ? scaleFunc(val) : val;
    }

    property real baseW: s(420)
    property real baseL: s(340)
    property real preferredWidth: (root.safeActiveEdge === "bottom" || root.safeActiveEdge === "top") ? baseL : baseW
    property real preferredExtraLength: (root.safeActiveEdge === "bottom" || root.safeActiveEdge === "top") ? baseW : baseL
    property var requestedLayoutTemplate: 1

    property real counterRotation: {
        if (root.safeActiveEdge === "right") return 180;
        if (root.safeActiveEdge === "bottom") return 90;
        if (root.safeActiveEdge === "top") return -90;
        return 0;
    }

    // --- estado de Hyprland ---
    property int activeWs: 0
    property string activeApp: ""
    property var spaces: []          // [{ id, apps: "firefox, ..." }] escritorios con ventanas + el actual

    function shortName(c) {
        let n = String(c || "");
        n = n.replace(/^org\.[^.]+\./, "").replace(/^chrome-[^_]*__/, "").replace(/-Default$/, "");
        return n.length > 14 ? n.slice(0, 13) + "…" : n;
    }

    Process {
        id: poller
        command: ["bash", "-c", "printf '{\"c\":%s,\"a\":%s,\"w\":%s}' \"$(hyprctl -j clients)\" \"$(hyprctl -j activeworkspace)\" \"$(hyprctl -j activewindow)\""]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    let d = JSON.parse(this.text);
                    root.activeWs = d.a && d.a.id ? d.a.id : 0;
                    root.activeApp = d.w && d.w.class ? root.shortName(d.w.class) : "";
                    let m = {};
                    for (let i = 0; i < d.c.length; i++) {
                        let w = d.c[i];
                        if (!w.workspace || w.workspace.id <= 0 || !w.mapped) continue;
                        let k = w.workspace.id;
                        if (!m[k]) m[k] = [];
                        m[k].push(root.shortName(w.class));
                    }
                    if (root.activeWs > 0 && !m[root.activeWs]) m[root.activeWs] = [];
                    root.spaces = Object.keys(m).map(k => ({ id: parseInt(k), apps: m[k].join(", ") })).sort((a, b) => a.id - b.id);
                } catch (e) {}
            }
        }
    }

    function refresh() {
        if (!poller.running) poller.running = true;
    }

    Timer {
        id: refreshSoon
        interval: 120
        onTriggered: root.refresh()
    }

    Timer {
        interval: 1500
        repeat: true
        running: root.visible
        triggeredOnStart: true
        onTriggered: root.refresh()
    }

    Connections {
        target: Hyprland
        function onRawEvent(ev) {
            if (root.visible && /^(workspace|movewindow|openwindow|closewindow|activewindow)/.test(ev.name)) refreshSoon.restart();
        }
    }

    Process { id: runner }

    function hl(expr) {
        runner.command = ["hyprctl", "eval", "hl.dispatch(" + expr + ")"];
        runner.running = false;
        runner.running = true;
        refreshSoon.restart();
    }

    function go(dir) { hl("hl.dsp.focus({ workspace = \"m" + (dir > 0 ? "+1" : "-1") + "\" })"); }
    function moveApp(dir) { hl("hl.dsp.window.move({ workspace = \"r" + (dir > 0 ? "+1" : "-1") + "\", follow = true })"); }
    function goTo(id) { hl("hl.dsp.focus({ workspace = \"" + id + "\" })"); }

    component BigButton: Rectangle {
        id: bb
        property string label: ""
        property string glyph: ""
        property bool glyphRight: false
        property bool accent: false
        property bool enabledBtn: true
        signal tapped()
        radius: s(12)
        opacity: enabledBtn ? 1.0 : 0.4
        color: bbArea.pressed ? (accent ? Qt.darker(ThemeBackend.blue, 1.3) : ThemeBackend.surface1)
                              : (accent ? Qt.alpha(ThemeBackend.blue, 0.22) : ThemeBackend.surface0)
        border.width: 1
        border.color: accent ? Qt.alpha(ThemeBackend.blue, 0.6) : ThemeBackend.surface1
        Behavior on color { ColorAnimation { duration: 90 } }
        scale: bbArea.pressed ? 0.96 : 1.0
        Behavior on scale { NumberAnimation { duration: 90; easing.type: Easing.OutCubic } }

        Row {
            anchors.centerIn: parent
            spacing: s(8)
            layoutDirection: bb.glyphRight ? Qt.RightToLeft : Qt.LeftToRight
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: bb.glyph
                font.family: ThemeBackend.iconFont
                font.pixelSize: s(26)
                color: bb.accent ? ThemeBackend.blue : ThemeBackend.text
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: bb.label
                font.family: ThemeBackend.fontFamily
                font.weight: Font.DemiBold
                font.pixelSize: s(15)
                color: ThemeBackend.text
            }
        }
        MouseArea {
            id: bbArea
            anchors.fill: parent
            enabled: bb.enabledBtn
            onClicked: bb.tapped()
        }
    }

    Item {
        id: orientedRoot
        anchors.centerIn: parent
        width: (root.counterRotation % 180 !== 0) ? parent.height : parent.width
        height: (root.counterRotation % 180 !== 0) ? parent.width : parent.height
        rotation: root.counterRotation

        Column {
            anchors.fill: parent
            anchors.margins: s(6)
            spacing: s(8)

            Text {
                width: parent.width
                elide: Text.ElideRight
                text: (root.activeWs > 0 ? "Escritorio " + root.activeWs : "Escritorios") + (root.activeApp ? "  ·  " + root.activeApp : "")
                font.family: ThemeBackend.fontFamily
                font.weight: Font.Bold
                font.pixelSize: s(14)
                color: ThemeBackend.text
            }

            Text {
                text: "Ir a"
                font.family: ThemeBackend.fontFamily
                font.pixelSize: s(11)
                color: ThemeBackend.subtext0
            }
            Row {
                width: parent.width
                spacing: s(8)
                BigButton {
                    width: (parent.width - parent.spacing) / 2; height: s(64)
                    glyph: String.fromCodePoint(0xF0141); label: "Anterior"
                    onTapped: root.go(-1)
                }
                BigButton {
                    width: (parent.width - parent.spacing) / 2; height: s(64)
                    glyph: String.fromCodePoint(0xF0142); label: "Siguiente"; glyphRight: true
                    onTapped: root.go(1)
                }
            }

            Text {
                text: root.activeApp ? "Mover " + root.activeApp : "Mover la app"
                font.family: ThemeBackend.fontFamily
                font.pixelSize: s(11)
                color: ThemeBackend.subtext0
            }
            Row {
                width: parent.width
                spacing: s(8)
                BigButton {
                    width: (parent.width - parent.spacing) / 2; height: s(64); accent: true
                    enabledBtn: root.activeApp !== "" && root.activeWs > 1
                    glyph: String.fromCodePoint(0xF004D); label: "A la izquierda"
                    onTapped: root.moveApp(-1)
                }
                BigButton {
                    width: (parent.width - parent.spacing) / 2; height: s(64); accent: true
                    enabledBtn: root.activeApp !== ""
                    glyph: String.fromCodePoint(0xF0054); label: "A la derecha"; glyphRight: true
                    onTapped: root.moveApp(1)
                }
            }

            Flow {
                width: parent.width
                spacing: s(6)
                Repeater {
                    model: root.spaces
                    delegate: Rectangle {
                        required property var modelData
                        readonly property bool cur: modelData.id === root.activeWs
                        width: Math.max(s(58), chipText.implicitWidth + s(20))
                        height: s(54)
                        radius: s(10)
                        color: chipArea.pressed ? ThemeBackend.surface1 : (cur ? Qt.alpha(ThemeBackend.blue, 0.3) : ThemeBackend.surface0)
                        border.width: cur ? 1 : 0
                        border.color: ThemeBackend.blue
                        Column {
                            id: chipText
                            anchors.centerIn: parent
                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: modelData.id
                                font.family: ThemeBackend.fontFamily
                                font.weight: Font.Bold
                                font.pixelSize: s(14)
                                color: ThemeBackend.text
                            }
                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: modelData.apps ? (modelData.apps.split(", ")[0] + (modelData.apps.split(", ").length > 1 ? " +" + (modelData.apps.split(", ").length - 1) : "")) : "vacío"
                                font.family: ThemeBackend.fontFamily
                                font.pixelSize: s(9)
                                color: ThemeBackend.subtext0
                            }
                        }
                        MouseArea {
                            id: chipArea
                            anchors.fill: parent
                            onClicked: root.goTo(modelData.id)
                        }
                    }
                }
            }
        }
    }
}
