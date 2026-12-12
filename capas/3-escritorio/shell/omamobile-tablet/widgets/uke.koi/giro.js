.pragma library
// giro.js — como se mueve el cuerpo de un koi (uke.koi). Puro: sin QML y sin azar externo; se prueba con `node test-giro.js`.
// Unidades: pixeles de arte y segundos. Angulos en radianes, como koi.js (x a la derecha, y hacia abajo).
//
// Tres piezas, las tres por pez y guardadas en un mismo objeto `c` (c = crear(...)):
//   1. cuerpo  — una cadena de nodos que SIGUE EL CAMINO de la cabeza («follow the leader» remuestreado por distancia): cada nodo pasa
//                por donde paso la cabeza. El cuerpo se curva en C con la trayectoria; no gira rigido alrededor de la cabeza.
//                seguir(c, x, y, ang, largo, dt, suelta) · contener(c, x0, y0, x1, y1) · rigido(c, x, y, ang) · doblez(c)
//   2. timon   — el giro de la cabeza: velocidad angular con aceleracion limitada (entra y sale suave del giro), curvatura limitada por
//                lo que el cuerpo puede doblarse (un «latigazo» corto de cabeza y luego el giro sostenido) y nunca gira parado.
//                timon(c, err, dt, o) -> incremento de angulo
//   3. nado    — coletazos y planeo: la cola bate 2-4 veces, el pez planea, vuelve a batir. La frecuencia va con la velocidad y la
//                amplitud con el esfuerzo. nado(c, dt, o) (deja c.fase, c.brio, c.empuje)
// Para dibujar: puntos(c, largo, cola, n) -> { p: n+1 puntos de espina (u = i/n), ca: angulo de la aleta caudal, tip: su punta }.

var NB = 12;            // tramos de cadena en el cuerpo (cabeza -> base de la cola)
var NC = 4;             // tramos de mas por detras: por ahi pasa la aleta caudal
var CUELLO = 0.55;      // rad: lo mas que el primer tramo se aparta del rumbo de la cabeza
var MAXJ = 0.42;        // rad: doblez maximo por articulacion (radio minimo del cuerpo ~ 0,2 largos)
var K_ONDA = 4.6;       // rad de fase de la onda a lo largo del cuerpo (~0,7 ondas entre cabeza y cola)
var U0 = 0.24;          // por delante de aqui el cuerpo no ondula (cabeza quieta: ojos y morro no tiemblan)
var AMP = 0.10;         // amplitud de la base de la cola a pleno esfuerzo, en largos de cuerpo (22 px -> 2,2 px)
var U_ALETA = 0.55;     // la direccion de la aleta se toma a esta fraccion de su largo por detras de la base

function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
function difAng(a, b) {   // F7: atajo sin `%` cuando ya esta en [-pi, pi] (el caso de casi todas las llamadas; mismo resultado)
  var d = a - b; if (d <= Math.PI && d >= -Math.PI) return d;
  d = d % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d;
}
function azar(c) { c.k++; var x = Math.sin(c.k * 12.9898 + c.sem * 78.233) * 43758.5453; return x - Math.floor(x); }

// cadena recta (o en arco, si curva != 0: doblez total del cuerpo en rad, con el signo de koi.js G1) por detras de la cabeza
function crear(x, y, ang, largo, curva, semilla) {
  var c = { x: [x], y: [y], h: largo / NB, ax: x, ay: y, aang: ang, w: 0, fase: 0, brio: 0.5, empuje: 1, modo: 0, cnt: 9, tm: 0,
            k: 0, sem: (semilla || 1) % 97 };
  var a = ang + Math.PI, n = NB + NC, px = x, py = y;
  for (var j = 1; j <= n; j++) {
    if (j <= NB) a += (curva || 0) / NB;
    px += Math.cos(a) * c.h; py += Math.sin(a) * c.h;
    c.x.push(px); c.y.push(py);
  }
  return c;
}

// La cabeza esta ahora en (x, y) mirando a `ang`: el cuerpo avanza por su propio rastro.
// suelta (1/s): cuanto se endereza el cuerpo (0 = sigue el camino exacto; se usa > 0 cuando el pez va despacio o parado).
function seguir(c, x, y, ang, largo, dt, suelta) {
  var n = c.x.length, h = largo / NB, ox = c.x, oy = c.y, nx = [x], ny = [y];
  var ax = x, ay = y, k = 0, falta = h, dx, dy, l, m;
  // solo lo que la cabeza AVANZA hacia donde mira hace que el cuerpo la siga; un empujon de lado o hacia atras (otro pez, la orilla)
  // desplaza el cuerpo entero sin girarlo
  dx = x - ox[0]; dy = y - oy[0];
  var ca = Math.cos(ang), sa = Math.sin(ang), av = Math.max(0, dx * ca + dy * sa), rx = dx - av * ca, ry = dy - av * sa;
  if (rx * rx + ry * ry > 1e-12) { ox = ox.slice(); oy = oy.slice(); for (m = 0; m < n; m++) { ox[m] += rx; oy[m] += ry; } }
  while (nx.length < n) {
    if (k < n) {
      dx = ox[k] - ax; dy = oy[k] - ay; l = Math.sqrt(dx * dx + dy * dy);
      if (l >= falta && l > 1e-9) { ax += dx / l * falta; ay += dy / l * falta; nx.push(ax); ny.push(ay); falta = h; }
      else { falta -= l; ax = ox[k]; ay = oy[k]; k++; }
    } else {                                   // el rastro se acabo (el pez crecio): se prolonga recto
      m = nx.length - 1;
      if (m >= 1) { dx = nx[m] - nx[m - 1]; dy = ny[m] - ny[m - 1]; } else { dx = -Math.cos(ang); dy = -Math.sin(ang); }
      l = Math.sqrt(dx * dx + dy * dy) || 1;
      ax += dx / l * falta; ay += dy / l * falta; nx.push(ax); ny.push(ay); falta = h;
    }
  }
  // articulaciones: el doblez de cada una se conserva (el cuerpo sigue el camino), se limita (cuello y doblez maximo: el cuerpo nunca
  // se quiebra) y, si `suelta` > 0, se va deshaciendo (el pez parado se endereza)
  var r = suelta > 0 ? Math.exp(-dt * suelta) : 1, prev = ang + Math.PI, acum = prev, a, rel, j, an = [];
  for (j = 1; j < n; j++) an.push(Math.atan2(ny[j] - ny[j - 1], nx[j] - nx[j - 1]));
  for (j = 1; j < n; j++) {
    a = an[j - 1]; rel = difAng(a, prev); prev = a;
    rel = j === 1 ? clamp(rel, -CUELLO, CUELLO) : clamp(rel * r, -MAXJ, MAXJ);
    acum += rel;
    nx[j] = nx[j - 1] + Math.cos(acum) * h; ny[j] = ny[j - 1] + Math.sin(acum) * h;
  }
  c.x = nx; c.y = ny; c.h = h; c.ax = x; c.ay = y; c.aang = ang;
}

// El pez no nada (se hunde): el cuerpo acompana a la cabeza como un solido.
function rigido(c, x, y, ang) {
  var da = difAng(ang, c.aang), co = Math.cos(da), si = Math.sin(da), n = c.x.length, dx, dy;
  for (var j = 0; j < n; j++) {
    dx = c.x[j] - c.ax; dy = c.y[j] - c.ay;
    c.x[j] = x + dx * co - dy * si; c.y[j] = y + dx * si + dy * co;
  }
  c.ax = x; c.ay = y; c.aang = ang; c.w = 0;
}

// La orilla: ningun nodo sale del rectangulo. El tramo que saldria resbala a lo largo del borde conservando su largo: la cola se
// arrima a la orilla y se curva a lo largo de ella en vez de atravesarla. Devuelve true si tuvo que tocar algo.
function contener(c, x0, y0, x1, y1) {
  var n = c.x.length, h = c.h, toco = false, sx = 1, sy = 1, j, px, py, dx, dy, l, x, y, w, d, r, ax = c.x[0], ay = c.y[0], bx, by;
  for (j = 1; j < n; j++) {
    bx = c.x[j]; by = c.y[j]; dx = bx - ax; dy = by - ay; ax = bx; ay = by;        // direccion del tramo tal como estaba
    px = c.x[j - 1]; py = c.y[j - 1]; l = Math.sqrt(dx * dx + dy * dy);
    if (l < 1e-9) { dx = sx * h; dy = 0; } else { dx *= h / l; dy *= h / l; }
    x = px + dx; y = py + dy;
    if (y < y0 || y > y1) {
      w = y < y0 ? y0 : y1; d = w - py; r = h * h - d * d;
      x = px + (dx > 1e-6 ? 1 : (dx < -1e-6 ? -1 : sx)) * (r > 0 ? Math.sqrt(r) : 0); y = w; toco = true;
    }
    if (x < x0 || x > x1) {
      w = x < x0 ? x0 : x1; d = w - px; r = h * h - d * d;
      y = clamp(py + (y - py > 1e-6 ? 1 : (y - py < -1e-6 ? -1 : sy)) * (r > 0 ? Math.sqrt(r) : 0), y0, y1); x = w; toco = true;
    }
    if (x - px > 1e-6) sx = 1; else if (x - px < -1e-6) sx = -1;
    if (y - py > 1e-6) sy = 1; else if (y - py < -1e-6) sy = -1;
    c.x[j] = x; c.y[j] = y;
  }
  return toco;
}

// el pez cambio de tamano sin nadar (la demo lo pone a tamano completo): la cadena se escala desde la cabeza
function ajustarLargo(c, largo) {
  var h = largo / NB, k = h / c.h, j;
  if (Math.abs(k - 1) < 1e-3) return;
  for (j = 1; j < c.x.length; j++) { c.x[j] = c.x[0] + (c.x[j] - c.x[0]) * k; c.y[j] = c.y[0] + (c.y[j] - c.y[0]) * k; }
  c.h = h;
}

function trasladar(c, dx, dy) { for (var j = 0; j < c.x.length; j++) { c.x[j] += dx; c.y[j] += dy; } c.ax += dx; c.ay += dy; }

// doblez total del cuerpo (rad): direccion del ultimo tramo del cuerpo menos la del primero. Un pez que viene girando a + (ang crece)
// tiene doblez negativo (la cola queda donde estuvo la cabeza).
function doblez(c) {
  var a0 = Math.atan2(c.y[1] - c.y[0], c.x[1] - c.x[0]), tot = 0, prev = a0, a;
  for (var j = 2; j <= NB; j++) { a = Math.atan2(c.y[j] - c.y[j - 1], c.x[j] - c.x[j - 1]); tot += difAng(a, prev); prev = a; }
  return tot;
}

// Giro de la cabeza. err = angulo que falta hasta el rumbo deseado (con signo).
// o: v (px/s), largo (px), wtope (rad/s, el de la etapa), rmin (radio minimo del latigazo, en largos), bmax (doblez sostenido maximo, rad),
//    acel (rad/s2), kp (1/s). Devuelve el incremento de angulo de este paso.
function timon(c, err, dt, o) {
  var s = err >= 0 ? 1 : -1, ae = Math.abs(err);
  var ksos = o.bmax / o.largo, kmax = 1 / (o.rmin * o.largo);
  var usado = Math.max(0, -doblez(c) * s);                                  // doblez ya gastado hacia ese lado
  var kap = ksos + (kmax - ksos) * clamp((o.bmax - usado) / (0.6 * o.bmax), 0, 1);
  var wmax = Math.min(o.wtope, o.v * kap);
  var wobj = s * Math.min(wmax, ae * (o.kp || 2.5), 0.9 * Math.sqrt(2 * o.acel * ae));
  c.w += clamp(wobj - c.w, -o.acel * dt, o.acel * dt);
  c.w = clamp(c.w, -wmax, wmax);
  var d = c.w * dt;
  if (d * s > ae) { d = err; c.w = 0; }                                    // no se pasa del rumbo
  return d;
}

// Coletazos y planeo.
// o: v, vobj (velocidad que quiere), vref (velocidad de crucero de su etapa), largo, calma (0 normal .. 1 noche/viejo: planea mas),
//    ansia (true: come o corteja, no planea), quieto (true: quiere estar parado)
function nado(c, dt, o) {
  var Us = o.v / Math.max(1, o.largo);                                      // largos de cuerpo por segundo
  var hz = 0.42 + 0.9 * Us, obj;
  if (o.quieto) { c.modo = 0; c.cnt = 6.28 * 2; c.empuje = 1; obj = 0.10; }
  else if (c.modo === 1) {                                                  // planeo
    c.tm -= dt; c.empuje = 0.60; obj = 0.10;
    if (c.tm <= 0 || o.ansia || o.v < 0.45 * o.vref) { c.modo = 0; c.cnt = 6.283 * (2 + Math.floor(azar(c) * 2.99)); }
  } else {                                                                  // batir
    c.empuje = o.ansia ? 1 : 1.12;
    obj = 0.55 + 0.45 * clamp((o.vobj * 1.12 - o.v) / (0.35 * Math.max(1, o.vref)), 0, 1);
    if (o.ansia) obj = Math.max(obj, 0.8);
    if (c.cnt <= 0 && !o.ansia && o.v > 0.8 * o.vobj) { c.modo = 1; c.tm = (0.7 + 0.9 * azar(c)) * (1 + 0.8 * (o.calma || 0)); }
  }
  c.brio += (obj - c.brio) * Math.min(1, dt * 5);
  var df = Math.min(1.7, dt * 6.283 * hz * clamp(0.25 + 1.4 * c.brio, 0.25, 1));   // tope: nunca mas de ~1/4 de ciclo por fotograma
  c.fase += df; if (c.modo === 0) c.cnt -= df;
  if (c.fase > 6283) c.fase -= 6283.185307179586;
}

function env(u) { return u <= U0 ? 0 : Math.pow((u - U0) / (1 - U0), 1.5); }

// punto de la cadena a la distancia s (en tramos, fraccionaria) con su normal
function enCadena(c, s) {
  var n = c.x.length - 1, i = Math.floor(s); if (i >= n) i = n - 1; if (i < 0) i = 0;
  var t = s - i, x = c.x[i] + (c.x[i + 1] - c.x[i]) * t, y = c.y[i] + (c.y[i + 1] - c.y[i]) * t;
  var i0 = Math.max(0, Math.round(s) - 1), i1 = Math.min(n, i0 + 2);
  var tx = c.x[i1] - c.x[i0], ty = c.y[i1] - c.y[i0], l = Math.sqrt(tx * tx + ty * ty) || 1;
  return [x, y, -ty / l, tx / l];
}

// n+1 puntos de espina con la ondulacion puesta, y la aleta. amp (0..1) escala la ondulacion (0 = cuerpo liso).
function puntos(c, largo, cola, n, amp) {
  var A = largo * AMP * (0.22 + 0.78 * c.brio) * (amp === undefined ? 1 : amp), p = [], i, u, q, o;
  for (i = 0; i <= n; i++) {
    u = i / n; q = enCadena(c, u * NB);
    o = A * env(u) * Math.sin(c.fase - K_ONDA * u);
    p.push([q[0] + q[2] * o, q[1] + q[3] * o]);
  }
  var ua = 1 + U_ALETA * cola / Math.max(1, largo);
  q = enCadena(c, Math.min(ua * NB, NB + NC));
  o = A * env(ua) * Math.sin(c.fase - K_ONDA * ua);
  var fx = q[0] + q[2] * o - p[n][0], fy = q[1] + q[3] * o - p[n][1], l = Math.sqrt(fx * fx + fy * fy) || 1;
  return { p: p, ca: Math.atan2(fy, fx), tip: [p[n][0] + fx / l * cola, p[n][1] + fy / l * cola] };
}
