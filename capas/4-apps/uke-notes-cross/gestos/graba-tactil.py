#!/usr/bin/env python3
"""Graba en modo PASIVO (sin EVIOCGRAB) los eventos del tactil y del lapiz: t_evento tipo codigo valor por linea.
Uso: graba-tactil.py SALIDA SEGUNDOS   (notas-gestos, 2-nov-2026)"""
import glob, os, select, struct, sys, time
FMT = "llHHi"; SZ = struct.calcsize(FMT)
fds = {}
for d in glob.glob("/sys/class/input/event*"):
    try:
        name = open(d + "/device/name").read().strip()
    except OSError:
        continue
    if "touchscreen" in name.lower() or "pen" in name.lower() or "stylus" in name.lower():
        fds[os.open("/dev/input/" + os.path.basename(d), os.O_RDONLY | os.O_NONBLOCK)] = name
out = open(sys.argv[1], "w")
for fd, n in fds.items():
    out.write(f"# fd{fd} {n}\n")
end = time.monotonic() + float(sys.argv[2])
p = select.poll()
for fd in fds: p.register(fd, select.POLLIN)
while time.monotonic() < end:
    for fd, _ in p.poll(200):
        data = os.read(fd, SZ * 256)
        for i in range(0, len(data) - SZ + 1, SZ):
            s, us, t, c, v = struct.unpack_from(FMT, data, i)
            if t in (0, 1, 3):
                out.write(f"{fd} {s + us / 1e6:.6f} {t} {c} {v}\n")
out.close()
