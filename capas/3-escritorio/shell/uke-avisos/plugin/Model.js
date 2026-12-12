// uke.avisos: funciones puras (sin QML) para el servicio y las tarjetas.
// Node las prueba en ../pruebas/model.test.js a través de module.exports.
.pragma library

// Duraciones (ms). Crítico y «sticky» esperan al dedo (0 = sin caducidad).
var LOW_MS = 5000
var NORMAL_MS = 8000
var REPLY_MS = 15000     // un mensaje que se puede responder da tiempo a leerlo
var MAX_MS = 30000

function durationFor(urgency, expireTimeout, sticky, resident, hasReply) {
  if (Number(urgency) === 2 || sticky === true) return 0
  var base = Number(urgency) === 0 ? LOW_MS : NORMAL_MS
  if (hasReply === true) base = Math.max(base, REPLY_MS)
  var asked = Number(expireTimeout)
  if (!isFinite(asked) || asked < 0) asked = 0
  return Math.min(MAX_MS, Math.max(base, asked))
}

// Progreso del hint estándar `value` (0–100). -1 si no hay.
function progressOf(hints) {
  if (!hints || typeof hints !== "object") return -1
  var raw = hints["value"]
  if (raw === undefined || raw === null || raw === "") return -1
  var v = Number(raw)
  if (!isFinite(v)) return -1
  return Math.max(0, Math.min(100, Math.round(v)))
}

// Hint de texto acotado (categoría, sound-name…).
function hintText(hints, name, max) {
  if (!hints || typeof hints !== "object") return ""
  var v = hints[name]
  if (v === undefined || v === null) return ""
  return String(v).slice(0, max || 64)
}

// Deslizar: -1 izquierda, 1 derecha, 0 vuelve a su sitio.
// Basta pasar un 35 % del ancho o soltar con un lanzamiento rápido en el mismo sentido.
function swipeOutcome(offset, velocity, width, flickSpeed) {
  var w = Math.max(1, Number(width) || 1)
  var off = Number(offset) || 0
  var vel = Number(velocity) || 0
  var flick = Number(flickSpeed) || 900
  if (Math.abs(off) > w * 0.35) return off > 0 ? 1 : -1
  if (Math.abs(vel) > flick && Math.abs(off) > w * 0.08 && (vel > 0) === (off > 0)) return off > 0 ? 1 : -1
  return 0
}

// «ahora», «hace 3 min», «hace 2 h», «ayer», «3 d».
function timeAgo(tsSeconds, nowMs) {
  var ts = Number(tsSeconds) || 0
  if (ts <= 0) return ""
  var s = Math.max(0, Math.floor((Number(nowMs) / 1000) - ts))
  if (s < 60) return "ahora"
  if (s < 3600) return "hace " + Math.floor(s / 60) + " min"
  if (s < 86400) return "hace " + Math.floor(s / 3600) + " h"
  if (s < 172800) return "ayer"
  return Math.floor(s / 86400) + " d"
}

// Una imagen apaisada y grande se enseña entera debajo del texto (captura, carátula ancha);
// lo demás (avatares, iconos) va en el hueco cuadrado del icono.
function isWidePicture(w, h) {
  var ww = Number(w) || 0, hh = Number(h) || 0
  return ww >= 200 && hh > 0 && ww / hh >= 1.25
}

// ------------------------------------------------------------- reglas
//
// ~/.config/uke-avisos/reglas.json:
//   { "apps": { "<appName>": { "emergente": true, "historial": true, "duracion": 8000,
//                              "saltaNoMolestar": false } } }
// y silencios temporales en ~/.local/state/uke-avisos/silencios.json: { "<appName>": <hasta, s epoch> }.
function parseMutes(text, nowS) {
  var raw = String(text || "").trim(), out = {}
  if (!raw || raw.length > 65536) return out
  var v
  try { v = JSON.parse(raw) } catch (e) { return out }
  if (!v || typeof v !== "object" || Array.isArray(v)) return out
  for (var k in v) {
    var until = Number(v[k])
    if (k && k.length <= 256 && isFinite(until) && until > nowS) out[k] = until
  }
  return out
}

function isMuted(mutes, app, nowS) {
  var until = mutes ? Number(mutes[String(app || "")]) : 0
  return isFinite(until) && until > nowS
}

function withMute(mutes, app, minutes, nowS) {
  var out = {}
  for (var k in mutes) if (Number(mutes[k]) > nowS) out[k] = mutes[k]
  var name = String(app || "")
  if (!name) return out
  if (Number(minutes) > 0) out[name] = nowS + Math.round(Number(minutes) * 60)
  else delete out[name]
  return out
}

// ------------------------------------------------------------- panel
//
// La lista para el panel (IPC list): en pantalla + historial, más nuevo primero,
// agrupada por app. Cada grupo: { app, icon, count, newest, rows: [...] }.
function grouped(live, history, limit) {
  var all = [], seen = {}
  var lists = [live || [], history || []]
  for (var l = 0; l < lists.length; l++) {
    for (var i = 0; i < lists[l].length; i++) {
      var r = lists[l][i]
      if (!r || !r.key || seen[r.key]) continue
      seen[r.key] = true
      all.push({ key: String(r.key), app: String(r.app || ""), appIcon: String(r.appIcon || ""),
                 summary: String(r.summary || ""), body: String(r.bodyLine || r.body || ""),
                 urgency: Number(r.urgency) || 0, ts: Number(r.ts) || 0, live: l === 0,
                 progress: typeof r.progress === "number" ? r.progress : -1,
                 glyph: String(r.glyph || ""), execArgv: String(r.execArgv || "") })
    }
  }
  all.sort(function(a, b) { return b.ts - a.ts })
  if (typeof limit === "number") all = all.slice(0, limit)
  var groups = [], byApp = {}
  for (var j = 0; j < all.length; j++) {
    var name = all[j].app || "Sistema"
    var g = byApp[name]
    if (!g) {
      g = { app: name, appIcon: all[j].appIcon, count: 0, newest: all[j].ts, rows: [] }
      byApp[name] = g
      groups.push(g)
    }
    g.count++
    g.rows.push(all[j])
  }
  return groups
}

if (typeof module !== "undefined") module.exports = {
  durationFor: durationFor, progressOf: progressOf, hintText: hintText, swipeOutcome: swipeOutcome,
  timeAgo: timeAgo, isWidePicture: isWidePicture, 
  parseMutes: parseMutes, isMuted: isMuted, withMute: withMute, grouped: grouped
}
