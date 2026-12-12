#!/usr/bin/env python3
"""fsm-blob-emit-c.py — genera fs19xx-presets.h desde fs19xx.fsm.

Lee el blob propietario FourSemi (4828 B, 4 slices) y emite las tablas C
horneadas para el futuro driver mainline (ver ADD2 s1.5: NO se porta
fsm_parse_preset; las tablas se pre-extraen).

Formato de descriptor `desc` (fsm_reg_update_bits @.text+0x950, verificado
contra el decompilado):
  bits15:12 = ancho-1, bits11:8 = shift, bits7:0 = addr (RMW 16-bit).
  0xF0xx    = escritura completa de 16 bits (sin RMW).
  0x1xxx/0x2xxx = especiales (delay/poll via fsm_reg_case); AUSENTES en
  este blob (las 804 entradas son clase B: RMW o write completo).

Uso:  ./fsm-blob-emit-c.py fs19xx.fsm > fs19xx-presets.h
"""
import struct
import sys

def crc16_modbus(data, crc=0):
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 1) else (crc >> 1)
    return crc & 0xffff

def u16(d, o):
    return struct.unpack('<H', d[o:o + 2])[0]

# Tabla PLL g_fs19xx_pll_tbl @rodata+0x1AD8 del .ko vendor (11x6 u16).
# AUDIT-ADD2 17-oct-2026: verificada 11/11 contra el .ko (readelf+dump).
# start_up usa words[0..2] -> regs 0xA1/A2/A3; words[3..5] sin uso conocido.
PLL = [
    (256000,   0xE800, 0x0003, 0x0260, 0x0540, 0x0001, 0x0000),
    (512000,   0xD000, 0x0007, 0x0260, 0x0540, 0x0002, 0x0000),
    (1024000,  0xA000, 0x000F, 0x0260, 0x0540, 0x0004, 0x0000),
    (1024032,  0xA020, 0x000F, 0x0160, 0x0380, 0x0004, 0x0000),
    (1411200,  0x8880, 0x0015, 0x0260, 0x0460, 0x0005, 0x0000),
    (1536000,  0x7000, 0x0017, 0x0260, 0x0540, 0x0006, 0x0000),
    (2048000,  0x4020, 0x001F, 0x0160, 0x0380, 0x0008, 0x0000),
    (2822400,  0x1100, 0x002B, 0x0260, 0x0460, 0x000A, 0x0000),
    (3072000,  0xE000, 0x002E, 0x0260, 0x0540, 0x000C, 0x0000),
    (6144000,  0xC000, 0x005D, 0x0260, 0x0540, 0x0018, 0x0000),
    (12288000, 0x8000, 0x00BB, 0x0260, 0x02A0, 0x0018, 0x0000),
]

def main():
    path = sys.argv[1]
    d = open(path, 'rb').read()
    assert len(d) == 4828, len(d)
    assert u16(d, 22) == len(d)
    stored, calc = u16(d, 24), crc16_modbus(d[0x1A:])
    assert stored == calc == 0x912E, (hex(stored), hex(calc))
    assert u16(d, 0x1A) == 4
    offs = [u16(d, 0x1C + k * 4) for k in range(4)]
    assert offs == [0x2C, 0x4D8, 0x984, 0xE30], [hex(o) for o in offs]

    slices = []
    for off in offs:
        assert u16(d, off + 0x1A) == 3
        i2c = u16(d, off + 0x1E)
        secs = {}
        for j in range(3):
            eo, et = u16(d, off + 0x28 + j * 4), u16(d, off + 0x2A + j * 4)
            t = off + 0x28 + eo
            secs[et] = (t, u16(d, t))
        (t1, n1), (t2, n2), (t3, n3) = secs[1], secs[2], secs[3]
        assert (n1, n2, n3) == (17, 51, 150), (n1, n2, n3)
        info = [u16(d, t1 + 2 + i * 2) for i in range(17)]
        common = [(u16(d, t2 + 2 + i * 4), u16(d, t2 + 4 + i * 4))
                  for i in range(51)]
        # 150 = 10 escenas x 15 regs, agrupadas por mascara ascendente
        groups, cur = [], []
        for i in range(150):
            m, r, v = (u16(d, t3 + 2 + i * 6), u16(d, t3 + 4 + i * 6),
                       u16(d, t3 + 6 + i * 6))
            if cur and m != cur[0][0]:
                groups.append(cur)
                cur = []
            cur.append((m, r, v))
        groups.append(cur)
        assert len(groups) == 10 and all(len(g) == 15 for g in groups), \
            [(hex(g[0][0]), len(g)) for g in groups]
        slices.append(dict(off=off, i2c=i2c, info=info, common=common,
                           groups=groups))

    # La tabla comun es identica en los 4 salvo idx 24/25 (calibracion).
    base = slices[0]['common']
    for s in slices[1:]:
        for i, (desc, val) in enumerate(s['common']):
            assert desc == base[i][0], (i, hex(desc), hex(base[i][0]))
            if i not in (24, 25):
                assert val == base[i][1], (i, hex(val), hex(base[i][1]))
    # Solo idx 24/25 difieren -> documentado como calibracion por esquina.
    o = []
    p = o.append
    p('/* fs19xx-presets.h — tablas horneadas del preset FourSemi uke.')
    p(' * Generado por fsm-blob-emit-c.py desde fs19xx.fsm (4828 B, solo lectura).')
    p(' * NO EDITAR A MANO: regenerar con ./fsm-blob-emit-c.py fs19xx.fsm.')
    p(' *')
    p(' * Blob: version 0x0100, proyecto "onlybsg" rev "1", fecha/code 0x7E88727A')
    p(' * (2024-08-14), longitud 4828, CRC-16/MODBUS 0x912E sobre [0x1A,fin).')
    p(' * 4 slices contiguos de 0x4AC: file-off 0x2C/0x4D8/0x984/0xE30')
    p(' * -> I2C 0x36/0x37/0x34/0x35 (byte en slice+0x1E).')
    p(' *')
    p(' * Formato `desc` (fsm_reg_update_bits @.text+0x950 del vendor):')
    p(' *   bits15:12 = ancho-1, bits11:8 = shift, bits7:0 = addr (RMW);')
    p(' *   0xF0xx = escritura completa de 16 bits; en este blob NO hay')
    p(' *   especiales 0x1xxx/0x2xxx (delays/polls de fsm_reg_case).')
    p(' * Escenas: 10 grupos x 15 regs de (mask,desc,val); solo se escriben')
    p(' * los del grupo cuya mask == (1 << escena). Escenas comunes 0-6 y 15,')
    p(' * mas 2 propias por amp: 0x34:{7,8} 0x35:{9,10} 0x36:{11,12} 0x37:{13,14}.')
    p(' * Mixer: speaker=esc 0, speaker-{tl,tr,bl,br}=esc {7,9,11,13}, handset=esc 15.')
    p(' */')
    p('')
    p('#ifndef FS19XX_PRESETS_H')
    p('#define FS19XX_PRESETS_H')
    p('')
    p('struct fs19xx_reg { unsigned short desc, val; };')
    p('struct fs19xx_sreg { unsigned short mask, desc, val; };')
    p('struct fs19xx_pll { unsigned int bclk; unsigned short a1, a2, a3, w3, w4, w5; };')
    p('')
    p('/* 51 registros comunes (del slice 0x36; idx 24/25: ver calib por amp). */')
    p('static const struct fs19xx_reg fs19xx_common[51] = {')
    for i, (desc, val) in enumerate(base):
        mark = ' /* difiere por amp: calib */' if i in (24, 25) else ''
        p('\t{ 0x%04X, 0x%04X },%s' % (desc, val, mark))
    p('};')
    p('')
    p('/* Calibracion por esquina: idx 24 (addr 0x1A) e idx 25 (addr 0x1C). NO promediar. */')
    p('static const struct { unsigned char addr; unsigned short v1a, v1c; }')
    p('fs19xx_calib[4] = {')
    by_i2c = sorted(slices, key=lambda s: s['i2c'])
    for s in by_i2c:
        v1a = s['common'][24][1]
        v1c = s['common'][25][1]
        p('\t{ 0x%02X, 0x%04X, 0x%04X }, /* slice @0x%04X, info[16]=%u */' % (
            s['i2c'], v1a, v1c, s['off'], s['info'][16]))
    p('};')
    p('')
    p('/* 10 escenas x 15 regs por amp (orden I2C ascendente). */')
    p('static const struct fs19xx_sreg fs19xx_scenes[4][10][15] = {')
    for ai, s in enumerate(by_i2c):
        scenes = [g[0][0].bit_length() - 1 for g in s['groups']]
        p('\t{ /* amp 0x%02X, escenas %s */' % (
            s['i2c'], ','.join(str(x) for x in scenes)))
        for g in s['groups']:
            p('\t{ /* mask 0x%04X = escena %d */' % (
                g[0][0], g[0][0].bit_length() - 1))
            for (m, desc, val) in g:
                assert m == g[0][0]
                p('\t\t{ 0x%04X, 0x%04X, 0x%04X },' % (m, desc, val))
            p('\t},')
        p('\t},')
    p('};')
    p('')
    p('/* Amp -> slice: addr I2C, offset en el blob, escenas propias. */')
    p('static const struct { unsigned char addr; unsigned short slice;')
    p('\t\t\tunsigned char s0, s1; } fs19xx_amps[4] = {')
    for s in by_i2c:
        own = sorted(g[0][0].bit_length() - 1 for g in s['groups']
                     if g[0][0] not in (0x0001, 0x0002, 0x0004, 0x0008,
                                        0x0010, 0x0020, 0x0040, 0x8000))
        assert len(own) == 2, own
        p('\t{ 0x%02X, 0x%04X, %d, %d },' % (s['i2c'], s['off'], own[0], own[1]))
    p('};')
    p('')
    p('/* PLL g_fs19xx_pll_tbl @rodata+0x1AD8 (11x6; start_up usa a1/a2/a3 -> 0xA1-A3). */')
    p('static const struct fs19xx_pll fs19xx_pll[11] = {')
    for (bclk, a1, a2, a3, w3, w4, w5) in PLL:
        p('\t{ %8d, 0x%04X, 0x%04X, 0x%04X, 0x%04X, 0x%04X, 0x%04X },' % (
            bclk, a1, a2, a3, w3, w4, w5))
    p('};')
    p('')
    p('#endif /* FS19XX_PRESETS_H */')
    sys.stdout.write('\n'.join(o) + '\n')

if __name__ == '__main__':
    main()
