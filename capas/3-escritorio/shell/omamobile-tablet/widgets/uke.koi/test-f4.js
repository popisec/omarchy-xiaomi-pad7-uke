// test-f4.js — F4 de uke.koi (KOI-F4-REACCIONES-20261210): fechas de farolillos y fuegos (D4), deteccion de avisos nuevos en live.json
// (primera carga solo memoriza, ts < 10 s, actualizaciones en sitio), gota, carga (tinte + luciernagas), musica (anillo, cabeceo, cola +30 %),
// fuegos (eventos cortos y shader completo solo mientras duran) y uniformes con las mismas claves siempre. node test-f4.js (tambien node test.js)
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(path.join(__dirname, f), "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const Giro = {}; vm.runInNewContext(lee("giro.js"), Giro);
const K = { Giro }; vm.runInNewContext(lee("koi.js"), K);
const Re = {}; vm.runInNewContext(lee("reacciones.js"), Re);
let fallos = 0, n = 0;
const ok = (c, m) => { n++; if (!c) { fallos++; console.log("FALLO:", m); } };
const fecha = (a, m, d, h, mi) => new Date(a, m - 1, d, h === undefined ? 12 : h, mi || 0);   // hora local, como en Widget.qml

// ---- fechas (D4) ---------------------------------------------------------------------------------------------------------------------
ok(JSON.stringify(Re.FECHAS_FAROLILLOS) === JSON.stringify(["16-10", "31-12", "22-04", "23-01"]), "FECHAS_FAROLILLOS = 16-oct, 31-dic, 22-abr, 23-ene");
for (const [m, d] of [[10, 16], [12, 31], [4, 22], [1, 23]]) for (const h of [0, 9, 23]) ok(Re.farolillos(fecha(2027, m, d, h, 59)), `farolillos el ${d}-${m} a las ${h}:59 (todo el dia)`);
for (const [m, d] of [[10, 15], [10, 17], [1, 1], [12, 30], [4, 21], [1, 24], [6, 16]]) ok(!Re.farolillos(fecha(2027, m, d)), `sin farolillos el ${d}-${m}`);
ok(Re.farolillos(fecha(2027, 6, 1), "16-10") && !Re.farolillos(fecha(2027, 10, 16), "01-06"), "fecha forzada manda");
ok(Re.farolillos(fecha(2027, 6, 1), "31-12 23:30"), "fecha forzada con hora: solo cuenta dd-mm");
ok(Re.fuegos(fecha(2027, 1, 1, 0, 0)) && Re.fuegos(fecha(2027, 1, 1, 0, 9)), "fuegos el 1-ene 00:00 y 00:09");
ok(!Re.fuegos(fecha(2027, 1, 1, 0, 10)) && !Re.fuegos(fecha(2026, 12, 31, 23, 59)) && !Re.fuegos(fecha(2027, 1, 1, 1, 5)) && !Re.fuegos(fecha(2027, 2, 1, 0, 5)),
   "sin fuegos 00:10, 31-dic 23:59, 01:05 ni 1-feb");

// ---- avisos nuevos (live.json) -------------------------------------------------------------------------------------------------------
{
  const T = Date.UTC(2026, 11, 10, 4, 0), s = (ms) => ms / 1000;
  const fila = (key, ts, extra) => Object.assign({ key, originalId: 1, app: "x", summary: "secreto", body: "texto", ts }, extra || {});
  const v = Re.vigia();
  // primera carga: hay avisos vivos recientes (p. ej. tras reiniciar la shell) -> solo se memorizan
  ok(Re.avisos(v, JSON.stringify([fila("ua1", s(T - 2000)), fila("ua2", s(T - 1000))]) + "\n", T) === 0 && v.cebado, "primera carga: ceba sin gota");
  ok(Re.avisos(v, JSON.stringify([fila("ua1", s(T - 2000)), fila("ua2", s(T - 1000))]), T + 500) === 0, "mismo fichero otra vez: nada");
  ok(Re.avisos(v, JSON.stringify([fila("ua1", s(T - 2000)), fila("ua2", s(T - 1000)), fila("ub1", s(T + 900))]), T + 1000) === 1, "una key nueva reciente: una gota");
  ok(Re.avisos(v, JSON.stringify([fila("ua1", s(T - 2000), { summary: "50 %" }), fila("ub1", s(T + 900), { body: "progreso" })]), T + 2000) === 0,
     "actualizacion en sitio (misma key) y un aviso cerrado: nada");
  ok(Re.avisos(v, JSON.stringify([fila("ua2", s(T - 1000))]), T + 3000) === 0, "una key cerrada que reaparece en el fichero no dispara (vista)");
  ok(Re.avisos(v, JSON.stringify([fila("uc1", s(T - 20000))]), T + 3000) === 0, "key nueva pero de hace 23 s (reconstruccion, historial): nada");
  ok(Re.avisos(v, JSON.stringify([fila("ud1", s(T + 3000)), fila("ud2", s(T + 3100)), fila("ud3", s(T + 3200))]), T + 3300) === 3, "tres nuevas: tres");
  ok(Re.avisos(v, '[{"key":"ue1","ts":' + s(T) + ', "summ', T + 3400) === 0 && !v.vistas.ue1, "JSON a medio escribir: no cambia nada");
  ok(Re.avisos(v, "", T + 3500) === 0, "fichero vacio o ausente: nada");
  ok(Re.avisos(v, '{"no":"es un array"}', T + 3600) === 0, "formato raro: nada");
  // un vigia nuevo sobre un fichero ausente queda cebado: el primer aviso que aparezca si dispara
  const w = Re.vigia();
  ok(Re.avisos(w, "", T) === 0 && w.cebado, "fichero ausente al arrancar: cebado");
  ok(Re.avisos(w, JSON.stringify([{ key: "uprueba1", ts: s(T + 100) }]), T + 200) === 1, "fichero de prueba con solo key/ts: una gota");
  // memoria acotada: con mas de 400 keys se olvidan las que ya no estan
  const z = Re.vigia(); Re.avisos(z, "[]", T);
  for (let i = 0; i < 450; i++) Re.avisos(z, JSON.stringify([{ key: "k" + i, ts: s(T) }]), T);
  Re.avisos(z, JSON.stringify([{ key: "k449", ts: s(T) }]), T);
  ok(z.n < 50 && z.vistas.k449, "memoria acotada (" + z.n + " keys)");
}

// ---- gota, carga, musica, farolillos, fuegos ------------------------------------------------------------------------------------------
const st = K.crear(212, 80, { semilla: 3, ahora: Date.UTC(2026, 11, 10, 12) });
const R = Re.crear({ semilla: 7 });
const ctx = (o) => Object.assign({ reloj: 0, cargando: false, musica: false, farolillos: false, fuegos: false }, o || {});
const uni = (c) => Re.uniformes(R, st, K.uniformes(st, 0, 0), c);
const CLAVES = ["got", "car", "lu0", "lu1", "mus", "far", "fa0", "fa1", "fu0", "fu1", "fu2"];
const claves0 = Object.keys(uni(ctx())).filter((k) => CLAVES.includes(k)).sort().join();
ok(claves0 === CLAVES.slice().sort().join(), "en calma salen todas las claves F4: " + claves0);
{
  const u = uni(ctx());
  ok(u.got[2] === -1 && u.car[0] === 0 && u.car[1] === 0 && u.mus[3] === 0 && u.far[0] === 0 && u.fu0[3] === -1, "calma: todo apagado");
  ok(!Re.corto(R) && !Re.pesado(R), "calma: ni corto ni pesado");
}
{ // gota: tercio superior, 1,7 s, corta (12 fps) y en el shader de calma (no pesada)
  Re.gota(R, st); Re.gota(R, st);
  let t = 0, vistas = [], u;
  for (let i = 0; i < 12 * 4; i++) {
    Re.step(R, st, 1 / 12, ctx({ reloj: t += 1 / 12 })); u = uni(ctx({ reloj: t }));
    if (u.got[2] >= 0 && (vistas.length === 0 || u.got[0] !== vistas[vistas.length - 1][0] || u.got[2] < vistas[vistas.length - 1][2])) vistas.push(u.got.slice());
    if (i === 3) ok(Re.corto(R) && !Re.pesado(R), "gota: corta pero no pesada");
  }
  ok(vistas.length === 2, "dos avisos = dos gotas seguidas (" + vistas.length + ")");
  ok(vistas.every((g) => g[1] >= 5 && g[1] <= 80 / 3 && g[0] >= 12 && g[0] <= 200), "en el tercio de arriba: " + JSON.stringify(vistas.map((g) => g.slice(0, 2))));
  ok(u.got[2] === -1 && !Re.corto(R), "a los 4 s ya no hay gota");
  for (let i = 0; i < 10; i++) Re.gota(R, st);
  ok(R.gotas.length === 3, "como mucho 3 en cola");
  for (let i = 0; i < 12 * 8; i++) Re.step(R, st, 1 / 12, ctx({ reloj: t += 1 / 12 }));
  ok(!R.gota && !R.gotas.length, "la cola se vacia");
}
{ // carga: el tinte sube a 0,14 en 4 s, 3 luciernagas; al desenchufar se va en 4 s
  let t = 100, u;
  Re.step(R, st, 2, ctx({ reloj: t += 2, cargando: true })); u = uni(ctx({ reloj: t, cargando: true }));
  ok(Math.abs(u.car[0] - 0.07) < 0.011 && u.car[1] === 2, "a los 2 s: tinte 0,07 y 2 luciernagas (" + u.car + ")");
  Re.step(R, st, 2.5, ctx({ reloj: t += 2.5, cargando: true })); u = uni(ctx({ reloj: t, cargando: true }));
  ok(u.car[0] === 0.14 && u.car[1] === 3, "a los 4 s: tinte 0,14 y 3 luciernagas");
  ok(!Re.corto(R) && !Re.pesado(R), "carga: estado largo (ni corto ni pesado)");
  // las luciernagas vagan despacio, dentro del estanque, y parpadean (los tres brillos aparecen)
  let brillos = new Set(), maxPaso = 0, prev = null, cambios = 0;
  for (let i = 0; i < 8 * 60; i++) {
    t += 1 / 8; u = uni(ctx({ reloj: t, cargando: true }));
    const c = u.car[2]; brillos.add(c % 3);
    const p = [u.lu0[0], u.lu0[1]];
    ok(p[0] >= 3 && p[0] <= 208 && p[1] >= 3 && p[1] <= 75, "luciernaga dentro");
    if (prev) { maxPaso = Math.max(maxPaso, Math.abs(p[0] - prev[0]), Math.abs(p[1] - prev[1])); if (p[0] !== prev[0] || p[1] !== prev[1]) cambios++; }
    prev = p;
  }
  ok(brillos.has(0) && brillos.has(1) && brillos.has(2), "parpadea (encendida, tenue, apagada)");
  ok(maxPaso <= 1, "se mueve como mucho 1 px por fotograma (" + maxPaso + ")");
  ok(cambios < 8 * 60 * 0.6, "uniforme lu0 cambia en menos del 60 % de los fotogramas (" + cambios + "/480)");
  Re.step(R, st, 4.1, ctx({ reloj: t += 4.1, cargando: false })); u = uni(ctx({ reloj: t }));
  ok(u.car[0] === 0 && u.car[1] === 0, "al desenchufar se van");
}
{ // musica: anillo cada 2 s bajo el nenufar grande (radio 9 -> 16), cabeceo de 1 px, cola +30 %; en pausa, calma
  let t = 200, u, radios = [], lilyY = new Set(), base = K.uniformes(st, 0, 0).lily[1];
  for (let i = 0; i < 8 * 4; i++) {
    t += 1 / 8; Re.step(R, st, 1 / 8, ctx({ reloj: t, musica: true })); u = uni(ctx({ reloj: t, musica: true }));
    radios.push(u.mus[2]); lilyY.add(u.lily[1] - K.uniformes(st, 0, 0).lily[1]);
    ok(u.mus[0] === st.lily.bx && u.mus[1] === st.lily.by, "el anillo sale del nenufar grande");
  }
  ok(Math.min(...radios) === 9 && Math.max(...radios) >= 15, "radio 9..16 (" + Math.min(...radios) + ".." + Math.max(...radios) + ")");
  const reinicios = radios.filter((r, i) => i > 0 && r < radios[i - 1]).length;
  ok(reinicios === 2, "un anillo cada 2 s: 2 nuevos en 4 s (" + reinicios + ")");
  ok(lilyY.has(0) && lilyY.has(1) && lilyY.size === 2, "cabecea 1 px");
  ok(st.ampCola === 1.3, "cola +30 %");
  // la cola ondula mas: misma espina con extra 1,3 (amplitud lateral mayor)
  const f = st.peces[0], a = K.espina(f, f.x, f.y, 1), b = K.espina(f, f.x, f.y, 1.3);
  const lat = (p) => Math.abs((p[4][0] - p[0][0]) * Math.sin(f.ang) - (p[4][1] - p[0][1]) * Math.cos(f.ang));
  ok(lat(b) >= lat(a) - 1e-9, "espina con extra 1,3: la base de la cola se aparta igual o mas (" + lat(a).toFixed(2) + " -> " + lat(b).toFixed(2) + ")");
  ok(!Re.corto(R) && !Re.pesado(R), "musica: estado largo");
  Re.step(R, st, 0.1, ctx({ reloj: t += 0.1, musica: false })); u = uni(ctx({ reloj: t }));
  ok(u.mus[3] === 0 && st.ampCola === 1 && u.lily[1] === K.uniformes(st, 0, 0).lily[1], "en pausa: calma");
}
{ // farolillos: 3 faroles dentro del estanque, lejos de los nenufares; estado largo
  const u = uni(ctx({ reloj: 300, farolillos: true }));
  const fs3 = [[u.fa0[0], u.fa0[1]], [u.fa0[2], u.fa0[3]], [u.fa1[0], u.fa1[1]]];
  ok(u.far[0] === 3, "3 farolillos");
  ok(fs3.every(([x, y]) => x >= 0 && x + 7 <= 212 && y >= 0 && y + 7 + 12 <= 80), "faroles y su reflejo dentro: " + JSON.stringify(fs3));
  const nen = [[st.lily.bx, st.lily.by, 8], [st.lily.sx, st.lily.sy, 5]];
  ok(fs3.every(([x, y]) => nen.every(([a, b, r]) => Math.hypot(x + 3 - a, y + 3 - b) > r + 6)), "ningun farol encima de un nenufar");
  Re.step(R, st, 0.1, ctx({ reloj: 300.1, farolillos: true }));
  ok(!Re.corto(R) && Re.pesado(R), "farolillos: estado largo a los fps de siempre, en el shader completo (F7)");
  Re.step(R, st, 0.1, ctx({ reloj: 300.2 }));
  ok(!Re.pesado(R), "sin farolillos, calma");
}
{ // fuegos: estallidos de 7 fotogramas, como mucho 3 a la vez, pesado y corto solo mientras duran
  let t = 400, max = 0, vistos = new Set(), u, sizes = new Set();
  for (let i = 0; i < 12 * 30; i++) {
    t += 1 / 12; Re.step(R, st, 1 / 12, ctx({ reloj: t, fuegos: true })); u = uni(ctx({ reloj: t, fuegos: true }));
    const vivos = [u.fu0, u.fu1, u.fu2].filter((f) => f[3] >= 0);
    max = Math.max(max, vivos.length);
    for (const f of vivos) { vistos.add(Math.floor(f[2] / 16)); ok(f[3] <= 6, "fotograma 0..6"); ok(f[0] >= 16 && f[0] <= 196 && f[1] >= 10 && f[1] <= 50, "dentro"); sizes.add(f[2] % 16); }
    ok(Re.corto(R) && Re.pesado(R), "fuegos: corto y pesado");
  }
  ok(max >= 2 && max <= 3, "hasta 3 a la vez (" + max + ")");
  ok(vistos.size === 3, "los tres tipos (peonia, palmera, anillo)");
  for (let i = 0; i < 12; i++) Re.step(R, st, 1 / 12, ctx({ reloj: t += 1 / 12, fuegos: false }));
  u = uni(ctx({ reloj: t }));
  ok(!Re.pesado(R) && !Re.corto(R) && u.fu0[3] === -1 && u.fu1[3] === -1 && u.fu2[3] === -1, "al acabar los 10 min: nada (el ultimo estallido termina su vida)");
}
{ // F7: farolillos que derivan con el viento (~1 px cada 3-4 s), rebotan en la orilla, rodean los nenufares; sin viento, vuelta lenta
  const R2 = Re.crear({ semilla: 9 }), dt = 1 / 8;
  const run = (seg, c, t0) => { let t = t0, u; for (let i = 0; i < seg * 8; i++) { t += dt; Re.step(R2, st, dt, c(t)); u = Re.uniformes(R2, st, K.uniformes(st, 0, 0), c(t)); } return u; };
  const este = (t) => ctx({ reloj: t, farolillos: true, viento: [1.2, 0] });   // 8 km/h hacia el este
  let u = run(1, este, 0); const x0 = R2.far.map((f) => f.x);
  u = run(40, este, 1); const x1 = R2.far.map((f) => f.x);
  const v = x1.map((x, i) => (x - x0[i]) / 40);
  ok(v.every((w) => w > 0.12 && w < 0.34), "con viento del oeste derivan al este a 1 px cada 3-8 s: " + v.map((w) => w.toFixed(2)));
  u = run(1200, este, 41);
  const fsA = [[u.fa0[0], u.fa0[1]], [u.fa0[2], u.fa0[3]], [u.fa1[0], u.fa1[1]]];
  ok(fsA.every(([x, y]) => x >= 0 && x + 7 <= 212 && y >= 0 && y + 7 + 12 <= 80), "tras 20 min de viento siguen dentro con su reflejo: " + JSON.stringify(fsA));
  ok(fsA.every(([x]) => x > 150), "con viento constante acaban hacia la orilla de sotavento: " + JSON.stringify(fsA));
  ok([[0, 1], [0, 2], [1, 2]].every(([i, j]) => Math.hypot(fsA[i][0] - fsA[j][0], fsA[i][1] - fsA[j][1]) >= 18.5), "amontonados en la orilla, cada farol a >= 19 px del otro: " + JSON.stringify(fsA));
  const nen = [[u.lily[0], u.lily[1], 8], [u.lily[2], u.lily[3], 5]];
  ok(fsA.every(([x, y]) => nen.every(([a, b, r]) => Math.hypot(x + 3 - a, y + 3 - b) > r + 5)), "ningun farol encima de un nenufar tras derivar");
  let maxPaso = 0, prev = null, t = 1241;
  for (let i = 0; i < 300 * 8; i++) {
    t += dt; Re.step(R2, st, dt, ctx({ reloj: t, farolillos: true, viento: [0, 0] }));
    const w = Re.uniformes(R2, st, K.uniformes(st, 0, 0), ctx({ reloj: t, farolillos: true, viento: [0, 0] }));
    if (prev) maxPaso = Math.max(maxPaso, Math.abs(w.fa0[0] - prev[0]) + Math.abs(w.fa0[1] - prev[1]));
    prev = w.fa0.slice(); u = w;
  }
  ok(maxPaso <= 2, "sin viento se mueven a saltos de 1 px (max " + maxPaso + ")");
  ok(R2.far.every((f) => Math.hypot(f.vx, f.vy) < 0.4), "sin viento, deriva lenta (< 0,4 px/s)");
  const sinFar = Re.uniformes(R2, st, K.uniformes(st, 0, 0), ctx({ reloj: t, farolillos: false }));
  Re.step(R2, st, dt, ctx({ reloj: t, farolillos: false }));
  ok(sinFar.far[0] === 0 && R2.far === null, "sin la fecha se van y se olvida la deriva");
}
console.log(`test-f4: ${n} comprobaciones, ${fallos} fallos`);
process.exit(fallos ? 1 : 0);
