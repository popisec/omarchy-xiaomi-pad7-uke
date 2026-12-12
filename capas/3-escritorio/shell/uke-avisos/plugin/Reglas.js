// uke.avisos: reglas por app (~/.config/uke-avisos/reglas.json). Funciones puras; Node las prueba en
// ../pruebas/model.test.js. Fichero aparte de Model.js porque las bibliotecas .pragma no se recargan
// sin reiniciar el shell, y un fichero nuevo sí se carga al recargar el plugin (10-dic-2026).
.pragma library

var MAX_RULE_MS = 120000

var DEFAULT_RULE = { emergente: true, historial: true, duracion: 0, saltaNoMolestar: false, unaFila: false }

function ruleFor(rules, app) {
  var out = {}
  for (var k in DEFAULT_RULE) out[k] = DEFAULT_RULE[k]
  var apps = rules && typeof rules === "object" && rules.apps && typeof rules.apps === "object" ? rules.apps : {}
  var r = apps[String(app || "")]
  if (r && typeof r === "object") {
    if (typeof r.emergente === "boolean") out.emergente = r.emergente
    if (typeof r.historial === "boolean") out.historial = r.historial
    if (typeof r.saltaNoMolestar === "boolean") out.saltaNoMolestar = r.saltaNoMolestar
    if (typeof r.unaFila === "boolean") out.unaFila = r.unaFila
    // «callar»: expresiones (sin distinguir mayúsculas) que, si casan con el título, tiran el aviso sin historial.
    if (Array.isArray(r.callar)) out.callar = r.callar.filter(function(x) { return typeof x === "string" && x.length > 0 && x.length <= 200 }).slice(0, 20)
    var d = Number(r.duracion)
    if (isFinite(d) && d >= 0) out.duracion = Math.min(MAX_RULE_MS, Math.round(d))
  }
  return out
}

function silenced(rule, summary) {
  var list = rule && rule.callar ? rule.callar : []
  for (var i = 0; i < list.length; i++) {
    try { if (new RegExp(list[i], "i").test(String(summary || ""))) return true } catch (e) {}
  }
  return false
}

function parseRules(text) {
  var raw = String(text || "").trim()
  if (!raw || raw.length > 262144) return { apps: {} }
  try {
    var v = JSON.parse(raw)
    if (!v || typeof v !== "object" || Array.isArray(v)) return { apps: {} }
    if (!v.apps || typeof v.apps !== "object") v.apps = {}
    return v
  } catch (e) { return { apps: {} } }
}

if (typeof module !== "undefined") module.exports = { ruleFor: ruleFor, silenced: silenced, parseRules: parseRules }
