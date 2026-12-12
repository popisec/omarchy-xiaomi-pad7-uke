.pragma library
// escenas.js — guiones deterministas para comparar el nado ANTES/DESPUES en el PC (render.sh) y en node (test-giro.js).
// preparar(K, nombre) -> st ;  guion(K, st, nombre, t) se llama antes de cada paso (t = segundos desde el inicio).
var T0 = 1796554800000;   // 6-dic-2026 12:00 (dia)
var ESC = {
  recto:   { fps: 8,  dur: 9,  solo: true,  x: 46, y: 40, ang: 0, tx: 198, ty: 40 },
  suave:   { fps: 8,  dur: 9,  solo: true,  x: 36, y: 60, ang: 0, tx: 198, ty: 60, t1: 1.5, tx1: 118, ty1: 16 },
  vuelta:  { fps: 8,  dur: 11, solo: true,  x: 70, y: 44, ang: 0, tx: 198, ty: 44, t1: 1.5, tx1: 24, ty1: 40 },
  cerrado: { fps: 12, dur: 10, solo: true,  x: 60, y: 46, ang: 0, tx: 198, ty: 46, toques: [[1.5, 72, 24]] },
  comer:   { fps: 12, dur: 16, solo: false, toques: [[2, 106, 36], [9, 58, 56]] },
  libre:   { fps: 8,  dur: 24, solo: false },
  demo:    { fps: 8,  dur: 14, solo: false, demo: true }      // viejo, joven y alevines (escena de la maqueta), moviendose
};
function preparar(K, nombre) {
  var e = ESC[nombre], st = K.crear(212, 80, e.demo ? { semilla: 11, ahora: T0, demo: true } : { semilla: 11, ahora: T0, edades: [38, 30] });
  if (e.solo) {
    st.peces.length = 1;
    var f = st.peces[0];
    f.x = e.x; f.y = e.y; f.ang = e.ang; f.curva = 0; f.giro = 0; f.vel = 8.5; f.cu = null; f.tx = e.tx; f.ty = e.ty; f.espera = 99;
  }
  st._hechos = {};
  return st;
}
function guion(K, st, nombre, t) {
  var e = ESC[nombre], f = st.peces[0], i;
  if (e.solo) {
    f.espera = 99;
    if (e.t1 !== undefined && t >= e.t1) { f.tx = e.tx1; f.ty = e.ty1; } else { f.tx = e.tx; f.ty = e.ty; }
  }
  if (e.toques) for (i = 0; i < e.toques.length; i++)
    if (t >= e.toques[i][0] && !st._hechos[i]) { st._hechos[i] = 1; K.tocar(st, e.toques[i][1], e.toques[i][2]); }
}
