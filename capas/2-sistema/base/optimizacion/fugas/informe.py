#!/usr/bin/env python3
"""Informe de fugas a partir de los CSV de uke-fugas: por (arranque, pid) con >= N muestras, pendiente de Pss_Anon en MiB por hora
DESPIERTA (minimos cuadrados sobre uptime menos el tiempo suspendido no se conoce: se usa el reloj de pared solo entre muestras
consecutivas separadas <= 15 min, es decir, tramos despiertos). Uso: informe.py DIR [--min-muestras 12] [--top 15]"""
import argparse, csv, glob, gzip, os, sys


def filas(d):
    for f in sorted(glob.glob(os.path.join(d, "20??-??-??.csv*"))):
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt") as fh:
            yield from csv.DictReader(fh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--min-muestras", type=int, default=12)
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    series = {}
    for r in filas(a.dir):
        try:
            series.setdefault((r["boot"], r["pid"], r["comm"]), []).append((int(r["ts"]), int(r["pss_anon_kib"]), int(r["pss_kib"])))
        except (KeyError, ValueError):
            continue
    res = []
    for (boot, pid, comm), s in series.items():
        s.sort()
        if len(s) < a.min_muestras:
            continue
        # tiempo despierto acumulado: solo huecos <= 15 min entre muestras (el timer es de 10 min de tablet despierta)
        t, xs, ys = 0.0, [0.0], [s[0][1] / 1024.0]
        for (t0, _, _), (t1, an, _) in zip(s, s[1:]):
            t += min(t1 - t0, 900) / 3600.0 if t1 - t0 <= 900 else 600 / 3600.0
            xs.append(t); ys.append(an / 1024.0)
        n = len(xs); mx, my = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0
        res.append((slope, comm, pid, boot, n, xs[-1], ys[0], ys[-1], s[-1][2] / 1024.0))
    res.sort(reverse=True)
    print("%-8s %-16s %7s %-8s %4s %7s %9s %9s %8s" % ("MiB/h", "comm", "pid", "boot", "n", "h_desp", "anon_ini", "anon_fin", "pss_fin"))
    for r in res[:a.top]:
        print("%+8.2f %-16s %7s %-8s %4d %7.1f %9.1f %9.1f %8.1f" % r)
    if not res:
        print("sin series con >= %d muestras todavia" % a.min_muestras)
    return 0


if __name__ == "__main__":
    sys.exit(main())
