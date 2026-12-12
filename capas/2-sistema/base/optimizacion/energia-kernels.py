#!/usr/bin/env python3
"""Compara el consumo de dos kernels con el registro de 60 s de uke-bateria-log (H4 de la fila #678: ¿v8c gasta menos que v8b?).

El CSV no guarda la version del kernel: los tramos se separan por hora (instantes de flasheo del ledger). Solo cuentan filas en
descarga real (estado Discharging y w > 0), y se comparan a IGUAL brillo y Hz (cubos), que es lo que domina el consumo; si un cubo
no tiene datos de los dos kernels, no compara. Las suspensiones salen de suspensiones.csv (mW_aprox), con el mismo reparto por hora.

Uso:  energia-kernels.py DIR_CON_CSV [--corte "2026-10-24 02:54"] [--desde "2026-10-23 18:55"] [--min-filas 10]
      DIR_CON_CSV = copia de /var/log/uke-bateria/ (AAAA-MM-DD.csv[.gz] y suspensiones.csv). Solo lectura.
"""
import argparse, csv, glob, gzip, os, statistics, sys, time


def epoch(s):
    return time.mktime(time.strptime(s, "%Y-%m-%d %H:%M"))          # hora local de la maquina que lo ejecuta (Europe/Madrid)


def filas(d):
    for f in sorted(glob.glob(os.path.join(d, "20??-??-??.csv*"))):
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt") as fh:
            yield from csv.DictReader(fh)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--desde", default="2026-10-23 18:55", help="inicio del kernel A (v8b, ledger #677)")
    ap.add_argument("--corte", default="2026-10-24 02:54", help="inicio del kernel B (v8c, ledger #678)")
    ap.add_argument("--min-filas", type=int, default=10)
    a = ap.parse_args()
    t0, t1 = epoch(a.desde), epoch(a.corte)
    cubos = {}
    for r in filas(a.dir):
        ts, w, b, hz = num(r.get("ts")), num(r.get("w")), num(r.get("brillo_pct")), num(r.get("hz"))
        if ts is None or w is None or r.get("estado") != "Discharging" or w <= 0 or r.get("event") == "resume":
            continue                                               # la fila de reanudacion arrastra la suspension
        k = "A" if t0 <= ts < t1 else "B" if ts >= t1 else None
        if k is None:
            continue
        cubo = ("pantalla-off" if not b else "brillo %d-%d" % (int(b // 20) * 20, int(b // 20) * 20 + 19), "%.0f Hz" % hz if hz else "?")
        cubos.setdefault(cubo, {"A": [], "B": []})[k].append(w)
    print("A = %s .. %s (v8b)   B = desde %s (v8c)   solo Discharging, sin filas de reanudacion" % (a.desde, a.corte, a.corte))
    print("%-22s %-8s %6s %8s %6s %8s %9s" % ("cubo", "Hz", "n A", "W med A", "n B", "W med B", "B-A (W)"))
    pond = []
    for (c, hz), v in sorted(cubos.items()):
        nA, nB = len(v["A"]), len(v["B"])
        mA = statistics.median(v["A"]) if nA else None
        mB = statistics.median(v["B"]) if nB else None
        d = (mB - mA) if (nA >= a.min_filas and nB >= a.min_filas) else None
        if d is not None:
            pond.append((d, min(nA, nB)))
        f = lambda x: "%.3f" % x if x is not None else "-"
        print("%-22s %-8s %6d %8s %6d %8s %9s" % (c, hz, nA, f(mA), nB, f(mB), f(d) + ("" if d is not None else " (pocos datos)")))
    if pond:
        tot = sum(n for _, n in pond)
        print("\nDiferencia ponderada B-A: %+.3f W (en %d cubos comparables). Negativo = v8c gasta menos." % (
            sum(d * n for d, n in pond) / tot, len(pond)))
    else:
        print("\nSin cubos comparables (hace falta uso desenchufado con los dos kernels y >= %d filas por cubo)." % a.min_filas)
    sp = os.path.join(a.dir, "suspensiones.csv")
    if os.path.exists(sp):
        s = {"A": [], "B": []}
        with open(sp) as fh:
            for r in csv.DictReader(fh):
                ts, mw, ss = num(r.get("ts_pre")), num(r.get("mW_aprox")), num(r.get("susp_s"))
                if ts is None or mw is None or not ss or ss < 600 or r.get("estado_pre") != "Discharging":
                    continue                                       # solo suspensiones de >= 10 min sin cable
                k = "A" if t0 <= ts < t1 else "B" if ts >= t1 else None
                if k:
                    s[k].append(mw)
        f = lambda v: "n=%d mediana %.0f mW" % (len(v), statistics.median(v)) if v else "n=0"
        print("Suspension (>=10 min, sin cable): A %s | B %s" % (f(s["A"]), f(s["B"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
