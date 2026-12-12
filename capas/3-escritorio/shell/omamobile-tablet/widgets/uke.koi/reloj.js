.pragma library
// reloj.js — repintar solo cuando cambie algo VISIBLE (propuesta de optimizacion, sin dependencias; vale en QML y en node).
//   var r = Reloj.nuevo(1)                     // rejilla de cuantizacion en pixeles de arte (1 = pixel de arte, 0.5 = actual)
//   if (Reloj.cambia(r, u)) { ...reasignar uniformes... }   // u = Koi.uniformes(st, wt, wn)
// cambia() cuantiza u y lo compara con lo ultimo PINTADO (no con el fotograma anterior: asi un pez lento acumula hasta cruzar la rejilla).
// Devuelve las claves cuantizadas que cambiaron en r.dif (para reasignar solo esas).

function q(v, g) { return Math.round(v / g) * g; }

// cuantiza un vec4 segun el nombre de la uniforme
function cuantiza(k, a, g) {
  if (/^f\d[ab]$/.test(k)) return [q(a[0], g), q(a[1], g), q(a[2], g), q(a[3], g)];      // espina: cabeza y 3 puntos de cuerpo (el 5.o va en d)
  if (/^f\d[c]$/.test(k)) return [q(a[0], 0.5), q(a[1], 0.25), q(a[2], 0.5), q(a[3], 0.05)];  // largo, ancho, cola, z (casi constantes)
  if (/^f\d[d]$/.test(k)) return [q(a[0], g), q(a[1], g), q(a[2], 0.05), a[3]];            // base de la cola (5.o punto), angulo de la aleta, etapa+variedad
  if (/^f\d[e]$/.test(k)) return [q(a[0], 0.05), q(a[1], 0.05), a[2], q(a[3], 0.05)];    // apagado, ojo, semilla, tumbado
  if (/^al\d$/.test(k)) return [q(a[0], g), q(a[1], g), q(a[2], Math.PI / 8), Math.floor(a[3])];  // alevin: angulo a 16 pasos, fase a pasos enteros
  if (/^(pi|bu|luna|lily|egg)\d?$/.test(k)) return [q(a[0], g), q(a[1], g), q(a[2], 0.5), q(a[3], 0.5)];
  if (/^lo\d$|^bri\d$|^hun$/.test(k)) return [q(a[0], g), q(a[1], g), q(a[2], 0.05), a[3]];
  if (/^on\d$/.test(k)) return [q(a[0], g), q(a[1], g), a[2], q(a[3], 0.05)];              // radio ya es entero; alfa a 0,05
  if (k === "mom") return [q(a[0], 0.01), q(a[1], 0.01), q(a[2], 0.01), a[3]];             // mezcla dia/tarde/noche: cambia solo al amanecer/atardecer
  return a.slice();
}
function nuevo(g) { return { g: g || 1, ult: {}, dif: [], pintados: 0, saltados: 0 }; }

// true si hay que pintar. Actualiza r.ult solo con lo que cambio.
function cambia(r, u, tiempoPasos) {
  var dif = [], k, c, p, i;
  for (k in u) {
    c = cuantiza(k, u[k], r.g); p = r.ult[k];
    if (!p || p[0] !== c[0] || p[1] !== c[1] || p[2] !== c[2] || p[3] !== c[3]) { dif.push(k); r.ult[k] = c; }
  }
  if (tiempoPasos !== undefined && r.tiempo !== tiempoPasos) { dif.push("time"); r.tiempo = tiempoPasos; }   // pasos del agua (4/s)
  r.dif = dif;
  if (dif.length) r.pintados++; else r.saltados++;
  return dif.length > 0;
}

// proximo instante en que el agua cambia de paso (para dormir un Timer largo cuando nada se mueve): ms hasta el siguiente multiplo de 250 ms de reloj
function msHastaPaso(reloj) { return Math.max(1, Math.ceil((Math.floor(reloj * 4) + 1) / 4 * 1000 - reloj * 1000)); }

// ---- calendario de fps adaptativos (lo usa Widget.qml en cada fotograma) ----------------------------------------------------------
// Decision del dueno (6-dic 13:2x): no bajar de 8 fps a la vista en calma de dia; 12 al tocar/comer; ~6 de noche; la siesta (2 fps tras
// 90 s sin tocar el inicio) existe pero va APAGADA por defecto (settings.siesta: true para probarla). El ahorro viene de la subsuperficie.
// c = { cfg: fps de dia en calma (settings.fps, 8), noche: bool, fpsNoche (6), fpsToque (12), granos: n de granos, onda: edad (s) de la
//       onda mas reciente o -1, hundiendo, cortejo: bool, corto: bool (T2: salto de la rana, fantasma, fugaz, piedrecita, burbuja), siesta: bool, ocio: s desde el ultimo toque en el inicio (o en el estanque) }
// Devuelve { fps, paso } (paso = cuanto dura un paso del agua: 0,25 s normal, 0,5 s en siesta).
// fps validos: dividen 120 Hz (8 no divide 60 Hz: con bateria la pantalla puede ir a 60 Hz y 8 fps salen a 7-8 vsyncs alternos).
// F7: tambien 5 (120/5 = 24 y 60/5 = 12 vsyncs: divide las dos frecuencias); es el de noche si se pide fpsNoche 5
var FPS_OK = [2, 4, 5, 6, 8, 10, 12], SIESTA_S = 90, ONDA_S = 1.5;
function abajo(f) { var r = FPS_OK[0]; for (var i = 0; i < FPS_OK.length; i++) if (FPS_OK[i] <= f) r = FPS_OK[i]; return r; }
function plan(c) {
  var toque = abajo(c.fpsToque || 12);
  if (c.hundiendo) return { fps: toque, paso: 0.25 };                                  // anillo y burbujas del hundimiento
  if (c.siesta && c.ocio >= SIESTA_S) return { fps: 2, paso: 0.5 };                   // siesta (opcional): nadie toca el inicio
  if ((c.onda >= 0 && c.onda < ONDA_S) || c.granos > 0 || c.cortejo || c.corto) return { fps: toque, paso: 0.25 };   // tocar / comer / cortejo
  return { fps: abajo(c.noche ? (c.fpsNoche || 6) : (c.cfg || 8)), paso: 0.25 };
}
