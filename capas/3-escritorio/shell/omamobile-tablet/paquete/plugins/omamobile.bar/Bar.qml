// SPDX-License-Identifier: MIT
import QtQuick
import Qt.labs.folderlistmodel
import Quickshell
import Quickshell.Bluetooth
import Quickshell.Io
import Quickshell.Networking
import Quickshell.Services.UPower
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons
import "StatusModel.js" as StatusModel

// Phone status bar, a full `bar` option that replaces omarchy.bar.
//
// The phone has no window list, tray or workspaces to show, so this bar only
// reports state: the clock and the unread notifications on the left,
// connectivity, do-not-disturb and battery on the right. The middle stays empty for the camera cutout. The
// whole strip is one touch target: a tap or a downward pull opens the quick
// settings sheet.
Item {
  id: root

  // Injected by the host (see shell.qml configureBar).
  property string omarchyPath: Quickshell.env("OMARCHY_PATH")
  property var shell: null
  property var manifest: null
  property var barWidgetRegistry: null
  property var pluginRegistry: null
  property var barConfig: ({})

  // setup-user runs before the compositor. Retry its once-only browser fit
  // here, where live monitor geometry also resolves computed/auto Lua scales.
  Process {
    command: ["omamobile-browser-setup"]
    running: true
  }

  // Scalar bar state the host mirrors to other plugins (notifications and the
  // OSD place themselves clear of the bar with these).
  readonly property bool barHidden: false
  readonly property string position: "top"
  readonly property bool vertical: false
  readonly property string fontFamily: Style.font.family
  // A phone status bar is a touch target, and the Pixel's camera cutout sits
  // in it, so it is never thinner than 44 logical px.
  readonly property int barSize: Math.max(44, Style.bar.sizeHorizontal)

  readonly property color foreground: Commons.Color.bar.text
  readonly property color background: Commons.Color.bar.background
  readonly property color urgent: Commons.Color.bar.active

  function setting(name, fallback) {
    var value = barConfig ? barConfig[name] : undefined
    return value === undefined || value === null || value === "" ? fallback : value
  }

  readonly property string clockFormat: String(setting("clockFormat", "HH:mm"))
  // shell.json bar.batteryStyle and bar.statusIcons (StatusModel.batteryStyle
  // and iconShown). The shell hands a new barConfig on
  // `omarchy-shell shell reloadConfig`.
  readonly property string batteryStyle: StatusModel.batteryStyle(barConfig)
  readonly property bool showBluetooth: StatusModel.iconShown(barConfig, "bluetooth")
  readonly property bool showWifi: StatusModel.iconShown(barConfig, "wifi")
  readonly property bool showCell: StatusModel.iconShown(barConfig, "cell")
  // bar.cardsOnTap (off by default): a tap on an item opens its card, as a
  // click does in Omarchy's bar, and only a pull opens quick settings. Off,
  // the whole strip toggles quick settings on a tap, as before.
  readonly property bool cardsOnTap: setting("cardsOnTap", false) === true
  readonly property bool showDnd: StatusModel.iconShown(barConfig, "dnd")
  readonly property bool showUnread: StatusModel.iconShown(barConfig, "unread")
  readonly property string quickSettingsId: String(setting("quickSettings", "omamobile.quicksettings"))

  // A camera hole in a corner of the panel (OnePlus 8T: top left) sits where
  // the clock or the battery would. bar.cutoutLeft and bar.cutoutRight keep
  // that many logical px clear at each end of the strip; a device package
  // sets its phone's in /usr/share/omamobile/shell/bar-cutout.json
  // ({"left": n, "right": n}) and shell.json wins over it. Never less than
  // the stock inset.
  property var deviceCutout: ({})
  FileView {
    path: (Quickshell.env("OMAMOBILE_SHELL_SHARE") || "/usr/share/omamobile/shell") + "/bar-cutout.json"
    printErrors: false
    onLoaded: root.deviceCutout = StatusModel.parseCutout(text())
  }
  function cutout(name, side) {
    var value = Number(setting(name, deviceCutout[side]))
    return Math.max(Style.spacing.huge, isFinite(value) ? value : 0)
  }
  readonly property real insetLeft: cutout("cutoutLeft", "left")
  readonly property real insetRight: cutout("cutoutRight", "right")

  // A full bar may read the notification service's do-not-disturb state
  // through the host's narrow proxy.
  readonly property var notifications: shell && typeof shell.firstPartyServiceFor === "function"
    ? shell.firstPartyServiceFor("omarchy.notifications") : null
  readonly property bool doNotDisturb: notifications ? notifications.doNotDisturb === true : false

  // ---------------------------------------------------------------- state

  SystemClock {
    id: clock
    precision: SystemClock.Minutes
  }

  readonly property var networkDevices: Networking.devices ? Networking.devices.values : []
  readonly property var wifiDevice: StatusModel.findDevice(networkDevices, DeviceType.Wifi)
  readonly property var wiredDevice: StatusModel.findDevice(networkDevices, DeviceType.Wired)
  readonly property var wifiNetwork: StatusModel.connectedNetwork(wifiDevice && wifiDevice.networks ? wifiDevice.networks.values : [])
  readonly property string networkKind: {
    if (wiredDevice && wiredDevice.connected) return "ethernet"
    if (wifiNetwork) return "wifi"
    return wifiDevice && !Networking.wifiEnabled ? "off" : "disconnected"
  }
  readonly property string networkIcon: StatusModel.networkIcon(networkKind,
    wifiNetwork ? Math.round((wifiNetwork.signalStrength || 0) * 100) : -1)

  // The mobile network, from ModemManager's API through
  // bin/omamobile-cell-watch (omamobile-mmd serves it on the Pixel 7 Pro).
  // No modem, no icon. With the icon hidden (bar.statusIcons.cell false)
  // the watcher is not run.
  property var cell: null
  readonly property string cellGlyph: StatusModel.cellGlyph(cell)
  readonly property string cellText: StatusModel.cellText(cell)

  Process {
    id: cellWatch
    command: ["omamobile-cell-watch"]
    // Driven from showCell below, not bound: the restart timer sets
    // running, which would break a binding.
    stdout: SplitParser {
      onRead: function(line) {
        var c = StatusModel.parseCell(line)
        if (c) root.cell = c
      }
    }
    onExited: { root.cell = null; if (root.showCell) cellRestart.restart() }
  }
  Timer { id: cellRestart; interval: 5000; onTriggered: if (root.showCell) cellWatch.running = true }
  onShowCellChanged: { if (!showCell) cellRestart.stop(); cellWatch.running = showCell }
  Component.onCompleted: cellWatch.running = showCell

  // A call in progress: a chip with its time beside the clock. omatel's
  // agent through bin/omamobile-call-watch --observe (the call card runs
  // the waking, name-holding copy).
  property string callLine: ""
  property double nowMs: Date.now()
  readonly property string callChip: StatusModel.callChip(callLine, nowMs) || ""

  Process {
    id: callWatch
    command: ["omamobile-call-watch", "--observe"]
    running: true
    stdout: SplitParser { onRead: function(line) { root.callLine = String(line) } }
    onExited: { root.callLine = ""; callRestart.restart() }
  }
  Timer { id: callRestart; interval: 5000; onTriggered: callWatch.running = true }
  Timer {
    interval: 1000
    repeat: true
    running: root.callChip !== ""
    onTriggered: root.nowMs = Date.now()
  }

  // Unread notifications: the files in Omarchy's notification history newer
  // than the newest one the quick-settings shade has shown. The history is
  // a directory of <timestamp>-<id>.json files (the notification service
  // has no count to read through the host's proxy), watched through
  // FolderListModel's file system watcher rather than polled. The shade
  // writes its mark to notifications-seen and tells this bar by IPC.
  readonly property string notificationsHistory: Quickshell.env("HOME") + "/.local/state/omarchy/notifications/history"
  // Omarchy 4.5 keeps the history in one file in the directory above,
  // history.json (StatusModel.unreadStored); while it exists, it is what
  // the count reads. The service replaces it with rename(2), which a watch
  // can miss, so it is also re-read now and then.
  readonly property string notificationsStore: Quickshell.env("HOME") + "/.local/state/omarchy/notifications/history.json"
  property bool storeLayout: false
  property double seenStamp: 0
  property int unread: 0

  FolderListModel {
    id: historyFiles
    folder: "file://" + root.notificationsHistory
    nameFilters: ["*.json"]
    showDirs: false
    showDotAndDotDot: false
    showHidden: false
    sortField: FolderListModel.Unsorted
    onCountChanged: Qt.callLater(root.countUnread)
    onStatusChanged: Qt.callLater(root.countUnread)
  }

  // A file replaced by another (history trimmed to ten) keeps the count.
  Connections {
    target: historyFiles
    function onRowsInserted() { Qt.callLater(root.countUnread) }
    function onRowsRemoved() { Qt.callLater(root.countUnread) }
    function onModelReset() { Qt.callLater(root.countUnread) }
    function onDataChanged() { Qt.callLater(root.countUnread) }
  }

  FileView {
    id: historyStore
    path: root.notificationsStore
    printErrors: false
    watchChanges: true
    onFileChanged: reload()
    onLoaded: { root.storeLayout = true; Qt.callLater(root.countUnread) }
    onLoadFailed: { root.storeLayout = false; Qt.callLater(root.countUnread) }
  }

  Timer { interval: 30000; repeat: true; running: root.storeLayout; onTriggered: historyStore.reload() }

  function countUnread() {
    if (storeLayout) {
      unread = StatusModel.unreadStored(historyStore.text(), seenStamp)
      return
    }
    var names = []
    for (var i = 0; i < historyFiles.count; i++) names.push(historyFiles.get(i, "fileName"))
    unread = StatusModel.unreadCount(names, seenStamp)
  }

  // The notification service makes the directory when it starts; if the
  // bar got there first, watch it again once it can exist.
  function rewatchHistory() {
    historyStore.reload()
    if (historyFiles.count > 0) return
    historyFiles.folder = ""
    historyFiles.folder = "file://" + root.notificationsHistory
  }

  Timer { interval: 15000; running: true; onTriggered: root.rewatchHistory() }

  function markSeen(value) {
    var stamp = StatusModel.parseStamp(value)
    if (stamp > seenStamp) seenStamp = stamp
    rewatchHistory()
    countUnread()
  }

  FileView {
    path: Quickshell.env("HOME") + "/.local/state/omamobile/notifications-seen"
    printErrors: false
    watchChanges: true
    onLoaded: root.markSeen(text())
    onFileChanged: reload()
  }

  readonly property var btAdapter: Bluetooth.defaultAdapter
  readonly property bool bluetoothConnected: {
    var devices = Bluetooth.devices ? Bluetooth.devices.values : []
    for (var i = 0; i < devices.length; i++)
      if (devices[i] && devices[i].connected) return true
    return false
  }

  readonly property var battery: UPower.displayDevice
  readonly property bool hasBattery: !!battery && battery.isPresent === true
  readonly property int batteryPercent: hasBattery ? Math.round(battery.percentage * 100) : -1
  readonly property bool charging: hasBattery && battery.state === UPowerDeviceState.Charging

  // ------------------------------------------------- Omarchy's power panel
  // A tap on the battery opens Omarchy's own power panel (plugins/panels/power,
  // the popup omarchy.bar opens on a click on its battery icon), loaded from
  // Omarchy's shell, with the few bar calls its popup makes answered here.
  readonly property color barForeground: foreground
  property var activePopout: null
  property var clickTargets: []
  function barSizeFor(screenName) { return barSize }
  function requestPopout(owner) {
    if (activePopout === owner) return
    if (activePopout && "close" in activePopout) activePopout.close()
    activePopout = owner
  }
  function releasePopout(owner) { if (activePopout === owner) activePopout = null }
  function notePopoutCard(card) {}
  function popoutCardFor(owner) { return null }
  function targetBelongsToWindow(target, window) {
    return !!target && !!window && !!target.QsWindow && target.QsWindow.window === window
  }
  function switchPanelFrom(owner, direction) { return false }
  // Omarchy's widget buttons ask the bar for a tooltip; a touch bar shows none.
  readonly property bool foregroundAnimationEnabled: false
  function showTooltip() {}
  function hideTooltip() {}
  function run(command) { Quickshell.execDetached(["sh", "-c", String(command)]) }

  // ---------------------------------------------------------------- host API

  // The host calls these on whatever bar is active. A phone bar hosts no
  // widget panels, so every per-widget route answers "not here".
  function summonBarWidget(id) { return false }
  function hideBarWidget(id) { return false }
  function isBarWidgetOpen(id) { return false }
  function panelWidgetIdAt(section, index) { return "" }
  function debugBarGeometry() { return [{ position: position, size: barSize }] }

  function openQuickSettings() {
    if (shell && typeof shell.summon === "function")
      shell.summon(quickSettingsId, JSON.stringify({ source: "bar" }))
  }

  function toggleQuickSettings() {
    if (shell && typeof shell.toggle === "function")
      shell.toggle(quickSettingsId, JSON.stringify({ source: "bar" }))
  }

  // IPC for scripts and tests: `omarchy-shell omamobile.bar pullDown`. No
  // gesture or key binds it yet (docs/TOUCH-PLAN.md 1.2 and 3.7).
  IpcHandler {
    target: "omamobile.bar"

    function pullDown(): string {
      root.openQuickSettings()
      return "ok"
    }

    function toggleQuickSettings(): string {
      root.toggleQuickSettings()
      return "ok"
    }

    // Quick settings' shade calls this with the newest notification it has
    // shown; returns how many are still unread.
    function notificationsSeen(stamp: string): string {
      root.markSeen(stamp)
      return String(root.unread)
    }

    function unread(): string {
      return String(root.unread)
    }
  }

  // ---------------------------------------------------------------- surface

  Variants {
    model: Quickshell.screens

    PanelWindow {
      id: barWindow

      required property var modelData
      screen: modelData

      anchors { top: true; left: true; right: true }
      implicitHeight: root.barSize
      exclusionMode: ExclusionMode.Auto
      color: root.background
      WlrLayershell.namespace: "omarchy-bar"
      // omamobile-tablet (de Omdroid): capa Bottom. Las ventanas normales respetan la
      // zona reservada, y una ventana a pantalla completa (vídeo) queda por encima
      // incluso cuando la barra se vuelve a mapear tras rotar.
      WlrLayershell.layer: WlrLayer.Bottom

      // Above the strip's touch area (below), so the call chip takes its
      // own taps; nothing else in here handles touches, so the rest still
      // reaches the pull-down.
      Item {
        z: 1
        anchors.fill: parent
        anchors.leftMargin: root.insetLeft
        anchors.rightMargin: root.insetRight

        Text {
          id: clockText
          anchors.left: parent.left
          anchors.verticalCenter: parent.verticalCenter
          textFormat: Text.PlainText
          text: Qt.formatDateTime(clock.date, root.clockFormat)
          color: root.foreground
          font.family: root.fontFamily
          font.pixelSize: Style.font.title
          font.bold: true
        }

        // The time card (TimePanel.qml), unseen but for its popup, opened by a
        // tap on the clock; a pull still opens quick settings.
        Loader {
          id: timeCard
          anchors.fill: clockText
          active: root.cardsOnTap
          sourceComponent: TimePanel { bar: root; opacity: 0 }
        }

        MouseArea {
          x: clockText.x - Style.space(8)
          // Nothing past the clock's right edge: the unread count and the
          // call chip sit there and take their own taps.
          width: clockText.width + Style.space(8)
          height: parent.height
          enabled: root.cardsOnTap
          property real pressY: 0
          property bool pulled: false
          onPressed: function(mouse) { pressY = mouse.y; pulled = false }
          onPositionChanged: function(mouse) {
            if (!pulled && mouse.y - pressY > Style.space(14)) { pulled = true; root.openQuickSettings() }
          }
          onClicked: if (!pulled && timeCard.item) timeCard.item.toggle()
          function triggerPress(button) { if (timeCard.item) timeCard.item.toggle() }
          Component.onCompleted: root.clickTargets = root.clickTargets.concat([this])
          Component.onDestruction: root.clickTargets = root.clickTargets.filter(function(t) { return t !== this }, this)
        }

        // The call in progress, beside the clock; a tap opens the Phone
        // app's in-call screen (the bar is never shown over the lock).
        Rectangle {
          id: callChipPill
          objectName: "callChip"
          visible: root.callChip !== ""
          z: 2
          anchors.left: clockText.right
          anchors.leftMargin: Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter
          height: Math.round(root.barSize * 0.66)
          width: chipRow.implicitWidth + Style.spacing.lg * 2
          radius: height / 2
          color: chipTap.pressed ? Qt.darker("#1e9e53", 1.2) : "#1e9e53"

          Row {
            id: chipRow
            anchors.centerIn: parent
            spacing: Style.spacing.xs
            Text { anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText; text: String.fromCodePoint(0xF03F2); color: "white"; font.family: root.fontFamily; font.pixelSize: Style.font.body }
            Text { anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText; text: root.callChip; color: "white"; font.family: root.fontFamily; font.pixelSize: Style.font.body; font.bold: true }
          }

          // The bar's full height (44 px), not the 29 px pill, so a tap
          // just above or below the chip opens the call, not quick settings.
          MouseArea {
            id: chipTap
            anchors.centerIn: parent
            width: parent.width
            height: Math.max(parent.height, root.barSize)
            onClicked: Quickshell.execDetached(["omaphone", "--in-call"])
          }
        }

        // Notifications not yet seen in the quick-settings shade: a count in
        // an accent pill, beside the clock (after the call chip). Not in the
        // right-hand row: that row grows leftwards with every glyph, and on a
        // phone with Bluetooth, a modem, Wi-Fi and the battery's percentage
        // its first item ended under the camera cutout. The strip's tap
        // opens the shade.
        Rectangle {
          id: unreadPill
          objectName: "unreadNotifications"
          visible: root.showUnread && root.unread > 0
          anchors.left: callChipPill.visible ? callChipPill.right : clockText.right
          anchors.leftMargin: Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter
          height: Math.max(18, Math.round(root.barSize * 0.45))
          width: Math.max(height, unreadText.implicitWidth + Style.spacing.md * 2)
          radius: height / 2
          color: Commons.Color.accent

          Text {
            id: unreadText
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: String(root.unread)
            color: root.background
            font.family: root.fontFamily
            font.pixelSize: Style.font.body
            font.bold: true
          }
        }

        // uke-omarchy (6-dic, sesión actualizador, plan PLAN-ACTUALIZADOR-20261206 §9.3): el
        // actualizador (pixel art, 64x32 + número) tras el reloj, la llamada y los avisos. Lo
        // instala el paquete uke-omarchy (>= 0.4.0). Solo se carga si el fichero existe (un
        // Loader con un fichero que falta deja un aviso en el log, como pasaba con omamobile.voice);
        // el widget coge sus propios toques y mide 0 de ancho cuando no tiene nada que enseñar.
        FileView {
          id: ukeActualizadorFile
          path: "/usr/share/uke-omarchy/actualizador/BarItem.qml"
          printErrors: false
          watchChanges: true
          onLoaded: ukeActualizador.source = "file://" + path
          onFileChanged: reload()
        }
        Loader {
          id: ukeActualizador
          objectName: "ukeActualizador"
          z: 2
          anchors.left: unreadPill.visible ? unreadPill.right : (callChipPill.visible ? callChipPill.right : clockText.right)
          anchors.leftMargin: Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter
          height: root.barSize
          asynchronous: true
          onLoaded: {
            if ("barSize" in item) item.barSize = Qt.binding(function() { return root.barSize })
            if ("textColor" in item) item.textColor = Qt.binding(function() { return root.foreground })
            if ("fontFamily" in item) item.fontFamily = Qt.binding(function() { return root.fontFamily })
          }
        }

        // uke (10-dic-2026, el dueño: «mientras grabo, una barra para pararla o pausarla a la derecha del
        // obrero»): mientras omamobile-screenrecord graba, punto rojo + tiempo + ⏸/▶ + ⏹. Sigue el
        // state.json que escribe el script (se reescribe entero; FileView lo vigila) y solo cuenta el
        // tiempo con un Timer mientras graba. Cada 10 s pregunta `status` por si el grabador murió solo.
        FileView {
          id: recordState
          path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/omamobile-screenrecord/state.json"
          printErrors: false
          watchChanges: true
          onFileChanged: reload()
        }
        QtObject {
          id: rec
          readonly property var st: {
            var t = recordState.text()
            try { return t ? JSON.parse(t) : {} } catch (e) { return {} }
          }
          readonly property bool on: st.recording === true
          readonly property bool paused: on && st.paused === true
          property double now: Date.now()
          readonly property int seconds: on ? Math.max(0, Math.floor(((paused ? st.pausedAt : now) - st.since - (st.pausedMs || 0)) / 1000)) : 0
          readonly property string clock: {
            var m = Math.floor(seconds / 60), sec = seconds % 60
            return m + ":" + (sec < 10 ? "0" : "") + sec
          }
          property int ticks: 0
        }
        Timer {
          interval: 1000
          repeat: true
          running: rec.on
          triggeredOnStart: true
          onTriggered: {
            rec.now = Date.now()
            rec.ticks = (rec.ticks + 1) % 10
            if (rec.ticks === 0) Quickshell.execDetached(["omamobile-screenrecord", "status"])
          }
        }
        Rectangle {
          id: recordChip
          objectName: "recordChip"
          visible: rec.on
          z: 2
          readonly property Item after: (ukeActualizador.item && ukeActualizador.item.width > 0) ? ukeActualizador
                                        : unreadPill.visible ? unreadPill : (callChipPill.visible ? callChipPill : clockText)
          anchors.left: after.right
          anchors.leftMargin: Style.spacing.lg
          anchors.verticalCenter: parent.verticalCenter
          height: Math.round(root.barSize * 0.72)
          width: recRow.implicitWidth + Style.spacing.md * 2
          radius: height / 2
          color: Qt.rgba(0.97, 0.46, 0.56, 0.18)
          border.width: 1
          border.color: "#f7768e"

          Row {
            id: recRow
            anchors.centerIn: parent
            spacing: Style.spacing.md
            Rectangle {
              anchors.verticalCenter: parent.verticalCenter
              width: Math.round(recordChip.height * 0.32); height: width; radius: width / 2
              color: "#f7768e"
              opacity: rec.paused ? 0.4 : 1
            }
            Text {
              anchors.verticalCenter: parent.verticalCenter
              textFormat: Text.PlainText
              text: rec.paused ? rec.clock + " · en pausa" : rec.clock
              color: root.foreground
              font.family: root.fontFamily
              font.pixelSize: Style.font.body
              font.bold: true
            }
            // ⏸/▶ y ⏹: cada uno con un toque de la altura de la barra.
            Item {
              width: Math.max(36, root.barSize * 0.9); height: recordChip.height
              Text { anchors.centerIn: parent; textFormat: Text.PlainText; text: rec.paused ? "󰐊" : "󰏤"; color: root.foreground; font.family: root.fontFamily; font.pixelSize: Style.font.title }
              MouseArea {
                anchors.centerIn: parent; width: parent.width; height: root.barSize
                onClicked: Quickshell.execDetached(["omamobile-screenrecord", "toggle-pause"])
              }
            }
            Item {
              width: Math.max(36, root.barSize * 0.9); height: recordChip.height
              Text { anchors.centerIn: parent; textFormat: Text.PlainText; text: "󰓛"; color: "#f7768e"; font.family: root.fontFamily; font.pixelSize: Style.font.title }
              MouseArea {
                anchors.centerIn: parent; width: parent.width; height: root.barSize
                onClicked: Quickshell.execDetached(["omamobile-screenrecord", "stop"])
              }
            }
          }
        }

        Row {
          id: status
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          spacing: Style.spacing.xl

          // uke (10-dic-2026, el dueño: «el teclado es complicado sacarlo»): un botón que abre y cierra el
          // teclado flotante (omarkyy.tablet). Tocar = teclado; arrastrar hacia abajo = ajustes rápidos, como el resto.
          Item {
            objectName: "keyboardButton"
            anchors.verticalCenter: parent.verticalCenter
            implicitWidth: keyboardGlyph.implicitWidth
            implicitHeight: barWindow.height
            StatusGlyph { id: keyboardGlyph; text: "󰌌" }
            MouseArea {
              anchors.fill: parent
              anchors.leftMargin: -Style.space(10)
              anchors.rightMargin: -Style.space(10)
              property real pressY: 0
              property bool pulled: false
              onPressed: function(mouse) { pressY = mouse.y; pulled = false }
              onPositionChanged: function(mouse) {
                if (!pulled && mouse.y - pressY > Style.space(14)) { pulled = true; root.openQuickSettings() }
              }
              onClicked: if (!pulled) Quickshell.execDetached(["omarchy-shell", "-q", "omarkyy.tablet", "keyboard"])
            }
          }

          StatusGlyph {
            visible: root.showDnd && root.doNotDisturb
            text: "󰂛"
          }

          Item {
            visible: root.showBluetooth && !!root.btAdapter && root.btAdapter.enabled
            anchors.verticalCenter: parent.verticalCenter
            implicitWidth: bluetoothGlyph.implicitWidth
            implicitHeight: barWindow.height

            StatusGlyph {
              id: bluetoothGlyph
              text: root.bluetoothConnected ? "󰂱" : "󰂯"
            }

            // Omarchy's bluetooth panel, unseen but for its popup.
            Loader {
              id: bluetoothPanel
              anchors.fill: parent
              active: root.cardsOnTap
              source: "file://" + root.omarchyPath + "/shell/plugins/panels/bluetooth/Panel.qml"
              onLoaded: { item.bar = root; item.opacity = 0 }
            }

            // With bar.cardsOnTap, a tap opens the card; a pull opens quick settings.
            MouseArea {
              anchors.fill: parent
              anchors.leftMargin: -Style.space(8)
              anchors.rightMargin: -Style.space(8)
              enabled: root.cardsOnTap
              property real pressY: 0
              property bool pulled: false
              onPressed: function(mouse) { pressY = mouse.y; pulled = false }
              onPositionChanged: function(mouse) {
                if (!pulled && mouse.y - pressY > Style.space(14)) { pulled = true; root.openQuickSettings() }
              }
              onClicked: if (!pulled && bluetoothPanel.item) bluetoothPanel.item.toggle()
              function triggerPress(button) { if (bluetoothPanel.item) bluetoothPanel.item.toggle() }
              Component.onCompleted: root.clickTargets = root.clickTargets.concat([this])
              Component.onDestruction: root.clickTargets = root.clickTargets.filter(function(t) { return t !== this }, this)
            }
          }

          Item {
            visible: root.showCell && root.cellGlyph !== ""
            anchors.verticalCenter: parent.verticalCenter
            implicitWidth: cellRow.implicitWidth
            implicitHeight: barWindow.height

            Row {
              id: cellRow
              spacing: Style.spacing.xs
              anchors.verticalCenter: parent.verticalCenter
              opacity: root.cell && root.cell.state === "searching" ? 0.55 : 1

              StatusGlyph { text: root.cellGlyph }
              Text {
                visible: text !== ""
                anchors.verticalCenter: parent.verticalCenter
                textFormat: Text.PlainText
                text: root.cellText
                color: root.foreground
                font.family: root.fontFamily
                font.pixelSize: Style.font.body
                font.bold: true
              }
            }

            // The mobile network card (CellularPanel.qml), unseen but for its popup.
            Loader {
              id: cellCard
              anchors.fill: parent
              active: root.cardsOnTap
              sourceComponent: CellularPanel { bar: root; glyph: root.cellGlyph; opacity: 0 }
            }

            // With bar.cardsOnTap, a tap opens the card; a pull opens quick settings.
            MouseArea {
              anchors.fill: parent
              anchors.leftMargin: -Style.space(8)
              anchors.rightMargin: -Style.space(8)
              enabled: root.cardsOnTap
              property real pressY: 0
              property bool pulled: false
              onPressed: function(mouse) { pressY = mouse.y; pulled = false }
              onPositionChanged: function(mouse) {
                if (!pulled && mouse.y - pressY > Style.space(14)) { pulled = true; root.openQuickSettings() }
              }
              onClicked: if (!pulled && cellCard.item) cellCard.item.toggle()
              function triggerPress(button) { if (cellCard.item) cellCard.item.toggle() }
              Component.onCompleted: root.clickTargets = root.clickTargets.concat([this])
              Component.onDestruction: root.clickTargets = root.clickTargets.filter(function(t) { return t !== this }, this)
            }
          }

          Item {
            visible: root.showWifi && root.networkIcon !== ""
            anchors.verticalCenter: parent.verticalCenter
            implicitWidth: networkGlyph.implicitWidth
            implicitHeight: barWindow.height

            StatusGlyph {
              id: networkGlyph
              text: root.networkIcon
              opacity: root.networkKind === "off" || root.networkKind === "disconnected" ? 0.55 : 1
            }

            // Omarchy's network panel, unseen but for its popup.
            Loader {
              id: networkPanel
              anchors.fill: parent
              active: root.cardsOnTap
              source: "file://" + root.omarchyPath + "/shell/plugins/panels/network/Panel.qml"
              onLoaded: { item.bar = root; item.opacity = 0 }
            }

            // With bar.cardsOnTap, a tap opens the card; a pull opens quick settings.
            MouseArea {
              anchors.fill: parent
              anchors.leftMargin: -Style.space(8)
              anchors.rightMargin: -Style.space(8)
              enabled: root.cardsOnTap
              property real pressY: 0
              property bool pulled: false
              onPressed: function(mouse) { pressY = mouse.y; pulled = false }
              onPositionChanged: function(mouse) {
                if (!pulled && mouse.y - pressY > Style.space(14)) { pulled = true; root.openQuickSettings() }
              }
              onClicked: if (!pulled && networkPanel.item) networkPanel.item.toggle()
              function triggerPress(button) { if (networkPanel.item) networkPanel.item.toggle() }
              Component.onCompleted: root.clickTargets = root.clickTargets.concat([this])
              Component.onDestruction: root.clickTargets = root.clickTargets.filter(function(t) { return t !== this }, this)
            }
          }

          Item {
            visible: root.hasBattery
            anchors.verticalCenter: parent.verticalCenter
            implicitWidth: batteryItem.implicitWidth
            implicitHeight: barWindow.height

            // The charging bolt shows in every style (BatteryIndicator).
            BatteryIndicator {
              id: batteryItem
              objectName: "battery"
              anchors.verticalCenter: parent.verticalCenter
              style: root.batteryStyle
              percent: root.batteryPercent
              charging: root.charging
              full: root.hasBattery && root.battery.state === UPowerDeviceState.FullyCharged
              foreground: root.foreground
              background: root.background
              urgent: root.urgent
              fontFamily: root.fontFamily
              iconPx: Style.font.iconLarge
              textPx: Style.font.body
              barSize: root.barSize
            }

            // Omarchy's power panel, unseen but for its popup.
            Loader {
              id: powerPanel
              anchors.fill: parent
              active: root.cardsOnTap
              source: "file://" + root.omarchyPath + "/shell/plugins/panels/power/Panel.qml"
              onLoaded: { item.bar = root; item.opacity = 0 }
            }

            // With bar.cardsOnTap, a tap opens the card; a pull opens quick settings.
            MouseArea {
              anchors.fill: parent
              anchors.leftMargin: -Style.space(8)
              anchors.rightMargin: -Style.space(8)
              enabled: root.cardsOnTap
              property real pressY: 0
              property bool pulled: false
              onPressed: function(mouse) { pressY = mouse.y; pulled = false }
              onPositionChanged: function(mouse) {
                if (!pulled && mouse.y - pressY > Style.space(14)) { pulled = true; root.openQuickSettings() }
              }
              onClicked: if (!pulled && powerPanel.item) powerPanel.item.toggle()
              function triggerPress(button) { if (powerPanel.item) powerPanel.item.toggle() }
              Component.onCompleted: root.clickTargets = root.clickTargets.concat([this])
              Component.onDestruction: root.clickTargets = root.clickTargets.filter(function(t) { return t !== this }, this)
            }
          }
        }
      }

      // The whole strip is the touch target. A downward pull past a small
      // threshold opens the sheet; a tap toggles it.
      MouseArea {
        id: touch
        anchors.fill: parent
        property real pressY: 0
        property bool pulled: false
        readonly property real pullThreshold: Style.space(14)

        onPressed: function(mouse) { pressY = mouse.y; pulled = false }
        onPositionChanged: function(mouse) {
          if (!pulled && mouse.y - pressY > pullThreshold) {
            pulled = true
            root.openQuickSettings()
          }
        }
        // With bar.cardsOnTap a tap on an empty part does nothing (the items
        // take their own taps); without it the whole strip toggles quick settings.
        onClicked: if (!pulled && !root.cardsOnTap) root.toggleQuickSettings()
      }
    }
  }

  component StatusGlyph: Text {
    anchors.verticalCenter: parent ? parent.verticalCenter : undefined
    textFormat: Text.PlainText
    color: root.foreground
    font.family: root.fontFamily
    font.pixelSize: Style.font.iconLarge
  }
}
