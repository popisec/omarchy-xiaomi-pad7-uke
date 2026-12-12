.pragma library
// escenas-t2.js — guiones deterministas de T2 para el PC (render-t2.sh) y para node (test-criaturas.js).
// preparar(K, Cr, nombre) -> { st, cr } ; guion(K, Cr, e, nombre, t) se llama antes de cada paso (t = s desde el inicio).
var T0 = 1796554800000;   // 6-dic-2026 12:00
var ESC = {
  rana:       { fps: 12, dur: 13, noche: 0 },
  rana_croa:  { fps: 8,  dur: 6,  noche: 0 },
  pez:        { fps: 12, dur: 5,  noche: 0 },
  nenufar:    { fps: 12, dur: 3,  noche: 0 },
  piedra:     { fps: 12, dur: 4,  noche: 0 },
  fantasma:   { fps: 12, dur: 11.5, noche: 1 },
  fugaz:      { fps: 12, dur: 3,  noche: 1 },
  garza:      { fps: 8,  dur: 36, noche: 0 },
  renacuajos: { fps: 8,  dur: 2,  noche: 0 }
};
function preparar(K, Cr, nombre) {
  var e = ESC[nombre], st = K.crear(420, 148, { semilla: 11, ahora: T0, edades: [38, 30] });
  var f = {};
  if (nombre === "renacuajos") f.renacuajos = 4;
  if (nombre === "garza") f.garza = true;
  if (nombre === "fugaz") f.fugaz = true;
  var cr = Cr.crear({ semilla: 7, forzar: f });
  st.noche = e.noche;
  if (nombre === "rana" || nombre === "rana_croa" || nombre === "nenufar") cr.rana.prox = 0.1;
  cr.rana.queda = 1e9;
  st._hechos = {};
  return { st: st, cr: cr, e: e };
}
function ctx(e, st) { return { ahora: T0, noche: e.noche, lluvia: false, temp: 15, verano: false, estacionForzada: e.est || "" }; }
function guion(K, Cr, p, nombre, t) {
  var st = p.st, cr = p.cr, h = st._hechos;
  var once = function (k, fn) { if (!h[k]) { h[k] = 1; fn(); } };
  if (nombre === "rana" || nombre === "rana_croa") {
    cr.rana.queda = 1e9;
    if (nombre === "rana" && t >= 4) once("salto", function () { Cr.tocar(cr, st, cr.l3[0], cr.l3[1], K, ctx(p.e, st)); });
  }
  if (nombre === "nenufar") once("t", function () { Cr.tocar(cr, st, st.lily.bx, st.lily.by, K, ctx(p.e, st)); });
  if (nombre === "pez") once("t", function () { var f = st.peces[0], q = K.extension(st, f); Cr.tocar(cr, st, q[2][0], q[2][1], K, ctx(p.e, st)); });
  if (nombre === "piedra") for (var i = 0; i < 5; i++) once("p" + i, function () {}), (t >= 0.2 + i * 0.35 && !h["q" + i]) && (h["q" + i] = 1, Cr.tocar(cr, st, 6, 100, K, ctx(p.e, st)));
  if (nombre === "fantasma") for (var j = 0; j < 3; j++) (t >= 0.3 + j * 0.5 && !h["l" + j]) && (h["l" + j] = 1, Cr.tocar(cr, st, st.luna.x, st.luna.y, K, ctx(p.e, st)));
}
