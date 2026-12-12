#!/usr/bin/env python3
# Emula lo que el ABL hace y fdtoverlay no: copiar las propiedades de la RAIZ del dtbo
# (model, compatible, qcom,msm-id, qcom,board-id, qcom,pmic-id*, xiaomi,miboard-id) a la raiz
# del DT fusionado. Evidencia: el DT vivo de nuestra tablet arranca con
# "Machine model: Qualcomm Technologies, Inc. Uke based on SM8635" (out/CAPTURA-L52-dmesgw.log).
import sys, libfdt
merged, dtbo, out = sys.argv[1:4]
f = libfdt.Fdt(bytearray(open(merged, 'rb').read())); f.resize(f.totalsize() + 65536)
o = libfdt.Fdt(bytearray(open(dtbo, 'rb').read()))
off = o.first_property_offset(0)
while True:
    p = o.get_property_by_offset(off)
    f.setprop(0, p.name, bytes(p))
    try:
        off = o.next_property_offset(off)
    except libfdt.FdtException:
        break
f.pack(); open(out, 'wb').write(bytes(f.as_bytearray()[:f.totalsize()]))
