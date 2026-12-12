// test-f5.js — F5 de uke.koi (KOI-F5-ALBUM-20261210): orden del album, textos y fuente, abrir/cerrar/pasar, uniformes (siempre las mismas
// claves; ceros con el album cerrado), pez de la ficha (adulto, solo ondula la cola), historia simulada de 6 meses (varios muertos y un raro)
// y guardar/cargar con su tamano. node test-f5.js (tambien node test.js). `node test-f5.js buscar` lista semillas para la historia.
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("giro.js"), Giro);
const K = { Giro }; vm.runInNewContext(lee("koi.js"), K);
const Al = {}; vm.runInNewContext(lee("album.js"), Al);
let fallos = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { fallos++; console.log("FALLO:", m); } };
const DIA = 86400000, AHORA = new Date(2026, 11, 10, 22, 0).getTime();

if (process.argv[2] === "buscar") {
  for (let s = 1; s < 200; s++) { const r = Al.resumen(K, Al.simular(K, s, 210, 74)); if (r.raros === 1 && r.muertos >= 5) console.log(s, JSON.stringify(r)); }
  process.exit(0);
}

// ---- orden -------------------------------------------------------------------------------------------------------------------------
{
  const f = (id, nac, muerte) => ({ id, nombre: "N" + id, variedad: "kohaku", genes: { semilla: id }, nacimiento: nac, muerte, gen: 1, vivo: !muerte });
  const o = Al.orden([f(1, 100, 900), f(2, 300, null), f(3, 50, 2000), f(4, 200, null), f(5, 10, null), f(6, 60, 1500)]);
  ok(o.map((x) => x.id).join() === "5,4,2,3,6,1", "vivos por edad (mayor primero) y luego muertos (el mas reciente primero): " + o.map((x) => x.id).join());
  ok(Al.orden([f(1, 100, 900)]).length === 1 && Al.orden([]).length === 0, "orden con una ficha y sin ninguna");
}

// ---- textos y fuente -----------------------------------------------------------------------------------------------------------------
{
  const nac = new Date(2026, 11, 6, 9).getTime(), muere = new Date(2027, 1, 4, 18).getTime();
  ok(Al.fechas({ nacimiento: nac, muerte: muere }) === "6 DIC - 4 FEB", "fechas de uno que vivio: " + Al.fechas({ nacimiento: nac, muerte: muere }));
  ok(Al.fechas({ nacimiento: nac, muerte: null }) === "6 DIC -", "fechas de uno vivo");
  ok(Al.codigo("a") === 1 && Al.codigo("Z") === 26 && Al.codigo("0") === 27 && Al.codigo("9") === 36 && Al.codigo("-") === 37 && Al.codigo("/") === 38 && Al.codigo(" ") === 0,
     "codigos de la fuente 3x5 (atlas.py)");
  ok(Al.codigo("Á") === 1 && Al.codigo("ñ") === 14 && Al.codigo("·") === 0, "tildes sin tilde, lo desconocido = espacio");
  const p = Al.empaquetar("BRETEMA", 1)[0];
  ok(p[0] === 2 + 40 * 18 && p[3] === 1 && Math.max.apply(null, p) <= 1599, "2 letras por componente (c0 + 40 c1 <= 1599)");
  const dec = (v, i) => { const x = v[Math.floor((i % 8) / 2)], hi = Math.floor((x + 0.5) / 40); return i % 2 ? hi : x - 40 * hi; };
  const s = "16 DIC - 14 FEB", e = Al.empaquetar(s, 2);
  let t = ""; for (let i = 0; i < 16; i++) { const c = dec(e[i < 8 ? 0 : 1], i); t += c === 0 ? " " : c <= 26 ? String.fromCharCode(64 + c) : c <= 36 ? String(c - 27) : c === 37 ? "-" : "/"; }
  ok(t.trimEnd() === s, "decodificar como el shader devuelve el texto: '" + t + "'");
  // la fuente: el atlas tiene los dos glifos nuevos (codigo 37 y 38 en x = 20 y 24, y = 53)
  const py = fs.readFileSync(path.join(__dirname, "atlas.py"), "utf8");
  ok(/"-": \["000", "000", "111", "000", "000"\]/.test(py) && /"0123456789" \+ "-\/"/.test(py), "atlas.py con guion y barra");
}

// ---- historia simulada -----------------------------------------------------------------------------------------------------------
const st = Al.historiaPrueba(K, AHORA, 210, 74);
const filas = K.album(st), res = Al.resumen(K, st);
console.log(`historia simulada (semilla ${Al.HIST_SEMILLA}, ${Al.HIST_DIAS} dias): ${res.vivos} vivos, ${res.muertos} muertos, ${res.raros} raro(s), ${res.gen} generaciones`);
ok(res.muertos >= 5 && res.raros >= 1 && res.vivos >= 2, "historia: varios muertos, un raro y peces vivos");
ok(filas.every((f) => f.nacimiento <= AHORA && (!f.muerte || (f.muerte <= AHORA + 60000 && f.muerte > f.nacimiento))), "historia corrida a hoy: nada en el futuro");
ok(Math.min.apply(null, filas.map((f) => f.nacimiento)) < AHORA - 150 * DIA, "historia: el mas antiguo nacio hace > 150 dias");
const st2 = Al.historiaPrueba(K, AHORA, 210, 74);
ok(JSON.stringify(K.guardar(st)) === JSON.stringify(K.guardar(st2)), "historia determinista");
const st3 = Al.historiaPrueba(K, AHORA + 40 * DIA, 210, 74);
ok(K.album(st3).length === filas.length && K.album(st3).every((f, i) => Math.abs(f.nacimiento - filas[i].nacimiento - 40 * DIA) < 2 * 3600000), "otro dia: la misma historia, corrida");

// ---- guardar / cargar ------------------------------------------------------------------------------------------------------------
{
  const o = K.guardar(st), txt = JSON.stringify(o);
  const st4 = K.cargar(JSON.parse(txt), AHORA + 60000, { W: 210, H: 74 });
  const a1 = Al.orden(K.album(st)).map((f) => [f.id, f.nombre, f.variedad, f.nacimiento, f.muerte, f.gen].join("|"));
  const a2 = Al.orden(K.album(st4)).map((f) => [f.id, f.nombre, f.variedad, f.nacimiento, f.muerte, f.gen].join("|"));
  ok(a1.join() === a2.join(), "guardar/cargar conserva el album (id, nombre, variedad, fechas, generacion)");
  ok(JSON.stringify(K.album(st).map((f) => f.genes)) === JSON.stringify(K.album(st4).map((f) => f.genes)), "guardar/cargar conserva los genes");
  console.log(`estado guardado de la historia: ${txt.length} B (${o.p.length} peces, ${o.r.length} recuerdos, ${o.h.length} huevos)`);
  ok(txt.length <= 2048, "estado guardado <= 2 KB con la historia: " + txt.length);
  // tope: 16 recuerdos (MAXRECUERDOS) + 6 peces vivos con numeros grandes
  const big = JSON.parse(txt);
  while (big.r.length < 16) big.r.push(big.r[0].slice());
  big.r = big.r.slice(0, 16).map((r, i) => [990 + i, 27, 29999999, 29999999, 6, 7, 7, 6, 9972, 999, 999, 99]);
  big.p = [0, 1, 2, 3, 4, 5].map((i) => [1000 + i, 27, 29999999, 6, 7, 7, 6, 9972, 9999, 700, 1, 99]);
  const tb = JSON.stringify(big).length;
  console.log(`estado guardado en el peor caso (16 recuerdos + 6 peces, numeros maximos): ${tb} B`);
  ok(tb <= 2048, "tambien el peor caso cabe en 2 KB: " + tb + " B");
}

// ---- abrir, pasar, cerrar ---------------------------------------------------------------------------------------------------------
{
  const al = Al.crear(K, st, AHORA), N = al.filas.length;
  ok(N === filas.length && al.filas[0].vivo && !al.filas[N - 1].vivo, "el album empieza por los vivos y acaba en los muertos");
  ok(al.k === 0 && al.abierto, "recien abierto: k = 0");
  let t = 0; while (al.k < 1 && t < 2) { Al.step(al, 1 / 12); t += 1 / 12; }
  ok(Math.abs(t - 0.4) < 0.1, "se oscurece en 0,4 s a 12 fps: " + t.toFixed(2));
  ok(Al.tocar(al, 10, 210) === "anterior" && al.i === N - 1, "tercio izquierdo: anterior (da la vuelta)");
  ok(Al.tocar(al, 200, 210) === "siguiente" && al.i === 0, "tercio derecho: siguiente");
  Al.tocar(al, 200, 210); Al.tocar(al, 200, 210); ok(al.i === 2, "tres fichas");
  // 30 s sin tocar: se cierra solo; tocar reinicia la cuenta
  for (let i = 0; i < 12 * 20; i++) Al.step(al, 1 / 12);
  Al.tocar(al, 150, 210 * 2); // 150 de 420: tercio central -> cierra
  ok(!al.abierto, "tercio central: cierra");
  let pasos = 0; while (Al.step(al, 1 / 12)) pasos++;
  ok(al.k === 0 && pasos <= 5, "al cerrar se aclara en 0,4 s");
  const b = Al.crear(K, st, AHORA);
  for (let i = 0; i < 12 * 29; i++) Al.step(b, 1 / 12);
  ok(b.abierto, "a los 29 s sigue abierto");
  Al.tocar(b, 10, 210);
  for (let i = 0; i < 12 * 29; i++) Al.step(b, 1 / 12);
  ok(b.abierto, "tocar reinicia los 30 s");
  for (let i = 0; i < 12 * 2; i++) Al.step(b, 1 / 12);
  ok(!b.abierto, "30 s sin tocar: se cierra solo");
  // sin muertos: se abre igual con los vivos
  const v = K.crear(210, 74, { semilla: 3, ahora: AHORA });
  const c = Al.crear(K, v, AHORA);
  ok(c.filas.length === 2 && c.filas.every((f) => f.vivo), "sin muertos: muestra los vivos");
  ok(Al.tocar(c, 10, 210) === "anterior", "dos fichas: se puede pasar");
}

// ---- ficha y uniformes ------------------------------------------------------------------------------------------------------------
{
  const CL = ["alb", "alc", "alx", "alp", "at0", "at1", "at2", "at3", "at4", "at5", "apa", "apb", "apc", "apd", "ape"];
  const u0 = Al.uniformes(null, st, {}, K);
  ok(CL.every((k) => u0[k] && u0[k].every((x) => x === 0)) && Object.keys(u0).length === CL.length, "cerrado: las 15 claves a cero");
  const al = Al.crear(K, st, AHORA);
  ok(Al.uniformes(al, st, {}, K).alb[0] === 0, "k = 0: ceros (sin coste)");
  for (let i = 0; i < 6; i++) Al.step(al, 1 / 12);
  let raroVisto = false, maxW = 0;
  for (let i = 0; i < al.filas.length; i++) {
    al.i = i;
    const u = Al.uniformes(al, st, {}, K), fi = Al.ficha(al, 210, 74), f = al.filas[i];
    ok(Object.keys(u).length === CL.length, "abierto: las mismas claves");
    ok(fi.x0 >= 1 && fi.x0 + fi.w <= 209 && fi.y0 >= 1 && fi.py + 2 <= 74, `ficha ${i} dentro de 210x74`);
    maxW = Math.max(maxW, fi.w);
    ok(u.apc[0] === 22 && u.apc[1] === 3.8 && u.apd[3] === 32 + ["kohaku", "sanke", "showa", "ogon", "tancho", "asagi", "karasu", "bekko"].indexOf(f.variedad), "pez adulto con su variedad");
    ok(u.ape[2] === f.genes.semilla % 97, "pez con su semilla (manchas)");
    // el pez cabe en la franja del pez y no pisa el texto
    const xs = [u.apa[0], u.apa[2], u.apb[0], u.apb[2], u.apd[0]], ys = [u.apa[1], u.apa[3], u.apb[1], u.apb[3], u.apd[1]];
    ok(Math.min.apply(null, xs) - 8 > fi.x0 && Math.max.apply(null, xs) + 2 < fi.x0 + fi.w && Math.max.apply(null, ys) + 3 < fi.ly, "pez dentro de la ficha y por encima del texto");
    if (f.raro) { raroVisto = true; ok(u.alb[1] === 1, "raro: marco dorado"); } else ok(u.alb[1] === 0, "comun: sin marco dorado");
    ok(al.filas.length > 9 ? (u.alb[2] === 0 && u.alp[2] === 1 && fi.pag === `${i + 1}/${al.filas.length}`) : u.alb[2] === al.filas.length, "puntos o «i/n»");
  }
  ok(raroVisto, "la historia tiene un raro con su ficha");
  console.log(`fichas: ${al.filas.length}, ancho maximo ${maxW} px de arte`);
  // nadando en el sitio: la cabeza quieta, la cola ondula
  al.i = 0;
  const caps = [];
  for (let i = 0; i < 12; i++) { Al.step(al, 1 / 12); caps.push(Al.uniformes(al, st, {}, K)); }
  const rango = (sel) => { const v = caps.map(sel); return Math.max.apply(null, v) - Math.min.apply(null, v); };
  ok(rango((u) => u.apa[0]) < 0.01 && rango((u) => u.apa[1]) < 0.01 && rango((u) => u.apa[3]) < 0.01, "la cabeza no se mueve");
  ok(rango((u) => u.apd[1]) > 0.5 || rango((u) => u.apd[2]) > 0.2, "la cola ondula: " + rango((u) => u.apd[1]).toFixed(2) + " px, aleta " + rango((u) => u.apd[2]).toFixed(2) + " rad");
  // tamanos de casilla: 2x2 (~100x74) y 6x3 (~320x112)
  for (const [W, H] of [[100, 74], [320, 112], [140, 60]]) {
    const s2 = Al.historiaPrueba(K, AHORA, W, H), a2 = Al.crear(K, s2, AHORA);
    let dentro = true;
    for (let i = 0; i < a2.filas.length; i++) { a2.i = i; const fi = Al.ficha(a2, W, H); if (fi.x0 < 0 || fi.x0 + fi.w > W || fi.py + 2 > H) dentro = false; }
    ok(dentro, `fichas dentro en ${W}x${H}`);
  }
}

console.log(fallos ? `test-f5: ${fallos} FALLOS de ${n}` : `test-f5: ${n} comprobaciones en verde`);
process.exit(fallos ? 1 : 0);
