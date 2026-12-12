.pragma library
// escenas-f4.js — escenas deterministas de F4 (reacciones a la tablet) para el PC (render-f4.sh). Mismos forzados que en la tablet
// (cargando, musica, fecha, fuegos, gota simulada) sobre el estanque de F2 (escenas-f2.js: preparar).
var T0 = 1796554800000;   // 6-dic-2026 12:00
var ESC = {
  gota:            { est: "ninguna", temp: 15, hora: 12, fps: 12, dur: 2.2, gota: 0.2, completo: false },
  cargando:        { est: "ninguna", temp: 15, hora: 12, fps: 8, dur: 6, cargando: true, completo: false },
  cargandoNoche:   { est: "ninguna", temp: 15, hora: 23, fps: 6, dur: 6, cargando: true, completo: false },
  musica:          { est: "ninguna", temp: 15, hora: 12, fps: 8, dur: 4.2, musica: true, completo: false },
  farolillosDia:   { est: "ninguna", temp: 15, hora: 12, fps: 4, dur: 1.5, farolillos: true, completo: false },
  farolillosTarde: { est: "ninguna", temp: 15, hora: 19.2, fps: 4, dur: 1.5, farolillos: true, completo: false },
  farolillosNoche: { est: "ninguna", temp: 15, hora: 23, fps: 6, dur: 3, farolillos: true, completo: false },
  fuegos:          { est: "ninguna", temp: 8, hora: 0.05, fps: 12, dur: 5, fuegos: true, completo: true }
};
function ctxRe(p, t) { var e = p.e; return { reloj: t, cargando: !!e.cargando, musica: !!e.musica, farolillos: !!e.farolillos, fuegos: !!e.fuegos }; }
function preparar(K, Cr, C, Re, nombre) {
  var e = ESC[nombre], st = K.crear(420, 148, { semilla: 11, ahora: T0, edades: [38, 30] });
  var cr = Cr.crear({ semilla: 7, forzar: {} });
  cr.rana.prox = 1e9;
  var m = K.momento("auto", e.hora);
  st.noche = m[1]; st.temp = e.temp;
  var cl = C.calcular({ ms: T0, hora: e.hora, temp: e.temp, cielo: C.cielo(null), estacion: e.est, kmh: NaN, viento: C.viento(NaN, NaN) });
  return { st: st, cr: cr, re: Re.crear({ semilla: 5 }), e: e, m: m, clima: cl };
}
function ctx(p) {
  var c = p.clima;
  return { ahora: T0, noche: p.m[1], lluvia: c.lluvia, temp: p.e.temp, verano: c.pesos.verano > 0.5, estacionForzada: p.e.est, calor: c.calor, mediodia: c.mediodia };
}
