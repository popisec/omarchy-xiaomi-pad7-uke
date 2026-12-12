// Pure helpers, kept out of Service.qml so test.js can run them under node.

// Picks an album with odds proportional to its song count, so shuffling over
// the selection is uniform per song rather than per album. r is in [0, 1).
function pickAlbum(albums, excluded, r) {
  var total = 0
  for (var i = 0; i < albums.length; i++) if (!excluded[albums[i].id]) total += albums[i].songCount || 0
  var x = r * total
  for (var j = 0; j < albums.length; j++) {
    if (excluded[albums[j].id]) continue
    x -= albums[j].songCount || 0
    if (x < 0) return albums[j]
  }
  return null
}

function matches(album, query) {
  return !query || (album.name + " " + album.artist).toLowerCase().indexOf(query.toLowerCase()) !== -1
}

// mpv's "playlist-move a b" puts entry a in front of entry b. To make the entry end up AT index `to`,
// moving down needs b = to + 1.
function mpvMoveTarget(from, to) {
  return to > from ? to + 1 : to
}

// Array copy with one element moved from -> to (the queue mirror of mpvMoveTarget).
function moved(list, from, to) {
  var a = list.slice()
  var x = a.splice(from, 1)[0]
  a.splice(to, 0, x)
  return a
}

// Fisher-Yates on a copy; rnd defaults to Math.random (injectable for tests).
function shuffled(list, rnd) {
  rnd = rnd || Math.random
  var a = list.slice()
  for (var i = a.length - 1; i > 0; i--) {
    var j = Math.floor(rnd() * (i + 1))
    var t = a[i]; a[i] = a[j]; a[j] = t
  }
  return a
}

// Drops songs whose id is in `seen` (array or id->true map) and repeats inside the list itself.
function dedupe(list, seen) {
  var have = {}
  if (Array.isArray(seen)) for (var i = 0; i < seen.length; i++) have[seen[i]] = true
  else if (seen) for (var k in seen) have[k] = true
  var r = []
  for (var j = 0; j < list.length; j++) {
    if (!list[j] || have[list[j].id]) continue
    have[list[j].id] = true
    r.push(list[j])
  }
  return r
}

// Local search over downloaded albums, for when the server is out of reach. Same shape as search3.
function searchOffline(albums, query) {
  var q = (query || "").toLowerCase()
  var res = { artist: [], album: [], song: [] }
  if (!q) return res
  var artists = {}
  for (var i = 0; i < albums.length; i++) {
    var a = albums[i]
    if (((a.name || "") + " " + (a.artist || "")).toLowerCase().indexOf(q) !== -1) res.album.push(a)
    if ((a.artist || "").toLowerCase().indexOf(q) !== -1 && a.artistId && !artists[a.artistId]) {
      artists[a.artistId] = true
      res.artist.push({ id: a.artistId, name: a.artist })
    }
    var songs = a.song || []
    for (var j = 0; j < songs.length; j++)
      if (((songs[j].title || "") + " " + (songs[j].artist || "")).toLowerCase().indexOf(q) !== -1) res.song.push(songs[j])
  }
  return res
}

// --- library browsing ---------------------------------------------------------

var LETTERS = "#ABCDEFGHIJKLMNOPQRSTUVWXYZ"

// Lower case without accents, for sorting and filtering ("Ñandú" -> "nandu").
function fold(s) {
  s = String(s || "")
  if (s.normalize) s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
  return s.toLowerCase()
}

// A-Z for names that start with a Latin letter, "#" for everything else ("[Unknown Album]", digits, kana...).
function letterOf(s) {
  var c = fold(s).replace(/^\s+/, "").charAt(0).toUpperCase()
  return c >= "A" && c <= "Z" ? c : "#"
}

// Copy of the list sorted by item[field], then item[then]; "#" first, so every letter is contiguous
// (the letter strip jumps by index, it must not depend on the server's collation).
function sortBy(list, field, then) {
  var d = list.map(function(a) {
    return { a: a, l: letterOf(a[field]), f: fold(a[field]), g: fold(then ? a[then] : "") }
  })
  d.sort(function(x, y) {
    if (x.l !== y.l) return x.l === "#" ? -1 : y.l === "#" ? 1 : x.l < y.l ? -1 : 1
    if (x.f !== y.f) return x.f < y.f ? -1 : 1
    return x.g < y.g ? -1 : x.g > y.g ? 1 : 0
  })
  return d.map(function(x) { return x.a })
}

function sortAlbums(list, by) {
  return by === "name" ? sortBy(list, "name", "artist") : sortBy(list, "artist", "name")
}

// letter -> index of its first item in a list sorted by `field`.
function letterIndex(list, field) {
  var first = {}
  for (var i = 0; i < list.length; i++) {
    var l = letterOf(list[i][field])
    if (first[l] === undefined) first[l] = i
  }
  return first
}

// Where a tap on `letter` lands: its own first item, else the next letter that has items, else the last item.
function jumpIndex(first, letter, count) {
  for (var i = LETTERS.indexOf(letter); i >= 0 && i < LETTERS.length; i++)
    if (first[LETTERS.charAt(i)] !== undefined) return first[LETTERS.charAt(i)]
  return Math.max(0, count - 1)
}

// Strip y (0..h) -> letter.
function letterAt(y, h) {
  if (!(h > 0)) return "#"
  var i = Math.floor(y / h * LETTERS.length)
  return LETTERS.charAt(Math.max(0, Math.min(LETTERS.length - 1, i)))
}

// getArtists -> [{id, name, albumCount, coverArt}]
function slimArtists(r) {
  var out = [], idx = (r && r.artists && r.artists.index) || []
  for (var i = 0; i < idx.length; i++) {
    var l = idx[i].artist || []
    for (var j = 0; j < l.length; j++)
      out.push({ id: l[j].id, name: l[j].name || "", albumCount: l[j].albumCount || 0, coverArt: l[j].coverArt || "" })
  }
  return out
}

// Artists seen in a list of albums (offline fallback for getArtists).
function artistsFromAlbums(albums) {
  var seen = {}, out = []
  for (var i = 0; i < albums.length; i++) {
    var a = albums[i]
    if (!a.artistId) continue
    if (!seen[a.artistId]) { seen[a.artistId] = { id: a.artistId, name: a.artist || "", albumCount: 0, coverArt: a.coverArt || "" }; out.push(seen[a.artistId]) }
    seen[a.artistId].albumCount++
  }
  return out
}

// Artists for the home launcher (6-dic): first the artists of the most played albums (kind "top"), then a random
// pick of the rest that stays the same for a given seed (the date), so the widget does not reshuffle on every write.
// Compilation "artists" are left out: their radio is meaningless.
function homeArtists(albums, frequent, seed, max) {
  max = max || 12
  var all = artistsFromAlbums(albums || []), byId = {}, out = [], used = {}
  var skip = /^(various artists|varios artistas|various|va|unknown artist|\[unknown artist\])$/i
  for (var i = 0; i < all.length; i++) byId[all[i].id] = all[i]
  var fr = frequent || []
  for (var f = 0; f < fr.length && out.length < Math.ceil(max / 2); f++) {
    var a = fr[f]
    if (!a.artistId || used[a.artistId] || skip.test(a.artist || "")) continue
    used[a.artistId] = true
    out.push({ id: a.artistId, name: a.artist || "", coverArt: a.coverArt || "", kind: "top" })
  }
  var h = 2166136261 >>> 0, key = String(seed || "")
  for (var k = 0; k < key.length; k++) h = Math.imul(h ^ key.charCodeAt(k), 16777619) >>> 0
  var rnd = function() { h = (Math.imul(h, 1664525) + 1013904223) >>> 0; return h / 4294967296 }
  var rest = shuffled(all.filter(function(x) { return !used[x.id] && !skip.test(x.name) }), rnd)
  for (var r = 0; r < rest.length && out.length < max; r++)
    out.push({ id: rest[r].id, name: rest[r].name, coverArt: rest[r].coverArt, kind: "random" })
  return out
}

function matchesArtist(artist, query) {
  return !query || fold(artist.name).indexOf(fold(query)) !== -1
}

function clock(s) {
  s = Math.floor(s || 0)
  return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + s % 60
}

if (typeof module !== "undefined") module.exports = { pickAlbum: pickAlbum, matches: matches, mpvMoveTarget: mpvMoveTarget, moved: moved, shuffled: shuffled, dedupe: dedupe, searchOffline: searchOffline, clock: clock, LETTERS: LETTERS, fold: fold, letterOf: letterOf, sortBy: sortBy, sortAlbums: sortAlbums, letterIndex: letterIndex, jumpIndex: jumpIndex, letterAt: letterAt, slimArtists: slimArtists, artistsFromAlbums: artistsFromAlbums, homeArtists: homeArtists, matchesArtist: matchesArtist }
