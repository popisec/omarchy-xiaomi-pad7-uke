// SPDX-License-Identifier: MIT
// omamobile-tablet, fase 3: puente entre el contrato de omamobile.keyboard y el
// teclado flotante del usuario (plugin omarkyy.tablet). Sustituye al plugin de
// Omamobile, que manda squeekboard por D-Bus.
//   shell call omamobile.keyboard showKeyboard|hideKeyboard|toggleKeyboard|state ''
// El estado (abierto o no) lo da `omamobile-osk-watch`, que lee
// `omarchy-shell omarkyy.tablet status`. Con el teclado abierto, Atrás lo cierra
// antes que nada (tier "keyboard" de omamobile.back).
import QtQuick
import Quickshell
import Quickshell.Io

Item {
  id: root

  // Injected by the host.
  property var shell: null
  property var manifest: null

  // Nada que mostrar: sigue al teclado.
  function open(payloadJson) {
    Qt.callLater(function() {
      if (root.shell && typeof root.shell.hide === "function") root.shell.hide((root.manifest && root.manifest.id) || "omamobile.keyboard")
    })
  }
  function close() {}

  property bool oskOpen: false

  function tablet(method) {
    Quickshell.execDetached(["omarchy-shell", "-q", "omarkyy.tablet", method])
  }
  function showKeyboard() { tablet("show"); root.oskOpen = true; return "ok" }
  function hideKeyboard() { tablet("hide"); root.oskOpen = false; return "ok" }
  function toggleKeyboard() {
    if (root.oskOpen) { hideKeyboard(); return "hiding" }
    showKeyboard(); return "showing"
  }
  // El teclado de omarkyy.tablet solo alterna ES/US: el globo cambia de idioma.
  function languages() { tablet("layout"); return "ok" }
  function closeLanguages() { return "ok" }
  function state() { return JSON.stringify({ keyboard: root.oskOpen, watcher: oskWatch.running, bridge: "omarkyy.tablet" }) }

  Process {
    id: oskWatch
    command: ["omamobile-osk-watch"]
    running: true
    stdout: SplitParser {
      onRead: function(line) {
        var words = String(line).trim().split(" ")
        if (words[0] === "visible") root.oskOpen = words[1] === "true"
      }
    }
    onExited: { root.oskOpen = false; restart.restart() }
  }
  Timer { id: restart; interval: 3000; onTriggered: oskWatch.running = true }

  Loader {
    source: Qt.resolvedUrl("../omamobile.back/BackLinkClient.qml")
    onLoaded: {
      item.name = "keyboard"
      item.tier = "keyboard"
      item.handler = function() { root.hideKeyboard(); return true }
      item.active = Qt.binding(function() { return root.oskOpen })
    }
  }
}
