.pragma library
// reacciones.js — F4 del plan de la noche (PLAN-KOI-NOCHE-20261210, KOI-F4-REACCIONES-20261210): el estanque reacciona a la tablet
// (DISENO-KOI-20261206 §8.3; ELECCION-FINAL: farolillos C2, fuegos C, luciernagas B). Logica pura: vale en QML y en node (test-f4.js).
//   gota       aviso nuevo en live.json de uke.avisos (o simulado) -> pixel claro + anillos de radio 2 y 4 en el tercio de arriba (evento corto)
//   cargando   agua 14 % hacia #e3a36f + 3 luciernagas B que parpadean despacio (estado largo: shader de calma)
//   musica     nenufares cabecean 1 px, anillo suave cada 2 s bajo el grande, cola +30 % (estado largo: shader de calma); en pausa, calma
//   farolillos C2 todo el dia en FECHAS_FAROLILLOS (D4; F7: en el shader completo, ver pesado())
//   fuegos     C, Nochevieja 00:00-00:10 (evento: shader completo y 12 fps mientras dura)
// Las uniformes salen SIEMPRE con las mismas claves (Widget.qml memoriza la lista de claves cada 20 s).

var FECHAS_FAROLILLOS = ["16-10", "31-12", "22-04", "23-01"];   // dd-mm (D4: Nochevieja, 22-abr, 23-ene); sin ajuste
var GOTA = { dur: 1.7, cola: 3, frescura: 10000 };               // s de animacion; avisos en cola como mucho; ts mas viejo que esto no cuenta
var CARGA = { tinte: 0.14, sube: 4, n: 3 };                        // 14 % hacia el calido en 4 s; 3 luciernagas
var MUSICA = { anillo: 2.0, cola: 1.3, r0: 9, r1: 16 };            // un anillo cada 2 s de radio 9 a 16; cola +30 %
var FUEGOS = { cada: [0.45, 1.3], max: 3, vida: 7, fps: 8 };       // un estallido cada 0,45-1,3 s; 7 fotogramas de vida a 8 fps (fuegos.py)

function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
function rnd(R) { R.seed = (Math.imul(R.seed, 1664525) + 1013904223) >>> 0; return R.seed / 4294967296; }
function rango(R, a, b) { return a + (b - a) * rnd(R); }

function crear(o) {
  o = o || {};
  return { seed: (o.semilla >>> 0) || 1, vigia: vigia(), gotas: [], gota: null, tinte: 0, fue: { b: [], prox: 0 }, fuegosOn: false, t: 0 };
}

// ---- fechas (D4). d = Date local; f = { fecha: "dd-mm" forzada } ----------------------------------------------------------------
function dm(d) { return ("0" + d.getDate()).slice(-2) + "-" + ("0" + (d.getMonth() + 1)).slice(-2); }
function farolillos(d, fecha) { return FECHAS_FAROLILLOS.indexOf(fecha ? String(fecha).slice(0, 5) : dm(d)) >= 0; }
function fuegos(d) { return d.getMonth() === 0 && d.getDate() === 1 && d.getHours() === 0 && d.getMinutes() < 10; }

// ---- avisos nuevos (FUENTES-F3-F4 §2): live.json es un array (mas antiguo primero) con key unica y ts en segundos ---------------------
// La primera carga solo memoriza (no dispara al arrancar ni al reconstruirse la pagina); despues, una gota por cada key no vista con
// ts de hace menos de 10 s (las actualizaciones en sitio conservan la key: no disparan). Las keys vistas se recuerdan (max ~400).
function vigia() { return { cebado: false, vistas: {}, n: 0 }; }
function avisos(v, texto, ahora) {
  var filas = [];
  if (texto) { try { filas = JSON.parse(texto); } catch (e) { return 0; } }   // a medio escribir: no cambia nada
  if (!filas || typeof filas.length !== "number") filas = [];
  var nuevas = 0, i;
  if (v.n > 400) {                                                // olvida las que ya no estan en el fichero (las cerradas no vuelven)
    var quedan = {}, n = 0;
    for (i = 0; i < filas.length; i++) if (filas[i] && filas[i].key !== undefined && v.vistas[String(filas[i].key)]) { quedan[String(filas[i].key)] = true; n++; }
    v.vistas = quedan; v.n = n;
  }
  for (i = 0; i < filas.length; i++) {
    var r = filas[i];
    if (!r || r.key === undefined || r.key === null) continue;
    var k = String(r.key);
    if (v.vistas[k]) continue;
    v.vistas[k] = true; v.n++;
    var ts = Number(r.ts) * 1000;
    if (v.cebado && isFinite(ts) && ts > ahora - GOTA.frescura && ts < ahora + 60000) nuevas++;
  }
  v.cebado = true;
  return nuevas;
}

// ---- gota -----------------------------------------------------------------------------------------------------------------------------
function gota(R, st) { if (R.gotas.length < GOTA.cola) R.gotas.push(1); }
function sacarGota(R, st) {
  R.gotas.shift();
  R.gota = { x: Math.round(rango(R, 12, st.W - 12)), y: Math.round(rango(R, 5, Math.max(6, st.H / 3 - 2))), edad: 0 };
}

// ---- paso ------------------------------------------------------------------------------------------------------------------------------
// ctx = { reloj (s), cargando, musica, farolillos, fuegos, viento (F7: [vx, vy] px/s de clima.ven; opcional) }
function step(R, st, dt, ctx) {
  R.t = ctx.reloj;
  if (R.gota) { R.gota.edad += dt; if (R.gota.edad > GOTA.dur) R.gota = null; }
  if (!R.gota && R.gotas.length) sacarGota(R, st);
  var obj = ctx.cargando ? CARGA.tinte : 0;
  R.tinte += clamp(obj - R.tinte, -CARGA.tinte * dt / CARGA.sube, CARGA.tinte * dt / CARGA.sube);
  st.ampCola = ctx.musica ? MUSICA.cola : 1;
  pasoFuegos(R, st, dt, !!ctx.fuegos);
  pasoFarolillos(R, st, dt, ctx);
}
// F7: los farolillos derivan muy despacio (FAROL_V ~ 1 px de arte cada 3,5 s) hacia donde sopla el viento (ctx.viento = clima.ven, px/s); sin
// viento (< 3 km/h) cada uno da una vuelta lenta (150 s). La velocidad se acerca a la del viento en ~20 s, asi que al tocar la orilla rebotan
// suave (la componente que choca se invierte) y vuelven poco a poco: con viento constante acaban meciendose junto a la orilla de sotavento.
// Los nenufares los aparta Re.uniformes (alli estan sus posiciones de este fotograma).
var FAROL_SEP = 20, FAROL_V = 0.28, FAROL_RELAJA = 20, FAROL_SIN_VIENTO = 0.45, FAROL_VUELTA = 150;
function bordesFarol(st) { return [2, 2, st.W - 9, st.H - 7 - 13]; }   // esquina del sprite 7x7 con su reflejo (12 filas) dentro
function pasoFarolillos(R, st, dt, ctx) {
  if (!ctx.farolillos) { R.far = null; return; }
  var i, f, B = bordesFarol(st);
  if (!R.far) { R.far = []; for (i = 0; i < 3; i++) R.far.push({ x: FAROL[i][0] * st.W, y: FAROL[i][1] * st.H, vx: 0, vy: 0 }); }
  var v = ctx.viento, s = v ? Math.sqrt(v[0] * v[0] + v[1] * v[1]) : 0, k = Math.min(1, dt / FAROL_RELAJA);
  for (i = 0; i < 3; i++) {
    f = R.far[i];
    var dx, dy;
    if (s > FAROL_SIN_VIENTO) { dx = v[0] / s; dy = v[1] / s; }
    else { var a = (ctx.reloj || 0) * 2 * Math.PI / FAROL_VUELTA + i * 2.1; dx = Math.cos(a); dy = Math.sin(a); }
    f.vx += (dx * FAROL_V - f.vx) * k; f.vy += (dy * FAROL_V - f.vy) * k;
    f.x += f.vx * dt; f.y += f.vy * dt;
    if (f.x < B[0]) { f.x = B[0]; f.vx = Math.abs(f.vx); } else if (f.x > B[2]) { f.x = B[2]; f.vx = -Math.abs(f.vx); }
    if (f.y < B[1]) { f.y = B[1]; f.vy = Math.abs(f.vy); } else if (f.y > B[3]) { f.y = B[3]; f.vy = -Math.abs(f.vy); }
  }
}
// aparta un farol (esquina x, y; centro +3) de un nenufar (cx, cy, r): fuera del circulo r + 6 y con la velocidad hacia dentro invertida
function apartar(f, cx, cy, r) {
  var dx = f.x + 3 - cx, dy = f.y + 3 - cy, d = Math.sqrt(dx * dx + dy * dy), m = r + 6.5;
  if (d >= m) return;
  if (d < 1e-6) { dx = 1; dy = 0; d = 1; }
  var nx = dx / d, ny = dy / d, vn = f.vx * nx + f.vy * ny;
  f.x = cx + nx * m - 3; f.y = cy + ny * m - 3;
  if (vn < 0) { f.vx -= 2 * vn * nx; f.vy -= 2 * vn * ny; }
}
function pasoFuegos(R, st, dt, on) {
  var F = R.fue, i;
  R.fuegosOn = on;
  for (i = F.b.length - 1; i >= 0; i--) { F.b[i].edad += dt; if (F.b[i].edad * FUEGOS.fps >= FUEGOS.vida) F.b.splice(i, 1); }
  if (!on) { F.prox = 0; return; }
  F.prox -= dt;
  if (F.prox <= 0 && F.b.length < FUEGOS.max) {
    var tipo = Math.floor(rnd(R) * 3), r = tipo === 0 ? rango(R, 7, 9.5) : (tipo === 1 ? rango(R, 6, 8) : rango(R, 4, 6));
    F.b.push({ x: Math.round(rango(R, 16, st.W - 16)), y: Math.round(rango(R, 10, st.H * 0.62)), r: Math.round(r), tipo: tipo, edad: 0 });
    F.prox = rango(R, FUEGOS.cada[0], FUEGOS.cada[1]);
  }
}
// animacion corta en marcha: Widget.qml sube a 12 fps mientras dura
function corto(R) { return !!R.gota || R.gotas.length > 0 || R.fuegosOn || R.fue.b.length > 0; }
// algo que solo pinta el shader completo (pond.frag.qsb): los fuegos
// F7: tambien los farolillos (sus 4 fechas): en el shader de calma costaban GPU todos los dias aunque no los hubiera (KOI-F7-ARREGLOS)
function pesado(R) { return R.fuegosOn || R.fue.b.length > 0 || !!R.far; }

// ---- luciernagas: 3 que vagan despacio (~2 px/s) y parpadean (ciclo de 4,5-6 s: encendida, tenue, apagada, tenue) ---------------------
var LUC = [[0.17, 0.24], [0.83, 0.72], [0.40, 0.84]];   // maqueta_b «luciernagas» (10,7) (50,22) (24,25) en 60x30
function luciernaga(i, t, W, H) {
  var x = LUC[i][0] * W + 14 * Math.sin(t * 0.13 + i * 2.0) + 5 * Math.sin(t * 0.31 + i);
  var y = LUC[i][1] * H + 5 * Math.sin(t * 0.17 + i * 1.3) + 2 * Math.sin(t * 0.43 + i * 0.7);
  var P = 4.5 + i * 0.7, u = ((t + i * 1.9) / P) % 1, b = u < 0.45 ? 2 : (u < 0.55 ? 1 : (u < 0.85 ? 0 : 1));
  return [clamp(Math.round(x), 3, W - 4), clamp(Math.round(y), 3, H - 5), b];
}

// ---- uniformes (siempre las mismas claves) ---------------------------------------------------------------------------------------------
// got = gota x, y, edad (-1 nada) · car = tinte calido, n de luciernagas, brillos (b0 + 3 b1 + 9 b2) · lu0 = x0 y0 x1 y1 · lu1 = x2 y2
// mus = anillo de la musica x, y, radio, fuerza (0 nada) · far = n de farolillos (0/3) · fa0 = x0 y0 x1 y1 · fa1 = x2 y2 (esquina del sprite 7x7)
// fu0..fu2 = estallido cx, cy, r + 16 * tipo (0 peonia 1 palmera 2 anillo), fotograma de vida (-1 nada)
var FAROL = [[0.20, 0.36], [0.60, 0.50], [0.86, 0.10]];   // esquinas de los 3 farolillos (naranja, coral, crema), lejos de nenufares y luna
function uniformes(R, st, u, ctx) {
  var W = st.W, H = st.H, t = ctx.reloj, i;
  var g = R.gota;
  u.got = g ? [g.x, g.y, Math.round(g.edad * 8) / 8, 0] : [0, 0, -1, 0];
  var tin = Math.round(R.tinte * 100) / 100, n = Math.min(CARGA.n, Math.ceil(R.tinte / CARGA.tinte * CARGA.n - 0.01));
  var l = [], cod = 0;
  for (i = 0; i < 3; i++) { l.push(i < n ? luciernaga(i, t, W, H) : [0, 0, 0]); cod += l[i][2] * Math.pow(3, i); }
  u.car = [tin, n > 0 ? n : 0, n > 0 ? cod : 0, 0];
  u.lu0 = n > 0 ? [l[0][0], l[0][1], l[1][0], l[1][1]] : [0, 0, 0, 0];
  u.lu1 = n > 0 ? [l[2][0], l[2][1], 0, 0] : [0, 0, 0, 0];
  if (ctx.musica) {
    var k = (t % MUSICA.anillo) / MUSICA.anillo;
    u.mus = [u.lily[0], u.lily[1], Math.round(MUSICA.r0 + (MUSICA.r1 - MUSICA.r0) * k), Math.round((1 - k) * 0.5 * 20) / 20];
    // cabeceo: cada nenufar baja 1 px medio segundo de cada segundo, desfasados (el hundido por un toque ya lleva su +1)
    var b = function (j) { return Math.floor(t * 2 + j) % 2 === 0 ? 1 : 0; };
    var n0 = u.nen ? u.nen : [0, 0, 0, 0];
    u.lily = [u.lily[0], u.lily[1] + (n0[0] ? 0 : b(0)), u.lily[2], u.lily[3] + (n0[1] ? 0 : b(1))];
    if (u.lil3) u.lil3 = [u.lil3[0], u.lil3[1] + (n0[2] ? 0 : b(0)), u.lil3[2], u.lil3[3]];
    if (u.ver && u.ver[0]) u.ver = [u.ver[0], u.ver[1] + b(1), u.ver[2], u.ver[3] + (u.ver[2] ? b(0) : 0)];
  } else u.mus = [0, 0, 0, 0];
  if (ctx.farolillos) {
    var p = [], B = bordesFarol(st), L = u.lily, l3 = u.lil3, vr = u.ver;
    if (!R.far) pasoFarolillos(R, st, 0, ctx);
    for (i = 0; i < 3; i++) {
      var f = R.far[i];
      if (L) { apartar(f, L[0], L[1], 8); apartar(f, L[2], L[3], 5); }
      if (l3) apartar(f, l3[0], l3[1], 8);
      if (vr && vr[0]) apartar(f, vr[0], vr[1], 6);
      if (vr && vr[2]) apartar(f, vr[2], vr[3], 6);
      f.x = clamp(f.x, B[0], B[2]); f.y = clamp(f.y, B[1], B[3]);
    }
    // F7: >= FAROL_SEP px entre centros (el shader solo pinta el farol mas cercano a cada pixel): el que llega despues se aparta y rebota
    for (i = 0; i < 3; i++) for (var j = i + 1; j < 3; j++) {
      var a = R.far[i], b2 = R.far[j];
      apartar(b2, a.x + 3, a.y + 3, FAROL_SEP - 6.5);
      b2.x = clamp(b2.x, B[0], B[2]); b2.y = clamp(b2.y, B[1], B[3]);
      if (Math.hypot(b2.x - a.x, b2.y - a.y) < FAROL_SEP - 0.5) apartar(a, b2.x + 3, b2.y + 3, FAROL_SEP - 6.5);
      a.x = clamp(a.x, B[0], B[2]); a.y = clamp(a.y, B[1], B[3]);
    }
    for (i = 0; i < 3; i++) p.push([Math.round(R.far[i].x), Math.round(R.far[i].y)]);
    u.far = [3, 0, 0, 0]; u.fa0 = [p[0][0], p[0][1], p[1][0], p[1][1]]; u.fa1 = [p[2][0], p[2][1], 0, 0];
  } else { u.far = [0, 0, 0, 0]; u.fa0 = [0, 0, 0, 0]; u.fa1 = [0, 0, 0, 0]; }
  for (i = 0; i < FUEGOS.max; i++) {
    var e = R.fue.b[i];
    u["fu" + i] = e ? [e.x, e.y, e.r + 16 * e.tipo, Math.min(FUEGOS.vida - 1, Math.floor(e.edad * FUEGOS.fps))] : [0, 0, 0, -1];
  }
  return u;
}
