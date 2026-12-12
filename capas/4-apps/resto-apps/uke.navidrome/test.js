// node test.js — checks the pure helpers in Library.js.
const L = require("./Library.js")
const assert = require("assert")

// mpv playlist-move semantics, simulated: entry `a` goes in front of entry `b`.
function mpvMove(list, a, b) {
  const x = list[a], r = list.slice()
  r.splice(a, 1)
  r.splice(b > a ? b - 1 : b, 0, x)
  return r
}
const q = ["a", "b", "c", "d", "e"]
for (let f = 0; f < q.length; f++) for (let t = 0; t < q.length; t++) {
  if (f === t) continue
  assert.deepStrictEqual(mpvMove(q, f, L.mpvMoveTarget(f, t)), L.moved(q, f, t), `move ${f}->${t}`)
}

const albums = [{ id: "x", songCount: 1 }, { id: "y", songCount: 3 }]
assert.strictEqual(L.pickAlbum(albums, {}, 0.1).id, "x")
assert.strictEqual(L.pickAlbum(albums, {}, 0.5).id, "y")
assert.strictEqual(L.pickAlbum(albums, { y: true }, 0.9).id, "x")
assert.strictEqual(L.pickAlbum(albums, { x: true, y: true }, 0.5), null)

assert.deepStrictEqual(L.dedupe([{ id: 1 }, { id: 2 }, { id: 1 }, { id: 3 }], [3]).map(s => s.id), [1, 2])
const sh = L.shuffled([1, 2, 3, 4, 5])
assert.deepStrictEqual(sh.slice().sort(), [1, 2, 3, 4, 5])

const off = [{ id: "al1", name: "Dolce", artist: "Mina", artistId: "ar1", song: [{ id: "s1", title: "Doncella", artist: "Mina" }] }]
const r = L.searchOffline(off, "min")
assert.strictEqual(r.album.length, 1); assert.strictEqual(r.artist[0].id, "ar1"); assert.strictEqual(r.song.length, 1)
assert.strictEqual(L.searchOffline(off, "donc").song[0].id, "s1")
assert.strictEqual(L.clock(161), "2:41")
// library browsing: letters, sorting, index, artists
assert.strictEqual(L.letterOf("Ñandú"), "N"); assert.strictEqual(L.letterOf("[Unknown Album]"), "#")
assert.strictEqual(L.letterOf("  éxito"), "E"); assert.strictEqual(L.letterOf("7 Seconds"), "#"); assert.strictEqual(L.letterOf(""), "#")
const lib = [{ name: "Zeta", artist: "beta" }, { name: "[Unknown Album]", artist: "[Unknown Artist]" }, { name: "Alfa", artist: "Álvaro" },
             { name: "Beta", artist: "Zed" }, { name: "Alma", artist: "alvaro" }, { name: "Ocho", artist: "Beta" }]
const byA = L.sortAlbums(lib, "artist")
assert.deepStrictEqual(byA.map(a => a.name), ["[Unknown Album]", "Alfa", "Alma", "Ocho", "Zeta", "Beta"])
assert.deepStrictEqual(L.sortAlbums(lib, "name").map(a => a.name), ["[Unknown Album]", "Alfa", "Alma", "Beta", "Ocho", "Zeta"])
assert.strictEqual(lib.length, 6); assert.strictEqual(lib[0].name, "Zeta")      // input untouched
const idx = L.letterIndex(byA, "artist")
assert.deepStrictEqual(idx, { "#": 0, A: 1, B: 3, Z: 5 })
assert.strictEqual(L.jumpIndex(idx, "A", 6), 1); assert.strictEqual(L.jumpIndex(idx, "C", 6), 5)
assert.strictEqual(L.jumpIndex(idx, "#", 6), 0); assert.strictEqual(L.jumpIndex({ A: 0 }, "Z", 3), 2); assert.strictEqual(L.jumpIndex({}, "A", 0), 0)
assert.strictEqual(L.letterAt(0, 270), "#"); assert.strictEqual(L.letterAt(269, 270), "Z"); assert.strictEqual(L.letterAt(-5, 270), "#"); assert.strictEqual(L.letterAt(999, 270), "Z")
const ar = L.slimArtists({ artists: { index: [{ name: "A", artist: [{ id: "1", name: "Abba", albumCount: 3 }] }, { name: "B", artist: [{ id: "2", name: "Bjork" }] }] } })
assert.deepStrictEqual(ar.map(a => [a.id, a.albumCount]), [["1", 3], ["2", 0]]); assert.deepStrictEqual(L.slimArtists(null), [])
const fa = L.artistsFromAlbums([{ artistId: "x", artist: "X" }, { artistId: "x", artist: "X" }, { artistId: "", artist: "?" }])
assert.strictEqual(fa.length, 1); assert.strictEqual(fa[0].albumCount, 2)
const HA = [{ id: "a1", artistId: "x", artist: "X", coverArt: "c1" }, { id: "a2", artistId: "y", artist: "Y", coverArt: "c2" }, { id: "a3", artistId: "v", artist: "Various Artists", coverArt: "c3" }, { id: "a4", artistId: "z", artist: "Z", coverArt: "c4" }]
const ha = L.homeArtists(HA, [HA[2], HA[1], HA[1]], "2026-12-6", 4)
assert.deepStrictEqual(ha.map(a => [a.id, a.kind]).slice(0, 1), [["y", "top"]]); assert.strictEqual(ha.length, 3); assert.ok(!ha.some(a => a.id === "v"))
assert.deepStrictEqual(L.homeArtists(HA, [], "s", 4).map(a => a.id), L.homeArtists(HA, [], "s", 4).map(a => a.id))
assert.ok(L.matchesArtist({ name: "Björk" }, "bjor")); assert.ok(!L.matchesArtist({ name: "Abba" }, "x"))
const Q = require("./CoverQueue.js")
assert.strictEqual(Q.want("200/a"), true); assert.strictEqual(Q.want("200/a"), false); Q.want("200/b"); Q.want("640/a")
assert.deepStrictEqual(Q.take(2), ["200/a", "200/b"]); assert.strictEqual(Q.hasPending(), true)
assert.deepStrictEqual(Q.take(5), ["640/a"]); assert.strictEqual(Q.hasPending(), false)
Q.forget("200/a"); assert.strictEqual(Q.want("200/a"), true)
console.log("ok")
