// Covers waiting to be fetched to the disk cache. Plain module state on purpose: coverUrl() runs inside the
// CoverArt bindings, and reading a QML property there would make every cover re-evaluate on each request.

var pending = {}     // key -> true, not yet handed to nd-dl.py
var asked = {}       // key -> true, requested this session (fetched, in flight or failed: never twice)

function want(key) {
  if (asked[key]) return false
  asked[key] = true
  pending[key] = true
  return true
}

// Up to n keys, removed from pending.
function take(n) {
  var out = []
  for (var k in pending) {
    out.push(k)
    delete pending[k]
    if (out.length >= n) break
  }
  return out
}

function hasPending() {
  for (var k in pending) return true
  return false
}

// A failed fetch may be retried later (e.g. once the server is reachable again).
function forget(key) { delete asked[key] }

if (typeof module !== "undefined") module.exports = { want: want, take: take, hasPending: hasPending, forget: forget, _state: function() { return { pending: pending, asked: asked } } }
