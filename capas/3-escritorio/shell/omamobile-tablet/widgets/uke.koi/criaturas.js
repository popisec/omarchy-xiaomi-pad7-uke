.pragma library
// criaturas.js — T2 de uke.koi: criaturas, toques y secretos (KOI-T2-CRIATURAS-20261206). Logica pura (vale en QML y en node: test-criaturas.js).
// DISENO-KOI §8.2 y §8.4; referencia visual: diseno/final.py y docs/planes/koi-ab/c/{rana,fantasma,fugaz}.json.
//   rana C       aparece sobre el nenufar de la rana, croa cada 6-10 s, a los 1-3 min salta al agua y desaparece; 3x mas a menudo con lluvia
//   renacuajos B primavera, primeras 3 semanas (21-mar -> 10-abr), en la orilla derecha
//   garza B      su sombra cruza el estanque como mucho una vez al mes (st.garzaMs, persistido por koi.js); los peces se van bajo los nenufares
//   toques       nenufar (se hunde 1 px + anillo; la rana salta), pez (burbuja con nombre y edad, el pez se detiene), piedrecita (5 toques en una
//                orilla), pez fantasma (3 toques en la luna, de noche); si no es nada de eso, pienso (Koi.tocar)
//   estrella fugaz C  noches del 10 al 14 de agosto, una cada pocos minutos
//   calor (F2)   >= 28 °C: a mediodia (12-16,5 h) los peces se quedan a la sombra de los nenufares; de dia, cada 10-22 s un pez «besa» la
//                superficie (burbuja + anillo que no sube los fps)
// Todo es funcion del tiempo de animacion cr.t (s); el shader pinta lo que dice cr.uniformes(...).
// Forzar en pruebas (settings): garza, fugaz, rana, renacuajos (true / numero), ver crear().

var DIA = 86400000;
var MES = 30 * DIA;

function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
function rnd(cr) { cr.seed = (Math.imul(cr.seed, 1664525) + 1013904223) >>> 0; return cr.seed / 4294967296; }
function rango(cr, a, b) { return a + (b - a) * rnd(cr); }
function hashN(k, i) { var x = Math.sin(k * 127.1 + i * 311.7) * 43758.5453; return x - Math.floor(x); }

// ---- constantes ------------------------------------------------------------------------------------------------------------------
var RANA = { aparece: [30, 90], ausente: [240, 720], se_queda: [60, 180], croa: [6, 10], parpadeo: [3, 6], temp_min: 8,
             prepara: 0.45, vuela: 0.55, chapuza: 1.5, distancia: 18, sink: 0.4 };
var GARZA = { dur: 26, huida: 32, cada: MES, p_minuto: 0.006 };
var BURBUJA = { dur: 2.6, pausa: 0.9, alto: 15 };
var FANTASMA = { dur: 10.5, nace: 1.8, disuelve: 1.8, vel: 21, radioLuna: 9, ccolor: 35 };   // ccolor = etapa adulto*16 + ogon (3)
var FUGAZ = { dur: 1.0, cada: [120, 300], forzada: [14, 24] };
var PIEDRA = { dur: 3.2, golpes: 4, t: [0.3, 0.8, 1.2, 1.5], s: [8, 17, 24, 29], radio: [6, 4, 3, 2] };
var RACHA_S = 3.0;     // entre toques de una racha
var CALOR = { revisa: 6, queda: 9, beso: [10, 22], burbuja: 1.4, anillo: 1.2, tibio: 20 };

// ---- estado ------------------------------------------------------------------------------------------------------------------------
// opts: { semilla, forzar: { garza, fugaz, rana, renacuajos } }
function crear(opts) {
  opts = opts || {};
  var cr = { t: 0, seed: ((opts.semilla || 20261206) >>> 0) || 1, forzar: opts.forzar || {},
             rana: { est: "ausente", t: 0, prox: 0, croa: 0, croaT: -1, parp: 0, parpT: -1, queda: 0, dx: 0, dy: 0, x0: 0, y0: 0, x1: 0, y1: 0, sentada: 0 },
             garza: { act: false, t: 0, y: 0, dir: 1, prox: 0, espera: 0 },
             nen: [-1, -1, -1], burbuja: null, toques: [], piedra: null, fantasma: null, fugaz: null, fugazProx: 0, l3: [0, 0], aVista: 0,
             vistas: { luna: 0 }, calor: { t: 0, activo: false, beso: 6 } };
  cr.rana.prox = rango(cr, RANA.aparece[0], RANA.aparece[1]);
  if (cr.forzar.rana) cr.rana.prox = 0.5;
  if (cr.forzar.garza) cr.garza.espera = 3;
  cr.fugazProx = cr.forzar.fugaz ? 2 : rango(cr, FUGAZ.cada[0], FUGAZ.cada[1]);
  return cr;
}

// ---- calendario --------------------------------------------------------------------------------------------------------------------
// renacuajos: primeras 3 semanas de primavera (21-mar -> 10-abr). n = cuantos (0 fuera); 5 -> 4 -> 3 a medida que se hacen ranas.
function renacuajos(ms, estacionForzada) {
  if (estacionForzada === "primavera") return 4;
  if (estacionForzada) return 0;
  var d = new Date(ms), y = d.getFullYear();
  var dias = (Date.UTC(y, d.getMonth(), d.getDate()) - Date.UTC(y, 2, 21)) / DIA;
  if (dias < 0 || dias >= 21) return 0;
  return dias < 7 ? 5 : (dias < 14 ? 4 : 3);
}
// noches del 10 al 14 de agosto (mes 7)
function nocheFugaz(ms) { var d = new Date(ms); return d.getMonth() === 7 && d.getDate() >= 10 && d.getDate() <= 14; }

// ---- geometria de los nenufares --------------------------------------------------------------------------------------------------
// [x, y, radio] del grande, el pequeno y el de la rana (cr.l3 = ultimo u.lil3 que vio uniformes())
function nenufares(cr, st) { return [[st.lily.bx, st.lily.by, 8], [st.lily.sx, st.lily.sy, 5], [cr.l3[0], cr.l3[1], 8]]; }
// donde dan sombra (F2, calor): los tres de siempre y, en verano, los dos de verano (koi.js: st.lily.vx/vy, wx/wy)
function sombrasNenufar(cr, st, verano) {
  var n = [[st.lily.bx, st.lily.by, 8], [st.lily.sx, st.lily.sy, 5]];
  if (cr.l3[0]) n.push([cr.l3[0], cr.l3[1], 8]);
  if (verano && st.lily.vx !== undefined) { n.push([st.lily.vx, st.lily.vy, 6]); n.push([st.lily.wx, st.lily.wy, 6]); }
  return n;
}
// F7b: + los dos de verano cuando estan pintados (cr.ver = ultimo u.ver que vio uniformes(); 0 = no pintado). Indices 3 y 4: solo anillo
// (el shader no tiene «hundido» para ellos).
function hojas(cr, st) {
  var n = nenufares(cr, st), v = cr.ver;
  n.push(v && v[0] ? [v[0], v[1], 6] : null); n.push(v && v[2] ? [v[2], v[3], 6] : null);
  return n;
}
function sobreNenufar(cr, st, x, y) {
  var n = hojas(cr, st);
  for (var i = 4; i >= 0; i--) {
    if (!n[i] || (i === 2 && !cr.l3[0])) continue;
    var dx = x - n[i][0], dy = y - n[i][1];
    if (dx * dx + dy * dy <= (n[i][2] + 1.5) * (n[i][2] + 1.5)) return i;
  }
  return -1;
}

// ---- rana --------------------------------------------------------------------------------------------------------------------------
function hundirNenufar(cr, st, i) {
  var n = hojas(cr, st)[i];
  if (i < 3) cr.nen[i] = 0;
  st.ondas.push({ x: n[0], y: n[1], edad: 0 });                    // el anillo de la hoja (la onda de siempre, desde su centro)
  while (st.ondas.length > 4) st.ondas.shift();
}
// destino del salto: 18 px hacia donde hay mas agua (centro del estanque con desvio), siempre dentro
function destinoSalto(cr, st) {
  var c0x = cr.l3[0] - 2, c0y = cr.l3[1], a = Math.atan2(st.H * 0.5 - c0y, st.W * 0.5 - c0x) + rango(cr, -0.9, 0.9), x1, y1, k = 0;
  do {
    x1 = c0x + Math.cos(a) * RANA.distancia; y1 = c0y + Math.sin(a) * RANA.distancia * 0.8;
    a += 0.5; k++;
  } while ((x1 < 12 || x1 > st.W - 12 || y1 < 14 || y1 > st.H - 12) && k < 12);
  return [clamp(x1, 12, st.W - 12), clamp(y1, 14, st.H - 12)];
}
function empezarSalto(cr, st) {
  var r = cr.rana, d = destinoSalto(cr, st);
  r.est = "prepara"; r.t = 0; r.croaT = -1; r.parpT = -1;
  r.x0 = cr.l3[0] - 2; r.y0 = cr.l3[1]; r.x1 = d[0]; r.y1 = d[1];
}
function pasoRana(cr, st, dt, ctx) {
  var r = cr.rana, luz = ctx.noche < 0.5;
  r.t += dt;
  if (r.est === "ausente") {
    // frecuencia: 0 con frio (<8 °C), mas con calor; 3x con lluvia; solo se la ve de dia
    var f = clamp((ctx.temp - RANA.temp_min) / 8, 0, 1.5) * (ctx.lluvia ? 3 : 1) * (ctx.verano ? 1.5 : 1);
    if (cr.forzar.rana) f = 1;
    if (luz) r.prox -= dt * f;
    if (r.prox <= 0 && luz && !cr.garza.act) {                        // F7b: con la garza encima no sale (un evento de criatura a la vez)
      r.est = "sentada"; r.t = 0;
      r.queda = cr.forzar.rana && cr.forzar.rana !== true ? Number(cr.forzar.rana) : rango(cr, RANA.se_queda[0], RANA.se_queda[1]);
      r.croa = rango(cr, 3, RANA.croa[1]); r.parp = rango(cr, RANA.parpadeo[0], RANA.parpadeo[1]); r.croaT = -1; r.parpT = -1;
      hundirNenufar(cr, st, 2);                                       // llega de un salto: la hoja se hunde y suelta su anillo
    }
  } else if (r.est === "sentada") {
    r.queda -= dt;
    if (r.croaT >= 0) { r.croaT += dt; if (r.croaT >= 0.5) { r.croaT = -1; r.croa = rango(cr, RANA.croa[0], RANA.croa[1]); } }
    else { r.croa -= dt; if (r.croa <= 0 && ctx.noche < 0.6) { r.croaT = 0; r.parpT = -1; } }
    if (r.parpT >= 0) { r.parpT += dt; if (r.parpT >= 0.2) { r.parpT = -1; r.parp = rango(cr, RANA.parpadeo[0], RANA.parpadeo[1]); } }
    else if (r.croaT < 0) { r.parp -= dt; if (r.parp <= 0) r.parpT = 0; }
    if (r.queda <= 0) empezarSalto(cr, st);
  } else if (r.est === "prepara") {
    if (r.t >= RANA.prepara) { r.est = "vuela"; r.t = 0; hundirNenufar(cr, st, 2); }
  } else if (r.est === "vuela") {
    if (r.t >= RANA.vuela) {
      r.est = "chapuza"; r.t = 0;
      st.ondas.push({ x: r.x1, y: r.y1, edad: 0, dur: 1.5 });        // la onda de siempre en el punto de entrada (ademas de los dos anillos propios)
      while (st.ondas.length > 4) st.ondas.shift();
    }
  } else if (r.est === "chapuza") {
    if (r.t >= RANA.chapuza) {
      r.est = "ausente"; r.t = 0;
      r.prox = rango(cr, RANA.ausente[0], RANA.ausente[1]);
      if (cr.forzar.rana) r.prox = 4;
    }
  }
}
// pose de la rana sobre su hoja para el shader: 0 sentada, 1 parpadeo, 2 croa1, 3 croa2, 4 prepara, 5 sin rana en la hoja
function poseRana(cr) {
  var r = cr.rana;
  if (r.est === "ausente" || r.est === "vuela" || r.est === "chapuza") return 5;
  if (r.est === "prepara") return 4;
  if (r.croaT >= 0) { var k = Math.floor(r.croaT / 0.125); return (k % 2 === 0) ? 2 : 3; }
  if (r.parpT >= 0) return 1;
  return 0;
}

// ---- garza -------------------------------------------------------------------------------------------------------------------------
function empezarGarza(cr, st) {
  var g = cr.garza;
  g.act = true; g.t = 0; g.dir = rnd(cr) < 0.5 ? 1 : -1; g.y = Math.round(st.H * (rnd(cr) < 0.5 ? 0.36 : 0.62));
  st.garzaMs = st.ahora; st.sucio++;
  var n = nenufares(cr, st), i, f, k = 0;
  for (i = 0; i < st.peces.length; i++) {
    f = st.peces[i];
    if (f.muriendo || f.muertePendiente) continue;
    var l = n[k % 3], extra = Math.floor(k / 3);
    f.visita = { x: l[0] - 2 + extra * 5, y: l[1] + 1 + extra * 2, hasta: st.t + GARZA.huida, rapido: true };
    k++;
  }
}
function pasoGarza(cr, st, dt, ctx) {
  var g = cr.garza;
  if (g.act) {
    g.t += dt;
    if (g.t >= GARZA.huida) {          // se fue: los peces vuelven (objetivo nuevo en cuanto toque)
      g.act = false;
      for (var i = 0; i < st.peces.length; i++) { var f = st.peces[i]; if (f.visita && f.visita.rapido) { f.visita = null; f.espera = 0; } }
      if (cr.forzar.garza) g.espera = 60;
    }
    return;
  }
  if (st.hundiendo) return;
  if (cr.forzar.garza) {
    g.espera -= dt;
    if (g.espera <= 0) empezarGarza(cr, st);
    return;
  }
  // como mucho una vez al mes (persistido en st.garzaMs); de dia; una tirada por minuto de estanque a la vista
  if (ctx.noche > 0.5 || !st.visible) return;
  if (st.ahora - (st.garzaMs || 0) < GARZA.cada) return;
  if (cr.rana.est !== "ausente") return;                              // F7b: espera a que se vaya la rana (un evento de criatura a la vez)
  g.espera -= dt;
  if (g.espera <= 0) { g.espera = 60; if (rnd(cr) < GARZA.p_minuto) empezarGarza(cr, st); }
}
// x de la garza en el instante t (cuerpo con la cabeza a la derecha si dir > 0)
function garzaX(cr, st) {
  var g = cr.garza, k = clamp(g.t / GARZA.dur, 0, 1), total = st.W + 70;
  return g.dir > 0 ? -35 + total * k : st.W + 35 - total * k;
}

// ---- fantasma ----------------------------------------------------------------------------------------------------------------------
function lunaPos(u) { return [u.luna[0], u.luna[1]]; }
function empezarFantasma(cr, st, luna) {
  var d = Math.min(0.62 * st.W, st.W - luna[0] - 26);
  cr.fantasma = { t: 0, x0: luna[0], y0: luna[1], amp: 10 + rnd(cr) * 5, freq: 0.045 + rnd(cr) * 0.015, dist: d, sh: 0, luna: luna };
}
// cabeza (x,y) del pez a distancia s del origen del camino
function caminoF(f, s) { return [f.x0 + s, f.y0 + f.amp * Math.sin(s * f.freq) * Math.min(1, s / 25)]; }
function pasoFantasma(cr, st, dt, ctx) {
  var f = cr.fantasma;
  if (!f) return;
  f.t += dt;
  if (f.t >= FANTASMA.dur) { cr.fantasma = null; return; }
  // avanza a velocidad casi constante; en la disolucion frena
  var k = f.t / FANTASMA.dur, v = f.dist / (FANTASMA.dur - 1.0);
  f.sh = Math.min(f.dist, v * f.t * (k > 0.82 ? 1 - (k - 0.82) * 0.9 : 1));
}
function espinaFantasma(cr) {
  var f = cr.fantasma, L = 22, i, pts = [], s, p, q, ang;
  var fase = f.t * 5.2;
  for (i = 0; i <= 4; i++) {
    s = f.sh - i * L / 4;
    p = caminoF(f, s);
    var u = i / 4, w = Math.sin(fase - u * 4.2) * 1.3 * u;         // la misma ondulacion que un koi normal
    q = caminoF(f, s + 0.5); ang = Math.atan2(q[1] - p[1], q[0] - p[0]);
    pts.push([p[0] - Math.sin(ang) * w, p[1] + Math.cos(ang) * w]);
  }
  var ca = Math.atan2(pts[4][1] - pts[3][1], pts[4][0] - pts[3][0]) + Math.sin(fase) * 0.22;
  return { p: pts, ca: ca };
}

// ---- estrella fugaz ----------------------------------------------------------------------------------------------------------------
function pasoFugaz(cr, st, dt, ctx) {
  var f = cr.fugaz;
  if (f) { f.t += dt; if (f.t >= FUGAZ.dur) cr.fugaz = null; return; }
  var ok = cr.forzar.fugaz ? ctx.noche > 0.3 || cr.forzar.fugaz === "siempre" : (ctx.noche > 0.6 && nocheFugaz(ctx.ahora));
  if (!ok || !st.visible) return;
  cr.fugazProx -= dt;
  if (cr.fugazProx <= 0) {
    var r = cr.forzar.fugaz ? FUGAZ.forzada : FUGAZ.cada;
    cr.fugazProx = rango(cr, r[0], r[1]);
    cr.fugaz = { t: 0, x0: Math.round(rango(cr, st.W * 0.18, st.W * 0.66)), y0: Math.round(rango(cr, st.H * 0.10, st.H * 0.5)) };
  }
}

// ---- calor (F2, DISENO §9 >= 28 °C) ------------------------------------------------------------------------------------------------
function quitarSombra(st) { for (var i = 0; i < st.peces.length; i++) { var f = st.peces[i]; if (f.visita && f.visita.calor) { f.visita = null; f.espera = 0; } } }
function besar(cr, st) {
  var c = [], i, f;
  for (i = 0; i < st.peces.length; i++) { f = st.peces[i]; if (!f.muriendo && !f.muertePendiente && !(f.z > 0)) c.push(f); }
  if (!c.length) return null;
  var libres = c.filter(function (p) { return !(p.visita && p.visita.calor); });
  f = (libres.length ? libres : c)[Math.floor(rnd(cr) * (libres.length ? libres.length : c.length))];
  var x = clamp(Math.round(f.x + Math.cos(f.ang) * 1.5), 3, st.W - 3), y = clamp(Math.round(f.y + Math.sin(f.ang) * 1.5), 3, st.H - 3);
  st.ondas.push({ x: x, y: y, edad: 0, dur: CALOR.anillo, calma: true });          // anillo pequeno; `calma`: no sube los fps (Widget.planificar)
  while (st.ondas.length > 4) st.ondas.shift();
  for (i = 0; i < st.burbujas.length; i++) if (st.burbujas[i].a < 0) { var b = st.burbujas[i]; b.a = 0; b.v = CALOR.burbuja; b.x0 = x; b.y0 = y; break; }
  return [x, y];
}
// ctx.calor (>= 28 °C), ctx.mediodia (12-16,5 h), ctx.verano, ctx.noche
function pasoCalor(cr, st, dt, ctx) {
  var c = cr.calor, sombra = !!ctx.calor && !!ctx.mediodia && ctx.noche < 0.5 && !cr.garza.act && !st.hundiendo;
  if (sombra) {
    c.t -= dt;
    if (c.t <= 0) {
      c.t = CALOR.revisa;
      var n = sombrasNenufar(cr, st, ctx.verano), k = 0;
      for (var i = 0; i < st.peces.length; i++) {
        var f = st.peces[i];
        if (f.muriendo || f.muertePendiente || (f.visita && !f.visita.calor)) continue;
        var l = n[k % n.length], extra = Math.floor(k / n.length);
        f.visita = { x: l[0] - 1 + extra * 4, y: l[1] + 1 + extra * 2, hasta: st.t + CALOR.queda, calor: true };
        k++;
      }
    }
  } else if (c.activo) { quitarSombra(st); c.t = 0; }
  c.activo = sombra;
  // F7b (DISENO §9, 20-27 °C «mas saltos a la superficie»): con agua calida el mismo beso, tres veces mas espaciado (30-66 s)
  var tibio = !ctx.calor && ctx.temp >= CALOR.tibio;
  if ((ctx.calor || tibio) && ctx.noche < 0.5 && !st.hundiendo) {
    c.beso -= dt;
    if (c.beso <= 0) { c.beso = rango(cr, CALOR.beso[0], CALOR.beso[1]) * (tibio ? 3 : 1); c.ultimo = besar(cr, st); }
  }
}

// ---- paso general ------------------------------------------------------------------------------------------------------------------
// ctx: { ahora (ms), noche 0..1, lluvia bool, temp °C, verano bool, calor bool, mediodia bool }
function step(cr, st, dt, ctx) {
  if (dt <= 0) return;
  if (dt > 0.25) dt = 0.25;
  cr.t += dt;
  var i;
  for (i = 0; i < 3; i++) if (cr.nen[i] >= 0) { cr.nen[i] += dt; if (cr.nen[i] > RANA.sink + 0.1) cr.nen[i] = -1; }
  pasoRana(cr, st, dt, ctx);
  pasoGarza(cr, st, dt, ctx);
  pasoFantasma(cr, st, dt, ctx);
  pasoFugaz(cr, st, dt, ctx);
  pasoCalor(cr, st, dt, ctx);
  var b = cr.burbuja;
  if (b) {
    b.t += dt;
    for (i = 0; i < st.peces.length; i++) if (st.peces[i].id === b.id) { b.x = st.peces[i].x; b.y = st.peces[i].y; }
    if (b.t >= BURBUJA.dur) cr.burbuja = null;
  }
  var p = cr.piedra;
  if (p) { p.t += dt; if (p.t >= PIEDRA.dur) cr.piedra = null; }
  while (cr.toques.length && cr.t - cr.toques[0].t > 8) cr.toques.shift();
}
// algo que solo pinta el shader COMPLETO (el de calma no lleva esa parte: cuesta GPU aunque no se use): rana en el aire o en el agua, garza,
// burbuja, piedrecita, fantasma, fugaz. Widget.qml cambia de shader mientras dura y 1,5 s despues.
function pesado(cr) {
  var e = cr.rana.est;
  return e === "vuela" || e === "chapuza" || cr.garza.act || cr.nr > 0 || !!cr.burbuja || !!cr.piedra || !!cr.fantasma || !!cr.fugaz;
}
// hay una animacion corta en marcha (salto, fantasma, fugaz, piedrecita, burbuja): Widget.qml sube a 12 fps solo mientras dura
function corto(cr) {
  var e = cr.rana.est;
  return e === "prepara" || e === "vuela" || e === "chapuza" || !!cr.fantasma || !!cr.fugaz || !!cr.piedra || !!cr.burbuja ||
         cr.nen[0] >= 0 || cr.nen[1] >= 0 || cr.nen[2] >= 0 || cr.rana.croaT >= 0;
}

// ---- toques ------------------------------------------------------------------------------------------------------------------------
function ascii(s) { return String(s).toUpperCase().replace(/[ÁÀÄ]/g, "A").replace(/[ÉÈË]/g, "E").replace(/[ÍÌÏ]/g, "I").replace(/[ÓÒÖ]/g, "O").replace(/[ÚÙÜ]/g, "U").replace(/Ñ/g, "N"); }
// toques seguidos (hasta ahora, incluido el actual) a menos de r px de (x,y), cada uno a menos de RACHA_S del anterior
function racha(cr, x, y, r) {
  var n = 0, ult = null;
  for (var i = cr.toques.length - 1; i >= 0; i--) {
    var q = cr.toques[i];
    if (ult !== null && ult - q.t > RACHA_S) break;
    if (Math.hypot(q.x - x, q.y - y) > r) break;
    n++; ult = q.t;
  }
  return n;
}
function distPolilinea(pts, x, y) {
  var best = 1e9;
  for (var i = 0; i < pts.length - 1; i++) {
    var ax = pts[i][0], ay = pts[i][1], bx = pts[i + 1][0], by = pts[i + 1][1], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
    var h = l2 > 1e-9 ? clamp(((x - ax) * dx + (y - ay) * dy) / l2, 0, 1) : 0;
    best = Math.min(best, Math.hypot(x - (ax + dx * h), y - (ay + dy * h)));
  }
  return best;
}
// el pez al que se toca: el de la espina mas cercana a menos de 4,5 px (6 px de la cabeza); null si ninguno
function pezEn(st, K, x, y) {
  var best = null, bd = 1e9;
  for (var i = 0; i < st.peces.length; i++) {
    var f = st.peces[i];
    if (f.muriendo || f.apagado >= 1 || f.z > 0.5) continue;
    var pts = K.extension(st, f), d = Math.min(distPolilinea(pts.slice(0, 5), x, y), Math.hypot(pts[0][0] - x, pts[0][1] - y) - 1.5);
    if (d < 4.5 && d < bd) { bd = d; best = f; }
  }
  return best;
}
function cercaOrilla(st, x, y) { return Math.min(x, st.W - x, y, st.H - y) <= 18; }
function textoPez(st, K, f) {
  var dias = Math.floor(K.edadDias(f, st.ahora));
  return [ascii(f.nombre).slice(0, 8), dias + (dias === 1 ? " DIA" : " DIAS")];
}

function lanzarPiedra(cr, st, x, y) {
  // desde la orilla mas cercana hacia dentro, con un poco de sesgo hacia el centro
  var d = [x, st.W - x, y, st.H - y], m = d.indexOf(Math.min.apply(null, d));
  var ang = m === 0 ? 0 : (m === 1 ? Math.PI : (m === 2 ? Math.PI / 2 : -Math.PI / 2));
  var ac = Math.atan2(st.H / 2 - y, st.W / 2 - x);
  var df = ((ac - ang + Math.PI * 3) % (2 * Math.PI)) - Math.PI;
  ang += clamp(df, -0.6, 0.6);
  cr.piedra = { t: 0, x: x, y: y, ang: ang };
}

// Devuelve { tipo, comer }: tipo = "nenufar" | "rana" | "luna" | "fantasma" | "pez" | "piedra" | "comida"; comer = true si el caller debe llamar
// a Koi.tocar (pienso + onda). u = ultimas uniformes (luna). K = koi.js.
function tocar(cr, st, x, y, K, ctx) {
  var i, esNoche = ctx && ctx.noche > 0.5;
  cr.toques.push({ t: cr.t, x: x, y: y });
  if (cr.toques.length > 8) cr.toques.shift();
  // 1) nenufar
  i = sobreNenufar(cr, st, x, y);
  if (i >= 0) {
    hundirNenufar(cr, st, i);
    if (i === 2 && cr.rana.est === "sentada") { empezarSalto(cr, st); return { tipo: "rana", comer: false }; }
    return { tipo: "nenufar", comer: false };
  }
  // 2) luna, de noche: tres toques seguidos
  if (esNoche && !cr.fantasma && cr.luna) {
    var lx = cr.luna[0], ly = cr.luna[1];
    if (Math.hypot(x - lx, y - ly) <= FANTASMA.radioLuna) {
      if (racha(cr, lx, ly, FANTASMA.radioLuna) >= 3) {
        cr.toques.length = 0;
        empezarFantasma(cr, st, [lx, ly]);
        st.ondas.push({ x: lx, y: ly, edad: 0 });
        return { tipo: "fantasma", comer: false };
      }
      return { tipo: "luna", comer: true };
    }
  }
  // 3) pez
  var f = pezEn(st, K, x, y);
  if (f) {
    f.pausa = BURBUJA.pausa;
    var tx = textoPez(st, K, f);
    cr.burbuja = { t: 0, id: f.id, x: f.x, y: f.y, l1: tx[0], l2: tx[1] };
    return { tipo: "pez", comer: false };
  }
  // 4) piedrecita: cinco toques seguidos en el mismo punto de una orilla
  if (!cr.piedra && cercaOrilla(st, x, y) && racha(cr, x, y, 7) >= 5) {
    cr.toques.length = 0;
    lanzarPiedra(cr, st, x, y);
    return { tipo: "piedra", comer: false };
  }
  return { tipo: "comida", comer: true };
}

// ---- uniformes ---------------------------------------------------------------------------------------------------------------------
var VACIO = [0, 0, 0, 0];
function codigo(ch) {
  if (ch >= "A" && ch <= "Z") return ch.charCodeAt(0) - 64;
  if (ch >= "0" && ch <= "9") return 27 + ch.charCodeAt(0) - 48;
  return 0;
}
function linea(s, i) {
  var a = [0, 0, 0, 0];
  for (var k = 0; k < 4; k++) { var ch = s.charAt(i * 4 + k); a[k] = ch ? codigo(ch) : 0; }
  return a;
}
// Completa y retoca u (uniformes de Koi.uniformes + Pu.ajustar). n_renacuajos y cielo los pone el caller en ctx: { ahora, estacionForzada, noche }
function uniformes(cr, st, u, ctx) {
  var r = cr.rana, i;
  cr.l3 = [u.lil3[0], u.lil3[1]];
  cr.ver = u.ver || null;
  cr.luna = [u.luna[0], u.luna[1]];
  // rana: pose sobre la hoja; en el aire / chapuzon, la rana va por su cuenta (ra)
  var ra = VACIO;
  if (r.est === "vuela") {
    var k = clamp(r.t / RANA.vuela, 0, 1), arco = 6 * Math.sin(Math.PI * k);
    ra = [Math.round(r.x0 + (r.x1 - r.x0) * k), Math.round(r.y0 + (r.y1 - r.y0) * k), Math.round(arco), 1];
  } else if (r.est === "chapuza") ra = [r.x1, r.y1, r.t, 2];
  u.ra = ra;
  var pose = poseRana(cr);
  u.lil3 = [u.lil3[0], u.lil3[1], pose, (pose === 3) ? 1 : 0];
  // nenufares: hundidos 1 px (pierden la sombra) un instante tras el toque
  var s0 = cr.nen[0] >= 0 && cr.nen[0] < RANA.sink ? 1 : 0, s1 = cr.nen[1] >= 0 && cr.nen[1] < RANA.sink ? 1 : 0, s2 = cr.nen[2] >= 0 && cr.nen[2] < RANA.sink ? 1 : 0;
  u.nen = [s0, s1, s2, 0];
  if (s0 || s1) u.lily = [u.lily[0], u.lily[1] + s0, u.lily[2], u.lily[3] + s1];
  if (s2) u.lil3 = [u.lil3[0], u.lil3[1] + 1, u.lil3[2], u.lil3[3]];
  // renacuajos (primavera) en la orilla derecha abajo
  var nr = cr.forzar.renacuajos ? (Number(cr.forzar.renacuajos) > 1 ? Number(cr.forzar.renacuajos) : 4) : renacuajos(ctx.ahora, ctx.estacionForzada);
  cr.nr = nr;
  u.cre = [nr, Math.round(st.W * 0.9), Math.round(st.H * 0.72), 3];
  // garza
  var g = cr.garza;
  u.gar = g.act ? [Math.round(garzaX(cr, st)), g.y, g.dir, 1] : VACIO;
  // burbuja de un pez
  var b = cr.burbuja;
  if (b) {
    var n = Math.max(b.l1.length, b.l2.length), bw = 4 * n + 5, bh = BURBUJA.alto;
    var arriba = b.y > bh + 10, bx = clamp(Math.round(b.x - bw / 2), 1, st.W - bw - 1), by = arriba ? Math.round(b.y - 6 - bh) : Math.round(b.y + 7);
    var tail = clamp(Math.round(b.x) - bx, 3, bw - 4);
    u.bur = [bx, by, b.t, n]; u.bur2 = [arriba ? 0 : 1, tail, b.l1.length, b.l2.length];
    u.tx0 = linea(b.l1, 0); u.tx1 = linea(b.l1, 1); u.tx2 = linea(b.l2, 0); u.tx3 = linea(b.l2, 1);
  } else { u.bur = [0, 0, -1, 0]; u.bur2 = VACIO; u.tx0 = VACIO; u.tx1 = VACIO; u.tx2 = VACIO; u.tx3 = VACIO; }
  // piedrecita
  var p = cr.piedra;
  u.pie = p ? [p.x, p.y, p.t, p.ang] : [0, 0, -1, 0];
  // fantasma
  var f = cr.fantasma;
  if (f) {
    var e = espinaFantasma(cr), P = e.p, k2 = f.t / FANTASMA.dur;
    var nace = clamp(1 - f.t / FANTASMA.nace, 0, 1), dis = clamp((f.t - (FANTASMA.dur - FANTASMA.disuelve)) / FANTASMA.disuelve, 0, 1);
    var oro = clamp(Math.min(f.t / 0.8, (FANTASMA.dur - f.t) / 2.5), 0, 1);
    u.gha = [P[0][0], P[0][1], P[1][0], P[1][1]]; u.ghb = [P[2][0], P[2][1], P[3][0], P[3][1]];
    u.ghc = [22, 3.8, 7, 0]; u.ghd = [P[4][0], P[4][1], e.ca, FANTASMA.ccolor];
    u.gpa = [f.x0, f.y0, f.amp, f.freq];
    u.gpb = [f.sh, dis, oro, f.t];
    u.gpc = [nace, f.luna[0], f.luna[1], f.t < 1.0 ? f.t : 9];
  } else { u.gha = VACIO; u.ghb = VACIO; u.ghc = VACIO; u.ghd = VACIO; u.gpa = VACIO; u.gpb = [0, 0, 0, -1]; u.gpc = VACIO; }
  // fugaz
  var fg = cr.fugaz;
  u.fug = fg ? [fg.x0, fg.y0, fg.t, 0] : [0, 0, -1, 0];
  return u;
}

// nombres de todas las uniformes que anade (para Estanque.qml y para las pruebas)
var CLAVES = ["ra", "nen", "cre", "gar", "bur", "bur2", "tx0", "tx1", "tx2", "tx3", "pie", "gha", "ghb", "ghc", "ghd", "gpa", "gpb", "gpc", "fug"];
