// node pruebas/notifications-model.test.js — el panel de avisos agrupado (uke, 10-dic-2026)
const fs = require("fs"), path = require("path"), assert = require("assert")
const src = fs.readFileSync(path.join(__dirname, "../paquete/plugins/omamobile.quicksettings/NotificationsModel.js"), "utf8")
  .replace(/^\.(pragma|import).*$/gm, "")
const mod = { exports: {} }
new Function("module", src)(mod)
const M = mod.exports
const list = JSON.stringify({ backend: "uke.avisos", dnd: false, groups: [
  { app: "Tutor", count: 2, newest: 300, rows: [
    { key: "ua1", app: "Tutor", summary: "El tutor ha respondido", body: "<b>listo</b>", urgency: 1, ts: 300, glyph: "", execArgv: "" },
    { key: "ua2", app: "Tutor", summary: "Examen mañana", body: "", urgency: 1, ts: 100 }] },
  { app: "Sistema", count: 1, newest: 200, rows: [{ key: "ub1", app: "Sistema", summary: "Sin red", body: "x", urgency: 2, ts: 200 }] }] })
const v = M.fromList(list, {}, 1e12)
assert.deepStrictEqual(v.entries.map(e => e.key), ["ua1", "ub1", "ua2"])
assert.strictEqual(v.entries[0].timestamp, 300000)
assert.strictEqual(v.entries[0].body, "listo")
assert.deepStrictEqual(v.files, ["ua1", "ub1", "ua2"])
assert.strictEqual(M.fromList("Target not found.", {}, 0), null)
assert.strictEqual(M.fromList("", {}, 0), null)
// lo deslizado no vuelve mientras el servicio no lo ha olvidado
const h = M.fromList(list, { ua1: 1000 }, 2000)
assert.deepStrictEqual(h.entries.map(e => e.key), ["ub1", "ua2"]); assert.ok(h.hidden.ua1)
const g = M.groups(v.entries)
assert.deepStrictEqual(g.map(x => [x.app, x.count]), [["Tutor", 2], ["Sistema", 1]])
assert.strictEqual(M.groupOpen({}, "Tutor", 0, 2), true)
assert.strictEqual(M.groupOpen({}, "Otra", 1, 3), false)
assert.strictEqual(M.groupOpen({}, "Sola", 2, 1), true)
assert.strictEqual(M.groupOpen({ Tutor: false }, "Tutor", 0, 2), false)
assert.strictEqual(M.groupOpen({ Otra: true }, "Otra", 1, 3), true)
// el camino de ficheros sigue igual
const raw = JSON.stringify([{ key: "n1", app: "A", summary: "s", body: "", ts: 5 }])
assert.deepStrictEqual(M.shown(raw, {}, 0).entries.map(e => e.key), ["n1"])
// diseño final (10-dic): textos en español, nombre y color por app, iniciales, progreso
assert.strictEqual(M.title(0), "Avisos"); assert.strictEqual(M.title(7), "Avisos · 7")
assert.strictEqual(M.ago(1000, 1000 + 30000), "ahora"); assert.strictEqual(M.ago(1, 1 + 86400000), "1 día"); assert.strictEqual(M.ago(1, 1 + 3 * 86400000), "3 días")
assert.strictEqual(M.appLabel("omarchy-action"), "Sistema"); assert.strictEqual(M.appLabel(""), "Sistema"); assert.strictEqual(M.appLabel("Tutor"), "Tutor")
assert.strictEqual(M.appColor("omarchy-action"), M.appColor("Sistema")); assert.match(M.appColor("cualquier-app"), /^#[0-9a-f]{6}$/)
assert.strictEqual(M.appColor("x"), M.appColor("x"))
assert.strictEqual(M.initials("Lucía Ferrer"), "LF"); assert.strictEqual(M.initials("¡Hola!"), "H"); assert.strictEqual(M.initials("2.º parcial"), "P"); assert.strictEqual(M.initials(""), "")
assert.strictEqual(M.storeEntry({ key: "p1", summary: "s", progress: 45 }).progress, 45)
assert.strictEqual(M.storeEntry({ key: "p2", summary: "s" }).progress, -1)
console.log("notifications-model.test.js: todo bien")
