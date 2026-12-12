.pragma library
.import "giro.js" as Giro
// koi.js — logica pura del estanque uke.koi (G1 + G2). Sin QML: se prueba con `node test.js`.
// Unidades: pixeles de arte (lienzo W x H, p. ej. 212x80); tiempo de animacion en segundos; tiempo de calendario en ms.
// API de movimiento (G1): crear(W,H,opts) · redimensionar(st,W,H) · step(st,dt[,ahora]) · tocar(st,x,y) · uniformes(st,wTarde,wNoche) · momento(nombre,hora)
// API de ciclo de vida (G2, ver CICLO.md): etapa · escala · edadDias · mostrar · ponerAlDia · alimentarHoy · guardar · cargar · album · piedras · poblacion · variedadDe · factorTemp

var DIA = 86400000;
var ETAPAS = {
  alevin: { L: 4,  w: 0.7, cola: 1, cod: 0, vel: 6,   giro: 3.0, ansia: 1.5, reac: [0.10, 0.40] },
  joven:  { L: 11, w: 2.0, cola: 4, cod: 1, vel: 14,  giro: 2.2, ansia: 1.9, reac: [0.05, 0.30] },
  adulto: { L: 22, w: 3.8, cola: 7, cod: 2, vel: 8.5, giro: 1.1, ansia: 1.5, reac: [0.50, 1.40] },
  viejo:  { L: 25, w: 4.1, cola: 7, cod: 3, vel: 3.5, giro: 0.8, ansia: 1.2, reac: [1.00, 2.00] }
};
// edad (dias) donde empieza cada etapa: huevo 0, alevin 1, joven 4, adulto 10, viejo 42 (PLAN-KOI §8.6)
var EDAD_ETAPA = { alevin: 1, joven: 4, adulto: 10, viejo: 42 };
var EDAD_TIPICA = { alevin: 2.5, joven: 7, adulto: 25, viejo: 50 };
// largo del cuerpo en px segun la edad (continuo; entre puntos, suavizado)
var CURVA_LARGO = [[1, 3.5], [4, 5.5], [10, 14], [42, 22], [60, 25]];
var VIDA_MIN = 50, VIDA_MAX = 70;               // vida prevista por pez, dias (§8.6)
var MAXPOBLACION = 6, MAXRECUERDOS = 16, MAXLOTOS = 4, TOPE_DIAS = 120, AUSENCIA_LARGA = 7;
// loto de recuerdo con caducidad (decision D2 del dueno, 10-dic): dura LOTO_DIAS desde la muerte y se marchita en los MARCHITA_DIAS ultimos
var LOTO_DIAS = 30, MARCHITA_DIAS = 3;
var BONUS_COMIDA = 0.15, DIAS_POR_GRANO = 0.02;  // comer acelera el crecimiento como mucho un 15 %
var SEP = 6;                                     // separacion minima entre cabezas (px)
var RADIO_CORTEJO = 12, DUR_CORTEJO = 8;
// F9 (KOI-F9-NEGRO-Y-CRIAS-20261210): las crias no llegan de golpe. Los huevos de una puesta eclosionan un dia tras otro (huevo k: al cerrarse
// el dia de la puesta + k) y cada cria recien salida espera en st.entrada hasta que el estanque se ve; entonces entran de una en una, junto al
// nido y con su brillo: la primera ENTRADA_INICIO s despues de mostrarse, las demas cada ENTRADA_S s (aunque se acumulen tras dias sin mirar).
var ENTRADA_S = 6, ENTRADA_INICIO = 1.5;
var NOMBRES = ["Haru", "Sora", "Mizu", "Yuki", "Hana", "Kaze", "Nami", "Aki", "Rin", "Mina", "Tomo", "Sakura", "Hoshi", "Kumo",
               "Lua", "Bretema", "Ria", "Sol", "Uxia", "Noa", "Breixo", "Antia", "Iria", "Xiana", "Aldara", "Mar", "Brisa", "Ons"];
var ORDEN_V = ["kohaku", "sanke", "showa", "ogon", "tancho", "asagi", "karasu", "bekko"];
// colores: 0 blanco 1 naranja 2 rojo 3 oro 4 negro 5 azul 6 crema 7 ninguno
// patron: 0 liso 1 sillas 2 sillas+motas 3 luna 4 flancos 5 motas
var VARIEDADES = {
  kohaku: [0, 2, 7, 1], sanke: [0, 2, 4, 2], showa: [4, 2, 0, 2], ogon: [3, 7, 7, 0],
  tancho: [0, 2, 7, 3], asagi: [5, 1, 7, 4], karasu: [4, 7, 7, 0], bekko: [6, 4, 7, 5]
};
var MAXPECES = 6, MAXALEVINES = 8, MAXGRANOS = 6, MAXONDAS = 4;
// nido: a la izquierda del nenufar grande (radio 8) y fuera de su hoja. Los huevos ocupan dx-2 .. dx+4 (con la gelatina), asi que
// con dx <= NIDO_DX el nido entero queda >= 12 px a la izquierda del centro del nenufar (4 px de agua libre hasta la hoja).
var NIDO_DX = -16;
var MARGEN = 6;
// giro (giro.js): rmin = radio minimo del latigazo de cabeza (en largos), bmax = doblez sostenido maximo del cuerpo (rad),
// acel = aceleracion angular (rad/s2). En calma gira ancho y despacio; comiendo, cortejando o esquivando la orilla, se pliega.
var GIRO = { calma: { rmin: 0.36, bmax: 1.9, acel: 3.0 }, agil: { rmin: 0.28, bmax: 2.1, acel: 8.0 } };
var HOLGURA = 2.5;                               // sitio para la ondulacion y la aleta entre la cabeza y la orilla (px)

function rnd(st) { st.seed = (Math.imul(st.seed, 1664525) + 1013904223) >>> 0; return st.seed / 4294967296; }
function rango(st, a, b) { return a + (b - a) * rnd(st); }
function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
function difAng(a, b) {   // F7: atajo sin `%` cuando ya esta en [-pi, pi] (el caso de casi todas las llamadas; mismo resultado)
  var d = a - b; if (d <= Math.PI && d >= -Math.PI) return d;
  d = d % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d;
}

// ---- PRNG determinista y calendario ---------------------------------------------------------------------------------------
function mezcla(a, b, c) {
  var h = (a ^ 0x9e3779b9) >>> 0;
  h = Math.imul(h ^ (b | 0), 0x85ebca6b) >>> 0; h = (h ^ (h >>> 13)) >>> 0;
  h = Math.imul(h ^ (c | 0), 0xc2b2ae35) >>> 0; h = (h ^ (h >>> 16)) >>> 0;
  return h || 1;
}
function mkrnd(seed) {   // generador independiente: el azar de un dia depende solo de (semilla, dia, uso)
  var s = seed >>> 0;
  var f = function () { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
  f(); f();
  return f;
}
// desfase horario local, memorizado por tramo de 15 min (los cambios de hora caen en multiplos de 15 min): new Date().getTimezoneOffset()
// hace tzset + stat de /etc/localtime en cada llamada y diaDe() se llama en cada paso (KOI-OPTIMIZACION2)
var _tzTramo = NaN, _tzOff = 0;
function offTz(ms) { var k = Math.floor(ms / 900000); if (k !== _tzTramo) { _tzTramo = k; _tzOff = new Date(ms).getTimezoneOffset() * 60000; } return _tzOff; }
function diaDe(ms) { return Math.floor((ms - offTz(ms)) / DIA); }                  // indice de dia local
function msDeDia(d) { var u = d * DIA; return u + offTz(u); }                       // medianoche local del dia d
function invierno(d) {                                                              // 21-dic -> 20-mar (DISENO §8.1)
  var f = new Date(msDeDia(d) + DIA / 2), m = f.getMonth(), n = f.getDate();
  return (m === 11 && n >= 21) || m === 0 || m === 1 || (m === 2 && n <= 20);
}

// ---- temperatura (DISENO §9): factor de velocidad, rampas suaves ---------------------------------------------------------------
var TEMPS = [[-10, 0.3], [2, 0.3], [4, 0.6], [9, 0.6], [11, 1], [19, 1], [21, 1.2], [27, 1.2], [29, 1]];
function factorTemp(t) {
  if (t <= TEMPS[0][0]) return TEMPS[0][1];
  for (var i = 1; i < TEMPS.length; i++)
    if (t <= TEMPS[i][0]) return TEMPS[i - 1][1] + (TEMPS[i][1] - TEMPS[i - 1][1]) * (t - TEMPS[i - 1][0]) / (TEMPS[i][0] - TEMPS[i - 1][0]);
  return TEMPS[TEMPS.length - 1][1];
}

// ---- modelo de pez: edad, etapa, tamano -------------------------------------------------------------------------------------------
function edadDias(f, ahora) { return Math.max(0, (ahora - f.nacimiento) / DIA); }
// edad "efectiva": comer acelera el crecimiento como mucho un 15 %
function edadEf(f, ahora) { var e = edadDias(f, ahora); return e + Math.min(BONUS_COMIDA * e, f.comidas * DIAS_POR_GRANO); }
function etapa(f, ahora) {
  var e = edadEf(f, ahora);
  return e < EDAD_ETAPA.alevin ? "huevo" : e < EDAD_ETAPA.joven ? "alevin" : e < EDAD_ETAPA.adulto ? "joven" : e < EDAD_ETAPA.viejo ? "adulto" : "viejo";
}
function largoEdad(e) {
  var c = CURVA_LARGO, n = c.length;
  if (e <= c[0][0]) return c[0][1];
  if (e >= c[n - 1][0]) return c[n - 1][1];
  for (var i = 1; i < n; i++) if (e <= c[i][0]) {
    var u = (e - c[i - 1][0]) / (c[i][0] - c[i - 1][0]); u = u * u * (3 - 2 * u);
    return c[i - 1][1] + (c[i][1] - c[i - 1][1]) * u;
  }
  return c[n - 1][1];
}
// multiplicador sobre el tamano nominal de su etapa (ETAPAS[etapa].L * escala = largo real; continuo entre etapas)
function escala(f, ahora) {
  var et = etapa(f, ahora); if (et === "huevo") et = "alevin";
  return largoEdad(edadEf(f, ahora)) / ETAPAS[et].L;
}
function variedadDe(g) {
  var arr = [g.base, g.mancha1, g.mancha2, g.patron], i, j, best = "kohaku", bs = -1;
  for (i = 0; i < ORDEN_V.length; i++) {
    var v = VARIEDADES[ORDEN_V[i]], s = 0;
    for (j = 0; j < 4; j++) if (v[j] === arr[j]) s++;
    if (s === 4) return ORDEN_V[i];
    if (ORDEN_V[i] !== "karasu" && ORDEN_V[i] !== "tancho" && s > bs) { bs = s; best = ORDEN_V[i]; }
  }
  return best;   // karasu y tancho solo salen con genes exactos (solo por mutacion)
}

var CLAVES = ["base", "mancha1", "mancha2", "patron", "semilla"], RANGO_GEN = { base: 7, mancha1: 8, mancha2: 8, patron: 6, semilla: 9973 };
function genesDe(v, semilla) { var a = VARIEDADES[v]; return { base: a[0], mancha1: a[1], mancha2: a[2], patron: a[3], semilla: semilla }; }
function copiaGenes(g) { return { base: g.base, mancha1: g.mancha1, mancha2: g.mancha2, patron: g.patron, semilla: g.semilla }; }
// herencia: cada gen de un progenitor al azar; 10 % de mutacion por gen; una mutacion tiene un 15 % de ser "grande" (karasu o tancho)
function heredar(R, pa, pb) {
  var g = {}, mut = false, k;
  for (k = 0; k < 5; k++) g[CLAVES[k]] = (R() < 0.5 ? pa.genes : pb.genes)[CLAVES[k]];
  for (k = 0; k < 5; k++) if (R() < 0.10) { g[CLAVES[k]] = Math.floor(R() * RANGO_GEN[CLAVES[k]]); mut = true; }
  var gran = mut && R() < 0.15;
  if (gran) g = genesDe(R() < 0.5 ? "karasu" : "tancho", g.semilla);
  else {
    var v = variedadDe(g);
    if ((v === "karasu" || v === "tancho") && pa.variedad !== v && pb.variedad !== v) g = copiaGenes((R() < 0.5 ? pa : pb).genes);
  }
  return g;
}

// los vivos: en el agua (peces y alevines del ciclo de vida) y las crias que esperan para entrar (st.entrada, F9)
function todos(st) { return st.peces.concat(st.alevines.filter(function (a) { return a.nacimiento !== undefined; }), st.entrada || []); }
function poblacion(st) { return todos(st).length + st.nidada.length; }

function nombreLibre(st, R) {
  var usados = {}, libres = [], i;
  todos(st).forEach(function (f) { usados[f.nombreIdx] = 1; });
  st.recuerdos.forEach(function (r) { usados[r.nombreIdx] = 1; });
  for (i = 0; i < NOMBRES.length; i++) if (!usados[i]) libres.push(i);
  return libres.length ? libres[Math.floor(R() * libres.length)] : Math.floor(R() * NOMBRES.length);
}

function crearModelo(st, genes, nacimiento, gen) {
  var id = st.nextId++, R = mkrnd(mezcla(st.sm, id, 5)), idx = nombreLibre(st, R);
  return { id: id, nombreIdx: idx, nombre: NOMBRES[idx], nacimiento: nacimiento, genes: genes, variedad: variedadDe(genes), semilla: genes.semilla,
           comidas: 0, vidaPrevista: Math.round((VIDA_MIN + (VIDA_MAX - VIDA_MIN) * R()) * 10) / 10, muertePendiente: false, gen: gen || 1 };
}

// ---- crear / escena -----------------------------------------------------------------------------------------------------------
function nuevoEstanque(W, H, opts) {
  opts = opts || {};
  var ah = Math.round((opts.ahora !== undefined ? opts.ahora : Date.now()) / 60000) * 60000, sm = ((opts.semilla || 20261206) >>> 0) || 1;
  var st = { W: W, H: H, t: 0, seed: sm, sm: sm, peces: [], alevines: [], granos: [], ondas: [],
             burbujas: [{ a: -1 }, { a: -1 }, { a: -1 }], huevos: null, toques: [], saciadoHasta: 0, comidos: 0, sembrados: 0,
             noche: 0, quieto: !!opts.quieto, demo: !!opts.demo, nextId: 1, proxBurbuja: 2, lily: {}, luna: {}, rechazos: 0,
             // ciclo de vida
             ahora: ah, dia: 0, ultimoDia: 0, vistoDia: 0, comidoDia: -99999, puestaDia: -99999, ultimaPuesta: -99999, generaciones: 1,
             nidada: [], entrada: [], proxEntrada: 0, recuerdos: [], lotos: [], brillos: [], cortejo: null, hundiendo: null, visible: true, espera: 0,
             acel: opts.acelerado || 0, temp: opts.temp === undefined ? 15 : opts.temp, tf: 1, sucio: 0, muertes: 0, ultimoMin: -1 };
  st.tf = factorTemp(st.temp);
  st.dia = diaDe(ah); st.ultimoDia = st.dia - 1; st.vistoDia = st.dia;
  nenufares(st);
  return st;
}

function crear(W, H, opts) {
  opts = opts || {};
  var st = nuevoEstanque(W, H, opts);
  if (opts.demo) escenaDemo(st);
  else if (opts.vacio) visitante(st, st.dia);
  else {
    var ed = opts.edades || [20, 25];
    nuevoPez(st, "adulto", "kohaku", 4, W * 0.28, H * 0.35, 3.5, 0.5, 1.0, ed[0]);
    nuevoPez(st, "adulto", "ogon", 2, W * 0.58, H * 0.68, -0.26, -0.4, 2.5, ed[1]);
  }
  return st;
}

function nuevoPez(st, et, variedad, semilla, x, y, ang, curva, fase, edad) {
  if (edad === undefined) edad = EDAD_TIPICA[et];
  var m = crearModelo(st, genesDe(variedad, semilla), Math.round((st.ahora - edad * DIA) / 60000) * 60000, 1);
  return colocar(st, m, x, y, ang, curva, fase);
}

// da cuerpo de simulacion (posicion, rumbo...) a un modelo y lo mete en su lista segun la etapa
function colocar(st, m, x, y, ang, curva, fase) {
  var et = etapa(m, st.ahora); if (et === "huevo") et = "alevin";
  m.etapa = et; m.k = escala(m, st.ahora);
  m.x = x; m.y = y; m.ang = ang || 0; m.fase = fase || 0; m.tx = x; m.ty = y;
  if (et === "alevin") { m.base = m.genes.base; m.vel = 6; st.alevines.push(m); return m; }
  darMovimiento(st, m, et); m.curva = curva || 0; m.curvaFija = undefined;
  st.peces.push(m);
  acomodar(st, m); nuevoObjetivo(st, m);
  return m;
}
function darMovimiento(st, m, et) {
  m.etapa = et; m.curva = 0; m.giro = 0; m.vel = ETAPAS[et].vel * 0.6; m.z = 0; m.tumbado = 0; m.apagado = 0; m.ojoCerrado = 0;
  m.espera = 0; m.pausa = 0; m.alerta = false; m.retardo = 0; m.muriendo = false; m.visita = null;
  m.cu = null; m.evita = 0; m.lado = 0;
}
// un alevin que cumple 4 dias pasa de banco ligero a pez completo, donde estaba
function promover(st, m, et) {
  darMovimiento(st, m, et); m.k = escala(m, st.ahora); m.tx = m.x; m.ty = m.y;
  st.peces.push(m); acomodar(st, m); nuevoObjetivo(st, m);
}

function escenaDemo(st) {
  // como escena() de la maqueta (212x80): se escalan las posiciones si el lienzo es otro
  var W = st.W, H = st.H, kx = W / 212, ky = H / 80, r = Math.PI / 180;
  var a = nuevoPez(st, "adulto", "kohaku", 4, 60 * kx, 26 * ky, 200 * r, 0.5, 1.0);
  var b = nuevoPez(st, "adulto", "ogon", 2, 120 * kx, 56 * ky, -15 * r, -0.4, 2.5);
  var c = nuevoPez(st, "viejo", "showa", 9, 176 * kx, 44 * ky, 120 * r, 0.25, 0.5);
  var d = nuevoPez(st, "joven", "sanke", 5, 88 * kx, 66 * ky, 160 * r, 0.6, 2.0);
  var vs = [0, 0, 6, 0], ds = [[0, 0], [5, 3], [-3, 5], [7, -2]];
  for (var i = 0; i < 4; i++)
    st.alevines.push({ x: (28 + ds[i][0]) * kx, y: (58 + ds[i][1]) * ky, ang: (30 + i * 9) * r, fase: i, base: vs[i], vel: 6 });
  st.huevos = { dx: NIDO_DX - 2, dy: -4, n: 5, seed: 3 };
  [a, b, c, d].forEach(function (f) { f.curvaFija = f.curva; });
}

function redimensionar(st, W, H) {
  if (W === st.W && H === st.H) return;
  var rx = W / st.W, ry = H / st.H;
  st.peces.forEach(function (f) { f.x *= rx; f.y *= ry; f.cu = null; });
  st.alevines.forEach(function (a) { a.x *= rx; a.y *= ry; });
  st.recuerdos.forEach(function (r) { r.x *= rx; r.y *= ry; });
  st.lotos.forEach(function (l) { l.x *= rx; l.y *= ry; });
  if (st.hundiendo) { st.hundiendo.x *= rx; st.hundiendo.y *= ry; }
  if (st.cortejo) { st.cortejo = null; }
  st.W = W; st.H = H;
  nenufares(st);
  st.peces.forEach(function (f) { acomodar(st, f); f.tx = clamp(f.tx, 14, W - 14); f.ty = clamp(f.ty, 14, H - 14); });
  st.alevines.forEach(function (a) { a.x = clamp(a.x, 5, W - 5); a.y = clamp(a.y, 5, H - 5); });
  st.granos = [];
}

function nenufares(st) {
  var W = st.W, H = st.H, t = st.t;
  st.lily = { bx: Math.floor(W * 0.745) + Math.round(Math.sin(t * 0.11)), by: Math.floor(H * 0.30) + Math.round(Math.sin(t * 0.07 + 1)),
              sx: Math.floor(W * 0.104) + Math.round(Math.sin(t * 0.09 + 2)), sy: Math.floor(H * 0.20) + Math.round(Math.sin(t * 0.13 + 3)),
              // F2: los dos nenufares de verano (final.py: (96, 44) r6 con loto y (190, 62) r6); siempre calculados, solo se pintan en verano
              vx: Math.floor(W * 0.453) + Math.round(Math.sin(t * 0.08 + 6)), vy: Math.floor(H * 0.55) + Math.round(Math.sin(t * 0.12 + 7)),
              wx: Math.floor(W * 0.896) + Math.round(Math.sin(t * 0.10 + 8)), wy: Math.floor(H * 0.775) + Math.round(Math.sin(t * 0.09 + 9)) };
  st.luna = { x: Math.floor(W * 0.33), y: Math.floor(H * 0.65) + Math.round(Math.sin(t * 0.3)) };
}

// ---- geometria del pez --------------------------------------------------------------------------------------------
function dims(f) {
  var e = ETAPAS[f.etapa], esc = (1 - 0.30 * f.z) * (f.k || 1);
  return { largo: e.L * esc, w: e.w * esc * (1 - 0.35 * f.tumbado), cola: e.cola * esc, esc: esc };
}

// cuerpo del pez (giro.js): cadena que sigue el camino de la cabeza. Se crea la primera vez (recta, o en arco si trae f.curva).
function cuerpo(f) {
  if (!f.cu) { f.cu = Giro.crear(f.x, f.y, f.ang, dims(f).largo, f.curva || 0, f.id || 1); f.cu.fase = f.fase || 0; }
  return f.cu;
}
// 5 puntos de la espina (cabeza ... base de cola) + .tip (punta de la aleta) + .ca (angulo de la aleta); (x,y) = donde se pinta la cabeza
// extra: factor de la ondulacion (F4: 1,3 con musica, reacciones.js deja st.ampCola; por defecto 1)
function espina(f, x, y, extra) {
  var d = dims(f), c = cuerpo(f), r;
  Giro.ajustarLargo(c, d.largo);
  r = Giro.puntos(c, d.largo, d.cola, 4, (f.z > 0.2 ? 0 : (f.etapa === "viejo" ? 0.6 : 1)) * (extra || 1));
  var dx = x - c.x[0], dy = y - c.y[0], pts = r.p, i;
  for (i = 0; i < pts.length; i++) { pts[i][0] += dx; pts[i][1] += dy; }
  pts.tip = [r.tip[0] + dx, r.tip[1] + dy]; pts.ca = r.ca;
  return pts;
}

function margenCabeza(f) { return MARGEN + dims(f).w * 0.5 + HOLGURA; }
function dentro(st, m, x, y) { return x >= m && x <= st.W - m && y >= m && y <= st.H - m; }
// con la cabeza en (x,y) y el cuerpo trasladado con ella, ¿cabe entero?
function valido(st, f, x, y) {
  var m = MARGEN + dims(f).w * 0.5, pts = espina(f, x, y), todosP = pts.concat([pts.tip]);
  if (!dentro(st, margenCabeza(f), x, y)) return false;
  for (var i = 0; i < todosP.length; i++) if (!dentro(st, m, todosP[i][0], todosP[i][1])) return false;
  return true;
}

// recoloca un pez dentro del estanque (al crear o redimensionar): lo acerca al centro hasta que cabe
function acomodar(st, f) {
  var cx = st.W / 2, cy = st.H / 2, k = 0;
  f.cu = null;
  while (!valido(st, f, f.x, f.y) && k++ < 400) {
    var dx = cx - f.x, dy = cy - f.y, l = Math.sqrt(dx * dx + dy * dy) || 1;
    f.x += dx / l * 1.5; f.y += dy / l * 1.5;
    if (k > 60) f.ang = Math.atan2(dy, dx);
    f.cu = null;
  }
}

function nuevoObjetivo(st, f) {
  var W = st.W, H = st.H, m = MARGEN + 8, i;
  if (f.etapa === "viejo") {
    f.tx = clamp(st.lily.bx + rango(st, -6, 6), m, W - m); f.ty = clamp(st.lily.by + rango(st, 6, 12), m, H - m);
  } else {
    // F7b (DISENO §9, helada <= 2 °C: «casi quietos en el centro»): con helada los objetivos caen en la caja central (30-70 %)
    var hel = st.temp <= 2, x0 = hel ? W * 0.3 : m, x1 = hel ? W * 0.7 : W - m, y0 = hel ? H * 0.3 : m + 2, y1 = hel ? H * 0.7 : H - m - 2;
    for (i = 0; i < 8; i++) {
      var tx = rango(st, x0, x1), ty = rango(st, y0, y1);
      if (f.etapa !== "adulto" || hel || Math.hypot(tx - f.x, ty - f.y) > 45) { f.tx = tx; f.ty = ty; break; }
      f.tx = tx; f.ty = ty;
    }
  }
  f.espera = rango(st, 8, 16);
}

// el grano que mas a mano le queda: el mas cercano, con ventaja para los que tiene delante (dar la vuelta cuesta)
function granoMasCercano(st, f) {
  var best = null, bd = 1e9;
  for (var i = 0; i < st.granos.length; i++) {
    var g = st.granos[i], d = Math.hypot(g.x - f.x, g.y - f.y);
    if (d > 3) d += 7 * (1 - Math.cos(difAng(Math.atan2(g.y - f.y, g.x - f.x), f.ang)));
    if (d < bd) { bd = d; best = g; }
  }
  return best;
}

// ---- ciclo de vida: reloj de calendario y dias ---------------------------------------------------------------------------------
function suave(a, b, t) { var u = clamp((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u); }

function refrescar(st) {
  var i, f, et;
  for (i = st.alevines.length - 1; i >= 0; i--) {
    f = st.alevines[i]; if (f.nacimiento === undefined) continue;
    et = etapa(f, st.ahora); f.k = escala(f, st.ahora);
    if (et !== "alevin" && et !== "huevo") { st.alevines.splice(i, 1); promover(st, f, et); }
  }
  for (i = 0; i < st.peces.length; i++) {
    f = st.peces[i]; et = etapa(f, st.ahora);
    f.etapa = et === "huevo" ? "alevin" : et; f.k = escala(f, st.ahora);
  }
}

// fija el reloj (nunca hacia atras) y resuelve los dias cerrados (tope 120)
function avanzarReloj(st, ahora) {
  if (!st.entrada) { st.entrada = []; st.proxEntrada = 0; }   // estado en cache de antes de F9
  st.ahora = ahora;
  var dn = diaDe(ahora);
  if (dn !== st.dia) {
    var desde = st.ultimoDia + 1, hasta = dn - 1, d;
    if (hasta - desde + 1 > TOPE_DIAS) desde = hasta - TOPE_DIAS + 1;
    for (d = desde; d <= hasta; d++) pasoDia(st, d);
    if (hasta > st.ultimoDia) st.ultimoDia = hasta;
    st.dia = dn;
  }
  refrescar(st);
  lotosAlDia(st);
}
// puesta al dia: devuelve los dias resueltos; reloj atrasado = 0 dias (el reloj interno no retrocede)
function ponerAlDia(st, ahora) {
  if (!(ahora > st.ahora)) return 0;
  var antes = st.ultimoDia;
  avanzarReloj(st, ahora);
  return st.ultimoDia - antes;
}
function mostrar(st, v) {
  st.visible = !!v; st.espera = 0;
  if (v) { st.vistoDia = st.dia; st.proxEntrada = Math.max(st.proxEntrada || 0, ENTRADA_INICIO); }   // la primera cria entra cuando ya se mira
}
function alimentarHoy(st) { st.comidoDia = st.dia; st.sucio++; }   // para pruebas y para "se ha dado de comer" sin granos

function marcarComida(st, f) {
  f.comidas++; st.comidoDia = st.dia; st.sucio++;
  if (!st.demo) intentarPuesta(st, st.dia);
}

// puesta: devuelve {a,b,n} o null; el azar depende solo de (semilla, dia)
// enVivo: la decide la primera comida del dia con el estanque a la vista (cortejo en el agua: solo cuentan los peces que ya estan en ella);
// si no, la resuelve pasoDia al cerrarse el dia y tambien cuentan los adultos que aun esperan para entrar (F9, tras una ausencia larga)
function decidirPuesta(st, d, fed, enVivo) {
  if (!fed || st.demo) return null;
  if (d - st.ultimaPuesta < 4) return null;
  if (invierno(d) || st.temp <= 2) return null;
  var fin = msDeDia(d + 1);
  var ad = (enVivo ? st.peces : st.peces.concat(st.entrada)).filter(function (f) { return !f.muertePendiente && !f.muriendo && etapa(f, fin) === "adulto"; })
                   .sort(function (a, b) { return a.id - b.id; });
  if (ad.length < 2) return null;
  var pop = poblacion(st);
  if (pop >= MAXPOBLACION) return null;
  var R = mkrnd(mezcla(st.sm, d, 7));
  if (R() >= (pop >= MAXPOBLACION - 1 ? 0.2 : 0.8)) return null;
  var n = Math.min(1 + Math.floor(R() * 3), MAXPOBLACION - pop);
  var i = Math.floor(R() * ad.length), j = Math.floor(R() * (ad.length - 1)); if (j >= i) j++;
  return { a: ad[i], b: ad[j], n: n, dRng: d };
}
function nidoDx(dx) { return dx > NIDO_DX ? dx - 11 : dx; }   // nidos guardados antes (dx -9..-5) -> -20..-16
function ponerHuevos(st, dLay, r) {
  var R = mkrnd(mezcla(st.sm, r.dRng, 11)), dx = NIDO_DX - 4 + R() * 4, dy = -5 + R() * 3;
  // F9: el huevo k eclosiona al cerrarse el dia dLay + k (uno por dia, no toda la puesta a la vez)
  for (var k = 0; k < r.n; k++)
    st.nidada.push({ genes: heredar(R, r.a, r.b), gen: Math.max(r.a.gen, r.b.gen) + 1, dia: dLay + k, dx: dx, dy: dy, visitante: false });
  vistaHuevos(st); st.sucio++;
}
function visitante(st, dLay) {
  var R = mkrnd(mezcla(st.sm, dLay, 13)), com = ["kohaku", "sanke", "showa", "ogon", "asagi", "bekko"];
  st.nidada.push({ genes: genesDe(com[Math.floor(R() * com.length)], Math.floor(R() * 9973)), gen: 1, dia: dLay, dx: NIDO_DX - 4 + R() * 4, dy: -5 + R() * 3, visitante: true });
  vistaHuevos(st); st.sucio++;
}
function vistaHuevos(st) {
  var e = st.nidada[0];
  st.huevos = e ? { dx: e.dx, dy: e.dy, n: st.nidada.length, seed: e.genes.semilla % 97 } : null;
}
function intentarPuesta(st, d) {
  if (st.puestaDia === d || st.cortejo) return;
  st.puestaDia = d;
  var r = decidirPuesta(st, d, true, true);
  if (!r) return;
  st.ultimaPuesta = d;
  var cx = clamp((r.a.x + r.b.x) / 2, RADIO_CORTEJO + 14, st.W - RADIO_CORTEJO - 14), cy = clamp((r.a.y + r.b.y) / 2, RADIO_CORTEJO + 14, st.H - RADIO_CORTEJO - 14);
  st.cortejo = { a: r.a.id, b: r.b.id, t: 0, cx: cx, cy: cy, r: r };
}
function pasoCortejo(st, dt) {
  var c = st.cortejo; if (!c) return;
  var ok = false;
  for (var i = 0; i < st.peces.length; i++) if (st.peces[i].id === c.a) ok = true;
  if (!ok) { st.cortejo = null; return; }
  c.t += dt;
  if (c.t >= DUR_CORTEJO) { ponerHuevos(st, st.dia, c.r); st.cortejo = null; }
}

// la cria sale del huevo pero no entra aun en el agua: espera en st.entrada (F9) y la mete entrarCria, de una en una y a la vista
function eclosionar(st, e) {
  var m = crearModelo(st, e.genes, msDeDia(e.dia), e.gen);
  m.nido = { dx: e.dx, dy: e.dy };
  st.entrada.push(m);
  if (e.gen > st.generaciones) st.generaciones = e.gen;
  st.sucio++;
}
function entrarCria(st) {
  var m = st.entrada.shift(), n = m.nido || { dx: NIDO_DX - 2, dy: -4 };
  var x = clamp(st.lily.bx + n.dx, 6, st.W - 6), y = clamp(st.lily.by + n.dy, 6, st.H - 6);
  delete m.nido;
  colocar(st, m, x, y, 0, 0, 0);
  st.brillos.push({ x: x, y: y, edad: 0 });
  return m;
}
// en cada paso: con el estanque a la vista entra como mucho una cria cada ENTRADA_S s (nunca durante un hundimiento)
function pasoEntrada(st, dt) {
  if (st.proxEntrada > 0) st.proxEntrada -= dt;
  if (!st.entrada.length || !st.visible || st.hundiendo || st.proxEntrada > 0) return;
  entrarCria(st);
  st.proxEntrada = ENTRADA_S;
}

// lotos de recuerdo: los de los ultimos MAXLOTOS muertos que aun no han cumplido LOTO_DIAS (el que esta brotando, siempre).
// `marchito` (0..3) sale de la edad del recuerdo: 0 fresco; 0-1 la flor se cierra y se apaga (dia 27-28); 1-3 sin flor, la hoja encoge
// (dia 28-30); a los 30 dias se va. Solo depende de st.ahora y de la fecha de muerte: igual si se vive dia a dia que con la puesta al dia.
function marchitoDe(st, r) { return clamp((st.ahora - r.muerte) / DIA - (LOTO_DIAS - MARCHITA_DIAS), 0, MARCHITA_DIAS); }
function lotoVivo(st, r) { return (st.hundiendo && st.hundiendo.id === r.id) || st.ahora - r.muerte < LOTO_DIAS * DIA; }
function rehacerLotos(st) {
  var nuevos = [], vivos = st.recuerdos.filter(function (r) { return lotoVivo(st, r); }), ult = vivos.slice(-MAXLOTOS);
  ult.forEach(function (r) {
    var l = null;
    for (var i = 0; i < st.lotos.length; i++) if (st.lotos[i].id === r.id) l = st.lotos[i];
    if (!l) l = { id: r.id, x: r.x, y: r.y, brote: (st.hundiendo && st.hundiendo.id === r.id) ? 0 : 1, nombreIdx: r.nombreIdx };
    l.marchito = marchitoDe(st, r);
    nuevos.push(l);
  });
  st.lotos = nuevos;
  st._lotosMin = Math.floor(st.ahora / 60000);
}
// se rehace como mucho una vez por minuto de reloj (en modo acelerado, mas a menudo)
function lotosAlDia(st) { if (Math.floor(st.ahora / 60000) !== st._lotosMin) rehacerLotos(st); }
function quitarPez(st, f, ms, x, y) {
  var i = st.peces.indexOf(f); if (i >= 0) st.peces.splice(i, 1);
  i = st.alevines.indexOf(f); if (i >= 0) st.alevines.splice(i, 1);
  i = st.entrada.indexOf(f); if (i >= 0) st.entrada.splice(i, 1);
  st.recuerdos.push({ id: f.id, nombreIdx: f.nombreIdx, nombre: f.nombre, nacimiento: f.nacimiento, muerte: ms, genes: f.genes,
                      variedad: f.variedad, x: Math.round(x), y: Math.round(y), gen: f.gen });
  while (st.recuerdos.length > MAXRECUERDOS) st.recuerdos.shift();
  st.muertes++; st.sucio++;
  rehacerLotos(st);
}
function quitarEnSilencio(st, f, ms) {
  var R = mkrnd(mezcla(st.sm, f.id, 17));
  quitarPez(st, f, ms, 14 + R() * (st.W - 28), 14 + R() * (st.H - 28));
}

// lo que ocurrio durante el dia d (se llama al cerrarse): muerte por vejez, puesta, eclosion
function pasoDia(st, d) {
  var fin = msDeDia(d + 1), silencio = (d - st.vistoDia) > AUSENCIA_LARGA, i, f;
  if (silencio) {
    var pend = st.peces.filter(function (p) { return p.muertePendiente; });
    pend.forEach(function (p) { if (st.hundiendo && st.hundiendo.id === p.id) st.hundiendo = null; quitarEnSilencio(st, p, p.pendienteMs || fin); });
  }
  // muerte: solo por vejez, como mucho una por dia, siempre queda otro pez
  var cand = null, mejor = -1e9, viejos = st.peces.concat(st.entrada);   // F9: una cria que aun espera para entrar tambien envejece
  for (i = 0; i < viejos.length; i++) {
    f = viejos[i]; if (f.muertePendiente || f.muriendo) continue;
    var ex = edadDias(f, fin) - f.vidaPrevista;
    if (ex >= 0 && ex > mejor) { mejor = ex; cand = f; }
  }
  if (cand) {
    var otros = todos(st).filter(function (x) { return x !== cand && !x.muertePendiente && !x.muriendo; }).length;
    if (otros >= 1) {
      cand.muertePendiente = true; cand.pendienteMs = fin; st.sucio++;
      if (silencio) quitarEnSilencio(st, cand, fin);
    } else if (!st.nidada.length) visitante(st, d + 1);   // el viejo solitario deja paso: llega un huevo y morira cuando haya otro
  }
  // puesta (si el toque no la decidio ya en vivo). En dias sin abrir el widget se presume que se dio de comer el 30 %.
  if (st.puestaDia !== d) {
    var fed = st.comidoDia === d || (st.vistoDia !== d && mkrnd(mezcla(st.sm, d, 3))() < 0.3);
    var r = decidirPuesta(st, d, fed);
    if (r) { st.ultimaPuesta = d; ponerHuevos(st, d, r); }
  }
  // eclosion: al cerrarse el dia de la puesta
  for (i = st.nidada.length - 1; i >= 0; i--) if (st.nidada[i].dia <= d) { var e = st.nidada.splice(i, 1)[0]; eclosionar(st, e); }
  vistaHuevos(st);
  if (!todos(st).length && !st.nidada.length) visitante(st, d + 1);   // estanque vacio: huevo visitante a las 24 h
}

// ---- hundimiento (tiempos de docs/planes/koi-ab/c/hundimiento.json) ----------------------------------------------------------------
function iniciarHundimiento(st, f) {
  f.muriendo = true; f.vel = 0; f.visita = null;
  st.hundiendo = { id: f.id, t: 0, x: f.x, y: f.y, ang0: f.ang, onda: false, visita: false };
}
function pasoHundimiento(st, dt) {
  var h = st.hundiendo; if (!h) return;
  var f = null, i;
  for (i = 0; i < st.peces.length; i++) if (st.peces[i].id === h.id) f = st.peces[i];
  if (!f) {
    // ya retirado (12,2 s): solo queda el loto brotando y la visita
    h.t += dt;
    for (i = 0; i < st.lotos.length; i++) if (st.lotos[i].id === h.id) st.lotos[i].brote = suave(12.6, 14.2, h.t);
    if (h.t >= 17) { for (i = 0; i < st.lotos.length; i++) if (st.lotos[i].id === h.id) st.lotos[i].brote = 1; st.hundiendo = null; }
    return;
  }
  h.t += dt; var t = h.t;
  f.vel = 0; f.tumbado = suave(3, 5, t); f.ojoCerrado = t >= 4.4 ? 1 : 0;
  f.z = suave(5, 10, t);
  var p = clamp((t - 10) / 1.2, 0, 1); f.apagado = p >= 1 ? 1 : Math.floor(p * 3 + 1e-9) / 3;
  f.ang = h.ang0 + 17 * Math.PI / 180 * suave(5, 10, t);
  f.x = h.x + Math.sin(t * 1.7) * f.z; f.y = h.y;
  if (t >= 10 && !h.visita) {   // el koi vivo mas cercano se acerca un momento y sigue
    h.visita = true;
    var best = null, bd = 1e9;
    st.peces.forEach(function (o) { if (o !== f && !o.muriendo && !o.muertePendiente) { var dd = Math.hypot(o.x - h.x, o.y - h.y); if (dd < bd) { bd = dd; best = o; } } });
    if (best) best.visita = { x: h.x, y: h.y, hasta: st.t + 7 };
  }
  if (t >= 12.2) {
    st.ondas.push({ x: h.x, y: h.y, edad: 0, dur: 3 }); while (st.ondas.length > MAXONDAS) st.ondas.shift();
    quitarPez(st, f, st.ahora, h.x, h.y);
    h.onda = true;
  }
}

// ---- un paso de simulacion ------------------------------------------------------------------------------------------
function step(st, dt, ahoraReal) {
  if (dt > 0.25) dt = 0.25;
  if (dt <= 0) return;
  st.t += dt;
  nenufares(st);
  st.tf += (factorTemp(st.temp) - st.tf) * Math.min(1, dt / 30);
  var i;
  if (!st.demo) {
    var avance = dt * 1000 * (st.acel ? 86400 / st.acel : 1);
    avanzarReloj(st, ahoraReal > st.ahora ? ahoraReal : st.ahora + avance);
    if (st.visible) st.vistoDia = st.dia;
    if (!st.quieto) {
      pasoCortejo(st, dt);
      pasoHundimiento(st, dt);
      pasoEntrada(st, dt);
      if (st.visible && !st.hundiendo) {
        var pend = null;
        for (i = 0; i < st.peces.length; i++) if (st.peces[i].muertePendiente && !st.peces[i].muriendo && (!pend || st.peces[i].id < pend.id)) pend = st.peces[i];
        if (pend) { st.espera += dt; if (st.espera >= 2) { st.espera = 0; iniciarHundimiento(st, pend); } } else st.espera = 0;
      }
    }
  }
  if (!st.quieto) {
    for (i = 0; i < st.peces.length; i++) pasoPez(st, st.peces[i], dt);
    separar(st, dt);
    pasoAlevines(st, dt);
  }
  for (i = st.granos.length - 1; i >= 0; i--) {   // pienso: deriva lenta; se pierde a los 40 s
    var g = st.granos[i], vv = st.viento; g.edad += dt; g.x += g.vx * dt; g.y += g.vy * dt;
    if (vv) {   // F7b (DISENO §9): el pienso deriva con el viento (st.viento = clima.ven, px/s): la mitad que las hojas, tope 2 px/s, sin salirse de donde se siembra
      var vk = 0.5 * Math.min(1, 4 / (Math.hypot(vv[0], vv[1]) + 1e-6)) * dt;
      g.x = clamp(g.x + vv[0] * vk, 11, st.W - 11); g.y = clamp(g.y + vv[1] * vk, 11, st.H - 11);
    }
    if (g.edad > 40) st.granos.splice(i, 1);
  }
  for (i = st.ondas.length - 1; i >= 0; i--) { st.ondas[i].edad += dt; if (st.ondas[i].edad > (st.ondas[i].dur || 1.5)) st.ondas.splice(i, 1); }
  for (i = st.brillos.length - 1; i >= 0; i--) { st.brillos[i].edad += dt; if (st.brillos[i].edad > 1.2) st.brillos.splice(i, 1); }
  burbujas(st, dt);
}

// sitio libre (px hasta la orilla) alrededor del centro del giro hacia el lado s (+1 / -1) con radio r
function centroGiro(st, f, s, r, m) {
  var x = f.x + Math.cos(f.ang + s * Math.PI / 2) * r, y = f.y + Math.sin(f.ang + s * Math.PI / 2) * r;
  return Math.min(x - m, st.W - m - x, y - m, st.H - m - y);
}
function pasoPez(st, f, dt) {
  if (f.muriendo) { var cm = cuerpo(f); Giro.rigido(cm, f.x, f.y, f.ang); cm.brio *= Math.max(0, 1 - 2 * dt); return; }
  var e = ETAPAS[f.etapa], noche = st.noche || 0, tf = st.tf, comiendo = false, tx = f.tx, ty = f.ty, curioso = false, visitando = false, ritmo = 1;
  var cj = st.cortejo, cortejando = !!cj && (f.id === cj.a || f.id === cj.b), pendiente = f.muertePendiente, grano = null;
  if (!cortejando && !pendiente && f.z <= 0 && f.etapa !== "viejo") {
    if (st.granos.length) {
      if (!f.alerta) { f.alerta = true; f.retardo = rango(st, e.reac[0], e.reac[1]); }
      if (f.retardo > 0) f.retardo -= dt; else grano = granoMasCercano(st, f);
    } else f.alerta = false;
  }
  if (cortejando) {
    // persecucion pura sobre la circunferencia: el objetivo va 0,6 rad por delante de la cabeza; el que va por detras acelera un poco
    var phi = Math.atan2(f.y - cj.cy, f.x - cj.cx), th = phi + 0.6, otro = null, oi;
    for (oi = 0; oi < st.peces.length; oi++) if (st.peces[oi].id === (f.id === cj.a ? cj.b : cj.a)) otro = st.peces[oi];
    if (otro) ritmo = 1 + 0.3 * clamp(difAng(Math.atan2(otro.y - cj.cy, otro.x - cj.cx) + Math.PI, phi), -1, 1);
    tx = cj.cx + RADIO_CORTEJO * Math.cos(th); ty = cj.cy + RADIO_CORTEJO * Math.sin(th);
  } else if (grano) { tx = grano.x; ty = grano.y; comiendo = true; }
  else if (f.visita && st.t < f.visita.hasta && !pendiente) { tx = f.visita.x; ty = f.visita.y; visitando = true; }
  else {
    if (f.etapa === "joven" && st.ondas.length && !pendiente) {   // los jovenes son curiosos: van a la ultima onda
      var o = st.ondas[st.ondas.length - 1];
      if (o.edad < 3) { tx = o.x; ty = o.y; curioso = true; }
    }
    if (!curioso) {
      f.espera -= dt;
      var dd = Math.hypot(f.tx - f.x, f.ty - f.y);
      if (dd < (f.etapa === "viejo" ? 5 : 10) || f.espera <= 0) {
        if (f.etapa === "viejo" && dd < 5 && f.pausa <= 0 && Math.abs(f.vel) > 0.01) f.pausa = rango(st, 3, 6);
        nuevoObjetivo(st, f);
        tx = f.tx; ty = f.ty;
      }
    }
  }
  var c = cuerpo(f), dm = dims(f), L = dm.largo, mh = margenCabeza(f), W = st.W, H = st.H;
  var agil = comiendo || cortejando, G = agil ? GIRO.agil : GIRO.calma;
  var omega = e.giro * (comiendo ? 1.5 : 1) * (1 - 0.4 * noche) * (0.6 + 0.4 * tf);
  // orilla: si siguiendo recto la cabeza se saldria, vuelve hacia el centro plegandose (y lo mantiene 0,6 s: sin vaiven)
  var alc = Math.max(6, GIRO.agil.rmin * L + 0.5 * f.vel);
  if (!dentro(st, mh, f.x + Math.cos(f.ang) * alc, f.y + Math.sin(f.ang) * alc)) f.evita = 0.6;
  if (f.evita > 0) {
    f.evita -= dt; G = GIRO.agil; omega *= 1.8;
    if (!agil) { tx = W / 2; ty = H / 2; }
    else if (!dentro(st, mh + 1, tx, ty)) { tx = clamp(tx, mh + 1, W - mh - 1); ty = clamp(ty, mh + 1, H - mh - 1); }
  }
  var err = difAng(Math.atan2(ty - f.y, tx - f.x), f.ang), ae = Math.abs(err), dist = Math.hypot(tx - f.x, ty - f.y);
  // media vuelta: elige una vez el lado con mas sitio y lo mantiene (sin esto, un objetivo justo detras lo hace cabecear)
  if (ae > 2.3 && !f.lado) {
    var rs = L / G.bmax, sp = centroGiro(st, f, 1, rs, mh), sn = centroGiro(st, f, -1, rs, mh);
    f.lado = Math.abs(sp - sn) < 2 ? (err >= 0 ? 1 : -1) : (sp > sn ? 1 : -1);
  } else if (ae < 1.0) f.lado = 0;
  if (f.lado && err * f.lado < 0) err += f.lado * 2 * Math.PI;
  // objetivo dentro de su circulo de giro: no lo alcanzaria nunca dando vueltas. Paseando, elige otro; comiendo, sigue recto y vuelve
  if (!f.evita && ae > 0.6 && ae < 2.6 && dist > 3) {
    var rz = 0.62 * L / G.bmax, sg = err >= 0 ? 1 : -1;
    var zx = f.x + Math.cos(f.ang + sg * Math.PI / 2) * rz, zy = f.y + Math.sin(f.ang + sg * Math.PI / 2) * rz;
    if (Math.hypot(tx - zx, ty - zy) < rz * 0.9) {
      if (!agil && !curioso && !visitando && !pendiente) { nuevoObjetivo(st, f); tx = f.tx; ty = f.ty; err = difAng(Math.atan2(ty - f.y, tx - f.x), f.ang); }
      else err *= 0.15;
    }
  }
  var parado = f.pausa > 0 || pendiente || ((curioso || visitando) && dist < (visitando && f.visita.rapido ? 6 : 4));
  var vObj = (parado ? 0 : e.vel) * (comiendo ? e.ansia : 1) * (cortejando ? 0.9 * ritmo : 1) * (visitando && f.visita.rapido ? (dist < 14 ? 0.45 : 1.8) : 1) * (1 - 0.6 * noche) * tf;
  if (comiendo && dist < 10) vObj *= 0.55 + 0.045 * dist;              // llega al grano frenando: asi no se pasa de largo
  if (f.pausa > 0) f.pausa -= dt;
  // coletazos y planeo: la cola empuja, el pez planea, vuelve a batir
  Giro.nado(c, dt, { v: f.vel, vobj: vObj, vref: e.vel, largo: L, calma: Math.max(noche, f.etapa === "viejo" ? 0.6 : 0), ansia: agil || Math.abs(err) > 0.5, quieto: parado || vObj < 0.05 });
  if (pendiente) c.brio *= 0.5;
  f.vel += (vObj * c.empuje - f.vel) * Math.min(1, dt * (c.empuje > 1 ? 2.4 : 1.1));
  f.fase = c.fase;
  f.ang += Giro.timon(c, err, dt, { v: f.vel, largo: L, wtope: omega, rmin: G.rmin, bmax: G.bmax, acel: G.acel, kp: 2.5 });
  f.giro = c.w;
  // avanza; en la orilla la cabeza resbala a lo largo (nunca se queda clavada ni gira parada)
  var nx = f.x + Math.cos(f.ang) * f.vel * dt, ny = f.y + Math.sin(f.ang) * f.vel * dt;
  if (!dentro(st, mh, nx, ny)) { st.rechazos++; nx = clamp(nx, mh, W - mh); ny = clamp(ny, mh, H - mh); }
  f.x = nx; f.y = ny;
  // el cuerpo sigue el camino de la cabeza; parado o muy despacio se endereza poco a poco; la orilla no se atraviesa nunca
  var lento = 1 - Math.min(1, f.vel / (0.45 * e.vel)), mc = MARGEN + dm.w * 0.5 - 1;
  Giro.seguir(c, f.x, f.y, f.ang, L, dt, 0.9 * lento * lento);
  Giro.contener(c, mc, mc, W - mc, H - mc);
  if (grano && Math.hypot(grano.x - f.x, grano.y - f.y) < 3.2) {   // se come el grano al tocarlo con la cabeza
    var k = st.granos.indexOf(grano); if (k >= 0) { st.granos.splice(k, 1); st.comidos++; marcarComida(st, f); }
  }
}

// separacion simple entre cabezas: dos peces que van al mismo grano no se montan
function separar(st, dt) {
  var L = st.peces, i, j, a, b, dx, dy, d, mv, ux, uy;
  for (i = 0; i < L.length; i++) for (j = i + 1; j < L.length; j++) {
    a = L[i]; b = L[j];
    if (a.muriendo || b.muriendo) continue;
    dx = b.x - a.x; dy = b.y - a.y; d = Math.sqrt(dx * dx + dy * dy);
    if (d >= SEP) continue;
    if (d < 1e-6) { ux = Math.cos(a.ang + 1.57); uy = Math.sin(a.ang + 1.57); } else { ux = dx / d; uy = dy / d; }
    mv = Math.min((SEP - d) * 0.5 + 0.05, 20 * dt);
    // F9: el empujon solo si el cuerpo entero sigue cabiendo (antes miraba solo la cabeza: un viejo parado con la cola hacia la orilla
    // se salia 0,2 px al empujarlo; test.js «vivo 90 d», que lo destapo al cambiar las trayectorias con la entrada de crias)
    if (valido(st, b, b.x + ux * mv, b.y + uy * mv)) { b.x += ux * mv; b.y += uy * mv; }
    if (valido(st, a, a.x - ux * mv, a.y - uy * mv)) { a.x -= ux * mv; a.y -= uy * mv; }
  }
}

function pasoAlevines(st, dt) {
  var lider = null, i;
  for (i = 0; i < st.peces.length; i++) { var p = st.peces[i]; if (p.etapa === "adulto" && !p.muriendo) { lider = p; break; } }
  if (!lider) for (i = 0; i < st.peces.length; i++) if (!st.peces[i].muriendo) { lider = st.peces[i]; break; }
  for (i = 0; i < st.alevines.length; i++) {
    var a = st.alevines[i], tx = a.x, ty = a.y;
    if (lider) {
      var an = i * 2.4 + st.t * 0.35;
      tx = lider.x + Math.cos(an) * 6; ty = lider.y + Math.sin(an) * 6;
    } else if (a.nacimiento !== undefined) { tx = st.lily.bx - 8; ty = st.lily.by + 6; }
    var dx = tx - a.x, dy = ty - a.y, dist = Math.sqrt(dx * dx + dy * dy);
    var d = difAng(Math.atan2(dy, dx), a.ang);
    a.ang += clamp(d, -3 * dt, 3 * dt);
    var v = Math.min(16, 3 + dist * 1.2) * (1 - 0.6 * (st.noche || 0)) * st.tf;
    a.x = clamp(a.x + Math.cos(a.ang) * v * dt, 5, st.W - 5);
    a.y = clamp(a.y + Math.sin(a.ang) * v * dt, 5, st.H - 5);
    a.fase += dt * (6 + v * 0.3);
  }
}

function burbujas(st, dt) {
  st.proxBurbuja -= dt;
  for (var i = 0; i < st.burbujas.length; i++) {
    var b = st.burbujas[i];
    if (b.a >= 0) { b.a += dt; if (b.a > b.v) b.a = -1; }
    else if (st.proxBurbuja <= 0 && !st.quieto) {
      b.a = 0; b.v = rango(st, 2.5, 4); b.x0 = rango(st, 10, st.W - 10); b.y0 = rango(st, 18, st.H - 8);
      st.proxBurbuja = rango(st, 3, 8);
    }
  }
}

// ---- toques ------------------------------------------------------------------------------------------------------------
// devuelve true si sale comida (false si solo onda por saciedad)
function tocar(st, x, y) {
  x = clamp(x, 2, st.W - 2); y = clamp(y, 2, st.H - 2);
  st.ondas.push({ x: x, y: y, edad: 0 });
  while (st.ondas.length > MAXONDAS) st.ondas.shift();
  var ahora = st.t, i;
  st.toques = st.toques.filter(function (t) { return ahora - t < 20; });
  if (ahora < st.saciadoHasta) return false;
  if (st.toques.length >= 6) { st.saciadoHasta = ahora + 60; st.toques = []; return false; }
  st.toques.push(ahora);
  var n = 4 + Math.floor(rnd(st) * 2);
  for (i = 0; i < n; i++) {
    var an = rnd(st) * 2 * Math.PI, r = rango(st, 1, 5);
    st.granos.push({ x: clamp(x + Math.cos(an) * r, 11, st.W - 11), y: clamp(y + Math.sin(an) * r * 0.8, 11, st.H - 11),
                     vx: rango(st, -0.4, 0.4), vy: rango(st, -0.4, 0.4), edad: 0 });
    st.sembrados++;
  }
  while (st.granos.length > MAXGRANOS) st.granos.shift();
  return true;
}

// ---- ambiente ----------------------------------------------------------------------------------------------------------
// [peso tarde, peso noche] (dia = 1 - ambos). amanecer 6,5-8 h, tarde 18-20 h, noche 21-6,5 h
function momento(nombre, hora) {
  if (nombre === "dia") return [0, 0];
  if (nombre === "tarde") return [1, 0];
  if (nombre === "noche") return [0, 1];
  var h = hora, lin = function (a, b, x) { return clamp((x - a) / (b - a), 0, 1); };
  if (h < 6.5) return [0, 1];
  if (h < 8) return [0, 1 - lin(6.5, 8, h)];
  if (h < 18) return [0, 0];
  if (h < 20) return [lin(18, 20, h), 0];
  if (h < 21) return [1 - lin(20, 21, h), lin(20, 21, h)];
  return [0, 1];
}

// ---- uniformes del shader -----------------------------------------------------------------------------------------------
function q2(v) { return Math.round(v * 2) / 2; }   // la cabeza se cuantiza a medio pixel de arte

function uniformes(st, wt, wn) {
  var u = {}, i, W = st.W;
  u.mom = [wt, wn, wt * 0.25 + wn * 0.55, 0];
  u.lily = [st.lily.bx, st.lily.by, st.lily.sx, st.lily.sy];
  u.luna = [st.luna.x, st.luna.y, wn, 0];
  var h = st.huevos;
  u.egg = h ? [st.lily.bx + h.dx, st.lily.by + h.dy, h.n, h.seed] : [0, 0, 0, 0];
  var peces = st.peces.slice().sort(function (a, b) { return b.z - a.z; });
  for (i = 0; i < MAXPECES; i++) {
    var f = peces[i], s = "f" + i;
    if (!f || f.apagado >= 1) { u[s + "a"] = [0, 0, 0, 0]; u[s + "b"] = [0, 0, 0, 0]; u[s + "c"] = [0, 0, 0, 0]; u[s + "d"] = [0, 0, 0, 0]; u[s + "e"] = [0, 0, 0, 0]; continue; }
    var d = dims(f), p = espina(f, q2(f.x), q2(f.y), st.ampCola), g = f.genes;
    // espina de 5 puntos (4 tramos): a = p0 p1, b = p2 p3, d.xy = p4; d.z = angulo de la aleta caudal. Lo demas (pondu.js): c, d.w, e
    u[s + "a"] = [p[0][0], p[0][1], p[1][0], p[1][1]];
    u[s + "b"] = [p[2][0], p[2][1], p[3][0], p[3][1]];
    u[s + "c"] = [d.largo, d.w, d.cola, f.z];
    u[s + "d"] = [p[4][0], p[4][1], p.ca, 8 * ETAPAS[f.etapa].cod];
    u[s + "e"] = [f.apagado, f.ojoCerrado, g.semilla % 97, f.tumbado];
  }
  for (i = 0; i < MAXALEVINES; i++) {
    var a = st.alevines[i];
    u["al" + i] = a ? [q2(a.x), q2(a.y), a.ang, a.base * 8 + ((a.fase % 6.28 + 6.28) % 6.28)] : [-100, -100, 0, 0];
  }
  for (i = 0; i < 3; i++) {
    var g1 = st.granos[2 * i], g2 = st.granos[2 * i + 1];
    u["pi" + i] = [g1 ? g1.x : -100, g1 ? g1.y : -100, g2 ? g2.x : -100, g2 ? g2.y : -100];
  }
  for (i = 0; i < MAXONDAS; i++) {
    var o = st.ondas[i], dur = o ? (o.dur || 1.5) : 1.5;
    u["on" + i] = o ? [o.x, o.y, Math.floor(2 + o.edad / dur * 13.5), Math.max(0, 1 - o.edad / dur) * 0.85] : [0, 0, 0, 0];
  }
  for (i = 0; i < 3; i++) {
    var b = st.burbujas[i];
    if (b.a >= 0) {
      var k = b.a / b.v;
      u["bu" + i] = [b.x0 + Math.round(Math.sin(b.a * 3 + i)), b.y0 - 6 * k, 1, 0];
    } else u["bu" + i] = [0, 0, 0, 0];
  }
  var hu = st.hundiendo;
  u.hun = hu ? [hu.x, hu.y, hu.t, 0] : [0, 0, -1, 0];       // el shader dibuja anillo, burbujas y onda final a partir de t (hundimiento.json)
  for (i = 0; i < MAXLOTOS; i++) { var l = st.lotos[i]; u["lo" + i] = l ? [l.x, l.y, l.brote, Math.round((l.marchito || 0) * 20) / 20] : [0, 0, -1, 0]; }   // w = marchito 0..3
  for (i = 0; i < 2; i++) { var br = st.brillos[i]; u["bri" + i] = br ? [br.x, br.y, br.edad, 1] : [0, 0, 0, 0]; }
  return u;
}

// para el test: extension del pez en pixeles de arte
function extension(st, f) { var p = espina(f, f.x, f.y); return p.concat([p.tip]); }

// ---- persistencia: objeto JSON compacto (< 2 KB) --------------------------------------------------------------------------------
// F9: ¿se guarda ya? (Widget.qml). Guardar = saveSettings = el inicio rehace la pagina entera: nunca con el estanque a la vista ni durante un
// hundimiento. c = { visible, hundiendo, sucio (cambio algo persistente), mayor (muerte/cria/generacion), alOcultar, desde (ms desde el ultimo) }
function tocaGuardar(c) {
  if (c.visible || c.hundiendo) return false;
  if (!c.sucio && !c.mayor) return false;
  if (c.mayor || c.alOcultar) return true;
  return c.desde >= 180000;
}
function dmin(ms) { return Math.round(ms / 60000); }
function guardar(st) {
  var o = { v: 1, sm: st.sm, ah: dmin(st.ahora), vd: st.vistoDia, ud: st.ultimoDia, cd: Math.max(0, st.comidoDia), pd: Math.max(0, st.puestaDia),
            up: Math.max(0, st.ultimaPuesta), gn: st.generaciones, id: st.nextId, p: [], h: [], r: [] };
  if (st.garzaMs) o.gz = dmin(st.garzaMs);          // ultima garza (T2): como mucho una al mes
  todos(st).sort(function (a, b) { return a.id - b.id; }).forEach(function (f) {
    var g = f.genes;
    o.p.push([f.id, f.nombreIdx, dmin(f.nacimiento), g.base, g.mancha1, g.mancha2, g.patron, g.semilla, f.comidas, Math.round(f.vidaPrevista * 10), f.muertePendiente ? 1 : 0, f.gen]
           .concat(st.entrada.indexOf(f) >= 0 ? [1] : []));   // F9: p[12] = 1 si la cria aun espera para entrar
  });
  st.nidada.forEach(function (e) {
    var g = e.genes;
    o.h.push([e.dia, g.base, g.mancha1, g.mancha2, g.patron, g.semilla, Math.round(e.dx * 10), Math.round(e.dy * 10), e.gen, e.visitante ? 1 : 0]);
  });
  st.recuerdos.forEach(function (r) {
    var g = r.genes;
    o.r.push([r.id, r.nombreIdx, dmin(r.nacimiento), dmin(r.muerte), g.base, g.mancha1, g.mancha2, g.patron, g.semilla,
              Math.round(r.x / st.W * 1000), Math.round(r.y / st.H * 1000), r.gen]);
  });
  return o;
}

// opts: { W, H, temp, acelerado, semilla } (la semilla solo vale si no hay estado guardado)
function cargar(o, ahora, opts) {
  opts = opts || {};
  var W = opts.W || 212, H = opts.H || 80;
  if (!o || o.v !== 1 || !o.p || !o.h || !o.r) { opts.ahora = ahora; return crear(W, H, opts); }
  var st = nuevoEstanque(W, H, { ahora: o.ah * 60000, semilla: o.sm, temp: opts.temp, acelerado: opts.acelerado, quieto: opts.quieto });
  st.seed = mezcla(o.sm, o.ah, 1);
  st.vistoDia = o.vd; st.ultimoDia = o.ud; st.comidoDia = o.cd; st.puestaDia = o.pd; st.ultimaPuesta = o.up; st.generaciones = o.gn; st.nextId = o.id; st.garzaMs = o.gz ? o.gz * 60000 : 0;
  o.r.forEach(function (r) {
    st.recuerdos.push({ id: r[0], nombreIdx: r[1], nombre: NOMBRES[r[1]], nacimiento: r[2] * 60000, muerte: r[3] * 60000,
                        genes: { base: r[4], mancha1: r[5], mancha2: r[6], patron: r[7], semilla: r[8] }, variedad: null,
                        x: r[9] / 1000 * W, y: r[10] / 1000 * H, gen: r[11] });
    var rr = st.recuerdos[st.recuerdos.length - 1]; rr.variedad = variedadDe(rr.genes);
  });
  rehacerLotos(st);
  o.h.forEach(function (e) {
    st.nidada.push({ dia: e[0], genes: { base: e[1], mancha1: e[2], mancha2: e[3], patron: e[4], semilla: e[5] }, dx: nidoDx(e[6] / 10), dy: e[7] / 10, gen: e[8], visitante: !!e[9] });
  });
  vistaHuevos(st);
  o.p.forEach(function (p) {
    var g = { base: p[3], mancha1: p[4], mancha2: p[5], patron: p[6], semilla: p[7] };
    var m = { id: p[0], nombreIdx: p[1], nombre: NOMBRES[p[1]], nacimiento: p[2] * 60000, genes: g, variedad: variedadDe(g), semilla: g.semilla,
              comidas: p[8], vidaPrevista: p[9] / 10, muertePendiente: !!p[10], gen: p[11] };
    if (m.muertePendiente) m.pendienteMs = st.ahora;
    if (p[12]) { m.nido = { dx: NIDO_DX - 2, dy: -4 }; st.entrada.push(m); return; }   // F9: cria que aun no habia entrado
    colocar(st, m, 14 + rnd(st) * (W - 28), 14 + rnd(st) * (H - 28), rnd(st) * 6.28, 0, rnd(st) * 6.28);
  });
  refrescar(st);
  ponerAlDia(st, ahora);
  if (!todos(st).length && !st.nidada.length) visitante(st, st.dia);
  return st;
}

// album: una fila por koi que ha vivido (los ultimos 16 muertos + los vivos); raros = karasu/tancho (marco dorado)
function album(st) {
  var filas = [];
  st.recuerdos.forEach(function (r) { filas.push({ id: r.id, nombre: r.nombre, variedad: r.variedad, genes: r.genes, nacimiento: r.nacimiento, muerte: r.muerte, gen: r.gen, raro: r.variedad === "karasu" || r.variedad === "tancho", vivo: false }); });
  todos(st).forEach(function (f) { filas.push({ id: f.id, nombre: f.nombre, variedad: f.variedad, genes: f.genes, nacimiento: f.nacimiento, muerte: null, gen: f.gen, raro: f.variedad === "karasu" || f.variedad === "tancho", vivo: true }); });
  return filas;
}
function piedras(st) { return st.demo ? 5 : Math.max(1, st.generaciones || 1); }   // camino de piedras: una por generacion (demo: las 5 de la maqueta)
