#!/usr/bin/python3
# medir-remoto.py — corre EN la tablet (solo lectura). Lo lanza medir-koi.sh por ssh: python3 - SEGUNDOS < medir-remoto.py
# Imprime una linea "CSV,<campos>" y un resumen. Todo sale de /proc y /sys; no escribe nada.
import os, re, subprocess, sys, time, glob
N = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
TCK = os.sysconf("SC_CLK_TCK")
B = "/sys/class/power_supply/qcom-battmgr-bat/"
GPU = "/sys/class/devfreq/3d00000.qcom,kgsl-3d0/"

def rd(p, d=""):
    try:
        return open(p).read().strip()
    except OSError:
        return d
def pid(n):
    r = subprocess.run(["pgrep", "-x", n], capture_output=True, text=True).stdout.split()
    return max((int(x) for x in r), default=0)      # el mas reciente
def ticks(p):
    s = rd(f"/proc/{p}/stat")
    if not s: return 0
    f = s[s.rindex(")") + 2:].split()            # tras "(comm) ": f[0]=state ... utime=f[11] stime=f[12]
    return int(f[11]) + int(f[12])
def hilos(p):                                     # ticks por hilo: el principal (JS/QML) frente a QSGRenderThread (grafo de escena + GPU)
    d = {}
    for t in glob.glob(f"/proc/{p}/task/*/stat"):
        x = rd(t)
        if not x: continue
        n = x[x.index("(") + 1:x.rindex(")")]; f = x[x.rindex(")") + 2:].split()
        k = "main" if os.path.basename(os.path.dirname(t)) == str(p) else n
        d[k] = d.get(k, 0) + int(f[11]) + int(f[12])
    return d
def ctx(p):                                       # cambios de contexto de TODOS los hilos (el status del hilo principal no basta)
    t = 0
    for f in glob.glob(f"/proc/{p}/task/*/status"):
        for l in rd(f).splitlines():
            if l.startswith(("voluntary_ctxt_switches", "nonvoluntary_ctxt_switches")): t += int(l.split()[1])
    return t
def gpu_ns(p):                                    # drm-engine-gpu por cliente DRM (varios fds comparten client-id: se cuenta uno)
    cl = {}
    for f in glob.glob(f"/proc/{p}/fdinfo/*"):
        s = rd(f)
        if "drm-driver:\tmsm" not in s: continue
        m = re.search(r"drm-client-id:\s*(\d+)", s); e = re.search(r"drm-engine-gpu:\s*(\d+)", s)
        if m and e: cl[m.group(1)] = int(e.group(1))
    return cl
def trans():
    d = {}
    for l in rd(GPU + "trans_stat").splitlines():
        m = re.match(r"\s*\*?\s*(\d+):\s*(.*)", l)
        if m:
            row = m.group(2).split()
            d[int(m.group(1))] = int(row[-1])     # time(ms) en ese estado
    return d
def irq(pat):
    t = 0
    for l in rd("/proc/interrupts").splitlines():
        if re.search(pat, l):
            t += sum(int(x) for x in l.split()[1:] if x.isdigit())
    return t
def fcpu():
    return [int(rd(f"/sys/devices/system/cpu/cpufreq/policy{k}/scaling_cur_freq", "0")) / 1000 for k in (0, 3, 7)]
def bat():
    st = rd(B + "status")
    try:
        i = int(rd(B + "current_now")) / 1e6      # battmgr: >0 = carga, <0 = descarga
        v = int(rd(B + "voltage_now")) / 1e6
    except ValueError:
        return st, None, None
    return st, v, -i                              # + = descarga

def hypr():
    env = dict(os.environ, XDG_RUNTIME_DIR="/run/user/1001")
    d = glob.glob("/run/user/1001/hypr/*/")
    if not d: return "?", "?", ""
    env["HYPRLAND_INSTANCE_SIGNATURE"] = d[0].rstrip("/").split("/")[-1]
    def h(*a):
        try:
            return subprocess.run(["hyprctl", *a], capture_output=True, text=True, env=env, timeout=3).stdout
        except Exception:
            return ""
    ws = re.search(r'"id": (\d+)', h("activeworkspace", "-j"))
    nw = re.search(r'"windows": (\d+)', h("activeworkspace", "-j"))
    cls = re.search(r"class: (.*)", h("activewindow"))
    cov = sorted(set(re.findall(r'"namespace": "([^"]+)"', h("layers", "-j"))))
    return (ws.group(1) if ws else "?"), (nw.group(1) if nw else "?"), (cls.group(1).strip() if cls else "-"), ",".join(cov)

qs, hy = pid("quickshell"), pid("Hyprland")
if not qs or not hy:
    print("ERROR: no encuentro quickshell/Hyprland", file=sys.stderr); sys.exit(2)
t0, wall0 = time.monotonic(), time.time()
a = dict(th=hilos(qs), q=ticks(qs), h=ticks(hy), qc=ctx(qs), hc=ctx(hy), qg=gpu_ns(qs), hg=gpu_ns(hy), tr=trans(),
         gi=irq(r"gpu-irq"), ki=irq(r"msm-kms"), gm=irq(r"\sgmu$"))
screen = dict(bl=rd("/sys/class/backlight/uke-backlight/bl_power"), br=rd("/sys/class/backlight/uke-backlight/brightness"),
              dpms=rd("/sys/class/drm/card1-DSI-1/dpms"), en=rd("/sys/class/drm/card1-DSI-1/enabled"))
ws0 = hypr()
fc, ib, vb, ests = [], [], [], set()
nxt = time.monotonic()
while True:
    fc.append(fcpu()); st, v, i = bat(); ests.add(st)
    if v is not None: vb.append(v); ib.append(i)
    nxt += 1.0
    if nxt - t0 >= N: break
    time.sleep(max(0, nxt - time.monotonic()))
rem = t0 + N - time.monotonic()
if rem > 0: time.sleep(rem)
dt = time.monotonic() - t0
b = dict(th=hilos(qs), q=ticks(qs), h=ticks(hy), qc=ctx(qs), hc=ctx(hy), qg=gpu_ns(qs), hg=gpu_ns(hy), tr=trans(),
         gi=irq(r"gpu-irq"), ki=irq(r"msm-kms"), gm=irq(r"\sgmu$"))
ws1 = hypr()
if pid("quickshell") != qs or pid("Hyprland") != hy:
    print("ERROR: quickshell/Hyprland se reiniciaron durante la ventana (otra sesion desplegando?): medida invalida, repite", file=sys.stderr); sys.exit(3)
cpu = lambda k: (b[k] - a[k]) / TCK / dt * 100
gp = lambda k: sum(max(0, v - a[k].get(c, 0)) for c, v in b[k].items()) / (dt * 1e9) * 100
dtr = {f: b["tr"][f] - a["tr"].get(f, 0) for f in b["tr"]}
tt = sum(dtr.values()) or 1
gmhz = sum(f / 1e6 * t for f, t in dtr.items()) / tt
gmin = min(dtr) if dtr else 0
gcale = 100 * sum(t for f, t in dtr.items() if f > gmin) / tt          # % del tiempo con GPU por encima de su escalon minimo
cf = [sum(x[k] for x in fc) / len(fc) for k in range(3)]
w = (sum(vb) / len(vb)) * (sum(ib) / len(ib)) if vb else None
descarga = ests == {"Discharging"}
th = lambda n: round(sum(v - a["th"].get(k, 0) for k, v in b["th"].items() if k == n) / TCK / dt * 100, 2)
resto = round(cpu("q") - th("main") - th("QSGRenderThread"), 2)
fila = dict(
    ts=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(wall0)), seg=round(dt, 1),
    qs_cpu=round(cpu("q"), 2), qs_main=th("main"), qs_render=th("QSGRenderThread"), qs_otros=resto, hy_cpu=round(cpu("h"), 2),
    qs_gpu=round(gp("qg"), 2), hy_gpu=round(gp("hg"), 2),
    gpu_mhz=round(gmhz), gpu_sobre_min=round(gcale, 1),
    cpu0_mhz=round(cf[0]), cpu3_mhz=round(cf[1]), cpu7_mhz=round(cf[2]),
    qs_ctx_s=round((b["qc"] - a["qc"]) / dt, 1), hy_ctx_s=round((b["hc"] - a["hc"]) / dt, 1),
    gpu_irq_s=round((b["gi"] - a["gi"]) / dt, 1), gmu_irq_s=round((b["gm"] - a["gm"]) / dt, 1), kms_irq_s=round((b["ki"] - a["ki"]) / dt, 1),
    bat_w=round(w, 2) if w is not None else "", bat_estado="+".join(sorted(ests)), bat_valida=int(descarga),
    bl_power=screen["bl"], brillo=screen["br"], dpms=screen["dpms"], ws=ws0[0], ventanas=ws0[1], ventana=ws0[2],
    capas=ws0[3].replace(",", "+") if len(ws0) > 3 else "")
# cifras de uke-fps para el mismo intervalo (cpu_qs, cpu_hypr, gpu_mhz)
fps = glob.glob(f"/home/omarchy/.local/state/uke/fps/{time.strftime('%Y-%m-%d', time.localtime(wall0))}.csv")
fq = fh = fg = None; nf = 0
if fps:
    L = rd(fps[0]).splitlines(); H = L[0].split(",")
    lo, hi = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(wall0)), time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(wall0 + dt))
    R = [l.split(",") for l in L[1:] if lo <= l.split(",")[0] <= hi]
    nf = len(R)
    if nf:
        m = lambda c: sum(float(r[H.index(c)]) for r in R) / nf
        fq, fh, fg = m("cpu_qs"), m("cpu_hypr"), m("gpu_mhz")
fila.update(fps_n=nf, fps_qs=round(fq, 2) if fq is not None else "", fps_hy=round(fh, 2) if fh is not None else "",
            fps_gpu_mhz=round(fg) if fg is not None else "")
print("CSV," + ",".join(str(v) for v in fila.values()))
print("COLS," + ",".join(fila.keys()))
print(f"""ventana {fila['seg']} s  ({fila['ts']})
  quickshell  {fila['qs_cpu']:6.2f} % de un nucleo | GPU {fila['qs_gpu']:5.2f} % | hilo principal {fila['qs_main']} + render {fila['qs_render']} + otros {fila['qs_otros']} | {fila['qs_ctx_s']} cambios de contexto/s
  Hyprland    {fila['hy_cpu']:6.2f} % de un nucleo | GPU {fila['hy_gpu']:5.2f} % | {fila['hy_ctx_s']} cambios de contexto/s
  GPU         {fila['gpu_mhz']} MHz medios, {fila['gpu_sobre_min']} % del tiempo sobre el escalon minimo | gpu-irq {fila['gpu_irq_s']}/s, gmu {fila['gmu_irq_s']}/s, msm-kms {fila['kms_irq_s']}/s
  CPU MHz     cluster0 {fila['cpu0_mhz']} | cluster3 {fila['cpu3_mhz']} | cluster7 {fila['cpu7_mhz']}
  pantalla    bl_power={fila['bl_power']} brillo={fila['brillo']} dpms={fila['dpms']} | ws {fila['ws']} ({fila['ventanas']} ventanas, activa: {fila['ventana']}) | capas: {fila['capas']}
  uke-fps     {nf} filas: quickshell {fila['fps_qs']} % | Hyprland {fila['fps_hy']} % | GPU {fila['fps_gpu_mhz']} MHz""")
if descarga:
    print(f"  bateria     {fila['bat_w']} W (descargando)  <- potencia del sistema entero")
else:
    print(f"  bateria     NO VALIDA: estado {fila['bat_estado']} (con cargador la corriente no mide el consumo; desenchufa para medir W)")
