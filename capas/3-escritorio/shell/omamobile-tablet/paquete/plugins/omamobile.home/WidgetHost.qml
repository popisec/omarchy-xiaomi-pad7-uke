// SPDX-License-Identifier: MIT
import QtQuick
import Quickshell
import Quickshell.Io
import "HomeModel.js" as HomeModel
import "UserWidgets.js" as UserWidgets

// What a user widget gets as `host` (WIDGETS.md is the contract): who it is,
// colours that read on its card, the system's clock format, its settings and
// a cache that outlive layout edits, and commands with a timeout and a rate
// limit, allowed only when its manifest declares "commands". It is a narrow
// facade: the home screen itself is not handed to widget code.
QtObject {
  id: host

  // Set by Home.qml.
  property var home: null
  property string instanceId: ""
  property string widgetId: ""
  property string dir: ""
  property var capabilities: []
  // Someone can see the widget: its page shows, no app, drawer or recent
  // apps covers the home screen, and the panel is on. Poll only then.
  property bool shown: true

  // omamobile-tablet: para un widget que pinta en su propia subsuperficie (uke.koi, KOI-OPTIMIZACION-20261206): lo que el
  // inicio pinta encima de las casillas y una subsuperficie taparía (modo edición, hojas, aviso), el último toque en el inicio
  // (para bajar fps cuando nadie lo usa) y el radio de las esquinas de la tarjeta (la subsuperficie no pasa por su máscara).
  readonly property bool covered: !!home && (home.editing || home.sheet !== "" || home.notice !== "")
  readonly property real lastTouch: home && home.lastTouch ? home.lastTouch : 0
  readonly property real cornerRadius: home && home.cardRadius !== undefined ? home.cardRadius : 0
  // omamobile-tablet (uke.koi F5, KOI-F5-ALBUM-20261210): el widget se reserva la pulsación larga que acaba de empezar en él (ms, como mucho 2 s;
  // 0 la suelta) para que el inicio no pase a edición con ella. Se pide al apoyar el dedo y se suelta al levantarlo.
  function claimHold(ms) { if (home) home.holdClaimedUntil = Date.now() + Math.max(0, Math.min(2000, Number(ms) || 0)) }

  // omamobile-tablet: el tiempo que el inicio YA tiene, para uke.koi (estaciones y clima; KOI-T1-ESTACIONES-20261206). Sin peticiones
  // de red del widget y sin capacidad nueva: devuelve un objeto plano o null, nunca la casa del inicio. Dos fuentes, la mas reciente gana:
  //   1. la respuesta en memoria del widget del tiempo del inicio (home.widgetCache; temperatura + codigo WMO, en su unidad);
  //   2. ~/.local/state/omamobile/weather.json, que escribe omamobile-weather (el temporizador de la pantalla de bloqueo):
  //      {at, temperature, unit, text, y desde F3 del koi: wind km/h, windDir grados, gust, precip mm, code WMO}. Se lee con un FileView creado la primera vez que se pide (y que vigila el fichero).
  // -> { temperature, unit: "°C"|"°F", code | text, at (ms), source: "widget"|"file" } o null. Llamarla cada pocos segundos como mucho.
  property string weatherText: ""
  property var weatherView: null
  property Component weatherViewComponent: Component {
    FileView {
      path: Quickshell.env("HOME") + "/.local/state/omamobile/weather.json"
      watchChanges: true
      printErrors: false
      onFileChanged: reload()
      onLoaded: host.weatherText = text()
      onLoadFailed: host.weatherText = ""
    }
  }
  function weather() {
    if (!weatherView) weatherView = weatherViewComponent.createObject(host)
    var best = null, i, k, v
    var cache = home && home.cache ? home.cache : null
    var keys = cache ? Object.keys(cache) : []
    for (i = 0; i < keys.length; i++) {
      k = keys[i]
      if (k.indexOf("user:") === 0) continue
      v = cache[k]
      if (!v || !v.data || typeof v.data.temperature !== "number" || typeof v.at !== "number") continue
      if (!best || v.at > best.at)
        best = { temperature: v.data.temperature, unit: String(v.key || "").split(",")[2] === "fahrenheit" ? "°F" : "°C",
                 code: v.data.code, at: v.at, source: "widget" }
    }
    if (weatherText !== "") {
      try {
        var f = JSON.parse(weatherText)
        if (f && typeof f.temperature === "number" && typeof f.at === "number" && (!best || f.at > best.at))
          best = { temperature: f.temperature, unit: f.unit === "°F" ? "°F" : "°C", text: String(f.text || ""), at: f.at, source: "file",
                   code: f.code, wind: f.wind, windDir: f.windDir, gust: f.gust, precip: f.precip }
      } catch (e) { }
    }
    return best
  }

  readonly property color foreground: home ? home.foreground : "white"
  readonly property color dimForeground: home ? home.dimForeground : "white"
  readonly property string timeFormat: home ? home.systemTimeFormat : "HH:mm"
  readonly property bool canRunCommands: capabilities.indexOf("commands") >= 0

  // ---------- settings and cache

  function saveSettings(patch) {
    if (home && instanceId) home.setConfig(instanceId, patch || {})
  }
  function openSettings() {
    if (home && instanceId) home.openSettings(instanceId)
  }
  // Whatever the widget wants back after the page is rebuilt (every layout
  // edit rebuilds it): the last command output, a fetched answer.
  readonly property var cached: home && instanceId ? home.widgetCache("user:" + instanceId) : null
  function setCached(value) {
    if (home && instanceId) home.setWidgetCache("user:" + instanceId, value)
  }

  // ---------- commands

  property var lastStart: 0
  property var running: null
  readonly property bool busy: running !== null

  // run(argv, callback, { timeout: seconds }) runs argv (no shell unless you
  // name one) as you, killed after `timeout` s (default 10, at most 30).
  // One command at a time and one start per 2 s per widget; returns false
  // (and calls nothing) when refused. callback({ code, stdout, stderr,
  // timedOut }); output is cut at 64 KiB.
  function run(argv, callback, options) {
    var verdict = UserWidgets.runCheck(argv, canRunCommands, busy, Date.now() - lastStart)
    if (verdict !== "") {
      console.warn("omamobile.home: widget " + widgetId + ": run refused: " + verdict)
      return false
    }
    var seconds = UserWidgets.runTimeout(options)
    lastStart = Date.now()
    var proc = processComponent.createObject(host, { command: UserWidgets.timeoutArgv(argv, seconds) })
    proc.done = function(code, out, err) {
      host.running = null
      if (typeof callback === "function") {
        try { callback(UserWidgets.runResult(code, out, err)) } catch (e) { console.warn("omamobile.home: widget " + host.widgetId + ": " + e) }
      }
    }
    running = proc
    proc.running = true
    return true
  }

  // launch(argv): start something detached (an app, a terminal), at most
  // once a second. Also needs "commands".
  property var lastLaunch: 0
  function launch(argv) {
    var verdict = UserWidgets.runCheck(argv, canRunCommands, false, Date.now() - lastLaunch, 1000)
    if (verdict !== "") {
      console.warn("omamobile.home: widget " + widgetId + ": launch refused: " + verdict)
      return false
    }
    lastLaunch = Date.now()
    // Through omamobile-launch: what it opens gets a screen of its own.
    Quickshell.execDetached(HomeModel.commandLaunchArgv(argv))
    return true
  }

  // openUrl(url): open a web link in the browser, on its own screen (the
  // browser's, if it is running). Needs no capability, like a link would;
  // at most once a second.
  property var lastOpen: 0
  function openUrl(url) {
    var text = String(url || "").trim()
    if (!/^https?:\/\/\S+$/i.test(text) || Date.now() - lastOpen < 1000) return false
    lastOpen = Date.now()
    Quickshell.execDetached(HomeModel.urlLaunchArgv(text))
    return true
  }

  property Component processComponent: Component {
    BoundedProcess { }
  }

  // A widget that goes away takes its command with it.
  Component.onDestruction: {
    if (running) running.stop()
  }
}
