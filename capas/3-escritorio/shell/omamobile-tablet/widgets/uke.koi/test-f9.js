// node test-f9.js — F9 (KOI-F9-NEGRO-Y-CRIAS-20261210): los dos fallos que vio el dueno con el dedo el 10-dic.
//  1. pantallazo negro: guardar (saveSettings) rehace la pagina del inicio; koi.js tocaGuardar no deja guardar con el estanque a la vista.
//  2. «muchos peces de golpe»: una puesta de 3 eclosionaba entera al cerrarse el dia (y las 3 crias pasaban a joven a la vez); ahora un huevo
//     por dia y cada cria espera en st.entrada para entrar de una en una, con su brillo, cuando se mira (tambien tras dias sin mirar).
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("giro.js"), Giro);
const K = { Giro: Giro }; vm.runInNewContext(lee("koi.js"), K);
let fallos = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { fallos++; console.log("FALLO:", m); } };
const DIA = 86400000, T0 = Date.UTC(2026, 3, 1, 10, 0);   // primavera: hay puestas
const enAgua = (st) => st.peces.length + st.alevines.filter((a) => a.nacimiento !== undefined).length;

// ---- 1. guardar nunca con el estanque a la vista -------------------------------------------------------------------------------------
{
  const base = { visible: false, hundiendo: false, sucio: true, mayor: false, alOcultar: false, desde: 200000 };
  ok(K.tocaGuardar(base), "oculto, sucio y > 3 min: guarda");
  for (const v of [{ visible: true }, { visible: true, mayor: true }, { visible: true, alOcultar: true }, { hundiendo: true, mayor: true }])
    ok(!K.tocaGuardar(Object.assign({}, base, v)), "guarda con el estanque a la vista o hundiendo: " + JSON.stringify(v));
  ok(!K.tocaGuardar(Object.assign({}, base, { sucio: false })), "guarda sin cambios");
  ok(!K.tocaGuardar(Object.assign({}, base, { desde: 60000 })), "guarda antes de 3 min sin evento mayor");
  ok(K.tocaGuardar(Object.assign({}, base, { desde: 1000, mayor: true })) && K.tocaGuardar(Object.assign({}, base, { desde: 1000, alOcultar: true })),
     "un evento mayor o el ocultarse guardan ya (oculto)");
  // Widget.qml: guardar pasa por tocaGuardar con visible = shown, y al ocultarse espera ocultoMs (no guarda en onShownChanged directamente)
  const w = fs.readFileSync(path.join(__dirname, "Widget.qml"), "utf8");
  ok(/Koi\.tocaGuardar\(\{ visible: shown/.test(w), "Widget.qml no consulta tocaGuardar con shown");
  ok(/else guardarOculto\.restart\(\)/.test(w) && !/else guardar\(true\)/.test(w), "Widget.qml guarda en el mismo instante de ocultarse");
  // los forzados de prueba (fecha, hora, estacion...) no llegan al reloj del ciclo de vida: step/ponerAlDia/cargar reciben Date.now()
  const llamadas = w.split("\n").filter((l) => /Koi\.(step|ponerAlDia|cargar)\(/.test(l));
  ok(llamadas.length >= 3 && llamadas.every((l) => !/settings\.(fecha|hora|estacion|t0)/.test(l)), "un forzado llega al reloj del ciclo de vida");
}

// ---- 2a. una puesta de 3 eclosiona un huevo por dia ----------------------------------------------------------------------------------
{
  const st = K.crear(212, 80, { semilla: 7, ahora: T0 });
  K.mostrar(st, false);
  const a = st.peces[0], b = st.peces[1];
  st.ultimaPuesta = st.dia; K.ponerHuevos(st, st.dia, { a: a, b: b, n: 3, dRng: st.dia });
  ok(st.nidada.length === 3 && st.nidada.map((e) => e.dia - st.dia).join() === "0,1,2", "los huevos de una puesta no eclosionan en dias seguidos: " + st.nidada.map((e) => e.dia - st.dia));
  const porDia = [];
  for (let k = 1; k <= 4; k++) { const antes = st.nextId; K.ponerAlDia(st, T0 + k * DIA); porDia.push(st.nextId - antes); }
  ok(porDia.join() === "1,1,1,0", "eclosiones por dia: " + porDia);
  const nac = st.entrada.map((f) => f.nacimiento);
  ok(new Set(nac).size === 3, "las 3 crias nacen el mismo instante (pasarian a joven a la vez)");
  // y pasan a joven en dias distintos (antes: las 3 el 9-dic entre 18:20 y 23:40)
  const joven = st.entrada.map((f) => { for (let t = f.nacimiento; ; t += 3600000) if (K.etapa(f, t) === "joven") return Math.floor(t / DIA); });
  ok(new Set(joven).size === 3, "pasan a joven el mismo dia: " + joven);
}

// ---- 2b. tras dias sin mirar: entran de una en una, con brillo, la primera cuando ya se mira ----------------------------------------------
{
  const st = K.crear(212, 80, { semilla: 11, ahora: T0 });
  K.mostrar(st, false);
  st.ultimaPuesta = st.dia; K.ponerHuevos(st, st.dia, { a: st.peces[0], b: st.peces[1], n: 3, dRng: st.dia });
  K.ponerAlDia(st, T0 + 6 * DIA);                       // 6 dias sin mirar: las 3 han eclosionado
  ok(st.entrada.length === 3 && enAgua(st) === 2, "tras la ausencia, las crias no esperan fuera del agua: " + st.entrada.length);
  ok(K.poblacion(st) === 5, "la poblacion cuenta las que esperan");
  for (let i = 0; i < 50; i++) K.step(st, 0.1, st.ahora + 100);   // oculto: no entra ninguna
  ok(st.entrada.length === 3 && st.brillos.length === 0, "entran sin que se mire");
  K.mostrar(st, true);
  const entradas = [];
  let t = 0, maxBrillos = 0;
  for (let i = 0; i < 300; i++) {                       // 30 s a 10 pasos por segundo
    const antes = st.entrada.length;
    K.step(st, 0.1, st.ahora + 100); t += 0.1;
    if (st.entrada.length < antes) entradas.push({ t: +t.toFixed(1), n: antes - st.entrada.length, brillos: st.brillos.length });
    maxBrillos = Math.max(maxBrillos, st.brillos.length);
  }
  console.log("entradas tras 6 dias sin mirar:", JSON.stringify(entradas));
  ok(entradas.length === 3 && entradas.every((e) => e.n === 1), "no entran de una en una");
  ok(entradas[0].t >= 1.5 && entradas[0].t < 2, "la primera no espera a que se mire (" + entradas[0].t + " s)");
  ok(entradas.slice(1).every((e, i) => e.t - entradas[i].t >= 5.9), "entre una y otra < 6 s");
  ok(entradas.every((e) => e.brillos >= 1) && maxBrillos <= 2, "sin brillo al entrar (o mas de 2 a la vez)");
  ok(enAgua(st) === 5 && st.entrada.length === 0, "no acabaron en el agua");
}

// ---- 2c. guardar/cargar conserva las que esperan (y una vieja version sin p[12] carga como antes) ---------------------------------------
{
  const st = K.crear(212, 80, { semilla: 13, ahora: T0 });
  K.mostrar(st, false);
  st.ultimaPuesta = st.dia; K.ponerHuevos(st, st.dia, { a: st.peces[0], b: st.peces[1], n: 2, dRng: st.dia });
  K.ponerAlDia(st, T0 + 3 * DIA);
  const o = JSON.parse(JSON.stringify(K.guardar(st)));
  ok(o.p.filter((p) => p[12] === 1).length === 2 && o.p.filter((p) => p.length === 12).length === 2, "p[12] no marca las que esperan");
  const c = K.cargar(JSON.parse(JSON.stringify(o)), st.ahora);
  ok(c.entrada.length === 2 && enAgua(c) === 2, "cargar no deja esperando a las que esperaban");
  ok(JSON.stringify(K.guardar(c)) === JSON.stringify(o), "guardar(cargar(o)) != o");
  o.p.forEach((p) => { p.length = 12; });
  const v = K.cargar(o, st.ahora);
  ok(v.entrada.length === 0 && enAgua(v) === 4, "un estado de antes de F9 no carga todos en el agua");
  // cache de antes de F9 (sin st.entrada): ponerAlDia lo completa
  const viejo = K.crear(212, 80, { semilla: 13, ahora: T0 }); delete viejo.entrada; delete viejo.proxEntrada;
  K.ponerAlDia(viejo, T0 + DIA);
  ok(Array.isArray(viejo.entrada) && K.poblacion(viejo) === 2, "un estado en cache de antes de F9 rompe");
}

// ---- 2d. 400 dias con vistazos: poblacion 1..6, nunca entran 2 crias en menos de 6 s, ninguna espera mas de 1 dia mirando a diario ----------
{
  const st = K.crear(212, 80, { semilla: 2027, ahora: T0 });
  let pmin = 99, pmax = 0, crias = 0, malas = 0, ultEntrada = -1e9, reloj = 0;
  for (let d = 1; d <= 400; d++) {
    K.mostrar(st, false);
    K.alimentarHoy(st);
    K.ponerAlDia(st, T0 + d * DIA);
    K.mostrar(st, d % 3 !== 0);                           // dos de cada tres dias se mira 20 s
    for (let i = 0; i < 200; i++) {
      const antes = st.entrada.length;
      K.step(st, 0.1, st.ahora + 100); reloj += 0.1;
      if (st.entrada.length < antes) { crias++; if (reloj - ultEntrada < 5.9) malas++; ultEntrada = reloj; }
    }
    const p = K.poblacion(st); pmin = Math.min(pmin, p); pmax = Math.max(pmax, p);
  }
  console.log(`400 dias con vistazos: poblacion ${pmin}-${pmax}, ${crias} crias entradas, generaciones ${st.generaciones}, muertes ${st.muertes}`);
  ok(pmin >= 1 && pmax <= 6, "poblacion fuera de 1..6");
  ok(crias >= 4 && malas === 0, "crias entradas de golpe: " + malas);
}

console.log(fallos ? `test-f9: ${fallos} FALLOS de ${n}` : `test-f9: ${n} comprobaciones en verde`);
process.exitCode = fallos ? 1 : 0;
