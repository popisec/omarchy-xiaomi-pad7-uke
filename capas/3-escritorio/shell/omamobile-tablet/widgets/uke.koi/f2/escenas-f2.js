.pragma library
// escenas-f2.js — escenas deterministas de F2 (agua y estaciones) para el PC (render-f2.sh). Cada escena = los mismos ajustes que se fuerzan
// en la tablet (estacion, temp, cielo, viento, vientoDir, hora, momento) + extras de prueba (generaciones del camino, lotos de recuerdo).
var T0 = 1796554800000;   // 6-dic-2026 12:00
var DIA = 86400000;
var ESC = {
  verano:      { est: "verano", temp: 24, hora: 11, fps: 4, dur: 1 },
  calor:       { est: "verano", temp: 31, hora: 13, fps: 8, dur: 30 },
  calorTarde:  { est: "verano", temp: 31, hora: 18, fps: 8, dur: 2 },
  otono:       { est: "otono", temp: 13, hora: 12, fps: 4, dur: 1 },
  niebla:      { est: "invierno", temp: 6, hora: 8, fps: 4, dur: 4 },
  nubes:       { est: "otono", temp: 15, cielo: "cubierto", hora: 12, fps: 4, dur: 4 },
  lluvia:      { est: "otono", temp: 13, cielo: "lluvia", hora: 12, fps: 8, dur: 4 },
  tormenta:    { est: "otono", temp: 13, cielo: "tormenta", viento: 55, vientoDir: 250, hora: 12, fps: 8, dur: 40, t0: 0 },
  viento:      { est: "otono", temp: 13, cielo: "nublado", viento: 60, vientoDir: 270, hora: 12, fps: 8, dur: 4 },
  helada:      { est: "invierno", temp: 0.5, hora: 12, fps: 4, dur: 1 },
  llovizna:    { est: "otono", temp: 13, cielo: "llovizna", hora: 12, fps: 8, dur: 3 },
  nieblaNoche: { est: "invierno", temp: 8, cielo: "niebla", hora: 3, fps: 4, dur: 2 },
  vientoNorte: { est: "otono", temp: 13, cielo: "nublado", viento: 60, vientoDir: 0, hora: 12, fps: 8, dur: 3 },
  vientoNO:    { est: "otono", temp: 13, cielo: "nublado", viento: 60, vientoDir: 315, hora: 12, fps: 8, dur: 3 },
  camino12:    { est: "ninguna", temp: 15, hora: 12, fps: 4, dur: 1, gen: 12 },
  camino45:    { est: "ninguna", temp: 15, hora: 12, fps: 4, dur: 1, gen: 45 },
  lotos:       { est: "ninguna", temp: 15, hora: 12, fps: 4, dur: 1, lotos: [5, 27.5, 28.5, 29.5] }
};
function cielo(C, e) { return e.cielo ? C.cieloForzado(e.cielo) : C.cielo(null); }
function preparar(K, Cr, C, nombre) {
  var e = ESC[nombre], st = K.crear(420, 148, { semilla: 11, ahora: T0, edades: [38, 30] });
  var cr = Cr.crear({ semilla: 7, forzar: {} });
  cr.rana.prox = 1e9;
  var m = K.momento(e.momento || "auto", e.hora);
  st.noche = m[1];
  st.temp = e.temp;
  if (e.gen) st.generaciones = e.gen;
  if (e.lotos) {
    for (var i = 0; i < e.lotos.length; i++)
      st.recuerdos.push({ id: 900 + i, nombreIdx: i, nombre: "R" + i, nacimiento: T0 - 80 * DIA, muerte: T0 - e.lotos[i] * DIA, genes: st.peces[0].genes,
                          variedad: "kohaku", x: 60 + i * 90, y: 40 + (i % 2) * 50, gen: 1 });
    K.rehacerLotos(st);
  }
  var cl = C.calcular({ ms: T0, hora: e.hora, temp: e.temp, cielo: cielo(C, e), estacion: e.est, kmh: e.viento,
                        viento: C.viento(e.viento === undefined ? NaN : e.viento, e.vientoDir === undefined ? NaN : e.vientoDir) });
  return { st: st, cr: cr, e: e, m: m, clima: cl };
}
function ctx(p) {
  var c = p.clima;
  return { ahora: T0, noche: p.m[1], lluvia: c.lluvia, temp: p.e.temp, verano: c.pesos.verano > 0.5, estacionForzada: p.e.est,
           calor: c.calor, mediodia: c.mediodia };
}
