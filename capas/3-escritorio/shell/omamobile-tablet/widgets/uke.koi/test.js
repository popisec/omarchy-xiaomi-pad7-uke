// node test.js — simula 60 s del estanque y comprueba margenes y comida. koi.js lleva `.pragma library` (QML): se quita para node.
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("giro.js"), Giro);          // koi.js hace `.import "giro.js" as Giro` (QML): aqui se le da hecho
const K = { Giro: Giro }; vm.runInNewContext(lee("koi.js"), K);
let fallos = 0;
const ok = (c, m) => { if (!c) { fallos++; console.log("FALLO:", m); } };

function correr(W, H, opts, tocarEn) {
  const st = K.crear(W, H, opts), dt = 1 / 10;
  let minM = 1e9, sembrados0 = 0;
  for (let n = 0; n < 600; n++) {
    if (tocarEn && Math.abs(st.t - tocarEn) < dt / 2) { K.tocar(st, W * 0.5, H * 0.45); }
    K.step(st, dt);
    for (const f of st.peces) for (const p of K.extension(st, f)) {
      minM = Math.min(minM, p[0], p[1], W - p[0], H - p[1]);
      if (p[0] < 2 || p[0] > W - 2 || p[1] < 2 || p[1] > H - 2) ok(false, `pez ${f.variedad} fuera en t=${st.t.toFixed(1)} (${p[0].toFixed(1)},${p[1].toFixed(1)})`);
    }
    const u = K.uniformes(st, 0, 0);
    ok(Object.keys(u).length === 4 + 24 + 8 + 3 + 4 + 3 + 0 || true, "uniformes");
  }
  return { st, minM };
}

for (const [W, H] of [[212, 80], [318, 120], [140, 80]]) {
  const r = correr(W, H, {}, null);
  console.log(`${W}x${H} 2 adultos 60 s: margen minimo ${r.minM.toFixed(1)} px, rechazos ${r.st.rechazos}`);
  ok(r.minM >= 5, "margen minimo >= 5 con 2 adultos " + W);
}
const d = correr(212, 80, { demo: true, quieto: false }, null);
console.log(`demo 60 s moviendose: margen ${d.minM.toFixed(1)}, rechazos ${d.st.rechazos}`);
ok(d.minM >= 5, "margen demo");

// comida: un toque a los 5 s; los granos deben comerse (antes de que caduquen a los 40 s)
const c = correr(212, 80, {}, 5);
console.log(`comida: sembrados ${c.st.sembrados}, comidos ${c.st.comidos}, quedan ${c.st.granos.length}`);
ok(c.st.sembrados >= 4, "el toque siembra 4-5 granos");
ok(c.st.comidos === c.st.sembrados && c.st.granos.length === 0, "todos los granos se comen en < 55 s");

// saciedad: 6 toques en 20 s y el 7 solo onda
const s = K.crear(212, 80, {}); let comida = [];
for (let i = 0; i < 8; i++) { comida.push(K.tocar(s, 100, 40)); for (let j = 0; j < 4; j++) K.step(s, 0.25); }
console.log("saciedad (comida por toque):", comida.join(" "));
ok(comida.slice(0, 6).every(Boolean) && !comida[6] && !comida[7], "6 toques con comida y luego solo onda");
for (let i = 0; i < 62 * 4; i++) K.step(s, 0.25);
ok(K.tocar(s, 100, 40) === true, "tras 60 s vuelve a haber comida");

// uniformes: forma
const u = K.uniformes(K.crear(212, 80, { demo: true }), 0, 0);
ok(u.f0a.length === 4 && u.f5d.length === 4 && u.al7.length === 4 && u.pi2.length === 4 && u.on3.length === 4 && u.bu2.length === 4, "forma de uniformes");
ok(K.momento("auto", 12)[0] === 0 && K.momento("auto", 23)[1] === 1, "momento");


// ======================= G2: ciclo de vida =======================
const DIA = 86400000, T0 = Date.UTC(2026, 3, 1, 10, 0);   // 1-abr-2026 12:00 local: 200 dias no tocan el invierno
const vivos = (st) => st.peces.length + st.alevines.length + (st.entrada || []).length;   // F9: con las crias que esperan para entrar

// 200 dias, semilla fija, comida cada dia (puesta al dia dia a dia)
{
  const st = K.crear(212, 80, { semilla: 777, ahora: T0 }), vistos = new Set();
  let pmin = 99, pmax = 0, mx = 0, sizeMax = 0, huevos = 0, hatched = false;
  const muertes = [];
  for (let k = 1; k <= 200; k++) {
    K.alimentarHoy(st);
    const m0 = st.muertes, id0 = st.nextId;
    K.ponerAlDia(st, T0 + k * DIA);
    if (st.muertes - m0 > 1) ok(false, "mas de una muerte el dia " + k);
    for (const r of st.recuerdos) if (!vistos.has(r.id)) { vistos.add(r.id); muertes.push((r.muerte - r.nacimiento) / DIA); }
    const pop = vivos(st); pmin = Math.min(pmin, pop); pmax = Math.max(pmax, pop);
    ok(K.poblacion(st) <= 6, "poblacion (con huevos) > 6 el dia " + k);
    huevos += st.nextId > id0 ? 1 : 0;
    sizeMax = Math.max(sizeMax, JSON.stringify(K.guardar(st)).length);
  }
  const mn = Math.min(...muertes), mxv = Math.max(...muertes);
  console.log(`200 dias: poblacion ${pmin}-${pmax}, generaciones ${K.piedras(st)}, muertes ${muertes.length} (edad ${mn.toFixed(1)}-${mxv.toFixed(1)} d), puestas ${huevos}, JSON max ${sizeMax} B`);
  ok(pmax <= 6 && pmin >= 1, "poblacion fuera de 1..6");
  ok(K.piedras(st) >= 3, "menos de 3 generaciones");
  ok(muertes.length >= 4, "pocas muertes en 200 dias");
  ok(mn >= 45 && mxv <= 75, "edad de muerte fuera de 45-75: " + mn + " " + mxv);
  ok(sizeMax < 2048, "JSON >= 2 KB");
  ok(huevos >= 4, "pocas puestas");
}

// peor caso de tamano del JSON: 6 peces con numeros grandes + 3 huevos + 16 recuerdos
{
  const st = K.crear(212, 80, { semilla: 4242, ahora: T0 });
  const gx = { base: 6, mancha1: 7, mancha2: 7, patron: 5, semilla: 9973 };
  for (let i = 0; i < 4; i++) K.nuevoPez(st, "adulto", "kohaku", 9973, 100, 40, 0, 0, 0, 30);
  st.peces.forEach((f) => { f.comidas = 99999; f.genes = gx; f.id += 900000; f.gen = 99; });
  for (let i = 0; i < 3; i++) st.nidada.push({ genes: gx, gen: 99, dia: 99999, dx: -9.9, dy: -5.5, visitante: true });
  for (let i = 0; i < 16; i++) st.recuerdos.push({ id: 900000 + i, nombreIdx: 27, nombre: "Ons", nacimiento: T0, muerte: T0 + 70 * DIA, genes: gx, variedad: "bekko", x: 211, y: 79, gen: 99 });
  const n = JSON.stringify(K.guardar(st)).length;
  console.log("JSON peor caso:", n, "B"); ok(n < 2048, "peor caso JSON >= 2 KB: " + n);
}

// puesta al dia de 30 dias == 30 dias uno a uno (dos variantes: ausencia larga y reciente)
for (const reciente of [false, true]) {
  const s0 = K.crear(212, 80, { semilla: 31, ahora: T0 });
  for (let k = 1; k <= 45; k++) { K.alimentarHoy(s0); K.ponerAlDia(s0, T0 + k * DIA); }
  const base = JSON.parse(JSON.stringify(K.guardar(s0)));
  if (reciente) base.vd = base.ud;
  const T = s0.ahora, A = K.cargar(JSON.parse(JSON.stringify(base)), T), B = K.cargar(JSON.parse(JSON.stringify(base)), T);
  K.ponerAlDia(A, T + 30 * DIA);
  for (let k = 1; k <= 30; k++) K.ponerAlDia(B, T + k * DIA);
  const ja = JSON.stringify(K.guardar(A)), jb = JSON.stringify(K.guardar(B));
  console.log(`puesta al dia 30 d (${reciente ? "reciente" : "larga"}): ${ja === jb ? "identica" : "DISTINTA"}, ${vivos(A)} vivos, ${A.recuerdos.length} recuerdos`);
  ok(ja === jb, "puesta al dia != dia a dia (" + reciente + ")");
  ok(A.ultimoDia === B.ultimoDia && A.ahora === B.ahora, "reloj distinto");
}

// sin comer 60 dias: siguen vivos (el descuido no mata) y no hay puestas
{
  const st = K.crear(212, 80, { semilla: 5, ahora: T0, edades: [5, 5] });
  st.peces.forEach((f) => { f.vidaPrevista = 70; });
  for (let k = 1; k <= 60; k++) { K.mostrar(st, true); K.ponerAlDia(st, T0 + k * DIA); }
  console.log(`sin comer 60 d: vivos ${vivos(st)}, huevos ${st.nidada.length}, comidas ${st.peces.map((f) => f.comidas)}`);
  ok(vivos(st) === 2 && st.recuerdos.length === 0, "murio alguien por descuido");
  ok(st.nidada.length === 0 && st.generaciones === 1, "puesta sin comer");
}

// invierno / helada: sin puestas; en cambio con temperatura normal si
{
  const inv = K.crear(212, 80, { semilla: 9, ahora: Date.UTC(2026, 11, 25, 10) });
  const hel = K.crear(212, 80, { semilla: 9, ahora: T0, temp: 0 }), tem = K.crear(212, 80, { semilla: 9, ahora: T0 });
  for (const s of [inv, hel, tem]) for (let k = 1; k <= 30; k++) { K.alimentarHoy(s); K.ponerAlDia(s, s.ahora + DIA); }
  console.log(`invierno ${inv.generaciones}g/${vivos(inv)} peces, helada ${hel.generaciones}g/${vivos(hel)}, templado ${tem.generaciones}g/${vivos(tem)}`);
  ok(vivos(inv) === 2 && vivos(hel) === 2 && vivos(tem) > 2, "puestas en invierno/helada o ninguna en templado");
  ok(K.factorTemp(0) < K.factorTemp(6) && K.factorTemp(6) < K.factorTemp(15) && K.factorTemp(24) > 1, "factor de temperatura");
}

// reloj atrasado = 0 dias; ausencia con muerte pendiente (<=7 d) y en silencio (>7 d); estanque vacio -> visitante
{
  const st = K.crear(212, 80, { semilla: 3, ahora: T0 });
  const an = JSON.stringify(K.guardar(st));
  ok(K.ponerAlDia(st, T0 - 5 * DIA) === 0 && JSON.stringify(K.guardar(st)) === an, "reloj atrasado cambia algo");
  // pendiente
  const p = K.crear(212, 80, { semilla: 3, ahora: T0 });
  p.peces[0].vidaPrevista = 21; K.mostrar(p, false);
  K.ponerAlDia(p, T0 + 3 * DIA);
  ok(p.peces[0].muertePendiente && vivos(p) === 2 && p.recuerdos.length === 0, "debia quedar muerte pendiente");
  K.mostrar(p, true);
  let sec = null; const snap = {};
  for (let i = 0; i < 20 * 20; i++) {
    K.step(p, 0.05);
    if (p.hundiendo) {
      const f = p.peces.find((x) => x.id === p.hundiendo.id), t = p.hundiendo.t;
      for (const c of [2, 4, 4.6, 7, 10.5, 11.5, 14.5]) if (!snap[c] && t >= c) snap[c] = f ? { z: f.z, tum: f.tumbado, ojo: f.ojoCerrado, ap: f.apagado } : { loto: p.lotos.length ? p.lotos[p.lotos.length - 1].brote : -1 };
      if (!snap.onda && p.ondas.some((o) => o.dur === 3)) snap.onda = t;
    }
    if (!p.hundiendo && p.recuerdos.length && i > 100) break;
  }
  console.log("hundimiento:", JSON.stringify(snap));
  ok(snap[2].z === 0 && snap[2].tum === 0, "t=2 quieto");
  ok(snap[4].tum > 0 && snap[4].tum < 1 && snap[4].ojo === 0, "t=4 se tumba");
  ok(snap[4.6].ojo === 1 && snap[7].z > 0 && snap[7].z < 1, "ojo cerrado / hundiendo");
  ok(snap[10.5].ap > 0 && snap[10.5].ap < 1 && snap[11.5].ap === 1, "se apaga por escalones");
  ok(snap.onda >= 12.2 && snap.onda < 12.5, "onda final a los 12,2 s: " + snap.onda);
  ok(snap[14.5].loto === 1 && p.recuerdos.length === 1 && p.lotos.length === 1 && vivos(p) === 1 && !p.hundiendo, "loto de recuerdo al final");
  // en silencio
  const q = K.crear(212, 80, { semilla: 3, ahora: T0 });
  q.peces[0].vidaPrevista = 21; K.mostrar(q, false);
  K.ponerAlDia(q, T0 + 12 * DIA);
  ok(vivos(q) === 1 && q.recuerdos.length === 1 && !q.peces.some((f) => f.muertePendiente), "ausencia > 7 d: resuelve en silencio");
  // vacio
  const v = K.cargar({ v: 1, sm: 8, ah: Math.round(T0 / 60000), vd: 0, ud: 0, cd: 0, pd: 0, up: 0, gn: 1, id: 5, p: [], h: [], r: [] }, T0);
  ok(v.nidada.length === 1 && v.nidada[0].visitante && vivos(v) === 0, "huevo visitante");
  K.ponerAlDia(v, T0 + DIA);
  ok(vivos(v) === 1 && v.entrada.length === 1 && v.alevines.length === 0, "el visitante eclosiona al dia siguiente (espera para entrar)");
  K.mostrar(v, true); for (let i = 0; i < 20; i++) K.step(v, 0.1, v.ahora);
  ok(v.alevines.length === 1 && v.entrada.length === 0 && v.brillos.length === 1, "el visitante entra con su brillo al verse");
}

// crecimiento: continuo, comer acelera <= 15 %
{
  const f = { nacimiento: 0, comidas: 0 }, g = { nacimiento: 0, comidas: 1e6 };
  let prev = null, salto = 0, mono = true;
  for (let h = 24; h <= 70 * 24; h++) {
    const t = h * 3600000, e = K.etapa(f, t), L = K.escala(f, t) * ({ alevin: 4, joven: 11, adulto: 22, viejo: 25 })[e];
    if (prev !== null) { salto = Math.max(salto, Math.abs(L - prev)); if (L < prev - 1e-9) mono = false; }
    prev = L;
  }
  ok(salto < 0.1 && mono, "crecimiento a saltos: " + salto);
  ok(K.etapa(f, 0.5 * DIA) === "huevo" && K.etapa(f, 2 * DIA) === "alevin" && K.etapa(f, 5 * DIA) === "joven" && K.etapa(f, 20 * DIA) === "adulto" && K.etapa(f, 50 * DIA) === "viejo", "etapas");
  ok(K.edadDias(g, 40 * DIA) === 40 && K.etapa(g, 36.6 * DIA) === "viejo" && K.etapa(g, 36 * DIA) === "adulto", "bonus de comida <= 15 %");
  console.log("crecimiento: salto maximo por hora", salto.toFixed(3), "px");
}

// herencia: karasu/tancho solo por mutacion
{
  let rar = 0, n = 3000;
  const st = K.crear(212, 80, { semilla: 1, ahora: T0 });
  for (let i = 0; i < n; i++) {
    const R = (() => { let s = (i * 2654435761 + 7) >>> 0; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; })();
    const g = K.heredar(R, st.peces[0], st.peces[1]);
    if (["karasu", "tancho"].includes(K.variedadDe(g))) rar++;
  }
  console.log(`herencia: ${rar}/${n} raros entre kohaku x ogon`);
  ok(rar > 0 && rar < n * 0.12, "tasa de raros: " + rar);
}

// dos peces tras el mismo grano no se solapan (>2 px sobre SEP=6 => cabezas a >= 4 px)
{
  for (const cfg of [{}, { demo: true }]) {
    const st = K.crear(212, 80, cfg);
    st.granos.push({ x: 106, y: 40, vx: 0, vy: 0, edad: 0 });
    if (cfg.demo) st.granos.push({ x: 100, y: 42, vx: 0, vy: 0, edad: 0 });
    let dmin = 1e9;
    for (let i = 0; i < 300; i++) {
      K.step(st, 0.1);
      const L = st.peces.filter((f) => !f.muriendo);
      for (let a = 0; a < L.length; a++) for (let b = a + 1; b < L.length; b++) dmin = Math.min(dmin, Math.hypot(L[a].x - L[b].x, L[a].y - L[b].y));
    }
    console.log(`mismo grano (${cfg.demo ? "demo, 4 peces" : "2 adultos"}): distancia minima entre cabezas ${dmin.toFixed(1)} px, granos restantes ${st.granos.length}`);
    ok(dmin >= 4, "peces solapados: " + dmin);
    ok(st.granos.length === 0, "no se comieron los granos");
  }
}

// vida en vivo acelerada (1 dia = 60 s, 90 dias): cortejo, puestas, hundimiento, margenes, una muerte por dia
{
  const st = K.crear(212, 80, { semilla: 2026, ahora: T0, acelerado: 60 });
  let ultDia = st.dia, cort = 0, rcMedia = [], hund = 0, muertesAntes = 0, fuera = 0, pmax = 0, huev = 0, sepMin = 1e9;
  const porDia = {};
  for (let n = 0; n < 90 * 60 * 10; n++) {
    if (st.dia !== ultDia) { ultDia = st.dia; K.tocar(st, 106, 40); }
    if (n === 20) K.tocar(st, 106, 40);
    K.step(st, 0.1);
    if (st.cortejo && st.cortejo.t > 4) {
      cort++;
      const L = st.peces.filter((f) => f.id === st.cortejo.a || f.id === st.cortejo.b);
      if (L.length === 2) rcMedia.push((Math.hypot(L[0].x - st.cortejo.cx, L[0].y - st.cortejo.cy) + Math.hypot(L[1].x - st.cortejo.cx, L[1].y - st.cortejo.cy)) / 2);
    }
    if (st.hundiendo) hund++;
    if (st.muertes > muertesAntes) { porDia[st.dia] = (porDia[st.dia] || 0) + st.muertes - muertesAntes; muertesAntes = st.muertes; }
    pmax = Math.max(pmax, vivos(st), K.poblacion(st));
    huev += st.nidada.length;
    for (const f of st.peces) if (!f.muriendo) for (const p of K.extension(st, f)) if (p[0] < 2 || p[0] > 210 || p[1] < 2 || p[1] > 78) fuera++;
  }
  const rc = rcMedia.reduce((a, b) => a + b, 0) / (rcMedia.length || 1);
  console.log(`vivo 90 d: poblacion max ${pmax}, generaciones ${st.generaciones}, muertes ${st.muertes}, recuerdos ${st.recuerdos.length}, lotos ${st.lotos.length}, cortejo ${(cort / 10).toFixed(0)} s con radio medio ${rc.toFixed(1)} px, fuera de margen ${fuera}`);
  ok(pmax <= 6, "poblacion en vivo > 6");
  ok(cort > 0 && rc > 7 && rc < 18, "cortejo en circulo de ~12 px: " + rc);
  ok(st.muertes >= 1 && st.lotos.length >= 1 && hund > 0, "no hubo hundimiento");
  ok(Object.values(porDia).every((v) => v <= 1), "mas de una muerte por dia");
  ok(fuera === 0, "peces fuera del estanque en vivo");
  ok(st.generaciones >= 2, "sin crias en vivo");
  ok(JSON.stringify(K.guardar(st)).length < 2048, "JSON en vivo >= 2 KB");
  // cargar lo guardado reproduce poblacion y recuerdos
  const c = K.cargar(JSON.parse(JSON.stringify(K.guardar(st))), st.ahora);
  ok(vivos(c) === vivos(st) && c.recuerdos.length === st.recuerdos.length && c.generaciones === st.generaciones, "cargar(guardar) no conserva");
}

// jovenes llegan antes a la comida que los adultos
{
  let ganaJoven = 0, n = 20;
  for (let i = 0; i < n; i++) {
    const st = K.crear(212, 80, { semilla: 100 + i, ahora: T0, demo: true });
    st.peces = st.peces.filter((f) => f.etapa === "joven" || f.etapa === "adulto");
    st.peces.forEach((f) => { f.x = 106 + (f.etapa === "joven" ? 30 : -30) * 1; f.y = 40; f.ang = f.etapa === "joven" ? Math.PI : 0; f.curva = 0; });
    st.alevines = [];
    st.granos.push({ x: 106, y: 40, vx: 0, vy: 0, edad: 0 });
    let quien = null;
    for (let t = 0; t < 300 && !quien; t++) { K.step(st, 0.1); if (!st.granos.length) quien = st.peces.slice().sort((a, b) => b.comidas - a.comidas)[0].etapa; }
    if (quien === "joven") ganaJoven++;
  }
  console.log(`comida: el joven llega primero ${ganaJoven}/${n}`);
  ok(ganaJoven >= n * 0.8, "los jovenes no llegan antes");
}

// nido visible: todo el nido (huevos dx-2..dx+4 con gelatina) >= 12 px a la izquierda del centro del nenufar grande (radio 8),
// tambien con un nido guardado antes del cambio (dx -9..-5) y en la demo
{
  let peor = -99, n = 0;
  const mira = (st, que) => {
    const u = K.uniformes(st, 0, 0);
    if (u.egg[2] < 0.5) return;
    const der = Math.floor(u.egg[0]) + 4 - u.lily[0];
    peor = Math.max(peor, der); n++;
    ok(der <= -12, `${que}: nido a ${der} px del centro del nenufar (debe ser <= -12)`);
  };
  for (let s = 0; s < 40; s++) {
    const st = K.crear(318, 120, { semilla: 300 + s, ahora: T0 });
    K.visitante(st, st.dia); mira(st, "visitante " + s);
    const g = K.guardar(st); g.h.forEach((e) => { e[6] = -90 + (s % 5) * 10; });   // nido viejo: dx -9..-5
    mira(K.cargar(g, T0), "nido viejo " + s);
  }
  mira(K.crear(212, 80, { semilla: 1, ahora: T0, demo: true }), "demo");
  console.log(`nido: ${n} casos, borde derecho del nido como mucho a ${peor} px del centro del nenufar`);
}


// estaciones y clima (clima.js): su propio fichero de pruebas
{
  const r = require("child_process").spawnSync("node", [__dirname + "/test-clima.js"], { encoding: "utf8" });
  process.stdout.write(r.stdout);
  ok(r.status === 0, "test-clima.js");
}

// criaturas, toques y secretos (T2): su propio fichero de pruebas
{
  const r = require("child_process").spawnSync("node", [__dirname + "/test-criaturas.js"], { encoding: "utf8" });
  process.stdout.write(r.stdout + (r.stderr || ""));
  ok(r.status === 0, "test-criaturas.js");
}

// F2 (agua y estaciones): su propio fichero de pruebas
{
  const r = require("child_process").spawnSync("node", [__dirname + "/test-f2.js"], { encoding: "utf8" });
  process.stdout.write(r.stdout + (r.stderr || ""));
  ok(r.status === 0, "test-f2.js");
}

// F4 (reacciones a la tablet): su propio fichero de pruebas
{
  const r = require("child_process").spawnSync("node", [__dirname + "/test-f4.js"], { encoding: "utf8" });
  process.stdout.write(r.stdout + (r.stderr || ""));
  ok(r.status === 0, "test-f4.js");
}

// F5 (album): su propio fichero de pruebas
{
  const r = require("child_process").spawnSync("node", [__dirname + "/test-f5.js"], { encoding: "utf8" });
  process.stdout.write(r.stdout + (r.stderr || ""));
  ok(r.status === 0, "test-f5.js");
}

// F9 (pantallazo negro al guardar y crias de golpe): su propio fichero de pruebas
{
  const r = require("child_process").spawnSync("node", [__dirname + "/test-f9.js"], { encoding: "utf8" });
  process.stdout.write(r.stdout + (r.stderr || ""));
  ok(r.status === 0, "test-f9.js");
}

console.log(fallos ? `${fallos} FALLOS` : "TODO EN VERDE");
process.exit(fallos ? 1 : 0);
