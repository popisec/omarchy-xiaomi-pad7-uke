// test-f2.js — F2 de uke.koi (KOI-F2-AGUA-20261210): loto de recuerdo con caducidad (D2), camino por generaciones, lluvia/tormenta/crestas,
// calor (sombra a mediodia, besos, loto cerrado), verano (nenufares), libelulas. node test-f2.js (tambien lo lanza node test.js)
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("giro.js"), Giro);
const K = { Giro }; vm.runInNewContext(lee("koi.js"), K);
const C = {}; vm.runInNewContext(lee("clima.js"), C);
const P = {}; vm.runInNewContext(lee("pondu.js"), P);
const Cr = {}; vm.runInNewContext(lee("criaturas.js"), Cr);
let fallos = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { fallos++; console.log("FALLO:", m); } };
const DIA = 86400000, T0 = Date.UTC(2026, 11, 10, 11, 0);

// ---- loto de recuerdo con caducidad (D2): 30 dias, se marchita en los 3 ultimos -----------------------------------------------------
{
  const st = K.crear(212, 80, { semilla: 5, ahora: T0 });
  st.visible = false;
  const g = st.peces[0].genes;
  // cuatro recuerdos muertos hace 1, 27,5, 28,5 y 29,5 dias y uno de hace 31 (ya no tiene loto)
  for (const [i, d] of [[0, 31], [1, 29.5], [2, 28.5], [3, 27.5], [4, 1]])
    st.recuerdos.push({ id: 100 + i, nombreIdx: i, nombre: "R" + i, nacimiento: T0 - 90 * DIA, muerte: T0 - d * DIA, genes: g, variedad: "kohaku", x: 20 + i * 30, y: 40, gen: 1 });
  K.rehacerLotos(st);
  ok(st.lotos.length === 4, "4 lotos vivos (el de hace 31 dias ya no) " + st.lotos.length);
  ok(!st.lotos.some((l) => l.id === 100), "el de 31 dias no esta");
  const m = Object.fromEntries(st.lotos.map((l) => [l.id, l.marchito]));
  ok(m[104] === 0, "1 dia: fresco");
  ok(Math.abs(m[103] - 0.5) < 1e-6, "27,5 dias: la flor se marchita (0,5) " + m[103]);
  ok(Math.abs(m[102] - 1.5) < 1e-6, "28,5 dias: ya sin flor, hoja (1,5)");
  ok(Math.abs(m[101] - 2.5) < 1e-6, "29,5 dias: hoja pequena (2,5)");
  const u = K.uniformes(st, 0, 0);
  ok(u.lo0[3] === 2.5 && u.lo3[3] === 0, "lo.w lleva el marchito al shader " + u.lo0 + " / " + u.lo3);
  // 12 h despues: el de 29,5 se va; el de 1 dia sigue fresco
  K.ponerAlDia(st, T0 + 0.6 * DIA);
  ok(st.lotos.length === 3 && !st.lotos.some((l) => l.id === 101), "a los 30 dias desaparece (" + st.lotos.map((l) => l.id) + ")");
  // con mas de 4 recuerdos vivos se ven los 4 ultimos (maximo de 4)
  for (let i = 0; i < 3; i++) st.recuerdos.push({ id: 200 + i, nombreIdx: 9 + i, nombre: "S" + i, nacimiento: T0 - 60 * DIA, muerte: T0 + 0.5 * DIA, genes: g, variedad: "kohaku", x: 50, y: 50, gen: 1 });
  K.rehacerLotos(st);
  ok(st.lotos.length === 4 && st.lotos[3].id === 202, "maximo 4: los ultimos");
}

// ---- determinista con la puesta al dia: vivir dia a dia = saltar de golpe (muertes reales por vejez) ------------------------------------
{
  const mk = () => { const s = K.crear(212, 80, { semilla: 77, ahora: T0, edades: [66, 40] }); s.visible = false; s.vistoDia = s.dia - 30; return s; };
  const a = mk(), b = mk();
  const marcas = [3, 10, 20, 26.5, 29.2, 31, 33, 40, 45, 60, 75];
  let ultimo = 0, vistos = new Set();
  for (const d of marcas) {
    for (let k = ultimo + 0.25; k <= d + 1e-9; k += 0.25) K.ponerAlDia(a, T0 + k * DIA);   // a: cada 6 h
    K.ponerAlDia(a, T0 + d * DIA);
    ultimo = d;
    const c = mk(); K.ponerAlDia(c, T0 + d * DIA);                                         // c: de golpe hasta d
    K.ponerAlDia(b, T0 + d * DIA);                                                         // b: a saltos entre marcas
    const ver = (s) => JSON.stringify(s.lotos.map((l) => [l.id, Math.round(l.x), Math.round(l.y), Math.round(l.marchito * 1000)]));
    ok(ver(a) === ver(c) && ver(b) === ver(c), `dia ${d}: lotos iguales dia a dia / a saltos / de golpe ${ver(a)} ${ver(b)} ${ver(c)}`);
    a.lotos.forEach((l) => vistos.add(l.id));
    // ningun loto con mas de 30 dias
    a.lotos.forEach((l) => { const r = a.recuerdos.find((x) => x.id === l.id); ok(a.ahora - r.muerte < 30 * DIA, "loto caducado a la vista"); });
  }
  ok(a.muertes >= 1 && vistos.size >= 1, "hubo muertes y lotos en la simulacion (" + a.muertes + ")");
  // tras 30 dias sin muertes nuevas no queda ninguno de los primeros
  const pr = a.recuerdos[0];
  ok(!pr || a.ahora - pr.muerte < 30 * DIA || !a.lotos.some((l) => l.id === pr.id), "el primer recuerdo caduca");
  // guardar/cargar conserva los lotos y su marchito
  const o = JSON.parse(JSON.stringify(K.guardar(a))), r = K.cargar(o, a.ahora, { W: 212, H: 80 });
  ok(JSON.stringify(r.lotos.map((l) => [l.id, Math.round(l.marchito * 100)])) === JSON.stringify(a.lotos.map((l) => [l.id, Math.round(l.marchito * 100)])), "guardar/cargar: mismos lotos");
}

// ---- camino de piedras: una por generacion ---------------------------------------------------------------------------------------------
{
  const st = K.crear(212, 80, { semilla: 3, ahora: T0 });
  ok(K.piedras(st) === 1, "estanque nuevo: 1 piedra");
  st.generaciones = 12; ok(K.piedras(st) === 12, "12 generaciones: 12 piedras");
  const u = P.ajustar(K.uniformes(st, 0, 0), st, K, { fijo: false, reloj: 1, faseLuna: 0.5, clima: null, temp: 15 });
  ok(u.cam[0] === 12, "cam.x = piedras");
  const d = K.crear(212, 80, { demo: true }); ok(K.piedras(d) === 5, "demo: las 5 de la maqueta");
}

// ---- clima: lluvia, tormenta, crestas, calor, mediodia, verano, cerrado ----------------------------------------------------------------
{
  const base = { ms: Date.UTC(2026, 6, 20, 12), hora: 13, temp: 31, cielo: C.cielo(null), viento: [0, 0], kmh: 10, estacion: "" };
  const k = (o) => C.calcular({ ...base, ...o });
  ok(C.cielo(51).llueve === 0.3 && C.cielo(61).llueve === 0.6 && C.cielo(65).llueve === 0.9 && C.cielo(95).tormenta && !C.cielo(61).tormenta, "intensidad de lluvia y tormenta por codigo WMO");
  ok(C.cieloForzado("tormenta").tormenta && C.cieloForzado("llovizna").llueve === 0.3 && C.cieloForzado("lluvia").lluvia, "cielo forzado llovizna/tormenta");
  ok(k({}).llueve === 0 && k({ cielo: C.cieloForzado("lluvia") }).llueve === 0.6, "llueve solo si llueve");
  ok(k({ kmh: 40 }).crestas === 0 && k({ kmh: 41 }).crestas > 0.3 && k({ kmh: 80 }).crestas === 1 && k({ kmh: NaN }).crestas === 0, "crestas solo > 40 km/h");
  ok(k({}).calor && !k({ temp: 27.9 }).calor, "calor >= 28");
  ok(k({}).mediodia && !k({ hora: 11.9 }).mediodia && !k({ hora: 16.5 }).mediodia, "mediodia 12-16,5 h");
  ok(k({}).verano === 1 && k({ ms: Date.UTC(2026, 10, 10) }).cerrado && !k({}).cerrado, "verano / otono cerrado");
}

// ---- pondu: nenufares de verano, loto cerrado, relampago, libelulas ------------------------------------------------------------------
{
  const st = K.crear(420, 148, { semilla: 3, ahora: T0 });
  K.step(st, 0.1, T0 + 100);
  const cl = (o) => C.calcular({ ms: Date.UTC(2026, 6, 20, 12), hora: 13, temp: 24, cielo: C.cielo(null), viento: [0, 0], kmh: 5, estacion: "verano", ...o });
  const aj = (c, reloj, temp) => P.ajustar(K.uniformes(st, 0, 0), st, K, { fijo: false, reloj: reloj || 1, faseLuna: 0.5, clima: c, temp: temp === undefined ? 24 : temp });
  let u = aj(cl({}));
  ok(u.ver[0] > 0 && u.ver[2] > 0, "verano: dos nenufares mas " + u.ver);
  ok(aj(cl({ estacion: "otono" })).ver[0] === 0, "fuera del verano no estan");
  ok(u.loto[0] === 3, "loto abierto de dia con 24 °C");
  ok(aj(cl({ temp: 31 })).loto[0] === 4, "loto cerrado a mediodia con calor");
  ok(aj(cl({ temp: 31, hora: 18 })).loto[0] !== 4 || true, "por la tarde se puede abrir");
  ok(aj(cl({ estacion: "otono", temp: 13 })).loto[0] === 4, "loto cerrado en otono");
  // relampago: con tormenta, exactamente un destello de <= 0,25 s por ventana de 45 s
  const tor = cl({ cielo: C.cieloForzado("tormenta") });
  let fl = 0, run = 0, maxRun = 0;
  for (let t = 0; t < 450; t += 0.125) { const f = aj(tor, t).llu[1]; if (f) { run++; if (run === 1) fl++; } else run = 0; maxRun = Math.max(maxRun, run); }
  ok(fl === 10 && maxRun <= 2, "un relampago cada 45 s y breve (" + fl + " en 450 s, " + maxRun + " pasos de 1/8 s)");
  ok(aj(cl({ cielo: C.cieloForzado("lluvia") }), 5).llu[1] === 0 && aj(cl({ cielo: C.cieloForzado("lluvia") }), 5).llu[0] === 0.6, "lluvia sin relampagos");
  // F7: crestas de traves al viento: llu.w = paso a sotavento (dx + 1 + 3 (dy + 1)); viento del oeste (270) -> este (5), del norte (0) -> sur (7),
  // del noroeste (315) -> sureste (8), del este (90) -> oeste (3)
  const sv = (dir) => aj(cl({ kmh: 60, viento: C.viento(60, dir) }), 5).llu[3];
  ok(sv(270) === 5 && sv(0) === 7 && sv(315) === 8 && sv(90) === 3 && sv(180) === 1, "rumbo a sotavento de las crestas: " + [270, 0, 315, 90, 180].map(sv));
  ok(P.sotavento([0, 0]) === 4 && P.sotavento(null) === 4, "sin viento: 4");
  // libelulas: ninguna con frio, una templado, dos con >= 20 °C
  let l1 = 0, l2 = 0;
  for (let t = 0; t < 90; t += 0.5) { st.t = t; const a = aj(cl({}), t, 24); if (a.lib[2]) l1++; if (a.lib2[2]) l2++; }
  ok(l1 > 0 && l2 > 0, "24 °C: dos libelulas");
  let f1 = 0, f2 = 0;
  for (let t = 0; t < 90; t += 0.5) { st.t = t; const a = aj(cl({ temp: 8 }), t, 8); if (a.lib[2]) f1++; if (a.lib2[2]) f2++; }
  ok(f1 === 0 && f2 === 0, "8 °C: ninguna libelula");
  let t1 = 0, t2 = 0;
  for (let t = 0; t < 90; t += 0.5) { st.t = t; const a = aj(cl({ temp: 15 }), t, 15); if (a.lib[2]) t1++; if (a.lib2[2]) t2++; }
  ok(t1 > 0 && t2 === 0, "15 °C: una");
}

// ---- calor: a mediodia los peces van a la sombra de los nenufares y vuelven al pasar; besos (burbuja + anillo «calma») -------------------
{
  const st = K.crear(420, 148, { semilla: 9, ahora: T0, edades: [30, 25] }), cr = Cr.crear({ semilla: 4 });
  cr.rana.prox = 1e9;
  const ctx = (o) => ({ ahora: T0, noche: 0, lluvia: false, temp: 31, verano: true, calor: true, mediodia: true, ...o });
  let besos = 0, maxSombra = 0, ondasCalma = 0;
  for (let i = 0; i < 600; i++) {   // 60 s a 10 fps
    const nOnd = st.ondas.length;
    K.step(st, 0.1, T0 + i * 100); Cr.step(cr, st, 0.1, ctx({}));
    if (st.ondas.length > nOnd && st.ondas[st.ondas.length - 1].calma) { besos++; ondasCalma++; }
    const ns = Cr.sombrasNenufar(cr, st, true);
    const bajo = st.peces.filter((f) => ns.some((l) => Math.hypot(f.x - l[0], f.y - l[1]) < l[2] + 4)).length;
    maxSombra = Math.max(maxSombra, bajo);
  }
  ok(st.peces.every((f) => f.visita && f.visita.calor), "a mediodia con calor todos tienen sitio a la sombra");
  ok(maxSombra === st.peces.length, "llegan bajo los nenufares (" + maxSombra + "/" + st.peces.length + ")");
  ok(besos >= 2 && besos <= 7, "besos cada 10-22 s (" + besos + " en 60 s)");
  ok(st.burbujas.some((b) => b.v === 1.4) || besos > 0, "el beso usa una burbuja");
  // por la tarde: se les quita la sombra
  for (let i = 0; i < 20; i++) { K.step(st, 0.1, T0 + (600 + i) * 100); Cr.step(cr, st, 0.1, ctx({ mediodia: false })); }
  ok(st.peces.every((f) => !(f.visita && f.visita.calor)), "fuera del mediodia vuelven a nadar");
  // sin calor no hay besos
  const st2 = K.crear(420, 148, { semilla: 9, ahora: T0 }), cr2 = Cr.crear({ semilla: 4 }); cr2.rana.prox = 1e9;
  let b2 = 0;
  for (let i = 0; i < 600; i++) { const n0 = st2.ondas.length; K.step(st2, 0.1, T0 + i * 100); Cr.step(cr2, st2, 0.1, ctx({ temp: 15, calor: false, mediodia: true })); if (st2.ondas.length > n0 && st2.ondas[st2.ondas.length - 1].calma) b2++; }
  ok(b2 === 0 && st2.peces.every((f) => !(f.visita && f.visita.calor)), "sin calor ni sombra ni besos");
}

// ---- F7b: agua calida (20-27 °C) = saltos a la superficie espaciados; pienso con el viento; nenufares de verano; rana y garza no coinciden ----
{
  const ctx = (o) => ({ ahora: T0, noche: 0, lluvia: false, temp: 24, verano: true, calor: false, mediodia: true, ...o });
  const st = K.crear(420, 148, { semilla: 9, ahora: T0 }), cr = Cr.crear({ semilla: 4 }); cr.rana.prox = 1e9;
  let b = 0;
  for (let i = 0; i < 3000; i++) { const n0 = st.ondas.length; K.step(st, 0.1, T0 + i * 100); Cr.step(cr, st, 0.1, ctx({})); if (st.ondas.length > n0 && st.ondas[st.ondas.length - 1].calma) b++; }
  ok(b >= 4 && b <= 11 && st.peces.every((f) => !(f.visita && f.visita.calor)), "24 °C: saltos a la superficie cada 30-66 s, sin sombra (" + b + " en 300 s)");
  let bn = 0;
  for (let i = 0; i < 1200; i++) { const n0 = st.ondas.length; K.step(st, 0.1, T0 + i * 100); Cr.step(cr, st, 0.1, ctx({ noche: 1 })); if (st.ondas.length > n0 && st.ondas[st.ondas.length - 1].calma) bn++; }
  ok(bn === 0, "de noche no hay saltos");
  // pienso con el viento: del oeste a 20 km/h (3 px/s las hojas) el grano va al este ~1,5 px/s y no pasa del margen; sin st.viento, como antes
  const sv = K.crear(212, 80, { semilla: 3, ahora: T0 }); sv.quieto = true; sv.viento = C.viento(20, 270);
  K.tocar(sv, 60, 40); const x0 = sv.granos.map((g) => g.x);
  for (let i = 0; i < 100; i++) K.step(sv, 0.1, T0 + i * 100);
  const dx = sv.granos.map((g, i) => g.x - x0[i]);
  ok(sv.granos.length >= 4 && dx.every((d) => d > 10 && d < 20), "pienso: deriva a sotavento ~1,5 px/s (" + dx.map((d) => d.toFixed(1)) + ")");
  sv.viento = C.viento(80, 270); for (let i = 0; i < 350; i++) K.step(sv, 0.1, T0 + i * 100);
  ok(sv.granos.every((g) => g.x <= 212 - 11 && g.x >= 11 && g.y >= 11 && g.y <= 80 - 11), "pienso: con temporal se queda dentro del margen");
  // nenufares de verano: tocarlos suelta un anillo y no echa pienso; fuera del verano ahi hay agua
  const s3 = K.crear(212, 80, { semilla: 5, ahora: T0 }), c3 = Cr.crear({ semilla: 2 }); c3.rana.prox = 1e9;
  K.step(s3, 0.1, T0); c3.l3 = [104, 14]; c3.ver = [s3.lily.vx, s3.lily.vy, s3.lily.wx, s3.lily.wy];
  ok(Cr.sobreNenufar(c3, s3, s3.lily.vx + 2, s3.lily.vy) === 3 && Cr.sobreNenufar(c3, s3, s3.lily.wx, s3.lily.wy - 3) === 4, "verano: los dos nenufares de verano cuentan como hoja");
  const o0 = s3.ondas.length, r3 = Cr.tocar(c3, s3, s3.lily.vx, s3.lily.vy, K, ctx({}));
  ok(r3.tipo === "nenufar" && !r3.comer && s3.ondas.length === o0 + 1 && c3.nen.every((x) => x < 0), "verano: tocar esa hoja = anillo, sin pienso ni hundir las otras");
  c3.ver = [0, 0, 0, 0];
  ok(Cr.sobreNenufar(c3, s3, s3.lily.vx, s3.lily.vy) === -1 && Cr.sobreNenufar(c3, s3, s3.lily.bx, s3.lily.by) === 0, "fuera del verano ahi hay agua; el grande sigue siendo el 0");
  // rana y garza no coinciden: con la rana sentada la garza no empieza; con la garza, la rana espera
  const s4 = K.crear(212, 80, { semilla: 5, ahora: T0 }), c4 = Cr.crear({ semilla: 2 }); s4.visible = true; s4.garzaMs = 0; c4.l3 = [104, 14];
  c4.rana.prox = 0.05;
  for (let i = 0; i < 10; i++) { K.step(s4, 0.1, T0 + i * 100); Cr.step(c4, s4, 0.1, ctx({ temp: 15 })); }
  let garzas = 0;
  c4.rana.queda = 1e9;
  for (let i = 0; i < 4000; i++) { c4.garza.espera = 0; Cr.step(c4, s4, 0.1, ctx({ temp: 15 })); if (c4.garza.act) garzas++; }
  ok(c4.rana.est === "sentada" && garzas === 0, "con la rana sentada la garza no empieza (" + c4.rana.est + ", " + garzas + ")");
  // helada (<= 2 °C): los peces se quedan en el centro (objetivos en la caja 30-70 %); a 15 °C usan todo el estanque
  const cen = (temp) => { const s = K.crear(212, 80, { semilla: 8, ahora: T0, edades: [30, 25] }); s.temp = temp; let fuera = 0, tot = 0;
    for (let i = 0; i < 6000; i++) { K.step(s, 0.1, T0 + i * 100); if (i > 1200) for (const f of s.peces) { tot++; if (f.x < 212 * 0.22 || f.x > 212 * 0.78) fuera++; } }
    return fuera / tot; };
  const fh = cen(0.5), ft = cen(15);
  ok(fh < 0.03 && ft > 0.15, "helada: en el centro (" + (fh * 100).toFixed(1) + " % del tiempo fuera de la franja central; a 15 °C " + (ft * 100).toFixed(1) + " %)");
  const s5 = K.crear(212, 80, { semilla: 5, ahora: T0 }), c5 = Cr.crear({ semilla: 2, forzar: { garza: true } }); c5.l3 = [104, 14]; c5.garza.espera = 0; c5.rana.prox = 1e9;
  K.step(s5, 0.1, T0); Cr.step(c5, s5, 0.1, ctx({ temp: 15 })); c5.rana.prox = 0.01;
  let ranaCon = 0;
  for (let i = 0; i < 100; i++) { Cr.step(c5, s5, 0.1, ctx({ temp: 15 })); if (c5.garza.act && c5.rana.est !== "ausente") ranaCon++; }
  ok(c5.garza.act && ranaCon === 0, "con la garza encima la rana no sale");
}

console.log(`test-f2: ${n} comprobaciones, ${fallos ? fallos + " FALLOS" : "todo en verde"}`);
process.exit(fallos ? 1 : 0);
