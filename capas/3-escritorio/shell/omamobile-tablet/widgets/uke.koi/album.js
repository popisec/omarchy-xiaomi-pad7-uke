.pragma library
// album.js — F5 de uke.koi (KOI-F5-ALBUM-20261210; decision D3 del dueno): el album dentro del estanque. Logica pura (node test-f5.js, tambien
// dentro de node test.js); el dibujo va en el shader completo (pond.frag, `album`, solo con -DT2FULL) con las uniformes de aqui.
//   entrar   pulsacion larga (>= 0,6 s) en el agua (no sobre un pez ni un nenufar: ya tienen su toque)
//   salir    toque en el tercio central, pulsacion larga, 30 s sin tocar, pantalla apagada o widget fuera de la vista (Widget.qml)
//   al abrir el agua baja al 55 % en 0,4 s y los peces y criaturas se quedan quietos detras (Widget.qml no llama a sus step)
//   ficha    el koi a tamano adulto con su variedad y sus manchas (genes: variedad + semilla, el mismo dibujo que en el agua), de lado,
//            nadando en el sitio (solo ondula la cola); debajo, con la fuente 3x5 del atlas: nombre, fechas («6 DIC - 4 FEB» o «6 DIC -»),
//            variedad y «GEN N». Raros (karasu, tancho): marco dorado tramado de 1 px.
//   orden    vivos por edad (mayor primero) y luego los que vivieron (el mas reciente primero)
//   pasar    toque en el tercio izquierdo / derecho (sin deslizar: el inicio usa el deslizamiento lateral para cambiar de pagina)
//   puntos   de pagina debajo (maximo 9; con mas, «3/14»)
// API: crear(K, st, ahora) · step(al, dt) -> sigue · tocar(al, x, W) -> "anterior"|"siguiente"|"cerrar" · cerrar(al) · uniformes(al, st, u, K)
//      orden(filas) · fechas(fila) · codigo(ch) · empaquetar(texto, n) · ficha(al, W, H) · historiaPrueba(K, ahora, W, H)

var ABRE = 0.4;          // s en oscurecer / aclarar
var OCIO = 30;           // s sin tocar: se cierra solo
var OSCURO = 0.45;       // el agua baja al 55 %
var MAXPUNTOS = 9;
var VEL_COLA = 5.5;      // rad/s de la fase de la onda (giro.js): nado tranquilo en el sitio
var MESES = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"];
var ORDEN_V = ["kohaku", "sanke", "showa", "ogon", "tancho", "asagi", "karasu", "bekko"];   // = pondu.js (codigo de variedad del shader)
var CLAVES = ["alb", "alc", "alx", "alp", "at0", "at1", "at2", "at3", "at4", "at5", "apa", "apb", "apc", "apd", "ape"];

// ---- orden y textos --------------------------------------------------------------------------------------------------------------
function orden(filas) {
  var vivos = filas.filter(function (f) { return f.vivo; }), muertos = filas.filter(function (f) { return !f.vivo; });
  vivos.sort(function (a, b) { return a.nacimiento - b.nacimiento || a.id - b.id; });
  muertos.sort(function (a, b) { return b.muerte - a.muerte || b.id - a.id; });
  return vivos.concat(muertos);
}
function dia(ms) { var d = new Date(ms); return d.getDate() + " " + MESES[d.getMonth()]; }
function fechas(f) { return dia(f.nacimiento) + " -" + (f.muerte ? " " + dia(f.muerte) : ""); }
// fuente 3x5 del atlas (atlas.py): 0 espacio, 1-26 A-Z, 27-36 0-9, 37 guion, 38 barra; lo demas, espacio (las tildes pierden la tilde)
function codigo(ch) {
  var c = String(ch).toUpperCase();
  if (c.normalize) c = c.normalize("NFD").charAt(0);
  if (c >= "A" && c <= "Z") return c.charCodeAt(0) - 64;
  if (c >= "0" && c <= "9") return c.charCodeAt(0) - 48 + 27;
  if (c === "-") return 37;
  if (c === "/") return 38;
  return 0;
}
// n vec4 con 2 letras por componente (c0 + 40 c1 <= 1599: exacto tambien en mediump)
function empaquetar(s, n) {
  var out = [], i, k;
  for (i = 0; i < n; i++) {
    var v = [0, 0, 0, 0];
    for (k = 0; k < 4; k++) {
      var j = i * 8 + k * 2;
      v[k] = (j < s.length ? codigo(s.charAt(j)) : 0) + 40 * (j + 1 < s.length ? codigo(s.charAt(j + 1)) : 0);
    }
    out.push(v);
  }
  return out;
}
function ancho(s) { return s.length ? s.length * 4 - 1 : 0; }

// ---- estado ------------------------------------------------------------------------------------------------------------------------
function crear(K, st, ahora) {
  return { filas: orden(K.album(st)), i: 0, k: 0, abierto: true, ocio: 0, fase: 0, pez: null, ahora: ahora };
}
function cerrar(al) { if (al) al.abierto = false; }
// devuelve false cuando ya se ha cerrado del todo (Widget.qml lo suelta)
function step(al, dt) {
  if (!al) return false;
  al.fase = (al.fase + VEL_COLA * dt) % 6283.185307179586;
  if (al.abierto) {
    al.k = Math.min(1, al.k + dt / ABRE);
    al.ocio += dt;
    if (al.ocio >= OCIO) al.abierto = false;
    return true;
  }
  al.k = Math.max(0, al.k - dt / ABRE);
  return al.k > 0;
}
function tocar(al, x, W) {
  al.ocio = 0;
  var n = al.filas.length;
  if (x < W / 3 && n > 1) { al.i = (al.i - 1 + n) % n; return "anterior"; }
  if (x > W * 2 / 3 && n > 1) { al.i = (al.i + 1) % n; return "siguiente"; }
  if (x < W / 3 || x > W * 2 / 3) return "nada";   // una sola ficha: los lados no hacen nada
  al.abierto = false;
  return "cerrar";
}

// ---- disposicion de la ficha (pixeles de arte) -------------------------------------------------------------------------------------
// caja: borde de 1 px con las esquinas cortadas; franja del pez de 12 px; tres lineas de 5 px cada 6 px; debajo (2 px) los puntos
function ficha(al, W, H) {
  var f = al.filas[al.i] || null;
  if (!f) return null;
  var l1 = String(f.nombre || "").toUpperCase().slice(0, 8), l2 = fechas(f), l3 = (f.variedad || "").toUpperCase() + " GEN " + (f.gen || 1);
  l2 = l2.slice(0, 16); l3 = l3.slice(0, 16);
  var w = Math.max(ancho(l1), ancho(l2), ancho(l3), 34) + 8, h = 33;
  var n = al.filas.length, pag = n > MAXPUNTOS ? (al.i + 1) + "/" + n : "";
  var x0 = Math.floor((W - w) / 2), y0 = Math.max(1, Math.floor((H - h - 5) / 2));
  var cx = x0 + w / 2;
  return { fila: f, l1: l1, l2: l2, l3: l3, pag: pag, x0: x0, y0: y0, w: w, h: h,
           lx: [Math.floor(cx - ancho(l1) / 2), Math.floor(cx - ancho(l2) / 2), Math.floor(cx - ancho(l3) / 2)], ly: y0 + 13,
           pez: [Math.round(cx + 12), y0 + 6],   // cabeza (mira a la derecha); cuerpo + cola = 29 px hacia la izquierda
           puntos: n <= MAXPUNTOS && n > 1 ? n : 0,
           px: n > MAXPUNTOS ? Math.floor(cx - ancho(pag) / 2) : Math.floor(cx - (n * 4 - 2) / 2), py: y0 + h + 2 };
}

// pez de la ficha: un modelo adulto quieto (koi.js + giro.js); solo avanza la fase de la onda, que con env() de giro.js solo mueve la cola
function pezFicha(al, K, fi) {
  var f = fi.fila;
  if (!al.pez || al.pez.id !== f.id || al.pez.x !== fi.pez[0] || al.pez.y !== fi.pez[1])
    al.pez = { id: f.id, etapa: "adulto", k: 1, z: 0, tumbado: 0, apagado: 0, x: fi.pez[0], y: fi.pez[1], ang: 0, curva: 0, fase: 0, cu: null };
  return al.pez;
}

var CERO = [0, 0, 0, 0];   // F7: el mismo array para todas (nadie lo modifica: Widget.qml solo lo compara y lo copia a un vector4d)
function ceros(u) { for (var i = 0; i < CLAVES.length; i++) u[CLAVES[i]] = CERO; return u; }

// siempre las mismas claves (Widget.qml memoriza la lista): con el album cerrado, ceros (y el shader no hace nada)
function uniformes(al, st, u, K) {
  if (!al || al.k <= 0) return ceros(u);
  var fi = ficha(al, st.W, st.H);
  if (!fi) return ceros(u);
  var f = fi.fila, raro = f.variedad === "karasu" || f.variedad === "tancho";
  u.alb = [Math.round(al.k * 100) / 100, raro ? 1 : 0, fi.puntos, al.i];
  u.alc = [fi.x0, fi.y0, fi.w, fi.h];
  u.alx = [fi.lx[0], fi.lx[1], fi.lx[2], fi.ly];
  u.alp = [fi.px, fi.py, fi.pag ? 1 : 0, 0];
  var a = empaquetar(fi.l1, 1), b = empaquetar(fi.l2, 2), c = empaquetar(fi.l3, 2), d = empaquetar(fi.pag, 1);
  u.at0 = a[0]; u.at1 = b[0]; u.at2 = b[1]; u.at3 = c[0]; u.at4 = c[1]; u.at5 = d[0];
  // pez: mismas uniformes que un pez del agua (koi.js uniformes + pondu.js): a = p0 p1, b = p2 p3, c = largo ancho cola z, d = p4 + aleta + etapa*16+variedad,
  // e = apagado, ojo, semilla, tumbado. Adulto: largo 22, ancho 3,8, cola 7 (koi.js ETAPAS.adulto)
  var m = pezFicha(al, K, fi), p = K.espina(m, m.x, m.y);
  m.cu.fase = al.fase;
  p = K.espina(m, m.x, m.y);
  var vr = ORDEN_V.indexOf(f.variedad); if (vr < 0) vr = 0;
  var sem = ((f.genes && f.genes.semilla) || 1) % 97;
  u.apa = [p[0][0], p[0][1], p[1][0], p[1][1]];
  u.apb = [p[2][0], p[2][1], p[3][0], p[3][1]];
  u.apc = [22, 3.8, 7, 0];
  u.apd = [p[4][0], p[4][1], p.ca, 2 * 16 + vr];
  u.ape = [0, 0, sem, 0];
  return u;
}

// ---- historia simulada (solo para probar: ajuste `albumPrueba`) ----------------------------------------------------------------------
// 6 meses de estanque con la logica real de koi.js (dias sin mirar: las muertes son en silencio y dejan recuerdo), desde una fecha fija y
// con una semilla fija, asi sale siempre la misma; despues se corre en el tiempo para que acabe hoy. HIST_SEMILLA se eligio (test-f5.js)
// para que haya varios muertos y un raro.
var HIST_T0 = 1781092800000;    // 10-jun-2026 12:00 UTC
var HIST_DIAS = 183;
var HIST_SEMILLA = 16;          // elegida con test-f5.js: 6 vivos, 14 muertos (uno tancho), 10 generaciones
function simular(K, semilla, W, H) {
  var DIA = 86400000;
  var st = K.crear(W || 210, H || 74, { semilla: semilla, ahora: HIST_T0, edades: [12, 16] });
  for (var d = 1; d <= HIST_DIAS; d++) {
    if (d % 2 === 0) K.alimentarHoy(st);   // de comer un dia de cada dos (sin mirarlo: las muertes van en silencio, como en una ausencia)
    K.ponerAlDia(st, HIST_T0 + d * DIA);
  }
  return st;
}
function resumen(K, st) {
  var f = K.album(st), m = f.filter(function (x) { return !x.vivo; });
  return { vivos: f.length - m.length, muertos: m.length, raros: f.filter(function (x) { return x.raro; }).length, gen: st.generaciones };
}
// estado guardado (formato de koi.js guardar) corrido para que su ultimo dia sea el de `ahora`
function correr(o, dms) {
  var dd = Math.round(dms / 86400000), dm = dd * 1440, r = JSON.parse(JSON.stringify(o));
  r.ah += dm; r.vd += dd; r.ud += dd; r.cd += dd; r.pd += dd; r.up += dd;
  if (r.gz) r.gz += dm;
  r.p.forEach(function (p) { p[2] += dm; });
  r.h.forEach(function (h) { h[0] += dd; });
  r.r.forEach(function (x) { x[2] += dm; x[3] += dm; });
  return r;
}
function historiaPrueba(K, ahora, W, H, semilla) {
  var st = simular(K, semilla || HIST_SEMILLA || 1, W, H);
  var o = correr(K.guardar(st), ahora - st.ahora);
  return K.cargar(o, ahora, { W: W, H: H });
}
