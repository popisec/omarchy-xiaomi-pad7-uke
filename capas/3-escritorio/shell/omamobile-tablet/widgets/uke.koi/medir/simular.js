// node simular.js [segundos=120] — estima que fraccion de fotogramas son identicos a resolucion de arte (ver OPTIMIZAR.md).
// Escenarios: calma (dia), noche, comiendo (toques cada 7 s), tarde. fps 4/6/8/12/24 y rejillas 0,5 (actual) / 1 px.
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("../giro.js"), Giro);        // koi.js hace `.import "giro.js" as Giro` (QML)
const K = { Giro: Giro }; vm.runInNewContext(lee("../koi.js"), K);
const rs = fs.readFileSync(path.join(__dirname, "../reloj.js"), "utf8").replace(/^\.pragma library.*$/m, "");
const R = {}; vm.runInNewContext(rs, R);
const SEG = +process.argv[2] || 120, W = 318, H = 120;   // tamano tipico de la casilla 4x2 (1600 px / 5)

// igualdad exacta (lo que hace hoy Widget.aplicar con `prev`) o cuantizada
function correr(escena, fps, g, semilla) {
  const st = K.crear(W, H, { semilla: semilla });
  const m = K.momento(escena.momento, 12); st.noche = m[1];
  const dt = 1 / fps, n = Math.round(SEG * fps), ex = {}, r = R.nuevo(g);
  let igualesExactos = 0, reloj = 0, pintar = 0, tareas = 0;
  for (let i = 0; i < n; i++) {
    reloj += dt;
    if (escena.toques && i % Math.round(escena.toques * fps) === Math.round(2 * fps)) K.tocar(st, W * (0.2 + 0.6 * ((i / fps / escena.toques) % 1)), H * 0.5);
    K.step(st, dt);
    const u = K.uniformes(st, m[0], m[1]), tw = Math.floor(reloj * 4) / 4;
    // exacto: ¿alguna uniforme distinta de la anterior (ya cuantizada a 0,5 en koi.js) o el tiempo?
    let ig = true; for (const k in u) { const a = u[k], p = ex[k]; if (!p || p[0] !== a[0] || p[1] !== a[1] || p[2] !== a[2] || p[3] !== a[3]) { ig = false; ex[k] = a; } }
    if (ex.time !== tw) { ig = false; ex.time = tw; }
    if (ig) igualesExactos++;
    if (R.cambia(r, u, tw)) pintar++;
  }
  return { fps, g, exactos: igualesExactos / n, cuant: 1 - pintar / n, repintados_s: pintar / SEG };
}
const escenas = { calma: { momento: "dia" }, noche: { momento: "noche" }, tarde: { momento: "tarde" }, comiendo: { momento: "dia", toques: 7 } };
const out = [];
for (const [nombre, es] of Object.entries(escenas)) for (const fps of [4, 6, 8, 12, 24, 60]) for (const g of [0.5, 1, 2]) {
  // media de 3 semillas
  const rs3 = [1, 2, 3].map(s => correr(es, fps, g, 1000 * s + 7));
  const avg = k => rs3.reduce((a, x) => a + x[k], 0) / rs3.length;
  out.push({ escena: nombre, fps, rejilla: g, redundantes_exactos: +avg("exactos").toFixed(3), redundantes_cuant: +avg("cuant").toFixed(3), repintados_por_s: +avg("repintados_s").toFixed(2) });
}
console.log("escena,fps,rejilla_px,frames_identicos_exacto,frames_identicos_cuantizado,repintados_por_s");
for (const o of out) console.log([o.escena, o.fps, o.rejilla, o.redundantes_exactos, o.redundantes_cuant, o.repintados_por_s].join(","));
