#!/usr/bin/env python3
"""prueba-dedo.py <log-de-ventana-eventos> — prueba en la tablet (root, con turno «pantalla») del lapiz como dedo (27-oct-2026).

Maneja uke_pen_route.Route con dispositivos uinput REALES (tableta, tactil, puntero y teclado, como los del demonio) y eventos
sinteticos del lapiz sobre la ventana de ventana-eventos.py (clase uke.penprueba), y comprueba en su log lo que recibe la app.
La geometria (zonas y puntero) sale de las mismas funciones de uke-pen-mapper. Antes de cada caso comprueba que la ventana
activa es la de prueba (regla 9 de AGENTS.md) y aborta si no. Imprime un JSON con cada caso y su veredicto.
"""
import importlib.machinery, importlib.util, json, os, sys, time

sys.path.insert(0, "/usr/local/share/uke/lapiz")
import uke_pen  # noqa: E402
import uke_pen_route as R  # noqa: E402

_ld = importlib.machinery.SourceFileLoader("mapper", "/usr/local/bin/uke-pen-mapper")
M = importlib.util.module_from_spec(importlib.util.spec_from_loader("mapper", _ld))
_ld.exec_module(M)

LOG = sys.argv[1]
CLS = "uke.penprueba"
os.environ.setdefault("XDG_RUNTIME_DIR", "/run/user/1001")


def ioc(d, t, nr, size):
    return (d << 30) | (size << 16) | (t << 8) | nr


class Sess:                        # la sesion del demonio, vacia: el lapiz empieza fuera de rango
    in_range = touching = False
    out_pressure = 0
    _pos = None


HD = M.hypr_dir()


def active():
    return M.hypr_json(HD, "activewindow").get("class", "")


def cursor():
    return M.hypr_json(HD, "cursorpos")


def win():
    return next(c for c in M.hypr_json(HD, "clients") if c.get("class") == CLS)


def log_since(t0):
    out = []
    for line in open(LOG):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d["t"] >= t0:
            out.append(d)
    return out


ui = uke_pen.PenUInput(3200, 2136, ioc)
keys = uke_pen.PenKeys(ioc)
sent = []
rt = R.Route(ui, keys, lambda x, y: (int(x), int(y)), lambda: R.PenTouch(3200, 2136, ioc), lambda: R.PenPointer(ioc),
             log=lambda *a: print(*a, file=sys.stderr), send=sent.append)
mons = M.hypr_json(HD, "monitors")
tf = M.getoption_int(HD, "input:touchdevice:transform", 0)
P = M.ptr_affine(mons, tf)
mon = next(m for m in mons if m["name"] == "DSI-1")
A = M.panel_affine(mon, tf)
inv = M.invert(A)


def ctl(rects, btn=None):
    ok = rt.set_ctl({"rects": rects, "ptr": P, "btn": btn or {}, "reply": None, "ttl": 120}, time.monotonic(), Sess)
    assert ok


ctl([])                            # crea el nodo tactil y el puntero
time.sleep(1.5)                    # que Hyprland abra los dispositivos nuevos
w = win()
cx, cy = w["at"][0] + w["size"][0] / 2, w["at"][1] + w["size"][1] / 2
px, py = (int(v) for v in M.apply(inv, cx, cy))               # centro de la ventana en pixeles del panel
want = (round(cx - w["at"][0]), round(cy - w["at"][1]))       # y en coordenadas de la superficie
res = {"ventana": {"at": w["at"], "size": w["size"]}, "centro_panel": [px, py], "centro_superficie": list(want), "casos": []}


def caso(nombre, fn, check):
    a = active()
    if a != CLS:
        res["casos"].append({"caso": nombre, "ABORTADO": "ventana activa %r, no %s" % (a, CLS)})
        print(json.dumps(res, indent=1))
        sys.exit(2)
    c0 = cursor()
    t0 = time.monotonic()
    fn()
    time.sleep(0.4)
    evs = log_since(t0)
    c1 = cursor()
    ok, nota = check(evs, c0, c1)
    res["casos"].append({"caso": nombre, "ok": ok, "nota": nota, "cursor_antes": c0, "cursor_despues": c1,
                         "eventos": [{k: v for k, v in e.items() if k != "t"} for e in evs if e["ev"] != "motion"][:12],
                         "n_motion": sum(1 for e in evs if e["ev"] == "motion")})


def near(e, tol=6):
    return abs(e.get("x", -99) - want[0]) <= tol and abs(e.get("y", -99) - want[1]) <= tol


def out(*evs, pause=0.02):
    rt.out(list(evs))
    time.sleep(pause)


# A: toque con el lapiz fuera de las apps de dibujo = toque de dedo, sin mover el cursor
def tap():
    out(("tool", True), ("pos", px, py), pause=0.05)
    out(("touch", True), pause=0.08)
    out(("touch", False))
    out(("tool", False))


caso("A toque = dedo", tap, lambda evs, c0, c1: (
    any(e["ev"] == "touch-begin" and e.get("src") == "touchscreen" and near(e) for e in evs) and any(e["ev"] == "touch-end" for e in evs)
    and not any(e.get("tool") for e in evs) and c0 == c1,
    "touch-begin en el centro, touch-end, nada de lapiz y el cursor no se mueve"))


# B: arrastre = toques que se mueven (desplazar)
def drag():
    out(("tool", True), ("pos", px, py - 300), pause=0.05)
    out(("touch", True))
    for i in range(1, 21):
        out(("pos", px, py - 300 + 30 * i), pause=0.008)
    out(("touch", False))
    out(("tool", False))


caso("B arrastre = dedo", drag, lambda evs, c0, c1: (
    sum(1 for e in evs if e["ev"] == "touch-update") >= 10 and c0 == c1, ">= 10 touch-update y el cursor quieto"))


# C: boton pequeño = clic derecho donde esta el lapiz
def right():
    ctl([], {"small": {"a": "click", "b": "right"}})
    out(("tool", True), ("pos", px, py), pause=0.05)
    rt.button("small", True, time.monotonic()); time.sleep(0.05)
    rt.button("small", False, time.monotonic())
    out(("tool", False))


caso("C boton = clic derecho", right, lambda evs, c0, c1: (
    any(e["ev"] == "button-press" and e.get("btn") == 3 and near(e, 8) for e in evs), "button-press 3 en el centro"))


# D: boton grande = combinacion de teclas (ctrl+z)
def combo():
    ctl([], {"big_up": {"a": "keys", "codes": [29, 44]}})
    rt.button("big_up", True, time.monotonic()); time.sleep(0.05)
    rt.button("big_up", False, time.monotonic())


caso("D boton = ctrl+z", combo, lambda evs, c0, c1: (
    any(e["ev"] == "key-press" and e.get("key") in ("z", "Z") and e.get("ctrl") for e in evs), "key-press z con ctrl"))

# E: sobre una app de dibujo (su ventana en la zona de lapiz) sigue siendo tableta, con cursor
z = M.window_rects([w], mons, type("C", (), {"is_tablet": staticmethod(lambda c: c == CLS)})(), tf)


def pen():
    ctl(z, {"small": {"a": "eraser"}})
    out(("tool", True), ("pos", px, py), pause=0.05)
    out(("pressure", 3000), ("touch", True), pause=0.05)
    out(("pos", px + 40, py), pause=0.03)
    out(("pressure", 0), ("touch", False), pause=0.05)
    rt.button("small", True, time.monotonic()); time.sleep(0.08)     # goma: la herramienta cambia
    rt.button("small", False, time.monotonic()); time.sleep(0.05)
    out(("tool", False))


caso("E zona de lapiz = tableta (+goma)", pen, lambda evs, c0, c1: (
    any(e.get("tool") == "pen" and e["ev"] == "button-press" for e in evs)       # GTK4 da src «mouse» al lapiz; lo distingue la herramienta and not any(e["ev"].startswith("touch") for e in evs)
    and any(e.get("tool") == "eraser" for e in evs) and c0 != c1,
    "eventos de lapiz (button-press), ninguno tactil, la goma aparece como herramienta eraser y el cursor se mueve"))

res["zonas_lapiz_panel"] = z
res["resultado"] = "PASA" if all(c.get("ok") for c in res["casos"]) else "FALLA"
rt.close()
ui.close()
keys.close()
print(json.dumps(res, indent=1))
