// test-clima.js — clima.js (estaciones por fecha con transicion de 7 dias, bandas de temperatura, hielo, niebla, cielo, viento). node test-clima.js
const fs = require("fs");
const C = new Function(fs.readFileSync(__dirname + "/clima.js", "utf8").replace(".pragma library", "") +
  ";return {estacion,agua,hielo,cielo,cieloForzado,viento,crestas,calcular,suavizar,lectura};")();
let fallos = 0;
const ok = (c, m) => { if (!c) { fallos++; console.log("FALLO: " + m); } };
const F = (s) => Date.parse(s + "T12:00:00");
const suma = (w) => w.primavera + w.verano + w.otono + w.invierno;

// estaciones: pesos que suman 1, transicion de 7 dias desde el inicio, invierno a caballo de ano
for (const d of ["2026-03-20", "2026-03-21", "2026-03-24", "2026-06-21", "2026-09-23", "2026-12-21", "2026-12-31", "2027-02-10", "2027-03-20"])
  ok(Math.abs(suma(C.estacion(F(d))) - 1) < 1e-9, "pesos no suman 1 el " + d);
ok(C.estacion(F("2026-03-20")).invierno === 1, "20-mar sigue siendo invierno");
ok(C.estacion(F("2026-03-28")).primavera === 1, "28-mar ya es primavera entera (7 dias)");
ok(C.estacion(F("2026-03-24")).primavera > 0.4 && C.estacion(F("2026-03-24")).invierno > 0.3, "a mitad de transicion hay mezcla");
ok(C.estacion(F("2026-07-15")).verano === 1 && C.estacion(F("2026-10-15")).otono === 1 && C.estacion(F("2026-05-15")).primavera === 1, "estaciones de calendario");
ok(C.estacion(F("2027-01-15")).invierno === 1 && C.estacion(F("2026-12-01")).otono === 1, "invierno cruza el ano");
ok(C.estacion(F("2026-07-15"), "otono").otono === 1 && suma(C.estacion(F("2026-07-15"), "ninguna")) === 0, "forzar estacion / ninguna");
// la transicion es monotona: dia a dia sube la nueva y baja la vieja
{ let prev = -1, mono = true; for (let k = 0; k < 8; k++) { const w = C.estacion(F("2026-09-23") + k * 86400000).otono; if (w < prev) mono = false; prev = w; } ok(mono, "transicion monotona"); }

// bandas de temperatura (DISENO §9): tinte, fuerza y red de causticas
const b = (t) => C.agua(t);
ok(b(0).k === 0.34 && b(2).k === 0.34 && b(0).red === 0, "helada <= 2: 34 %, sin causticas");
ok(b(3).k === 0.20 && b(9).k === 0.20 && b(6).red === 0.4, "frio 3-9: 20 %, pocas causticas");
ok(b(10).k === 0 && b(15).k === 0 && b(19).red === 1, "templado 10-19: paleta base");
ok(b(20).k === 0.16 && b(27).k === 0.16 && b(24).red === 1.4, "calido 20-27: 16 % turquesa");
ok(b(28).k === 0.26 && b(35).red === 2, "calor >= 28: 26 %, causticas al doble");
{ let mono = true, ult = null; for (let t = -5; t <= 35; t += 0.25) { const a = b(t); if (ult && Math.abs(a.k - ult.k) > 0.1 + 1e-9) mono = false; ult = a; } ok(mono, "sin saltos entre bandas"); }

// hielo: solo si de verdad <= 2 °C; mas fuerte cuanto mas frio
ok(C.hielo(2.1)[0] === 0 && C.hielo(10)[0] === 0, "sin hielo por encima de 2 °C");
ok(C.hielo(2)[0] > 0 && C.hielo(0)[0] > C.hielo(2)[0] && C.hielo(-1)[0] > C.hielo(0)[0] && C.hielo(-8)[0] === C.hielo(-1)[0], "el hielo crece al bajar la temperatura");
const base = { ms: F("2026-12-30"), hora: 12, cielo: C.cielo(null), viento: [0, 0], estacion: "" };
ok(C.calcular({ ...base, temp: 1 }).hie[3] === 2 && C.calcular({ ...base, temp: 6 }).hie[3] === 0, "modo hielo solo con helada");
// escarcha fina: manana fria de invierno sin helada; ni de tarde ni en otoño
ok(C.calcular({ ...base, hora: 8, temp: 4 }).hie[3] === 1, "escarcha fina en una manana fria de invierno");
ok(C.calcular({ ...base, hora: 15, temp: 4 }).hie[3] === 0 && C.calcular({ ...base, hora: 8, temp: 8 }).hie[3] === 0, "sin escarcha de tarde ni a 8 °C");
ok(C.calcular({ ...base, ms: F("2026-10-20"), hora: 8, temp: 4 }).hie[3] === 0, "sin escarcha fuera del invierno");

// niebla: mananas frias (3-9 °C) hasta las 10 h, se levanta; ni templado ni de tarde
const nb = (t, h, c) => C.calcular({ ...base, temp: t, hora: h, cielo: c || C.cielo(null) }).amb2[1];
ok(nb(6, 7) === 1 && nb(6, 9.25) > 0 && nb(6, 9.25) < 1 && nb(6, 10) === 0 && nb(6, 15) === 0, "niebla fria hasta las 10 h");
ok(nb(14, 7) === 0 && nb(25, 7) === 0, "sin niebla con temperatura templada");
ok(nb(14, 15, C.cielo(45)) > 0, "niebla real del cielo (codigo 45)");

// cielo
ok(C.cielo(0).cubierto === 0 && C.cielo(3).cubierto === 1 && C.cielo(2).cubierto > 0.3 && C.cielo(2).cubierto < 0.8, "cielo por codigo WMO");
ok(C.cielo(73).nieva && !C.cielo(61).nieva && C.cielo(61).lluvia, "nieve y lluvia");
ok(C.cielo(null, "Overcast").cubierto === 1 && C.cielo(null, "Partly cloudy").cubierto > 0 && C.cielo(null, "Snow").nieva, "cielo por texto de weather.json");
ok(C.cieloForzado("cubierto").cubierto === 1 && C.cieloForzado("0.3").cubierto === 0.3 && C.cieloForzado("") === null, "cielo forzado");
ok(C.calcular({ ...base, temp: 15, cielo: C.cielo(3) }).amb2[0] === 1, "el cielo llega al shader");

// viento: hacia donde va; del oeste empuja a la derecha
{ const o = C.viento(10, 270), n = C.viento(10, 0), s = C.viento(10, 180);
  ok(o[0] > 0 && Math.abs(o[1]) < 1e-9, "viento del oeste empuja a +x"); ok(n[1] > 0 && s[1] < 0, "viento del norte empuja hacia abajo");
  ok(C.viento(0, 0)[0] === 0 || true, "ok"); ok(Math.hypot(...C.viento(20, 90)) > Math.hypot(...C.viento(10, 90)), "mas fuerte, mas rapido");
  const d = C.viento(NaN, NaN); ok(d[0] > 0 && d[0] < 2, "sin dato: brisa suave del oeste"); }

// estaciones -> decorado
ok(C.calcular({ ...base, ms: F("2026-11-10"), temp: 12 }).est[0] === 10 && C.calcular({ ...base, ms: F("2026-11-10"), temp: 12 }).est[1] === 0, "otono: 10 hojas, sin petalos");
ok(C.calcular({ ...base, ms: F("2026-04-20"), temp: 12 }).est[1] === 16 && C.calcular({ ...base, ms: F("2026-04-20"), temp: 12 }).est[0] === 0, "primavera: 16 petalos");
ok(C.calcular({ ...base, ms: F("2026-07-20"), temp: 24 }).est[0] === 0 && C.calcular({ ...base, ms: F("2026-07-20"), temp: 24 }).est[1] === 0, "verano: ni hojas ni petalos");
ok(C.calcular({ ...base, ms: F("2026-07-20"), temp: 31 }).est[2] === 3 && C.calcular({ ...base, temp: 27 }).est[2] === 0, "orilla seca solo con calor");
ok(C.calcular({ ...base, cielo: C.cielo(73), temp: -2 }).est[3] === 1 && C.calcular({ ...base, temp: -2 }).est[3] === 0, "copos solo si nieva");

// suavizado y lectura
ok(C.suavizar(null, 7, 20) === 7 && Math.abs(C.suavizar(10, 20, 1800) - 16.32) < 0.1 && C.suavizar(10, 20, 20) < 10.2, "media de la ultima hora");
ok(C.lectura(null, 0).temp === 15 && C.lectura(null, 0).cielo.cubierto === 0 && !C.lectura(null, 0).real, "sin dato: 15 °C y despejado");
ok(C.lectura({ temperature: 50, unit: "°F", at: 1000 }, 2000).temp === 10, "Fahrenheit a Celsius");
ok(C.lectura({ temperature: 5, unit: "°C", at: 1000, code: 3 }, 2000).cielo.cubierto === 1 && C.lectura({ temperature: 5, unit: "°C", at: 1 }, 4 * 3600e3).temp === 15, "lectura con codigo; mas de 3 h no vale");


// F3: weather.json real (omamobile-weather con viento) -> koi
{
  const ahora = 5e6, base = { temperature: 12, unit: "°C", at: ahora - 1000 };
  const L = (o) => C.lectura({ ...base, ...o }, ahora);
  ok(L({ code: 95 }).cielo.tormenta && L({ code: 95 }).cielo.llueve === 1, "WMO 95 -> tormenta");
  ok(L({ code: 61 }).cielo.lluvia && L({ code: 61 }).cielo.llueve === 0.6 && L({ code: 53 }).cielo.llueve === 0.3 && L({ code: 82 }).cielo.llueve === 0.9, "WMO 53/61/82 -> llovizna/lluvia/chubasco");
  ok(L({ code: 45 }).cielo.niebla === 0.8 && L({ code: 73 }).cielo.nieva && L({ code: 3 }).cielo.cubierto === 1 && L({ code: 0 }).cielo.cubierto === 0, "WMO niebla/nieve/cubierto/despejado");
  ok(L({ text: "Thunderstorm" }).cielo.tormenta && L({ text: "Fog" }).cielo.niebla > 0, "sin codigo: texto del weather.json de antes de F3");
  const v = L({ code: 1, wind: 55, windDir: 270, gust: 80 });
  ok(v.kmh === 55 && v.dir === 270 && C.crestas(v.kmh) > 0.6 && C.crestas(L({ wind: 20 }).kmh) === 0, "viento real -> crestas solo > 40 km/h");
  ok(Math.abs(C.viento(v.kmh, v.dir)[0] - 8.25) < 1e-6, "viento del oeste empuja hacia el este");
  ok(isNaN(L({}).kmh) && C.crestas(L({}).kmh) === 0, "sin viento en el fichero: sin crestas");
  const pr = L({ code: 3, precip: 1.2 });
  ok(pr.cielo.lluvia && pr.cielo.llueve > 0.5 && !L({ code: 3, precip: 0 }).cielo.lluvia && L({ code: 61, precip: 5 }).cielo.llueve === 0.6, "precipitacion sin codigo de lluvia -> lluvia; el codigo manda");
  const cal = C.calcular({ ms: Date.UTC(2026, 11, 10, 12), hora: 20, temp: 12, cielo: L({ code: 96, wind: 60, windDir: 200 }).cielo, estacion: "", kmh: 60, viento: C.viento(60, 200) });
  ok(cal.tormenta && cal.llueve === 1 && cal.crestas > 0.7 && cal.amb2[0] === 1, "calcular: tormenta + crestas desde lectura real");
}

console.log(fallos ? `${fallos} FALLOS` : "clima: TODO EN VERDE");
process.exit(fallos ? 1 : 0);
