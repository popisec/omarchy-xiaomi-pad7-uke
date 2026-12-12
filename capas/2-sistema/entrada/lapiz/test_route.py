"""Pruebas offline de uke_pen_route (lapiz como dedo fuera de las apps de dibujo, botones configurables) y de uke-pen-mapper.
PYTHONPATH=. python3 -m unittest test_route -v"""
import importlib.machinery, importlib.util, json, os, socket, tempfile, unittest

import test_lapiz as TL
import test_uke_pen as TP
import uke_pen as U
import uke_pen_route as R

_here = os.path.dirname(os.path.abspath(__file__))
_ld = importlib.machinery.SourceFileLoader("mapper", os.path.join(_here, "desktop", "uke-pen-mapper"))
M = importlib.util.module_from_spec(importlib.util.spec_from_loader("mapper", _ld))
_ld.exec_module(M)


class FakeKeys(TP.FakeKeys):
    def codes(self, codes, down):
        self.log.append((tuple(codes), down))


class FakeTouch:
    def __init__(self):
        self.log = []

    def down(self, x, y):
        self.log.append(("down", x, y))

    def move(self, x, y):
        self.log.append(("move", x, y))

    def up(self):
        self.log.append(("up",))

    def close(self):
        pass


class FakePtr:
    def __init__(self):
        self.log = []

    def press(self, x, y, code, down):
        self.log.append((x, y, code, down))

    def close(self):
        pass


# to_screen del test de uke_pen: (x // 10, y // 15). synth() pone el lapiz en x=10000, y=16000 -> pantalla (1000, 1066)
LEFT = [[0, 0, 1600, 2136]]          # zona de lapiz a la izquierda: el lapiz de synth() cae en ella
RIGHT = [[1600, 0, 3200, 2136]]


class RouteTests(unittest.TestCase):
    def make(self):
        self.ui = TP.RuntimeTests.FakeUI()
        self.keys = FakeKeys()
        self.touch, self.ptr, self.sent = FakeTouch(), FakePtr(), []
        d = tempfile.mkdtemp()
        path = os.path.join(d, "s.sock")
        rt = U.PenRuntime(TP.FakeSpi(), 0x11c400, 3200, 2136, None, lambda x, y: (x // 10, y // 15), log=lambda *a: None,
                          ui_factory=lambda: self.ui, sock_factory=lambda: U.open_ble_socket(path), sleep=lambda s: None,
                          keys_factory=lambda: self.keys, touch_factory=lambda: self.touch, ptr_factory=lambda: self.ptr,
                          send=self.sent.append)
        rt._path = path
        self.addCleanup(rt.sock.close)
        self.rt = rt
        return rt

    def send(self, msg):
        c = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        c.sendto(json.dumps(msg).encode(), self.rt._path)
        c.close()

    def ctl(self, rects, btn=None, now=0.5, **kw):
        c = {"rects": rects, "ptr": [10, 0, 0, 0, 10, 0], "btn": btn or {}, "reply": "/x", "ttl": 15}
        c.update(kw)
        self.send({"ctl": c})
        self.rt.on_socket(now)

    def pen(self, t, contact):
        self.rt.on_frame(TL.synth(contact=contact), t)

    def test_touch_mode_outside_tablet_zone(self):
        self.make()
        self.ctl(RIGHT)
        self.pen(1.0, 0); self.pen(1.004, 0)                       # flotando: nada (ni cursor)
        self.assertEqual(self.ui.events, []); self.assertEqual(self.touch.log, [])
        self.pen(1.008, 16); self.pen(1.012, 16)                   # apoyado: dedo abajo
        self.assertEqual(self.touch.log[0][0], "down")
        self.pen(1.016, 0)                                         # levantado: dedo arriba
        self.assertEqual(self.touch.log[-1], ("up",))
        self.assertEqual(self.ui.events, [])

    def test_tablet_mode_inside_zone_same_as_before(self):
        self.make()
        self.ctl(LEFT)
        self.pen(1.0, 16); self.pen(1.004, 16)
        kinds = [e[0] for e in self.ui.events]
        self.assertEqual(kinds[0], "tool")
        self.assertIn("pos", kinds); self.assertIn("touch", kinds)
        self.assertEqual(self.touch.log, [])
        self.rt.tick(2.0)                                          # sale de rango
        self.assertEqual(self.ui.events[-1][:2], ("tool", False))

    def test_zone_is_locked_while_touching(self):
        rt = self.make()
        self.ctl(RIGHT)
        self.pen(1.0, 16); self.pen(1.004, 16)
        self.assertEqual(self.touch.log[0][0], "down")
        rt.route.ctl["rects"] = LEFT                               # la ventana cambia con la punta apoyada
        self.pen(1.008, 16)
        self.assertEqual(self.ui.events, [])                       # sigue siendo dedo hasta levantar
        self.pen(1.012, 0)
        self.assertEqual(self.touch.log[-1], ("up",))
        self.assertEqual(self.ui.events[0][:2], ("tool", True))   # ya flotando sobre la zona de lapiz: entra la tableta

    def test_hover_leaving_zone_takes_tool_out(self):
        rt = self.make()
        self.ctl(LEFT)
        self.pen(1.0, 0); self.pen(1.004, 0)
        self.assertEqual(self.ui.events[0][:2], ("tool", True))
        self.ctl(RIGHT, now=1.006)
        self.assertEqual(self.ui.events[-1][:2], ("tool", False))

    def test_helper_dies_back_to_tablet(self):
        rt = self.make()
        self.ctl(RIGHT)
        self.pen(1.0, 16); self.pen(1.004, 16)
        self.assertEqual(self.touch.log[-1][0], "down")
        rt.tick(1.005 + 15)                                        # sin latido: caduca (y sin frames, sale de rango)
        self.assertEqual(self.touch.log[-1], ("up",))
        self.assertIsNone(rt.route.ctl)
        self.pen(20.0, 16); self.pen(20.004, 16)                   # de nuevo, todo a la tableta
        self.assertEqual(self.ui.events[0][:2], ("tool", True))

    def test_invalid_ctl_ignored(self):
        rt = self.make()
        for bad in ({"rects": [[1, 2, 3]]}, {"btn": {"small": {"a": "rm -rf"}}}, {"btn": {"small": {"a": "keys", "codes": [999]}}}, "x"):
            self.send({"ctl": bad}); rt.on_socket(0.5)
        self.assertIsNone(rt.route.ctl)
        self.assertFalse(rt.dead)

    def test_key_combo_and_far(self):
        self.make()
        self.ctl(RIGHT, {"big_up": {"a": "keys", "codes": [29, 44]}, "small": {"a": "click", "b": "right"},
                         "small@far": {"a": "keys", "codes": [189]}})
        for b, d in (("big_up", True), ("big_up", False), ("small", True), ("small", False)):
            self.send({"btn": b, "down": d})
        self.rt.on_socket(1.0)
        self.assertEqual(self.keys.log, [((29, 44), True), ((29, 44), False), ((189,), True), ((189,), False)])
        self.assertEqual(self.ptr.log, [])

    def test_right_click_in_range(self):
        self.make()
        self.ctl(RIGHT, {"small": {"a": "click", "b": "right"}})
        self.pen(1.0, 0); self.pen(1.004, 0)
        self.send({"btn": "small", "down": True}); self.send({"btn": "small", "down": False})
        self.rt.on_socket(1.01)
        self.assertEqual([(c, d) for _, _, c, d in self.ptr.log], [(R.BTN_RIGHT, True), (R.BTN_RIGHT, False)])
        sx, sy = self.rt.to_screen(*self.rt.route.raw)
        self.assertEqual(self.ptr.log[0][:2], (10 * sx, 10 * sy))

    def test_stylus_only_in_tablet_zone(self):
        self.make()
        self.ctl(RIGHT, {"small": {"a": "stylus"}})
        self.pen(1.0, 0); self.pen(1.004, 0)                       # en rango pero en zona de dedo
        self.send({"btn": "small", "down": True}); self.send({"btn": "small", "down": False}); self.rt.on_socket(1.01)
        self.assertFalse([e for e in self.ui.events if e[0] == "btn"])
        self.ctl(LEFT, {"small": {"a": "stylus"}}, now=1.02)
        self.send({"btn": "small", "down": True}); self.rt.on_socket(1.03)
        self.assertIn(("btn", "small", True), self.ui.events)
        self.rt.tick(3.0)                                          # sale de rango con el boton pulsado: se suelta antes del tool out
        evs = [e[:2] for e in self.ui.events if e[0] in ("btn", "tool")]
        self.assertLess(evs.index(("btn", "small")), len(evs) - 1)
        self.assertEqual(evs[-1], ("tool", False))

    def test_eraser_swaps_tool(self):
        self.make()
        self.ctl(LEFT, {"small": {"a": "eraser"}})
        self.pen(1.0, 0); self.pen(1.004, 0)
        self.send({"btn": "small", "down": True}); self.rt.on_socket(1.01)
        tools = [e for e in self.ui.events if e[0] == "tool"]
        self.assertEqual(tools[-2:], [("tool", False, R.BTN_TOOL_PEN), ("tool", True, R.BTN_TOOL_RUBBER)])
        self.send({"btn": "small", "down": False}); self.rt.on_socket(1.02)
        tools = [e for e in self.ui.events if e[0] == "tool"]
        self.assertEqual(tools[-2:], [("tool", False, R.BTN_TOOL_RUBBER), ("tool", True, R.BTN_TOOL_PEN)])

    def test_eraser_waits_for_lift(self):
        self.make()
        self.ctl(LEFT, {"small": {"a": "eraser"}})
        self.pen(1.0, 16); self.pen(1.004, 16)
        n = len([e for e in self.ui.events if e[0] == "tool"])
        self.send({"btn": "small", "down": True}); self.rt.on_socket(1.01)
        self.assertEqual(len([e for e in self.ui.events if e[0] == "tool"]), n)      # con la punta apoyada no cambia
        self.pen(1.02, 0)
        self.assertEqual([e for e in self.ui.events if e[0] == "tool"][-1], ("tool", True, R.BTN_TOOL_RUBBER))

    def test_chord(self):
        self.make()
        self.ctl(RIGHT, {"small": {"a": "keys", "codes": [1]}, "big_up": {"a": "keys", "codes": [2]},
                         "small+big_up": {"a": "helper"}})
        for b, d in (("small", True), ("big_up", True), ("big_up", False), ("small", False)):
            self.send({"btn": b, "down": d})
        self.rt.on_socket(1.0)
        self.assertEqual(self.keys.log, [])
        self.assertEqual(self.sent, [{"run": "small+big_up", "down": True}, {"run": "small+big_up", "down": False}])
        self.send({"btn": "small", "down": True}); self.rt.on_socket(1.1)
        self.assertEqual(self.keys.log, [])                       # con acorde posible se espera al soltar
        self.send({"btn": "small", "down": False}); self.rt.on_socket(1.2)
        self.assertEqual(self.keys.log, [((1,), True), ((1,), False)])

    def test_stale_key_released(self):
        rt = self.make()
        self.ctl(RIGHT, {"big_down": {"a": "keys", "codes": [109]}})
        self.send({"btn": "big_down", "down": True}); rt.on_socket(1.0)
        self.send({"ctl": dict(rects=RIGHT, btn={"big_down": {"a": "keys", "codes": [109]}}, ttl=60)}); rt.on_socket(10.0)
        rt.tick(17.0)
        self.assertEqual(self.keys.log, [((109,), True), ((109,), False)])

    def test_legacy_buttons_released_on_takeover(self):
        rt = self.make()
        self.send({"btn": "big_up", "down": True}); rt.on_socket(0.1)
        self.ctl(RIGHT, now=0.2)
        self.assertEqual(self.keys.log, [("big_up", True), ("big_up", False)])
        self.send({"btn": "big_up", "down": False}); rt.on_socket(0.3)       # su «soltar» ya no duplica nada
        self.assertEqual(len(self.keys.log), 2)

    def test_touch_off_means_tablet_everywhere(self):
        self.make()
        self.ctl([], touch=False)
        self.pen(1.0, 16); self.pen(1.004, 16)
        self.assertEqual(self.ui.events[0][:2], ("tool", True)); self.assertEqual(self.touch.log, [])


class MapperTests(unittest.TestCase):
    def conf(self, text):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "c.conf")
        open(p, "w").write(text)
        return M.Config(p)

    def test_default_conf_parses(self):
        c = M.Config(os.path.join(_here, "desktop", "uke-pen.conf"))
        self.assertEqual(c.errors, [])
        self.assertTrue(c.is_tablet("uke-notes"))
        self.assertFalse(c.is_tablet("firefox"))
        d = c.resolve("firefox")
        # 2-nov: el boton pequeno es SIEMPRE Hex (dictado) en todas las apps, cerca y lejos; «helper» = orden de shell
        hex_cmd = ["sh", "-c", "/home/omarchy/.local/bin/hex dictation toggle"]
        for app in ("firefox", "uke-notes", "app-estudio", "krita"):
            r = c.resolve(app)
            for k in ("small", "small@far"):
                self.assertEqual(r[k], ({"a": "helper"}, hex_cmd), (app, k))
        self.assertEqual(d["big_up"][0], {"a": "keys", "codes": [104]})
        self.assertEqual(d["big_down"][0], {"a": "keys", "codes": [109]})

    def test_actions_and_errors(self):
        c = self.conf("[botones]\npequeno = deshacer\ngrande-arriba = hypr hl.dsp.focus({workspace=\"+1\"})\n"
                      "grande-abajo = comando notify-send hola=1\npequeno+grande-abajo = goma\npequeño.lejos = tecla super+F24\n"
                      "boton-raro = clic\n[app Fire*]\npequeno = ninguna\n[otra]\n")
        r = c.resolve("")
        self.assertEqual(r["small"][0], {"a": "keys", "codes": [29, 44]})
        self.assertEqual(r["big_up"][1], ["hyprctl", "eval", 'hl.dispatch(hl.dsp.focus({workspace="+1"}))'])
        self.assertEqual(r["big_down"][1], ["sh", "-c", "notify-send hola=1"])
        self.assertEqual(r["small+big_down"][0], {"a": "eraser"})
        self.assertEqual(r["small@far"][0], {"a": "keys", "codes": [125, 194]})
        self.assertEqual(c.resolve("firefox")["small"][0], {"a": "none"})
        self.assertEqual(len(c.errors), 2)                          # boton-raro y [otra]
        for bad in ("tecla ctrl+nope", "volar", "comando "):
            with self.assertRaises(ValueError):
                M.parse_action(bad)

    def test_ctl_from_mapper_is_valid_for_daemon(self):
        c = M.Config(os.path.join(_here, "desktop", "uke-pen.conf"))
        btn = {k: v[0] for k, v in c.resolve("uke-notes").items()}
        self.assertIsNotNone(R.valid_ctl({"rects": [], "ptr": [0] * 6, "btn": btn, "reply": "/x", "ttl": 15}))

    MON = {"name": "DSI-1", "x": 0, "y": 0, "width": 3200, "height": 2136, "scale": 2, "transform": 0,
           "activeWorkspace": {"id": 1}, "specialWorkspace": {"id": 0}}

    def test_rects_transform_0(self):
        c = M.Config(os.path.join(_here, "desktop", "uke-pen.conf"))
        cl = [{"class": "uke-notes", "at": [0, 48], "size": [1600, 1020], "workspace": {"id": 1}, "mapped": True, "hidden": False},
              {"class": "uke-notes", "at": [0, 48], "size": [1600, 1020], "workspace": {"id": 2}, "mapped": True, "hidden": False},
              {"class": "firefox", "at": [0, 48], "size": [1600, 1020], "workspace": {"id": 1}, "mapped": True, "hidden": False}]
        self.assertEqual(M.window_rects(cl, [self.MON], c, 0), [[0, 96, 3200, 2136]])

    def test_rects_and_pointer_transform_1(self):
        c = M.Config(os.path.join(_here, "desktop", "uke-pen.conf"))
        mon = dict(self.MON, transform=1)                          # vertical: logico 1068x1600
        cl = [{"class": "uke-notes", "at": [0, 0], "size": [534, 1600], "workspace": {"id": 1}, "mapped": True, "hidden": False}]
        r = M.window_rects(cl, [mon], c, 1)
        # matriz 90: u' = 1 - v, v' = u  ->  la mitad izquierda logica (u' < 0,5) es v > 0,5: la mitad de abajo del panel
        self.assertEqual(r, [[0, 1068, 3200, 2136]])
        P = M.ptr_affine([mon], 1)
        x, y = P[0] * 0 + P[1] * 2136 + P[2], P[3] * 0 + P[4] * 2136 + P[5]     # panel (0, 2136) -> logico (0, 0)
        self.assertAlmostEqual(x, 0, places=3); self.assertAlmostEqual(y, 0, places=3)


if __name__ == "__main__":
    unittest.main()


class DisableRetryTests(unittest.TestCase):
    FakeUI = TP.RuntimeTests.FakeUI
    make = TP.RuntimeTests.make
    send = TP.RuntimeTests.send

    def test_disable_without_ack_is_retried(self):
        rt, spi, ui = self.make()
        self.send(rt, {"connected": True}); self.send(rt, {"attached": False})
        rt.on_socket(1.0)
        self.assertTrue(rt.chip.enabled)
        spi.always_busy = True                                     # el chip no confirma el «desactivar»
        self.send(rt, {"attached": True}); rt.on_socket(2.0)
        rt.tick(2.0 + U.ATTACH_HOLD_S)                             # «pegado» confirmado tras ATTACH_HOLD_S
        self.assertTrue(rt.chip.enabled)
        self.assertEqual(rt.off_tries, 1)
        spi.always_busy = False                                    # vuelve a responder
        rt.tick(3.5 + U.ATTACH_HOLD_S)
        self.assertFalse(rt.chip.enabled)
        self.assertEqual(rt.off_tries, 0)
        self.assertEqual(spi.writes[-1][1], bytes([0xBF, 0x04, 0x00, 0x00, 0x00]))
