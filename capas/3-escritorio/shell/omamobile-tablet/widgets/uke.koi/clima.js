.pragma library
// clima.js — estaciones y clima de uke.koi (KOI-T1-ESTACIONES-20261206). Logica pura (vale en QML y en node: test-clima.js).
//   Estacion  = fecha real (DISENO §8.1), con transicion de 7 dias: pesos {primavera, verano, otono, invierno} que suman 1.
//   Clima     = temperatura, cielo y viento reales (DISENO §9): tinte del agua por banda (<=2, 3-9, 10-19, 20-27, >=28 °C, con
//               bordes suaves), hielo (solo si de verdad <= 2 °C; escarcha fina las mananas muy frias del invierno), niebla (mananas
//               frias hasta las 10 h), nubes, orilla seca. Sin dato: 15 °C y despejado.
// Los datos los pone WidgetHost (host.weather()); aqui solo se interpretan. Todo se calcula cada ~20 s (no por fotograma) y llega al
// shader como uniformes que cambian muy rara vez.

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function lerp(a, b, f) { return a + (b - a) * f; }
function hex(h) { return [parseInt(h.substr(1, 2), 16) / 255, parseInt(h.substr(3, 2), 16) / 255, parseInt(h.substr(5, 2), 16) / 255]; }

// ---- estacion -------------------------------------------------------------------------------------------------------------------
// inicio de cada estacion: [mes (0-11), dia]; la transicion dura 7 dias desde el inicio (la anterior se va mientras entra la nueva)
var ESTACIONES = ["primavera", "verano", "otono", "invierno"];
var INICIO = [[2, 21], [5, 21], [8, 23], [11, 21]];
var TRANSICION_DIAS = 7;
// ms -> {primavera, verano, otono, invierno} (pesos 0..1). `nombre` fuerza una estacion (settings.estacion).
function estacion(ms, nombre) {
  var w = { primavera: 0, verano: 0, otono: 0, invierno: 0 };
  if (nombre === "ninguna") return w;                      // sin decorado de estacion (demo y pruebas)
  if (nombre && w[nombre] !== undefined) { w[nombre] = 1; return w; }
  var d = new Date(ms), y = d.getFullYear();
  var hoy = Date.UTC(y, d.getMonth(), d.getDate());
  // cual fue la ultima estacion que empezo (el invierno empezado el 21-dic del ano anterior cuenta hasta el 20-mar)
  var inicios = [];
  for (var i = 0; i < 4; i++) inicios.push([i, Date.UTC(y, INICIO[i][0], INICIO[i][1])]);
  inicios.push([3, Date.UTC(y - 1, INICIO[3][0], INICIO[3][1])]);
  var act = null;
  for (var j = 0; j < inicios.length; j++) if (inicios[j][1] <= hoy && (!act || inicios[j][1] > act[1])) act = inicios[j];
  var k = (hoy - act[1]) / 86400000;                       // dias desde que empezo
  var f = clamp((k + 1) / TRANSICION_DIAS, 0, 1);          // el primer dia ya entra 1/7
  var ant = (act[0] + 3) % 4;
  w[ESTACIONES[act[0]]] = f; w[ESTACIONES[ant]] = 1 - f;
  return w;
}

// ---- temperatura -> agua --------------------------------------------------------------------------------------------------------
// anclas [°C, tinte, cuanto, escala de la red de causticas]; entre anclas se interpola (bordes de ~1,5 °C, sin saltos)
var ANCLAS = [
  [2.0,  "#a9c4d4", 0.34, 0.0],      // helada (<= 2)
  [3.0,  "#8fb2c4", 0.20, 0.4],      // frio 3-9
  [9.0,  "#8fb2c4", 0.20, 0.4],
  [10.0, "#000000", 0.00, 1.0],      // templado 10-19: paleta base
  [19.0, "#000000", 0.00, 1.0],
  [20.0, "#2f9a9a", 0.16, 1.4],      // calido 20-27
  [27.0, "#2f9a9a", 0.16, 1.4],
  [28.0, "#5aa37a", 0.26, 2.0]       // calor >= 28
];
// -> { rgb: [r,g,b] 0..1, k, red }
function agua(temp) {
  var A = ANCLAS, n = A.length;
  var a = temp <= A[0][0] ? A[0] : temp >= A[n - 1][0] ? A[n - 1] : null, b = a, f = 0;
  if (!a) for (var i = 1; i < n; i++) if (temp <= A[i][0]) { a = A[i - 1]; b = A[i]; f = (temp - a[0]) / (b[0] - a[0]); break; }
  var ka = a[2] * (1 - f), kb = b[2] * f, k = ka + kb;
  var ca = hex(a[1]), cb = hex(b[1]), rgb = k > 0 ? [0, 1, 2].map(function (c) { return (ca[c] * ka + cb[c] * kb) / k; }) : [0, 0, 0];
  return { rgb: rgb, k: k, red: lerp(a[3], b[3], f) };
}

// hielo segun la temperatura: helada = hielo en las orillas (grado 2); hielo fuerte desde -1 °C (grado 3). [G, base, escarcha de hojas]
// Devuelve [0,0,0] si no hay helada. La helada solo existe de verdad (<= 2 °C): un invierno suave se ve «frio» (agua gris, niebla).
function hielo(temp) {
  if (temp > 2) return [0, 0, 0];
  var P = [[2, 0.9, 0, 0.9], [1, 1.15, 0, 1.0], [-1, 2.4, 5, 1.5]];                // [°C, G, base, escarcha de hojas] (GRADOS de hielo-copos.py)
  if (temp <= P[2][0]) return [P[2][1], P[2][2], P[2][3]];
  var i = temp > P[1][0] ? 1 : 2, a = P[i - 1], b = P[i], f = (a[0] - temp) / (a[0] - b[0]);
  return [lerp(a[1], b[1], f), lerp(a[2], b[2], f), lerp(a[3], b[3], f)];
}

// ---- cielo ---------------------------------------------------------------------------------------------------------------------
// codigo WMO (Open-Meteo) o texto de omamobile-weather (weather.json) -> { cubierto 0..1, nieva, niebla (real), lluvia, llueve 0..1, tormenta }
// F2: `llueve` = cuanto llueve (llovizna 0,3, lluvia 0,6, chubasco/fuerte 0,9, tormenta 1) -> mas anillos de gotas; `tormenta` = relampagos
var TEXTOS = { "clear": 0, "mostly clear": 1, "partly cloudy": 2, "overcast": 3, "fog": 45, "drizzle": 51, "rain": 61, "snow": 71, "thunderstorm": 95 };
function cielo(code, texto) {
  var c = (code === undefined || code === null || isNaN(Number(code))) ? null : Number(code);
  if (c === null && texto) { var t = TEXTOS[String(texto).toLowerCase()]; if (t !== undefined) c = t; }
  var r = { cubierto: 0, nieva: false, niebla: 0, lluvia: false, llueve: 0, tormenta: false };
  if (c === null) return r;
  if (c === 0) r.cubierto = 0;
  else if (c === 1) r.cubierto = 0.2;
  else if (c === 2) r.cubierto = 0.55;
  else if (c === 3) r.cubierto = 1;
  else if (c === 45 || c === 48) { r.cubierto = 0.8; r.niebla = 0.8; }
  else if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82)) {
    r.cubierto = 1; r.lluvia = true;
    r.llueve = c <= 57 ? 0.3 : (c === 61 || c === 66 || c === 80 ? 0.6 : 0.9);       // llovizna / lluvia o chubasco debil / fuerte
  }
  else if ((c >= 71 && c <= 77) || c === 85 || c === 86) { r.cubierto = 1; r.nieva = true; }
  else if (c >= 95) { r.cubierto = 1; r.lluvia = true; r.llueve = 1; r.tormenta = true; }
  else r.cubierto = 0.5;
  return r;
}
// settings.cielo: "despejado" | "nublado" | "cubierto" | "niebla" | "llovizna" | "lluvia" | "tormenta" | "nieve" | numero 0..1
function cieloForzado(v) {
  if (v === undefined || v === null || v === "") return null;
  var s = String(v).toLowerCase();
  var r = function (cub, extra) { var o = { cubierto: cub, nieva: false, niebla: 0, lluvia: false, llueve: 0, tormenta: false }; for (var k in extra) o[k] = extra[k]; return o; };
  if (s === "despejado" || s === "sol") return r(0, {});
  if (s === "nublado" || s === "parcial") return r(0.55, {});
  if (s === "cubierto") return r(1, {});
  if (s === "niebla") return r(0.8, { niebla: 0.8 });
  if (s === "llovizna") return r(1, { lluvia: true, llueve: 0.3 });
  if (s === "lluvia") return r(1, { lluvia: true, llueve: 0.6 });
  if (s === "tormenta") return r(1, { lluvia: true, llueve: 1, tormenta: true });
  if (s === "nieve") return r(1, { nieva: true });
  var n = Number(v);
  return isNaN(n) ? null : r(clamp(n, 0, 1), {});
}

// ---- viento --------------------------------------------------------------------------------------------------------------------
// km/h y direccion (grados de DONDE viene, como Open-Meteo) -> px de arte por segundo hacia donde va. Sin dato: brisa suave del oeste.
var PX_POR_KMH = 0.15, VIENTO_BASE = [6, 270];
function viento(kmh, dir) {
  var v = clamp(isNaN(Number(kmh)) ? VIENTO_BASE[0] : Number(kmh), 0, 80) * PX_POR_KMH;
  var a = (isNaN(Number(dir)) ? VIENTO_BASE[1] : Number(dir)) * Math.PI / 180;
  return [-Math.sin(a) * v, Math.cos(a) * v];
}

// ---- todo junto -----------------------------------------------------------------------------------------------------------------
// e: { ms, hora (0..24), temp (°C, ya suavizada), cielo: {cubierto,nieva,niebla,llueve,tormenta}, viento: [px/s x, y], kmh, estacion: nombre|"" }
// -> { amb:[r,g,b,k], amb2:[cubierto, niebla, G (hielo; 0 = no), red], hie:[G, base, escarchaHoja, modo], est:[hojas, petalos, orilla, nieva],
//      ven:[vx, vy, amanecer, 0], pesos,
//      F2: llueve 0..1 (anillos de gotas), tormenta (relampagos), crestas 0..1 (viento > 40 km/h), calor (>= 28 °C), mediodia (12-16,5 h),
//          verano 0..1 (peso; 3.er/4.o nenufar y 2.o loto), cerrado (lotos cerrados por la estacion: otono e invierno) }
var CRESTAS_KMH = 40, CRESTAS_PLENAS = 70, CALOR = 28, MEDIODIA = [12, 16.5];
// crestas claras con viento fuerte: nada hasta 40 km/h; por encima, de 0,3 (pocas) a 1 (a 70 km/h)
function crestas(kmh) { var k = isNaN(Number(kmh)) ? 0 : Number(kmh); return k > CRESTAS_KMH ? 0.3 + 0.7 * clamp((k - CRESTAS_KMH) / (CRESTAS_PLENAS - CRESTAS_KMH), 0, 1) : 0; }
function calcular(e) {
  var w = estacion(e.ms, e.estacion), ag = agua(e.temp), c = e.cielo || cielo(null), h = e.hora;
  var hi = hielo(e.temp), modo = hi[0] > 0 ? 2 : 0;
  // escarcha fina (grado 1): las mananas muy frias del invierno de calendario, sin helada de verdad
  if (!modo && w.invierno > 0.5 && h < 10 && e.temp <= 4) { modo = 1; hi = [0, 0, 0.6]; }
  // niebla: mananas frias (3-9 °C) hasta las 10 h, y la niebla real del cielo; se levanta entre las 8,5 y las 10 h
  var frio = clamp((10 - e.temp) / 2, 0, 1) * clamp((e.temp - 2) / 1.5, 0, 1);       // 1 entre 3 y 8 °C, 0 a >=10 o <=2 °C
  var manana = h < 6 ? 1 : clamp((10 - h) / 1.5, 0, 1);
  var nb = Math.max(frio * manana, c.niebla || 0);
  if (modo === 2 && hi[0] > 1.5) nb *= 0.5;                                          // con helada fuerte la niebla es menos
  // amanecer: la luz melocotonada de las hebras espesas entre las 6 y las 9 h
  var am = clamp(1 - Math.abs(h - 7.5) / 2, 0, 1);
  return {
    pesos: w,
    amb: [ag.rgb[0], ag.rgb[1], ag.rgb[2], ag.k],
    amb2: [c.cubierto, nb, hi[0], ag.red],
    hie: [hi[0], hi[1], hi[2], modo],
    est: [Math.round(10 * w.otono), Math.round(16 * w.primavera), clamp(e.temp - 27, 0, 3), c.nieva ? 1 : 0],
    ven: [e.viento[0], e.viento[1], am, 0],
    lluvia: !!c.lluvia,                                  // T2: la rana sale 3x mas a menudo
    llueve: c.lluvia ? clamp(c.llueve || 0.6, 0, 1) : 0,
    tormenta: !!c.tormenta,
    crestas: crestas(e.kmh),
    calor: e.temp >= CALOR,
    mediodia: h >= MEDIODIA[0] && h < MEDIODIA[1],
    verano: w.verano,
    cerrado: w.otono + w.invierno > 0.5
  };
}

// temperatura «media de la ultima hora»: suavizado exponencial con tau (s); la primera lectura se toma tal cual
function suavizar(previa, nueva, dt, tau) {
  if (previa === null || previa === undefined || isNaN(previa)) return nueva;
  return previa + (nueva - previa) * (1 - Math.exp(-dt / (tau || 1800)));
}

// lectura del tiempo (host.weather()) -> { temp, cielo, viento:[kmh, dir] }; sin dato 15 °C y despejado
// w: { temperature (°C o °F segun unit), unit, code, text, wind, windDir, at } o null
function lectura(w, ahora) {
  var base = { temp: 15, cielo: cielo(null), kmh: NaN, dir: NaN, real: false };
  if (!w || typeof w.temperature !== "number" || isNaN(w.temperature)) return base;
  if (w.at && ahora - w.at > 3 * 3600 * 1000) return base;                           // lectura de mas de 3 h: no vale
  var t = w.unit === "°F" || w.unit === "F" ? (w.temperature - 32) / 1.8 : w.temperature;
  var c = cielo(w.code, w.text), p = Number(w.precip);
  // F3: si el codigo/texto no dice lluvia ni nieve pero cae agua (precipitacion de la hora actual >= 0,1 mm), se trata como lluvia
  // (0,3 llovizna .. 0,9 fuerte segun mm); un codigo que ya dice lluvia/nieve manda
  if (!c.lluvia && !c.nieva && p >= 0.1) { c.cubierto = 1; c.lluvia = true; c.llueve = clamp(0.3 + p * 0.3, 0.3, 0.9); }
  return { temp: t, cielo: c, kmh: Number(w.wind), dir: Number(w.windDir), real: true };
}
