#!/usr/bin/env python3
"""frame-scan.py — valida un frame THP NT36532 de 5176 B (0x1438) contra el
layout verificado en RE-TOUCH-MT-LAYOUT.md (17-oct-2026).

Uso:
  frame-scan.py <frame.bin> [--dump-points]      # fichero de 5176 B exactos
  frame-scan.py --scan <mmap.bin>                # busca frames por la cabecera

Chequeos (todos HECHO, ver informe):
  cabecera F[0..0x17]: id u16 @F+4, magic u32 @F+8 (0x509/0x4BF),
                       ~id @F+12, ~magic @F+16 (o F[0]==0xFF = frame vacio)
  cuerpo en F+0x18, len w3 = u16LE @F+0x1b (>=4), total = 0x18+w3
  head-cksum: sum(bytes F[0x18..0x25]) == u16LE @F[0x26]   (suma plana)
  body-cksum: u16LE(F[0x18]) + sum(u16LE F[0x1a..F+0x18+w3-5 paso 2))
              == u32LE @F[0x18+w3-4]
"""
import struct
import sys

MAGICS = (0x509, 0x4BF)
FRAME_LEN = 0x1438


def check_frame(f, verbose=True):
    ok = True
    out = []
    if len(f) < FRAME_LEN:
        return False, ["corto: %d < %d" % (len(f), FRAME_LEN)]
    if f[0] == 0xFF:
        return True, ["frame vacio (F[0]==0xFF)"]
    idv = struct.unpack("<H", f[4:6])[0]
    magic = struct.unpack("<I", f[8:12])[0]
    nid = struct.unpack("<H", f[12:14])[0]
    nmagic = struct.unpack("<I", f[16:20])[0]
    if magic not in MAGICS or nid != (idv ^ 0xFFFF) or nmagic != (magic ^ 0xFFFFFFFF):
        return False, ["cabecera mala: id=%04x magic=%x ~id=%04x ~magic=%08x"
                       % (idv, magic, nid, nmagic)]
    out.append("cabecera ok: id=%04x magic=%03x" % (idv, magic))
    w3 = struct.unpack("<H", f[0x1B:0x1D])[0]
    if w3 < 4 or 0x18 + w3 > len(f):
        return False, out + ["len mala: w3=%d" % w3]
    out.append("w3=%d (total %d)" % (w3, 0x18 + w3))
    hsum = sum(f[0x18:0x26]) & 0xFFFF
    hstored = struct.unpack("<H", f[0x26:0x28])[0]
    if hsum != hstored:
        ok = False
        out.append("HEAD-CKSUM MAL: calc=%04x stored=%04x" % (hsum, hstored))
    else:
        out.append("head-cksum ok (%04x)" % hsum)
    bsum = struct.unpack("<H", f[0x18:0x1A])[0]
    p = 0x1A
    end = 0x18 + w3 - 4
    while p + 1 < end:
        bsum = (bsum + struct.unpack("<H", f[p:p + 2])[0]) & 0xFFFFFFFF
        p += 2
    bstored = struct.unpack("<I", f[end:end + 4])[0]
    if bsum != bstored:
        ok = False
        out.append("BODY-CKSUM MAL: calc=%08x stored=%08x" % (bsum, bstored))
    else:
        out.append("body-cksum ok (%08x)" % bsum)
    out.append("F[0..3]=%s F[0x14..0x17]=%s idx_head=%04x"
               % (f[0:4].hex(), f[0x14:0x18].hex(),
                  struct.unpack("<H", f[0x19:0x1B])[0]))
    return ok, out


def main(argv):
    if len(argv) >= 3 and argv[1] == "--scan":
        data = open(argv[2], "rb").read()
        print("scan %d bytes" % len(data))
        n = 0
        for off in range(0, len(data) - FRAME_LEN):
            magic = struct.unpack("<I", data[off + 8:off + 12])[0]
            if magic not in MAGICS:
                continue
            idv = struct.unpack("<H", data[off + 4:off + 6])[0]
            nid = struct.unpack("<H", data[off + 12:off + 14])[0]
            nmagic = struct.unpack("<I", data[off + 16:off + 20])[0]
            if nid == (idv ^ 0xFFFF) and nmagic == (magic ^ 0xFFFFFFFF):
                ok, out = check_frame(data[off:off + FRAME_LEN], False)
                print("@%x %s | %s" % (off, "OK " if ok else "FAIL", " / ".join(out)))
                n += 1
        print("%d candidatos" % n)
        return
    data = open(argv[1], "rb").read()
    ok, out = check_frame(data)
    print("\n".join(out))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv)
