#!/usr/bin/env python3
# analiza-registro.py — informe de un experimento de uke-registro (27-oct-2026). Corre en el PC.
#   python3 deploy/registro/analiza-registro.py <directorio | .tar> [--salida DIR]
# Escribe <salida>/INFORME.md y, si hay matplotlib, <salida>/*.png. Por defecto la salida es <experimento>-analisis/
# junto al directorio o .tar. Solo biblioteca estandar (matplotlib opcional).
import collections, glob, gzip, json, os, re, statistics, sys, tarfile, tempfile, time

ESTADOS = ("pantalla", "apagada", "suspendida", "suspendida cargando", "carga")
A_RAPIDA = 2.0      # A: por encima de esto la carga se considera rápida (el cargador de 5 V/1 A da < 1 A)
MIN_SUSP_S = 3600   # tramos de suspensión más cortos que 1 h: ruido del contador de carga, no se usan para el consumo


def lee_jsonl(patron):
    out = []
    for p in sorted(glob.glob(patron)):
        op = gzip.open if p.endswith(".gz") else open
        with op(p, "rt") as f:
            for ln in f:
                try: out.append(json.loads(ln))
                except ValueError: pass            # ultima linea cortada por un cuelgue: se ignora
    return sorted(out, key=lambda x: x.get("ts", 0))


def hora(ts): return time.strftime("%d-%b %H:%M", time.localtime(ts))


def media(v):
    v = [x for x in v if x is not None]
    return round(statistics.fmean(v), 2) if v else None


def pct(v, q):
    v = sorted(x for x in v if x is not None)
    return v[min(len(v) - 1, int(q * len(v)))] if v else None


def suma_contador(serie):
    """Suma de incrementos de un contador acumulado que se pone a cero en cada arranque."""
    tot = 0; prev = None
    for x in serie:
        if x is None: continue
        if prev is not None: tot += x - prev if x >= prev else x
        prev = x
    return tot


def estado_de(s):
    b, p = s.get("bat", {}), s.get("pan", {})
    cargando = b.get("estado") in ("Charging", "Full") or b.get("usb") == 1
    if s.get("susp_s"): return "suspendida cargando" if cargando else "suspendida"
    if cargando: return "carga"
    if p.get("dpms") == "On" and (p.get("brillo_raw") or 0) > 0: return "pantalla"
    return "apagada"


def ultima_linea(e, src):
    """Última línea del journal del arranque anterior: campo anterior_ultima (versión nueva) o, si no, la cola de
    arranque-<anterior>.txt (formato short-iso-precise). Sin el prefijo de fecha y host."""
    t = e.get("anterior_ultima")
    if not t and e.get("anterior_boot"):
        try:
            ls = [l for l in open(f"{src}/arranque-{e['anterior_boot']}.txt", errors="replace").read().splitlines() if l.strip()]
            t = ls[-1] if ls else None
        except OSError: t = None
    if not t: return "—"
    t = re.sub(r"^\S+ \S+ ", "", t.strip())             # «2026-10-31T18:12:48.2+01:00 uke-arch » fuera
    return "`" + t.replace("|", "/").replace("`", "'")[:110] + "`"


def cadenas_boton(J, umbral=15):
    """Suspensiones iniciadas < umbral s después de una reanudación (pulsaciones seguidas de Encendido), a partir de las
    líneas del kernel «PM: suspend entry/exit» del journal. Devuelve (nº de suspensiones, lista de cadenas)."""
    ev = sorted((j["ts"], j["msg"]) for j in J if j.get("id") == "kernel" and j["msg"].startswith("PM: suspend e"))
    cadenas, cur, sal = [], None, None       # cadena = [ts de la reanudación inicial, [segundos reanudar→suspender, ...]]
    n = 0
    for ts, m in ev:
        if m.startswith("PM: suspend exit"): sal = ts
        elif m.startswith("PM: suspend entry"):
            n += 1
            if sal is not None and ts - sal < umbral:
                if cur is None: cur = [sal, []]; cadenas.append(cur)
                cur[1].append(round(ts - sal, 1))
            else: cur = None
            sal = None
    return n, cadenas


def tramos_suspension(R):
    """Tramos de suspensión sin cargador: (a, b) con usb=0 en AMBOS extremos, muestra b = la primera tras reanudar y
    a = la rápida anterior a suspender. Solo los de >= MIN_SUSP_S (por debajo, el contador de carga es ruido)."""
    out = []
    for a, b in zip(R, R[1:]):
        if not b.get("susp_s") or a["bat"].get("usb") != 0 or b["bat"].get("usb") != 0: continue
        if b["ts"] - a["ts"] < MIN_SUSP_S: continue
        ca, cb = a["bat"].get("charge_uah"), b["bat"].get("charge_uah")
        if not (ca and cb): continue
        out.append((a, b, (b["ts"] - a["ts"]) / 3600, (ca - cb) / 1000,
                    (a["bat"].get("pct_exact") or 0) - (b["bat"].get("pct_exact") or 0)))
    return out


def tramos_carga(R):
    """Tramos de carga continuos (estado Charging en muestras consecutivas sin huecos). Cada tramo: lista de pares
    (a, b, dt_s, mAh ganados, % ganado, rápido?). Rápido = |corriente| media de los extremos > A_RAPIDA."""
    runs, cur = [], []
    for a, b in zip(R, R[1:]):
        dt = b["ts"] - a["ts"]
        ok = (a["bat"].get("estado") == "Charging" and b["bat"].get("estado") == "Charging"
              and dt <= 3 * max(b.get("dt", 30), 30) + (b.get("susp_s") or 0))
        ca, cb = a["bat"].get("charge_uah"), b["bat"].get("charge_uah")
        if ok and ca and cb:
            ia, ib = a["bat"].get("i_a"), b["bat"].get("i_a")
            im = -(((ia or 0) + (ib or 0)) / 2)          # + = entra a la batería
            cur.append((a, b, dt, (cb - ca) / 1000, (b["bat"].get("pct_exact") or 0) - (a["bat"].get("pct_exact") or 0), im > A_RAPIDA, im))
        elif cur: runs.append(cur); cur = []
    if cur: runs.append(cur)
    return runs


def main():
    if len(sys.argv) < 2: print(__doc__ or "uso: analiza-registro.py <dir|tar> [--salida DIR]"); return 2
    src = sys.argv[1].rstrip("/")
    salida = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else re.sub(r"(-vivo)?\.tar$", "", src) + "-analisis"
    if src.endswith(".tar"):
        tmp = tempfile.mkdtemp(); tarfile.open(src).extractall(tmp, filter="data")
        src = glob.glob(tmp + "/*")[0]
    os.makedirs(salida, exist_ok=True)
    R, L = lee_jsonl(f"{src}/rapido-*.jsonl*"), lee_jsonl(f"{src}/lento-*.jsonl*")
    E, J = lee_jsonl(f"{src}/eventos.jsonl"), lee_jsonl(f"{src}/journal-*.jsonl*")
    if not R: print("sin muestras rapidas en", src); return 1
    md = []; w = md.append
    nombre = os.path.basename(src)
    t0, t1 = R[0]["ts"] - R[0].get("dt", 30), R[-1]["ts"]
    total_h = (t1 - t0) / 3600
    w(f"# Informe del registro «{nombre}»\n")
    w(f"Periodo: **{hora(t0)} → {hora(t1)}** ({total_h:.1f} h). Muestras: {len(R)} rápidas, {len(L)} lentas, "
      f"{len(E)} eventos, {len(J)} líneas de journal. Generado {time.strftime('%d-%b-%Y %H:%M')} con `analiza-registro.py`.\n")

    vers = sorted({e.get("version") for e in E if e["ev"] in ("inicio", "daemon_inicio") and e.get("version")})
    w(f"Versión del registrador: {', '.join(vers) if vers else 'v1 (27-oct, sin campo de versión)'}.\n")
    # ------------------------------------------------ tiempo por estado y bateria
    tiempo = collections.Counter(); uah = collections.Counter(); pctd = collections.Counter(); wats = collections.defaultdict(list)
    cpu_e = collections.defaultdict(list); hueco = []
    for a, b in zip(R, R[1:]):
        dt = b["ts"] - a["ts"]; e = estado_de(b)
        if dt > 3 * max(b.get("dt", 30), 30) + (b.get("susp_s") or 0):
            hueco.append((a["ts"], b["ts"], dt)); continue     # registrador parado o tablet colgada/apagada
        tiempo[e] += dt
        ca, cb = a["bat"].get("charge_uah"), b["bat"].get("charge_uah")
        if ca and cb and e not in ("carga", "suspendida", "suspendida cargando"): uah[e] += ca - cb; pctd[e] += (a["bat"].get("pct_exact") or 0) - (b["bat"].get("pct_exact") or 0)
        if not e.startswith("suspendida"):
            wats[e].append(b["bat"].get("w")); cpu_e[e].append(b["cpu"].get("total"))
    w("## 1. Tiempo y batería por estado\n")
    sl = tramos_suspension(R)
    s_h = sum(t[2] for t in sl); s_mah = sum(t[3] for t in sl); s_pct = sum(t[4] for t in sl)
    w("| Estado | Horas | % del total | Descarga mAh | %/h | mA medio | W medio (instantáneo) | CPU media % |")
    w("|---|---|---|---|---|---|---|---|")
    tt = max(1, sum(tiempo.values()))
    for e in ESTADOS:
        h = tiempo[e] / 3600
        if not h: continue
        base = f"| {e} | {h:.1f} | {100 * tiempo[e] / tt:.0f} % | "
        if e == "suspendida":
            w(base + (f"{s_mah:.0f} (solo {len(sl)} tramos ≥ 1 h, usb=0: {s_h:.1f} h) | {s_pct / s_h:.2f} | {s_mah / s_h:.0f} | — | — |" if s_h else "— | — | — | — | — |"))
        elif e in ("carga", "suspendida cargando"):
            w(base + f"— | — | — | {media(wats[e]) if wats[e] else '—'} | {media(cpu_e[e]) if cpu_e[e] else '—'} |")
        else:
            w(base + f"{uah[e] / 1000:.0f} | {pctd[e] / h:.2f} | {uah[e] / 1000 / h:.0f} | {media(wats[e])} | {media(cpu_e[e])} |")
    w("\nLa fila «suspendida» cuenta solo tramos de suspensión sin cargador (usb=0 al entrar y al salir) de al menos 1 h, con el "
      "contador de carga de la muestra rápida previa y la primera tras reanudar; las suspensiones con cargador van en «suspendida cargando» "
      "y la carga se mide aparte (más abajo).")
    desc = {e: (pctd[e] / (tiempo[e] / 3600)) for e in ("pantalla", "apagada") if tiempo[e] and pctd[e] > 0}
    if s_h and s_pct > 0: desc["suspendida"] = s_pct / s_h
    if desc:
        w("\nAutonomía estimada (100 % ÷ %/h) si todo el tiempo fuese ese estado: " +
          ", ".join(f"{e} **{100 / v:.0f} h**" for e, v in desc.items()) + ".")
    if sl:
        w("\nTramos de suspensión sin cargador (≥ 1 h):\n\n| Inicio | Horas | mAh | mA | %/h |\n|---|---|---|---|---|")
        for a, b, h, mah, pc in sl: w(f"| {hora(a['ts'])} | {h:.1f} | {mah:.0f} | {mah / h:.0f} | {pc / h:.2f} |")
    segs = []                       # cada tramo continuo se parte donde cambia rápida/lenta
    for r in tramos_carga(R):
        cur = [r[0]]
        for x in r[1:]:
            if x[5] == cur[-1][5]: cur.append(x)
            else: segs.append(cur); cur = [x]
        segs.append(cur)
    segs = [g for g in segs if sum(x[2] for x in g) >= 300]
    if segs:
        w("\n### Carga (tramos continuos «Charging» ≥ 5 min, partidos donde cambia rápida/lenta)\n")
        w(f"Rápida = corriente media entrante > {A_RAPIDA:g} A. mAh/h y %/h salen del contador de carga y del % exacto, **netos** "
          "(el consumo del sistema va restado; en suspensión también cuenta). I media: + entra a la batería, − sale aunque el estado diga «Charging» "
          "(fuente de 5 V que no da para el consumo).\n")
        w("| Inicio | Tipo | Horas | % ini→fin | mAh/h neto | %/h | I media A | I máx A |\n|---|---|---|---|---|---|---|---|")
        tr = {True: [0, 0, 0], False: [0, 0, 0]}
        for g in segs:
            h = sum(x[2] for x in g) / 3600; mah = sum(x[3] for x in g); pc = sum(x[4] for x in g); k = g[0][5]
            tr[k][0] += h; tr[k][1] += mah; tr[k][2] += pc
            w(f"| {hora(g[0][0]['ts'])} | {'**rápida**' if k else 'lenta'} | {h:.2f} | {g[0][0]['bat'].get('pct_exact')}→{g[-1][1]['bat'].get('pct_exact')} | "
              f"{mah / h:.0f} | {pc / h:.2f} | {media([x[6] for x in g])} | {max(x[6] for x in g):.2f} |")
        for k, n in ((True, f"rápida (> {A_RAPIDA:g} A)"), (False, f"lenta (≤ {A_RAPIDA:g} A)")):
            hh, mm, pp = tr[k]
            if hh: w(f"\nTotal carga {n}: {hh:.1f} h, {mm / hh:.0f} mAh/h neto, {pp / hh:.2f} %/h.")
        ui = [x for x in R if x.get("usbin")]
        if ui:         # solo en datos de la versión 2-nov del registrador en adelante
            w(f"\nFuente del cargador (`usbin`, {len(ui)} muestras con cable): VBUS, límite de entrada y tipo crudo.\n")
            w("| VBUS V (redondeado a 0,1) | Límite A | Corriente máx. A | Tipo crudo | Muestras | I media a la batería A |\n|---|---|---|---|---|---|")
            gr = collections.defaultdict(list)
            for x in ui:
                u = x["usbin"]; gr[(round(u["v"], 1) if u.get("v") is not None else None, u.get("lim_a"), u.get("max_a"), u.get("tipo"))].append(x)
            for k, v in sorted(gr.items(), key=lambda kv: -len(kv[1]))[:12]:
                w(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {len(v)} | {media([-(x['bat'].get('i_a') or 0) for x in v])} |")
        # suspension con cargador: neto
        sc = [(a, b) for a, b in zip(R, R[1:]) if b.get("susp_s") and a["bat"].get("usb") == 1 and b["bat"].get("usb") == 1 and b["ts"] - a["ts"] >= MIN_SUSP_S]
        if sc:
            h = sum(b["ts"] - a["ts"] for a, b in sc) / 3600
            mah = sum((b["bat"].get("charge_uah") or 0) - (a["bat"].get("charge_uah") or 0) for a, b in sc) / 1000
            w(f"Suspendida con cargador (≥ 1 h): {len(sc)} tramos, {h:.1f} h, neto {mah / h:+.0f} mAh/h.")
    pb = [s["bat"].get("pct_exact") for s in R if s["bat"].get("pct_exact") is not None]
    tb = [s["bat"].get("temp_c") for s in R]
    w(f"\nBatería: {pb[0]} % → {pb[-1]} %; temperatura media {media(tb)} °C, máx {max(x for x in tb if x is not None)} °C. "
      f"Ciclos de carga (eventos de cargador): {sum(1 for e in E if e['ev'] == 'bateria_estado' and e.get('a') == 'Charging')}.\n")
    if hueco:
        w(f"**Huecos sin muestras** (registrador parado, apagado o cuelgue): {len(hueco)}, {sum(h[2] for h in hueco) / 3600:.1f} h en total. "
          "Los 10 mayores: " + "; ".join(f"{hora(a)}→{hora(b)} ({d / 60:.0f} min)" for a, b, d in sorted(hueco, key=lambda x: -x[2])[:10]) + ".\n")

    # ------------------------------------------------ arranques y suspensiones
    w("## 2. Arranques, cuelgues y suspensiones\n")
    arr = [e for e in E if e["ev"] == "arranque"]
    w("Las dos últimas columnas hablan del **arranque anterior** al de la fila (cómo acabó), no del de la fila.\n")
    w("| Arranque | Kernel | pureason | ¿Acabó limpio el ANTERIOR? | Fin del anterior | Última línea del journal del anterior |")
    w("|---|---|---|---|---|---|")
    for e in arr:
        w(f"| {hora(e['ts'] - (e.get('uptime_s') or 0))} ({e.get('boot')}) | {e.get('kernel', '')[-12:]} | {e.get('pureason')} | "
          f"{'sí' if e.get('anterior_limpio') else '**NO (cuelgue o corte)**' if e.get('anterior_limpio') is False else '?'} | "
          f"{hora(e['anterior_fin']) if e.get('anterior_fin') else '—'} | {ultima_linea(e, src)} |")
    re_ = [e for e in E if e["ev"] == "reanuda"]
    if re_:
        ds = [e["suspendido_s"] for e in re_]
        w(f"\nSuspensiones: **{len(re_)}**, {sum(ds) / 3600:.1f} h suspendida; mediana {statistics.median(ds) / 60:.1f} min, "
          f"máx {max(ds) / 3600:.1f} h. Fallos de suspensión: {sum(e.get('fallos') or 0 for e in re_)}.")
        irq = collections.Counter(e.get("irq") for e in re_)
        w("IRQ que despertó (`pm_wakeup_irq`): " + ", ".join(f"{k}: {v}" for k, v in irq.most_common(8)) + ".")
    if J:
        n_s, cad = cadenas_boton(J)
        enc = sum(len(c[1]) for c in cad)
        w(f"\nCadenas de botón (suspensión iniciada < 15 s después de reanudar, por `PM: suspend entry/exit` del journal): "
          f"**{enc}** de {n_s} suspensiones en {len(cad)} cadenas" + (
              "; cadenas (reanudación → segundos hasta volver a suspender): " + "; ".join(f"{hora(c[0])} ({', '.join(f'{g:.0f} s' for g in c[1])})" for c in cad[-12:]) if cad else "") + ".")
    # qcom_stats: el SoC llega a reposo profundo?
    if L:
        w("\nReposo del SoC (`qcom_stats`, incrementos en todo el periodo; >0 en `cxsd`/`aosd`/`ddr` = reposo profundo):\n")
        w("| Subsistema | Entradas | Tiempo (s) |\n|---|---|---|")
        subs = sorted({k for s in L for k in s.get("qcom", {}) if k != "ddr_stats"})
        for k in subs:
            c = suma_contador([s["qcom"].get(k, [None])[0] for s in L]); d = suma_contador([s["qcom"].get(k, [None, None])[1] for s in L])
            w(f"| {k} | {c} | {d / 19.2e6:.0f} |")
    w("")

    # ------------------------------------------------ CPU y procesos
    w("## 3. CPU, GPU y procesos\n")
    tot = [s["cpu"]["total"] for s in R if not s.get("susp_s")]
    w(f"CPU total (despierta): media {media(tot)} %, p95 {pct(tot, .95)} %, máx {max(tot)} %. "
      f"Load1 medio {media([s['cpu']['load1'] for s in R])}. IRQ/s media {media([s['cpu']['irq_s'] for s in R])}, "
      f"cambios de contexto/s {media([s['cpu']['ctxt_s'] for s in R])}.")
    for pol in sorted(R[-1]["cpu"]["mhz"]):
        v = [s["cpu"]["mhz"].get(pol) for s in R if not s.get("susp_s")]
        w(f"- {pol}: frecuencia media {media(v)} MHz, p95 {pct(v, .95)} MHz.")
    g = [s["gpu"]["mhz"] for s in R if not s.get("susp_s")]
    w(f"\nGPU: frecuencia media {media(g)} MHz, p95 {pct(g, .95)} MHz; ocupación (fdinfo) media "
      f"{media([s.get('gpu_busy_pct') for s in L])} %, máx {max((s.get('gpu_busy_pct') or 0) for s in L) if L else None} %.")
    if L:
        cpu_h = collections.Counter(); gpu_h = collections.Counter(); rss = collections.defaultdict(list)
        for s in L:
            for n, p in s.get("proc_cpu_pct", {}).items(): cpu_h[n] += p / 100 * s["dt"] / 3600
            for n, p in s.get("gpu_proc_pct", {}).items(): gpu_h[n] += p / 100 * s["dt"] / 3600
            for n, m in s.get("proc_rss_mb", {}).items(): rss[n].append(m)
        w("\n| Proceso | CPU-horas (1 núcleo) | GPU-horas | RSS medio MB | RSS máx MB |\n|---|---|---|---|---|")
        for n, h in cpu_h.most_common(20):
            w(f"| {n} | {h:.2f} | {gpu_h.get(n, 0):.2f} | {media(rss.get(n, [])) or '—'} | {max(rss.get(n, [0])) or '—'} |")
        yo = [s["yo"]["cpu_s"] for s in L if s.get("yo")]
        if yo:
            coste = suma_contador(yo) + yo[0]          # yo[0]: lo gastado hasta la primera muestra lenta
            w(f"\nCoste del propio registrador: {coste:.1f} s de CPU en {total_h:.1f} h "
              f"({100 * coste / max(1, tiempo['pantalla'] + tiempo['apagada'] + tiempo['carga']):.3f} % de un núcleo despierta).")
    w("")

    # ------------------------------------------------ termicas
    w("## 4. Temperaturas y throttling\n")
    zonas = sorted({k for s in R for k in s.get("temp", {})})
    filas = []
    for z in zonas:
        v = [s["temp"].get(z) for s in R]
        filas.append((max(x for x in v if x is not None), z, media(v), pct(v, .95)))
    w("| Zona | Media °C | p95 °C | Máx °C |\n|---|---|---|---|")
    for mx, z, me, p95 in sorted(filas, reverse=True)[:15]: w(f"| {z} | {me} | {p95} | {mx} |")
    enf = collections.Counter()
    for a, b in zip(R, R[1:]):
        for k, v in b.get("enfr", {}).items():
            if v: enf[k] += b["ts"] - a["ts"]
    w("\nTiempo con enfriamiento activo (cur_state > 0, throttling): " +
      (", ".join(f"{k} {v / 60:.0f} min" for k, v in enf.most_common()) if enf else "ninguno") + ".\n")

    # ------------------------------------------------ memoria, disco, red
    w("## 5. Memoria, disco y red\n")
    w(f"Memoria disponible: media {media([s['mem']['disp_mb'] for s in R])} MB, mínima {min(s['mem']['disp_mb'] for s in R)} MB. "
      f"Swap (zram) máx {max(s['mem']['swap_mb'] for s in R)} MB. PSI memoria some10 máx {max(s['psi'].get('memory_some10', 0) for s in R)}, "
      f"CPU some10 medio {media([s['psi'].get('cpu_some10') for s in R])}, IO some10 máx {max(s['psi'].get('io_some10', 0) for s in R)}.")
    esc = suma_contador([s["disco"].get("escritos_sect") for s in R]) * 512 / 2**30
    lei = suma_contador([s["disco"].get("leidos_sect") for s in R]) * 512 / 2**30
    w(f"Disco (sda): {esc:.2f} GiB escritos ({esc / max(total_h / 24, 1e-9):.2f} GiB/día), {lei:.2f} GiB leídos.")
    esc_p = collections.Counter()
    for sl_ in L:
        for n, mb in (sl_.get("proc_escrito_mb") or {}).items(): esc_p[n] += mb
    if esc_p:
        w("\nEscrituras a disco por proceso (`proc_escrito_mb`, suma de las ventanas lentas; solo procesos vivos al cierre de cada ventana de 5 min, "
          "así que es un mínimo): " + ", ".join(f"{n} {mb / 1024:.2f} GiB" for n, mb in esc_p.most_common(10)) + ".\n")
    for i, n in ((0, "rx"), (1, "tx")):
        v = suma_contador([s["red"].get("wlan0", [None, None])[i] for s in R]) / 2**20
        w(f"Wi-Fi {n}: {v:.0f} MiB.")
    sen = [s["wifi"]["senal_dbm"] for s in L if s.get("wifi") and s["wifi"].get("senal_dbm")]
    if sen: w(f"Señal Wi-Fi: media {media(sen)} dBm, peor {min(sen)} dBm; sin conexión en {sum(1 for s in L if s.get('wifi') and not s['wifi'].get('conectado'))} de {len(L)} muestras.")
    w("")

    # ------------------------------------------------ despertares
    if L:
        w("## 6. Fuentes de despertar (wakeup_sources, incrementos)\n")
        ws = collections.Counter(); wt = collections.Counter()
        for k in {k for s in L for k in s.get("wakeups", {})}:
            ws[k] = suma_contador([s["wakeups"].get(k, {}).get("eventos") for s in L])
            wt[k] = suma_contador([s["wakeups"].get(k, {}).get("total_ms") for s in L])
        w("| Fuente | Eventos | Tiempo activo (s) |\n|---|---|---|")
        for k, v in ws.most_common(12): w(f"| {k} | {v} | {wt[k] / 1000:.0f} |")
        irq = collections.defaultdict(list)
        for s in L:
            for k, v in s.get("irq_s", {}).items(): irq[k].append(v)
        w("\nIRQ más activas (media de las ventanas en que aparecen en el top 15):\n")
        for k, v in sorted(irq.items(), key=lambda x: -statistics.fmean(x[1]) * len(x[1]))[:10]:
            w(f"- `{k}`: {statistics.fmean(v):.0f}/s en {len(v)} ventanas")
        w("")

    # ------------------------------------------------ errores
    w("## 7. Errores y avisos (journal + contadores del kernel)\n")
    kev = [e for e in E if e["ev"].startswith("kernel_")]
    w("Contadores del kernel: " + (", ".join(f"{e['ev'][7:]} {e['de']}→{e['a']} ({hora(e['ts'])})" for e in kev) if kev else "sin cambios") + ".")
    caidas = {}                    # unidad -> [primera vez, última vez, nº de muestras]; una unidad caída vieja no es un error nuevo cada 5 min
    for s in L:
        for u in s.get("caidas", []):
            c = caidas.setdefault(u, [s["ts"], s["ts"], 0]); c[1] = s["ts"]; c[2] += 1
    if caidas:
        w(f"Unidades caídas (únicas: {len(caidas)}; no se cuentan por muestra):\n\n| Unidad | Primera vez | Última vez | Muestras |\n|---|---|---|---|")
        for k, (a, b, n) in sorted(caidas.items(), key=lambda x: x[1][0]): w(f"| {k} | {hora(a)} | {hora(b)} | {n} |")
    if J:
        pri = collections.Counter(j["pri"] for j in J); nombres = {0: "emerg", 1: "alert", 2: "crit", 3: "err", 4: "warning", 5: "notice", 6: "info"}
        w("\nLíneas por prioridad: " + ", ".join(f"{nombres.get(k, k)} {v}" for k, v in sorted(pri.items())) + ".")
        dia = collections.Counter((time.strftime("%Y-%m-%d", time.localtime(j["ts"])), "err+" if j["pri"] <= 3 else "warn" if j["pri"] == 4 else "kern") for j in J)
        dias = sorted({d for d, _ in dia})
        w("\n| Día | err o peor | warning | kernel info |\n|---|---|---|---|")
        for d in dias: w(f"| {d} | {dia[(d, 'err+')]} | {dia[(d, 'warn')]} | {dia[(d, 'kern')]} |")
        def norm(m): return re.sub(r"\b[0-9a-f]{6,}\b", "X", re.sub(r"\d+", "N", m))[:140]
        top = collections.Counter((j["id"], norm(j["msg"])) for j in J if j["pri"] <= 4)
        w("\nMensajes más repetidos (prioridad ≤ warning, números normalizados):\n\n| Veces | Origen | Mensaje |\n|---|---|---|")
        for (i, m), v in top.most_common(30): w(f"| {v} | {i} | `{m.replace('|', '/')}` |")
        graves = [j for j in J if re.search(r"WARNING:|Oops|BUG:|Call trace|Kernel panic|watchdog|hung_task|blocked for more than|segfault|"
                                             r"Process \d+ .* dumped core|Out of memory|oom-kill", j["msg"])]
        w(f"\nEventos graves (WARNING/Oops/BUG/watchdog/hung task/segfault/core dump/OOM): **{len(graves)}**.")
        for j in graves[:40]: w(f"- {hora(j['ts'])} `{j['id']}` {j['msg'][:200].replace('|', '/')}")
    marcas = [e for e in E if e["ev"] == "marca"]
    if marcas:
        w("\n## 8. Marcas del dueño\n")
        for e in marcas: w(f"- {hora(e['ts'])}: {e['texto']}")
    w("\n## Eventos (cronología)\n")
    for e in E:
        if e["ev"] in ("pantalla", "reanuda") and len(E) > 400: continue
        d = {k: v for k, v in e.items() if k not in ("ts", "ev")}
        w(f"- {hora(e['ts'])} **{e['ev']}** " + ", ".join(f"{k}={v}" for k, v in d.items())[:200])

    open(f"{salida}/INFORME.md", "w").write("\n".join(md) + "\n")
    graficas(R, E, salida)
    print(f"{salida}/INFORME.md")
    return 0


def graficas(R, E, salida):
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; import matplotlib.dates as mdates
    except ImportError:
        print("(sin matplotlib: sin gráficas)"); return
    import datetime as dt
    t = [dt.datetime.fromtimestamp(s["ts"]) for s in R]
    fig, ax = plt.subplots(5, 1, figsize=(16, 14), sharex=True)
    ax[0].plot(t, [s["bat"].get("pct_exact") for s in R], lw=1); ax[0].set_ylabel("batería %")
    for e in E:
        if e["ev"] == "reanuda":
            ax[0].axvspan(dt.datetime.fromtimestamp(e["ts"] - e["suspendido_s"]), dt.datetime.fromtimestamp(e["ts"]), color="tab:blue", alpha=.15, lw=0)
        if e["ev"] == "arranque" and e["ts"] - (e.get("uptime_s") or 0) >= R[0]["ts"] - 60:
            [a.axvline(dt.datetime.fromtimestamp(e["ts"] - (e.get("uptime_s") or 0)), color="red", lw=.8, ls="--") for a in ax]
    ax[1].plot(t, [s["bat"].get("w") for s in R], lw=.5); ax[1].set_ylabel("W (+ descarga)")
    for z, c in (("cpuss-0", "tab:red"), ("gpuss-0", "tab:green"), ("qcom-battmgr-bat", "tab:orange"), ("ddr", "tab:purple")):
        ax[2].plot(t, [s["temp"].get(z) for s in R], lw=.6, label=z, color=c)
    ax[2].set_ylabel("°C"); ax[2].legend(loc="upper left", fontsize=7)
    ax[3].plot(t, [s["cpu"]["total"] for s in R], lw=.5, label="CPU %"); ax[3].set_ylabel("CPU %")
    a3 = ax[3].twinx(); a3.plot(t, [s["gpu"]["mhz"] for s in R], lw=.5, color="tab:green"); a3.set_ylabel("GPU MHz")
    ax[4].plot(t, [s["mem"]["disp_mb"] for s in R], lw=.7); ax[4].set_ylabel("RAM disp. MB")
    a4 = ax[4].twinx(); a4.plot(t, [s["pan"].get("brillo_pct") for s in R], lw=.5, color="tab:orange"); a4.set_ylabel("brillo %")
    ax[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d %H:%M"))
    fig.tight_layout(); fig.savefig(f"{salida}/resumen.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
