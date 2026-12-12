#!/usr/bin/env python3
# osk-touch-tap.py (26-oct-2026): avisa al OSK de los contactos tactiles reales.
# Lee los dispositivos multitouch (bit ABS_MT_TRACKING_ID en /proc/bus/input/devices; la tablet tiene el
# NT36532 y el lapiz no cuenta) y escribe por stdout, una linea por evento:
#   ok <nodos>     lectura en marcha
#   down           un dedo toca la pantalla (primer contacto de un gesto)
#   multi          se suma un segundo dedo: es un gesto de varios dedos, no un toque de campo
#   err <motivo>   no hay dispositivo o no se puede leer (el OSK vuelve al comportamiento anterior)
#   tap <fx> <fy>  (10-dic-2026) un toque corto de un dedo (<450 ms, sin arrastrar) ya levantado, en fracciones
#                  0..1 del panel en su orientacion NATIVA; Service.qml lo gira con el transform del monitor y, si
#                  cae dentro de la ventana activa con un campo ya activo y el teclado oculto, lo saca.
# Solo lee; no inyecta nada. Lo relanza Service.qml cada vez que udev cambia los dispositivos de entrada.
import fcntl, os, re, select, struct, sys, time

FMT = "llHHi"                 # struct input_event (time_t de 64 bits en aarch64)
SZ = struct.calcsize(FMT)
EV_ABS = 3
ABS_MT_TRACKING_ID = 57
ABS_MT_POSITION_X, ABS_MT_POSITION_Y = 53, 54
TAP_MS = 450
TAP_MOVE = 0.02             # fraccion del lado mayor


def abs_max(fd, code):
    # EVIOCGABS(code) = _IOR('E', 0x40+code, struct input_absinfo[24 B]) -> value, min, max, ...
    req = (2 << 30) | (24 << 16) | (ord("E") << 8) | (0x40 + code)
    try:
        _, lo, hi, _, _, _ = struct.unpack("6i", fcntl.ioctl(fd, req, b"\0" * 24))
        return lo, hi
    except OSError:
        return 0, 0


def emit(s):
    sys.stdout.write(s + "\n")
    sys.stdout.flush()


def touch_nodes():
    nodes = []
    try:
        data = open("/proc/bus/input/devices").read()
    except OSError:
        return nodes
    for block in data.split("\n\n"):
        m_abs = re.search(r"^B: ABS=([0-9a-fA-F ]+)$", block, re.M)
        if not m_abs:
            continue
        val = 0
        for w in m_abs.group(1).split():
            val = (val << 64) | int(w, 16)
        if not (val >> ABS_MT_TRACKING_ID) & 1:
            continue
        m_h = re.search(r"^H: Handlers=(.*)$", block, re.M)
        for tok in (m_h.group(1).split() if m_h else []):
            if re.fullmatch(r"event\d+", tok):
                nodes.append("/dev/input/" + tok)
    return nodes


def main():
    fds = {}
    for n in touch_nodes():
        try:
            fds[os.open(n, os.O_RDONLY)] = n
        except OSError as e:
            emit("err %s: %s" % (n, e.strerror))
    if not fds:
        emit("err sin-dispositivo-multitouch")
        return 1
    emit("ok " + " ".join(fds.values()))
    rng = {fd: (abs_max(fd, ABS_MT_POSITION_X), abs_max(fd, ABS_MT_POSITION_Y)) for fd in fds}
    contacts = 0
    # posicion del ultimo contacto por dispositivo (el orden SLOT/TRACKING_ID/POSITION dentro del fotograma varia segun
    # el driver: la posicion inicial se toma al cerrar el fotograma, en SYN_REPORT)
    cur = {fd: [None, None] for fd in fds}
    g = {"fd": None, "t": 0.0, "x0": None, "y0": None, "multi": False, "open": False}
    while fds:
        try:
            ready, _, _ = select.select(list(fds), [], [])
        except (OSError, ValueError):
            break
        for fd in ready:
            try:
                buf = os.read(fd, SZ * 16)
            except OSError:
                buf = b""
            if not buf:
                os.close(fd)
                del fds[fd]
                continue
            for off in range(0, len(buf) - SZ + 1, SZ):
                _, _, typ, code, val = struct.unpack_from(FMT, buf, off)
                if typ == EV_ABS and code == ABS_MT_TRACKING_ID:
                    if val >= 0:
                        contacts += 1
                        if contacts == 1:
                            emit("down")
                            g.update(fd=fd, t=time.monotonic(), x0=None, y0=None, multi=False, open=True)
                        elif contacts == 2:
                            emit("multi")
                            g["multi"] = True
                    else:
                        contacts = max(0, contacts - 1)
                        if contacts == 0 and g["open"] and g["fd"] == fd:
                            g["open"] = False
                            x, y = cur.get(fd, [None, None])
                            (xl, xh), (yl, yh) = rng.get(fd, ((0, 0), (0, 0)))
                            if (not g["multi"] and None not in (x, y, g["x0"], g["y0"]) and xh > xl and yh > yl
                                    and (time.monotonic() - g["t"]) * 1000 <= TAP_MS):
                                fx0, fy0 = (g["x0"] - xl) / (xh - xl), (g["y0"] - yl) / (yh - yl)
                                fx, fy = (x - xl) / (xh - xl), (y - yl) / (yh - yl)
                                if max(abs(fx - fx0), abs(fy - fy0)) <= TAP_MOVE:
                                    emit("tap %.4f %.4f" % (fx, fy))
                elif typ == EV_ABS and code in (ABS_MT_POSITION_X, ABS_MT_POSITION_Y) and contacts <= 1:
                    cur.setdefault(fd, [None, None])[0 if code == ABS_MT_POSITION_X else 1] = val
                elif typ == 0 and g["open"] and g["fd"] == fd and g["x0"] is None:   # SYN_REPORT
                    g["x0"], g["y0"] = cur.get(fd, [None, None])
    return 1


if __name__ == "__main__":
    sys.exit(main())
