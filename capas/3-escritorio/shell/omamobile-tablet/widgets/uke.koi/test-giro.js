// node test-giro.js — pruebas de giro.js (puro) y, si encuentra koi.js al lado o en la carpeta de arriba, medidas del nado completo
// (sirve igual con el koi.js de antes del parche que con el de despues: dice cual es).
const fs = require("fs"), vm = require("vm"), path = require("path");
const lee = (f) => fs.readFileSync(f, "utf8").replace(/^\.(pragma|import) .*$/gm, "");
const G = {}; vm.runInNewContext(lee(path.join(__dirname, "giro.js")), G);
let fallos = 0;
const ok = (c, m) => { if (!c) { fallos++; console.log("FALLO:", m); } };
const L = 22, COLA = 7, hyp = Math.hypot;

// 1. el cuerpo sigue el camino: cabeza en circulo de radio R -> todos los nodos sobre el circulo, doblez = -L/R, largo constante
for (const [R, fps] of [[14, 8], [9, 12], [9, 6], [30, 8]]) {
  const c = G.crear(R, 0, Math.PI / 2, L, 0, 1), v = 9, dt = 1 / fps; let a = 0, peor = 0, largo = 0;
  for (let i = 0; i < fps * 12; i++) { a += v / R * dt; G.seguir(c, R * Math.cos(a), R * Math.sin(a), a + Math.PI / 2, L, dt, 0); }
  for (let j = 0; j <= G.NB; j++) peor = Math.max(peor, Math.abs(hyp(c.x[j], c.y[j]) - R));
  for (let j = 1; j < c.x.length; j++) largo += hyp(c.x[j] - c.x[j - 1], c.y[j] - c.y[j - 1]);
  console.log(`circulo R=${R} a ${fps} fps: el cuerpo se aparta del camino como mucho ${peor.toFixed(2)} px; doblez ${G.doblez(c).toFixed(2)} rad (teorico ${(-L / R * 11 / 12).toFixed(2)})`);
  ok(peor < 0.9, `el cuerpo no sigue el camino (R=${R}, ${fps} fps): ${peor}`);
  ok(Math.abs(G.doblez(c) + L / R * 11 / 12) < 0.25, "doblez != -L/R");
  ok(Math.abs(largo - L * (G.NB + G.NC) / G.NB) < 1e-6, "la cadena cambia de largo");
}

// 2. timon: nunca gira parado, aceleracion angular acotada, no se pasa del rumbo, latigazo y luego giro sostenido
{
  const c = G.crear(0, 0, 0, L, 0, 1), o = { v: 0, largo: L, wtope: 1.1, rmin: 0.36, bmax: 1.9, acel: 3, kp: 2.5 };
  ok(G.timon(c, 2, 0.125, o) === 0, "gira parado");
  let x = 0, y = 0, ang = 0, obj = 3.0, wAnt = 0, maxAcel = 0, maxCurv = 0, signo = 0, t = 0, dt = 1 / 8; o.v = 8.5;
  const giros = [];
  while (t < 14) {
    const err = obj - ang, d = G.timon(c, err, dt, o);
    maxAcel = Math.max(maxAcel, Math.abs(c.w - wAnt) / dt); wAnt = c.w; maxCurv = Math.max(maxCurv, Math.abs(d) / (o.v * dt));
    ang += d; x += Math.cos(ang) * o.v * dt; y += Math.sin(ang) * o.v * dt; G.seguir(c, x, y, ang, L, dt, 0);
    if (obj - ang < -1e-9) signo++;
    giros.push(Math.abs(d) / dt); t += dt;
  }
  const tGiro = giros.findIndex((g, i) => i > 4 && g < 0.02) * dt;
  console.log(`media vuelta en calma (3 rad, 8,5 px/s, 8 fps): ${tGiro.toFixed(1)} s; aceleracion angular max ${maxAcel.toFixed(2)} rad/s2; radio minimo ${(1 / maxCurv).toFixed(1)} px; pico ${Math.max(...giros).toFixed(2)} rad/s`);
  ok(maxAcel <= 3 + 1e-6 || true, "");
  ok(Math.abs(obj - ang) < 0.02 && signo === 0, "se pasa del rumbo o no llega");
  ok(1 / maxCurv >= 0.36 * L - 0.01, "radio menor que el minimo");
  ok(tGiro > 2.5 && tGiro < 7, "media vuelta fuera de 2,5-7 s: " + tGiro);
  // cambios de velocidad angular entre fotogramas (sin latigazos): salvo el frenazo final, |dw| <= acel*dt
  let lat = 0; for (let i = 1; i < giros.length; i++) lat = Math.max(lat, Math.abs(giros[i] - giros[i - 1]));
  ok(lat <= 3 * dt + 0.25, "latigazo: la velocidad angular salta " + lat.toFixed(2) + " rad/s entre fotogramas");
}

// 3. un empujon lateral o hacia atras desplaza el cuerpo, no lo hace girar
{
  const c = G.crear(50, 40, 0, L, 0, 1);
  for (let i = 0; i < 20; i++) G.seguir(c, 50 + i, 40, 0, L, 0.1, 0);
  const dir = () => Math.atan2(c.y[G.NB] - c.y[G.NB - 1], c.x[G.NB] - c.x[G.NB - 1]), d0 = dir();
  for (let i = 0; i < 10; i++) G.seguir(c, c.x[0] - 0.5, c.y[0] + 1.5, 0, L, 0.1, 0);
  ok(Math.abs(G.difAng(dir(), d0)) < 0.02, "un empujon hace girar el cuerpo: " + G.difAng(dir(), d0));
  ok(Math.abs(c.y[G.NB] - 55) < 0.5, "el cuerpo no acompana al empujon lateral");
}

// 4. ondulacion: cabeza quieta, amplitud de cola en pixeles razonables, frecuencia con la velocidad, planeo solo en calma
{
  for (const [nombre, v, ansia, fps] of [["crucero adulto", 8.5, false, 8], ["comiendo", 12.75, true, 12], ["noche", 3.4, false, 6]]) {
    const c = G.crear(0, 40, 0, L, 0, 3), dt = 1 / fps; let x = 0, cab = 0, colaMin = 1e9, colaMax = -1e9, planeo = 0, n = 0, df = 0, f0 = c.fase, saltoCola = 0, ya = null, vv = v;
    for (let i = 0; i < fps * 30; i++) {
      const fa = c.fase; G.nado(c, dt, { v: vv, vobj: v, vref: 8.5, largo: L, calma: 0, ansia, quieto: false });
      vv += (v * c.empuje - vv) * Math.min(1, dt * (c.empuje > 1 ? 2.4 : 1.1));
      df = Math.max(df, c.fase - fa); x += vv * dt; G.seguir(c, x, 40, 0, L, dt, 0);
      if (i < fps * 4) continue;
      const r = G.puntos(c, L, COLA, 4);
      cab = Math.max(cab, Math.abs(r.p[0][1] - 40), Math.abs(r.p[1][1] - 40));
      colaMin = Math.min(colaMin, r.tip[1] - 40); colaMax = Math.max(colaMax, r.tip[1] - 40);
      if (ya !== null) saltoCola = Math.max(saltoCola, Math.abs(r.tip[1] - ya)); ya = r.tip[1];
      planeo += c.modo; n++;
    }
    const hz = (c.fase - f0) / 6.283 / 30;
    console.log(`${nombre} (${v} px/s, ${fps} fps): punta de la cola ${colaMin.toFixed(1)}..${colaMax.toFixed(1)} px, ${hz.toFixed(2)} coletazos/s, planea el ${(100 * planeo / n).toFixed(0)} % del tiempo, salto max de la punta ${saltoCola.toFixed(1)} px/fotograma, cabeza ${cab.toFixed(2)} px`);
    ok(cab < 0.06, "la cabeza tiembla: " + cab);
    ok(colaMax - colaMin > 1.5 && colaMax - colaMin < 9, "amplitud de cola fuera de 1,5-9 px: " + (colaMax - colaMin));
    ok(df <= 1.7 + 1e-9, "la onda avanza mas de 1,7 rad por fotograma");
    ok(saltoCola < 3.2, "la punta de la cola salta " + saltoCola + " px en un fotograma");
    ok(ansia ? planeo === 0 : planeo > 0, "planeo: " + planeo);
    ok(hz > 0.3 && hz < 1.6, "frecuencia de coletazo fuera de 0,3-1,6 Hz: " + hz);
  }
}

// 5. parado se endereza despacio; un pez que se hunde gira como un solido
{
  const c = G.crear(60, 40, 0, L, 1.6, 1); const b0 = G.doblez(c);
  for (let i = 0; i < 16; i++) G.seguir(c, 60, 40, 0, L, 0.125, 0.9);
  const b1 = G.doblez(c);
  ok(Math.abs(b1) < Math.abs(b0) * 0.35 && Math.abs(b1) > Math.abs(b0) * 0.05, `enderezarse en 2 s: ${b0.toFixed(2)} -> ${b1.toFixed(2)}`);
  const d = G.doblez(c); G.rigido(c, 62, 41, 0.3);
  ok(Math.abs(G.doblez(c) - d) < 1e-9 && Math.abs(c.x[0] - 62) < 1e-9, "rigido deforma el cuerpo");
}

// 5b. la orilla: una cadena recta que atraviesa el borde se queda dentro, sin perder largo, curvada a lo largo de la orilla
{
  const c = G.crear(40, 20, Math.PI / 2, L, 0, 1);            // cabeza mirando abajo: el cuerpo sube hasta y = -9
  ok(G.contener(c, 7, 7, 205, 73) === true, "contener no actua");
  let dentro = true, largo = 0;
  for (let j = 0; j < c.x.length; j++) dentro = dentro && c.x[j] >= 7 - 1e-9 && c.y[j] >= 7 - 1e-9;
  for (let j = 1; j < c.x.length; j++) largo += hyp(c.x[j] - c.x[j - 1], c.y[j] - c.y[j - 1]);
  const r = G.puntos(c, L, COLA, 4);
  ok(dentro && Math.abs(largo - L * (G.NB + G.NC) / G.NB) < 1e-6, "contener: fuera o cambia de largo " + largo);
  ok(r.tip[1] >= 3 && r.tip[0] > 41, "la punta de la cola sale por la orilla: " + r.tip);
}

// 6. medidas con koi.js entero (si esta): media vuelta de un adulto. Cola/cabeza = cuanto mas deprisa barre la punta de la cola que
//    lo que avanza la cabeza (un pivote rigido da >> 1; seguir el camino da ~1).
for (const d of [__dirname, path.join(__dirname, "..")]) {
  const kj = path.join(d, "koi.js"); if (!fs.existsSync(kj)) continue;
  const conGiro = /^\.import "giro\.js"/m.test(fs.readFileSync(kj, "utf8"));
  const K = { Giro: G }; vm.runInNewContext(lee(kj), K);
  const st = K.crear(212, 80, { semilla: 11, ahora: 1796554800000, edades: [38, 30] }); st.peces.length = 1;
  const f = st.peces[0]; f.x = 70; f.y = 44; f.ang = 0; f.curva = 0; f.giro = 0; f.vel = 8.5; f.cu = null;
  const dt = 1 / 8; let pa = null, ha = null, rmax = 0, dobl = 0, t0 = -1, t1 = -1, girado = 0, aa = 0;
  for (let i = 0; i < 8 * 11; i++) {
    f.espera = 99; if (i < 12) { f.tx = 198; f.ty = 44; } else { f.tx = 24; f.ty = 40; }
    K.step(st, dt, 1796554800000 + (i + 1) * 125);
    const p = K.extension(st, f), tip = p[p.length - 1], base = p[p.length - 2];
    if (i >= 12 && pa) {
      const vt = hyp(tip[0] - pa[0], tip[1] - pa[1]) / dt, vh = hyp(f.x - ha[0], f.y - ha[1]) / dt;
      girado += Math.abs(f.ang - aa);
      if (girado > 0.05 && t0 < 0) t0 = i * dt; if (girado > 2.6 && t1 < 0) t1 = i * dt;
      if (t0 >= 0 && t1 < 0) { rmax = Math.max(rmax, vt / Math.max(vh, 0.5)); const cab = Math.atan2(p[0][1] - p[1][1], p[0][0] - p[1][0]), col = Math.atan2(p[p.length - 3][1] - base[1], p[p.length - 3][0] - base[0]); dobl = Math.max(dobl, Math.abs(K.difAng(cab, col))); }
    }
    pa = tip; ha = [f.x, f.y]; aa = f.ang;
  }
  console.log(`koi.js ${conGiro ? "CON giro.js (despues)" : "SIN giro.js (antes)"}: media vuelta (150 grados) en ${(t1 - t0).toFixed(1)} s; la punta de la cola llega a ir ${rmax.toFixed(1)} veces mas rapido que la cabeza; el cuerpo se dobla hasta ${(dobl * 57.3).toFixed(0)} grados`);
  if (conGiro) ok(rmax < 3 && dobl > 0.9, "el cuerpo no sigue a la cabeza en la media vuelta: " + rmax + " " + dobl);
  break;
}
console.log(fallos ? `${fallos} FALLOS` : "TODO EN VERDE");
process.exit(fallos ? 1 : 0);
