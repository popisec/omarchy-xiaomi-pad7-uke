#!/usr/bin/env python3
"""gen-dtso.py — genera cycle-a.dtso (ciclo A: refrigeracion cpufreq de CPU + ramoops con record-size).

Solo fragmentos `target-path` (regla del ABL del proyecto: target=<&label> es inerte).
Referencias a nodos del DT BASE (cpu@0/@300/@700): phandle NUMERICO (0x1b/0x1e/0x22; el
script de build los VERIFICA contra base.dtb y contra la tablet viva).
Referencias a nodos NUESTROS (trips nuevos): por ETIQUETA -> dtc genera __local_fixups__ y
fdt_overlay_apply reubica el phandle (leccion del OPP del GMU, ledger #391).
Los mapas viejos a `qcom,thermal-pause` (110 C) NO se borran (un overlay no puede) sino que se
REAPUNTAN in situ: su `cooling-device` pasa a ser el estado maximo del cdev cpufreq. Asi no
queda ningun phandle colgante ni un mapa a un cdev inexistente.
"""
import sys

CPU = {"little": 0x1b, "gold": 0x1e, "prime": 0x22}   # phandles de cpu@0, cpu@300, cpu@700 (base)
# (nombre_zona, mapa_emergencia_existente | None)
ZONAS = [
    ("prime", 0x22, "7", [("cpu-2-0-0", "cpu200_cdev"), ("cpu-2-0-1", "cpu201_cdev"), ("cpu-2-0-2", "cpu202_cdev")],
     [(85000, 5000, 0, 5), (95000, 5000, 5, 10), (105000, 3000, 10, 15)], 15),
    ("gold", 0x1e, "3", [("cpu-1-0-0", "cpu100_cdev"), ("cpu-1-0-1", "cpu101_cdev"),
                          ("cpu-1-1-0", "cpu110_cdev"), ("cpu-1-1-1", "cpu111_cdev"),
                          ("cpu-1-2-0", "cpu120_cdev"), ("cpu-1-2-1", "cpu121_cdev"),
                          ("cpu-1-3-0", "cpu130_cdev"), ("cpu-1-3-1", "cpu131_cdev")],
     [(88000, 5000, 0, 6), (96000, 5000, 6, 12), (105000, 3000, 12, 17)], 17),
    ("little", 0x1b, "0", [("cpu-0-0-0", None), ("cpu-0-1-0", "cpu010_cdev"), ("cpu-0-2-0", "cpu020_cdev")],
     [(92000, 5000, 0, 5)], 13),
]
POLL_PASIVO_MS = 100     # los cpu-* traen 10 ms; los cpuss-* traen 0 (sin sondeo = step_wise no avanza)

out = []
w = out.append
w("// cycle-a.dtso — GENERADO por gen-dtso.py (no editar a mano). Ciclo A: termico CPU + ramoops.\n"
  "// Se compila solo (dtc -@) para el gate standalone y su cuerpo se anade al payload del dtbo stock.\n"
  "/dts-v1/;\n/plugin/;\n\n/ {")
frag = 300


def fr(path, body):
    global frag
    w("\n\tfragment@%d {\n\t\ttarget-path = \"%s\";\n\n\t\t__overlay__ {\n%s\t\t};\n\t};" % (frag, path, body))
    frag += 1


for cluster, cph, cn, zonas, trips, emerg_max in ZONAS:
    for zona, mapa_old in zonas:
        z = zona.replace("-", "")            # cpu200 ...
        b = "\t\t\tpolling-delay-passive = <%d>;\n\n\t\t\ttrips {\n" % POLL_PASIVO_MS
        for i, (t, h, lo, hi) in enumerate(trips):
            b += ("\t\t\t\tuke_%s_a%d: uke-cpu%s-alert%d {\n\t\t\t\t\ttemperature = <%d>;\n"
                  "\t\t\t\t\thysteresis = <%d>;\n\t\t\t\t\ttype = \"passive\";\n\t\t\t\t};\n\n" % (z, i, cn, i, t, h))
        b = b.rstrip("\n") + "\n\t\t\t};\n\n\t\t\tcooling-maps {\n"
        for i, (t, h, lo, hi) in enumerate(trips):
            b += ("\t\t\t\tuke-cpu%s-map%d {\n\t\t\t\t\ttrip = <&uke_%s_a%d>;\n"
                  "\t\t\t\t\tcooling-device = <0x%x %d %d>;\n\t\t\t\t};\n\n" % (cn, i, z, i, cph, lo, hi))
        if mapa_old:   # reapunta el mapa de pausa a 110 C -> estado maximo del cpufreq-cdev
            b += ("\t\t\t\t%s {\n\t\t\t\t\tcooling-device = <0x%x %d %d>;\n\t\t\t\t};\n\n"
                  % (mapa_old, cph, emerg_max, emerg_max))
        b = b.rstrip("\n") + "\n\t\t\t};\n"
        fr("/thermal-zones/" + zona, b)

# cpuss-0/1: sin cooling-maps ni polling pasivo en stock. Un trip a 90 C, dos cdevs (gold y prime).
for zona in ("cpuss-0", "cpuss-1"):
    z = zona.replace("-", "")
    b = ("\t\t\tpolling-delay-passive = <%d>;\n\n\t\t\ttrips {\n"
         "\t\t\t\tuke_%s_a0: uke-cpuss-alert0 {\n\t\t\t\t\ttemperature = <90000>;\n"
         "\t\t\t\t\thysteresis = <5000>;\n\t\t\t\t\ttype = \"passive\";\n\t\t\t\t};\n\t\t\t};\n\n"
         "\t\t\tcooling-maps {\n"
         "\t\t\t\tuke-cpuss-gold {\n\t\t\t\t\ttrip = <&uke_%s_a0>;\n\t\t\t\t\tcooling-device = <0x1e 0 8>;\n\t\t\t\t};\n\n"
         "\t\t\t\tuke-cpuss-prime {\n\t\t\t\t\ttrip = <&uke_%s_a0>;\n\t\t\t\t\tcooling-device = <0x22 0 8>;\n\t\t\t\t};\n"
         "\t\t\t};\n" % (POLL_PASIVO_MS, z, z, z))
    fr("/thermal-zones/" + zona, b)

# ramoops: record-size > 0. CONFIG_PSTORE_PMSG no esta puesto (zcat /proc/config.gz en la tablet), asi que los
# 2 MiB de pmsg no sirven para nada: pmsg=0 y esos 2 MiB pasan a 8 registros de 256 KiB. Console intacta (2 MiB).
# pmsg-size = 0 se escribe explicito (la prop existe en stock; el overlay la reemplaza).
fr("/reserved-memory/ramoops_region",
   "\t\t\trecord-size = <0x40000>;\n\t\t\tconsole-size = <0x200000>;\n\t\t\tpmsg-size = <0x00>;\n")
w("};\n")
sys.stdout.write("\n".join(out))
