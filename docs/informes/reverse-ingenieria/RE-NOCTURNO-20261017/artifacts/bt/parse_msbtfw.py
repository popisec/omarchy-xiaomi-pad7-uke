#!/usr/bin/env python3
"""Parse QCA WCN6750 BT firmware: msbtfw12.mbn (ELF32-ARM patch) + msnv12.bin (TLV NVM).
Read-only; prints tables. Mirrors drivers/bluetooth/btqca.c qca_tlv_check_data().
Usage: parse_msbtfw.py [mbn] [ver] [nvm]
"""
import struct
import sys

MBN = sys.argv[1] if len(sys.argv) > 1 else "android/msbtfw12.mbn"
VER = sys.argv[2] if len(sys.argv) > 2 else "android/msbtfw12.ver"
NVM = sys.argv[3] if len(sys.argv) > 3 else "android/msnv12.bin"

print("=== msbtfw12.ver ===")
ver = open(VER, "rb").read()
print("len=%d raw=%r" % (len(ver), ver))

print("=== msbtfw12.mbn (ELF32 patch) ===")
d = open(MBN, "rb").read()
print("len=%d" % len(d))
assert d[:4] == b"\x7fELF", "not ELF"
etype, emach, eversion, entry, phoff = struct.unpack("<HHIII", d[16:32])
ehsize, phentsize, phnum = struct.unpack("<HHH", d[40:46])
print("e_type=%d e_machine=%d(ARM) e_entry=%#x phoff=%#x phnum=%d phentsize=%d"
      % (etype, emach, entry, phoff, phnum, phentsize))
print("class=%d encoding=%d filever=%d (btqca ELF_TYPE_PATCH checks [4..6])"
      % (d[4], d[5], d[6]))
print("%-4s %-8s %-10s %-10s %-10s %-8s %-8s %-6s" %
      ("ph", "type", "off", "vaddr", "paddr", "filesz", "memsz", "flags"))
for i in range(phnum):
    o = phoff + i * phentsize
    t, off, va, pa, fs, ms, fl, al = struct.unpack("<IIIIIIII", d[o:o + 32])
    print("%-4d %#8x %#10x %#10x %#10x %-8d %-8d %#6x" % (i, t, off, va, pa, fs, ms, fl))
    if off + fs > len(d):
        print("  !! segment exceeds file")
# PH1 = patch config/data blob -> show first words (count-like header)
o1 = 0x1000
w = struct.unpack("<8I", d[o1:o1 + 32])
print("PH1 data head (8 x u32):", ["%#x" % x for x in w])

print("=== msnv12.bin (TLV NVM) ===")
n = open(NVM, "rb").read()
print("len=%d" % len(n))
type_len = struct.unpack("<I", n[0:4])[0]
ttype, tlen = type_len & 0xFF, type_len >> 8
print("outer hdr: type=%d length=%d (file=%d -> %s)" %
      (ttype, tlen, len(n), "OK" if tlen + 4 == len(n) else "MISMATCH"))
off = 8 if ttype == 4 else 4  # type 4 = enclosing hdr, skip to inner (btqca.c)
if ttype == 4:
    type_len = struct.unpack("<I", n[4:8])[0]
    ttype, tlen = type_len & 0xFF, type_len >> 8
    print("inner hdr: type=%d length=%d" % (ttype, tlen))
base = off
idx = 0
ntags = 0
print("%-6s %-8s %-8s %s" % ("tag", "tag_len", "offset", "data(head)"))
# NOTE: only the prefix (ver tag, pad, BD_ADDR) follows flat {u16,u16} TLV.
# Past the BD_ADDR tag the blob is dense RF-cal tables that the naive walker
# (same arithmetic as btqca.c qca_tlv_check_data) cannot chain; stock
# linux-firmware msnv11/apnv/cmnv/hmtnv behave identically, so the layout is
# standard QCA, not vendor corruption. Parse prefix, dump the rest as opaque.
while idx + 4 <= tlen and ntags < 4:
    tag_id, tag_len = struct.unpack("<HH", n[base + idx:base + idx + 4])
    if idx + 4 + tag_len > tlen:
        print("!! tag %#x overruns section" % tag_id)
        break
    payload = n[base + idx + 4:base + idx + 4 + tag_len]
    head = payload[:40]
    try:
        txt = head.split(b"\x00")[0].decode("ascii")
        show = "ascii=%r" % txt if txt and all(32 <= c < 127 for c in txt.encode()) else head.hex(" ")
    except Exception:
        show = head.hex(" ")
    print("%#-6x %-8d %#8x %s" % (tag_id, tag_len, base + idx, show))
    idx += 4 + tag_len
    ntags += 1
    if tag_id == 2:  # EDL_TAG_ID_BD_ADDR: last flat tag, rest is opaque blob
        break
print("prefix tags=%d, blob @%#x len=%d (opaque RF-cal tables)" % (ntags, base + idx, tlen - idx))
print("blob head:", n[base + idx:base + idx + 32].hex(" "))
print("blob tail:", n[base + tlen - 32:base + tlen].hex(" "))
