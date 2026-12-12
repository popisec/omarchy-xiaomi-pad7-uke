#!/usr/bin/env python3
"""lapiz-latprobe.py — sonda PASIVA de latencia del Focus Pen (25-oct-2026). Solo lee: no toca uke-touchd ni uke-lapiz.

Registra a la vez, todo en CLOCK_MONOTONIC (s):
  E  eventos del nodo uinput «uke Focus Pen» (EVIOCSCLOCKID monotonic): «E t tipo codigo valor»
  B  llegada de cada linea de `busctl monitor` con un Value del lapiz (lo mismo que lee uke_lapiz_ble.py): «B t char hex»
  y aparte <fichero>.btsnoop (btmon -w): notificaciones ATT recibidas por HCI; lapiz-latana.py las pasa a monotonic con offset_rt
Uso: lapiz-latprobe.py [segundos] [fichero]. Analisis offline: lapiz-latana.py fichero.
"""
import fcntl, os, re, select, signal, struct, subprocess, sys, time

SEC = float(sys.argv[1]) if len(sys.argv) > 1 else 60
OUT = sys.argv[2] if len(sys.argv) > 2 else "/root/lapiz-latprobe.log"
DEV_PATH = "/org/bluez/hci0/dev_70_61_EE_DE_A9_C1"
MATCH = "type='signal',sender='org.bluez',interface='org.freedesktop.DBus.Properties',member='PropertiesChanged',path_namespace='%s'" % DEV_PATH
SNOOP = OUT + ".btsnoop"

dev = None
for blk in open("/proc/bus/input/devices").read().split("\n\n"):
    if 'Name="uke Focus Pen"' in blk:
        m = re.search(r"event(\d+)", blk)
        dev = "/dev/input/event" + m.group(1) if m else None
if not dev:
    sys.exit("no existe el nodo 'uke Focus Pen'")
efd = os.open(dev, os.O_RDONLY | os.O_NONBLOCK)
fcntl.ioctl(efd, 0x400445a0, struct.pack("i", 1))          # EVIOCSCLOCKID = CLOCK_MONOTONIC

off_rt = time.clock_gettime(time.CLOCK_REALTIME) - time.monotonic()     # realtime - monotonic (para btmon)
bus = subprocess.Popen(["busctl", "--json=short", "monitor", "--match", MATCH], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
bfd = bus.stdout.fileno()
os.set_blocking(bfd, False)
bt = subprocess.Popen(["btmon", "-w", SNOOP], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))      # SIGTERM/SIGINT: se cierra el registro y se paran busctl/btmon
VAL = re.compile(rb'(service\w+/char\w+)".*?"Value":\{"type":"ay","data":\[([0-9,]*)\]')
end = time.monotonic() + SEC
buf = b""
ne = nb = 0
f = open(OUT, "w")
try:
    f.write("# dispositivo %s offset_rt %.6f\n" % (dev, off_rt))
    while time.monotonic() < end:
        r, _, _ = select.select([efd, bfd], [], [], 0.5)
        now = time.monotonic()
        if bfd in r:
            try:
                chunk = os.read(bfd, 262144)
            except BlockingIOError:
                chunk = b""
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                m = VAL.search(ln)
                if m:
                    data = bytes(int(x) for x in m.group(2).split(b",") if x)
                    f.write("B %.6f %s %s\n" % (now, m.group(1).decode(), data.hex())); nb += 1
        if efd in r:
            try:
                data = os.read(efd, 24 * 256)
            except BlockingIOError:
                data = b""
            for i in range(0, len(data) - 23, 24):
                sec, usec, t, c, v = struct.unpack("qqHHi", data[i:i + 24])
                f.write("E %.6f %d %d %d\n" % (sec + usec / 1e6, t, c, v)); ne += 1
finally:
    f.close()
    bus.terminate(); bt.terminate()
    bt.wait(3)
print("eventos uinput %d, lineas busctl %d -> %s (+ %s)" % (ne, nb, OUT, SNOOP))
