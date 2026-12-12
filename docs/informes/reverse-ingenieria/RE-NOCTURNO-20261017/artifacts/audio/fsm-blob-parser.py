#!/usr/bin/env python3
"""fsm-blob-parser.py — decodifica el preset propietario FourSemi (.fsm) del
driver vendor fs19xx_dlkm.ko v4.0.7 (Xiaomi Pad 7 «uke»).

Referencia de código (decompilados Ghidra, uke-night-audio):
  fsm_parse_preset (0x4314), fsm_calc_checksum (0x35c8) + tabla g_crc16table
  (rodata+0x18b6 del .ko = CRC-16/MODBUS, poly 0xA001, init 0 — verificado
  byte a byte contra fs19xx.fsm: stored 0x912e == calculado),
  fsm_get_data_list/fsm_init_dev_list (dir de devices), fsm_init_info (tabla
  tipo 1), fsm_write_reg_tbl (0x479c: tipos 2/3), fsm_reg_update_bits (0x3348:
  codificación de registros), fsm_stub_switch_preset, fsm_config_vol.

Uso:  ./fsm-blob-parser.py fs19xx.fsm [--full]
Sin --full vuelca cabecera + resumen por slice; con --full vuelca las 51+150
entradas de cada uno de los 4 slices.
"""
import struct, sys

def crc16_modbus(data, crc=0):
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 1) else (crc >> 1)
    return crc & 0xffff

def u16(d, o): return struct.unpack('<H', d[o:o+2])[0]
def u32(d, o): return struct.unpack('<I', d[o:o+4])[0]

def decode_reg(word):
    """fsm_reg_update_bits: devuelve (clase, addr, shift, width).
    clase B = bitfield/RMW sobre addr de 8 bits (si shift==0 y width==16,
    escritura completa de 16 bits); clase D = escritura directa; S = especial.
    En este blob solo aparece B (los 0xF0xx son writes completos)."""
    if (word < 0x1000) or ((word & 0xF00) != 0xF00):
        return ('B', word & 0xFF, (word >> 8) & 0xF, (word >> 12) + 1)
    if (word < 0xF000) or ((word & 0xF00) != 0):
        return ('D', word & 0xFF, 0, 16)
    return ('S', word & 0xFF, 0, 0)

def main():
    path = sys.argv[1]
    full = '--full' in sys.argv
    d = open(path, 'rb').read()
    print('tamaño fichero: %d B' % len(d))
    print('magic[0:2] = %#06x (versión cabecera "1.0" LE)' % u16(d, 0))
    print('proyecto    = %r (offset 2)' % d[2:10].split(b'\0')[0].decode())
    print('revisión    = %r (offset 10)' % d[10:12].split(b'\0')[0].decode())
    print('relleno     = %s (offset 12..17, 6x 0xFE)' % d[12:18].hex(' '))
    v = u32(d, 18)
    print('fecha/code  = %#010x -> año=%d mes=%d día=%d f1=%d f2=%d' %
          (v, v >> 20, (v >> 16) & 0xF, (v >> 11) & 0x1F, (v >> 6) & 0x1F, v & 0x3F))
    print('longitud    = %d (offset 22; %s)' % (u16(d, 22), 'OK' if u16(d, 22) == len(d) else 'MISMATCH'))
    stored = u16(d, 24)
    calc = crc16_modbus(d[0x1A:])
    print('checksum    = almacenado %#06x, calculado %#06x -> %s' %
          (stored, calc, 'OK' if stored == calc else 'FALLO'))
    print('  (CRC-16/MODBUS sobre bytes [0x1a, fin); tabla == g_crc16table del .ko)')
    ndev = u16(d, 0x1A)
    print('nº devices  = %d (offset 0x1a)' % ndev)
    devs = []
    for k in range(ndev):
        off, typ = u16(d, 0x1C + k*4), u16(d, 0x1E + k*4)
        devs.append((off, typ))
        print('  dir[%d]: offset=%#06x tipo=%d' % (k, off, typ))
    for (saddr_note, (off, typ)) in zip(['slice0', 'slice1', 'slice2', 'slice3'], devs):
        s = off
        nsec = u16(d, s+0x1A)
        i2c = u16(d, s+0x1E)
        print('%s @%#06x: nsec=%d tipo=%d i2c-addr=%#04x (slice+0x1e)' % (saddr_note, s, nsec, typ, i2c))
        for k in range(nsec):
            eo, et = u16(d, s+0x28+k*4), u16(d, s+0x2A+k*4)
            t = s+0x28+eo
            n = u16(d, t)
            print('  sección tipo %d @%#06x: %d entradas' % (et, t, n))
            if et == 1:
                print('    info[%d] = %s' % (n, [hex(u16(d, t+2+i*2)) for i in range(n)]))
            elif et == 2 and full:
                for i in range(n):
                    r, v2 = u16(d, t+2+i*4), u16(d, t+4+i*4)
                    cls, a, sh, w = decode_reg(r)
                    print('    [%02d] %s reg %#06x -> addr %#04x shift %2d width %2d val %#06x' % (i, cls, r, a, sh, w, v2))
            elif et == 3:
                from collections import Counter
                c = Counter(u16(d, t+2+i*6) for i in range(n))
                print('    escenas (máscara->nºregs): %s' %
                      ' '.join('%#06x:%d' % kv for kv in sorted(c.items())))
                if full:
                    for i in range(n):
                        m, r, v2 = u16(d, t+2+i*6), u16(d, t+4+i*6), u16(d, t+6+i*6)
                        cls, a, sh, w = decode_reg(r)
                        print('    [%03d] mask %#06x %s reg %#06x -> addr %#04x sh %2d w %2d val %#06x' % (i, m, cls, r, a, sh, w, v2))

if __name__ == '__main__':
    main()
