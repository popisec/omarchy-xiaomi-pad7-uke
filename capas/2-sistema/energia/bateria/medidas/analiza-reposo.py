#!/usr/bin/env python3
# analiza-reposo.py DIR [desde AAAA-MM-DD] [--panel FICHERO] — SE EJECUTA EN EL PC sobre una copia de /var/log/uke-bateria. 27-oct-2026.
# Lee los CSV de uke-bateria-log (.csv y .csv.gz) y saca:
#   1) por estado (Charging/Discharging/...) y pantalla (on/off): filas, W medio, CPU %, IRQ/s, y los procesos e IRQ
#      que más pesan (media de % de un núcleo sobre TODAS las filas del grupo; un proceso fuera del top5 cuenta 0,
#      así que es una cota inferior).
#   2) cada suspensión (fila event=resume): duración, estado y consumo por delta de charge_counter entre la fila
#      anterior y la de reanudación (solo fiable si estaba Discharging en las dos y la suspensión dura >= 10 min).
# Pantalla: la columna hz NO sirve (sigue en 60 con DPMS off; comprobado 27-oct 10:12–10:39). Con --panel se usa un volcado
# del journal de la tablet:  journalctl -b <n> -o short-unix | grep 'Executing .*dpms' > panel.txt
# (las órdenes de hypridle «action = "off"/"on"»). Límites: con cafeína, `uke-suspender --sin-cafeina` registra la orden de
# apagar pero no la ejecuta; por eso una fila «off» con el táctil sondeando se cuenta como «on» (ver pantalla(); 15:52–16:52
# del 27-oct: orden registrada, táctil a 67/s y ~2,0 W). No ve un DPMS lanzado a mano. Las líneas «uke-touchd: panel: listo» NO
# siguen al DPMS (solo a reinicios del DSI; comprobado 27-oct). Sin --panel, «off» solo es brillo 0 o hz vacío.
import csv, glob, gzip, os, sys, time
from collections import defaultdict
args = sys.argv[1:]; panel = []
if "--panel" in args:
    i = args.index("--panel"); pf = args[i + 1]; del args[i:i + 2]
    for ln in open(pf, errors="replace"):
        if "dpms" in ln and "action" in ln:
            try: panel.append((float(ln.split()[0]), '"on"' in ln))
            except ValueError: pass
    panel.sort()
d = args[0]; desde = args[1] if len(args) > 1 else "0000"
fs = sorted(f for f in glob.glob(d + "/????-??-??.csv*") if os.path.basename(f)[:10] >= desde)
rows = []
for f in fs:
    op = gzip.open if f.endswith(".gz") else open
    with op(f, "rt") as h: txt = h.read().replace("\0", "")   # apagados sucios dejan bloques de NUL
    for r in csv.DictReader(txt.splitlines()):
        try: float(r["ts"]); rows.append(r)
        except (TypeError, ValueError): pass
rows.sort(key=lambda r: float(r["ts"]))
if panel:   # cada arranque empieza con la pantalla encendida (si no, el estado del arranque anterior se arrastra)
    panel = sorted(panel + [(float(r["ts"]) - 0.5, True) for r in rows if r["event"] == "start"])
fl = lambda x, v=0.0: float(x) if x not in ("", None) else v
import bisect
def pantalla(r):
    if panel:
        i = bisect.bisect_right(panel, (fl(r["ts"]), True)) - 1
        if i >= 0 and not panel[i][1]:
            # la orden de apagar pudo no ejecutarse (cafeína): si uke-touchd sigue sondeando, el panel vive. Señales (top_irq solo
            # guarda 3): IRQ 54 uke-touch > 30/s, 312 gpi-dma (SPI del táctil) > 60/s o python3 (uke-touchd) > 2,5 % de un núcleo
            q, c = parse(r["top_irq"]), parse(r["top_cpu"])
            vivo = q.get("54 Edge uke-touch", 0) > 30 or q.get("312 Level gpi-dma", 0) > 60 or c.get("python3", 0) > 2.5
            return "on" if vivo else "off"
        if i >= 0: return "on"
    return "off" if fl(r["brillo_pct"]) == 0 or r["hz"] == "" else "on"
def parse(s):
    out = {}
    for it in (s or "").split(";"):
        if ":" in it:
            n, v = it.rsplit(":", 1)
            try: out[n] = float(v)
            except ValueError: pass
    return out
g = defaultdict(list)
for r in rows:
    if r["event"] in ("start", "resume"): continue     # dt de la fila mezcla arranque/suspensión
    g[(r["estado"] or "?", pantalla(r))].append(r)
print(f"# {len(rows)} filas, {fs[0].split('/')[-1][:10] if fs else '-'} .. {fs[-1].split('/')[-1][:10] if fs else '-'}")
for k in sorted(g, key=lambda k: -len(g[k])):
    R = g[k]; n = len(R)
    w = [fl(r["w"]) for r in R if r["w"]]
    print(f"\n## estado={k[0]} pantalla={k[1]}  filas={n} (~{n/60:.1f} h)  W medio={sum(w)/max(1,len(w)):.2f}"
          f"  CPU={sum(fl(r['cpu_pct']) for r in R)/n:.1f}% de 8  IRQ/s={sum(fl(r['irq_s']) for r in R)/n:.0f}")
    for col, tit in (("top_cpu", "procesos (% de un núcleo)"), ("top_irq", "IRQ/s")):
        acc = defaultdict(float)
        for r in R:
            for nm, v in parse(r[col]).items(): acc[nm] += v
        print(f"   {tit}: " + "; ".join(f"{nm} {v/n:.2f}" for nm, v in sorted(acc.items(), key=lambda x: -x[1])[:10]))
print("\n## suspensiones (resume)")
print("   inicio            dur_min  estado_antes→después  pct  mW(ΔQ·V)  nota")
for i, r in enumerate(rows):
    if r["event"] != "resume" or i == 0: continue
    p = rows[i - 1]; s = fl(r["susp_s"]); t0 = time.strftime("%m-%d %H:%M", time.localtime(fl(r["ts"]) - fl(r["dt_s"]) - s))
    mw, nota = "", ""
    if p["charge_uah"] and r["charge_uah"] and s > 0:
        dq = fl(p["charge_uah"]) - fl(r["charge_uah"])            # µAh gastados (incluye dt despierto de la fila)
        v = (fl(p["v"]) + fl(r["v"])) / 2
        mw = f"{dq * v * 3.6 / (s + fl(r['dt_s'])) :.0f}"         # µAh·V·3,6 = mJ ⇒ / s = mW
        if p["estado"] != "Discharging" or r["estado"] != "Discharging": nota = "con cargador: no vale"
        elif s < 600: nota = "corta: resolución del gauge"
    print(f"   {t0}  {s/60:7.1f}  {p['estado'][:5]}→{r['estado'][:5]}  {r['pct_exact']:>5}  {mw:>8}  {nota}")
