#!/usr/bin/env python3
"""ventana-eventos.py <log> — ventana GTK4 (clase uke.penprueba) que apunta cada evento de entrada que recibe, una linea JSON:
tipo (touch-begin, button-press, motion, key-press, proximity-in...), fuente del dispositivo (TOUCHSCREEN, PEN, MOUSE, KEYBOARD),
posicion en la superficie, boton y tecla. La usa prueba-dedo.py para ver que el lapiz como dedo «reacciona» (27-oct-2026)."""
import json, sys, time

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

GLib.set_prgname("uke.penprueba")          # app_id de Wayland = clase en Hyprland (sin bus de sesion no sale del Gtk.Application)

LOG = open(sys.argv[1], "a", buffering=1)
SKIP = {Gdk.EventType.ENTER_NOTIFY, Gdk.EventType.LEAVE_NOTIFY, Gdk.EventType.FOCUS_CHANGE}


def on_event(c, e=None):
    e = e or c.get_current_event()           # PyGObject entrega el GdkEvent como None en esta senal
    if e is None:
        return False
    t = e.get_event_type()
    if t in SKIP:
        return False
    d = {"t": round(time.monotonic(), 4), "ev": t.value_nick}
    dev = e.get_device()
    if dev is not None:
        d["src"] = dev.get_source().value_nick
    ok, x, y = e.get_position()
    if ok:
        d["x"], d["y"] = round(x), round(y)
    if t in (Gdk.EventType.BUTTON_PRESS, Gdk.EventType.BUTTON_RELEASE):
        d["btn"] = e.get_button()
    if t in (Gdk.EventType.KEY_PRESS, Gdk.EventType.KEY_RELEASE):
        d["key"] = Gdk.keyval_name(e.get_keyval())
        d["ctrl"] = bool(e.get_modifier_state() & Gdk.ModifierType.CONTROL_MASK)
    tool = e.get_device_tool()
    if tool is not None:
        d["tool"] = tool.get_tool_type().value_nick
    LOG.write(json.dumps(d) + "\n")
    return False


def activate(app):
    w = Gtk.ApplicationWindow(application=app, title="uke-pen-prueba")
    w.set_child(Gtk.Label(label="prueba del lapiz: toca aqui"))
    c = Gtk.EventControllerLegacy()
    c.connect("event", on_event)
    w.add_controller(c)
    w.present()


app = Gtk.Application(application_id="uke.penprueba")
app.connect("activate", activate)
app.run([])
