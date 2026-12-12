.pragma library
// pondu.js — uniformes extra del shader G3 (pond.frag). Parte de lo que da Koi.uniformes y lo completa/sustituye:
// peces B (variedad, etapa; la espina y el angulo de cola vienen de koi.js + giro.js), rana, loto de la hoja, luna (fase), libelula.
// Campos que lee de koi.js con valores por defecto: f.variedad (string), f.etapa, f.genes.semilla, f.z, f.tumbado, f.k, f.apagado,
// st.lily, st.luna, st.lotos[], st.hundiendo, st.huevos, st.t (s).

var ORDEN_V = ["kohaku", "sanke", "showa", "ogon", "tancho", "asagi", "karasu", "bekko"];
var COD_ETAPA = { alevin: 0, joven: 1, adulto: 2, viejo: 3 };
var LARGO = { joven: 11, adulto: 22, viejo: 25 };

// F7: rumbo a sotavento del viento (px/s hacia donde va) en 8 pasos -> dx + 1 + 3 (dy + 1) (4 = sin viento); el shader pone las crestas de traves
function sotavento(v) {
  if (!v || !(Math.abs(v[0]) + Math.abs(v[1]) > 1e-6)) return 4;
  var k = Math.round(Math.atan2(v[1], v[0]) / (Math.PI / 4)), a = k * Math.PI / 4;
  return Math.round(Math.cos(a)) + 1 + 3 * (Math.round(Math.sin(a)) + 1);
}
function rnd(v) { return Math.round(v); }

// libelula (DISENO 8.2): entra por un borde en tramos rectos cortos y rapidos (90 px/s) con pausas (1,2-2,6 s), se posa 20 s en el
// nenufar pequeno (sin sombra) y se va por otro borde; luego falta un rato. Todo es funcion del tiempo (st.t, s): no depende de los fps.
// Ciclo de LIB_CICLO s con semilla por ciclo. Devuelve [x, y, visible, posada].
var LIB_CICLO = 45, LIB_VEL = 90;   // px de arte/s en vuelo
function hashN(k, i) { var x = Math.sin(k * 127.1 + i * 311.7) * 43758.5453; return x - Math.floor(x); }
function borde(k, i, W, H) {
  var lado = Math.floor(hashN(k, i) * 3), r = hashN(k, i + 1);
  if (lado === 0) return [-8, 6 + r * (H * 0.6)];
  if (lado === 1) return [W + 2, 6 + r * (H * 0.6)];
  return [10 + r * (W - 20), -7];
}
function libelula(t, W, H, lily, sem, posaEn) {
  var k = Math.floor(t / LIB_CICLO), tc = t - k * LIB_CICLO, i;
  k += (sem || 0) * 1000;
  var posa = posaEn ? [posaEn[0] - 3, posaEn[1] - 3] : [lily.sx - 3, lily.sy - 3];
  var pts = [borde(k, 1, W, H)];
  var n = 3 + Math.floor(hashN(k, 3) * 2);                     // 3-4 tramos hasta el nenufar
  for (i = 0; i < n - 1; i++) {                                  // se acerca al nenufar a saltos, con desvios de +-16 px
    var f = (i + 1) / n;
    pts.push([Math.max(6, Math.min(W - 12, pts[0][0] + (posa[0] - pts[0][0]) * f + (hashN(k, 10 + i) - 0.5) * 32)),
              Math.max(6, Math.min(H - 10, pts[0][1] + (posa[1] - pts[0][1]) * f + (hashN(k, 20 + i) - 0.5) * 32))]);
  }
  pts.push(posa);
  var seg = [];                                                  // [desde, hasta, duracion del vuelo, pausa despues]
  var vuelo = function (a, b) { return Math.max(0.25, Math.sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1])) / LIB_VEL); };
  for (i = 0; i < pts.length - 1; i++) seg.push([pts[i], pts[i + 1], vuelo(pts[i], pts[i + 1]), i < pts.length - 2 ? 1.2 + hashN(k, 30 + i) * 1.4 : 20]);
  var fuera = borde(k, 42, W, H), sal = [(posa[0] + fuera[0]) / 2 + (hashN(k, 40) - 0.5) * 30, Math.max(6, Math.min(H - 10, (posa[1] + fuera[1]) / 2 + (hashN(k, 41) - 0.5) * 20))];
  seg.push([posa, sal, vuelo(posa, sal), 1.0 + hashN(k, 43)]);
  seg.push([sal, fuera, vuelo(sal, fuera), 0]);
  for (i = 0; i < seg.length; i++) {
    var sg = seg[i];
    if (tc < sg[2]) { var a = tc / sg[2]; a = a * a * (3 - 2 * a); return [rnd(sg[0][0] + (sg[1][0] - sg[0][0]) * a), rnd(sg[0][1] + (sg[1][1] - sg[0][1]) * a), 1, 0]; }
    tc -= sg[2];
    if (tc < sg[3]) return [rnd(sg[1][0]), rnd(sg[1][1]), 1, sg[3] >= 20 ? 1 : 0];
    tc -= sg[3];
  }
  return [0, 0, 0, 0];                                           // fuera hasta el siguiente ciclo
}

// fase de la luna 0 nueva .5 llena, a partir de la fecha (lunacion media 29,530588 dias, luna nueva de referencia 6-ene-2000 18:14 UTC)
function faseLuna(ms) {
  var ref = Date.UTC(2000, 0, 6, 18, 14) , sin = 29.530588 * 86400000;
  var f = ((ms - ref) % sin) / sin;
  return f < 0 ? f + 1 : f;
}

function ajustar(u, st, K, ctx) {
  var i, W = st.W, H = st.H, t = st.t, quieto = ctx.fijo;
  var wn = u.mom[1], wt = u.mom[0];
  var dr = quieto ? 0 : 1;
  // nenufares: el de la rana
  var l3x = rnd(W * 0.4906) + (dr ? Math.round(Math.sin(t * 0.10 + 4)) : 0), l3y = rnd(H * 0.175) + (dr ? Math.round(Math.sin(t * 0.08 + 5)) : 0);
  var pose = 0, anillo = 0, tau = t % 10;
  if (ctx.fijo) pose = (t % 6 > 0.5) ? 0 : 1;
  else if (tau < 0.5) pose = 1;
  else if (tau >= 6 && tau < 8.4) { var s = Math.floor((tau - 6) / 0.6); pose = (s % 2 === 0) ? 2 : 3; anillo = pose === 3 ? 1 : 0; }
  if (wn > 0.6) pose = 0;
  u.lil3 = [l3x, l3y, pose, anillo];
  // loto de la hoja: se cierra al anochecer, se abre al amanecer
  var cierre = Math.max(wn, wt * 0.5), est = cierre < 0.2 ? 3 : (cierre < 0.35 ? 2 : (cierre < 0.5 ? 1 : (cierre < 0.7 ? 0 : 4)));
  var paso = Math.floor(ctx.reloj * 2) % 16, dest = (est === 3 && paso >= 1 && paso <= 3) ? paso : 0;
  if (ctx.fijo) { est = 3; dest = 0; }
  // F2: cerrado en otono e invierno (final.py LOTO_ESTACION) y a mediodia con calor (DISENO §9)
  var cl = ctx.clima;
  if (cl && !ctx.fijo && (cl.cerrado || (cl.calor && cl.mediodia))) { est = 4; dest = 0; }
  u.loto = [est, dest, 0, 0];
  // F2: nenufares de verano (el 1.o con el 2.o loto); entran de uno en uno con el peso del verano (transicion de 7 dias)
  var pv = cl ? cl.verano || 0 : 0, L = st.lily;
  u.ver = [pv > 0.3 && L.vx !== undefined ? L.vx : 0, pv > 0.3 ? L.vy : 0, pv > 0.6 && L.wx !== undefined ? L.wx : 0, pv > 0.6 ? L.wy : 0];
  // F2: lluvia, relampago (tormenta: un destello de 0,25 s cada 20-45 s, sin rafagas) y crestas de viento
  var flash = 0;
  if (cl && cl.tormenta && !quieto) {
    var kv = Math.floor(ctx.reloj / 45), tf = 6 + hashN(kv, 77) * 25, dt0 = ctx.reloj - kv * 45 - tf;
    if (dt0 >= 0 && dt0 < 0.25) flash = 1;
  }
  u.llu = cl ? [Math.round(cl.llueve * 20) / 20, flash, Math.round(cl.crestas * 20) / 20, sotavento(cl.ven)] : [0, 0, 0, 4];
  // F2: camino de piedras, una por generacion (koi.js: piedras)
  u.cam = [K.piedras ? K.piedras(st) : 5, 0, 0, 0];
  // luna
  u.luna = [st.luna.x, st.luna.y, wn, ctx.faseLuna];
  // libelula (de dia). F2: no sale con frio (< 10 °C: final.py solo la pone de templado para arriba); con >= 20 °C, una segunda
  // (DISENO §9: «mas libelulas»), desfasada medio ciclo y que se posa en otro nenufar
  var dia = (wn < 0.5 && wt < 0.9) ? 1 : 0, tC = ctx.temp === undefined || ctx.temp === null ? 15 : ctx.temp;
  if (tC < 10) dia = 0;
  if (ctx.fijo) u.lib = [rnd(W * 0.594), rnd(H * 0.45), dia, 0];
  else { var lb = libelula(t, W, H, st.lily); u.lib = [lb[0], lb[1], dia && lb[2], lb[3]]; }
  if (!ctx.fijo && dia && tC >= 20) {
    var posa2 = u.ver[2] ? [u.ver[2], u.ver[3]] : [st.lily.bx + 5, st.lily.by + 5];
    var lb2 = libelula(t + LIB_CICLO / 2, W, H, st.lily, 1, posa2); u.lib2 = [lb2[0], lb2[1], lb2[2], lb2[3]];
  } else u.lib2 = [0, 0, 0, 0];
  // peces: variedad, etapa, anchos B y angulo de cola
  var peces = st.peces.slice().sort(function (a, b) { return b.z - a.z; });
  for (i = 0; i < 6; i++) {
    var f = peces[i], s = "f" + i;
    if (!f || f.apagado >= 1) continue;
    var dm = K.dims(f), vr = ORDEN_V.indexOf(f.variedad); if (vr < 0) vr = 0;
    var et = COD_ETAPA[f.etapa] || 2, w = dm.w, cola = dm.cola;
    if (f.etapa === "joven") { w = 2.2 * dm.esc * (1 - 0.35 * f.tumbado); cola = 4.5 * dm.esc; }
    if (f.etapa === "viejo") w = 4.6 * dm.esc * (1 - 0.35 * f.tumbado);
    // koi.js (con giro.js) ya puso la espina de 5 puntos: a = p0 p1, b = p2 p3, d.xy = p4, d.z = angulo de la aleta caudal.
    // Aqui: c = largo, ancho, cola, z · d.w = etapa*16 + variedad · e = apagado, ojo cerrado, semilla, tumbado
    var d0 = u[s + "d"];
    u[s + "c"] = [dm.largo, w, cola, f.z];
    u[s + "d"] = [d0[0], d0[1], d0[2], et * 16 + vr];
    u[s + "e"] = [f.apagado || 0, f.ojoCerrado || 0, ((f.genes && f.genes.semilla) || f.semilla || 1) % 97, f.tumbado || 0];
  }
  // estaciones y clima (clima.js, calculado cada ~20 s en Widget.qml): uniformes que cambian muy rara vez. El viento mueve hojas, petalos,
  // nubes y copos con una deriva acumulada a pasos del agua (0,25 s): nada pide mas fps.
  if (cl) {
    var dv = st._dv;
    if (!dv) dv = st._dv = { t: Math.floor(ctx.reloj / 0.25) * 0.25, x: 0, y: 0 };
    var tq = Math.floor(ctx.reloj / 0.25) * 0.25, dtq = Math.min(2, tq - dv.t);
    if (dtq > 0 && !quieto) { dv.x = (dv.x + cl.ven[0] * dtq) % 4096; dv.y = (dv.y + cl.ven[1] * dtq) % 4096; }
    dv.t = tq;
    u.amb = cl.amb; u.amb2 = cl.amb2; u.hie = cl.hie; u.est = cl.est;
    u.ven = [Math.round(dv.x * 4) / 4, Math.round(dv.y * 4) / 4, cl.ven[2], quieto ? 0 : cl.ven[0]];
  }
  return u;
}
