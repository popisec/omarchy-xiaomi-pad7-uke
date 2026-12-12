import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import qs.Commons
import qs.Ui
import "Library.js" as Lib

// Library tab root (uke 0.4): segments Albums / Artists / Recent / Downloads, a cover grid for albums, an A-Z list for
// artists and a letter strip for the long lists. The shuffle-pool editing lives behind "Editar". Segment data is fetched
// the first time a segment opens and cached in the service. Nothing here animates or runs timers.
Item {
  id: root

  property var nd: null
  property color foreground: Color.foreground
  property color dim: Qt.darker(foreground, 1.55)
  property string fontFamily: Style.font.family
  readonly property real touch: Style.space(44)

  signal openAlbum(var album)
  signal openArtist(var artist)
  signal releaseFocus()

  property string segment: "albums"       // "albums" | "artists" | "recent" | "offline"
  property string albumSort: "artist"     // "artist" | "name"
  property string recentKind: "recent"    // "recent" (played) | "newest" (added)
  property string query: ""
  property bool editing: false            // shuffle-pool editing
  property bool moreOpen: false

  readonly property bool isArtists: segment === "artists"
  readonly property bool sortable: segment === "albums" || segment === "offline"

  // --- data ------------------------------------------------------------------

  readonly property var baseAlbums: {
    if (!nd) return []
    if (segment === "offline") return nd.offlineAlbums
    if (segment === "recent") return nd.albumLists[recentKind] || []
    return !nd.online && !nd.albums.length ? nd.offlineAlbums : nd.albums
  }
  readonly property var sortedAlbums: sortable ? Lib.sortAlbums(baseAlbums, albumSort) : baseAlbums
  readonly property var albumRows: query ? sortedAlbums.filter(function(a) { return Lib.matches(a, query) }) : sortedAlbums

  readonly property var baseArtists: !nd ? [] : nd.artistsLoaded ? nd.artists : (!nd.online ? Lib.artistsFromAlbums(nd.offlineAlbums) : [])
  readonly property var sortedArtists: isArtists ? Lib.sortBy(baseArtists, "name") : []
  readonly property var artistRows: query ? sortedArtists.filter(function(a) { return Lib.matchesArtist(a, query) }) : sortedArtists

  readonly property int count: isArtists ? artistRows.length : albumRows.length
  readonly property bool busy: !nd ? false : segment === "recent" ? !!nd.listBusy[recentKind] : isArtists ? nd.artistsBusy : segment === "albums" ? nd.loading : false

  // Letter strip: only on the alphabetical lists, and not while filtering.
  readonly property bool stripOn: (isArtists || sortable) && query === "" && count > 12
  readonly property var letterFirst: !stripOn ? ({}) : Lib.letterIndex(isArtists ? sortedArtists : sortedAlbums, isArtists ? "name" : albumSort)

  function ensure() {
    if (!nd) return
    if (isArtists) nd.ensureArtists()
    else if (segment === "recent") nd.ensureAlbumList(recentKind)
  }

  function pick(seg) {
    segment = seg
    if (isArtists) editing = false
    ensure()
  }

  onRecentKindChanged: ensure()
  Component.onCompleted: ensure()
  onSegmentChanged: { grid.positionViewAtBeginning(); artistList.positionViewAtBeginning() }

  function jump(y) {
    var l = Lib.letterAt(y, strip.height)
    if (l === strip.letter) return
    strip.letter = l
    var i = Lib.jumpIndex(letterFirst, l, count)
    if (isArtists) artistList.positionViewAtIndex(i, ListView.Beginning)
    else grid.positionViewAtIndex(i, GridView.Beginning)
  }

  ColumnLayout {
    anchors.fill: parent
    spacing: Style.space(6)

    // --- segments ------------------------------------------------------------

    RowLayout {
      Layout.fillWidth: true
      spacing: Style.space(4)
      Button { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: root.touch; text: "Álbumes"; selected: root.segment === "albums"; foreground: root.foreground; onClicked: root.pick("albums") }
      Button { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: root.touch; text: "Artistas"; selected: root.segment === "artists"; foreground: root.foreground; onClicked: root.pick("artists") }
      Button { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: root.touch; text: "Recientes"; selected: root.segment === "recent"; foreground: root.foreground; onClicked: root.pick("recent") }
      Button { Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.preferredHeight: root.touch; text: "Descargas" + (root.nd && root.nd.offlineAlbums.length ? " " + root.nd.offlineAlbums.length : ""); selected: root.segment === "offline"; foreground: root.foreground; onClicked: root.pick("offline") }
    }

    // --- filter + options ----------------------------------------------------

    RowLayout {
      Layout.fillWidth: true
      spacing: Style.space(6)
      TextField {
        Layout.fillWidth: true
        placeholderText: root.isArtists ? "Filtrar artistas" : "Filtrar álbumes"
        foreground: root.foreground
        onTextChanged: root.query = text
        Keys.onEscapePressed: text ? text = "" : root.releaseFocus()
      }
      PanelActionButton {
        size: root.touch
        iconText: String.fromCodePoint(0xF01D9)     // nf-md-dots_vertical
        tooltipText: "Más opciones"
        foreground: root.foreground
        onClicked: root.moreOpen = !root.moreOpen
      }
    }

    RowLayout {
      Layout.fillWidth: true
      spacing: Style.space(4)
      Button {
        Layout.preferredHeight: root.touch
        text: root.nd && root.nd.picking ? "…" : "Aleatorio"
        iconText: String.fromCodePoint(0xF049D)
        bordered: true
        active: !!root.nd && root.nd.mode === "shuffle"
        foreground: root.foreground
        tooltipText: "Canciones al azar de los álbumes marcados  ( s )"
        onClicked: root.nd.startShuffle()
      }
      Button {
        visible: !root.isArtists
        Layout.preferredHeight: root.touch
        text: "Editar"
        iconText: String.fromCodePoint(0xF0132)     // nf-md-checkbox_marked
        selected: root.editing
        foreground: root.foreground
        tooltipText: "Elegir qué álbumes entran en Aleatorio"
        onClicked: root.editing = !root.editing
      }
      Item { Layout.fillWidth: true }
      Button {
        visible: root.sortable || root.segment === "recent"
        Layout.preferredHeight: root.touch
        text: root.segment === "recent" ? (root.recentKind === "recent" ? "Reproducidos" : "Añadidos") : (root.albumSort === "artist" ? "Por artista" : "Por nombre")
        iconText: String.fromCodePoint(0xF04BA)     // nf-md-sort
        foreground: root.foreground
        tooltipText: "Cambiar orden"
        onClicked: {
          if (root.segment === "recent") root.recentKind = root.recentKind === "recent" ? "newest" : "recent"
          else root.albumSort = root.albumSort === "artist" ? "name" : "artist"
        }
      }
    }

    // Shuffle pool editing.
    RowLayout {
      Layout.fillWidth: true
      visible: root.editing && !root.isArtists
      spacing: Style.space(4)
      Text {
        textFormat: Text.PlainText
        Layout.fillWidth: true
        readonly property int total: root.nd ? root.nd.albums.length : 0
        text: Math.max(0, total - (root.nd ? root.nd.excludedCount : 0)) + "/" + total + " marcados"
        color: root.dim
        font.family: root.fontFamily
        font.pixelSize: Style.font.caption
        elide: Text.ElideRight
      }
      Button { Layout.preferredHeight: root.touch; text: "Todos"; foreground: root.foreground; onClicked: root.nd.selectAll(true) }
      Button { Layout.preferredHeight: root.touch; text: "Ninguno"; foreground: root.foreground; onClicked: root.nd.selectAll(false) }
      Button { Layout.preferredHeight: root.touch; text: "Listo"; bordered: true; foreground: root.foreground; onClicked: root.editing = false }
    }

    // Reload + sign out (two taps).
    RowLayout {
      Layout.fillWidth: true
      visible: root.moreOpen
      spacing: Style.space(4)
      Button {
        Layout.preferredHeight: root.touch
        text: "Recargar"
        iconText: String.fromCodePoint(0xF0450)     // nf-md-refresh
        foreground: root.foreground
        onClicked: { root.nd.reloadLibrary(); root.ensure() }
      }
      Item { Layout.fillWidth: true }
      Button {
        id: signOut
        property bool armed: false
        Timer { id: signOutDisarm; interval: 3000; onTriggered: signOut.armed = false }
        Layout.preferredHeight: root.touch
        text: armed ? "¿Seguro?" : "Cerrar sesión"
        iconText: String.fromCodePoint(0xF0343)     // nf-md-logout
        foreground: root.foreground
        tooltipText: armed ? "Toca otra vez para cerrar sesión" : "Cerrar sesión"
        onClicked: {
          if (!armed) { armed = true; signOutDisarm.restart(); return }
          armed = false; signOutDisarm.stop(); root.moreOpen = false; root.nd.logout()
        }
      }
    }

    Text {
      Layout.fillWidth: true
      visible: root.count === 0
      textFormat: Text.PlainText
      text: root.busy ? "Cargando…"
            : root.segment === "offline" ? "Nada descargado todavía"
            : root.nd && root.nd.error !== "" ? root.nd.error : "Sin resultados"
      color: root.dim
      font.family: root.fontFamily
      font.pixelSize: Style.font.caption
      elide: Text.ElideRight
    }

    // --- content -------------------------------------------------------------

    RowLayout {
      Layout.fillWidth: true
      Layout.fillHeight: true
      spacing: 0

      Item {
        Layout.fillWidth: true
        Layout.fillHeight: true

        // Albums: cover grid, four across (the owner found three too big, 26-oct).
        GridView {
          id: grid
          anchors.fill: parent
          visible: !root.isArtists
          clip: true
          reuseItems: true
          boundsBehavior: Flickable.StopAtBounds
          cacheBuffer: cellHeight
          model: root.isArtists ? [] : root.albumRows
          cellWidth: Math.floor(width / 4)
          cellHeight: cellWidth + Style.space(38)

          delegate: Item {
            id: cell
            required property var modelData
            required property int index
            readonly property bool checked: !!root.nd && !root.nd.excluded[modelData.id]
            width: grid.cellWidth
            height: grid.cellHeight

            CursorSurface {
              anchors.fill: parent
              anchors.margins: Style.space(3)
              foreground: root.foreground

              MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.editing ? root.nd.setSelected(cell.modelData.id, !cell.checked) : root.openAlbum(cell.modelData)
              }

              ColumnLayout {
                anchors.fill: parent
                anchors.margins: Style.space(4)
                spacing: Style.space(2)

                CoverArt {
                  id: cover
                  Layout.alignment: Qt.AlignHCenter
                  size: cell.width - Style.space(14)
                  decode: 160
                  nd: root.nd
                  coverId: cell.modelData.coverArt || ""
                  foreground: root.foreground
                  fontFamily: root.fontFamily

                  // Shuffle-pool check (editing) and "downloaded" badge.
                  Rectangle {
                    visible: root.editing
                    anchors.left: parent.left
                    anchors.top: parent.top
                    anchors.margins: Style.space(4)
                    width: Style.space(30); height: width; radius: width / 2
                    color: Qt.rgba(0, 0, 0, 0.55)
                    Text {
                      anchors.centerIn: parent
                      textFormat: Text.PlainText
                      text: String.fromCodePoint(cell.checked ? 0xF0132 : 0xF0131)
                      color: cell.checked ? Color.accent : "#ffffff"
                      font.family: root.fontFamily
                      font.pixelSize: Style.font.icon
                    }
                  }
                  Rectangle {
                    readonly property bool have: !!root.nd && root.nd.offline[cell.modelData.id] !== undefined
                    visible: have
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: Style.space(4)
                    width: Style.space(24); height: width; radius: width / 2
                    color: Qt.rgba(0, 0, 0, 0.55)
                    Text {
                      anchors.centerIn: parent
                      textFormat: Text.PlainText
                      text: String.fromCodePoint(0xF05E0)     // nf-md-check_circle
                      color: "#ffffff"
                      font.family: root.fontFamily
                      font.pixelSize: Style.font.caption
                    }
                  }
                }
                Text {
                  textFormat: Text.PlainText
                  Layout.fillWidth: true
                  text: cell.modelData.name || ""
                  color: root.foreground
                  font.family: root.fontFamily
                  font.pixelSize: Style.font.caption
                  font.bold: true
                  elide: Text.ElideRight
                }
                Text {
                  textFormat: Text.PlainText
                  Layout.fillWidth: true
                  text: cell.modelData.artist || ""
                  color: root.dim
                  font.family: root.fontFamily
                  font.pixelSize: Style.font.caption
                  elide: Text.ElideRight
                }
              }
            }
          }
        }

        // Artists: A-Z list.
        ListView {
          id: artistList
          anchors.fill: parent
          visible: root.isArtists
          clip: true
          reuseItems: true
          boundsBehavior: Flickable.StopAtBounds
          cacheBuffer: Style.space(300)
          model: root.isArtists ? root.artistRows : []

          delegate: CursorSurface {
            id: arow
            required property var modelData
            width: ListView.view.width
            height: Style.space(56)
            foreground: root.foreground

            MouseArea {
              anchors.fill: parent
              cursorShape: Qt.PointingHandCursor
              onClicked: root.openArtist({ id: arow.modelData.id, name: arow.modelData.name })
            }

            RowLayout {
              anchors.fill: parent
              anchors.leftMargin: Style.space(6)
              anchors.rightMargin: Style.space(8)
              spacing: Style.space(8)
              Text {
                textFormat: Text.PlainText
                Layout.preferredWidth: Style.space(40)
                horizontalAlignment: Text.AlignHCenter
                text: String.fromCodePoint(0xF0803)   // nf-md-account_music
                color: root.dim
                font.family: root.fontFamily
                font.pixelSize: Style.font.icon
              }
              Text {
                textFormat: Text.PlainText
                Layout.fillWidth: true
                text: arow.modelData.name
                color: root.foreground
                font.family: root.fontFamily
                font.pixelSize: Style.font.body
                elide: Text.ElideRight
              }
              Text {
                visible: arow.modelData.albumCount > 0
                textFormat: Text.PlainText
                text: arow.modelData.albumCount + (arow.modelData.albumCount === 1 ? " álbum" : " álbumes")
                color: root.dim
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
              }
            }
          }
        }

        // Letter bubble while dragging the strip.
        Rectangle {
          visible: stripArea.pressed
          anchors.centerIn: parent
          width: Style.space(72); height: width; radius: Style.cornerRadius
          color: Qt.rgba(0, 0, 0, 0.7)
          Text {
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: strip.letter
            color: "#ffffff"
            font.family: root.fontFamily
            font.pixelSize: Style.font.display
            font.bold: true
          }
        }
      }

      // Letter strip: press or drag to jump, no animation.
      Item {
        id: strip
        visible: root.stripOn
        Layout.preferredWidth: Style.space(40)
        Layout.fillHeight: true
        property string letter: ""

        Repeater {
          model: Lib.LETTERS.length
          Text {
            required property int index
            readonly property string l: Lib.LETTERS.charAt(index)
            x: 0
            y: index * strip.height / Lib.LETTERS.length
            width: strip.width
            height: strip.height / Lib.LETTERS.length
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            textFormat: Text.PlainText
            text: l
            color: root.letterFirst[l] !== undefined ? root.foreground : Qt.darker(root.foreground, 2.4)
            font.family: root.fontFamily
            font.pixelSize: Math.max(8, Math.min(Style.font.caption, height - 1))
            font.bold: root.letterFirst[l] !== undefined
          }
        }

        MouseArea {
          id: stripArea
          anchors.fill: parent
          preventStealing: true
          onPressed: function(m) { strip.letter = ""; root.jump(m.y) }
          onPositionChanged: function(m) { root.jump(m.y) }
        }
      }
    }
  }
}
