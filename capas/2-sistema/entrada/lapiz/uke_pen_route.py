"""uke_pen_route.py — el lapiz como DEDO fuera de las apps de dibujo y botones configurables (27-oct-2026).

Por que (Hyprland 0.56.2, src/managers/input/Tablets.cpp, leido el 27-oct-2026 en
https://raw.githubusercontent.com/hyprwm/Hyprland/v0.56.2/src/managers/input/Tablets.cpp): la punta de una tableta solo llega
a las apps por tablet-v2 (PROTO::tablet->down) y Hyprland mueve el cursor con cada movimiento; no hay emulacion de clic. Fuera
de una app que hable tablet-v2 el toque no hace nada y se ve el cursor. Aqui el demonio emite el lapiz por un nodo TACTIL propio
(«uke Focus Pen Touch») cuando la punta no esta sobre una app de dibujo: toque = clic, arrastre = desplazar, sin cursor
(cursor:hide_on_touch). Sobre las apps de dibujo sigue saliendo por el nodo de tableta de siempre, con presion y goma.

Lo activa el ayudante de sesion `uke-pen-mapper` (usuario omarchy) con datagramas {"ctl": {...}} al socket /run/uke-lapiz.sock,
al cambiar las ventanas y como latido:
  rects  [[x0, y0, x1, y1], ...] zonas, en pixeles del panel (los de to_screen), donde el lapiz es LAPIZ; fuera, es un dedo
  ptr    [a, b, c, d, e, f]      afin panel -> puntero absoluto 0..65535 (clic derecho/medio/izquierdo)
  btn    {"small": accion, "small@far": accion, "small+big_up": accion, ...}   (@far = lapiz fuera de rango)
  reply  socket del ayudante para las acciones «helper» (comando, dispatch de Hyprland)
  ttl    segundos; sin un ctl nuevo en ese tiempo se vuelve al comportamiento de siempre (todo lapiz, botones de fabrica)
Acciones: {"a": "none"} {"a": "stylus"} {"a": "eraser"} {"a": "click", "b": "right|middle|left"} {"a": "keys", "codes": [..]}
          {"a": "helper"}
"""
import json, os, socket, struct

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
BTN_TOOL_PEN, BTN_TOOL_RUBBER, BTN_TOUCH, BTN_TOOL_FINGER = 0x140, 0x141, 0x14A, 0x145
BTN_LEFT, BTN_RIGHT, BTN_MIDDLE = 0x110, 0x111, 0x112
ABS_X, ABS_Y = 0, 1
ABS_MT_SLOT, ABS_MT_POSITION_X, ABS_MT_POSITION_Y, ABS_MT_TRACKING_ID = 0x2F, 0x35, 0x36, 0x39
CLICK = {"left": BTN_LEFT, "right": BTN_RIGHT, "middle": BTN_MIDDLE}
PTR_MAX = 65535
NEEDS_RANGE = {"stylus", "eraser", "click"}      # sin el lapiz en rango no tienen sentido: se quedan en nada
HOLD_LIMITED = {"keys", "click"}                 # se sueltan solos tras BTN_MAX_HOLD_S (el «soltar» por BLE se puede perder)
_EV = struct.Struct("qqHHi")


def _uinput(ioc, name, product, keys=(), absaxes=(), props=()):
    """absaxes: (codigo, max, resolucion)."""
    import fcntl
    fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
    U = ord("U")
    io = lambda nr, v: fcntl.ioctl(fd, ioc(1, U, nr, 4), v)  # noqa: E731
    io(100, EV_KEY)
    if absaxes:
        io(100, EV_ABS)
    for c in keys:
        io(101, c)
    for p in props:
        io(110, p)
    for code, hi, res in absaxes:
        io(103, code)
        fcntl.ioctl(fd, ioc(1, U, 4, 28), struct.pack("Hxxiiiiii", code, 0, 0, hi, 0, 0, res))
    setup = struct.pack("HHHH80sI", 0x18, 0x2717, product, 1, name, 0)
    fcntl.ioctl(fd, ioc(1, U, 3, len(setup)), setup)
    fcntl.ioctl(fd, ioc(0, U, 1, 0))
    return fd


class PenTouch:
    """Nodo tactil de un solo dedo «uke Focus Pen Touch» (mismo espacio 3200x2136 que el tactil: Hyprland lo gira con
    input:touchdevice:transform). uke-gestures no lo lee (busca el tactil por nombre), asi que el lapiz no dispara gestos."""

    def __init__(self, w, h, ioc):
        self.fd = _uinput(ioc, b"uke Focus Pen Touch", 0x4D82, keys=(BTN_TOUCH, BTN_TOOL_FINGER),
                          absaxes=((ABS_X, w - 1, 13), (ABS_Y, h - 1, 13), (ABS_MT_SLOT, 0, 0), (ABS_MT_POSITION_X, w - 1, 13),
                                   (ABS_MT_POSITION_Y, h - 1, 13), (ABS_MT_TRACKING_ID, 65535, 0)), props=(1,))
        self.tid = 0

    def _w(self, evs):
        os.write(self.fd, b"".join(_EV.pack(0, 0, t, c, v) for t, c, v in evs) + _EV.pack(0, 0, EV_SYN, 0, 0))

    def down(self, x, y):
        self.tid = (self.tid + 1) & 0xFFFF
        self._w([(EV_ABS, ABS_MT_SLOT, 0), (EV_ABS, ABS_MT_TRACKING_ID, self.tid), (EV_ABS, ABS_MT_POSITION_X, x),
                 (EV_ABS, ABS_MT_POSITION_Y, y), (EV_KEY, BTN_TOUCH, 1), (EV_KEY, BTN_TOOL_FINGER, 1), (EV_ABS, ABS_X, x), (EV_ABS, ABS_Y, y)])

    def move(self, x, y):
        self._w([(EV_ABS, ABS_MT_SLOT, 0), (EV_ABS, ABS_MT_POSITION_X, x), (EV_ABS, ABS_MT_POSITION_Y, y), (EV_ABS, ABS_X, x), (EV_ABS, ABS_Y, y)])

    def up(self):
        self._w([(EV_ABS, ABS_MT_SLOT, 0), (EV_ABS, ABS_MT_TRACKING_ID, -1), (EV_KEY, BTN_TOUCH, 0), (EV_KEY, BTN_TOOL_FINGER, 0)])

    def close(self):
        os.close(self.fd)


class PenPointer:
    """Puntero absoluto «uke Focus Pen Pointer» (como el raton-tableta de una VM): solo para los clics de los botones."""

    def __init__(self, ioc):
        self.fd = _uinput(ioc, b"uke Focus Pen Pointer", 0x4D83, keys=(BTN_LEFT, BTN_RIGHT, BTN_MIDDLE),
                          absaxes=((ABS_X, PTR_MAX, 0), (ABS_Y, PTR_MAX, 0)))

    def press(self, x, y, code, down):
        evs = [(EV_ABS, ABS_X, x), (EV_ABS, ABS_Y, y)] if x is not None else []
        os.write(self.fd, b"".join(_EV.pack(0, 0, t, c, v) for t, c, v in evs) + _EV.pack(0, 0, EV_SYN, 0, 0)
                 + _EV.pack(0, 0, EV_KEY, code, int(down)) + _EV.pack(0, 0, EV_SYN, 0, 0))

    def close(self):
        os.close(self.fd)


def valid_ctl(c):
    """Comprueba la forma del ctl (viene de un socket que puede escribir el grupo input): lo raro se descarta entero."""
    if not isinstance(c, dict):
        return None
    try:
        rects = [[int(v) for v in r] for r in c.get("rects", [])]
        if any(len(r) != 4 for r in rects) or len(rects) > 64:
            return None
        ptr = c.get("ptr")
        ptr = [float(v) for v in ptr] if ptr is not None else None
        if ptr is not None and len(ptr) != 6:
            return None
        btn = {}
        for k, a in (c.get("btn") or {}).items():
            if not isinstance(k, str) or not isinstance(a, dict) or a.get("a") not in ("none", "stylus", "eraser", "click", "keys", "helper"):
                return None
            if a["a"] == "keys":
                codes = [int(x) for x in a.get("codes", [])]
                if not codes or any(not 0 < x < 256 for x in codes):
                    return None
                a = {"a": "keys", "codes": codes}
            elif a["a"] == "click":
                if a.get("b") not in CLICK:
                    return None
                a = {"a": "click", "b": a["b"]}
            else:
                a = {"a": a["a"]}
            btn[k] = a
        reply = c.get("reply")
        if reply is not None and not isinstance(reply, str):
            return None
        ttl = max(2.0, min(120.0, float(c.get("ttl", 15))))
        return {"rects": rects, "ptr": ptr, "btn": btn, "reply": reply, "ttl": ttl, "touch": bool(c.get("touch", True))}
    except (TypeError, ValueError):
        return None


class Route:
    """Reparte la salida del lapiz entre el nodo de tableta (ui) y el tactil (touch), y ejecuta las acciones de los botones.
    Se alimenta con los mismos eventos abstractos de PenSession: ("tool", b) ("pos", x, y) ("touch", b) ("pressure", p).
    La zona (lapiz o dedo) se decide con el lapiz flotando; con la punta apoyada queda fija hasta levantarla."""

    def __init__(self, ui, keys, to_screen, touch_factory, ptr_factory, log=print, send=None):
        self.ui, self.keys, self.to_screen, self.log = ui, keys, to_screen, log
        self.touch_factory, self.ptr_factory = touch_factory, ptr_factory
        self.touch = self.ptr = None
        self.ctl, self.t_ctl = None, -1e9
        self.send = send or self._send
        self._sock = None
        # estado del lapiz (lo que dice la sesion)
        self.in_range, self.raw, self.touching, self.pressure = False, None, False, 0
        # estado de cada nodo de salida
        self.tab_in, self.tab_pos, self.tab_touch, self.tab_p, self.tab_tool, self.stylus = False, None, False, 0, BTN_TOOL_PEN, False
        self.tn_down, self.tn_pos = False, None
        self.mode = "tablet"
        self.eraser = 0
        self.active = {}             # boton (o acorde) -> (clave, accion, instante)
        self.pending = {}            # boton con acorde configurado, pulsado y aun sin decidir -> instante
        self.chord_of = {}           # boton -> clave del acorde activo que lo consume

    # ---- ctl
    def on(self, now):
        return self.ctl is not None and now - self.t_ctl < self.ctl["ttl"]

    def set_ctl(self, c, now, sess):
        """Devuelve True si el ctl es valido. La primera vez (o tras caducar) toma el estado del nodo de tableta de la sesion."""
        c = valid_ctl(c)
        if c is None:
            return False
        if self.touch is None and c["touch"]:
            self.touch = self.touch_factory()
        if self.ptr is None and c["ptr"] is not None:
            self.ptr = self.ptr_factory()
        if not self.on(now):
            self.in_range, self.touching, self.pressure = sess.in_range, sess.touching, sess.out_pressure
            self.raw = sess._pos if sess.in_range else None
            self.tab_in, self.tab_touch, self.tab_p, self.tab_pos = sess.in_range, sess.touching, sess.out_pressure, self.raw
            self.tab_tool, self.stylus, self.mode = BTN_TOOL_PEN, False, "tablet"
            self.log("lapiz: ayudante de botones/zonas activo (%d zonas de lapiz, %d botones)" % (len(c["rects"]), len(c["btn"])))
        self.ctl, self.t_ctl = c, now
        self._sync()
        return True

    def expire(self, sess):
        """Sin ayudante: suelta todo lo propio y deja el nodo de tableta como lo espera el camino de siempre (el de la sesion)."""
        self.log("lapiz: el ayudante de botones/zonas no responde: comportamiento de siempre")
        self.release_all()
        if self.tn_down:
            self.touch.up()
            self.tn_down = False
        evs = []
        if self.tab_in and (not sess.in_range or self.tab_tool != BTN_TOOL_PEN):
            evs += self._tab_out()
        if sess.in_range and not self.tab_in:
            evs.append(("tool", True))
            if sess._pos is not None:
                evs.append(("pos",) + tuple(sess._pos))
            if sess.out_pressure:
                evs.append(("pressure", sess.out_pressure))
            if sess.touching:
                evs.append(("touch", True))
        if evs:
            self.ui.apply(evs, self.to_screen)
        self.ctl = None

    # ---- salida
    def _inside(self, raw):
        sx, sy = self.to_screen(*raw)
        return any(r[0] <= sx < r[2] and r[1] <= sy < r[3] for r in self.ctl["rects"])

    def _decide(self):
        if self.tn_down and self.touching:          # con la punta apoyada la zona no cambia hasta levantarla
            return "touch"
        if self.tab_touch and self.touching:
            return "tablet"
        if not self.ctl["touch"]:
            return "tablet"
        if self.raw is None:
            return self.mode
        return "tablet" if self._inside(self.raw) else "touch"

    def _tab_out(self):
        evs = []
        if self.stylus:
            evs.append(("btn", "small", False))
            self.stylus = False
        if self.tab_p:
            evs.append(("pressure", 0))
        if self.tab_touch:
            evs.append(("touch", False))
        evs.append(("tool", False, self.tab_tool))
        self.tab_in, self.tab_touch, self.tab_p, self.tab_pos = False, False, 0, None
        return evs

    def out(self, evs):
        for e in evs:
            k = e[0]
            if k == "tool":
                self.in_range = e[1]
                if not e[1]:
                    self.touching, self.pressure = False, 0
            elif k == "pos":
                self.raw = (e[1], e[2])
            elif k == "touch":
                self.touching = e[1]
            elif k == "pressure":
                self.pressure = e[1]
        self._sync()

    def _sync(self):
        if self.ctl is None:
            return
        self.mode = mode = self._decide()
        tab = []
        want_tool = BTN_TOOL_RUBBER if self.eraser else BTN_TOOL_PEN
        if mode == "tablet" and self.in_range:
            for _ in range(2):
                if not self.tab_in:
                    self.tab_tool = want_tool
                    tab.append(("tool", True, want_tool))
                    self.tab_in = True
                if self.raw is not None and self.raw != self.tab_pos:
                    tab.append(("pos",) + tuple(self.raw))
                    self.tab_pos = self.raw
                p = self.pressure if self.touching else 0
                if p != self.tab_p:
                    tab.append(("pressure", p))
                    self.tab_p = p
                if self.touching != self.tab_touch:
                    tab.append(("touch", self.touching))
                    self.tab_touch = self.touching
                if self.tab_tool == want_tool or self.tab_touch:   # la goma cambia la herramienta solo con la punta levantada
                    break
                self.ui.apply(tab + self._tab_out(), self.to_screen)
                tab = []                                             # salir y volver a entrar con la otra herramienta (dos SYN)
        elif self.tab_in:
            tab = self._tab_out()
        if tab:
            self.ui.apply(tab, self.to_screen)
        if mode == "touch" and self.in_range and self.touching and self.raw is not None and self.touch is not None:
            p = self.to_screen(*self.raw)
            if not self.tn_down:
                self.touch.down(*p)
                self.tn_down = True
            elif p != self.tn_pos:
                self.touch.move(*p)
            self.tn_pos = p
        elif self.tn_down:
            self.touch.up()
            self.tn_down, self.tn_pos = False, None

    # ---- botones
    def _action(self, key):
        btn = self.ctl["btn"]
        if not self.in_range and key + "@far" in btn:
            a = btn[key + "@far"]
        else:
            a = btn.get(key, {"a": "none"})
        if a["a"] in NEEDS_RANGE and not self.in_range:
            return {"a": "none"}
        return a

    def _chords(self, name):
        return [k for k in self.ctl["btn"] if "+" in k and name in k.split("+")]

    def button(self, name, down, now):
        if down:
            other = next((o for o in self.pending if ("%s+%s" % (o, name)) in self.ctl["btn"] or ("%s+%s" % (name, o)) in self.ctl["btn"]), None)
            if other is not None:
                key = "%s+%s" % (other, name) if ("%s+%s" % (other, name)) in self.ctl["btn"] else "%s+%s" % (name, other)
                self.pending.pop(other)
                self.chord_of[other] = self.chord_of[name] = key
                self._start(key, now)
            elif self._chords(name):
                self.pending[name] = now                    # puede ser un acorde: se decide al soltar o al pulsar el otro
            else:
                self._start(name, now)
        else:
            if name in self.pending:
                self.pending.pop(name)
                self._start(name, now)                      # pulsacion corta sin acorde: la accion sola, como toque
                self._stop(name)
            elif name in self.chord_of:
                key = self.chord_of.pop(name)
                for o in [o for o, k in self.chord_of.items() if k == key]:
                    self.chord_of.pop(o)
                self._stop(key)
            else:
                self._stop(name)

    def _start(self, key, now):
        if key in self.active:
            self._stop(key)
        a = self._action(key)
        t = a["a"]
        if t == "keys":
            self.keys.codes(a["codes"], True)
        elif t == "stylus":
            if not (self.mode == "tablet" and self.tab_in):
                return
            self.ui.apply([("btn", "small", True)], self.to_screen)
            self.stylus = True
        elif t == "eraser":
            self.eraser += 1
            self._sync()
        elif t == "click":
            if self.ptr is None or self.raw is None:
                return
            self.ptr.press(*self._ptr_xy(), CLICK[a["b"]], True)
        elif t == "helper":
            self.send({"run": key, "down": True})
        elif t == "none":
            return
        self.active[key] = (a, now)

    def _stop(self, key):
        it = self.active.pop(key, None)
        if it is None:
            return
        a = it[0]
        t = a["a"]
        if t == "keys":
            self.keys.codes(a["codes"], False)
        elif t == "stylus":
            if self.stylus:
                self.ui.apply([("btn", "small", False)], self.to_screen)
                self.stylus = False
        elif t == "eraser":
            self.eraser = max(0, self.eraser - 1)
            self._sync()
        elif t == "click":
            self.ptr.press(None, None, CLICK[a["b"]], False)
        elif t == "helper":
            self.send({"run": key, "down": False})

    def _ptr_xy(self):
        sx, sy = self.to_screen(*self.raw)
        a, b, c, d, e, f = self.ctl["ptr"]
        return (max(0, min(PTR_MAX, int(a * sx + b * sy + c))), max(0, min(PTR_MAX, int(d * sx + e * sy + f))))

    def release_all(self):
        for k in list(self.active):
            self._stop(k)
        self.pending.clear()
        self.chord_of.clear()

    def release_stale(self, now, max_hold, log):
        for k, (a, t0) in list(self.active.items()):
            if a["a"] in HOLD_LIMITED and now - t0 > max_hold:
                self._stop(k)
                log("lapiz: boton %s soltado (sin «soltar» en %.0f s)" % (k, max_hold))

    # ---- ayudante
    def _send(self, msg):
        reply = self.ctl and self.ctl.get("reply")
        if not reply:
            return
        try:
            if self._sock is None:
                self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
                self._sock.setblocking(False)
            self._sock.sendto(json.dumps(msg).encode(), reply)
        except OSError as e:
            self.log("lapiz: no se pudo avisar al ayudante (%r)" % (e,))

    def close(self):
        for o in (self.touch, self.ptr, self._sock):
            try:
                if o is not None:
                    o.close()
            except OSError:
                pass
