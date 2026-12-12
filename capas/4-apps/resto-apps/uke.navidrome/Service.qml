import QtQuick
import Quickshell
import Quickshell.Io
import "Library.js" as Lib
import "CoverQueue.js" as CoverQueue

// Talks Subsonic to the server and drives one headless mpv over its JSON IPC socket. The panel owns the
// only instance (uke fork: no shell service, see Panel.qml). mpv-mpris, if mpv loads it, exposes playback
// to media keys for free.
//
// uke 0.3 (25-oct-2026): queue editing, search3, random/radio modes, offline albums (nd-dl.py) and no
// time-pos observation: mpv sent a property-change per audio chunk even with the panel closed; now the
// position is polled once a second only while a view that shows it is visible (positionWanted).
//
// uke 0.4 (6-dic-2026): also a shell service (manifest kinds "service"), so it lives without a bar that draws the
// widget (omamobile.bar does not). The panel takes it with shell.serviceFor() and only builds its own Service when
// that is missing (serpbar's facade). It publishes the playing state to $XDG_RUNTIME_DIR/uke-navidrome/now.json for
// the home-screen widget (another plugin cannot reach this object) and owns the full-screen player.
Item {
  id: root

  property var shell: null

  readonly property string configPath: Quickshell.env("HOME") + "/.config/omarchy/navidrome.json"
  readonly property string socketPath: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/uke-navidrome-mpv.sock"
  readonly property string helper: String(Qt.resolvedUrl("nd-dl.py")).replace(/^file:\/\//, "")

  // Only the salted token is stored, never the password (Subsonic token auth).
  property string server: ""
  property string user: ""
  property string salt: ""
  property string token: ""
  readonly property bool configured: server !== "" && token !== ""
  property bool online: true       // last request reached the server

  property var albums: []          // [{id, name, artist, artistId, year, songCount, coverArt}]
  property var excluded: ({})      // albumId -> true; everything else is in the shuffle pool
  property int excludedCount: 0
  property var albumSongs: ({})    // albumId -> songs, fetched on demand
  property bool loading: false
  property string error: ""

  // --- library segments (lazy, cached until reloadLibrary) -------------------
  property var albumLists: ({})    // getAlbumList2 type ("recent" | "newest") -> [album]; absent until loaded
  property var listBusy: ({})      // type -> true while a request is in flight
  property var artists: []         // getArtists, flattened [{id, name, albumCount, coverArt}]
  property bool artistsLoaded: false
  property bool artistsBusy: false
  property int libEpoch: 0         // bumped on reload/logout: answers from an older epoch are dropped

  // --- offline -------------------------------------------------------------
  property var offline: ({})       // albumId -> album.json (songs carry "path", album carries "cover")
  property var offlineAlbums: []   // same, as a list sorted like the library
  property var localSong: ({})     // songId -> file path
  property var localCover: ({})    // coverArt id -> file path
  property var dlQueue: []         // album ids waiting
  property string dlCurrent: ""
  property int dlDone: 0
  property int dlTotal: 0
  property string dlError: ""

  // --- playback ------------------------------------------------------------
  // queue mirrors mpv's playlist index for index. Each entry is a song plus a unique _qid, so the
  // same song can be queued twice and index shifts (remove/move) are told apart from track changes.
  property var queue: []
  property int index: -1
  readonly property var current: index >= 0 && index < queue.length ? queue[index] : null
  property int qidSeq: 0
  property int currentQid: -1
  property int nextInsert: 0       // "play next" keeps several adds in the order they were made
  property bool paused: false
  property real position: 0
  property real duration: 0
  property string mode: ""         // "" | "shuffle" (checked albums) | "random" (whole library) | "radio"
  property var radioSeed: null     // song the radio grows from
  property var recent: []
  property bool picking: false
  property bool positionWanted: false   // set by visible views; drives the position poll
  // Each repaint of the open panel costs ~58 ms of CPU on uke (measured 26-oct: 6.7 % playing vs 0.9 % paused with a
  // 1 s poll), so the panel polls every 2 s and only the full-screen player every second.
  property int positionInterval: 2000

  // --- search --------------------------------------------------------------
  property var results: ({ artist: [], album: [], song: [] })
  property string resultsQuery: ""
  property int searchSerial: 0
  property bool searching: false

  // --- Subsonic ------------------------------------------------------------

  function url(method, params) {
    var q = "u=" + encodeURIComponent(user) + "&t=" + token + "&s=" + salt + "&v=1.16.1&c=uke-navidrome&f=json"
    for (var k in params) q += "&" + k + "=" + encodeURIComponent(params[k])
    return server + "/rest/" + method + "?" + q
  }

  // Covers come from the disk cache (~/.cache/uke-navidrome/covers/<200|640>/<id>.img). A miss returns "" (the note
  // placeholder) and queues the fetch; when nd-dl.py has it, diskCover changes and the binding picks up the file. One
  // download per cover, instead of one per shell start at ~1.7 s each over Tailscale.
  readonly property string coverDir: Quickshell.env("HOME") + "/.cache/uke-navidrome/covers"
  property var diskCover: ({})        // "<size>/<id>" -> true
  property bool coverListDone: false
  property var coverArrived: []       // keys from the running fetch, applied in batches

  function coverUrl(id, size) {
    if (!id) return ""
    if (localCover[id]) return "file://" + localCover[id]
    var key = (size > 200 ? "640/" : "200/") + id
    if (diskCover[key]) return "file://" + coverDir + "/" + key + ".img"
    if (!coverListDone || !configured) return ""
    if (!/^[A-Za-z0-9_-]{1,96}$/.test(id)) return url("getCoverArt", { id: id, size: size })
    if (CoverQueue.want(key)) coverFlush.restart()
    return ""
  }

  function fetchCovers() {
    if (coverProc.running || !CoverQueue.hasPending() || !online) return
    coverProc.command = ["python3", "-I", helper, "covers"].concat(CoverQueue.take(40))
    coverProc.running = true
  }

  function applyCovers() {
    if (!coverArrived.length) return
    var d = Object.assign({}, diskCover)
    for (var i = 0; i < coverArrived.length; i++) d[coverArrived[i]] = true
    coverArrived = []
    diskCover = d
  }

  onOnlineChanged: { if (online) fetchCovers(); nowSoon() }

  // Gathers the requests of one layout pass (a screenful of covers) into one nd-dl.py run.
  Timer { id: coverFlush; interval: 150; onTriggered: root.fetchCovers() }
  // Repaints the grid at most every 400 ms while covers arrive, not once per cover.
  Timer { id: coverApply; interval: 400; onTriggered: root.applyCovers() }

  Process {
    id: coverProc
    stdout: SplitParser {
      onRead: function(line) {
        var p = line.split(" ")
        if (p[0] === "OK") { root.coverArrived.push(p[1]); if (!coverApply.running) coverApply.start() }
        else if (p[0] === "FAIL") { CoverQueue.forget(p[1]); coverRetry.restart() }
      }
    }
    onExited: { root.applyCovers(); root.fetchCovers() }
  }

  Process {
    id: coverListProc
    property var keys: ({})
    command: ["python3", "-I", root.helper, "coverlist"]
    stdout: SplitParser { onRead: function(line) { if (line) coverListProc.keys[line] = true } }
    onExited: { root.diskCover = coverListProc.keys; root.coverListDone = true }
  }

  function api(method, params, done) {
    var xhr = new XMLHttpRequest()
    xhr.onreadystatechange = function() {
      if (xhr.readyState !== XMLHttpRequest.DONE) return
      var r = null
      try { r = JSON.parse(xhr.responseText)["subsonic-response"] } catch (e) {}
      if (r && r.status === "ok") {
        root.error = ""
        root.online = true
        done(r)
      } else {
        if (!r) root.online = false
        root.error = r && r.error ? r.error.message : "Sin conexión con el servidor"
        done(null)
      }
    }
    xhr.open("GET", url(method, params))
    xhr.timeout = 12000
    xhr.send()
  }

  function login(server, user, password) {
    server = server.trim().replace(/\/+$/, "")
    if (!/^https?:\/\//.test(server)) server = "https://" + server
    root.server = server
    root.user = user.trim()
    root.salt = Math.random().toString(36).slice(2, 12)
    // The token only becomes "configured" once the server accepts it (the form stays up, mpv stays off).
    var pending = Qt.md5(password + root.salt)
    loading = true
    var xhr = new XMLHttpRequest()
    xhr.onreadystatechange = function() {
      if (xhr.readyState !== XMLHttpRequest.DONE) return
      var r = null
      try { r = JSON.parse(xhr.responseText)["subsonic-response"] } catch (e) {}
      root.loading = false
      if (!r || r.status !== "ok") { root.error = r && r.error ? r.error.message : "Sin conexión con el servidor"; return }
      root.error = ""
      root.token = pending
      root.save()
      root.resetLibraryCache()
      root.loadAlbums()
    }
    xhr.open("GET", server + "/rest/ping?u=" + encodeURIComponent(root.user) + "&t=" + pending + "&s=" + root.salt + "&v=1.16.1&c=uke-navidrome&f=json")
    xhr.timeout = 12000
    xhr.send()
  }

  function logout() {
    stop()
    token = ""
    albums = []
    albumSongs = {}
    resetLibraryCache()
    save()
  }

  function slimAlbum(a) {
    return { id: a.id, name: a.name || "", artist: a.artist || "", artistId: a.artistId || "", year: a.year || 0, songCount: a.songCount || 0, coverArt: a.coverArt || "" }
  }

  function loadAlbums() {
    if (!configured) return
    loading = true
    var acc = []
    var page = function(offset) {
      api("getAlbumList2", { type: "alphabeticalByArtist", size: 500, offset: offset }, function(r) {
        if (!r) { loading = false; return }
        var list = (r.albumList2 && r.albumList2.album) || []
        for (var i = 0; i < list.length; i++) acc.push(slimAlbum(list[i]))
        if (list.length === 500) page(offset + 500)
        else { albums = acc; loading = false }
      })
    }
    page(0)
  }

  function resetLibraryCache() {
    libEpoch++
    albumLists = {}
    listBusy = {}
    artists = []
    artistsLoaded = false
    artistsBusy = false
  }

  function reloadLibrary() {
    resetLibraryCache()
    loadAlbums()
  }

  // Recently played / newly added albums, fetched once per type.
  function ensureAlbumList(type) {
    if (!configured || albumLists[type] || listBusy[type]) return
    var epoch = libEpoch
    listBusy = Object.assign({}, listBusy, { [type]: true })
    api("getAlbumList2", { type: type, size: 90 }, function(r) {
      if (epoch !== root.libEpoch) return
      var b = Object.assign({}, root.listBusy)
      delete b[type]
      root.listBusy = b
      if (!r) return      // not cached: the next visit retries
      root.albumLists = Object.assign({}, root.albumLists, { [type]: ((r.albumList2 && r.albumList2.album) || []).map(root.slimAlbum) })
    })
  }

  function ensureArtists() {
    if (!configured || artistsLoaded || artistsBusy) return
    var epoch = libEpoch
    artistsBusy = true
    api("getArtists", {}, function(r) {
      if (epoch !== root.libEpoch) return
      root.artistsBusy = false
      if (!r) return
      root.artists = Lib.slimArtists(r)
      root.artistsLoaded = true
    })
  }

  function songs(albumId, done) {
    if (albumSongs[albumId]) return done(albumSongs[albumId])
    if (offline[albumId]) return done(offline[albumId].song || [])
    api("getAlbum", { id: albumId }, function(r) {
      if (!r) return done([])
      albumSongs[albumId] = r.album.song || []
      done(albumSongs[albumId])
    })
  }

  function artistAlbums(artistId, done) {
    api("getArtist", { id: artistId }, function(r) {
      if (r) return done(((r.artist && r.artist.album) || []).map(slimAlbum))
      done(offlineAlbums.filter(function(a) { return a.artistId === artistId }))
    })
  }

  function search(query) {
    query = (query || "").trim()
    var serial = ++searchSerial
    if (query.length < 2) { results = { artist: [], album: [], song: [] }; resultsQuery = ""; searching = false; return }
    searching = true
    api("search3", { query: query, artistCount: 8, albumCount: 20, songCount: 40 }, function(r) {
      if (serial !== root.searchSerial) return     // a newer keystroke won
      root.searching = false
      root.resultsQuery = query
      if (!r) { root.results = Lib.searchOffline(root.offlineAlbums, query); return }
      var s = r.searchResult3 || {}
      root.results = { artist: s.artist || [], album: (s.album || []).map(root.slimAlbum), song: s.song || [] }
    })
  }

  // --- shuffle pool (checked albums) ----------------------------------------

  function isSelected(albumId) { return !excluded[albumId] }

  function setSelected(albumId, on) {
    var next = Object.assign({}, excluded)
    if (on) delete next[albumId]
    else next[albumId] = true
    setExcluded(next)
  }

  function selectAll(on) {
    var next = {}
    if (!on) for (var i = 0; i < albums.length; i++) next[albums[i].id] = true
    setExcluded(next)
  }

  function setExcluded(next) {
    excluded = next
    excludedCount = Object.keys(next).length
    saveTimer.restart()
  }

  // Draws one song uniformly from the selected albums, avoiding recent repeats.
  function pickRandom(done, attempt) {
    attempt = attempt || 0
    var pool = online ? albums : offlineAlbums
    var album = Lib.pickAlbum(pool, excluded, Math.random())
    if (!album) return done(null)
    songs(album.id, function(list) {
      if (!list.length) return attempt < 10 ? pickRandom(done, attempt + 1) : done(null)
      var song = list[Math.floor(Math.random() * list.length)]
      if (recent.indexOf(song.id) !== -1 && attempt < 10) return pickRandom(done, attempt + 1)
      done(song)
    })
  }

  function startShuffle() {
    if (picking) return
    picking = true
    pickRandom(function(song) {
      picking = false
      if (song) play([song], 0, "shuffle")
    })
  }

  // Whole library at random (getRandomSongs); offline, random songs from the downloads.
  function randomSongs(count, done) {
    if (!online && offlineAlbums.length) {
      var all = []
      for (var i = 0; i < offlineAlbums.length; i++) all = all.concat(offlineAlbums[i].song || [])
      return done(Lib.shuffled(all).slice(0, count))
    }
    api("getRandomSongs", { size: count }, function(r) { done(r && r.randomSongs ? r.randomSongs.song || [] : []) })
  }

  function startRandom() {
    randomSongs(40, function(list) { if (list.length) play(list, 0, "random") })
  }

  // Radio from a song: similar songs (needs Last.fm on the server), else the artist's top songs, else
  // random. The seed plays first.
  function radioFor(song, done) {
    var take = function(list) { return Lib.shuffled(Lib.dedupe(list, [song.id].concat(root.recent))) }
    api("getSimilarSongs", { id: song.id, count: 40 }, function(r) {
      var sim = r && r.similarSongs ? r.similarSongs.song || [] : []
      if (sim.length >= 5) return done(take(sim))
      api("getTopSongs", { artist: song.artist || "", count: 40 }, function(t) {
        var top = t && t.topSongs ? t.topSongs.song || [] : []
        if (top.length + sim.length >= 5) return done(take(sim.concat(top)))
        root.randomSongs(30, function(rnd) { done(take(sim.concat(top, rnd))) })
      })
    })
  }

  function startRadio(song) {
    song = song || current
    if (!song || picking) return
    picking = true
    radioFor(song, function(list) {
      root.picking = false
      root.radioSeed = song
      // Still on the seed: keep it playing and replace what comes after it.
      if (root.current && root.current.id === song.id && list.length) {
        root.clearUpcoming()
        root.mode = "radio"
        root.addToQueue(list)
      } else root.play([song].concat(list), 0, "radio")
    })
  }

  function startArtistRadio(artist) {
    if (!artist || picking) return
    picking = true
    api("getTopSongs", { artist: artist.name || "", count: 50 }, function(t) {
      var top = t && t.topSongs ? t.topSongs.song || [] : []
      var go = function(list) {
        root.picking = false
        if (!list.length) return
        root.radioSeed = list[0]
        root.play(list, 0, "radio")
      }
      if (top.length >= 5) return go(Lib.shuffled(top))
      // No Last.fm: every song of the artist's albums, shuffled.
      root.artistAlbums(artist.id, function(als) {
        var acc = [], left = als.length
        if (!left) return go([])
        for (var i = 0; i < als.length; i++) root.songs(als[i].id, function(list) {
          acc = acc.concat(list)
          if (--left === 0) go(Lib.shuffled(acc))
        })
      })
    })
  }

  // Keeps endless modes topped up: called on every track change.
  function refill() {
    if (!mode || picking || index < queue.length - 2) return
    picking = true
    var add = function(list) {
      root.picking = false
      list = Lib.dedupe(list, root.recent.concat(root.queue.map(function(s) { return s.id })))
      if (list.length) root.addToQueue(list)
    }
    if (mode === "shuffle") {
      var seen = recent.concat(queue.map(function(s) { return s.id }))
      var tries = 0
      var one = function(song) {
        if (song && seen.indexOf(song.id) === -1) return add([song])
        if (++tries < 6) return root.pickRandom(one)
        root.picking = false        // tiny pool: a repeat beats silence
        if (song) root.addToQueue([song])
      }
      pickRandom(one)
    }
    else if (mode === "random") randomSongs(30, add)
    else if (mode === "radio") radioFor(current || radioSeed, add)
    else picking = false
  }

  // --- playback ------------------------------------------------------------

  // Opus 128 kbit/s: the tablet reaches the server at ~50 kB/s over Tailscale (measured 26-oct), too little for the
  // original FLAC (10 s to start, 3 s of buffer). Downloaded songs play from disk.
  function source(song) { return localSong[song.id] || url("stream", { id: song.id, format: "opus", maxBitRate: 128, estimateContentLength: true }) }

  function mpv(args, requestId) {
    if (!ipc.connected) return false
    var cmd = { command: args }
    if (requestId) cmd.request_id = requestId
    ipc.write(JSON.stringify(cmd) + "\n")
    ipc.flush()
    return true
  }

  // Queue edits change our mirror at once, but mpv's playlist-pos events for the intermediate states arrive
  // later and would point into the edited array. So while edits are in flight those events are ignored, and
  // each edit ends by asking mpv where it is (request 9, answered after the edit's own commands).
  property int pendingEdits: 0
  function syncPos() {
    pendingEdits += 1
    mpv(["get_property", "playlist-pos"], 9)
  }

  function entries(list) {
    var r = []
    for (var i = 0; i < list.length; i++) r.push(Object.assign({}, list[i], { _qid: ++qidSeq }))
    return r
  }

  function play(list, start, newMode) {
    if (!list.length || !ipc.connected) return
    mode = newMode || ""
    if (mode !== "radio") radioSeed = null
    queue = entries(list)
    nextInsert = 0
    currentQid = -1
    index = Math.min(start || 0, queue.length - 1)   // so `current` is right before mpv's answer arrives
    for (var i = 0; i < queue.length; i++) mpv(["loadfile", source(queue[i]), i === 0 ? "replace" : "append"])
    if (start) mpv(["set_property", "playlist-pos", start])
    mpv(["set_property", "pause", false])
    syncPos()     // replace while on entry 0 emits no playlist-pos change
  }

  function playAlbum(albumId, start) {
    songs(albumId, function(list) { play(list, start || 0, "") })
  }

  function playAlbumShuffled(albumId) {
    songs(albumId, function(list) { play(Lib.shuffled(list), 0, "") })
  }

  // Appends; starts playing if nothing is loaded.
  function addToQueue(list) {
    if (!list.length || !ipc.connected) return
    if (!current && !queue.length) return play(list, 0, "")
    var add = entries(list)
    queue = queue.concat(add)
    for (var i = 0; i < add.length; i++) mpv(["loadfile", source(add[i]), "append-play"])
  }

  // Inserts right after the playing song (after earlier "play next" adds, in order).
  function playNext(list) {
    if (!list.length || !ipc.connected) return
    if (!current) return addToQueue(list)
    var add = entries(list)
    var at = Math.min(queue.length, index + 1 + nextInsert)
    var q = queue.slice()
    for (var i = 0; i < add.length; i++) {
      var tail = q.length
      q.push(add[i])
      mpv(["loadfile", source(add[i]), "append"])
      mpv(["playlist-move", tail, at + i])
      q = Lib.moved(q, tail, at + i)
    }
    nextInsert += add.length
    queue = q
    syncPos()
  }

  // Plays these songs right now, keeping the rest of the queue after them.
  function playNow(list) {
    if (!list.length) return
    if (!current) return play(list, 0, "")
    nextInsert = 0
    playNext(list)
    jumpTo(index + 1)
  }

  function jumpTo(i) {
    if (i < 0 || i >= queue.length) return
    mpv(["set_property", "playlist-pos", i])
    mpv(["set_property", "pause", false])
  }

  function removeAt(i) {
    if (i < 0 || i >= queue.length || !ipc.connected) return
    var q = queue.slice()
    q.splice(i, 1)
    if (i < index) index -= 1
    else if (i === index) currentQid = -1     // mpv moves on to the next entry
    if (i > index && i <= index + nextInsert) nextInsert = Math.max(0, nextInsert - 1)
    queue = q
    mpv(["playlist-remove", i])
    if (!q.length) stop()
    else syncPos()    // also covers removing the playing entry, where mpv's number may not change
  }

  function moveQueue(from, to) {
    if (from === to || from < 0 || to < 0 || from >= queue.length || to >= queue.length || !ipc.connected) return
    var qid = current ? current._qid : -1
    queue = Lib.moved(queue, from, to)
    mpv(["playlist-move", from, Lib.mpvMoveTarget(from, to)])
    if (qid >= 0) index = queue.findIndex(function(s) { return s._qid === qid })
    nextInsert = 0
    syncPos()
  }

  // Keeps the playing song, drops the rest.
  function clearUpcoming() {
    if (!current) return stop()
    var keep = current
    for (var i = queue.length - 1; i > index; i--) mpv(["playlist-remove", i])
    for (var j = index - 1; j >= 0; j--) mpv(["playlist-remove", j])
    queue = [keep]
    index = 0
    nextInsert = 0
    mode = ""
    syncPos()
  }

  function togglePause() { if (current) mpv(["cycle", "pause"]) }
  function next() { if (current) mpv(["playlist-next", "force"]) }
  // Asks mpv for the position first: the cached one is stale while no view polls it.
  function previous() { if (current) mpv(["get_property", "time-pos"], 8) }
  function seek(seconds) { position = seconds; positionAt = Date.now(); nowSoon(); mpv(["seek", seconds, "absolute"]) }
  function stop() { mode = ""; queue = []; index = -1; currentQid = -1; mpv(["stop"]) }
  function pollPosition() { mpv(["get_property", "time-pos"], 7) }

  function onTrack(pos) {
    index = pos
    var song = current
    if (!song) {
      if (pos < 0) { currentQid = -1; scrobbleTimer.stop() }
      return
    }
    if (song._qid === currentQid) return    // only the index moved (remove/move above it)
    currentQid = song._qid
    position = 0
    positionAt = Date.now()
    duration = song.duration || 0     // mpv guesses wrong on a transcoded stream (3:29 shown as 0:11)
    nextInsert = 0
    recent = recent.concat([song.id]).slice(-200)
    // The next cover is fetched now, so the home widget has it when the track changes (~1.7 s per cover over Tailscale).
    var after = queue[index + 1]
    if (after && after.coverArt) coverUrl(after.coverArt, 640)
    // Now playing at once; the play counts at half the song (or 4 min), like Last.fm.
    api("scrobble", { id: song.id, submission: false }, function() {})
    scrobbleLeft = Math.max(10, Math.min(240, (song.duration || 60) / 2)) * 1000
    scrobbleTimer.restartLeft()
    refill()
  }

  property real scrobbleLeft: 0
  Timer {
    id: scrobbleTimer
    property real startedAt: 0
    function restartLeft() {
      stop()
      if (root.paused || !root.current || root.scrobbleLeft <= 0) return
      interval = Math.max(1, root.scrobbleLeft)
      startedAt = Date.now()
      start()
    }
    function pauseLeft() {
      if (!running) return
      stop()
      root.scrobbleLeft = Math.max(1, root.scrobbleLeft - (Date.now() - startedAt))
    }
    onTriggered: if (root.current) {
      root.scrobbleLeft = 0
      // The server counts an album as recently played from this submission on: refetch "recent" for the home widget.
      root.api("scrobble", { id: root.current.id, submission: true, time: Date.now() }, function() { recentRefresh.restart() })
    }
  }
  onPausedChanged: {
    paused ? scrobbleTimer.pauseLeft() : scrobbleTimer.restartLeft()
    if (current) pollPosition()      // the answer stamps positionAt and rewrites now.json
    nowSoon()
  }

  // --- now playing, for the home-screen widget --------------------------------
  // now.json: {title, artist, album, cover, paused, mode, position, positionAt, duration, index, queue, online,
  // configured, updated}. The position is not written on every tick: the widget adds (now - positionAt) while
  // playing. Only cached files go in "cover" (a getCoverArt URL would carry the token).
  readonly property string nowDir: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/uke-navidrome"
  property real positionAt: 0
  // A failed fetch is forgotten by CoverQueue, but nothing re-evaluates this binding: coverEpoch does, 10 s later.
  property int coverEpoch: 0
  Timer { id: coverRetry; interval: 10000; onTriggered: root.coverEpoch += 1 }
  readonly property string nowCover: {
    void coverEpoch
    if (!current || !current.coverArt) return ""
    var u = coverUrl(current.coverArt, 640)
    return u.indexOf("file://") === 0 ? u : ""
  }
  function nowSoon() { nowTimer.restart() }
  onCurrentChanged: nowSoon()
  onModeChanged: nowSoon()
  onNowCoverChanged: nowSoon()
  onDurationChanged: nowSoon()
  onConfiguredChanged: nowSoon()
  Timer {
    id: nowTimer
    interval: 200
    onTriggered: {
      var s = root.current
      nowFile.setText(JSON.stringify({
        title: s ? (s.title || "") : "", artist: s ? (s.artist || "") : "", album: s ? (s.album || "") : "",
        cover: root.nowCover, paused: root.paused, mode: root.mode, position: root.position,
        positionAt: root.positionAt, duration: root.duration, index: root.index, queue: root.queue.length,
        online: root.online, configured: root.configured, updated: Date.now()
      }) + "\n")
    }
  }
  Process { id: nowMkdir; command: ["mkdir", "-p", "-m", "700", root.nowDir]; onExited: root.nowSoon() }
  FileView {
    id: nowFile
    path: root.nowDir + "/now.json"
    atomicWrites: true
    printErrors: false
    watchChanges: false
    blockLoading: false
    preload: false
  }

  // --- album choices, for the home-screen widget (6-dic-2026) --------------------
  // albums.json: {lists: {recent, frequent, newest: [{id, name, artist, cover}]}, day: {id, name, artist, cover},
  // artists, count, offline, updated}; artists = [{id, name, kind top|random, cover}] for the home launcher. Covers are the 200 px disk cache (file:// only; misses are queued and the file is
  // rewritten when they arrive). "recent" is refetched after each scrobble submission, so it follows what you play.
  readonly property var homeTypes: ["recent", "frequent", "newest"]
  readonly property int homeListMax: 20
  function albumsSoon() { if (configured) albumsTimer.restart() }
  onAlbumsChanged: { for (var i = 0; i < homeTypes.length; i++) ensureAlbumList(homeTypes[i]); albumsSoon() }
  onAlbumListsChanged: albumsSoon()
  onDiskCoverChanged: albumsSoon()
  onLocalCoverChanged: albumsSoon()
  function homeAlbum(a) {
    if (!a) return null
    var c = a.coverArt ? coverUrl(a.coverArt, 200) : ""
    return { id: a.id, name: a.name || "", artist: a.artist || "", cover: c.indexOf("file://") === 0 ? c : "" }
  }
  // The same album all day: a hash of the date picks it from the whole library.
  function dayAlbum() {
    if (!albums.length) return null
    var d = new Date(), key = d.getFullYear() + "-" + d.getMonth() + "-" + d.getDate(), h = 0
    for (var i = 0; i < key.length; i++) h = (h * 31 + key.charCodeAt(i)) >>> 0
    return albums[h % albums.length]
  }
  Timer {
    id: albumsTimer
    interval: 800
    onTriggered: {
      var lists = {}
      for (var t = 0; t < root.homeTypes.length; t++) {
        var src = root.albumLists[root.homeTypes[t]] || []
        lists[root.homeTypes[t]] = src.slice(0, root.homeListMax).map(root.homeAlbum)
      }
      var d = new Date()
      var artists = Lib.homeArtists(root.albums, root.albumLists.frequent || [], d.getFullYear() + "-" + d.getMonth() + "-" + d.getDate(), 12)
        .map(function(a) {
          var c = a.coverArt ? root.coverUrl(a.coverArt, 200) : ""
          return { id: a.id, name: a.name, kind: a.kind, cover: c.indexOf("file://") === 0 ? c : "" }
        })
      albumsFile.setText(JSON.stringify({ lists: lists, day: root.homeAlbum(root.dayAlbum()), artists: artists, count: root.albums.length,
        offline: root.offlineAlbums.length, updated: Date.now() }) + "\n")
    }
  }
  Timer {
    id: recentRefresh
    interval: 2000
    onTriggered: {
      var l = Object.assign({}, root.albumLists)
      delete l.recent
      root.albumLists = l
      root.ensureAlbumList("recent")
    }
  }
  FileView {
    id: albumsFile
    path: root.nowDir + "/albums.json"
    atomicWrites: true
    printErrors: false
    watchChanges: false
    blockLoading: false
    preload: false
  }

  // --- full-screen player (here, not in the panel: the home widget opens it too) ---
  property bool fullOpen: false
  LazyLoader {
    active: root.fullOpen && root.configured
    FullPlayer {
      nd: root
      onCloseRequested: root.fullOpen = false
    }
  }

  Component.onCompleted: { nowMkdir.running = true; mpvReaper.running = true }

  function onMpv(msg) {
    if (msg.request_id === 7) { if (msg.error === "success") { position = msg.data || 0; positionAt = Date.now(); nowSoon() } return }
    if (msg.request_id === 8) {
      if ((msg.data || 0) > 5 || index <= 0) { mpv(["seek", 0, "absolute"]); position = 0; positionAt = Date.now(); nowSoon() }
      else mpv(["playlist-prev", "force"])
      return
    }
    if (msg.request_id === 9) {
      pendingEdits = Math.max(0, pendingEdits - 1)
      if (pendingEdits === 0) onTrack(msg.error === "success" && typeof msg.data === "number" ? msg.data : -1)
      return
    }
    if (msg.event !== "property-change") return
    if (msg.name === "playlist-pos") { if (pendingEdits === 0) onTrack(msg.data === undefined ? -1 : msg.data) }
    else if (msg.name === "pause") paused = msg.data === true
    else if (msg.name === "duration") { if (!current || !current.duration) duration = msg.data || 0 }
  }

  Timer {
    interval: root.positionInterval
    repeat: true
    triggeredOnStart: true
    running: (root.positionWanted || root.fullOpen) && !!root.current && !root.paused && ipc.connected
    onTriggered: root.pollPosition()
  }

  // --- offline albums --------------------------------------------------------

  function isOffline(albumId) { return !!offline[albumId] }

  function download(albumId) {
    if (!albumId || offline[albumId] || albumId === dlCurrent || dlQueue.indexOf(albumId) !== -1) return
    dlQueue = dlQueue.concat([albumId])
    dlNext()
  }

  function removeDownload(albumId) {
    if (!offline[albumId]) return
    Quickshell.execDetached(["python3", "-I", helper, "rm", albumId])
    var o = Object.assign({}, offline)
    delete o[albumId]
    setOffline(Object.keys(o).map(function(k) { return o[k] }))
  }

  function dlNext() {
    if (dlProc.running || !dlQueue.length) return
    dlCurrent = dlQueue[0]
    dlQueue = dlQueue.slice(1)
    dlDone = 0
    dlTotal = 0
    dlError = ""
    dlProc.command = ["python3", "-I", helper, "get", dlCurrent]
    dlProc.running = true
  }

  function setOffline(list) {
    var o = {}, ls = {}, lc = {}
    for (var i = 0; i < list.length; i++) {
      var a = list[i]
      o[a.id] = a
      if (a.cover && a.coverArt) lc[a.coverArt] = a.cover
      var ss = a.song || []
      for (var j = 0; j < ss.length; j++) {
        if (ss[j].path) ls[ss[j].id] = ss[j].path
        if (a.cover && ss[j].coverArt) lc[ss[j].coverArt] = a.cover
      }
    }
    list.sort(function(x, y) { return ((x.artist || "") + (x.name || "")).localeCompare((y.artist || "") + (y.name || "")) })
    offline = o
    offlineAlbums = list
    localSong = ls
    localCover = lc
  }

  Process {
    id: listProc
    command: ["python3", "-I", root.helper, "list"]
    stdout: StdioCollector {
      onStreamFinished: {
        try { root.setOffline(JSON.parse(text).albums || []) } catch (e) {}
      }
    }
  }

  Process {
    id: dlProc
    stdout: SplitParser {
      onRead: function(line) {
        var p = line.split(" ")
        if (p[0] === "PROGRESS") { root.dlDone = +p[2]; root.dlTotal = +p[3] }
        else if (p[0] === "ERROR") root.dlError = p.slice(2).join(" ")
      }
    }
    onExited: {
      root.dlCurrent = ""
      listProc.running = true
      root.dlNext()
    }
  }

  // For keybinds: omarchy-shell navidrome shuffle
  IpcHandler {
    target: "navidrome"
    function shuffle(): void { root.startShuffle() }
    function random(): void { root.startRandom() }
    function radio(): void { root.startRadio(null) }
    function toggle(): void { root.togglePause() }
    function next(): void { root.next() }
    function previous(): void { root.previous() }
    // play: resume, or shuffle when nothing is loaded. stop: empty the queue. player: full-screen player.
    function play(): void { if (root.current) { if (root.paused) root.togglePause() } else root.startShuffle() }
    function stop(): void { root.stop() }
    function player(): void { root.fullOpen = true }
    function playAlbum(id: string): void { if (/^[A-Za-z0-9_-]{1,96}$/.test(id)) root.playAlbum(id, 0) }
    // playArtist: the artist's radio (top songs, else all their songs shuffled), as the artist button of the panel.
    function playArtist(id: string): void {
      if (!/^[A-Za-z0-9_-]{1,96}$/.test(id)) return
      for (var i = 0; i < root.albums.length; i++)
        if (root.albums[i].artistId === id) return root.startArtistRadio({ id: id, name: root.albums[i].artist })
    }
    function status(): string {
      return JSON.stringify({ configured: root.configured, online: root.online, error: root.error, albums: root.albums.length, offline: root.offlineAlbums.length, excluded: root.excludedCount, mode: root.mode, paused: root.paused, queue: root.queue.length, index: root.index, position: root.position, downloading: root.dlCurrent, current: root.current ? { id: root.current.id, title: root.current.title, artist: root.current.artist } : null, ids: root.queue.slice(0, 12).map(function(s) { return s.id }) })
    }
  }

  // An mpv left by an earlier shell (restart, crash) keeps the socket and plays on: end it before starting ours.
  property bool mpvClean: false
  Process {
    id: mpvReaper
    command: ["pkill", "-f", "--", "--input-ipc-server=" + root.socketPath]
    onExited: root.mpvClean = true
  }
  property bool wantMpv: configured && mpvClean
  // mpv-mpris off by default: with it, the shell's MPRIS consumers cost ~2.4 % of a core more while playing
  // (A/B 26-oct: quickshell 3.67 % -> 1.25 %, same as paused). "mpris": true in navidrome.json brings back media keys.
  property bool mpris: false
  Process {
    id: player
    running: root.wantMpv
    // --ytdl=no: mpv would otherwise probe every http URL with yt-dlp; prefetch keeps tracks gapless.
    command: ["mpv", "--idle=yes", "--no-video", "--no-terminal", "--ytdl=no", "--prefetch-playlist=yes", "--input-ipc-server=" + root.socketPath]
             .concat(root.mpris ? [] : ["--load-scripts=no"])
    onStarted: connectTimer.restart()
    onExited: {
      ipc.connected = false
      // A fresh mpv has an empty playlist: drop the mirror with it.
      root.queue = []; root.index = -1; root.currentQid = -1; root.paused = false; root.pendingEdits = 0; root.mode = ""
      if (root.wantMpv) respawn.restart()
    }
  }

  Socket {
    id: ipc
    path: root.socketPath
    parser: SplitParser {
      onRead: function(line) {
        try { root.onMpv(JSON.parse(line)) } catch (e) {}
      }
    }
    onConnectedChanged: {
      if (!connected) return
      connectTimer.stop()
      var props = ["playlist-pos", "pause", "duration"]
      for (var i = 0; i < props.length; i++) root.mpv(["observe_property", i + 1, props[i]])
    }
  }

  // mpv creates its socket a moment after starting.
  Timer {
    id: connectTimer
    interval: 150
    repeat: true
    property int tries: 0
    onRunningChanged: if (running) tries = 0
    onTriggered: {
      if (!player.running || ipc.connected || ++tries > 100) { stop(); return }   // 15 s at most
      ipc.connected = true
    }
  }

  Timer {
    id: respawn
    interval: 3000
    onTriggered: player.running = Qt.binding(function() { return root.wantMpv })
  }

  // --- persistence ---------------------------------------------------------

  function save() {
    configFile.setText(JSON.stringify({ server: server, user: user, salt: salt, token: token, mpris: mpris, excluded: Object.keys(excluded) }, null, 2) + "\n")
  }

  Timer {
    id: saveTimer
    interval: 500
    onTriggered: root.save()
  }

  FileView {
    id: configFile
    path: root.configPath
    watchChanges: false
    atomicWrites: true
    printErrors: false
    onSaved: Quickshell.execDetached(["chmod", "600", root.configPath])
    onLoaded: {
      var c = {}
      try { c = JSON.parse(text()) } catch (e) {}
      root.mpris = c.mpris === true      // before the token: mpv starts once configured
      root.server = c.server || ""
      root.user = c.user || ""
      root.salt = c.salt || ""
      root.token = c.token || ""
      var ex = {}
      for (var i = 0; i < (c.excluded || []).length; i++) ex[c.excluded[i]] = true
      root.excluded = ex
      root.excludedCount = Object.keys(ex).length
      root.loadAlbums()
      listProc.running = true
      coverListProc.running = true
    }
  }
}
