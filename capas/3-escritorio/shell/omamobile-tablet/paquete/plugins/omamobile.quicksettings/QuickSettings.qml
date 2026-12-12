// SPDX-License-Identifier: MIT
import QtQuick
import Quickshell
import Quickshell.Bluetooth
import Quickshell.Io
import Quickshell.Networking
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "TilesModel.js" as TilesModel
import "NotificationsModel.js" as NotificationsModel
import "Readable.js" as Readable
import "MediaModel.js" as MediaModel
import "WifiModel.js" as WifiModel

// Pull-down quick settings for the phone. The sheet drops from the top edge
// over the status bar, collapsed as on Android: a clock header, the first
// four tiles and brightness. A pull down on the sheet (or a tap on its
// handle) expands it to every tile, a page of eight at a time with a
// sideways swipe between pages, and volume. Tap outside it, swipe it up, or
// press Escape to put it away. The Wi-Fi and Bluetooth tiles' chevrons (or a
// long-press) open the panels in WifiPanel.qml and BluetoothPanel.qml.
//
// Under the sheet, a second card is the notification shade: Omarchy's
// notification history, newest first, with Clear all (NotificationsModel.js);
// a row swipes sideways to take that one notification away (NotificationRow).
// At its top, while a player plays or is paused, the media card (MPRIS:
// MediaSource.qml picks the player, MediaCard.qml draws it).
// The gear in the header opens Omarchy's menu at its root (Settings).
//
// The pencil under the expanded grid enters edit mode: tap a tile to remove
// it, hold and drag one to move it, tap one under "Add tiles" to add it.
// The layout is per user, in ~/.config/omamobile/quicksettings.json
// (TilesModel.js has the format and the default).
//
// On its side (TOUCH-PLAN 2.4: 1040x480) the sheet keeps to the left 58%
// of the width with the shade beside it, the tile grids take as many
// columns as fit 180 px each, and a sheet taller than the screen scrolls.
//
// Backends are the same ones Omarchy's desktop panels drive: Quickshell's
// NetworkManager and BlueZ services, omarchy-bluetooth-power, PipeWire, the
// notification service's do-not-disturb, and brightnessctl for the panel
// backlight. Tiles with no backend on this device render dimmed and do
// nothing; see the STUB notes below.
Item {
  id: root

  // Injected by the host.
  property var shell: null
  property var manifest: null

  property bool opened: false
  // omamobile-tablet: Atrás (omamobile.back) cierra ajustes rápidos sin depender de que
  // Escape le llegue por el foco de teclado: en la tableta, con el método de entrada
  // de omarkyy.tablet activo, ese Escape no alcanzaba la capa (probado el 5-dic).
  Loader {
    source: Qt.resolvedUrl("../omamobile.back/BackLinkClient.qml")
    onLoaded: {
      item.name = "ajustes rápidos"
      item.handler = function() { root.dismiss(); return true }
      item.active = Qt.binding(function() { return root.opened })
    }
  }
  readonly property string pluginId: (manifest && manifest.id) || "omamobile.quicksettings"

  // ---------------------------------------------------------------- lifecycle

  // A payload of {"page": "wifi"} or {"page": "bluetooth"} opens that panel
  // instead of the sheet.
  function open(payloadJson) {
    var payload = {}
    try { payload = JSON.parse(payloadJson || "{}") || {} } catch (error) {}
    if (payload.page === "wifi" || payload.page === "bluetooth") {
      openPage(payload.page)
      // Let the host finish delivering this open before it hears a hide.
      Qt.callLater(root.dismiss)
      return
    }
    wifiPicker.close()
    bluetoothPanelItem.close()
    if (editing) finishEditing()
    expanded = payload.expanded === true
    if (payload.page === "edit") startEditing()
    // uke (10-dic): cada vez que se abre, solo el grupo más reciente desplegado.
    groupToggles = ({})
    opened = true
    scheduleOpenRefresh()
  }

  // Open-time reads wait for presentation to settle. Action confirmation
  // reads remain immediate; closing cancels only work not started yet.
  property int openRefreshIndex: -1
  readonly property bool openRefreshMoving: revealAnimation.running || root.dragging
    || sheetFlick.moving || pager.moving || editFlick.moving || shadeList.moving

  function scheduleOpenRefresh() {
    if (openRefreshIndex < 0) openRefreshIndex = 0
    resumeOpenRefresh()
  }

  function resumeOpenRefresh() {
    openRefreshTimer.stop()
    if (opened && !openRefreshMoving && openRefreshIndex >= 0)
      openRefreshTimer.start()
  }

  function cancelOpenRefresh() {
    openRefreshTimer.stop()
    openRefreshIndex = -1
  }

  function runOpenRefresh() {
    if (!opened || openRefreshMoving || openRefreshIndex < 0) return
    var index = openRefreshIndex++
    switch (index) {
      // Prioritize what is visible immediately on the first screen.
      case 0: refreshNotifications(); break
      case 1: refreshDnd(); break
      case 2: brightness.refresh(); break
      case 3: refreshProbe(); break
      case 4: torch.refresh(); break
      case 5: rotationLock.refresh(); break
      case 6: location.refresh(); break
      case 7: nfc.refresh(); break
      case 8: fingerprint.refresh(); break
      case 9: keyboard.refresh(); break
      case 10: if (!clockFormatRead.running) clockFormatRead.running = true; break
    }
    if (openRefreshIndex >= 11) openRefreshIndex = -1
    else resumeOpenRefresh()
  }

  onOpenRefreshMovingChanged: resumeOpenRefresh()
  onOpenedChanged: { if (!opened) cancelOpenRefresh(); prepareReveal() }
  Timer {
    id: openRefreshTimer
    interval: 48
    onTriggered: root.runOpenRefresh()
  }

  // Host-initiated close (`shell hide`).
  function close() {
    if (editing) finishEditing()
    confirmClear = false
    opened = false
  }

  // User-initiated close routes through the host so its open state stays in step.
  function dismiss() {
    if (shell && typeof shell.hide === "function") shell.hide(pluginId)
    else close()
  }

  // `shell call omamobile.quicksettings state` for scripts and tests.
  function state() {
    return JSON.stringify({
      opened: opened,
      expanded: expanded,
      editing: editing,
      tiles: layout,
      wifi: wifi.enabled,
      bluetooth: bluetooth.enabled,
      doNotDisturb: dnd.enabled,
      torch: torch.available ? torch.enabled : null,
      brightness: brightness.available ? brightness.percent : null,
      volume: audio.available ? Math.round(audio.volume * 100) : null,
      wifiPanel: wifiPicker.opened,
      bluetoothPanel: bluetoothPanelItem.opened,
      notifications: notifications.length,
      media: media.player ? { app: MediaModel.appName(media.player), title: String(media.player.trackTitle || ""),
                              playing: MediaModel.playing(media.player) } : null
    })
  }

  // `shell call omamobile.quicksettings notificationRows ''`: the shade's rows
  // as JSON (as last read; the sheet re-reads them when it opens).
  // `clearNotifications ''` is Clear all without its confirming second tap.
  function notificationRows() {
    return JSON.stringify(notifications)
  }

  function clearNotifications() {
    clearAllNotifications()
    return "ok"
  }

  // `dismissNotification <key>`: a swipe away without the finger, for one
  // row by its key (notificationRows lists them).
  function dismissNotification(key) {
    for (var i = 0; i < notifications.length; i++)
      if (notifications[i].key === String(key)) return forgetNotification(notifications[i]) ? "ok" : "none"
    return "none"
  }

  // `shell call omamobile.quicksettings openSettings ''`: the header's gear.
  function openSettings() {
    root.dismiss()
    Quickshell.execDetached(["omarchy-menu", "summon", "root"])
    return "ok"
  }

  // `shell call omamobile.quicksettings openBluetooth ''`: the same as the
  // Bluetooth tile's chevron. `bluetoothPanel ''` returns its state as JSON.
  function openBluetooth() {
    if (!bluetooth.available) return "unavailable"
    openBluetoothPanel()
    return bluetoothPanelItem.snapshot()
  }

  function bluetoothPanel() {
    return bluetoothPanelItem.snapshot()
  }

  // `shell call omamobile.quicksettings openWifi ''`: the same as the tile's
  // chevron. `wifiPanel ''` returns the picker's state as JSON.
  function openWifi() {
    if (!wifi.available) return "unavailable"
    openWifiPanel()
    return wifiPicker.snapshot()
  }

  function wifiPanel() {
    return wifiPicker.snapshot()
  }

  // `shell call omamobile.quicksettings toggleTile <name>`: the same
  // action as tapping a tile (any TilesModel id, shown or not). Returns the
  // new state() or "unknown".
  function toggleTile(name) {
    var target = backends[String(name || "")]
    if (!target) return "unknown"
    if (!target.available) return "unavailable"
    target.toggle()
    return state()
  }

  // `shell call omamobile.quicksettings tiles ''` lists every tile with its
  // state; `setTiles 'wifi torch dnd'` saves a layout (space-separated ids,
  // since qs ipc splits its arguments on commas; unknown ids are dropped),
  // `resetTiles ''` the default.
  function tiles() {
    var out = []
    for (var i = 0; i < TilesModel.CATALOG.length; i++) {
      var id = TilesModel.CATALOG[i].id
      var b = backends[id]
      out.push({ id: id, shown: TilesModel.indexOf(layout, id) >= 0, available: !!b && b.available,
                 enabled: !!b && b.enabled, status: b ? b.status : "" })
    }
    return JSON.stringify(out)
  }

  function setTiles(ids) {
    var list = TilesModel.parseList(ids)
    if (!list) return "invalid"
    saveLayout(list)
    return JSON.stringify(layout)
  }

  // `showPage <n>`: the expanded grid's page n (from 0), for scripts and
  // screenshots.
  function showPage(n) {
    expanded = true
    pager.currentIndex = Math.max(0, Math.min(tilePages.length - 1, parseInt(n, 10) || 0))
    return String(pager.currentIndex)
  }

  function resetTiles() {
    saveLayout(TilesModel.defaults())
    return JSON.stringify(layout)
  }

  // Every tile's backend by TilesModel id. Each has available, enabled,
  // status, icon and toggle(); details (a chevron and a page) or longPress
  // (related settings) come with openDetails().
  readonly property var backends: ({
    "wifi": wifi, "bluetooth": bluetooth, "mobile-data": mobileData, "airplane": airplane,
    "hotspot": hotspot, "dnd": dnd, "torch": torch, "rotation-lock": rotationLock,
    "location": location, "nfc": nfc, "battery-saver": batterySaver, "dark-theme": darkTheme,
    "night-light": nightLight, "stay-awake": stayAwake, "mic": mic, "screenshot": screenshot,
    "screen-record": screenRecord, "fingerprint": fingerprint, "keyboard": keyboard,
    "clipboard": clipboard, "dictation": dictation
  })

  // ---------------------------------------------------------------- layout

  property bool expanded: false
  property bool editing: false
  property var layout: TilesModel.defaults()
  // Collapsed: the first tiles, in whole rows (four upright at two
  // columns, six on the side at three).
  readonly property var quickTiles: TilesModel.quickRow(layout, Math.ceil(TilesModel.QUICK_COUNT / tileColumns) * tileColumns)
  readonly property var tilePages: TilesModel.pages(layout)
  readonly property var spareTiles: TilesModel.available(layout)

  // HOME, not XDG_CONFIG_HOME: the same place omamobile-set-pin keeps its
  // record, and Omarchy's shell finds shell.json the same way.
  readonly property string configDir: Quickshell.env("HOME") + "/.config/omamobile"
  property string pendingLayoutText: ""

  FileView {
    id: layoutFile
    path: root.configDir + "/quicksettings.json"
    watchChanges: true
    atomicWrites: true
    printErrors: false
    onLoaded: {
      root.layout = TilesModel.parseConfig(text())
      try { root.twoColumnsWanted = JSON.parse(text()).dosColumnas === true } catch (e) { root.twoColumnsWanted = false }
    }
    onLoadFailed: function(error) { root.layout = TilesModel.defaults() }
    onFileChanged: reload()
  }

  // The directory may not exist yet on a fresh account; write once it does.
  Process {
    id: configDirMake
    command: ["mkdir", "-p", root.configDir]
    onExited: {
      if (root.pendingLayoutText === "") return
      layoutFile.setText(root.pendingLayoutText)
      root.pendingLayoutText = ""
    }
  }

  function saveLayout(next) {
    var clean = TilesModel.sanitize(next)
    if (!TilesModel.sameLayout(clean, layout)) layout = clean
    pendingLayoutText = TilesModel.serialize(clean)
    if (!configDirMake.running) configDirMake.running = true
  }

  function startEditing() {
    editModel.clear()
    for (var i = 0; i < layout.length; i++) editModel.append({ tileId: layout[i] })
    expanded = true
    editing = true
  }

  function editModelLayout() {
    var out = []
    for (var i = 0; i < editModel.count; i++) out.push(editModel.get(i).tileId)
    return out
  }

  function finishEditing() {
    saveLayout(editModelLayout())
    editing = false
  }

  function removeTileAt(index) {
    if (index < 0 || index >= editModel.count) return
    editModel.remove(index, 1)
    saveLayout(editModelLayout())
  }

  function addTile(id) {
    if (TilesModel.indexOf(editModelLayout(), id) >= 0) return
    editModel.append({ tileId: id })
    saveLayout(editModelLayout())
  }

  // Reset throws away the user's arrangement and sits beside Done, so it
  // takes two taps: the first turns it into "Reset?" for a few seconds.
  property bool confirmReset: false
  onEditingChanged: confirmReset = false

  Timer {
    id: disarmReset
    interval: 4000
    onTriggered: root.confirmReset = false
  }

  function requestReset() {
    if (!confirmReset) {
      confirmReset = true
      disarmReset.restart()
      return
    }
    confirmReset = false
    resetLayout()
  }

  function resetLayout() {
    var list = TilesModel.defaults()
    editModel.clear()
    for (var i = 0; i < list.length; i++) editModel.append({ tileId: list[i] })
    saveLayout(list)
  }

  ListModel { id: editModel }

  // Probe once at load so the first open doesn't show every probed tile
  // dimmed while the pass runs.
  Component.onCompleted: refreshProbe()

  // ---------------------------------------------------------------- probed tiles

  // Tiles with no Quickshell service read their state through one shell
  // pass (tile-state.sh) and switch through tile-action.sh, both beside this
  // file. A tap shows its result at once; the next probe confirms it.
  property var probed: ({})
  property var optimistic: ({})

  function scriptPath(name) {
    return decodeURIComponent(String(Qt.resolvedUrl(name)).replace(/^file:\/\//, ""))
  }

  function refreshProbe() {
    if (!probeProc.running) probeProc.running = true
  }

  function probedOn(id, key) {
    if (optimistic[id] !== undefined) return optimistic[id]
    return probed[key] === "on"
  }

  function probedHas(key) {
    return probed[key] !== undefined && probed[key] !== "none" && probed[key] !== ""
  }

  function setOptimistic(id, on) {
    var next = {}
    for (var key in optimistic) next[key] = optimistic[key]
    if (on === undefined) delete next[id]
    else next[id] = on
    optimistic = next
  }

  // One action at a time, in order; the probe runs after the last.
  property var actionQueue: []

  function runTileAction(id, on) {
    setOptimistic(id, on)
    actionQueue = actionQueue.concat([[id, on ? "on" : "off"]])
    if (!actionProc.running) nextTileAction()
  }

  // uke: modo de rendimiento (Ahorro / Equilibrado / Rendimiento), por la misma cola.
  function setPowerMode(profile) {
    if (powerModes.current === profile) return
    setOptimistic("powerprofile", profile)
    setOptimistic("battery-saver", profile === "power-saver")
    actionQueue = actionQueue.concat([["powerprofile", profile]])
    if (!actionProc.running) nextTileAction()
  }

  function nextTileAction() {
    if (actionQueue.length === 0) { refreshProbe(); return }
    var job = actionQueue[0]
    actionQueue = actionQueue.slice(1)
    actionProc.command = ["sh", scriptPath("tile-action.sh"), job[0], job[1]]
    actionProc.running = true
  }

  Process {
    id: probeProc
    command: ["sh", root.scriptPath("tile-state.sh")]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.probed = TilesModel.parseProbe(text)
        if (root.actionQueue.length === 0 && !actionProc.running) root.optimistic = ({})
      }
    }
  }

  Process {
    id: actionProc
    onExited: root.nextTileAction()
  }

  // Detached actions (a recorder that outlives its launcher) check back later.
  Timer {
    id: probeLater
    interval: 1500
    onTriggered: { root.optimistic = ({}); root.refreshProbe() }
  }

  // Airplane mode: Wi-Fi, Bluetooth and WWAN rfkill switches together.
  // The modem's own radio (omamobile-sit radio) is not touched: turning it
  // back on needs a reboot today.
  QtObject {
    id: airplane
    readonly property bool available: root.probedHas("airplane")
    readonly property bool enabled: available && root.probedOn("airplane", "airplane")
    readonly property string icon: enabled ? "󰀝" : "󰀞"
    readonly property string status: !available ? "Sin radios" : enabled ? "Encendido" : "Apagado"
    function toggle() { if (available) root.runTileAction("airplane", !enabled) }
  }

  // A Wi-Fi hotspot through NetworkManager. Long-press opens the Wi-Fi panel.
  QtObject {
    id: hotspot
    readonly property bool available: wifi.backendAvailable && !!wifi.device && root.probedHas("hotspot")
    readonly property bool enabled: available && root.probedOn("hotspot", "hotspot")
    readonly property string icon: "󰀂"
    readonly property string status: !available ? "Sin radio Wi-Fi" : enabled ? "Encendido" : "Apagado"
    readonly property bool longPress: true
    function toggle() { if (available) root.runTileAction("hotspot", !enabled) }
    function openDetails() { root.openWifiPanel() }
  }

  // Battery saver: power-profiles-daemon's power-saver profile.
  QtObject {
    id: batterySaver
    readonly property bool available: root.probedHas("powerprofile")
    readonly property bool enabled: available && (root.optimistic["battery-saver"] !== undefined
      ? root.optimistic["battery-saver"] : root.probed.powerprofile === "power-saver")
    readonly property string icon: enabled ? "󰂃" : "󰁹"
    readonly property string status: !available ? "Sin perfiles de energía"
      : root.optimistic["battery-saver"] !== undefined ? (enabled ? "Encendido" : "Apagado")
      : TilesModel.powerStatus(root.probed.powerprofile)
    function toggle() { if (available) root.runTileAction("battery-saver", !enabled) }
  }

  // Dark theme: swaps between the last light and last dark Omarchy theme.
  // Long-press opens Omarchy's theme picker.
  QtObject {
    id: darkTheme
    readonly property bool available: root.probedHas("theme_mode")
    readonly property bool enabled: available && (root.optimistic["dark-theme"] !== undefined
      ? root.optimistic["dark-theme"] : root.probed.theme_mode !== "light")
    readonly property string icon: enabled ? "󰖔" : "󰖙"
    readonly property string status: !available ? "Sin tema" : TilesModel.themeName(root.probed.theme_name) || (enabled ? "Encendido" : "Apagado")
    readonly property bool longPress: true
    function toggle() { if (available) root.runTileAction("dark-theme", !enabled) }
    function openDetails() {
      root.dismiss()
      Quickshell.execDetached(["omarchy-theme-switcher"])
    }
  }

  // Night light through Omarchy's hyprsunset toggle.
  QtObject {
    id: nightLight
    readonly property bool available: root.probedHas("nightlight")
    readonly property bool enabled: available && root.probedOn("night-light", "nightlight")
    readonly property string icon: "󰌵"
    readonly property string status: !available ? "Sin hyprsunset" : enabled ? "Encendido" : "Apagado"
    function toggle() { if (available) root.runTileAction("night-light", !enabled) }
  }

  // Stay awake: Omarchy's idle indicator, which keeps the screen on and
  // the phone out of sleep (omamobile-sleepd refuses while it is on).
  QtObject {
    id: stayAwake
    readonly property bool available: root.probedHas("stayawake")
    readonly property bool enabled: available && root.probedOn("stay-awake", "stayawake")
    readonly property string icon: "󰅶"
    readonly property string status: enabled ? "La pantalla no se apaga" : "Apagado"
    function toggle() { if (available) root.runTileAction("stay-awake", !enabled) }
  }

  // The default microphone's mute, through PipeWire.
  QtObject {
    id: mic
    readonly property var source: Pipewire.defaultAudioSource
    readonly property bool available: !!source && !!source.audio
    readonly property bool enabled: available && !source.audio.muted
    readonly property string icon: enabled ? "󰍬" : "󰍭"
    readonly property string status: !available ? "Sin micrófono" : enabled ? "Encendido" : "Silenciado"
    function toggle() { if (available) source.audio.muted = !source.audio.muted }
  }

  PwObjectTracker { objects: mic.source ? [mic.source] : [] }

  // Screenshot: the sheet slides away first so it isn't in the picture.
  QtObject {
    id: screenshot
    readonly property bool available: true
    readonly property bool enabled: false
    readonly property string icon: "󰹑"
    readonly property string status: "Capturar"
    function toggle() {
      root.dismiss()
      screenshotLater.restart()
    }
  }

  Timer {
    id: screenshotLater
    interval: 450
    onTriggered: Quickshell.execDetached(["omarchy-capture-screenshot", "fullscreen"])
  }

  // Screen recording through omamobile-screenrecord (gpu-screen-recorder via
  // the portal, CPU encoding; not wf-recorder, which leaks capture sessions in
  // Hyprland 0.57.2). A tap while off opens
  // the Screen record page to choose the sound; a tap while recording stops.
  QtObject {
    id: screenRecord
    readonly property bool available: root.probedHas("record")
    readonly property bool enabled: available && root.probedOn("screen-record", "record")
    readonly property string icon: enabled ? "󰻃" : "󰕧"
    readonly property string status: !available ? "Sin grabador" : enabled ? "Grabando" : "Apagado"
    function toggle() {
      if (!available) return
      if (!enabled) { root.openPage("record"); root.dismiss(); return }
      root.setOptimistic("screen-record", false)
      Quickshell.execDetached(["sh", root.scriptPath("tile-action.sh"), "screen-record", "off"])
      probeLater.restart()
    }
    function start(audio) {
      recordPanelItem.close()
      root.setOptimistic("screen-record", true)
      root.dismiss()
      Quickshell.execDetached(["sh", root.scriptPath("tile-action.sh"), "screen-record", "on", audio])
      probeLater.restart()
    }
  }

  // Clipboard history: Omarchy's own clipboard overlay (omarchy.clipboard),
  // which the desktop opens with Super+Ctrl+V. The sheet goes away first so
  // a pick pastes into the app underneath. Summon, not the binding's
  // toggle: from here it is never already open.
  QtObject {
    id: clipboard
    readonly property bool available: true
    readonly property bool enabled: false
    readonly property string icon: "󰅌"
    readonly property string status: "Historial"
    function toggle() {
      root.dismiss()
      Quickshell.execDetached(["omarchy-shell", "shell", "summon", "omarchy.clipboard", "{}"])
    }
  }

  // Dictation through voxtype (an optional Omarchy install; Super+Ctrl+X on
  // the desktop). A tap starts recording and puts the sheet away, so what
  // voxtype types lands in the app underneath; a tap while listening stops
  // it and voxtype transcribes. Dimmed with the reason when voxtype isn't
  // installed or its user service isn't running.
  QtObject {
    id: dictation
    readonly property string probe: root.probed.dictation || "none"
    readonly property bool available: probe === "on" || probe === "off" || probe === "busy"
    readonly property bool busy: root.optimistic["dictation"] === undefined && probe === "busy"
    readonly property bool enabled: available && (root.optimistic["dictation"] !== undefined
      ? root.optimistic["dictation"] : probe !== "off")
    readonly property string icon: enabled ? "󰍬" : "󰍭"
    readonly property string status: root.optimistic["dictation"] !== undefined
      ? (enabled ? "Escuchando" : "Apagado") : TilesModel.dictationStatus(probe)
    // The chevron (and a long press, as on Wi-Fi and Bluetooth): the voice
    // settings (omamobile.voice), through the CLI, since a plugin only
    // summons its own panels. A tap on the body opens or finishes the bar.
    readonly property bool details: true
    function openDetails() {
      root.dismiss()
      // uke (6-dic, K5): sin omamobile.voice, los ajustes de voz son la ventana de Hex.
      Quickshell.execDetached(["omamobile-voice", "settings"])
    }
    function toggle() {
      if (!available || busy) return
      var start = !enabled
      root.runTileAction("dictation", start)
      if (start) root.dismiss()
    }
  }

  // ---------------------------------------------------------------- clock

  // The header follows the bar clock's 12/24-hour choice (Omarchy's clock
  // 12-hour formats all carry "AP"), read from shell.json on open.
  property bool twelveHour: false

  Process {
    id: clockFormatRead
    command: ["sh", "-c", "grep -o '\"clockFormat\": *\"[^\"]*\"' \"${XDG_CONFIG_HOME:-$HOME/.config}/omarchy/shell.json\" | head -1"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var format = String(text || "").replace(/^"clockFormat": *"/, "").replace(/"\s*$/, "")
        root.twelveHour = /AP/i.test(format)
      }
    }
  }


  SystemClock {
    id: clock
    precision: SystemClock.Minutes
  }

  readonly property var battery: UPower.displayDevice
  readonly property bool hasBattery: !!battery && battery.isPresent === true

  // ---------------------------------------------------------------- Wi-Fi

  QtObject {
    id: wifi

    readonly property bool backendAvailable: Networking.backend === NetworkBackendType.NetworkManager
    readonly property var devices: Networking.devices ? Networking.devices.values : []
    readonly property var device: WifiModel.findDevice(devices, DeviceType.Wifi)
    readonly property var network: {
      var networks = device && device.networks ? device.networks.values : []
      for (var i = 0; i < networks.length; i++)
        if (networks[i] && networks[i].connected) return networks[i]
      return null
    }
    readonly property bool available: backendAvailable && !!device && Networking.wifiHardwareEnabled !== false
    readonly property bool enabled: available && Networking.wifiEnabled
    readonly property string icon: enabled ? "󰤨" : "󰤭"
    readonly property bool details: true
    function openDetails() { root.openWifiPanel() }
    readonly property string status: {
      if (!backendAvailable) return "NetworkManager no está en marcha"
      if (!device) return "Sin radio Wi-Fi"
      if (!Networking.wifiEnabled) return "Apagado"
      return network ? network.name : "Sin conexión"
    }

    function toggle() {
      if (available) Networking.wifiEnabled = !Networking.wifiEnabled
    }
  }

  // The picker behind the tile's chevron or a long-press. It is its own
  // window, so the sheet goes away and the picker stays up on its own; its
  // back glyph brings the sheet back.
  function openWifiPanel() {
    openPage("wifi")
    root.dismiss()
  }

  function openBluetoothPanel() {
    openPage("bluetooth")
    root.dismiss()
  }

  // One page at a time.
  function openPage(page) {
    if (page !== "wifi") wifiPicker.close()
    if (page !== "bluetooth") bluetoothPanelItem.close()
    if (page !== "record") recordPanelItem.close()
    if (page === "wifi") wifiPicker.open()
    else if (page === "bluetooth") bluetoothPanelItem.open()
    else if (page === "record") recordPanelItem.open()
  }

  RecordPanel {
    id: recordPanelItem
    onBackRequested: root.backToSheet(recordPanelItem)
    onStartRequested: function(audio) { screenRecord.start(audio) }
  }

  // A page's back glyph: close it and bring the sheet back.
  function backToSheet(page) {
    page.close()
    var summoned = root.shell && typeof root.shell.summon === "function" && root.shell.summon(root.pluginId, "{}")
    if (!summoned) root.open("{}")
  }

  WifiPanel {
    id: wifiPicker
    device: wifi.device
    onBackRequested: root.backToSheet(wifiPicker)
  }

  // ---------------------------------------------------------------- Bluetooth

  QtObject {
    id: bluetooth

    readonly property var adapter: Bluetooth.defaultAdapter
    readonly property bool available: !!adapter
    readonly property bool enabled: available && adapter.enabled
    property bool pending: false
    readonly property bool busy: pending
    readonly property string icon: enabled ? (connected ? "󰂱" : "󰂯") : "󰂲"
    readonly property bool details: true
    function openDetails() { root.openBluetoothPanel() }
    readonly property var connected: {
      var devices = Bluetooth.devices ? Bluetooth.devices.values : []
      for (var i = 0; i < devices.length; i++)
        if (devices[i] && devices[i].connected) return devices[i]
      return null
    }
    readonly property string status: {
      if (!available) return "Sin adaptador"
      if (pending) return enabled ? "Apagando…" : "Encendiendo…"
      if (!enabled) return "Apagado"
      return connected ? (connected.name || "Conectado") : "Encendido"
    }

    onEnabledChanged: pending = false

    // Same path as Omarchy's Bluetooth panel: the rfkill block persists across
    // reboots, BlueZ's Powered does not. Ask for a direction, not a toggle, so
    // a second tap while BlueZ catches up cannot undo the first.
    function toggle() {
      if (!available || pending) return
      pending = true
      bluetoothPendingTimeout.restart()
      Quickshell.execDetached(["omarchy-bluetooth-power", enabled ? "off" : "on"])
    }
  }

  // The panel behind the Bluetooth tile's chevron or a long-press; its own
  // window, like the Wi-Fi picker.
  BluetoothPanel {
    id: bluetoothPanelItem
    adapter: bluetooth.adapter
    sheetWidth: root.wide ? sheet.width : 0
    sheetX: root.wide ? sheet.x : -1
    powerPending: bluetooth.pending
    onBackRequested: root.backToSheet(bluetoothPanelItem)
    onPowerToggleRequested: bluetooth.toggle()
  }

  Timer {
    id: bluetoothPendingTimeout
    interval: 6000
    onTriggered: bluetooth.pending = false
  }

  // ---------------------------------------------------------------- do not disturb

  // A panel plugin gets no handle on omarchy.notifications (the host only
  // proxies it to full bars), so read and set DND through the notification
  // service's own IPC target on this shell instance. Quickshell.shellDir and
  // the inherited WAYLAND_DISPLAY pin the call to this shell, never the desktop's.
  QtObject {
    id: dnd

    property bool enabled: false
    readonly property bool available: true
    readonly property string icon: enabled ? "󰂛" : "󰂚"
    readonly property string status: enabled ? "Encendido" : "Apagado"

    function toggle() {
      enabled = !enabled
      dndProc.command = ["qs", "ipc", "-p", Quickshell.shellDir, "call", "notifications", "setDnd", enabled ? "on" : "off"]
      dndProc.running = true
    }
  }

  function refreshDnd() {
    if (dndProc.running) return
    // Omarchy 4.5 calls the read isDnd; 4.0 called it dndState, and each
    // answers "Function not found" to the other's name. Ask 4.5's first.
    dndProc.command = ["sh", "-c", "for m in isDnd dndState; do v=$(qs ipc -p \"$1\" call notifications $m 2>/dev/null); case $v in on|off) echo $v; exit 0;; esac; done", "sh", Quickshell.shellDir]
    dndProc.running = true
  }

  Process {
    id: dndProc
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var value = String(text || "").trim()
        if (value === "on" || value === "off") dnd.enabled = value === "on"
      }
    }
  }

  // ---------------------------------------------------------------- notifications

  // Omarchy's notification service keeps its history as files, one per
  // notification (NotificationsModel.js has the format); its IPC can replay
  // them as toasts but returns none of them, so the shade reads the files:
  // the toasts on screen in the directory itself, the rest in history/.
  // Clear all goes through the service's own IPC, on this shell instance like
  // the DND tile: dismissAll moves the toasts on screen into history, then
  // clear empties history (both run in order on the service's file queue).
  // Omarchy 4.5 keeps them in live.json and history.json in the same
  // directory instead, and has no clear: where history.json exists, the
  // shade reads those two files, and Clear all forgets every notification
  // it read once dismissAll has closed the toasts (they keep their keys).
  readonly property string notificationsDir: Quickshell.env("HOME") + "/.local/state/omarchy/notifications"
  // Where the bar's unread count starts from: the newest notification the
  // shade has shown (omamobile.bar reads it at start and hears it by IPC).
  readonly property string stateDir: Quickshell.env("HOME") + "/.local/state/omamobile"
  property var notifications: []
  // uke (10-dic, diseño final de avisos): los avisos agrupados por app, el grupo más reciente
  // primero; cada grupo se pliega y despliega con un toque en su cabecera (groupToggles: app → abierto).
  readonly property var notificationGroups: NotificationsModel.groups(notifications)
  property var groupToggles: ({})
  function toggleGroup(app, open) {
    var next = Object.assign({}, groupToggles)
    next[app] = open
    groupToggles = next
  }
  // Deslizar la cabecera de un grupo plegado olvida todo el grupo.
  function forgetGroup(rows) {
    var list = rows || []
    var marks = Object.assign({}, hiddenNotifications)
    var names = []
    for (var i = 0; i < list.length; i++) {
      if (!list[i] || !list[i].key || !list[i].file) continue
      marks[list[i].key] = Date.now()
      names.push(list[i].file)
    }
    if (names.length === 0) return false
    hiddenNotifications = marks
    forgetQueue = forgetQueue.concat(names)
    Qt.callLater(function() {
      var gone = {}
      for (var j = 0; j < list.length; j++) if (list[j]) gone[list[j].key] = true
      root.notifications = root.notifications.filter(function(e) { return !gone[e.key] })
      root.runForget()
    })
    return true
  }
  // The forget name of every notification the last read found.
  property var notificationFiles: []
  property double nowMs: Date.now()
  property double seenStamp: 0
  property double seenWritten: 0

  function refreshNotifications() {
    nowMs = Date.now()
    if (!notificationsRead.running) notificationsRead.running = true
  }

  // Swiping a row away forgets that one notification through the service's
  // forget call (omamobile-omarchy patch 0019): a toast still on screen
  // closes without moving into history, and the history entry is deleted,
  // on the service's file queue. Deleting the file from here could race an
  // archive the service still has queued and come back. The row leaves the
  // list at once; its key stays in hiddenNotifications until a read no
  // longer finds the file (NotificationsModel.shown). The bar's unread count
  // follows on its own: it counts the history files newer than the mark,
  // and a forget only takes one away.
  property var hiddenNotifications: ({})
  property var forgetQueue: []

  function forgetNotification(entry) {
    if (!entry || !entry.key || !entry.file) return false
    var marks = Object.assign({}, hiddenNotifications)
    marks[entry.key] = Date.now()
    hiddenNotifications = marks
    forgetQueue = forgetQueue.concat([entry.file])
    // Later, not now: the row asking is a delegate of this list.
    Qt.callLater(function() {
      root.notifications = NotificationsModel.without(root.notifications, entry.key)
      root.runForget()
    })
    return true
  }

  function runForget() {
    if (forgetProc.running || forgetQueue.length === 0) return
    forgetProc.command = ["sh", "-c",
      "dir=$1; shift; for name; do qs ipc -p \"$dir\" call notifications forget \"$name\"; done; exit 0",
      "sh", Quickshell.shellDir].concat(forgetQueue)
    forgetQueue = []
    forgetProc.running = true
  }

  Process {
    id: forgetProc
    onExited: {
      root.runForget()
      notificationsLater.restart()
    }
  }

  Process {
    id: notificationsRead
    // uke (10-dic): primero el IPC de uke.avisos (`notifications list`, ya agrupado y sin leer
    // ficheros); si el servicio no lo tiene (el de Omarchy), los ficheros como antes.
    command: ["sh", "-c",
              "out=$(qs ipc -p \"$2\" call notifications list 2>/dev/null); case $out in '{'*) printf 'LIST\\n%s\\n' \"$out\"; exit 0;; esac; "
              + "if [ -e \"$1/history.json\" ]; then for f in \"$1/live.json\" \"$1/history.json\"; do [ -f \"$f\" ] && awk 1 \"$f\"; done; "
              + "else for f in \"$1\"/*.json \"$1\"/history/*.json; do [ -f \"$f\" ] && awk 1 \"$f\"; done; fi; exit 0",
              "sh", root.notificationsDir, Quickshell.shellDir]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var view = text.indexOf("LIST\n") === 0
          ? NotificationsModel.fromList(text.slice(5), root.hiddenNotifications, Date.now())
          : null
        if (!view) view = NotificationsModel.shown(text, root.hiddenNotifications, Date.now())
        root.hiddenNotifications = view.hidden
        root.notificationFiles = view.files
        // Only a change replaces the rows: a new list rebuilds every row, and
        // one being swiped would be dropped from under the finger.
        if (JSON.stringify(view.entries) !== JSON.stringify(root.notifications))
          root.notifications = view.entries
        var newest = NotificationsModel.newest(root.notifications)
        if (root.opened && newest > root.seenStamp) {
          root.seenStamp = newest
          root.writeSeen()
        }
      }
    }
  }

  // Keep the shade current while it is on screen (and its "5 min" true).
  Timer {
    interval: 3000
    repeat: true
    running: root.opened
    onTriggered: root.refreshNotifications()
  }

  function writeSeen() {
    if (seenWrite.running || seenWritten === seenStamp) return
    seenWritten = seenStamp
    seenWrite.command = ["sh", "-c",
      "mkdir -p \"$1\" && printf '%s\\n' \"$2\" >\"$1/notifications-seen.new\" && mv -f \"$1/notifications-seen.new\" \"$1/notifications-seen\"; "
      + "qs ipc -p \"$3\" call omamobile.bar notificationsSeen \"$2\" >/dev/null 2>&1; exit 0",
      "sh", root.stateDir, String(seenStamp), Quickshell.shellDir]
    seenWrite.running = true
  }

  Process {
    id: seenWrite
    onExited: root.writeSeen()
  }

  // Clear all takes two taps, like the other destructive actions here: the
  // first turns it into "Clear all?" for a few seconds.
  property bool confirmClear: false

  Timer {
    id: disarmClear
    interval: 4000
    onTriggered: root.confirmClear = false
  }

  function requestClearNotifications() {
    if (!confirmClear) {
      confirmClear = true
      disarmClear.restart()
      return
    }
    confirmClear = false
    clearAllNotifications()
  }

  function clearAllNotifications() {
    notifications = []
    if (clearProc.running) return
    clearProc.command = ["sh", "-c",
      "if [ -e \"$2/history.json\" ]; then shell=$1; shift 2; qs ipc -p \"$shell\" call notifications dismissAll; "
      + "for name; do qs ipc -p \"$shell\" call notifications forget \"$name\"; done; "
      + "else qs ipc -p \"$1\" call notifications dismissAll; qs ipc -p \"$1\" call notifications clear; fi; exit 0",
      "sh", Quickshell.shellDir, root.notificationsDir].concat(notificationFiles)
    clearProc.running = true
  }

  Process {
    id: clearProc
    // The service's file queue runs after the IPC answers; read once it has.
    onExited: notificationsLater.restart()
  }

  Timer {
    id: notificationsLater
    interval: 600
    onTriggered: root.refreshNotifications()
  }

  // A row's tap: the toast's own action, or Omarchy's focus helper for the
  // app that sent it, with the sheet out of the way.
  function openNotification(entry) {
    var argv = NotificationsModel.tapArgv(entry)
    if (!argv) return
    root.dismiss()
    Quickshell.execDetached(argv)
  }

  // ---------------------------------------------------------------- media

  // The player the shade's media card shows; its position kept fresh while
  // the sheet is open. `media.players` is every MPRIS player on the bus.
  readonly property alias media: mediaSource
  MediaSource {
    id: mediaSource
    ticking: root.opened && !root.editing
  }

  // A tap on the media card: the sheet goes, and the player's app comes up
  // on its screen through Omarchy's focus helper (by its desktop entry, then
  // its identity), as a tap on a notification row does. Only when no window
  // matches is the player asked to raise itself (MPRIS Raise), which many
  // can't do on Wayland. Nothing is started.
  function openMediaApp(player) {
    if (!player) return
    root.dismiss()
    var names = MediaModel.focusNames(player)
    if (names.length === 0) {
      if (player.canRaise) player.raise()
      return
    }
    if (mediaFocusProc.running) return
    mediaFocusProc.player = player
    mediaFocusProc.command = ["sh", "-c", "for name; do omarchy-hyprland-focus-app \"$name\" && exit 0; done; exit 1", "sh"].concat(names)
    mediaFocusProc.running = true
  }

  Process {
    id: mediaFocusProc
    property var player: null
    onExited: function(exitCode, exitStatus) {
      if (exitCode !== 0 && player && player.canRaise) player.raise()
      player = null
    }
  }

  // ---------------------------------------------------------------- stubs

  // Mobile data over omamobile-modem-sit: the tile is the cellular bearer
  // (omamobile-sit data on|off, which starts or stops
  // omamobile-sit-data.service through polkit). "No modem" until
  // omamobile-sitd publishes its state, unless the modem's start script
  // refused this boot and left its reason (tile-state.sh's data_status
  // with data=none): then the tile says why.
  QtObject {
    id: mobileData
    readonly property bool available: root.probedHas("data")
    readonly property bool enabled: available && root.probedOn("mobile-data", "data")
    // Bars from the signal sitd reports; crossed out with no modem, data
    // off, or no network (TilesModel.dataIcon).
    readonly property string icon: TilesModel.dataIcon(available, enabled, root.probed.data_signal)
    readonly property string status: !available ? (root.probed.data_status || "Sin módem")
      : !enabled ? "Apagado" : (root.probed.data_status || "Encendido")
    function toggle() { if (available) root.runTileAction("mobile-data", !enabled) }
    // The chevron (and a long press): the Mobile network page
    // (omamobile.mobilenetwork), through the CLI, since a plugin only
    // summons its own panels. Shown with a modem, and with one the owner
    // switched off on that page, which is where it is switched back on.
    readonly property bool details: available || detailsUnavailable
    readonly property bool detailsUnavailable: !available && root.probed.data_switch === "off"
    function openDetails() {
      root.dismiss()
      Quickshell.execDetached(["omarchy-shell", "shell", "summon", "omamobile.mobilenetwork", "{}"])
    }
  }

  // Rotation lock over omamobile-autorotate (omamobile-sensors): it rotates
  // the screen while the sensor proxy has an accelerometer, unless
  // ~/.local/state/omamobile/rotation-lock exists. Turning the lock off also
  // enables the service, so auto-rotate stays on after a reboot.
  QtObject {
    id: rotationLock

    property bool available: false
    property bool enabled: false
    readonly property string icon: "󰑵"
    readonly property string status: !available ? "Sin sensor" : enabled ? "Bloqueado" : "Girar solo"

    function refresh() {
      if (!rotationRead.running) rotationRead.running = true
    }

    function toggle() {
      if (!available || rotationWrite.running) return
      rotationWrite.command = enabled
        ? ["sh", "-c", "rm -f \"$HOME/.local/state/omamobile/rotation-lock\"; systemctl --user enable --now omamobile-autorotate.service"]
        : ["sh", "-c", "mkdir -p \"$HOME/.local/state/omamobile\" && touch \"$HOME/.local/state/omamobile/rotation-lock\""]
      rotationWrite.running = true
    }
  }

  Process {
    id: rotationRead
    // none: no accelerometer; locked: the lock file, or the service is off
    command: ["sh", "-c",
      "busctl get-property net.hadess.SensorProxy /net/hadess/SensorProxy net.hadess.SensorProxy HasAccelerometer 2>/dev/null | grep -q true || { echo none; exit 0; }; "
      + "[ -e \"$HOME/.local/state/omamobile/rotation-lock\" ] && { echo locked; exit 0; }; "
      + "systemctl --user is-active --quiet omamobile-autorotate.service && echo auto || echo locked"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var value = String(text || "").trim()
        rotationLock.available = value === "auto" || value === "locked"
        rotationLock.enabled = value === "locked"
      }
    }
  }

  Process {
    id: rotationWrite
    onExited: rotationLock.refresh()
  }

  // Location over omamobile-gnss (package omamobile-gnss): on lets apps ask
  // GeoClue for positions and runs the receiver only while one does; off
  // stops it and lets nothing start it. As the user, on/off go through
  // polkit. "No GNSS" when the command or the vendor files are missing.
  QtObject {
    id: location

    property bool available: false
    property bool enabled: false
    property bool running: false
    readonly property string icon: enabled ? "󰍎" : "󰍐"
    readonly property string status: !available ? "Sin GNSS" : !enabled ? "Apagado" : running ? "En uso" : "Encendido"

    function refresh() {
      if (!locationRead.running) locationRead.running = true
    }

    function toggle() {
      if (!available || locationWrite.running) return
      locationWrite.command = ["omamobile-gnss", enabled ? "off" : "on"]
      enabled = !enabled
      locationWrite.running = true
    }
  }

  Process {
    id: locationRead
    command: ["omamobile-gnss", "status", "--json"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var info = null
        try { info = JSON.parse(String(text || "").trim()) } catch (error) {}
        location.available = !!info && info.installed === true
        location.enabled = !!info && info.location === "on"
        location.running = !!info && info.running === "yes"
      }
    }
    onExited: function(exitCode) { if (exitCode !== 0) location.available = false }
  }

  Process {
    id: locationWrite
    onExited: location.refresh()
  }

  // NFC through its rfkill switch, which the kernel's NFC core registers for
  // each controller (type "nfc"); the session may write /dev/rfkill. "No NFC"
  // until a controller has probed.
  QtObject {
    id: nfc

    property bool available: false
    property bool enabled: false
    readonly property string icon: "󰎖"
    readonly property string status: !available ? "Sin NFC" : enabled ? "Encendido" : "Apagado"

    function refresh() {
      if (!nfcRead.running) nfcRead.running = true
    }

    function toggle() {
      if (!available || nfcWrite.running) return
      nfcWrite.command = ["rfkill", enabled ? "block" : "unblock", "nfc"]
      enabled = !enabled
      nfcWrite.running = true
    }
  }

  Process {
    id: nfcRead
    command: ["rfkill", "-rn", "-o", "TYPE,SOFT"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var lines = String(text || "").trim().split("\n").filter(function(line) { return /^nfc\s/.test(line) })
        nfc.available = lines.length > 0
        nfc.enabled = lines.length > 0 && lines.every(function(line) { return /\sunblocked$/.test(line) })
      }
    }
    onExited: function(exitCode) { if (exitCode !== 0) nfc.available = false }
  }

  Process {
    id: nfcWrite
    onExited: nfc.refresh()
  }

  // Fingerprint unlock (omamobile-fingerprint + fprintd): the tile opens the
  // enrollment screen of omamobile.fingerprint; its status counts this
  // user's fingerprints through fprintd (omamobile-fp-enroll list).
  QtObject {
    id: fingerprint

    property bool available: false
    property int count: 0
    readonly property bool enabled: available && count > 0
    readonly property string icon: "󰈷"
    readonly property string status: !available ? "Sin sensor"
      : count === 0 ? "Configurar" : count === 1 ? "1 registrada" : count + " registradas"

    function refresh() {
      if (!fingerprintRead.running) fingerprintRead.running = true
    }

    function toggle() {
      if (!available) return
      root.dismiss()
      // Through the CLI, like the launcher's switcher: a plugin may only
      // summon panels it owns.
      Quickshell.execDetached(["omarchy-shell", "shell", "summon", "omamobile.fingerprint", "{\"page\":\"enroll\"}"])
    }
  }

  Process {
    id: fingerprintRead
    command: ["omamobile-fp-enroll", "list"]
    stdout: SplitParser {
      onRead: function(line) {
        try {
          var ev = JSON.parse(line)
          if (ev && ev.event === "fingers") {
            fingerprint.available = true
            fingerprint.count = Array.isArray(ev.fingers) ? ev.fingers.length : 0
          }
        } catch (error) {}
      }
    }
    onExited: function(exitCode) { if (exitCode !== 0) fingerprint.available = false }
  }

  // The on-screen keyboard (squeekboard, sm.puri.OSK0 on the session bus):
  // show it on demand, or fold it. Showing closes the sheet so the keys can
  // be used.
  QtObject {
    id: keyboard

    property bool available: false
    property bool enabled: false
    readonly property string icon: "󰌌"
    readonly property string status: !available ? "Sin teclado" : enabled ? "Visible" : "Oculto"

    function refresh() {
      if (!keyboardRead.running) keyboardRead.running = true
    }

    function toggle() {
      if (!available) return
      var show = !enabled
      Quickshell.execDetached(["busctl", "--user", "call", "sm.puri.OSK0", "/sm/puri/OSK0",
                               "sm.puri.OSK0", "SetVisible", "b", show ? "true" : "false"])
      enabled = show
      if (show) root.dismiss()
    }
  }

  Process {
    id: keyboardRead
    command: ["busctl", "--user", "get-property", "sm.puri.OSK0", "/sm/puri/OSK0", "sm.puri.OSK0", "Visible"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        var t = String(text || "").trim()
        keyboard.available = t.indexOf("b ") === 0
        keyboard.enabled = t === "b true"
      }
    }
    onExited: function(exitCode) { if (exitCode !== 0) keyboard.available = false }
  }

  // The rear flash LED in torch mode (leds-lm3644, white:torch). "100%" is
  // the device tree's torch cap, not the chip's maximum. brightnessctl goes
  // through logind's SetBrightness when it can't write sysfs itself, which
  // the active session may do for leds devices.
  QtObject {
    id: torch

    property bool available: false
    property bool enabled: false
    readonly property string icon: "󰉄"
    readonly property string status: !available ? "Sin linterna" : enabled ? "Encendido" : "Apagado"

    function refresh() {
      if (!torchRead.running) torchRead.running = true
    }

    function toggle() {
      if (!available || torchWrite.running) return
      torchWrite.command = ["brightnessctl", "--device=white:torch", "--quiet", "set", enabled ? "0" : "100%"]
      torchWrite.running = true
    }
  }

  Process {
    id: torchRead
    command: ["brightnessctl", "--device=white:torch", "--machine-readable", "info"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        // device,class,current,percent%,max
        var parts = String(text || "").trim().split(",")
        var current = parts.length >= 3 ? parseInt(parts[2], 10) : NaN
        torch.available = isFinite(current)
        torch.enabled = isFinite(current) && current > 0
      }
    }
    onExited: function(exitCode) { if (exitCode !== 0) torch.available = false }
  }

  Process {
    id: torchWrite
    onExited: torch.refresh()
  }

  // ---------------------------------------------------------------- brightness

  // The panel backlight through brightnessctl's backlight class, the device
  // a phone actually has. No backlight (a desktop with only external
  // monitors) leaves the row dimmed.
  QtObject {
    id: brightness

    property bool available: false
    property int percent: 0
    property int pendingPercent: -1

    function refresh() {
      if (!brightnessRead.running) brightnessRead.running = true
    }

    function set(fraction) {
      percent = Math.max(1, Math.round(fraction * 100))
      pendingPercent = percent
      if (!brightnessWrite.running) flush()
    }

    function flush() {
      if (pendingPercent < 0) return
      brightnessWrite.command = ["brightnessctl", "--class=backlight", "--quiet", "set", pendingPercent + "%"]
      pendingPercent = -1
      brightnessWrite.running = true
    }
  }

  Process {
    id: brightnessRead
    command: ["brightnessctl", "--class=backlight", "--machine-readable", "info"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        // device,class,current,percent%,max
        var parts = String(text || "").trim().split(",")
        var value = parts.length >= 4 ? parseInt(parts[3], 10) : NaN
        brightness.available = isFinite(value)
        if (isFinite(value)) brightness.percent = value
      }
    }
    onExited: function(exitCode) { if (exitCode !== 0) brightness.available = false }
  }

  Process {
    id: brightnessWrite
    onExited: brightness.flush()
  }

  // ---------------------------------------------------------------- volume

  QtObject {
    id: audio

    // PipeWire names no default sink until something uses one (a volume key
    // through wpctl did), which left the row "No audio output" after boot.
    // Fall back to the first audio sink until it does.
    readonly property var sink: Pipewire.defaultAudioSink || firstSink()

    function firstSink() {
      var nodes = Pipewire.nodes ? Pipewire.nodes.values : []
      for (var i = 0; i < nodes.length; i++) {
        var node = nodes[i]
        if (node && node.isSink && !node.isStream && node.audio) return node
      }
      return null
    }
    readonly property bool available: !!sink && !!sink.audio
    readonly property real volume: available ? Math.min(1, sink.audio.volume) : 0
    readonly property bool muted: available ? sink.audio.muted : false
    readonly property string icon: {
      if (!available) return "󰖁"
      if (muted) return "󰖁"
      if (volume >= 0.67) return "󰕾"
      if (volume >= 0.34) return "󰖀"
      return "󰕿"
    }

    function setVolume(value) {
      if (!available) return
      sink.audio.volume = Math.max(0, Math.min(1, value))
      if (sink.audio.muted && value > 0) sink.audio.muted = false
    }

    function toggleMute() {
      if (available) sink.audio.muted = !sink.audio.muted
    }
  }

  PwObjectTracker { objects: audio.sink ? [audio.sink] : [] }

  // ---------------------------------------------------------------- surface

  // 0 = tucked above the screen, 1 = fully down. Driving the window's
  // visibility from this lets the sheet finish sliding up before it unmaps.
  // uke (6-dic): medido en la uke, abrir (220 ms) tardaba 374-436 ms de reloj: la capa se
  // creaba al empezar la animación y el primer fotograma llegaba con la hoja ya a medio
  // camino (el «salto»). Ahora la ventana se muestra primero y la hoja empieza a bajar
  // cuando ya está puesta (windowReady, dos fotogramas después).
  property bool windowReady: false
  property real reveal: opened && windowReady ? 1 : 0
  function prepareReveal() {   // desde el onOpenedChanged de arriba (solo puede haber uno)
    if (opened && !dragging) { settleAnimation.stop(); dragOffset = 0 }
    if (!opened) { windowReady = false; readyTimer.stop() }
    else if (window.visible && reveal > 0) windowReady = true
    else readyTimer.restart()
  }
  Timer { id: readyTimer; interval: 34; onTriggered: root.windowReady = root.opened }

  // ---------- uke (6-dic): arrastrar hacia arriba para cerrar (hoja y avisos)
  // El panel sigue al dedo 1:1 (dragOffset <= 0). Al soltar decide por posición
  // (más del 35 % del recorrido) o por velocidad (un golpe hacia arriba); si
  // cierra, sigue desde donde está (dragOffset y reveal con la misma curva y la
  // misma duración, proporcional a lo que falta: sin salto); si no, vuelve en 180 ms.
  property real dragOffset: 0
  property bool dragging: false
  property real dragStartY: 0
  property real dragDownY: 0
  property real dragLastY: 0
  property real dragLastT: 0
  property real dragVelocity: 0           // px/ms; negativo = hacia arriba
  property int revealMs: 300
  readonly property real dragTravel: sheet.height + Style.gapsOut * 2
  function dragBegin(y) {
    settleAnimation.stop()
    dragging = true
    dragStartY = y - dragOffset
    dragDownY = y
    dragLastY = y; dragLastT = Date.now(); dragVelocity = 0
  }
  function dragMove(y) {
    if (!dragging) return
    var t = Date.now(), dt = Math.max(1, t - dragLastT)
    dragVelocity = 0.6 * ((y - dragLastY) / dt) + 0.4 * dragVelocity
    dragLastY = y; dragLastT = t
    dragOffset = Math.min(0, y - dragStartY)
    if (y - dragDownY > Style.space(40) && !expanded) expanded = true
  }
  function dragEnd() {
    if (!dragging) return
    dragging = false
    if (Date.now() - dragLastT > 90) dragVelocity = 0   // se paró antes de soltar
    var close = dragOffset < -dragTravel * 0.35 || (dragVelocity < -0.5 && dragOffset < -Style.space(16))
    var from = dragOffset
    if (close) {
      revealMs = Math.max(120, Math.round(300 * (dragTravel + from) / Math.max(1, dragTravel)))
      settleAnimation.duration = Style.duration(revealMs)
      settleAnimation.start()
      dismiss()
    } else if (from < 0) {
      settleAnimation.duration = Style.duration(180)
      settleAnimation.start()
    }
    if (from < 0) console.debug("omamobile-quicksettings: soltar en " + Math.round(-from) + " px de " + Math.round(dragTravel)
      + ", v " + dragVelocity.toFixed(2) + " px/ms -> " + (close ? "cierra en " + revealMs : "vuelve en 180") + " ms")
  }
  NumberAnimation {
    id: settleAnimation
    target: root; property: "dragOffset"; to: 0
    easing.type: Easing.BezierSpline; easing.bezierCurve: Style.easeOut
  }
  // uke (6-dic): 220 ms OutCubic -> Style.duration(300) con la curva de salida de Omarchy
  // (Style.easeOut): en la pantalla de 3200x2136 la bajada de 220 ms se veía a saltos.
  Behavior on reveal {
    NumberAnimation {
      id: revealAnimation
      duration: Style.duration(root.revealMs)
      easing.type: Easing.BezierSpline
      easing.bezierCurve: Style.easeOut
      // Medida: fotogramas dibujados por animación (una línea DEBUG en el journal).
      property real t0: 0
      property int frames: 0
      onRunningChanged: {
        if (running) { t0 = Date.now(); frames = 0 }
        else root.revealMs = 300
        if (!running) console.debug("omamobile-quicksettings: reveal " + root.reveal.toFixed(0) + " en " + (Date.now() - t0) + " ms, " + frames + " fotogramas")
      }
    }
  }
  onRevealChanged: if (revealAnimation.running) revealAnimation.frames++

  readonly property color foreground: Commons.Color.popups.text
  readonly property int pad: Style.spacing.panelPadding
  readonly property int gap: Style.spacing.lg
  readonly property int tileHeight: Math.max(64, Style.space(68))
  readonly property int editTileHeight: Math.max(56, Style.space(60))
  readonly property int editColumns: 3
  // Wider than tall: the phone on its side.
  readonly property bool wide: window.width > window.height
  // uke (10-dic-2026, el dueño: «deslizo hacia abajo y tengo un centro de notificaciones»): de lado, una sola
  // hoja centrada con los ajustes arriba y los avisos debajo, como de pie. Las dos columnas de antes (ajustes a la
  // izquierda, avisos a la derecha) vuelven con "dosColumnas": true en ~/.config/omamobile/quicksettings.json
  // (se pierde si se editan las casillas: el editor reescribe el fichero).
  property bool twoColumnsWanted: false
  readonly property bool twoColumns: wide && twoColumnsWanted
  // uke (10-dic-2026, diseño final de avisos): las tarjetas de cada app, un poco más claras que la hoja.
  readonly property color cardColor: Qt.tint(Commons.Color.popups.background, Qt.rgba(foreground.r, foreground.g, foreground.b, 0.05))
  readonly property color cardBorder: Qt.rgba(foreground.r, foreground.g, foreground.b, 0.10)
  // Tile columns from the sheet's width: two upright, three on its side.
  // omamobile-tablet (de Omdroid): 240 px por tile; a 16 px de letra, 180 cortaba los nombres en 1600 px.
  readonly property int tileColumns: Math.max(2, Math.min(4, Math.floor(content.width / 240)))
  readonly property int pageRows: {
    var most = 0
    for (var i = 0; i < tilePages.length; i++) most = Math.max(most, tilePages[i].length)
    return Math.max(1, Math.ceil(most / tileColumns))
  }
  // Edit mode scrolls past this, so the sheet stays on screen.
  readonly property real editMaxHeight: Math.max(200, window.height - Style.gapsOut * 2 - root.pad * 4 - Math.max(44, Style.space(48)) - Style.space(40))

  PanelWindow {
    id: window

    visible: root.opened || root.reveal > 0
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "omamobile-quicksettings"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: root.opened ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    Rectangle {
      anchors.fill: parent
      color: Commons.Color.menu.scrim
      opacity: root.reveal
    }

    MouseArea {
      anchors.fill: parent
      onClicked: root.dismiss()
    }

    BorderSurface {
      id: sheet
      objectName: "sheet"

      width: root.twoColumns ? Math.round((parent.width - Style.gapsOut * 2 - Style.spacing.lg) * 0.58)
           : root.wide ? Math.min(parent.width - Style.gapsOut * 2, Math.round(parent.width * 0.6))
           : parent.width - Style.gapsOut * 2
      x: root.twoColumns || !root.wide ? Style.gapsOut : Math.round((parent.width - width) / 2)
      // No taller than the screen: past that the content scrolls, above
      // the handle.
      readonly property real handleRoom: handleRow.visible ? handleRow.height + root.pad : 0
      height: Math.min(content.implicitHeight + handleRoom + sheet.contentTopInset + sheet.contentBottomInset, window.height - Style.gapsOut * 2)
      y: Style.gapsOut - (height + Style.gapsOut * 2) * (1 - root.reveal) + root.dragOffset
      color: Commons.Color.popups.background
      borderSpec: Border.surfaceSpec("popups", "border", Commons.Color.popups.border, Math.max(1, Style.space(2)))
      radius: Style.cornerRadius
      padding: root.pad

      focus: root.opened
      Keys.onEscapePressed: root.editing ? root.finishEditing() : root.dismiss()

      // Swallow taps inside the sheet so they don't reach the scrim, and turn
      // an upward swipe anywhere on it into a dismiss. Tiles take their taps
      // with a passive TapHandler (Tile.qml), so a swipe that starts on a
      // tile lands here too. A DragHandler above the content would steal the
      // edit list's scrolling and the sliders, so this stays underneath.
      // uke (6-dic): el arrastre se mide en coordenadas de la ventana (antes, de la
      // propia hoja, que se mueve con el dedo: despacio iba a medio ritmo y temblaba)
      // y lo lleva root.dragBegin/dragMove/dragEnd, compartido con los avisos.
      MouseArea {
        id: drag
        anchors.fill: parent
        onPressed: function(mouse) { root.dragBegin(mapToItem(null, mouse.x, mouse.y).y) }
        onPositionChanged: function(mouse) { root.dragMove(mapToItem(null, mouse.x, mouse.y).y) }
        onReleased: root.dragEnd()
        onCanceled: root.dragEnd()
      }

      Flickable {
        id: sheetFlick
        anchors.fill: parent
        anchors.topMargin: sheet.contentTopInset
        anchors.rightMargin: sheet.contentRightInset
        anchors.bottomMargin: sheet.contentBottomInset + sheet.handleRoom
        anchors.leftMargin: sheet.contentLeftInset
        contentWidth: width
        contentHeight: content.implicitHeight
        // Only once the sheet is cut to the screen: a Flickable with nothing
        // to scroll would still take the swipe that closes the sheet.
        interactive: contentHeight > height + 1
        clip: true
        boundsBehavior: Flickable.StopAtBounds

        Column {
          id: content
          width: sheetFlick.width
          spacing: root.pad

          // ---------- Edit mode's header
          Item {
            visible: root.editing
            width: parent.width
            height: visible ? doneButton.height : 0

            Text {
              anchors.left: parent.left
              anchors.verticalCenter: parent.verticalCenter
              textFormat: Text.PlainText
              text: "Editar casillas"
              color: root.foreground
              font.family: Style.font.family
              font.pixelSize: Style.font.title
              font.bold: true
            }

            Row {
              anchors.right: parent.right
              anchors.verticalCenter: parent.verticalCenter
              spacing: Style.spacing.lg

              SheetButton {
                width: Math.max(80, Style.space(88))
                label: root.confirmReset ? "¿Restablecer?" : "Restablecer"
                danger: root.confirmReset
                foreground: root.foreground
                enabled: !TilesModel.sameLayout(root.layout, TilesModel.DEFAULT_LAYOUT)
                onTapped: root.requestReset()
              }

              SheetButton {
                id: doneButton
                width: Math.max(80, Style.space(88))
                label: "Hecho"
                primary: true
                foreground: root.foreground
                onTapped: root.finishEditing()
              }
            }
          }

          // ---------- Header: time and date, battery on the right
          Item {
            visible: !root.editing
            width: parent.width
            implicitHeight: visible ? Math.max(headerClock.implicitHeight, headerBattery.implicitHeight, settingsButton.height) : 0

            Column {
              id: headerClock
              anchors.left: parent.left
              anchors.verticalCenter: parent.verticalCenter
              spacing: Style.spacing.xxs

              Text {
                textFormat: Text.PlainText
                text: Qt.formatDateTime(clock.date, root.twelveHour ? "h:mm AP" : "HH:mm")
                color: root.foreground
                font.family: Style.font.family
                font.pixelSize: Style.font.displayLarge
                font.bold: true
              }

              Text {
                textFormat: Text.PlainText
                text: clock.date.toLocaleDateString(Qt.locale("es_ES"), "dddd, d 'de' MMMM")
                color: Qt.darker(root.foreground, 1.4)
                font.family: Style.font.family
                font.pixelSize: Style.font.body
              }
            }

            Text {
              id: headerBattery
              visible: root.hasBattery
              anchors.right: settingsButton.left
              anchors.rightMargin: Style.spacing.md
              anchors.verticalCenter: parent.verticalCenter
              textFormat: Text.PlainText
              text: root.hasBattery
                ? (root.battery.state === UPowerDeviceState.Charging ? "󰂄 " : "󰁹 ") + Math.round(root.battery.percentage * 100) + "%"
                : ""
              color: root.foreground
              font.family: Style.font.family
              font.pixelSize: Style.font.title
            }

            // Omarchy's menu at its root: Setup, Style, Install and the rest
            // (TOUCH-PLAN 1.3). Summon, not toggle: it opens even if the menu
            // was left open under the sheet.
            GlyphButton {
              id: settingsButton
              objectName: "settingsButton"
              anchors.right: parent.right
              anchors.verticalCenter: parent.verticalCenter
              glyph: "󰒓"
              foreground: root.foreground
              onTapped: root.openSettings()
            }
          }

          PanelSeparator { foreground: root.foreground }

          // ---------- Collapsed: the first row of tiles
          Grid {
            id: quickGrid
            objectName: "quickGrid"
            visible: !root.expanded && !root.editing && root.quickTiles.length > 0
            width: parent.width
            columns: root.tileColumns
            columnSpacing: root.gap
            rowSpacing: root.gap
            readonly property real tileWidth: (width - columnSpacing * (columns - 1)) / columns

            Repeater {
              model: root.quickTiles
              delegate: BoundTile {
                host: root
                tileId: modelData
                width: quickGrid.tileWidth
              }
            }
          }

          // ---------- Expanded: every tile, eight to a page
          ListView {
            id: pager
            objectName: "tilePager"
            visible: root.expanded && !root.editing
            width: parent.width
            height: visible ? root.pageRows * root.tileHeight + (root.pageRows - 1) * root.gap : 0
            orientation: ListView.Horizontal
            snapMode: ListView.SnapOneItem
            highlightRangeMode: ListView.StrictlyEnforceRange
            boundsBehavior: Flickable.StopAtBounds
            clip: true
            model: root.tilePages

            delegate: Item {
              width: pager.width
              height: pager.height

              Grid {
                id: pageGrid
                width: parent.width
                columns: root.tileColumns
                columnSpacing: root.gap
                rowSpacing: root.gap
                readonly property real tileWidth: (width - columnSpacing * (columns - 1)) / columns

                Repeater {
                  model: modelData
                  delegate: BoundTile {
                    host: root
                    tileId: modelData
                    width: pageGrid.tileWidth
                  }
                }
              }

              Text {
                visible: modelData.length === 0
                anchors.centerIn: parent
                textFormat: Text.PlainText
                text: "No hay casillas. Toca 󰏫 para añadir."
                color: Qt.darker(root.foreground, 1.4)
                font.family: Style.font.family
                font.pixelSize: Style.font.body
              }
            }
          }

          // ---------- Page dots and the pencil
          Item {
            visible: root.expanded && !root.editing
            width: parent.width
            height: visible ? editButton.height : 0

            Row {
              anchors.centerIn: parent
              spacing: 0
              visible: root.tilePages.length > 1

              // omamobile-tablet (de Omdroid): cada punto es un objetivo de 44 px
              // (tocarlo va a esa página) y la página actual es una píldora ancha.
              Repeater {
                model: root.tilePages.length
                delegate: Item {
                  width: Math.max(44, Style.space(44))
                  height: width

                  Rectangle {
                    anchors.centerIn: parent
                    height: Math.max(10, Style.space(10))
                    width: index === pager.currentIndex ? height * 2.6 : height
                    radius: height / 2
                    color: index === pager.currentIndex ? Commons.Color.accent : Util.alpha(root.foreground, 0.45)
                    Behavior on width { NumberAnimation { duration: 120 } }
                  }

                  TapHandler {
                    onTapped: pager.currentIndex = index
                  }
                }
              }
            }

            GlyphButton {
              id: editButton
              anchors.right: parent.right
              anchors.verticalCenter: parent.verticalCenter
              glyph: "󰏫"
              foreground: root.foreground
              onTapped: root.startEditing()
            }
          }

          // ---------- Edit mode: the shown tiles, then the ones to add
          Flickable {
            id: editFlick
            visible: root.editing
            width: parent.width
            height: visible ? Math.min(contentHeight, root.editMaxHeight) : 0
            contentWidth: width
            contentHeight: editColumn.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            clip: true

            Column {
              id: editColumn
              width: editFlick.width
              spacing: Style.spacing.lg

              Text {
                width: parent.width
                textFormat: Text.PlainText
                text: "Toca una casilla para quitarla. Mantén y arrastra para moverla."
                color: Qt.darker(root.foreground, 1.4)
                font.family: Style.font.family
                font.pixelSize: Readable.px(Style.font.caption)
                wrapMode: Text.WordWrap
              }

              // The grids reach half a gap past the sheet's padding on each
              // side, so the tiles' outer edges line up with the separators.
              Item {
                x: -root.gap / 2
                width: parent.width + root.gap
                height: editGrid.height

                GridView {
                  id: editGrid
                  width: parent.width
                  height: Math.max(1, Math.ceil(count / root.editColumns)) * cellHeight
                  interactive: false
                  cellWidth: width / root.editColumns
                  cellHeight: root.editTileHeight + root.gap
                  model: editModel
                  property int dragIndex: -1

                  move: Transition { NumberAnimation { properties: "x,y"; duration: 140; easing.type: Easing.OutCubic } }
                  moveDisplaced: Transition { NumberAnimation { properties: "x,y"; duration: 140; easing.type: Easing.OutCubic } }
                  removeDisplaced: Transition { NumberAnimation { properties: "x,y"; duration: 140 } }

                  delegate: Item {
                    width: editGrid.cellWidth
                    height: editGrid.cellHeight

                    EditTile {
                      x: root.gap / 2
                      width: parent.width - root.gap
                      height: root.editTileHeight
                      icon: root.backends[model.tileId] ? root.backends[model.tileId].icon : ""
                      label: TilesModel.label(model.tileId)
                      lifted: editGrid.dragIndex === index
                    }
                  }
                }

                Text {
                  visible: editModel.count === 0
                  anchors.centerIn: parent
                  textFormat: Text.PlainText
                  text: "No hay casillas en la hoja"
                  color: Qt.darker(root.foreground, 1.4)
                  font.family: Style.font.family
                  font.pixelSize: Style.font.body
                }

                // One touch handler over the whole grid: a tap removes, a hold
                // lifts the tile and moving the finger walks it through the grid.
                MouseArea {
                  id: editTouch
                  anchors.fill: parent
                  pressAndHoldInterval: 350
                  property bool dragging: false

                  onPressAndHold: function(mouse) {
                    var index = editGrid.indexAt(mouse.x, mouse.y)
                    if (index < 0) return
                    editGrid.dragIndex = index
                    dragging = true
                    editFlick.interactive = false
                  }
                  onPositionChanged: function(mouse) {
                    if (!dragging) return
                    var index = editGrid.indexAt(Math.max(0, Math.min(editGrid.width - 1, mouse.x)),
                                                 Math.max(0, Math.min(editGrid.height - 1, mouse.y)))
                    if (index >= 0 && index !== editGrid.dragIndex) {
                      editModel.move(editGrid.dragIndex, index, 1)
                      editGrid.dragIndex = index
                    }
                  }
                  onReleased: editTouch.drop()
                  onCanceled: editTouch.drop()
                  onClicked: function(mouse) {
                    if (dragging) return
                    root.removeTileAt(editGrid.indexAt(mouse.x, mouse.y))
                  }

                  function drop() {
                    if (dragging) root.saveLayout(root.editModelLayout())
                    dragging = false
                    editGrid.dragIndex = -1
                    editFlick.interactive = true
                  }
                }
              }

              PanelSeparator { foreground: root.foreground }

              Text {
                textFormat: Text.PlainText
                text: "Añadir casillas"
                color: root.foreground
                font.family: Style.font.family
                font.pixelSize: Style.font.subtitle
                font.bold: true
              }

              Text {
                visible: root.spareTiles.length === 0
                textFormat: Text.PlainText
                text: "Todas las casillas están en la hoja"
                color: Qt.darker(root.foreground, 1.4)
                font.family: Style.font.family
                font.pixelSize: Readable.px(Style.font.caption)
              }

              Grid {
                id: spareGrid
                x: -root.gap / 2
                width: parent.width + root.gap
                columns: root.editColumns

                Repeater {
                  model: root.spareTiles
                  delegate: Item {
                    width: spareGrid.width / root.editColumns
                    height: root.editTileHeight + root.gap

                    EditTile {
                      x: root.gap / 2
                      width: parent.width - root.gap
                      height: root.editTileHeight
                      icon: root.backends[modelData] ? root.backends[modelData].icon : ""
                      label: TilesModel.label(modelData)
                      adding: true
                      opacity: spareTouch.pressed ? 0.7 : 1
                    }

                    MouseArea {
                      id: spareTouch
                      anchors.fill: parent
                      cursorShape: Qt.PointingHandCursor
                      onClicked: root.addTile(modelData)
                    }
                  }
                }
              }
            }
          }

          PanelSeparator { foreground: root.foreground; visible: !root.editing }

          // ---------- Sliders: brightness always, volume when expanded
          Column {
            visible: !root.editing
            width: parent.width
            spacing: Style.spacing.sm

            SliderRow {
              width: parent.width
              icon: "󰃠"
              value: brightness.percent / 100
              available: brightness.available
              unavailableText: "Sin retroiluminación"
              onMoved: function(value) { brightness.set(value) }
            }

            SliderRow {
              visible: root.expanded
              width: parent.width
              icon: audio.icon
              value: audio.volume
              available: audio.available
              unavailableText: "Sin salida de audio"
              onMoved: function(value) { audio.setVolume(value) }
              onIconClicked: audio.toggleMute()
            }
          }

          // ---------- uke (6-dic): modo de rendimiento, los perfiles de uke-perfil
          // (deploy/bateria/: CPU, GPU, refresco, brillo máx. y reposo). Sin
          // power-profiles-daemon en la uke; powerprofilesctl es un sustituto que
          // delega en uke-perfil, y tile-state.sh ya lo lee (probed.powerprofile).
          Row {
            id: powerModes
            objectName: "powerModes"
            visible: !root.editing && root.probedHas("powerprofile")
            width: parent.width
            spacing: Style.spacing.sm
            readonly property string current: root.optimistic["powerprofile"] !== undefined
              ? root.optimistic["powerprofile"] : String(root.probed.powerprofile || "")
            Repeater {
              model: [
                { id: "power-saver", label: "Ahorro" },
                { id: "balanced", label: "Equilibrado" },
                { id: "performance", label: "Rendimiento" }
              ]
              delegate: SheetButton {
                required property var modelData
                width: (powerModes.width - powerModes.spacing * 2) / 3
                label: modelData.label
                primary: powerModes.current === modelData.id
                foreground: root.foreground
                onTapped: root.setPowerMode(modelData.id)
              }
            }
          }

        }
      }

      // ---------- Handle: a visible cue that the sheet swipes back up
      // Collapsed, a tap on it (or a pull down anywhere) expands the sheet.
      // Under the scrolling part, so it stays in reach when the sheet is
      // taller than the screen.
      Item {
        id: handleRow
        visible: !root.editing
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.bottomMargin: sheet.contentBottomInset
        anchors.leftMargin: sheet.contentLeftInset
        anchors.rightMargin: sheet.contentRightInset
        height: visible ? Math.max(28, Style.space(28)) : 0

        Rectangle {
          anchors.centerIn: parent
          width: Style.space(48)
          height: Math.max(4, Style.space(4))
          radius: height / 2
          color: Util.alpha(root.foreground, 0.35)
        }

        // A thumb-high target (44 px) over the 28 px row: it reaches into
        // the padding above and below, so the layout doesn't move.
        MouseArea {
          objectName: "handle"
          anchors.horizontalCenter: parent.horizontalCenter
          anchors.verticalCenter: parent.verticalCenter
          width: Math.max(96, Style.space(120))
          height: Math.max(44, parent.height)
          cursorShape: Qt.PointingHandCursor
          onClicked: root.expanded = !root.expanded
        }
      }
    }

    // ---------- The notification shade: a card under the sheet that slides
    // with it and takes the room left below it, scrolling past that. On
    // its side, beside the sheet, the height of the screen.
    BorderSurface {
      id: shade
      objectName: "shade"

      // Not "top": every Item already has a FINAL top anchor line, and
      // Qt 6.12 refuses to load a file that redeclares it.
      // uke (6-dic): de lado, los avisos ya no bajan a la vez que la hoja ("baja al mismo
      // tiempo"): se quedan en su sitio y aparecen con un fundido al final de la bajada
      // (y se van los primeros al subir). Así solo se mueve una superficie.
      // uke (6-dic, 2.ª vuelta, a petición del dueño: «la de notificaciones no tiene las
      // animaciones»): de lado bajan y suben deslizándose como la hoja, un 12 % por detrás
      // (no a la vez), y siguen al dedo al arrastrar cualquiera de las dos.
      readonly property real shadeTop: root.twoColumns
        ? Style.gapsOut - (shade.height + Style.gapsOut * 2) * (1 - shade.lateReveal) + root.dragOffset
        : sheet.y + sheet.height + Style.spacing.lg
      readonly property real lateReveal: root.twoColumns ? Math.max(0, Math.min(1, (root.reveal - 0.12) / 0.88)) : root.reveal
      // Sliding changes position, not the settled notification viewport.
      // Expansion still updates the available room through sheet.height.
      readonly property real restingTop: root.twoColumns ? Style.gapsOut : Style.gapsOut + sheet.height + Style.spacing.lg
      readonly property real room: window.height - restingTop - Style.gapsOut
      readonly property real insets: shade.contentTopInset + shade.contentBottomInset
      readonly property real listHeight: root.notifications.length > 0 ? shadeList.contentHeight : shadeEmpty.implicitHeight
      // The media card and the gap under it, when a player is up.
      readonly property real mediaRoom: mediaCard.visible ? mediaCard.height + shadeColumn.spacing : 0
      readonly property real natural: insets + mediaRoom + shadeHeader.height + shadeColumn.spacing + listHeight

      visible: !root.editing && root.reveal > 0 && room >= insets + mediaRoom + shadeHeader.height
      x: root.twoColumns ? sheet.x + sheet.width + Style.spacing.lg : sheet.x
      y: shadeTop
      width: root.twoColumns ? window.width - Style.gapsOut - x : sheet.width
      height: Math.min(natural, room)
      opacity: root.twoColumns ? 1 : root.reveal
      color: Commons.Color.popups.background
      borderSpec: Border.surfaceSpec("popups", "border", Commons.Color.popups.border, Math.max(1, Style.space(2)))
      radius: Style.cornerRadius
      padding: root.pad

      // Taps on the card stay off the scrim, which would close the sheet.
      // uke: y un arrastre hacia arriba en la tarjeta cierra como en la hoja.
      MouseArea {
        anchors.fill: parent
        onPressed: function(mouse) { root.dragBegin(mapToItem(null, mouse.x, mouse.y).y) }
        onPositionChanged: function(mouse) { root.dragMove(mapToItem(null, mouse.x, mouse.y).y) }
        onReleased: root.dragEnd()
        onCanceled: root.dragEnd()
      }

      Column {
        id: shadeColumn
        anchors.fill: parent
        anchors.topMargin: shade.contentTopInset
        anchors.rightMargin: shade.contentRightInset
        anchors.bottomMargin: shade.contentBottomInset
        anchors.leftMargin: shade.contentLeftInset
        spacing: Style.spacing.md

        // ---------- What is playing, above the notifications
        MediaCard {
          id: mediaCard
          objectName: "mediaCard"
          width: parent.width
          height: implicitHeight
          player: mediaSource.player
          foreground: root.foreground
          onOpened: root.openMediaApp(mediaSource.player)
        }

        Item {
          id: shadeHeader
          width: parent.width
          height: clearButton.touchSize

          Text {
            anchors.left: parent.left
            anchors.right: clearButton.left
            anchors.rightMargin: Style.spacing.lg
            anchors.verticalCenter: parent.verticalCenter
            textFormat: Text.PlainText
            text: NotificationsModel.title(root.notifications.length)
            color: root.foreground
            font.family: Style.font.family
            font.pixelSize: Style.font.subtitle
            font.bold: true
            elide: Text.ElideRight
          }

          SheetButton {
            id: clearButton
            objectName: "clearNotifications"
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(150, Style.space(160))
            label: root.confirmClear ? "¿Borrar todo?" : "󰆴  Borrar todo"
            danger: root.confirmClear
            foreground: root.foreground
            enabled: root.notifications.length > 0
            onTapped: root.requestClearNotifications()
          }
        }

        // Sin avisos: una tarjeta tenue, como el estado vacío del diseño final.
        Rectangle {
          id: shadeEmpty
          visible: root.notifications.length === 0
          width: parent.width
          implicitHeight: Style.space(76)
          height: implicitHeight
          radius: Style.space(18)
          color: "transparent"
          border.width: 1
          border.color: root.cardBorder
          Row {
            anchors.left: parent.left
            anchors.leftMargin: Style.spacing.xl
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.spacing.lg
            Text {
              anchors.verticalCenter: parent.verticalCenter
              textFormat: Text.PlainText
              text: "󰂜"
              color: Qt.darker(root.foreground, 1.4)
              font.family: Style.font.family
              font.pixelSize: Style.font.iconLarge
            }
            Column {
              anchors.verticalCenter: parent.verticalCenter
              Text { textFormat: Text.PlainText; text: "Sin avisos"; color: root.foreground; font.family: Style.font.family; font.pixelSize: Style.font.body; font.bold: true }
              Text { textFormat: Text.PlainText; text: "Lo nuevo aparecerá aquí"; color: Qt.darker(root.foreground, 1.4); font.family: Style.font.family; font.pixelSize: Readable.px(Style.font.caption) }
            }
          }
        }

        Flickable {
          id: shadeList
          visible: root.notifications.length > 0
          width: parent.width
          height: Math.max(0, shade.height - shade.insets - shade.mediaRoom - shadeHeader.height - shadeColumn.spacing)
          contentWidth: width
          contentHeight: shadeRows.implicitHeight
          // uke: sin nada que desplazar no se queda el arrastre (que cierra el panel).
          interactive: contentHeight > height + 1
          boundsBehavior: Flickable.StopAtBounds
          clip: true

          Column {
            id: shadeRows
            width: shadeList.width
            spacing: Style.spacing.md

            // uke (10-dic): un bloque por app. Con más de un aviso lleva cabecera (app · N, plegar);
            // plegado enseña solo la cabecera con el último título; desplegado, sus filas de siempre.
            Repeater {
              model: root.notificationGroups
              // uke (10-dic, diseño final): cada app es una tarjeta (cabecera con su icono de color, nombre,
              // número, hora y flecha); desplegada lleva sus filas debajo. Un grupo de un aviso es solo la
              // cabecera con el aviso de vista previa: tocarla lo abre, deslizarla lo borra.
              delegate: Rectangle {
                id: groupBlock
                required property var modelData
                required property int index
                width: shadeRows.width
                height: groupInner.implicitHeight
                radius: Style.space(16)
                color: root.cardColor
                border.width: 1
                border.color: groupBlock.urgent ? Commons.Color.urgent : root.cardBorder
                clip: true
                readonly property bool urgent: modelData.rows.some(function(r) { return r.urgency === 2 })
                readonly property bool open: modelData.count > 1 && NotificationsModel.groupOpen(root.groupToggles, modelData.app, index, modelData.count)

                Column {
                  id: groupInner
                  width: parent.width
                  bottomPadding: groupBlock.open ? Style.spacing.xs : 0

                  GroupHeader {
                    host: root
                    width: parent.width
                    group: groupBlock.modelData
                    open: groupBlock.open
                    swipeEnabled: !shadeList.moving
                  }

                  Repeater {
                    model: groupBlock.open ? groupBlock.modelData.rows : []
                    delegate: NotificationRow {
                      host: root
                      entry: modelData
                      x: Style.spacing.xs
                      width: groupBlock.width - Style.spacing.xs * 2
                      swipeEnabled: !shadeList.moving
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }

  // uke (10-dic): la cabecera de un grupo de avisos. Tocar pliega/despliega; deslizar a un lado
  // (como una fila) olvida todo el grupo. Plegada enseña también el título del último aviso.
  component GroupHeader: Item {
    id: gh
    property var host: null
    property var group: ({ app: "", count: 0, rows: [] })
    property bool open: false
    property bool swipeEnabled: true
    property real swipeOffset: 0
    property real swipeVelocity: 0
    property bool gone: false
    readonly property color fg: host ? host.foreground : Commons.Color.popups.text
    readonly property bool single: group.count <= 1
    readonly property var latest: group.rows && group.rows.length ? group.rows[0] : ({})
    readonly property color appColor: NotificationsModel.appColor(group.app)
    readonly property string preview: single
      ? [latest.summary, latest.body].filter(function(t) { return !!t }).join(" · ")
      : (latest.summary || latest.body || "") + (group.count > 1 ? "  y " + (group.count - 1) + " más" : "")
    height: Math.max(Style.space(60), ghText.implicitHeight + Style.spacing.md * 2)

    // lo que asoma al deslizar el grupo entero: rojo con papelera
    Rectangle {
      anchors.fill: parent
      radius: Style.space(16)
      visible: gh.swipeOffset !== 0
      color: Qt.rgba(0.97, 0.46, 0.56, 0.20)
      Text {
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: gh.swipeOffset < 0 ? parent.right : undefined
        anchors.left: gh.swipeOffset > 0 ? parent.left : undefined
        anchors.margins: Style.spacing.xl
        textFormat: Text.PlainText
        text: "󰆴"
        color: "#f7768e"
        font.family: Style.font.family
        font.pixelSize: Style.font.iconLarge
      }
    }

    Item {
      width: gh.width
      height: gh.height
      transform: Translate { x: gh.swipeOffset }

      Rectangle {
        anchors.fill: parent
        radius: Style.space(16)
        color: ghTap.pressed ? Style.pressedFillFor(gh.fg, Commons.Color.accent)
             : gh.swipeOffset !== 0 && gh.host ? gh.host.cardColor : "transparent"
      }

      // icono de la app: cuadrado redondeado de su color con el glifo del último aviso
      Rectangle {
        id: ghIcon
        anchors.left: parent.left
        anchors.leftMargin: Style.spacing.lg
        anchors.verticalCenter: parent.verticalCenter
        width: Style.space(36); height: width
        radius: Style.space(10)
        color: gh.appColor
        Text {
          anchors.centerIn: parent
          textFormat: Text.PlainText
          text: gh.latest.glyph || "󰂚"
          color: Commons.Color.popups.background
          font.family: Style.font.family
          font.pixelSize: Style.space(20)
        }
      }

      Column {
        id: ghText
        anchors.left: ghIcon.right
        anchors.leftMargin: Style.spacing.lg
        anchors.right: ghAge.left
        anchors.rightMargin: Style.spacing.md
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.spacing.xxs
        Row {
          spacing: Style.spacing.md
          width: parent.width
          Text {
            id: ghName
            textFormat: Text.PlainText
            text: NotificationsModel.appLabel(gh.group.app)
            color: gh.fg
            font.family: Style.font.family
            font.pixelSize: Style.font.body
            font.bold: true
            elide: Text.ElideRight
            width: Math.min(implicitWidth, parent.width - ghCount.width - Style.spacing.md)
          }
          Rectangle {
            id: ghCount
            visible: gh.group.count > 1
            anchors.verticalCenter: ghName.verticalCenter
            height: Style.space(22)
            width: visible ? Math.max(height, ghCountText.implicitWidth + Style.space(14)) : 0
            radius: height / 2
            color: gh.appColor
            Text {
              id: ghCountText
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: String(gh.group.count)
              color: Commons.Color.popups.background
              font.family: Style.font.family
              font.pixelSize: Readable.px(Style.font.caption)
              font.bold: true
            }
          }
        }
        Text {
          visible: (!gh.open || gh.single) && text !== ""
          width: parent.width
          textFormat: Text.PlainText
          text: gh.preview
          color: Qt.darker(gh.fg, 1.3)
          font.family: Style.font.family
          font.pixelSize: Style.font.body
          wrapMode: gh.single ? Text.Wrap : Text.NoWrap
          maximumLineCount: gh.single ? 2 : 1
          elide: Text.ElideRight
        }
      }

      Text {
        id: ghAge
        anchors.right: ghChevron.visible ? ghChevron.left : parent.right
        anchors.rightMargin: Style.spacing.md
        anchors.verticalCenter: parent.verticalCenter
        textFormat: Text.PlainText
        text: NotificationsModel.ago(gh.group.newest, gh.host ? gh.host.nowMs : Date.now())
        color: Qt.darker(gh.fg, 1.45)
        font.family: Style.font.family
        font.pixelSize: Readable.px(Style.font.caption)
      }

      Text {
        id: ghChevron
        visible: !gh.single
        anchors.right: parent.right
        anchors.rightMargin: Style.spacing.lg
        anchors.verticalCenter: parent.verticalCenter
        textFormat: Text.PlainText
        text: gh.open ? "󰅃" : "󰅀"
        color: Qt.darker(gh.fg, 1.2)
        font.family: Style.font.family
        font.pixelSize: Style.font.iconLarge
      }
    }

    TapHandler {
      id: ghTap
      gesturePolicy: TapHandler.DragThreshold
      enabled: !gh.gone
      onTapped: {
        if (!gh.host) return
        if (gh.single) gh.host.openNotification(gh.latest)
        else gh.host.toggleGroup(gh.group.app, !gh.open)
      }
    }

    DragHandler {
      id: ghDrag
      target: null
      yAxis.enabled: false
      dragThreshold: Style.space(12)
      enabled: gh.swipeEnabled && !gh.gone
      onActiveChanged: {
        if (active) { ghBack.stop(); gh.swipeVelocity = 0; return }
        var way = NotificationsModel.swipeOutcome(gh.swipeOffset, gh.swipeVelocity, gh.width, Style.space(900))
        if (way === 0) { ghBack.start(); return }
        gh.gone = true
        ghOut.to = way * (gh.width + Style.space(24))
        ghOut.start()
      }
      onActiveTranslationChanged: {
        if (!active) return
        gh.swipeOffset = activeTranslation.x
        gh.swipeVelocity = centroid.velocity.x
      }
    }
    NumberAnimation { id: ghBack; target: gh; property: "swipeOffset"; to: 0; duration: Style.duration(200); easing.type: Easing.OutBack }
    SequentialAnimation {
      id: ghOut
      property real to: 0
      NumberAnimation { target: gh; property: "swipeOffset"; to: ghOut.to; duration: Style.duration(140); easing.type: Easing.InQuad }
      ScriptAction { script: if (gh.host) gh.host.forgetGroup(gh.group.rows) }
    }
  }

  // A tile bound to its backend by TilesModel id. `host` is this sheet:
  // inline components don't see the document's ids.
  component BoundTile: Tile {
    property var host: null
    property string tileId: ""
    objectName: "tile-" + tileId
    readonly property var backend: host && host.backends[tileId] ? host.backends[tileId] : null

    icon: backend ? backend.icon : ""
    label: TilesModel.label(tileId)
    status: backend ? backend.status : ""
    active: !!backend && backend.enabled
    available: !!backend && backend.available
    busy: !!backend && backend.busy === true
    details: !!backend && backend.details === true
    detailsUnavailable: !!backend && backend.detailsUnavailable === true
    longPress: !!backend && backend.longPress === true
    onClicked: if (backend) backend.toggle()
    onDetailsRequested: if (backend && typeof backend.openDetails === "function") backend.openDetails()
  }
}
