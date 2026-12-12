#!/usr/bin/python3
# hypr-sesiones-captura.py — cuenta las sesiones de captura (screenshare) vivas dentro de Hyprland, SOLO LECTURA.
# Corre EN la tablet como root:  python3 -I hypr-sesiones-captura.py [PID]
# Lee /proc/PID/mem (no para el proceso ni lo engancha). Offsets SOLO para Hyprland 0.57.2-12 de Omarchy (aarch64,
# BuildID 02440d05…) + hyprutils 0.14.4: el simbolo `Screenshare::mgr()::manager` sale de `nm -D -C /usr/bin/Hyprland`
# y el layout de CScreenshareSession de src/managers/screenshare/ScreenshareManager.hpp:48-112 (v0.57.2).
# Si cambia el binario, rehaz MGR_OFF y comprueba que el nombre de la salida («DSI-1») sale en la tabla.
# Origen: docs/informes/pantalla-gpu/CAPTURA-HYPRLAND-20261206.md
import collections, struct, subprocess, sys

MGR_OFF = 0xFAFB98  # Screenshare::mgr()::manager (UP<CScreenshareManager>) en 0.57.2-12
TYPES = {0: "none", 1: "monitor", 2: "window", 3: "region", 4: "workspace"}
pid = int(sys.argv[1]) if len(sys.argv) > 1 else int(subprocess.run(["pgrep", "-x", "Hyprland"], capture_output=True, text=True).stdout.split()[0])
base = next(int(l.split()[0].split("-")[0], 16) for l in open(f"/proc/{pid}/maps")
            if l.split()[-1].endswith("/Hyprland") and int(l.split()[2], 16) == 0)
mem = open(f"/proc/{pid}/mem", "rb", 0)
def rd(a, n): mem.seek(a); return mem.read(n)
def q(a): return struct.unpack("<Q", rd(a, 8))[0]
mgr = q(base + MGR_OFF + 8)  # CUniquePointer = {impl_, m_data}
vecs = {}
for i, name in enumerate(["m_sessions", "m_cursorSessions", "m_pendingFrames", "m_managedSessions"]):
    b, e, _ = struct.unpack("<QQQ", rd(mgr + 24 * i, 24))
    vecs[name] = [struct.unpack("<QQ", rd(b + 16 * k, 16)) for k in range((e - b) // 16)]  # WP/UP = {impl_, m_data}
    print(f"{name}: {len(vecs[name])}")
tab = collections.Counter(); clients = collections.Counter()
for impl, data in vecs["m_sessions"]:
    if not impl or not q(impl + 16):  # impl_base::_data == nullptr -> sesion ya destruida
        continue
    w = rd(data, 0x152)
    box = tuple(round(v) for v in struct.unpack("<4d", w[0xA8:0xC8]))  # m_captureBox, ya escalado a px fisicos
    namep, namel = struct.unpack("<QQ", w[0xD8:0xE8])
    name = rd(namep, min(namel, 64)).decode(errors="replace")
    tab[(TYPES.get(w[0x71], w[0x71]), "parada" if w[0x70] else "activa", box, name, "stale" if w[0x151] else "viva")] += 1
    clients[struct.unpack("<Q", w[0xD0:0xD8])[0]] += 1
for k, v in tab.most_common():
    print(f"{v:6d}  tipo={k[0]} {k[1]} caja={k[2]} salida/titulo={k[3]!r} {k[4]}")
print(f"clientes wl distintos: {len(clients)}")
