// test-criaturas.js — criaturas.js (rana, renacuajos, garza, toques, piedrecita, fantasma, fugaz). node test-criaturas.js
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("giro.js"), Giro);
const K = { Giro }; vm.runInNewContext(lee("koi.js"), K);
const C = {}; vm.runInNewContext(lee("criaturas.js"), C);
let fallos = 0;
const ok = (c, m) => { if (!c) { fallos++; console.log("FALLO:", m); } };
const T0 = Date.UTC(2026, 5, 6, 10, 0);        // 6-jun-2026 12:00 local
const ctxD = (o) => Object.assign({ ahora: T0, noche: 0, lluvia: false, temp: 20, verano: false, estacionForzada: "" }, o || {});
function mundo(forzar, semilla) {
  const st = K.crear(420, 148, { semilla: 11, ahora: T0, edades: [38, 30] });
  const cr = C.crear({ semilla: semilla || 7, forzar: forzar || {} });
  st.visible = true;
  const u = K.uniformes(st, 0, 0); u.lil3 = [206, 26, 0, 0]; u.luna = [st.luna.x, st.luna.y, 0, 0.5];
  C.uniformes(cr, st, u, ctxD());
  return { st, cr };
}
function correr(m, seg, ctx, cada) {
  const dt = 0.1; let n = Math.round(seg / dt);
  for (let i = 0; i < n; i++) { K.step(m.st, dt, T0 + (m.st.t + dt) * 1000); C.step(m.cr, m.st, dt, ctx || ctxD()); if (cada) cada(m); }
}

// ---- calendario
ok(C.renacuajos(Date.UTC(2026, 2, 21, 11), "") === 5 && C.renacuajos(Date.UTC(2026, 3, 1, 11), "") === 4 && C.renacuajos(Date.UTC(2026, 3, 10, 11), "") === 3, "renacuajos: 21-mar..10-abr");
ok(C.renacuajos(Date.UTC(2026, 3, 11, 11), "") === 0 && C.renacuajos(Date.UTC(2026, 2, 20, 11), "") === 0 && C.renacuajos(T0, "") === 0, "renacuajos: no fuera de las 3 semanas");
ok(C.renacuajos(T0, "primavera") === 4 && C.renacuajos(T0, "ninguna") === 0, "renacuajos: estacion forzada");
ok(C.nocheFugaz(new Date(2026, 7, 10, 23).getTime()) && C.nocheFugaz(new Date(2026, 7, 14, 23).getTime()) && !C.nocheFugaz(new Date(2026, 7, 9, 23).getTime()) && !C.nocheFugaz(new Date(2026, 7, 15, 1).getTime()), "fugaz: 10-14 de agosto");

// ---- rana: aparece, croa cada 6-10 s, salta a los 1-3 min, desaparece
{
  const m = mundo({ rana: true }); const r = m.cr.rana;
  let aparece = null, croas = [], salta = null, ausente = null, estPrev = r.est, croaPrev = -1;
  correr(m, 400, ctxD(), () => {
    if (r.est !== estPrev) {
      if (r.est === "sentada") aparece = aparece === null ? m.st.t : aparece;
      if (r.est === "prepara" && salta === null) salta = m.st.t;
      if (r.est === "ausente" && salta !== null && ausente === null) ausente = m.st.t;
      estPrev = r.est;
    }
    if (r.est === "sentada" && r.croaT >= 0 && croaPrev < 0) croas.push(m.st.t);
    croaPrev = r.est === "sentada" ? r.croaT : -1;
  });
  ok(aparece !== null && aparece < 2, "rana: aparece pronto con settings.rana (" + aparece + ")");
  ok(salta !== null && salta - aparece >= 60 && salta - aparece <= 181, "rana: salta a los 1-3 min (" + (salta - aparece) + " s)");
  ok(ausente !== null && ausente - salta < 3 && ausente - salta > 1.8, "rana: preparacion + aire + chapuzon y desaparece (" + (ausente - salta) + " s)");
  const gaps = croas.slice(1).map((t, i) => t - croas[i]).filter((g, i) => croas[i + 1] < salta);
  ok(gaps.length >= 5 && gaps.every((g) => g >= 6 && g <= 10.8), "rana: croa cada 6-10 s: " + gaps.map((g) => g.toFixed(1)).join(" "));
}
// tocar su nenufar la hace saltar; la pose del shader sale de poseRana
{
  const m = mundo({ rana: true }); correr(m, 3);
  ok(m.cr.rana.est === "sentada", "rana sentada tras 3 s");
  const u0 = K.uniformes(m.st, 0, 0); u0.lil3 = [206, 26, 0, 0]; u0.luna = [m.st.luna.x, m.st.luna.y, 0, 0.5];
  const u = C.uniformes(m.cr, m.st, u0, ctxD());
  ok(u.lil3[2] <= 3, "pose sobre la hoja: " + u.lil3[2]);
  const r = C.tocar(m.cr, m.st, 206, 26, K, ctxD());
  ok(r.tipo === "rana" && !r.comer && m.cr.rana.est === "prepara", "tocar su nenufar: salta");
  correr(m, 0.5); ok(m.cr.rana.est === "vuela", "prepara -> en el aire");
  const u1 = C.uniformes(m.cr, m.st, (() => { const a = K.uniformes(m.st, 0, 0); a.lil3 = [206, 26, 0, 0]; a.luna = [210, 90, 0, .5]; return a; })(), ctxD());
  ok(u1.lil3[2] === 5 && u1.ra[3] === 1, "en el aire: sin rana en la hoja y rana propia");
  correr(m, 0.6); ok(m.cr.rana.est === "chapuza", "aire -> chapuzon");
}
// frecuencia con lluvia: 3x (cociente de apariciones en 6 h simuladas, mismo clima)
{
  const cuenta = (lluvia) => { let n = 0; for (const sem of [1, 2, 3]) { const m = mundo({}, sem); let prev = "ausente"; correr(m, 6 * 3600, ctxD({ lluvia }), (mm) => { if (mm.cr.rana.est === "sentada" && prev === "ausente") n++; prev = mm.cr.rana.est; }); } return n; };
  const seco = cuenta(false), lluv = cuenta(true);
  console.log(`rana: apariciones en 18 h simuladas: seco ${seco}, lluvia ${lluv}`);
  ok(lluv >= 1.8 * seco && seco > 5, "rana: con lluvia sale mucho mas (x" + (lluv / seco).toFixed(1) + ")");
  const frio = (() => { const m = mundo({}, 1); let n = 0, prev = "ausente"; correr(m, 3600, ctxD({ temp: 3 }), (mm) => { if (mm.cr.rana.est === "sentada" && prev === "ausente") n++; prev = mm.cr.rana.est; }); return n; })();
  ok(frio === 0, "rana: no sale con 3 °C");
  const noche = (() => { const m = mundo({}, 1); let n = 0, prev = "ausente"; correr(m, 3600, ctxD({ noche: 1 }), (mm) => { if (mm.cr.rana.est === "sentada" && prev === "ausente") n++; prev = mm.cr.rana.est; }); return n; })();
  ok(noche === 0, "rana: no sale de noche");
}

// ---- garza: como mucho una al mes, los peces se van bajo los nenufares y vuelven
{
  const m = mundo({ garza: true }); const g = m.cr.garza;
  correr(m, 4);
  ok(g.act, "garza forzada empieza a los 3 s");
  const nf = [[m.st.lily.bx, m.st.lily.by], [m.st.lily.sx, m.st.lily.sy], [206, 26]];
  ok(m.st.peces.every((f) => f.visita && f.visita.rapido), "garza: todos los peces con destino bajo un nenufar");
  correr(m, 22);
  ok(m.st.peces.every((f) => nf.some((n) => Math.hypot(f.x - n[0], f.y - n[1]) < 14)), "garza: a los 26 s los peces estan bajo un nenufar (" + m.st.peces.map((f) => nf.map((n) => Math.hypot(f.x - n[0], f.y - n[1])).sort((a, b) => a - b)[0].toFixed(1)) + ")");
  const x0 = C.uniformes(m.cr, m.st, (() => { const a = K.uniformes(m.st, 0, 0); a.lil3 = [206, 26, 0, 0]; a.luna = [100, 90, 0, .5]; return a; })(), ctxD());
  ok(x0.gar[3] === 1 && Math.abs(x0.gar[2]) === 1, "garza: uniforme activa");
  correr(m, 10);
  ok(!g.act && m.st.peces.every((f) => !f.visita), "garza: se va y los peces quedan libres");
  const x = m.st.peces[0].x; correr(m, 10); ok(m.st.peces.some((f) => f.vel > 1), "los peces vuelven a nadar");
}
{
  // sin forzar: como mucho una al mes (persistida en st.garzaMs)
  let n = 0;
  for (const sem of [1, 2, 3, 4, 5, 6]) {
    const m = mundo({}, sem); let prev = false, ult = -1e12, minGap = 1e12;
    const dt = 1; const total = 90 * 86400 / 60;     // 90 dias de estanque a la vista, a pasos de 60 s: se simula con dt grande
    for (let i = 0; i < 90 * 24 * 60; i++) {
      m.st.ahora = T0 + i * 60000; m.st.t += 60;
      C.step(m.cr, m.st, 0.25, ctxD()); m.cr.garza.t += 0;     // un paso por minuto (la tirada es de 1 por minuto)
      m.cr.garza.espera -= 59.75;
      if (m.cr.garza.act) { if (!prev) { n++; if (ult > -1e11) minGap = Math.min(minGap, m.st.ahora - ult); ult = m.st.ahora; } m.cr.garza.act = false; m.cr.garza.t = 0; for (const f of m.st.peces) f.visita = null; }
      prev = false;
    }
    ok(minGap >= 30 * 86400000, "garza: hueco minimo entre dos garzas " + (minGap / 86400000).toFixed(1) + " dias");
  }
  console.log(`garza: ${n} garzas en 6 x 90 dias simulados`);
  ok(n >= 6 && n <= 6 * 3, "garza: aparece pero rara (" + n + " en 18 meses)");
  // persistencia
  const m = mundo({ garza: true }); correr(m, 4);
  const o = K.guardar(m.st); ok(o.gz > 0, "garza: gz en el guardado");
  const st2 = K.cargar(JSON.parse(JSON.stringify(o)), T0 + 1000, { W: 420, H: 148 });
  ok(Math.abs(st2.garzaMs - m.st.garzaMs) < 60000, "garza: la fecha de la ultima garza vuelve al cargar");
  ok(JSON.stringify(o).length < 2048, "guardado < 2 KB con gz");
}

// ---- toques
{
  const m = mundo({}); correr(m, 1);
  const ctx = ctxD(), f = m.st.peces[0], pts = K.extension(m.st, f);
  // pez: burbuja con nombre y edad; el pez se detiene; sin pienso
  let r = C.tocar(m.cr, m.st, pts[2][0], pts[2][1], K, ctx);
  ok(r.tipo === "pez" && !r.comer, "tocar un pez -> burbuja, sin pienso (" + r.tipo + ")");
  ok(m.cr.burbuja && m.cr.burbuja.l1 === f.nombre.toUpperCase() && /^\d+ DIAS$/.test(m.cr.burbuja.l2), "burbuja: nombre y edad en dias: " + JSON.stringify(m.cr.burbuja));
  ok(f.pausa > 0.5, "el pez se detiene");
  correr(m, 0.5); const v1 = f.vel; correr(m, 2.5);
  ok(!m.cr.burbuja && f.pausa <= 0, "la burbuja dura 2-3 s y el pez sigue");
  correr(m, 3); ok(f.vel > v1 || f.vel > 2, "el pez vuelve a nadar");
  // comida: lejos de cualquier pez (a mas de 10 px)
  let lx = 30, ly = 30; for (let k = 0; k < 50; k++) { lx = 20 + (k * 37) % 380; ly = 20 + (k * 53) % 110; if (m.st.peces.every((p) => K.extension(m.st, p).every((q) => Math.hypot(q[0] - lx, q[1] - ly) > 12)) && Math.hypot(lx - 206, ly - 26) > 12 && Math.hypot(lx - m.st.lily.bx, ly - m.st.lily.by) > 12 && Math.hypot(lx - m.st.lily.sx, ly - m.st.lily.sy) > 12) break; }
  r = C.tocar(m.cr, m.st, lx, ly, K, ctx); ok(r.tipo === "comida" && r.comer, "lejos de los peces: pienso");
  // nenufar: se hunde 1 px un instante y suelta un anillo
  const n0 = m.st.ondas.length;
  r = C.tocar(m.cr, m.st, m.st.lily.bx + 2, m.st.lily.by, K, ctx);
  ok(r.tipo === "nenufar" && !r.comer && m.st.ondas.length >= Math.min(4, n0 + 1), "tocar un nenufar: anillo, sin pienso");
  let u = K.uniformes(m.st, 0, 0); u.lil3 = [206, 26, 0, 0]; u.luna = [100, 90, 0, .5];
  const by = u.lily[1]; u = C.uniformes(m.cr, m.st, u, ctx);
  ok(u.nen[0] === 1 && u.lily[1] === by + 1, "nenufar hundido 1 px y sin sombra");
  correr(m, 0.6);
  u = K.uniformes(m.st, 0, 0); u.lil3 = [206, 26, 0, 0]; u.luna = [100, 90, 0, .5]; u = C.uniformes(m.cr, m.st, u, ctx);
  ok(u.nen[0] === 0, "el nenufar vuelve a su sitio");
  // un pez tapado por un nenufar: gana el nenufar
}
// piedrecita
{
  const m = mundo({}); m.st.peces.forEach((f) => { f.x = 300; f.y = 70; f.cu = null; }); correr(m, 0.5);
  const ctx = ctxD(); let r;
  for (let i = 0; i < 4; i++) { r = C.tocar(m.cr, m.st, 6, 100, K, ctx); ok(r.tipo === "comida", "toques 1-4 en la orilla: pienso"); correr(m, 0.35); }
  r = C.tocar(m.cr, m.st, 7, 101, K, ctx);
  ok(r.tipo === "piedra" && !r.comer && m.cr.piedra, "5 toques seguidos en una orilla: piedrecita");
  const u = C.uniformes(m.cr, m.st, (() => { const a = K.uniformes(m.st, 0, 0); a.lil3 = [206, 26, 0, 0]; a.luna = [100, 90, 0, .5]; return a; })(), ctx);
  ok(u.pie[2] === 0 && Math.abs(Math.cos(u.pie[3]) - 1) < 0.7, "la piedra va hacia dentro");
  ok(C.corto(m.cr), "piedra: animacion corta (12 fps)");
  correr(m, 3.3); ok(!m.cr.piedra, "la piedra acaba (3,2 s)");
  // cinco toques en el centro: no es una orilla
  const m2 = mundo({}); m2.st.peces.forEach((f) => { f.x = 300; f.y = 70; f.cu = null; });
  let tipos = []; for (let i = 0; i < 5; i++) { tipos.push(C.tocar(m2.cr, m2.st, 120, 75, K, ctx).tipo); correr(m2, 0.35); }
  ok(!tipos.includes("piedra"), "cinco toques fuera de la orilla: no hay piedra");
  // cinco toques en sitios distintos de la orilla o con pausas largas: no
  const m3 = mundo({}); m3.st.peces.forEach((f) => { f.x = 300; f.y = 70; f.cu = null; });
  tipos = []; for (let i = 0; i < 5; i++) { tipos.push(C.tocar(m3.cr, m3.st, 6 + i * 12, 100, K, ctx).tipo); correr(m3, 0.35); }
  ok(!tipos.includes("piedra"), "cinco toques en sitios distintos: no hay piedra");
  const m4 = mundo({}); m4.st.peces.forEach((f) => { f.x = 300; f.y = 70; f.cu = null; });
  tipos = []; for (let i = 0; i < 5; i++) { tipos.push(C.tocar(m4.cr, m4.st, 6, 100, K, ctx).tipo); correr(m4, 3.6); }
  ok(!tipos.includes("piedra"), "cinco toques con pausas de 3,6 s: no hay piedra");
}
// fantasma: tres toques seguidos en la luna, de noche
{
  const ctxN = ctxD({ noche: 1 });
  const m = mundo({}); m.st.noche = 1; m.st.peces.forEach((f) => { f.x = 330; f.y = 20; f.cu = null; });
  const lx = m.cr.luna[0], ly = m.cr.luna[1];
  correr(m, 0.5, ctxN);
  let r1 = C.tocar(m.cr, m.st, lx, ly, K, ctxN); correr(m, 0.5, ctxN);
  let r2 = C.tocar(m.cr, m.st, lx + 1, ly, K, ctxN); correr(m, 0.5, ctxN);
  ok(r1.tipo === "luna" && r2.tipo === "luna" && !m.cr.fantasma, "dos toques en la luna: aun nada");
  const r3 = C.tocar(m.cr, m.st, lx, ly + 1, K, ctxN);
  ok(r3.tipo === "fantasma" && m.cr.fantasma && !r3.comer, "tres toques en la luna: fantasma");
  const u = C.uniformes(m.cr, m.st, (() => { const a = K.uniformes(m.st, 0, 1); a.lil3 = [206, 26, 0, 0]; a.luna = [lx, ly, 1, .5]; return a; })(), ctxN);
  ok(u.gpb[3] === 0 && u.gpc[0] === 1, "fantasma: sale de la luna (nace=1)");
  let tmax = 0, shMax = 0; const f = m.cr.fantasma;
  while (m.cr.fantasma) { correr(m, 0.1, ctxN); tmax += 0.1; if (m.cr.fantasma) shMax = Math.max(shMax, m.cr.fantasma.sh); }
  ok(tmax > 9 && tmax < 11, "fantasma: dura ~10 s (" + tmax.toFixed(1) + ")");
  ok(shMax > 150, "fantasma: cruza el estanque (" + shMax.toFixed(0) + " px)");
  // de dia, tres toques en la luna: nada (se alimenta)
  const md = mundo({}); const ctxd = ctxD({ noche: 0 }); let t = [];
  for (let i = 0; i < 3; i++) { t.push(C.tocar(md.cr, md.st, md.cr.luna[0], md.cr.luna[1], K, ctxd).tipo); correr(md, 0.5, ctxd); }
  ok(!md.cr.fantasma && !t.includes("fantasma"), "de dia la luna no hace nada");
  // tres toques con pausa de 3,5 s: no
  const mp = mundo({}); mp.st.peces.forEach((f) => { f.x = 330; f.y = 20; f.cu = null; }); t = [];
  for (let i = 0; i < 3; i++) { t.push(C.tocar(mp.cr, mp.st, lx, ly, K, ctxN).tipo); correr(mp, 3.5, ctxN); }
  ok(!mp.cr.fantasma, "tres toques espaciados 3,5 s: no es una racha");
}
// fugaz: solo 10-14 agosto de noche; forzada
{
  const ag = (d, noche) => ctxD({ ahora: new Date(2026, 7, d, 23).getTime(), noche });
  const cuenta = (ctx, seg) => { const m = mundo({}, 3); let n = 0, prev = false; correr(m, seg, ctx, (mm) => { if (mm.cr.fugaz && !prev) n++; prev = !!mm.cr.fugaz; }); return n; };
  const dentro = cuenta(ag(12, 1), 3600), fuera = cuenta(ag(20, 1), 3600), dia = cuenta(ag(12, 0), 3600);
  console.log(`fugaz: en 1 h de noche del 12-ago ${dentro}; del 20-ago ${fuera}; de dia ${dia}`);
  ok(dentro >= 12 && dentro <= 30 && fuera === 0 && dia === 0, "fugaz: una cada pocos minutos solo del 10 al 14 de agosto, de noche");
  const f = mundo({ fugaz: true }); let n = 0, prev = false; correr(f, 120, ctxD({ noche: 1 }), (mm) => { if (mm.cr.fugaz && !prev) n++; prev = !!mm.cr.fugaz; });
  ok(n >= 4, "fugaz forzada: varias en 2 min (" + n + ")");
}
// uniformes completas
{
  const m = mundo({}); const u = C.uniformes(m.cr, m.st, (() => { const a = K.uniformes(m.st, 0, 0); a.lil3 = [206, 26, 0, 0]; a.luna = [100, 90, 0, .5]; return a; })(), ctxD());
  ok(C.CLAVES.every((k) => u[k] && u[k].length === 4 && u[k].every((x) => typeof x === "number" && isFinite(x))), "todas las uniformes nuevas, de 4 numeros: faltan " + C.CLAVES.filter((k) => !u[k]));
  ok(u.bur[2] === -1 && u.pie[2] === -1 && u.fug[2] === -1 && u.gpb[3] === -1 && u.ra[3] === 0, "en calma todo inactivo");
  ok(!C.corto(m.cr) || m.cr.nen.some((x) => x >= 0) || m.cr.rana.croaT >= 0, "en calma no hay animacion corta");
}
console.log(fallos ? `test-criaturas: ${fallos} FALLOS` : "test-criaturas: en verde");
process.exit(fallos ? 1 : 0);
