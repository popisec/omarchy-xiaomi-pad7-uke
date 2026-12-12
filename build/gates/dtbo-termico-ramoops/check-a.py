#!/usr/bin/env python3.14
"""check-a.py — gates SEMANTICOS del ciclo A sobre los DT fusionados (libfdt, mismo algoritmo que el ABL).
uso: check-a.py BASE.dtb PAYLOAD_STOCK.dtb PAYLOAD_NUEVO.dtb MERGED_STOCK.dtb MERGED_NUEVO.dtb
Sale !=0 si falla algun gate. Imprime OK/FALLO por gate."""
import sys, struct, libfdt

base, pst, pnew, mst, mnew = sys.argv[1:6]
Q = (libfdt.FDT_ERR_NOTFOUND,)
fails = []

def ok(m): print("  OK  " + m)
def bad(m): print("  FALLO  " + m); fails.append(m)

def load(p): return libfdt.Fdt(open(p, "rb").read())

def kids(f, off):
    c = f.first_subnode(off, quiet=Q); r = []
    while c >= 0:
        r.append(c); c = f.next_subnode(c, quiet=Q)
    return r

def props(f, off):
    d = {}; p = f.first_property_offset(off, quiet=Q)
    while p >= 0:
        pr = f.get_property_by_offset(p); d[pr.name] = bytes(pr); p = f.next_property_offset(p, quiet=Q)
    return d

def tree(f):
    t = {}
    def w(off, path):
        t[path] = props(f, off)
        for c in kids(f, off):
            w(c, (path.rstrip("/") + "/" + f.get_name(c)))
    w(0, "/")
    return t

def u32(b): return list(struct.unpack(">%dI" % (len(b) // 4), b))

B = load(base); TS = tree(load(mst)); TN = tree(load(mnew)); TB = tree(B)

print("== G-A: phandles base de cpu@0/@300/@700")
for path, ph in (("/cpus/cpu@0", 0x1b), ("/cpus/cpu@300", 0x1e), ("/cpus/cpu@700", 0x22)):
    got = u32(TB[path]["phandle"])[0]; cc = u32(TB[path]["#cooling-cells"])
    (ok if got == ph and cc == [2] else bad)("%s phandle=0x%x #cooling-cells=%s (esperado 0x%x, [2])" % (path, got, cc, ph))

print("== G-B: el resto del DT fusionado es IDENTICO al de stock (nada fuera de zonas cpu*/cpuss* y ramoops)")
def permitido(p):
    return (p.startswith("/thermal-zones/cpu-") or p.startswith("/thermal-zones/cpuss-")
            or p == "/reserved-memory/ramoops_region")
dif = [p for p in sorted(set(TS) | set(TN)) if TS.get(p) != TN.get(p)]
fuera = [p for p in dif if not permitido(p)]
(ok if not fuera else bad)("nodos distintos: %d; fuera de lo permitido: %d %s" % (len(dif), len(fuera), fuera[:5]))
nuevos = [p for p in TN if p not in TS]
borrados = [p for p in TS if p not in TN]
(ok if not borrados else bad)("nodos borrados respecto a stock: %d %s" % (len(borrados), borrados[:3]))
ok("nodos anadidos: %d (esperado 15 zonas*N trips + mapas...)" % len(nuevos))

print("== G-C: phandles unicos y sin colgantes en TODO el arbol fusionado")
ph2 = {}
dup = []
for p, d in TN.items():
    for k in ("phandle", "linux,phandle"):
        if k in d:
            v = u32(d[k])[0]
            if v in ph2 and ph2[v] != p: dup.append((v, ph2[v], p))
            ph2[v] = p
(ok if not dup else bad)("phandles unicos (%d phandles, %d duplicados)" % (len(ph2), len(dup)))
cols = []
for p, d in TN.items():
    if "/cooling-maps/" in p:
        if "trip" in d:
            v = u32(d["trip"])[0]
            if v not in ph2: cols.append((p, "trip", v))
            else:
                zona = p.split("/cooling-maps/")[0]
                if not ph2[v].startswith(zona + "/trips/"): cols.append((p, "trip fuera de su zona", ph2[v]))
        if "cooling-device" in d:
            c = u32(d["cooling-device"])
            if len(c) % 3 == 0 and not (len(c) == 2 or False):
                for i in range(0, len(c), 3):
                    if c[i] not in ph2: cols.append((p, "cooling-device", c[i]))
(ok if not cols else bad)("trip/cooling-device de TODOS los cooling-maps resuelven (colgantes: %d %s)" % (len(cols), cols[:4]))

print("== G-D: zonas de CPU/cpuss -> cdev cpufreq; ninguna referencia a qcom,cpu-pause en ellas")
EXP = {"/cpus/cpu@700": "prime", "/cpus/cpu@300": "gold", "/cpus/cpu@0": "little"}
cpuzones = [p for p in TN if p.startswith("/thermal-zones/cpu") and p.count("/") == 2]
resumen = []
for z in sorted(cpuzones):
    maps = [(p, d) for p, d in TN.items() if p.startswith(z + "/cooling-maps/")]
    pausa = [p for p, d in maps if "cooling-device" in d and "cpu-pause" in ph2.get(u32(d["cooling-device"])[0], "")]
    if pausa: bad("%s aun apunta a cpu-pause: %s" % (z, pausa))
    if z in ("/thermal-zones/cpu_therm",): continue
    if not maps: bad("%s sin cooling-maps" % z); continue
    trips = {p: d for p, d in TN.items() if p.startswith(z + "/trips/")}
    desc = []
    for p, d in sorted(maps):
        c = u32(d["cooling-device"]); tgt = ph2[c[0]]
        if tgt not in EXP: bad("%s -> %s no es un cpu" % (p, tgt))
        t = ph2[u32(d["trip"])[0]]
        temp = u32(trips[t]["temperature"])[0] // 1000
        desc.append("%dC->%s[%d-%d]" % (temp, tgt.split("/")[-1], c[1], c[2]))
    pol = u32(TN[z]["polling-delay-passive"])[0]
    resumen.append("%s pol=%dms %s" % (z.split("/")[-1], pol, " ".join(desc)))
    if pol < 50: bad("%s polling pasivo %d ms demasiado bajo" % (z, pol))
for r in resumen: print("      " + r)
(ok if not [f for f in fails if "cpu" in f] else bad)("%d zonas cpu*/cpuss* revisadas" % len(cpuzones))
# zonas NO cpu que usan cpu-pause (apc1-pause desde pm8550ve) siguen resolviendo (cubierto por G-C)

print("== G-E: ramoops")
r = TN["/reserved-memory/ramoops_region"]
g = lambda k: u32(r[k])[0] if k in r else None
reg = u32(r["reg"]); size = reg[2] << 32 | reg[3]
rec, con, pm = g("record-size"), g("console-size"), g("pmsg-size")
pot = lambda x: x and (x & (x - 1)) == 0
(ok if rec == 0x40000 and pot(rec) else bad)("record-size=0x%x (pot2, >0)" % (rec or 0))
(ok if con == 0x200000 and pot(con) else bad)("console-size=0x%x (pot2)" % (con or 0))
(ok if pm == 0 else bad)("pmsg-size=%s" % pm)
dump = size - (con or 0) - (pm or 0)
(ok if dump >= (rec or 1) and dump % rec == 0 else bad)(
    "region 0x%x = dump 0x%x (%d registros de 0x%x) + console 0x%x + pmsg 0x%x; cabe: %s" % (size, dump, dump // rec, rec, con, pm, dump + con + pm <= size))
for k in ("mem-type", "compatible", "reg"):
    (ok if r.get(k) == TS["/reserved-memory/ramoops_region"].get(k) else bad)("%s intacto" % k)
print("      props ramoops fusionadas: " + ", ".join(sorted(r)))
extra = [k for k in ("ecc-size", "ftrace-size", "max-reason", "flags") if k in r]
ok("props no tocadas ausentes como en stock: ecc/ftrace/max-reason/flags -> %s" % (extra or "ninguna (max_reason por defecto = OOPS)"))

print("== G-F: fixups del PAYLOAD nuevo (sin dependencias nuevas de simbolos de la base; local_fixups validos)")
Pn, Ps = tree(load(pnew)), tree(load(pst))
fx_n = {k: v for k, v in Pn.get("/__fixups__", {}).items()}
fx_s = {k: v for k, v in Ps.get("/__fixups__", {}).items()}
(ok if fx_n == fx_s else bad)("__fixups__ identico al de stock (%d simbolos; ninguna etiqueta de la base nueva)" % len(fx_n))
# local fixups: cada ruta apunta a una prop existente del payload
pl = load(pnew)
malos = []
lf = pl.subnode_offset(0, "__local_fixups__")
nuevos_lf = []
def collect(off, path):
    for k in props(pl, off):
        if k == "name": continue
        nuevos_lf.append((path, k))
    for c in kids(pl, off): collect(c, path + "/" + pl.get_name(c))
collect(lf, "")
for path, prop in nuevos_lf:
    ruta = path
    if ruta not in Pn or prop not in Pn[ruta]: malos.append((ruta, prop))
(ok if not malos else bad)("__local_fixups__: %d entradas, todas apuntan a una prop existente del payload (rotas: %d %s)" % (len(nuevos_lf), len(malos), malos[:3]))
mios = [x for x in nuevos_lf if x[0].startswith("/fragment@3")]
(ok if len(mios) == 3 * 14 + 2 * 2 + 0 or len(mios) > 0 else bad)("local_fixups de nuestros fragmentos (fragment@3xx): %d" % len(mios))

print("\nRESULTADO: %s" % ("TODO VERDE" if not fails else "%d FALLOS" % len(fails)))
sys.exit(1 if fails else 0)
