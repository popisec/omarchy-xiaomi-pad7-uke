#!/usr/bin/env python3
"""thp-decode.py — decodificador de referencia del frame THP NT36532.

Valida el framing (cabecera + head/body checksums, reglas de
RE-TOUCH-MT-LAYOUT.md) con longitud DINAMICA (total = 0x18+w3, sin asumir
5176) y extrae los blobs del cuerpo segun la geometria del HAL
(lib-touchreport copy_frame_data_from_mmap @0xd920c):

  F[0..0xC9]      cabecera fija 202 B (id@+4, magic@+8, ~id@+12, ~magic@+16,
                                       head-cksum cobija F[0x18..0x25])
  F+0xCA          blobA: u16[node]  (mutual 40x60=2400, 4800 B)
  +16 B fijos     (dos u64: contadores del frame)
  blobB: u16[snode] (self 40+60=100, 200 B)
  +38 B fijos     (struct 0x26)
  blobC: u16[nnode] (noise 240, 480 B)
  +12 B cola      (u64 + u32)

Total con ini de fabrica (2400/100/240): 5748 B => w3 = 5724.
NO hay records de punto en el frame: los dedos se computan en el HAL por
procesado de imagen (compute_points_core -> match/process_finger @0x95710);
el x10 (super_resolution) se aplica despues, en alg_input_report @0x98f60.

Uso:
  thp-decode.py <frame.bin> [--node N --snode N --nnode N] [--map]
  thp-decode.py --selftest
"""
import struct
import sys

MAGICS = (0x509, 0x4BF)
HEAD_OFF = 0x18
BLOBA_OFF = 0xCA
GAP1 = 16
GAP2 = 0x26
TAIL = 12


def check_frame(f):
    """Devuelve (ok, msgs, w3). Longitud dinamica: total = 0x18+w3."""
    if len(f) < HEAD_OFF + 4:
        return False, ["corto: %d" % len(f)], 0
    if f[0] == 0xFF:
        return True, ["frame vacio (F[0]==0xFF)"], 0
    idv = struct.unpack("<H", f[4:6])[0]
    magic = struct.unpack("<I", f[8:12])[0]
    nid = struct.unpack("<H", f[12:14])[0]
    nmagic = struct.unpack("<I", f[16:20])[0]
    if magic not in MAGICS or nid != (idv ^ 0xFFFF) \
            or nmagic != (magic ^ 0xFFFFFFFF):
        return False, ["cabecera mala: id=%04x magic=%x ~id=%04x ~magic=%08x"
                       % (idv, magic, nid, nmagic)], 0
    out = ["cabecera ok: id=%04x magic=%03x" % (idv, magic)]
    w3 = struct.unpack("<H", f[0x1B:0x1D])[0]
    total = HEAD_OFF + w3
    if w3 < 4 or total > len(f):
        return False, out + ["len mala: w3=%d total=%d buflen=%d"
                             % (w3, total, len(f))], w3
    out.append("w3=%d (total %d)" % (w3, total))
    ok = True
    hsum = sum(f[0x18:0x26]) & 0xFFFF
    hstored = struct.unpack("<H", f[0x26:0x28])[0]
    if hsum != hstored:
        ok = False
        out.append("HEAD-CKSUM MAL: calc=%04x stored=%04x" % (hsum, hstored))
    else:
        out.append("head-cksum ok (%04x)" % hsum)
    bsum = struct.unpack("<H", f[0x18:0x1A])[0]
    p = 0x1A
    end = total - 4
    while p + 1 < end:
        bsum = (bsum + struct.unpack("<H", f[p:p + 2])[0]) & 0xFFFFFFFF
        p += 2
    bstored = struct.unpack("<I", f[end:end + 4])[0]
    if bsum != bstored:
        ok = False
        out.append("BODY-CKSUM MAL: calc=%08x stored=%08x" % (bsum, bstored))
    else:
        out.append("body-cksum ok (%08x)" % bsum)
    return ok, out, w3


def split_blobs(f, total, node, snode, nnode):
    """Corta los blobs segun la geometria del HAL. Devuelve dict o None."""
    need = BLOBA_OFF + 2 * (node + snode + nnode) + GAP1 + GAP2 + TAIL
    if need != total:
        return None, ("geometria no cuadra: frame total=%d vs 0xca+2*(%d+%d+%d)"
                      "+16+38+12=%d" % (total, node, snode, nnode, need))
    p = BLOBA_OFF
    a = f[p:p + 2 * node]
    p += 2 * node
    gap1 = f[p:p + GAP1]
    p += GAP1
    b = f[p:p + 2 * snode]
    p += 2 * snode
    gap2 = f[p:p + GAP2]
    p += GAP2
    c = f[p:p + 2 * nnode]
    p += 2 * nnode
    tail = f[p:p + TAIL]
    ua = struct.unpack("<%dH" % node, a)
    ub = struct.unpack("<%dH" % snode, b)
    uc = struct.unpack("<%dH" % nnode, c)
    return {"mutual": ua, "self": ub, "noise": uc, "gap1": gap1,
            "gap2": gap2, "tail": tail}, None


def stats(name, u):
    return ("%s: n=%d min=%d max=%d mean=%.1f nonzero=%d"
            % (name, len(u), min(u), max(u), sum(u) / len(u),
               sum(1 for v in u if v)))


def build_frame(node=2400, snode=100, nnode=240, seed=1):
    """Fabrica un frame sintetico valido (u16 pseudoaleatorios deterministas)."""
    import random
    rnd = random.Random(seed)
    total = BLOBA_OFF + 2 * (node + snode + nnode) + GAP1 + GAP2 + TAIL
    w3 = total - HEAD_OFF
    f = bytearray(total)
    struct.pack_into("<H", f, 4, 0x1234)
    struct.pack_into("<I", f, 8, 0x509)
    struct.pack_into("<H", f, 12, 0x1234 ^ 0xFFFF)
    struct.pack_into("<I", f, 16, 0x509 ^ 0xFFFFFFFF)
    struct.pack_into("<H", f, 0x1B, w3)
    for i in range(0x18, 0x26):
        f[i] = rnd.randrange(256)
    # repara w3 machacado por el relleno (bytes 0x1b,0x1c)
    struct.pack_into("<H", f, 0x1B, w3)
    hsum = sum(f[0x18:0x26]) & 0xFFFF
    struct.pack_into("<H", f, 0x26, hsum)
    for i in range(0x28, total - 4):
        f[i] = rnd.randrange(256)
    bsum = struct.unpack("<H", f[0x18:0x1A])[0]
    p = 0x1A
    end = total - 4
    while p + 1 < end:
        bsum = (bsum + struct.unpack("<H", f[p:p + 2])[0]) & 0xFFFFFFFF
        p += 2
    struct.pack_into("<I", f, end, bsum)
    return bytes(f)


def selftest():
    fails = []

    def t(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    f = build_frame()
    t("sintetico tamano 5748", len(f) == 5748)
    ok, msgs, w3 = check_frame(f)
    t("sintetico valido w3=5724", ok and w3 == 5724)
    blobs, err = split_blobs(f, 0x18 + w3, 2400, 100, 240)
    t("blobs cuadran 2400/100/240", blobs is not None and err is None)
    g = bytearray(f)
    g[100] ^= 1
    t("byte corrupto => body mal", not check_frame(bytes(g))[0])
    g = bytearray(f)
    g[0x1A] ^= 1
    ok2, m2, _ = check_frame(bytes(g))
    t("head corrupto => head mal", not ok2 and any("HEAD" in m for m in m2))
    g = bytearray(f)
    struct.pack_into("<I", g, 8, 0x123)
    t("magic malo => rechazo", not check_frame(bytes(g))[0])
    g = bytearray(f)
    g[0] = 0xFF
    t("frame vacio aceptado", check_frame(bytes(g))[0])
    blobs2, err2 = split_blobs(f, 0x18 + w3, 2400, 100, 100)
    t("geometria mala detectada", blobs2 is None and err2 is not None)
    t("corto rechazado", not check_frame(b"\x00" * 100)[0])
    print("stats:", stats("mutual", blobs["mutual"]))
    print("%d fallos" % len(fails))
    return 1 if fails else 0


def main(argv):
    if "--selftest" in argv:
        sys.exit(selftest())
    if len(argv) < 2 or argv[1].startswith("--"):
        print(__doc__)
        return 2
    node = snode = nnode = None
    showmap = "--map" in argv
    args = [a for a in argv[1:] if a != "--map"]
    path = args[0]
    kv = dict(a.split("=") for a in args[1:] if "=" in a)
    node = int(kv.get("--node", 2400))
    snode = int(kv.get("--snode", 100))
    nnode = int(kv.get("--nnode", 240))
    f = open(path, "rb").read()
    ok, msgs, w3 = check_frame(f)
    print("\n".join(msgs))
    if not ok or w3 == 0:
        return 1 if not ok else 0
    total = HEAD_OFF + w3
    blobs, err = split_blobs(f, total, node, snode, nnode)
    if err:
        print(err)
        return 1
    print("blobs: mutual@0xca self@0x%x noise@0x%x total=%d"
          % (BLOBA_OFF + 2 * node + GAP1,
             BLOBA_OFF + 2 * node + GAP1 + 2 * snode + GAP2, total))
    print(stats("mutual", blobs["mutual"]))
    print(stats("self  ", blobs["self"]))
    print(stats("noise ", blobs["noise"]))
    print("gap1=%s gap2=%s tail=%s"
          % (blobs["gap1"].hex(), blobs["gap2"].hex(), blobs["tail"].hex()))
    if showmap and node == 2400:
        mu = blobs["mutual"]
        mx = max(mu) or 1
        chars = " .:-=+*#%@"
        print("mapa mutual 60x40 (diezmado a 60x20):")
        for r in range(0, 40, 2):
            print("".join(chars[mu[r * 60 + c] * 9 // mx] for c in range(60)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
