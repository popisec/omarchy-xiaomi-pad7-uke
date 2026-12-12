.pragma library
// escenas de la revision final (F7b), SOLO PC: hundimiento C, las 8 variedades, fases de luna. 210x74 = lienzo real de la tablet.
var T0 = 1796554800000, DIA = 86400000;
var ESC = {
  hundimiento: { fps: 8, dur: 19, noche: 0 },
  variedadesA: { fps: 4, dur: 1, noche: 0, vars: ["kohaku", "sanke", "showa", "ogon"] },
  variedadesB: { fps: 4, dur: 1, noche: 0, vars: ["tancho", "asagi", "karasu", "bekko"] },
  viejos:      { fps: 4, dur: 1, noche: 0, vars: ["asagi", "bekko", "kohaku", "showa"], edad: 80 },
  luna0:  { fps: 4, dur: 1, noche: 1, fase: 0 },
  luna25: { fps: 4, dur: 1, noche: 1, fase: 0.25 },
  luna50: { fps: 4, dur: 1, noche: 1, fase: 0.5 },
  luna75: { fps: 4, dur: 1, noche: 1, fase: 0.75 }
};
function preparar(K, Cr, nombre) {
  var e = ESC[nombre], st = K.crear(210, 74, { semilla: 3, ahora: T0, edades: [38, 30] }), ahora = T0;
  var cr = Cr.crear({ semilla: 7, forzar: {} }); cr.rana.prox = 1e9;
  st.noche = e.noche;
  if (nombre === "hundimiento") {
    st.peces[0].vidaPrevista = 21; K.mostrar(st, false); K.ponerAlDia(st, T0 + 3 * DIA); K.mostrar(st, true); ahora = T0 + 3 * DIA;
  }
  if (e.vars) {
    st.peces.length = 0;
    var pos = [[42, 34], [112, 44], [176, 54], [70, 62]];
    for (var i = 0; i < e.vars.length; i++) K.nuevoPez(st, e.edad ? "viejo" : "adulto", e.vars[i], 4 + i * 3, pos[i][0], pos[i][1], 0, 0, i, e.edad || 30);
    st.quieto = true;
  }
  return { st: st, cr: cr, e: e, ahora: ahora };
}
function ctx(e, st) { return { ahora: T0, noche: e.noche, lluvia: false, temp: 15, verano: false, estacionForzada: "" }; }
