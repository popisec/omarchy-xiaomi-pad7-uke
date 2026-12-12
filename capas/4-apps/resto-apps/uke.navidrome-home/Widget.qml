// SPDX-License-Identifier: MIT
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import qs.Commons

// Navidrome on the home screen (uke, 6-dic-2026): choose what to hear without opening anything.
// Top: what is playing (cover, title, progress, ⏮⏯⏭) or, stopped, the album of the day with Aleatorio / Todo al azar.
// Below: tabs (Recientes, Más escuchados, Nuevos) over a strip of album covers; a tap plays that album.
// The player is the uke.navidrome shell service (one headless mpv). A widget cannot reach another plugin's objects
// nor the Subsonic API, so the service writes $XDG_RUNTIME_DIR/uke-navidrome/now.json (playing state) and albums.json
// (the lists and the album of the day) and this reads them. Orders go through `omarchy-shell navidrome <cmd>` with
// host.run, which allows one start every 2 s: taps show their effect at once (optimistic) and the files confirm it.
// Under 4x2 it is a launcher (see compactView): «Un álbum para ti», Artistas and Aleatorio; what plays is only a small chip.
Item {
  id: widget

  property var host: null
  property var settings: ({})
  property bool editing: false
  property bool shown: true
  property int cellsWide: 4
  property int cellsHigh: 2

  readonly property color fg: host ? host.foreground : "white"
  readonly property color dim: host ? host.dimForeground : "white"
  readonly property int touch: Math.max(44, Style.space(44))
  readonly property string runDir: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/uke-navidrome"

  property var now: ({})
  property var lib: ({})
  readonly property bool hasTrack: !!now.title
  // null = trust the file; true/false = what the user just asked for, until the file says so (or 4 s pass).
  property var wantPaused: null
  readonly property bool paused: wantPaused === null ? now.paused !== false : wantPaused
  // Album just tapped: shown as "starting" until now.json plays it (or 8 s pass).
  property var pending: null
  property real tick: Date.now()
  property string tab: "recent"
  readonly property var tabs: [
    { key: "recent", label: "Recientes" },
    { key: "frequent", label: "Más escuchados" },
    { key: "newest", label: "Nuevos" }
  ]
  readonly property var strip: lib.lists && lib.lists[tab] ? lib.lists[tab] : []
  readonly property bool compact: cellsWide < 4 || cellsHigh < 2

  readonly property real elapsed: {
    if (!hasTrack) return 0
    var p = now.position || 0
    if (!now.paused && now.positionAt) p += Math.max(0, (tick - now.positionAt) / 1000)
    return now.duration ? Math.min(p, now.duration) : p
  }

  function fmt(t) {
    t = Math.max(0, Math.floor(t || 0))
    var s = t % 60
    return Math.floor(t / 60) + ":" + (s < 10 ? "0" : "") + s
  }

  function order(args) {
    if (!host || editing) return false
    return host.run(["omarchy-shell", "navidrome"].concat(args))
  }

  function togglePlay() {
    var want = !paused
    if (order(["toggle"])) { wantPaused = want; optimistic.restart() }
  }

  function playAlbum(a) {
    if (!a || !a.id) return
    if (order(["playAlbum", a.id])) { pending = a; pendingTimer.restart() }
  }

  function start(cmd, label) {
    if (order([cmd])) { pending = { id: "", name: label, artist: "", cover: "" }; pendingTimer.restart() }
  }

  FileView {
    id: nowFile
    path: widget.runDir + "/now.json"
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: {
      var d = null
      try { d = JSON.parse(text()) } catch (e) {}
      if (!d) return
      if (widget.pending && d.title && d.title !== widget.now.title) widget.pending = null
      widget.now = d
      if (widget.wantPaused !== null && d.paused === widget.wantPaused) widget.wantPaused = null
      widget.tick = Date.now()
    }
  }
  FileView {
    id: libFile
    path: widget.runDir + "/albums.json"
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: {
      var d = null
      try { d = JSON.parse(text()) } catch (e) {}
      if (d) widget.lib = d
    }
  }

  Timer { id: optimistic; interval: 4000; onTriggered: widget.wantPaused = null }
  Timer { id: pendingTimer; interval: 8000; onTriggered: widget.pending = null }
  // The service replaces the files atomically; if the watch misses a rename, this catches up.
  Timer { interval: 3000; repeat: true; running: widget.shown; onTriggered: { nowFile.reload(); libFile.reload() } }
  Timer {
    interval: 1000
    repeat: true
    running: widget.shown && widget.hasTrack && !widget.paused
    onTriggered: widget.tick = Date.now()
  }

  component Cover: ClippingRectangle {
    id: coverBox
    property string source: ""
    radius: Style.cornerRadius
    color: Qt.rgba(1, 1, 1, 0.08)
    clip: true
    Text {
      anchors.centerIn: parent
      visible: coverImg.status !== Image.Ready
      textFormat: Text.PlainText
      text: "󰀥"
      color: widget.dim
      font.family: Style.font.family
      font.pixelSize: parent.width * 0.4
    }
    Image {
      id: coverImg
      anchors.fill: parent
      source: coverBox.source
      fillMode: Image.PreserveAspectCrop
      asynchronous: true
      sourceSize.width: width * Screen.devicePixelRatio
      sourceSize.height: height * Screen.devicePixelRatio
    }
  }

  component Pill: Rectangle {
    id: pill
    property string text: ""
    property bool active: false
    signal tapped()
    height: widget.touch
    width: pillText.implicitWidth + Style.spacing.xl * 2
    radius: height / 2
    color: pillTap.pressed ? Qt.rgba(1, 1, 1, 0.26) : active ? Qt.rgba(1, 1, 1, 0.18) : Qt.rgba(1, 1, 1, 0.07)
    Text {
      id: pillText
      anchors.centerIn: parent
      textFormat: Text.PlainText
      text: pill.text
      color: pill.active ? widget.fg : widget.dim
      font.family: Style.font.family
      font.pixelSize: Style.font.body
      font.bold: pill.active
    }
    MouseArea { id: pillTap; anchors.fill: parent; enabled: !widget.editing; onClicked: pill.tapped() }
  }

  // ---------- compact launcher (under 4x2): choose what to hear; what plays is only a small indicator
  // Owner, 6-dic: «el objetivo es mostrarme qué puedo reproducir … que no se centre en lo que está sonando, aparte del icono
  // y un botón de pausar pequeño». Three things: «Un álbum para ti» (one big cover; a swipe goes to the next proposal: of
  // the day, recent, most played, new; a tap plays it), Artistas (most played first, then a random pick of the day; a tap
  // plays the artist's radio) and Aleatorio. One cell high, the controls go to a right column; two high, to a bottom bar.
  readonly property bool oneRow: cellsHigh < 2
  readonly property var proposals: {
    var out = [], seen = {}
    var add = function(a, label) { if (a && a.id && !seen[a.id]) { seen[a.id] = true; out.push({ album: a, label: label }) } }
    var L = lib.lists || {}
    add(lib.day, "Del día")
    for (var i = 0; i < 6; i++) {
      add((L.recent || [])[i], "Reciente")
      add((L.frequent || [])[i], "Más escuchado")
      add((L.newest || [])[i], "Nuevo")
    }
    return out
  }
  readonly property var artistList: lib.artists || []

  function playArtist(a) {
    if (!a || !a.id) return
    if (order(["playArtist", a.id])) { pending = { id: a.id, name: a.name, artist: "Radio", cover: a.cover || "" }; pendingTimer.restart() }
  }

  component RoundButton: Item {
    id: rb
    property string glyph: ""
    property string label: ""
    property real size: widget.touch
    signal tapped()
    width: label ? Math.max(size, rbLabel.implicitWidth + size * 0.5 + Style.spacing.xl * 2) : size
    height: size
    Rectangle {
      anchors.fill: parent
      radius: height / 2
      color: rbTap.pressed ? Qt.rgba(1, 1, 1, 0.26) : Qt.rgba(1, 1, 1, 0.1)
      scale: rbTap.pressed ? 0.94 : 1
      Behavior on scale { NumberAnimation { duration: 90 } }
    }
    Row {
      anchors.centerIn: parent
      spacing: Style.spacing.sm
      Text {
        anchors.verticalCenter: parent.verticalCenter
        textFormat: Text.PlainText
        text: rb.glyph
        color: widget.fg
        font.family: Style.font.family
        font.pixelSize: rb.size * 0.45
      }
      Text {
        id: rbLabel
        anchors.verticalCenter: parent.verticalCenter
        visible: rb.label !== ""
        textFormat: Text.PlainText
        text: rb.label
        color: widget.fg
        font.family: Style.font.family
        font.pixelSize: Style.font.body
      }
    }
    MouseArea { id: rbTap; anchors.fill: parent; enabled: !widget.editing; onClicked: rb.tapped() }
  }

  // what plays: a tiny cover (tap = full player) and a small ⏯
  component NowChip: Row {
    id: chip
    property bool showTitle: false
    property real titleWidth: 0
    spacing: Style.spacing.sm
    visible: widget.hasTrack
    Cover {
      width: widget.touch
      height: widget.touch
      radius: Style.cornerRadius
      source: widget.now.cover || ""
      MouseArea { anchors.fill: parent; enabled: !widget.editing; onClicked: widget.order(["player"]) }
    }
    Text {
      visible: chip.showTitle && chip.titleWidth > 40
      width: chip.titleWidth
      anchors.verticalCenter: parent.verticalCenter
      textFormat: Text.PlainText
      text: widget.now.title || ""
      color: widget.dim
      font.family: Style.font.family
      font.pixelSize: Style.font.bodySmall
      elide: Text.ElideRight
      MouseArea { anchors.fill: parent; enabled: !widget.editing; onClicked: widget.order(["player"]) }
    }
    RoundButton { glyph: widget.paused ? "󰐊" : "󰏤"; onTapped: widget.togglePlay() }
  }

  Item {
    id: compactView
    anchors.fill: parent
    anchors.margins: Style.spacing.md
    visible: widget.compact

    // controls: right column (one row high) or bottom bar (two high)
    Item {
      id: controlsBox
      anchors.right: parent.right
      anchors.bottom: parent.bottom
      width: widget.oneRow ? Math.max(widget.touch * 2 + Style.spacing.sm, shuffleBtn.width) : parent.width
      height: widget.oneRow ? parent.height : widget.touch
      RoundButton {
        id: shuffleBtn
        anchors.left: parent.left
        anchors.top: widget.oneRow ? parent.top : undefined
        anchors.verticalCenter: widget.oneRow ? undefined : parent.verticalCenter
        anchors.horizontalCenter: widget.oneRow ? parent.horizontalCenter : undefined
        anchors.leftMargin: 0
        size: widget.oneRow ? widget.touch * 1.25 : widget.touch
        glyph: "󰒝"
        label: widget.oneRow ? "" : "Aleatorio"
        visible: widget.now.configured !== false
        onTapped: widget.start("shuffle", "Aleatorio")
      }
      NowChip {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.verticalCenter: widget.oneRow ? undefined : parent.verticalCenter
        showTitle: !widget.oneRow
        titleWidth: controlsBox.width - shuffleBtn.width - widget.touch * 2 - Style.spacing.sm * 2 - Style.spacing.lg
      }
    }

    // «Un álbum para ti»: one cover; a swipe goes to the next proposal, a tap plays it
    ListView {
      id: forYou
      anchors.left: parent.left
      anchors.top: parent.top
      width: Math.min(height, parent.width - (widget.oneRow ? controlsBox.width : 0) - widget.touch * 2.2)
      height: parent.height - (widget.oneRow ? 0 : controlsBox.height + Style.spacing.md)
      orientation: ListView.Horizontal
      snapMode: ListView.SnapOneItem
      highlightRangeMode: ListView.StrictlyEnforceRange
      highlightMoveDuration: 220
      boundsBehavior: Flickable.StopAtBounds
      interactive: !widget.editing
      clip: true
      model: widget.proposals
      delegate: Item {
        id: prop
        required property var modelData
        required property int index
        width: forYou.width
        height: forYou.height
        Cover {
          anchors.fill: parent
          radius: Style.cornerRadius * 1.5
          source: prop.modelData.album.cover || ""
          scale: propTap.pressed ? 0.97 : 1
          Behavior on scale { NumberAnimation { duration: 90 } }
          Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: parent.height * 0.55
            gradient: Gradient {
              GradientStop { position: 0; color: Qt.rgba(0, 0, 0, 0) }
              GradientStop { position: 1; color: Qt.rgba(0, 0, 0, 0.8) }
            }
          }
          Rectangle {
            anchors.fill: parent
            visible: !!widget.pending && widget.pending.id === prop.modelData.album.id
            color: Qt.rgba(0, 0, 0, 0.5)
            Text {
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: "󰐊"
              color: "white"
              font.family: Style.font.family
              font.pixelSize: parent.width * 0.3
            }
          }
          // which proposal, and where in the row
          Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.margins: Style.spacing.sm
            height: kindText.implicitHeight + Style.spacing.xs * 2
            width: kindText.implicitWidth + Style.spacing.md * 2
            radius: height / 2
            color: Qt.rgba(0, 0, 0, 0.55)
            Text {
              id: kindText
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: prop.modelData.label + "  " + (prop.index + 1) + "/" + forYou.count
              color: "white"
              font.family: Style.font.family
              font.pixelSize: Style.font.bodySmall
            }
          }
          Column {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: Style.spacing.md
            Text {
              width: parent.width
              textFormat: Text.PlainText
              text: prop.modelData.album.name || ""
              color: "white"
              font.family: Style.font.family
              font.pixelSize: Style.font.body
              font.bold: true
              elide: Text.ElideRight
            }
            Text {
              width: parent.width
              textFormat: Text.PlainText
              text: prop.modelData.album.artist || ""
              color: Qt.rgba(1, 1, 1, 0.75)
              font.family: Style.font.family
              font.pixelSize: Style.font.bodySmall
              elide: Text.ElideRight
            }
          }
        }
        MouseArea {
          id: propTap
          anchors.fill: parent
          enabled: !widget.editing && !forYou.moving
          onClicked: widget.playAlbum(prop.modelData.album)
        }
      }
      Text {
        anchors.centerIn: parent
        visible: forYou.count === 0
        textFormat: Text.PlainText
        text: widget.now.configured === false ? "Sin configurar" : "Cargando…"
        color: widget.dim
        font.family: Style.font.family
        font.pixelSize: Style.font.body
      }
    }

    // Artistas: circles in one or two rows that scroll sideways; a tap plays the artist's radio
    Text {
      id: artistsTitle
      anchors.left: forYou.right
      anchors.leftMargin: Style.spacing.lg
      anchors.top: parent.top
      textFormat: Text.PlainText
      text: "Artistas"
      color: widget.dim
      font.family: Style.font.family
      font.pixelSize: Style.font.bodySmall
    }
    GridView {
      id: artistGrid
      anchors.left: forYou.right
      anchors.leftMargin: Style.spacing.md
      anchors.right: widget.oneRow ? controlsBox.left : parent.right
      anchors.rightMargin: widget.oneRow ? Style.spacing.md : 0
      anchors.top: artistsTitle.bottom
      anchors.topMargin: Style.spacing.xs
      anchors.bottom: forYou.bottom
      flow: GridView.FlowTopToBottom
      clip: true
      interactive: !widget.editing
      boundsBehavior: Flickable.StopAtBounds
      model: widget.artistList
      readonly property int rows: Math.max(1, Math.floor(height / (widget.touch * 1.5 + Style.font.bodySmall + Style.spacing.md)))
      cellHeight: Math.floor(height / rows)
      // whole columns, about as wide as a row is high
      cellWidth: Math.max(widget.touch + Style.spacing.md, Math.floor(width / Math.max(1, Math.round(width / cellHeight))))
      // Same release as the big strip: no runaway flick; a slow release stays, a fast one glides a little and snaps.
      readonly property bool gliding: aGlide.running
      onFlickStarted: {
        var v = horizontalVelocity
        cancelFlick()
        if (Math.abs(v) < 300) return
        var from = contentX - originX
        var d = Math.max(-width, Math.min(width, v * Math.abs(v) / (2 * 6000)))
        var to = Math.max(0, Math.min(Math.max(0, contentWidth - width), Math.round((from + d) / cellWidth) * cellWidth))
        if (Math.abs(to - from) < 1) return
        aGlide.from = contentX
        aGlide.to = originX + to
        aGlide.duration = Math.max(150, Math.min(450, 3000 * Math.abs(to - from) / Math.abs(v)))
        aGlide.start()
      }
      onDraggingChanged: if (dragging) aGlide.stop()
      NumberAnimation { id: aGlide; target: artistGrid; property: "contentX"; easing.type: Easing.OutCubic }

      delegate: Item {
        id: art
        required property var modelData
        width: artistGrid.cellWidth
        height: artistGrid.cellHeight
        property bool stopTap: false
        readonly property real disc: Math.min(width - Style.spacing.sm, height - artName.implicitHeight - Style.spacing.xs * 2)
        Cover {
          id: artCover
          anchors.horizontalCenter: parent.horizontalCenter
          anchors.top: parent.top
          anchors.topMargin: Style.spacing.xs
          width: art.disc
          height: width
          radius: width / 2
          source: art.modelData.cover || ""
          scale: artTap.pressed ? 0.92 : 1
          Behavior on scale { NumberAnimation { duration: 90 } }
          border.width: art.modelData.kind === "top" ? 2 : 0
          border.color: Qt.rgba(1, 1, 1, 0.5)
          Rectangle {
            anchors.fill: parent
            radius: width / 2
            visible: !!widget.pending && widget.pending.id === art.modelData.id
            color: Qt.rgba(0, 0, 0, 0.5)
            Text {
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: "󰐊"
              color: "white"
              font.family: Style.font.family
              font.pixelSize: parent.width * 0.4
            }
          }
        }
        Text {
          id: artName
          anchors.top: artCover.bottom
          anchors.topMargin: Style.spacing.xs
          anchors.horizontalCenter: parent.horizontalCenter
          width: parent.width - 4
          horizontalAlignment: Text.AlignHCenter
          textFormat: Text.PlainText
          text: art.modelData.name
          color: widget.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.bodySmall
          elide: Text.ElideRight
        }
        MouseArea {
          id: artTap
          anchors.fill: parent
          enabled: !widget.editing
          onPressed: { art.stopTap = artistGrid.gliding; aGlide.stop() }
          onClicked: if (!art.stopTap) widget.playArtist(art.modelData)
        }
      }
    }
  }

  Item {
    anchors.fill: parent
    anchors.margins: Style.spacing.lg
    visible: !widget.compact

    // ---------- top: now playing, or the album of the day
    Item {
      id: topArea
      anchors.left: parent.left
      anchors.right: parent.right
      anchors.top: parent.top
      height: Math.max(widget.touch * 2.4, parent.height * (widget.cellsHigh >= 3 ? 0.34 : 0.38))

      Cover {
        id: topCover
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        width: parent.height
        height: width
        source: widget.pending ? (widget.pending.cover || "") : widget.hasTrack ? (widget.now.cover || "") : (widget.lib.day ? widget.lib.day.cover : "")
        MouseArea {
          anchors.fill: parent
          enabled: !widget.editing
          onClicked: widget.hasTrack ? widget.order(["player"]) : widget.playAlbum(widget.lib.day)
        }
      }

      Column {
        anchors.left: topCover.right
        anchors.leftMargin: Style.spacing.xl
        anchors.right: controls.left
        anchors.rightMargin: Style.spacing.md
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.spacing.xxs

        Text {
          width: parent.width
          textFormat: Text.PlainText
          visible: !widget.hasTrack || !!widget.pending
          text: widget.pending ? "Poniendo…" : widget.now.configured === false ? "Navidrome sin configurar"
            : widget.now.online === false ? "Navidrome sin conexión" : "Álbum del día"
          color: widget.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.bodySmall
        }
        Text {
          width: parent.width
          textFormat: Text.PlainText
          text: widget.pending ? widget.pending.name : widget.hasTrack ? (widget.now.title || "") : (widget.lib.day ? widget.lib.day.name : "")
          color: widget.fg
          font.family: Style.font.family
          font.pixelSize: Style.font.title
          font.bold: true
          elide: Text.ElideRight
        }
        Text {
          width: parent.width
          textFormat: Text.PlainText
          text: widget.pending ? (widget.pending.artist || "") : widget.hasTrack ? [widget.now.artist, widget.now.album].filter(function(x) { return !!x }).join(" · ")
            : (widget.lib.day ? widget.lib.day.artist : "")
          color: widget.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.body
          elide: Text.ElideRight
        }
        // stopped: one cheap fact about the library
        Text {
          width: parent.width
          visible: !widget.hasTrack && !widget.pending && (widget.lib.count || 0) > 0
          textFormat: Text.PlainText
          text: widget.lib.count + " álbumes" + ((widget.lib.offline || 0) > 0 ? " · " + widget.lib.offline + " sin conexión" : "")
            + (widget.lib.lists && widget.lib.lists.frequent && widget.lib.lists.frequent.length ? " · lo que más suena: " + widget.lib.lists.frequent[0].artist : "")
          color: widget.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.bodySmall
          elide: Text.ElideRight
        }
        // playing: progress, interpolated between file updates
        Item {
          width: parent.width
          height: Style.spacing.xl * 2
          visible: widget.hasTrack && !widget.pending && (widget.now.duration || 0) > 0
          Rectangle {
            id: track
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.topMargin: Style.spacing.sm
            height: 4
            radius: 2
            color: Qt.rgba(1, 1, 1, 0.15)
            Rectangle {
              width: parent.width * Math.min(1, widget.elapsed / Math.max(1, widget.now.duration || 1))
              height: parent.height
              radius: 2
              color: widget.fg
            }
          }
          Text {
            anchors.left: parent.left
            anchors.top: track.bottom
            anchors.topMargin: 2
            textFormat: Text.PlainText
            text: widget.fmt(widget.elapsed) + " / " + widget.fmt(widget.now.duration)
            color: widget.dim
            font.family: Style.font.family
            font.pixelSize: Style.font.bodySmall
          }
        }
      }

      // playing: ⏮⏯⏭; stopped: Aleatorio / Todo al azar
      Row {
        id: controls
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.spacing.sm
        visible: widget.hasTrack
        Repeater {
          model: [
            { glyph: "󰒮", act: "previous" },
            { glyph: widget.paused ? "󰐊" : "󰏤", act: "toggle" },
            { glyph: "󰒭", act: "next" }
          ]
          delegate: Item {
            id: btn
            required property var modelData
            width: widget.touch * 1.15
            height: width
            Rectangle {
              anchors.centerIn: parent
              width: parent.width - 4; height: width; radius: width / 2
              color: tap.pressed ? Qt.rgba(1, 1, 1, 0.2) : (btn.modelData.act === "toggle" ? Qt.rgba(1, 1, 1, 0.1) : "transparent")
            }
            Text {
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: btn.modelData.glyph
              color: widget.fg
              font.family: Style.font.family
              font.pixelSize: Style.font.iconLarge + 6
            }
            MouseArea {
              id: tap
              anchors.fill: parent
              enabled: !widget.editing
              onClicked: btn.modelData.act === "toggle" ? widget.togglePlay() : widget.order([btn.modelData.act])
            }
          }
        }
      }
      Column {
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        spacing: Style.spacing.sm
        visible: !widget.hasTrack && widget.now.configured !== false
        Pill { text: "󰒝  Aleatorio"; onTapped: widget.start("shuffle", "Aleatorio") }
        Pill { text: "󰒟  Todo al azar"; onTapped: widget.start("random", "Todo al azar") }
      }
    }

    // ---------- tabs
    Row {
      id: tabRow
      anchors.left: parent.left
      anchors.top: topArea.bottom
      anchors.topMargin: Style.spacing.md
      spacing: Style.spacing.sm
      Repeater {
        model: widget.tabs
        delegate: Pill {
          required property var modelData
          text: modelData.label
          active: widget.tab === modelData.key
          onTapped: { widget.tab = modelData.key; albumStrip.positionViewAtBeginning() }
        }
      }
    }

    // ---------- album strip: a tap plays that album
    ListView {
      id: albumStrip
      anchors.left: parent.left
      anchors.right: parent.right
      anchors.top: tabRow.bottom
      anchors.topMargin: Style.spacing.md
      anchors.bottom: parent.bottom
      orientation: ListView.Horizontal
      spacing: Style.spacing.lg
      clip: true
      interactive: !widget.editing
      boundsBehavior: Flickable.StopAtBounds
      model: widget.strip
      readonly property real tile: Math.max(widget.touch, height - Style.font.bodySmall - Style.spacing.xs * 2)
      readonly property real stride: tile + spacing

      // The release (6-dic, «al soltar van fatal»): Qt's own flick (deceleration 1500, up to 2500 px/s) carried a 700 px
      // swipe ~1170 px further for a second and stopped anywhere. Like the home pager, the flick is cancelled and this
      // takes over: under 300 px/s the finger had stopped, so the strip stays where it is; faster, one OutCubic glide of
      // at most a strip's width that starts at the finger's speed and lands on a cover's edge.
      readonly property bool gliding: glide.running
      onFlickStarted: {
        var v = horizontalVelocity
        cancelFlick()
        if (Math.abs(v) < 300) return
        var from = contentX - originX
        var d = Math.max(-width, Math.min(width, v * Math.abs(v) / (2 * 6000)))
        var to = Math.max(0, Math.min(Math.max(0, contentWidth - width), Math.round((from + d) / stride) * stride))
        if (Math.abs(to - from) < 1) return
        glide.from = contentX
        glide.to = originX + to
        glide.duration = Math.max(150, Math.min(450, 3000 * Math.abs(to - from) / Math.abs(v)))
        glide.start()
      }
      onDraggingChanged: if (dragging) glide.stop()
      NumberAnimation { id: glide; target: albumStrip; property: "contentX"; easing.type: Easing.OutCubic }

      Text {
        anchors.centerIn: parent
        visible: albumStrip.count === 0
        textFormat: Text.PlainText
        text: widget.lib.updated ? "Nada todavía en esta lista" : "Cargando álbumes…"
        color: widget.dim
        font.family: Style.font.family
        font.pixelSize: Style.font.body
      }

      delegate: Item {
        id: tileItem
        required property var modelData
        width: albumStrip.tile
        height: albumStrip.height
        readonly property bool starting: !!widget.pending && widget.pending.id === tileItem.modelData.id
        // A tap that stops a glide only stops it.
        property bool stopTap: false

        Cover {
          id: tileCover
          width: parent.width
          height: width
          source: tileItem.modelData.cover || ""
          scale: tileTap.pressed ? 0.94 : 1
          Behavior on scale { NumberAnimation { duration: 90 } }
          Rectangle {
            anchors.fill: parent
            visible: tileItem.starting
            color: Qt.rgba(0, 0, 0, 0.5)
            Text {
              anchors.centerIn: parent
              textFormat: Text.PlainText
              text: "󰐊"
              color: "white"
              font.family: Style.font.family
              font.pixelSize: parent.width * 0.35
            }
          }
        }
        Text {
          anchors.top: tileCover.bottom
          anchors.topMargin: Style.spacing.xs
          width: parent.width
          textFormat: Text.PlainText
          text: tileItem.modelData.name
          color: widget.dim
          font.family: Style.font.family
          font.pixelSize: Style.font.bodySmall
          elide: Text.ElideRight
        }
        MouseArea {
          id: tileTap
          anchors.fill: parent
          enabled: !widget.editing
          onPressed: { tileItem.stopTap = albumStrip.gliding; glide.stop() }
          onClicked: if (!tileItem.stopTap) widget.playAlbum(tileItem.modelData)
        }
      }
    }
  }
}
