#!/usr/bin/env python3
"""lapiz-latana.py — analisis offline del registro de lapiz-latprobe.py (25-oct-2026).

Mide, en CLOCK_MONOTONIC:
  * HCI -> busctl: cada informe de presion (14 B) desde que llega por HCI hasta que lo ve busctl monitor (= lo que lee uke_lapiz_ble.py)
  * busctl -> uinput: cada cambio de presion BLE hasta el ABS_PRESSURE correspondiente del nodo «uke Focus Pen»
  * contacto del chip (BTN_TOUCH 1) frente a la primera presion BLE > 0 por HCI: cuanto se adelanta/atrasa la presion
  * cadencia de los paquetes de posicion (huecos entre SYN con ABS_X/Y) y temblor (desviacion de la posicion respecto a una recta local)
Uso: lapiz-latana.py registro [traza LAPIZ_TRACE]
"""
import struct, sys

EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
ABS_X, ABS_Y, ABS_PRESSURE, BTN_TOUCH, BTN_TOOL_PEN = 0, 1, 0x18, 0x14A, 0x140


def pct(v, q):
    if not v:
        return float("nan")
    v = sorted(v)
    return v[min(len(v) - 1, int(q / 100 * len(v)))]


def summary(name, v, unit="ms", k=1000):
    if not v:
        print("%-44s sin datos" % name)
        return
    print("%-44s n=%-5d p50=%7.1f p90=%7.1f p99=%7.1f max=%7.1f %s" % (name, len(v), pct(v, 50) * k, pct(v, 90) * k, pct(v, 99) * k, max(v) * k, unit))


EPOCH_DELTA = 0x00dcddb30f2f8000     # btsnoop: us desde el año 0 -> us desde 1970


def load_btsnoop(path, off_rt):
    """Notificaciones ATT (opcode 0x1B) recibidas (ACL RX = 5 en el formato «monitor» de btmon -w) -> [(t_monotonic, handle, valor)]."""
    out = []
    try:
        raw = open(path, "rb").read()
    except OSError:
        return out
    p = 16
    while p + 24 <= len(raw):
        olen, ilen, flags, drops, ts = struct.unpack(">IIIIq", raw[p:p + 24])
        pkt = raw[p + 24:p + 24 + ilen]
        p += 24 + ilen
        if (flags & 0xFFFF) == 5 and len(pkt) >= 11 and pkt[6:8] == b"\x04\x00" and pkt[8] == 0x1B:
            out.append(((ts - EPOCH_DELTA) / 1e6 - off_rt, struct.unpack("<H", pkt[9:11])[0], pkt[11:]))
    return out


def load(path):
    E, B, H = [], [], []
    off_rt = None
    for ln in open(path):
        p = ln.split()
        if p and p[0] == "#" and "offset_rt" in p:
            off_rt = float(p[p.index("offset_rt") + 1])
        if not p or p[0].startswith("#"):
            continue
        if p[0] == "E":
            E.append((float(p[1]), int(p[2]), int(p[3]), int(p[4])))
        elif p[0] == "B":
            B.append((float(p[1]), p[2], bytes.fromhex(p[3])))
        elif p[0] == "H":
            H.append((float(p[1]), int(p[2], 16), bytes.fromhex(p[3])))
    if not H and off_rt is not None:
        H = load_btsnoop(path + ".btsnoop", off_rt)
    return E, B, H


def main(path):
    E, B, H = load(path)
    print("eventos uinput %d, busctl %d, HCI %d" % (len(E), len(B), len(H)))
    hp = [(t, int.from_bytes(d[0:2], "little")) for t, h, d in H if len(d) == 14]
    bp = [(t, int.from_bytes(d[0:2], "little")) for t, c, d in B if len(d) == 14]
    # HCI -> busctl: emparejar en orden (mismos valores, misma secuencia)
    d_hb, j = [], 0
    for t, v in bp:
        while j < len(hp) and (hp[j][1] != v or hp[j][0] > t):
            j += 1
        if j < len(hp):
            d_hb.append(t - hp[j][0]); j += 1
    summary("HCI -> busctl (informe de presion)", d_hb)
    if len(hp) > 1:
        gaps = [b[0] - a[0] for a, b in zip(hp, hp[1:]) if b[0] - a[0] < 1]
        summary("intervalo entre informes HCI (<1 s)", gaps)
    # busctl -> uinput ABS_PRESSURE (solo cuando cambia el valor emitido y no es el suelo)
    up = [(t, v) for t, ty, c, v in E if ty == EV_ABS and c == ABS_PRESSURE]
    d_bu, j = [], 0
    for t, v in up:
        if v <= 100:
            continue
        k = max((i for i in range(len(bp)) if bp[i][1] == v and bp[i][0] <= t + 0.0005), default=None)
        if k is not None and t - bp[k][0] < 5:
            d_bu.append(t - bp[k][0])
    summary("busctl -> uinput (ABS_PRESSURE > suelo)", d_bu)
    # contacto del chip frente a la presion BLE
    touch_on = [t for t, ty, c, v in E if ty == EV_KEY and c == BTN_TOUCH and v == 1]
    touch_off = [t for t, ty, c, v in E if ty == EV_KEY and c == BTN_TOUCH and v == 0]
    onsets = [b[0] for a, b in zip(hp, hp[1:]) if a[1] == 0 and b[1] > 0]       # comienzo de cada tramo de presion BLE > 0 (HCI)
    lead, floor_ms, cold = [], [], []
    for t0 in touch_on:
        prev = [o for o in onsets if o <= t0 + 0.05]
        if prev and t0 - prev[-1] < 1.0:
            lead.append(prev[-1] - t0)
            if not any(t0 - 0.5 < t < prev[-1] for t, ty, c, v in E):
                cold.append(t0 - prev[-1])                               # sin ningun evento del lapiz en los 0,5 s previos: trazo «en frio»
        firstu = next((t for t, v in up if t >= t0 and v > 100), None)
        off = next((t for t in touch_off if t > t0), None)
        if firstu is not None and (off is None or firstu < off):
            floor_ms.append(firstu - t0)
    summary("presion BLE (HCI) - contacto chip (>0: tarde)", lead)
    summary("tiempo en el suelo de presion tras tocar", floor_ms)
    summary("presion BLE -> punta, trazos en frio", cold)
    print("trazos (BTN_TOUCH 1): %d" % len(touch_on))
    # paquetes de posicion
    pk, cur, t_cur = [], {}, None
    for t, ty, c, v in E:
        if ty == EV_ABS and c in (ABS_X, ABS_Y):
            cur[c] = v; t_cur = t
        elif ty == EV_SYN and c == 0 and cur:
            pk.append((t, cur.get(ABS_X), cur.get(ABS_Y))); cur = {}
    gaps = [b[0] - a[0] for a, b in zip(pk, pk[1:]) if b[0] - a[0] < 0.3]
    summary("intervalo entre paquetes de posicion", gaps)
    # temblor: residuo respecto a la media de vecinos (+-2), en px, solo con punta apoyada
    down, segs, seg = False, [], []
    evs = sorted([(t, "p", x, y) for t, x, y in pk] + [(t, "t", v, 0) for t, ty, c, v in E if ty == EV_KEY and c == BTN_TOUCH])
    for t, k, a, b in evs:
        if k == "t":
            if seg:
                segs.append(seg)
            seg, down = [], bool(a)
        elif down and a is not None and b is not None:
            seg.append((t, a, b))
    if seg:
        segs.append(seg)
    res = []
    for s in segs:
        for i in range(2, len(s) - 2):
            mx = sum(p[1] for p in s[i - 2:i + 3]) / 5
            my = sum(p[2] for p in s[i - 2:i + 3]) / 5
            res.append(((s[i][1] - mx) ** 2 + (s[i][2] - my) ** 2) ** 0.5)
    summary("temblor: |pos - media de 5 vecinos|", res, "px", 1)
    steps = []
    for s in segs:
        for a, b in zip(s, s[1:]):
            steps.append(((b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) ** 0.5)
    summary("paso entre paquetes con punta", steps, "px", 1)


def trace(path):
    """Traza LAPIZ_TRACE del demonio: «F irq poll escrito en_rango tocando» y «R t fin ok»."""
    irq_w, poll_w, rearms = [], [], []
    for ln in open(path):
        p = ln.split()
        if p and p[0] == "F" and float(p[1]) > 0:
            irq_w.append(float(p[3]) - float(p[1])); poll_w.append(float(p[3]) - float(p[2]))
        elif p and p[0] == "R":
            rearms.append(float(p[2]) - float(p[1]))
    summary("IRQ del chip -> evento uinput escrito", irq_w)
    summary("  de ello, lectura SPI + decodificacion + escritura", poll_w)
    summary("rearmes (duracion del bloqueo)", rearms)


if __name__ == "__main__":
    main(sys.argv[1])
    if len(sys.argv) > 2:
        trace(sys.argv[2])
