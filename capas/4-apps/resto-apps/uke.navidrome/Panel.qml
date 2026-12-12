import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import qs.Commons
import qs.Ui
import "Library.js" as Lib

Panel {
  id: root
  moduleName: "uke.navidrome"
  ipcTarget: "uke.navidrome"

  // UKE FORK (22-oct-2026): Omarchy 4.0.6 gives widgets of third-party bars (powerbar, serpbar) a facade without
  // serviceFor, so the panel owns the one Service instance (mpv + Subsonic). No patch to /usr/share/omarchy needed.
  // uke 0.3 (25-oct-2026): queue / library / search tabs, random and radio, offline albums, swipe gestures and a
  // full-screen player (FullPlayer.qml) that lives in this same process and only exists while it is open.
  // uke 0.4 (6-dic-2026): the shell runs Service.qml as this plugin's service (manifest "service"), so music lives
  // without a bar that draws this widget. The panel uses that instance; only where the facade has no serviceFor
  // (serpbar's) does it build its own, after a grace period so that two mpv never share the socket.
  property var shell: null
  readonly property var sharedService: shell && typeof shell.serviceFor === "function" ? shell.serviceFor("uke.navidrome") : null
  property bool fallbackAllowed: false
  Timer { interval: 2500; running: true; onTriggered: root.fallbackAllowed = true }
  Loader {
    id: fallback
    active: root.fallbackAllowed && !root.sharedService
    sourceComponent: Component { Service {} }
  }
  readonly property var nd: sharedService || fallback.item
  readonly property bool configured: !!nd && nd.configured
  readonly property var song: nd ? nd.current : null
  readonly property bool playing: !!song && !nd.paused
  readonly property color foreground: bar ? bar.foreground : Color.foreground
  readonly property color dim: Qt.darker(foreground, 1.55)
  readonly property string fontFamily: bar ? bar.fontFamily : Style.font.family
  readonly property real touch: Style.space(44)            // objetivo tactil minimo

  readonly property string glyph: String.fromCodePoint(0xF075A)       // nf-md-music
  readonly property string playGlyph: String.fromCodePoint(0xF040A)
  readonly property string pauseGlyph: String.fromCodePoint(0xF03E4)

  // The full-screen player belongs to the service (the home widget opens it with `navidrome player`).
  readonly property bool fullOpen: !!nd && nd.fullOpen
  property string tab: "library"        // "queue" | "library" | "search"
  property var libStack: []             // pushed views over the library root
  property var searchStack: []          // pushed views over the search results
  property string searchText: ""

  readonly property var stack: tab === "search" ? searchStack : libStack
  readonly property var view: stack.length ? stack[stack.length - 1] : null

  Binding { when: !!root.nd; target: root.nd; property: "positionWanted"; value: root.opened || root.fullOpen }
  Binding { when: !!root.nd; target: root.nd; property: "positionInterval"; value: root.fullOpen ? 1000 : 2000 }

  function modeName(m) { return m === "radio" ? "Radio" : m === "random" ? "Todo al azar" : m === "shuffle" ? "Aleatorio" : "" }

  readonly property var rows: {
    if (!nd) return []
    var v = view, r = [], i
    if (v && v.type === "album") {
      for (i = 0; i < v.tracks.length; i++) r.push({ kind: "song", data: v.tracks[i], i: i })
      return r
    }
    if (v && v.type === "artist") {
      for (i = 0; i < v.albums.length; i++) r.push({ kind: "album", data: v.albums[i] })
      return r
    }
    if (tab === "search") {
      var res = nd.results
      if (res.artist.length) r.push({ kind: "header", text: "Artistas" })
      for (i = 0; i < res.artist.length; i++) r.push({ kind: "artist", data: res.artist[i] })
      if (res.album.length) r.push({ kind: "header", text: "Álbumes" })
      for (i = 0; i < res.album.length; i++) r.push({ kind: "album", data: res.album[i] })
      if (res.song.length) r.push({ kind: "header", text: "Canciones" })
      for (i = 0; i < res.song.length; i++) r.push({ kind: "song", data: res.song[i], i: i })
      return r
    }
    return r      // the library root is LibraryView, not this list
  }

  function push(v) {
    if (tab === "search") searchStack = searchStack.concat([v])
    else libStack = libStack.concat([v])
  }

  function back() {
    if (tab === "search") searchStack = searchStack.slice(0, -1)
    else libStack = libStack.slice(0, -1)
  }

  // Swaps a view object (so bindings see its loaded data) in whichever stack still holds it.
  function replaceView(v, nv) {
    var at = libStack.indexOf(v)
    if (at >= 0) { var l = libStack.slice(); l[at] = nv; libStack = l; return }
    at = searchStack.indexOf(v)
    if (at >= 0) { var s = searchStack.slice(); s[at] = nv; searchStack = s }
  }

  function openAlbum(album) {
    var v = { type: "album", album: album, tracks: [] }
    push(v)
    nd.songs(album.id, function(list) {
      // Replace the view object so bindings see the tracks.
      root.replaceView(v, { type: "album", album: album, tracks: list })
    })
  }

  function openArtist(artist) {
    var v = { type: "artist", artist: artist, albums: [] }
    push(v)
    nd.artistAlbums(artist.id, function(list) {
      root.replaceView(v, { type: "artist", artist: artist, albums: list })
    })
  }

  function activate(row) {
    if (!row) return
    if (row.kind === "album") openAlbum(row.data)
    else if (row.kind === "artist") openArtist(row.data)
    else if (row.kind === "song") {
      if (view && view.type === "album") nd.play(view.tracks, row.i, "")
      else nd.playNow([row.data])
    }
  }

  function openFull() { if (nd) nd.fullOpen = true; root.close() }

  function connect() { nd.login(serverField.text, userField.text, passField.text) }

  implicitWidth: barRow.implicitWidth
  implicitHeight: button.implicitHeight

  // Standalone Omarchy bar: note + play/pause. Under serpbar this widget is invisible and serpbar draws its pill.
  Row {
    id: barRow
    anchors.fill: parent
    WidgetButton {
      id: button
      bar: root.bar
      dimmed: !root.configured
      text: root.glyph
      tooltipText: "Navidrome"
      onPressed: function(b) {
        if (b === Qt.MiddleButton && root.nd) root.nd.togglePause()
        else root.toggle()
      }
    }
    WidgetButton {
      visible: !!root.song
      bar: root.bar
      text: root.playing ? root.pauseGlyph : root.playGlyph
      onPressed: function(b) { root.nd.togglePause() }
    }
  }

  KeyboardPanel {
    id: panel
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.opened
    focusTarget: !root.configured ? (serverField.text ? passField : serverField) : keys
    contentWidth: panel.fittedContentWidth(Style.space(500))
    contentHeight: root.configured ? panel.fittedContentHeight(Style.space(760)) : panel.fittedContentHeight(login.implicitHeight)

    Item {
      id: keys
      anchors.fill: parent
      focus: true

      Keys.onPressed: function(e) {
        if (!root.configured) {
          if (e.key === Qt.Key_Escape) { root.close(); e.accepted = true }
          return
        }
        var t = e.text
        e.accepted = true
        if (e.key === Qt.Key_Escape) root.view && root.tab !== "queue" ? root.back() : root.close()
        else if (e.key === Qt.Key_Tab || e.key === Qt.Key_Backtab) root.switchPanel(e.key === Qt.Key_Backtab ? -1 : 1)
        else if (t === "/") { root.tab = "search"; searchField.forceActiveFocus() }
        else if (t === "s") root.nd.startShuffle()
        else if (t === "p" || e.key === Qt.Key_Space) root.nd.togglePause()
        else if (t === "n") root.nd.next()
        else if (t === "b") root.nd.previous()
        else if (t === "f") root.openFull()
        else if (t === "r") root.nd.reloadLibrary()
        else e.accepted = false
      }

      // --- sign in ---------------------------------------------------------

      ColumnLayout {
        id: login
        visible: !root.configured
        width: parent.width
        spacing: Style.space(8)

        PanelHero {
          Layout.fillWidth: true
          title: "Navidrome"
          meta: root.nd && root.nd.error ? root.nd.error : "Conecta con tu servidor"
          foreground: root.foreground
          fontFamily: root.fontFamily
          iconComponent: Component {
            Text { textFormat: Text.PlainText; text: root.glyph; color: root.foreground; font.family: root.fontFamily; font.pixelSize: Style.font.display }
          }
        }
        TextField { id: serverField; Layout.fillWidth: true; placeholderText: "https://music.example.com"; text: root.nd ? root.nd.server : ""; foreground: root.foreground; onAccepted: userField.forceActiveFocus(); Keys.onEscapePressed: root.close() }
        TextField { id: userField; Layout.fillWidth: true; placeholderText: "Usuario"; text: root.nd ? root.nd.user : ""; foreground: root.foreground; onAccepted: passField.forceActiveFocus(); Keys.onEscapePressed: root.close() }
        TextField { id: passField; Layout.fillWidth: true; placeholderText: "Contraseña"; password: true; foreground: root.foreground; onAccepted: root.connect(); Keys.onEscapePressed: root.close() }
        Button {
          Layout.alignment: Qt.AlignRight
          text: root.nd && root.nd.loading ? "Conectando…" : "Conectar"
          bordered: true
          foreground: root.foreground
          enabled: serverField.text !== "" && userField.text !== "" && passField.text !== ""
          onClicked: root.connect()
        }
      }

      // --- player ----------------------------------------------------------

      ColumnLayout {
        visible: root.configured
        anchors.fill: parent
        spacing: Style.space(8)

        RowLayout {
          Layout.fillWidth: true
          spacing: Style.space(10)

          SwipeCover {
            size: Style.space(64)
            nd: root.nd
            coverId: root.song ? root.song.coverArt || "" : ""
            foreground: root.foreground
            fontFamily: root.fontFamily
            onTapped: root.openFull()
          }

          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(2)
            Text {
              textFormat: Text.PlainText
              Layout.fillWidth: true
              text: root.song ? root.song.title : (root.nd && root.nd.error ? root.nd.error : "Nada sonando")
              color: root.foreground
              font.family: root.fontFamily
              font.pixelSize: Style.font.title
              font.bold: true
              elide: Text.ElideRight
            }
            Text {
              textFormat: Text.PlainText
              Layout.fillWidth: true
              text: root.song ? root.song.artist + " · " + root.song.album + (root.nd.mode ? " · " + root.modeName(root.nd.mode) : "")
                              : "Elige un álbum, busca o pon algo al azar"
              color: root.dim
              font.family: root.fontFamily
              font.pixelSize: Style.font.caption
              elide: Text.ElideRight
            }
          }

          PanelActionButton { size: root.touch; iconText: String.fromCodePoint(0xF04AE); foreground: root.foreground; enabled: !!root.song; onClicked: root.nd.previous() }
          PanelActionButton { size: root.touch; iconText: root.playing ? root.pauseGlyph : root.playGlyph; foreground: root.foreground; enabled: !!root.song; onClicked: root.nd.togglePause() }
          PanelActionButton { size: root.touch; iconText: String.fromCodePoint(0xF04AD); foreground: root.foreground; enabled: !!root.song; onClicked: root.nd.next() }
        }

        RowLayout {
          Layout.fillWidth: true
          visible: !!root.song
          spacing: Style.space(8)
          Text { textFormat: Text.PlainText; text: Lib.clock(root.nd ? root.nd.position : 0); color: root.dim; font.family: root.fontFamily; font.pixelSize: Style.font.caption }
          PanelSlider {
            Layout.fillWidth: true
            bar: root.bar
            minimum: 0
            maximum: Math.max(1, root.nd ? root.nd.duration : 1)
            step: 1
            value: root.nd ? root.nd.position : 0
            onReleased: function(v) { root.nd.seek(v) }
          }
          Text { textFormat: Text.PlainText; text: Lib.clock(root.nd ? root.nd.duration : 0); color: root.dim; font.family: root.fontFamily; font.pixelSize: Style.font.caption }
        }

        // --- tabs ----------------------------------------------------------

        RowLayout {
          Layout.fillWidth: true
          spacing: Style.space(4)
          Button { text: "Cola" + (root.nd && root.nd.queue.length ? " " + root.nd.queue.length : ""); iconText: String.fromCodePoint(0xF0279); selected: root.tab === "queue"; foreground: root.foreground; onClicked: root.tab = "queue" }
          Button { text: "Biblioteca"; iconText: String.fromCodePoint(0xF0025); selected: root.tab === "library"; foreground: root.foreground; onClicked: { if (root.tab === "library") root.libStack = []; root.tab = "library" } }
          Button { text: "Buscar"; iconText: String.fromCodePoint(0xF0349); selected: root.tab === "search"; foreground: root.foreground; onClicked: { if (root.tab === "search") root.searchStack = []; root.tab = "search"; searchField.forceActiveFocus() } }
          Item { Layout.fillWidth: true }
          Text {
            visible: !!root.nd && !root.nd.online
            textFormat: Text.PlainText
            text: String.fromCodePoint(0xF05AA)   // nf-md-wifi_off
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Style.font.icon
          }
          PanelActionButton { size: root.touch; iconText: String.fromCodePoint(0xF0293); tooltipText: "Pantalla completa  ( f )"; foreground: root.foreground; onClicked: root.openFull() }
        }

        PanelSeparator { Layout.fillWidth: true; foreground: root.foreground }

        // --- queue tab -------------------------------------------------------

        RowLayout {
          Layout.fillWidth: true
          visible: root.tab === "queue"
          spacing: Style.space(4)
          Button { text: "Todo al azar"; iconText: String.fromCodePoint(0xF049F); bordered: true; active: !!root.nd && root.nd.mode === "random"; foreground: root.foreground; onClicked: root.nd.startRandom() }
          Button { text: root.nd && root.nd.picking ? "…" : "Radio"; iconText: String.fromCodePoint(0xF0439); bordered: true; active: !!root.nd && root.nd.mode === "radio"; enabled: !!root.song; foreground: root.foreground; tooltipText: "Canciones parecidas a la que suena"; onClicked: root.nd.startRadio(null) }
          Item { Layout.fillWidth: true }
          Button {
            id: clearBtn
            property bool armed: false
            Timer { id: clearDisarm; interval: 3000; onTriggered: clearBtn.armed = false }
            text: armed ? "¿Vaciar?" : "Vaciar"
            iconText: String.fromCodePoint(0xF0413)
            enabled: !!root.nd && root.nd.queue.length > 1
            foreground: root.foreground
            onClicked: {
              if (!armed) { armed = true; clearDisarm.restart(); return }
              armed = false; clearDisarm.stop(); root.nd.clearUpcoming()
            }
          }
        }

        QueueList {
          Layout.fillWidth: true
          Layout.fillHeight: true
          visible: root.tab === "queue"
          nd: root.nd
          foreground: root.foreground
          fontFamily: root.fontFamily
        }

        // --- library / search headers -----------------------------------------

        LibraryView {
          id: library
          Layout.fillWidth: true
          Layout.fillHeight: true
          visible: root.tab === "library" && !root.view
          nd: root.nd
          foreground: root.foreground
          dim: root.dim
          fontFamily: root.fontFamily
          onOpenAlbum: function(album) { root.openAlbum(album) }
          onOpenArtist: function(artist) { root.openArtist(artist) }
          onReleaseFocus: keys.forceActiveFocus()
        }

        RowLayout {
          Layout.fillWidth: true
          visible: root.tab === "search" && !root.view
          spacing: Style.space(6)
          TextField {
            id: searchField
            Layout.fillWidth: true
            placeholderText: "Artistas, álbumes, canciones"
            foreground: root.foreground
            onTextChanged: { root.searchText = text; searchDebounce.restart() }
            Keys.onReturnPressed: { searchDebounce.stop(); root.nd.search(text); keys.forceActiveFocus() }
            Keys.onEnterPressed: { searchDebounce.stop(); root.nd.search(text); keys.forceActiveFocus() }
            Keys.onEscapePressed: text ? text = "" : keys.forceActiveFocus()
            Timer { id: searchDebounce; interval: 300; onTriggered: root.nd.search(searchField.text) }
          }
        }

        // Header of a pushed view (album or artist).
        RowLayout {
          Layout.fillWidth: true
          visible: root.tab !== "queue" && !!root.view
          spacing: Style.space(8)

          PanelActionButton { size: root.touch; iconText: String.fromCodePoint(0xF004D); tooltipText: "Atrás  ( Esc )"; foreground: root.foreground; onClicked: root.back() }
          CoverArt {
            visible: !!root.view && root.view.type === "album"
            size: Style.space(48)
            nd: root.nd
            coverId: root.view && root.view.album ? root.view.album.coverArt || "" : ""
            foreground: root.foreground
            fontFamily: root.fontFamily
          }
          ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            Text {
              textFormat: Text.PlainText
              Layout.fillWidth: true
              text: !root.view ? "" : root.view.type === "album" ? root.view.album.name : root.view.artist.name
              color: root.foreground
              font.family: root.fontFamily
              font.pixelSize: Style.font.subtitle
              font.bold: true
              elide: Text.ElideRight
            }
            Text {
              textFormat: Text.PlainText
              Layout.fillWidth: true
              text: !root.view ? "" : root.view.type === "album"
                    ? root.view.album.artist + (root.view.album.year ? " · " + root.view.album.year : "")
                    : root.view.albums.length + " álbumes"
              color: root.dim
              font.family: root.fontFamily
              font.pixelSize: Style.font.caption
              elide: Text.ElideRight
            }
          }
        }

        RowLayout {
          id: albumActions
          Layout.fillWidth: true
          visible: root.tab !== "queue" && !!root.view
          spacing: Style.space(4)
          readonly property bool isAlbum: !!root.view && root.view.type === "album"
          readonly property string albumId: isAlbum ? root.view.album.id : ""

          Button { visible: albumActions.isAlbum; text: "Reproducir"; iconText: root.playGlyph; bordered: true; foreground: root.foreground; enabled: !!(root.view && root.view.tracks && root.view.tracks.length > 0); onClicked: root.nd.play(root.view.tracks, 0, "") }
          Button { visible: albumActions.isAlbum; iconText: String.fromCodePoint(0xF049D); tooltipText: "Álbum al azar"; foreground: root.foreground; onClicked: root.nd.playAlbumShuffled(albumActions.albumId) }
          Button { visible: albumActions.isAlbum; iconText: String.fromCodePoint(0xF0412); tooltipText: "Añadir a la cola"; foreground: root.foreground; onClicked: root.nd.addToQueue(root.view.tracks) }
          Button { visible: !albumActions.isAlbum; text: root.nd && root.nd.picking ? "…" : "Radio del artista"; iconText: String.fromCodePoint(0xF0439); bordered: true; foreground: root.foreground; onClicked: root.nd.startArtistRadio(root.view.artist) }
          Item { Layout.fillWidth: true }
          Button {
            id: dlBtn
            visible: albumActions.isAlbum
            readonly property bool have: !!root.nd && root.nd.offline[albumActions.albumId] !== undefined
            readonly property bool busy: !!root.nd && root.nd.dlCurrent === albumActions.albumId
            readonly property bool queued: !!root.nd && root.nd.dlQueue.indexOf(albumActions.albumId) !== -1
            property bool armed: false
            Timer { id: dlDisarm; interval: 3000; onTriggered: dlBtn.armed = false }
            text: have ? (armed ? "¿Borrar?" : "Descargado") : busy ? root.nd.dlDone + "/" + (root.nd.dlTotal || "…") : queued ? "En espera" : "Descargar"
            iconText: String.fromCodePoint(have ? 0xF05E0 : 0xF01DA)
            bordered: true
            foreground: root.foreground
            onClicked: {
              if (!have) { root.nd.download(albumActions.albumId); return }
              if (!armed) { armed = true; dlDisarm.restart(); return }
              armed = false; dlDisarm.stop(); root.nd.removeDownload(albumActions.albumId)
            }
          }
        }

        Text {
          Layout.fillWidth: true
          visible: root.tab !== "queue" && !!root.nd && (root.nd.dlError !== "" || (root.tab === "search" && !root.view && (root.nd.searching || root.rows.length === 0)))
          textFormat: Text.PlainText
          text: root.nd.dlError !== "" ? "Descarga: " + root.nd.dlError
                : root.nd.searching ? "Buscando…"
                : root.searchText.trim().length < 2 ? "Escribe al menos 2 letras" : "Sin resultados"
          color: root.dim
          font.family: root.fontFamily
          font.pixelSize: Style.font.caption
          elide: Text.ElideRight
        }

        // --- library / search list -------------------------------------------

        ListView {
          id: list
          Layout.fillWidth: true
          Layout.fillHeight: true
          visible: root.tab === "search" || (root.tab === "library" && !!root.view)
          clip: true
          reuseItems: true
          boundsBehavior: Flickable.StopAtBounds
          model: root.rows
          ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
          // Back to the top when the view changes, not on every model refresh (e.g. a download finishing).
          Connections { target: root; function onViewChanged() { list.positionViewAtBeginning() } function onTabChanged() { list.positionViewAtBeginning() } }

          delegate: CursorSurface {
            id: row
            required property var modelData
            required property int index
            readonly property string kind: modelData.kind
            readonly property var d: modelData.data || ({})
            readonly property bool isPlaying: kind === "song" && !!root.song && root.song.id === d.id

            width: ListView.view.width
            height: kind === "header" ? Style.space(34) : Style.space(56)
            foreground: root.foreground
            current: isPlaying

            MouseArea {
              anchors.fill: parent
              enabled: row.kind !== "header"
              cursorShape: Qt.PointingHandCursor
              onClicked: root.activate(row.modelData)
            }

            Text {
              visible: row.kind === "header"
              anchors.left: parent.left
              anchors.leftMargin: Style.space(8)
              anchors.bottom: parent.bottom
              anchors.bottomMargin: Style.space(4)
              textFormat: Text.PlainText
              text: row.modelData.text || ""
              color: root.dim
              font.family: root.fontFamily
              font.pixelSize: Style.font.caption
              font.bold: true
            }

            RowLayout {
              visible: row.kind !== "header"
              anchors.fill: parent
              anchors.leftMargin: Style.space(6)
              anchors.rightMargin: Style.space(4)
              spacing: Style.space(8)

              Text {
                visible: row.kind === "song" && !!root.view && root.view.type === "album"
                textFormat: Text.PlainText
                Layout.preferredWidth: Style.space(28)
                horizontalAlignment: Text.AlignHCenter
                text: row.d.track || (row.modelData.i + 1)
                color: root.dim
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
              }

              Text {
                visible: row.kind === "artist"
                textFormat: Text.PlainText
                Layout.preferredWidth: Style.space(40)
                horizontalAlignment: Text.AlignHCenter
                text: String.fromCodePoint(0xF0803)   // nf-md-account_music
                color: root.dim
                font.family: root.fontFamily
                font.pixelSize: Style.font.icon
              }

              CoverArt {
                visible: row.kind === "album" || (row.kind === "song" && !(root.view && root.view.type === "album"))
                size: Style.space(40)
                decode: 96
                nd: root.nd
                coverId: visible ? row.d.coverArt || "" : ""
                foreground: root.foreground
                fontFamily: root.fontFamily
              }

              ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text {
                  textFormat: Text.PlainText
                  Layout.fillWidth: true
                  text: row.kind === "song" ? row.d.title || "" : row.d.name || ""
                  color: root.foreground
                  font.family: root.fontFamily
                  font.pixelSize: Style.font.body
                  font.bold: row.isPlaying
                  elide: Text.ElideRight
                }
                Text {
                  textFormat: Text.PlainText
                  Layout.fillWidth: true
                  visible: text !== ""
                  text: row.kind === "artist" ? (row.d.albumCount ? row.d.albumCount + " álbumes" : "")
                        : row.kind === "album" ? (row.d.artist || "") + (row.d.year ? " · " + row.d.year : "")
                        : (row.d.artist || "") + (root.view && root.view.type === "album" ? "" : " · " + (row.d.album || ""))
                  color: root.dim
                  font.family: root.fontFamily
                  font.pixelSize: Style.font.caption
                  elide: Text.ElideRight
                }
              }

              Text {
                visible: row.kind === "album" && !!root.nd && (root.nd.offline[row.d.id] !== undefined || root.nd.dlCurrent === row.d.id)
                textFormat: Text.PlainText
                text: String.fromCodePoint(root.nd && root.nd.offline[row.d.id] !== undefined ? 0xF05E0 : 0xF01DA)
                color: root.dim
                font.family: root.fontFamily
                font.pixelSize: Style.font.icon
              }

              Text {
                visible: row.kind !== "artist"
                textFormat: Text.PlainText
                text: row.kind === "album" ? (row.d.songCount || "") : Lib.clock(row.d.duration)
                color: root.dim
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
              }

              PanelActionButton {
                visible: row.kind === "song"
                size: root.touch
                iconText: String.fromCodePoint(0xF0411)    // nf-md-playlist_play: a continuacion
                tooltipText: "Reproducir a continuación"
                foreground: root.foreground
                onClicked: root.nd.playNext([row.d])
              }
              PanelActionButton {
                visible: row.kind === "song"
                size: root.touch
                iconText: String.fromCodePoint(0xF0412)    // nf-md-playlist_plus: al final
                tooltipText: "Añadir al final de la cola"
                foreground: root.foreground
                onClicked: root.nd.addToQueue([row.d])
              }
            }
          }
        }
      }
    }
  }
}
