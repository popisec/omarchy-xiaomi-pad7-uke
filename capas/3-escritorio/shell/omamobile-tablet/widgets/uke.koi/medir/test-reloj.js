// node test-reloj.js — pruebas de reloj.js (cuantizacion, cambia, plan, msHastaPaso).
const fs = require("fs"), vm = require("vm"), path = require("path");
const R = {}; vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../reloj.js"), "utf8").replace(/^\.pragma library.*$/m, ""), R);
let fallos = 0; const ok = (c, m) => { if (!c) { fallos++; console.log("FALLO:", m); } };
// cambia(): cuantiza y compara con lo ultimo pintado
const r = R.nuevo(1);
ok(R.cambia(r, { f0a: [10.2, 20.1, 12, 20] }, 0) === true, "primer fotograma pinta");
ok(R.cambia(r, { f0a: [10.4, 20.3, 12.3, 20.4] }, 0) === false, "cambio sub-pixel no pinta");
ok(R.cambia(r, { f0a: [10.6, 20.3, 12.3, 20.4] }, 0) === true && r.dif[0] === "f0a", "cruce de pixel pinta");
ok(R.cambia(r, { f0a: [10.6, 20.3, 12.3, 20.4] }, 0.25) === true && r.dif[0] === "time", "paso de agua pinta");
ok(R.cambia(r, { al0: [5.1, 5.1, 0.1, 3.2] }, 0.25) === true, "alevin nuevo");
ok(R.cambia(r, { al0: [5.2, 4.9, 0.12, 3.9] }, 0.25) === false, "alevin sub-pixel/sub-angulo/misma fase");
// plan(): calendario (decision del dueno: 8 de dia, 12 al tocar/comer, 6 de noche, siesta apagada por defecto)
const P = c => R.plan(Object.assign({ cfg: 8, noche: false, fpsNoche: 6, fpsToque: 12, granos: 0, onda: -1, hundiendo: false, cortejo: false, siesta: false, ocio: 0 }, c));
ok(P({}).fps === 8 && P({}).paso === 0.25, "dia en calma: 8");
ok(P({ noche: true }).fps === 6, "noche: 6");
ok(P({ onda: 0.2 }).fps === 12 && P({ onda: 1.6 }).fps === 8, "toque: 12 durante la onda");
ok(P({ granos: 3 }).fps === 12 && P({ cortejo: true }).fps === 12, "comiendo/cortejo: 12");
ok(P({ ocio: 95 }).fps === 8, "siesta apagada por defecto");
ok(P({ siesta: true, ocio: 95 }).fps === 2 && P({ siesta: true, ocio: 95 }).paso === 0.5, "siesta activada: 2 fps, agua a 2 pasos/s");
ok(P({ siesta: true, ocio: 95, hundiendo: true }).fps === 12, "hundimiento aunque sea siesta");
for (const cfg of [1, 3, 5, 7, 8, 9, 11, 12, 30]) { const f = P({ cfg: cfg }).fps; ok(120 % f === 0, "fps " + f + " no divide 120 Hz"); }
// msHastaPaso
ok(R.msHastaPaso(0.1) === 150 && R.msHastaPaso(0.25) === 250, "msHastaPaso");
console.log(fallos ? fallos + " fallos" : "reloj.js OK");
process.exit(fallos ? 1 : 0);
