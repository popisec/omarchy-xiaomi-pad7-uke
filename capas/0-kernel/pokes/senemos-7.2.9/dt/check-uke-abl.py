#!/usr/bin/env python3
# check-uke-abl.py — 17-oct-2026. Port A MANO (sin ejecutar codigo suyo) de las comprobaciones y
# transformaciones de src/boot/uke-abl.c (uke_abl_transform) y src/display/uke-abl-native.h
# (uke_abl_native) del repo MCC45TR/senemos-uke-kernel-mainline, para decidir si el DT que
# entrega el ABL (base vendor + dtbo) seria ACEPTADO (1), IGNORADO (0, "foreign") o RECHAZADO
# (<0 => en el kernel: pr_crit + while(true) cpu_relax() = cuelgue mudo antes de la consola).
# Los overlays se aplican con fdtoverlay (libfdt fdt_overlay_apply, mismo codigo que el kernel).
# Uso: check-uke-abl.py MERGED.dtb BOOTARGS_FILE UFS.dtbo USB.dtbo DISPLAY.dtbo OUT_PREFIX
import os
import struct
import subprocess
import sys

import libfdt
from libfdt import QUIET_NOTFOUND, FdtException

CAP = 2 * 1024 * 1024
MODEL = b"Qualcomm Technologies, Inc. Uke based on SM8635\0"
SELECTOR = b"msm_drm.dsi_display0=qcom,mdss_dsi_o82_42_02_0b_dualdsi_dsc_vid:"


class Reject(Exception):
    pass


def po(f, path):
    try:
        return f.path_offset(path)
    except FdtException:
        return -1


def gp(f, node, name):
    if node < 0:
        return None
    try:
        return bytes(f.getprop(node, name))
    except FdtException:
        return None


def u32s(b):
    return list(struct.unpack(">%dI" % (len(b) // 4), b[: len(b) // 4 * 4]))


def compat_ok(f, node, c):
    v = gp(f, node, "compatible")
    return v is not None and c.encode() in v.split(b"\0")


def phandle(f, node):
    try:
        return f.get_phandle(node)
    except FdtException:
        return 0


def by_ph(f, ph):
    try:
        return f.node_offset_by_phandle(ph)
    except FdtException:
        return -1


def need(cond, what):
    if not cond:
        raise Reject(what)


def path_reg(f, path, addr, size):
    n = po(f, path)
    need(n >= 0, "path_reg: falta %s" % path)
    r = gp(f, n, "reg")
    need(r is not None and len(r) >= 8 and u32s(r)[0] == addr and u32s(r)[1] == size,
         "path_reg: reg de %s != <%#x %#x>" % (path, addr, size))


def reboot_cell(f):
    cellp = "/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7100/restart@48"
    n, cell = po(f, "/soc/reboot_reason"), po(f, cellp)
    need(n >= 0 and cell >= 0 and compat_ok(f, n, "qcom,reboot-reason"), "reboot_cell: nodos/compat")
    v = gp(f, n, "nvmem-cells")
    need(v is not None and len(v) == 4 and by_ph(f, u32s(v)[0]) == cell, "reboot_cell: nvmem-cells")
    path_reg(f, cellp, 0x48, 1)
    v = gp(f, cell, "bits")
    need(v is not None and len(v) == 8 and u32s(v) == [1, 7], "reboot_cell: bits")
    par = f.parent_offset(cell)
    v = gp(f, par, "reg")
    need(v is not None and len(v) == 4 and u32s(v)[0] == 0x7100 and compat_ok(f, par, "qcom,spmi-sdam"),
         "reboot_cell: sdam@7100")


def gpu_opps(f):
    pts = [(255000000, 56, 2136718), (353000000, 64, 6074218), (500000000, 128, 6671875),
           (633000000, 192, 12449218), (684000000, 224, 12449218), (736000000, 256, 12449218),
           (835000000, 320, 14398437), (900000000, 384, 16500000), (950000000, 400, 16500000)]
    gpu = po(f, "/soc/qcom,kgsl-3d0@3d00000")
    need(gpu >= 0, "gpu_opps: sin kgsl")
    try:
        table = f.subnode_offset(gpu, "qcom,gpu-pwrlevels")
    except FdtException:
        table = -1
    bw = gp(f, gpu, "qcom,bus-table-ddr")
    need(table >= 0 and bw and len(bw) % 4 == 0, "gpu_opps: tabla/bus-table")
    bw = u32s(bw)
    found = 0
    try:
        ch = f.first_subnode(table)
    except FdtException:
        ch = -1
    while ch >= 0:
        fr = gp(f, ch, "qcom,gpu-freq")
        need(fr is not None and len(fr) == 4, "gpu_opps: gpu-freq")
        for i, p in enumerate(pts):
            if u32s(fr)[0] != p[0]:
                continue
            need(not found & (1 << i), "gpu_opps: freq duplicada")
            lv, bus = gp(f, ch, "qcom,level"), gp(f, ch, "qcom,bus-freq")
            need(lv is not None and len(lv) == 4 and u32s(lv)[0] == p[1], "gpu_opps: level %d" % p[0])
            need(bus is not None and len(bus) == 4, "gpu_opps: bus-freq")
            idx = u32s(bus)[0]
            need(idx < len(bw) and bw[idx] == p[2], "gpu_opps: ancho de banda %d" % p[0])
            found |= 1 << i
        try:
            ch = f.next_subnode(ch)
        except FdtException:
            ch = -1
    need(found == 0x1FF, "gpu_opps: found=%#x != 0x1ff" % found)


def legacy_layout(f):
    exp = [
        ("/soc", "#address-cells", [1]), ("/soc", "#size-cells", [1]),
        ("/soc/qcom,kgsl-3d0@3d00000", "qcom,chipid", [0x43030B00]),
        ("/soc/qcom,kgsl-3d0@3d00000", "reg", [0x3D00000, 0x40000, 0x3D50000, 0x10000, 0x3D61000, 0x800,
                                               0x3D9E000, 0x1000, 0x10048000, 0x8000, 0x10900000, 0x80000,
                                               0x10B05000, 0x1000]),
        ("/soc/qcom,kgsl-3d0@3d00000", "interrupts", [0, 300, 4]),
        ("/soc/qcom,gmu@3d69000", "reg", [0x3D68000, 0x37000, 0xB280000, 0x10000, 0x3D40000, 0x10000]),
        ("/soc/qcom,gmu@3d69000", "interrupts", [0, 304, 4, 0, 305, 4]),
        ("/soc/clock-controller@3d90000", "reg", [0x3D90000, 0xA000]),
        ("/soc/kgsl-smmu@3da0000", "reg", [0x3DA0000, 0x40000, 0x3DE6000, 0x40]),
        ("/soc/qcom,gdsc@3d99108", "reg", [0x3D9908C, 4]),
        ("/soc/qcom,gdsc@3d9905c", "reg", [0x3D99034, 4]),
        ("/soc/syscon@3d99504", "reg", [0x3D99504, 4]),
        ("/soc/mmio-sram@17D09400", "#address-cells", [2]), ("/soc/mmio-sram@17D09400", "#size-cells", [2]),
        ("/soc/mmio-sram@17D09400", "reg", [0, 0x17D09400, 0, 0x400]),
        ("/soc/mmio-sram@17D09400", "ranges", [0, 0, 0, 0x17D09400, 0, 0x400]),
        ("/soc/mmio-sram@17D09400/scmi-shmem@0", "reg", [0, 0x17D09400, 0, 0x400]),
        ("/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000", "reg", [0x7000]),
        ("/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000/smb1510_present@5d", "reg", [0x5D, 1]),
        ("/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000/smb1510_present@5d", "bits", [5, 5]),
        ("/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000/ufs_dev@ad", "reg", [0xAF, 1]),
        ("/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000/ufs_dev@ad", "bits", [0, 0]),
    ]
    for path, prop, vals in exp:
        n = po(f, path)
        need(n >= 0, "legacy_layout: falta %s" % path)
        v = gp(f, n, prop)
        need(v is not None and u32s(v) == vals and len(v) == 4 * len(vals),
             "legacy_layout: %s:%s = %s" % (path, prop, v and [hex(x) for x in u32s(v)]))
    need(compat_ok(f, po(f, "/soc/mmio-sram@17D09400"), "mmio-sram") and
         compat_ok(f, po(f, "/soc/mmio-sram@17D09400/scmi-shmem@0"), "arm,scmi-shmem") and
         compat_ok(f, po(f, "/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000"), "qcom,spmi-sdam"),
         "legacy_layout: compatibles sram/shmem/sdam")


def backlight_bus(f):
    bus = "/soc/qcom,qupv3_1_geni_se@8c0000/i2c@890000"
    n, dma = po(f, bus), po(f, "/soc/qcom,gpi-dma@800000")
    ktz = po(f, bus + "/ktz8866@11")
    need(n >= 0 and dma >= 0 and ktz >= 0 and phandle(f, dma), "backlight_bus: nodos")
    need(compat_ok(f, n, "qcom,i2c-geni") and compat_ok(f, dma, "qcom,gpi-dma") and compat_ok(f, ktz, "ktz,ktz8866"),
         "backlight_bus: compatibles (i2c-geni/gpi-dma/ktz,ktz8866 secundario)")
    path_reg(f, bus, 0x890000, 0x4000)
    path_reg(f, "/soc/qcom,qupv3_1_geni_se@8c0000", 0x8C0000, 0x2000)
    path_reg(f, "/soc/qcom,gpi-dma@800000", 0x800000, 0x60000)
    v = gp(f, ktz, "reg")
    need(v and len(v) == 4 and u32s(v)[0] == 0x11, "backlight_bus: reg ktz secundario")
    k2 = po(f, "/soc/qcom,qupv3_0_geni_se@ac0000/i2c@a80000/ktz8866@11")
    need(k2 >= 0 and compat_ok(f, k2, "ktz,ktz8866"), "backlight_bus: ktz primario compat ktz,ktz8866")
    v = gp(f, k2, "reg")
    need(v and len(v) == 4 and u32s(v)[0] == 0x11, "backlight_bus: reg ktz primario")
    for prop, val in (("#dma-cells", 5), ("qcom,max-num-gpii", 12), ("qcom,gpii-mask", 0x1E),
                      ("qcom,gpi-ee-offset", 0x10000)):
        v = gp(f, dma, prop)
        need(v and len(v) == 4 and u32s(v)[0] == val, "backlight_bus: gpi %s" % prop)
    v = gp(f, n, "dmas")
    need(v and len(v) == 48, "backlight_bus: dmas")
    v = u32s(v)
    route = [0, 4, 3, 64, 0, 1, 4, 3, 64, 0]
    ph = phandle(f, dma)
    for i in range(2):
        need(v[i * 6] == ph, "backlight_bus: dmas phandle")
        for j in range(5):
            need(v[i * 6 + j + 1] == route[i * 5 + j], "backlight_bus: dmas ruta")
    v = gp(f, n, "qcom,clk-freq-out")
    need(v and len(v) == 4 and u32s(v)[0] == 400000, "backlight_bus: clk-freq-out")


def wifi_graph(f):
    sup = ["vdd-cx-mx-supply", "vdd-1.8-xo-supply", "vdd-1.3-rfa-supply"]
    res = [b"smpb3", b"smpb1", b"smpb2"]
    iuv = [984000, 1856000, 1256000]
    wifi, wpss = po(f, "/soc/qcom,wcn6750"), po(f, "/soc/remoteproc-wpss@9bb00000")
    msa = po(f, "/reserved-memory/wlan_msa_region@a6400000")
    need(wifi >= 0 and wpss >= 0 and msa >= 0 and compat_ok(f, wifi, "qcom,wcn6750") and
         compat_ok(f, wpss, "qcom,cliffs-wpss-pas"), "wifi_graph: nodos/compat")
    path_reg(f, "/soc/remoteproc-wpss@9bb00000", 0x9BB00000, 0x10000)
    v = gp(f, wifi, "qcom,rproc-handle")
    need(v and len(v) == 4 and by_ph(f, u32s(v)[0]) == wpss, "wifi_graph: rproc-handle")
    v = gp(f, wifi, "qcom,wlan-msa-fixed-region")
    need(v and len(v) == 4 and by_ph(f, u32s(v)[0]) == msa, "wifi_graph: msa phandle")
    v = gp(f, msa, "reg")
    need(v and len(v) == 16 and u32s(v) == [0, 0xA6400000, 0, 0xC00000] and gp(f, msa, "no-map") is not None,
         "wifi_graph: msa reg/no-map")
    v = gp(f, wifi, "reg")
    need(v and len(v) == 16 and u32s(v) == [0x17110040, 0, 0xC0000000, 0x10000], "wifi_graph: reg")
    v = gp(f, wifi, "interrupts")
    need(v and len(v) == 32 * 12, "wifi_graph: interrupts len")
    v = u32s(v)
    for i in range(32):
        need(v[i * 3] == 0 and v[i * 3 + 1] == 768 + i and v[i * 3 + 2] == 1, "wifi_graph: irq %d" % i)
    for i in range(3):
        v = gp(f, wifi, sup[i])
        need(v and len(v) == 4, "wifi_graph: %s" % sup[i])
        t = by_ph(f, u32s(v)[0])
        par = f.parent_offset(t)
        r = gp(f, par, "qcom,resource-name")
        need(r is not None and r == res[i] + b"\0", "wifi_graph: resource %s" % res[i])
        v = gp(f, t, "qcom,init-voltage")
        need(v and len(v) == 4 and u32s(v)[0] == iuv[i], "wifi_graph: init-voltage %s" % sup[i])


def spi_graph(f):
    path = "/soc/qcom,qupv3_0_geni_se@ac0000/spi@a90000"
    n, gcc, gpi = po(f, path), po(f, "/soc/clock-controller@100000"), po(f, "/soc/qcom,gpi-dma@a00000")
    need(n >= 0 and gcc >= 0 and gpi >= 0, "spi_graph: nodos")
    path_reg(f, path, 0xA90000, 0x4000)
    need(compat_ok(f, n, "qcom,spi-geni"), "spi_graph: compat")
    v = gp(f, n, "clocks")
    need(v and len(v) == 8 and u32s(v)[0] == phandle(f, gcc) and u32s(v)[1] == 73, "spi_graph: clocks")
    v = gp(f, n, "interrupts")
    need(v and len(v) == 12 and u32s(v) == [0, 357, 4], "spi_graph: interrupts")
    v = gp(f, n, "dmas")
    need(v and len(v) == 48, "spi_graph: dmas")
    v = u32s(v)
    need(v[0] == phandle(f, gpi) and v[6] == phandle(f, gpi), "spi_graph: dmas phandle")
    dma = [0, 4, 1, 64, 2, 1, 4, 1, 64, 2]
    for i in range(10):
        need(v[i + 1 if i < 5 else i + 2] == dma[i], "spi_graph: dmas ruta")
    nv = po(f, path + "/novatek@0")
    need(nv >= 0 and compat_ok(f, nv, "novatek,NVT-ts-spi"), "spi_graph: novatek")
    v = gp(f, nv, "reg")
    need(v and len(v) == 4 and u32s(v)[0] == 0, "spi_graph: novatek reg")
    v = gp(f, nv, "spi-max-frequency")
    need(v and len(v) == 4 and u32s(v)[0] == 19200000, "spi_graph: spi-max-frequency")
    v = gp(f, nv, "pinctrl-names")
    need(v == b"pmx_ts_active\0pmx_ts_suspend\0", "spi_graph: pinctrl-names novatek")
    for i in range(2):
        name = "mi_ts_spi_cs_suspend" if i else "mi_ts_spi_cs_active"
        v = gp(f, nv, "pinctrl-1" if i else "pinctrl-0")
        need(v and len(v) == 4, "spi_graph: pinctrl-%d" % i)
        st = by_ph(f, u32s(v)[0])
        need(st >= 0 and f.get_name(st) == name, "spi_graph: estado %s" % name)
        mux, cfg = f.subnode_offset(st, "mux"), f.subnode_offset(st, "config")
        need(gp(f, mux, "pins") == b"gpio19\0", "spi_graph: mux pins")
        need(gp(f, mux, "function") == ((b"gpio" if i else b"qup0_se4_l3") + b"\0"), "spi_graph: function")
        need(gp(f, cfg, "pins") == b"gpio19\0", "spi_graph: config pins")
        v = gp(f, cfg, "drive-strength")
        need(v and len(v) == 4 and u32s(v)[0] == (2 if i else 6), "spi_graph: drive")
        need(gp(f, cfg, "bias-pull-down" if i else "bias-disable") is not None, "spi_graph: bias")
        need(not i or gp(f, cfg, "output-low") is not None, "spi_graph: output-low")
    v = gp(f, nv, "panel")
    need(v and len(v) == 8, "spi_graph: novatek panel (2 phandles)")
    names = ["qcom,mdss_dsi_o82_42_02_0b_dualdsi_dsc_vid", "qcom,mdss_dsi_o82_36_02_0a_dualdsi_dsc_vid"]
    for i in range(2):
        p = by_ph(f, u32s(v)[i])
        need(p >= 0 and f.get_name(p) == names[i], "spi_graph: panel[%d]" % i)
    g = po(f, path + "/goodix-berlin@0")
    need(g >= 0 and gp(f, g, "compatible") is None and gp(f, g, "reg") is None, "spi_graph: goodix-berlin@0")


def board_pins(f):
    Q0 = "/soc/qcom,qupv3_0_geni_se@ac0000/"
    Q1 = "/soc/qcom,qupv3_1_geni_se@8c0000/"
    routes = [
        (Q0 + "i2c@a80000", "pinctrl-0", 0, 2, b"gpio52\0", "qup0_se0_l0", 2),
        (Q0 + "i2c@a80000", "pinctrl-0", 1, 2, b"gpio53\0", "qup0_se0_l1", 2),
        (Q0 + "i2c@a80000", "pinctrl-1", 0, 1, b"gpio52\0gpio53\0", "gpio", 2),
        (Q1 + "i2c@890000", "pinctrl-0", 0, 2, b"gpio176\0", "qup1_se4_l0", 2),
        (Q1 + "i2c@890000", "pinctrl-0", 1, 2, b"gpio177\0", "qup1_se4_l1", 2),
        (Q1 + "i2c@890000", "pinctrl-1", 0, 1, b"gpio176\0gpio177\0", "gpio", 2),
        (Q0 + "spi@a90000", "pinctrl-0", 0, 3, b"gpio17\0", "qup0_se4_l1", 6),
        (Q0 + "spi@a90000", "pinctrl-0", 1, 3, b"gpio16\0", "qup0_se4_l0", 6),
        (Q0 + "spi@a90000", "pinctrl-0", 2, 3, b"gpio18\0", "qup0_se4_l2", 6),
        (Q0 + "spi@a90000", "pinctrl-1", 0, 3, b"gpio17\0", "gpio", 2),
        (Q0 + "spi@a90000", "pinctrl-1", 1, 3, b"gpio16\0", "gpio", 2),
        (Q0 + "spi@a90000", "pinctrl-1", 2, 3, b"gpio18\0", "gpio", 2),
        (Q0 + "spi@a90000/novatek@0", "pinctrl-0", 0, 1, b"gpio19\0", "qup0_se4_l3", 6),
        (Q0 + "spi@a90000/novatek@0", "pinctrl-1", 0, 1, b"gpio19\0", "gpio", 2),
        (Q0 + "i2c@a80000/wcd939x_i2c@e", "pinctrl-0", 0, 1, b"gpio119\0", "gpio", 16),
        (Q0 + "i2c@a80000/wcd939x_i2c@e", "pinctrl-1", 0, 1, b"gpio119\0", "gpio", 16),
    ]
    lines = [("/soc/ufshc@1d84000", "reset-gpios", 178, 1),
             (Q0 + "spi@a90000/novatek@0", "novatek,irq-gpio", 54, 0x2001),
             (Q0 + "spi@a90000/novatek@0", "novatek,lcd_id-gpio", 26, 0),
             (Q0 + "i2c@a80000/wcd939x_i2c@e", "reset-gpios", 119, 0)]
    tlmm = po(f, "/soc/pinctrl@f000000")
    ph = phandle(f, tlmm) if tlmm >= 0 else 0
    need(tlmm >= 0 and ph and compat_ok(f, tlmm, "qcom,cliffs-pinctrl"), "board_pins: tlmm")
    path_reg(f, "/soc/pinctrl@f000000", 0xF000000, 0x1000000)
    v = gp(f, tlmm, "#gpio-cells")
    need(v and len(v) == 4 and u32s(v)[0] == 2, "board_pins: #gpio-cells")
    for node, prop, gpio, flags in lines:
        v = gp(f, po(f, node), prop)
        need(v and len(v) == 12 and u32s(v) == [ph, gpio, flags], "board_pins: %s:%s" % (node, prop))
    for bus, prop, slot, count, pins, func, drive in routes:
        v = gp(f, po(f, bus), prop)
        need(v and len(v) == count * 4, "board_pins: %s:%s tamano" % (bus, prop))
        st = by_ph(f, u32s(v)[slot])
        need(st >= 0, "board_pins: phandle estado")
        n = st
        while n >= 0 and n != tlmm:
            try:
                n = f.parent_offset(n)
            except FdtException:
                n = -1
        need(n == tlmm, "board_pins: estado fuera de tlmm")
        mux, cfg = f.subnode_offset(st, "mux"), f.subnode_offset(st, "config")
        need(gp(f, mux, "pins") == pins and gp(f, cfg, "pins") == pins, "board_pins: pins %s %s" % (bus, pins))
        need(gp(f, mux, "function") == func.encode() + b"\0", "board_pins: function %s %s" % (bus, func))
        v = gp(f, cfg, "drive-strength")
        need(v and len(v) == 4 and u32s(v)[0] == drive, "board_pins: drive %s" % bus)


def max_phandle(f):
    return max(phandle(f, n) for n in nodes(f))


def nodes(f):
    # fdt_next_node con profundidad acumulada (si se pasa siempre 0, se para al subir de nivel)
    n, d = 0, 0
    yield 0
    while True:
        try:
            n, d = f.next_node(n, d)
        except FdtException:
            return
        if n < 0:
            return
        yield n


def delete_optional(f, path, prop):
    n = po(f, path)
    need(n >= 0, "delete_optional: falta %s" % path)
    try:
        f.delprop(n, prop)
    except FdtException:
        pass


def scope_qup_buses(f):
    parents = ["/soc/qcom,qupv3_1_geni_se@8c0000", "/soc/qcom,qupv3_1_geni_se@8c0000/i2c@890000",
               "/soc/qcom,qupv3_0_geni_se@ac0000"]
    admitted = [["i2c@890000"], ["ktz8866@11"], ["i2c@a80000", "spi@a90000"]]
    for p, adm in zip(parents, admitted):
        par = po(f, p)
        need(par >= 0, "scope_qup: falta %s" % p)
        try:
            ch = f.first_subnode(par)
        except FdtException:
            ch = -1
        while ch >= 0:
            if f.get_name(ch) not in adm:
                f.setprop_str(ch, "status", "disabled")
            try:
                ch = f.next_subnode(ch)
            except FdtException:
                ch = -1


def pair_backlights(f):
    sec = po(f, "/soc/qcom,qupv3_1_geni_se@8c0000/i2c@890000/ktz8866@11")
    need(sec >= 0, "pair_backlights: secundario")
    ph = phandle(f, sec)
    if not ph:
        ph = max_phandle(f) + 1
        f.setprop_u32(sec, "phandle", ph)
    f.setprop_str(sec, "compatible", "xiaomi,uke-ktz8866-secondary")
    pri = po(f, "/soc/qcom,qupv3_0_geni_se@ac0000/i2c@a80000/ktz8866@11")
    need(pri >= 0, "pair_backlights: primario")
    f.setprop_str(pri, "compatible", "xiaomi,uke-ktz8866-primary")
    f.setprop_u32(pri, "xiaomi,secondary", ph)


def scope_smmu_clients(f):
    paths = ["/soc/ufshc@1d84000", "/soc/ssusb@a600000", "/soc/qcom,gpi-dma@a00000",
             "/soc/qcom,qupv3_0_geni_se@ac0000", "/soc/qcom,qupv3_1_geni_se@8c0000",
             "/soc/qcom,gpi-dma@800000", "/soc/qcom,wcn6750"]
    sids = [0x60, 0x40, 0xB6, 0xA3, 0x423, 0x436, 0x1400]
    masks = [0, 0, 0, 0, 0, 0, 1]
    smmu = po(f, "/soc/apps-smmu@15000000")
    ph = phandle(f, smmu) if smmu >= 0 else 0
    need(ph, "scope_smmu: apps-smmu sin phandle")
    for p, s, m in zip(paths, sids, masks):
        n = po(f, p)
        need(n >= 0, "scope_smmu: falta %s" % p)
        v = gp(f, n, "iommus")
        need(v and len(v) == 12 and u32s(v) == [ph, s, m],
             "scope_smmu: iommus de %s = %s (esperado <smmu %#x %#x>)" % (p, v and [hex(x) for x in u32s(v)], s, m))
    adm = set(paths)
    disabled = []
    # recorrido VIVO como el C (fdt_next_node con depth=NULL): los offsets cambian al escribir status
    n, d = 0, 0
    while True:
        try:
            n, d = f.next_node(n, 1000)
        except FdtException:
            break
        if n < 0:
            break
        v = gp(f, n, "iommus")
        if v is None:
            continue
        need(len(v) > 0 and len(v) % 4 == 0, "scope_smmu: iommus malformado %s" % f.get_name(n))
        v = u32s(v)
        pos, scoped = 0, False
        while pos < len(v):
            prov = v[pos]
            pos += 1
            o = by_ph(f, prov)
            need(o >= 0, "scope_smmu: proveedor inexistente")
            c = gp(f, o, "#iommu-cells")
            need(c is not None and len(c) == 4, "scope_smmu: #iommu-cells")
            cnt = u32s(c)[0]
            need(cnt <= len(v) - pos, "scope_smmu: celdas")
            if prov == ph:
                scoped = True
            pos += cnt
        if scoped and f.get_path(n) not in adm:
            f.setprop_str(n, "status", "disabled")
            disabled.append(f.get_path(n))
    return disabled


def framebuffer(f):
    W, H = 3200, 2136
    FB = W * 4 * H
    bl = po(f, "/soc/qcom,qupv3_0_geni_se@ac0000/i2c@a80000/ktz8866@11")
    need(bl >= 0, "framebuffer: backlight")
    ph = phandle(f, bl)
    if not ph:
        ph = max_phandle(f) + 1
        f.setprop_u32(bl, "phandle", ph)
    panel = f.add_subnode(0, "panel-uke-handoff")
    pph = max_phandle(f) + 1
    f.setprop_str(panel, "compatible", "xiaomi,uke-panel-handoff")
    f.setprop_str(panel, "status", "disabled")
    f.setprop_u32(panel, "phandle", pph)
    f.setprop_u32(panel, "width-mm", 237)
    f.setprop_u32(panel, "height-mm", 158)
    sp = po(f, "/reserved-memory/splash_region")
    need(sp >= 0, "framebuffer: sin /reserved-memory/splash_region")
    r = gp(f, sp, "reg")
    need(r and len(r) == 16, "framebuffer: splash reg")
    a, b, c, d = u32s(r)
    addr, length = (a << 32) | b, (c << 32) | d
    need(addr and not addr & 4095 and FB <= length <= 128 * 1024 * 1024 and gp(f, sp, "reusable") is None,
         "framebuffer: splash addr=%#x len=%#x" % (addr, length))
    f.setprop(sp, "no-map", b"")
    ch = po(f, "/chosen")
    need(ch >= 0, "framebuffer: sin /chosen")
    f.setprop_u32(ch, "#address-cells", 2)
    f.setprop_u32(ch, "#size-cells", 2)
    f.setprop(ch, "ranges", b"")
    name = "framebuffer@%x" % addr
    try:
        node = f.subnode_offset(ch, name)
    except FdtException:
        node = f.add_subnode(ch, name)
    f.setprop_str(node, "compatible", "simple-framebuffer")
    f.setprop_u32(node, "panel", pph)
    f.setprop_u32(node, "backlight", ph)
    f.setprop(node, "reg", struct.pack(">4I", a, b, 0, FB))
    f.setprop_u32(node, "width", W)
    f.setprop_u32(node, "height", H)
    f.setprop_u32(node, "stride", W * 4)
    f.setprop_str(node, "format", "a8r8g8b8")
    f.setprop_str(node, "status", "okay")
    ch = po(f, "/chosen")
    f.setprop_str(ch, "stdout-path", "/chosen/" + name)
    return "%#x+%#x" % (addr, length)


def overlay(dtb_bytes, dtbos, out):
    tmp = out + ".in.dtb"
    open(tmp, "wb").write(dtb_bytes)
    r = subprocess.run(["fdtoverlay", "-i", tmp, "-o", out] + dtbos, capture_output=True, text=True)
    os.unlink(tmp)
    need(r.returncode == 0, "fdt_overlay_apply FALLO (%s): %s" % (dtbos, r.stderr.strip()))
    return open(out, "rb").read()


def main():
    merged, bootargs_file, ufs, usb, disp, outp = sys.argv[1:7]
    raw = bytearray(open(merged, "rb").read())
    f = libfdt.Fdt(raw)
    f.resize(CAP)
    ch = po(f, "/chosen")
    if ch < 0:
        ch = f.add_subnode(0, "chosen")
    # el ABL pone aqui la cmdline del boot.img + sus anadidos (incl. msm_drm.dsi_display0=...)
    f.setprop(ch, "bootargs", open(bootargs_file, "rb").read().strip() + b"\0")
    f.pack()
    size = f.totalsize()
    print("entrada: %s (%d B con bootargs)" % (merged, size))
    try:
        need(size <= CAP, "entrada > 2 MiB")
        model = gp(f, 0, "model")
        if model != MODEL:
            print("RESULTADO 0 (foreign): model=%r -> el kernel usaria el DT crudo del ABL" % model)
            return 2
        bid = gp(f, 0, "qcom,board-id")
        need(bid and len(bid) == 8 and u32s(bid) == [8, 0], "board-id %s" % (bid and u32s(bid)))
        need(compat_ok(f, 0, "qcom,cliffs-mtp"), "compatible sin qcom,cliffs-mtp")
        print("  model/board-id <8 0>/qcom,cliffs-mtp: OK")
        path_reg(f, "/soc/ufshc@1d84000", 0x1D84000, 0x3000)
        path_reg(f, "/soc/ufsphy_mem@1d80000", 0x1D80000, 0x2000)
        for fn in (reboot_cell, wifi_graph, legacy_layout, gpu_opps, backlight_bus, spi_graph, board_pins):
            fn(f)
            print("  %s: OK" % fn.__name__)
        # fdt_open_into + overlays UFS y USB (fdt_overlay_apply)
        out = overlay(bytes(f.as_bytearray()[: f.totalsize()]), [ufs, usb], outp + "-ufsusb.dtb")
        print("  overlays UFS+USB aplicados (%d B)" % len(out))
        f = libfdt.Fdt(bytearray(out))
        f.resize(CAP)
        delete_optional(f, "/soc/qcom,spmi@c42d000/qcom,pmk8550@0/sdam@7000/ufs_dev@ad", "bits")
        delete_optional(f, "/soc/ufshc@1d84000", "msi-parent")
        delete_optional(f, "/soc/ufshc@1d84000", "shared-ice-cfg")
        delete_optional(f, "/soc/ssusb@a600000", "interrupts-extended")
        delete_optional(f, "/soc/ssusb@a600000", "extcon")
        delete_optional(f, "/soc/ssusb@a600000", "usb-role-switch")
        scope_qup_buses(f)
        pair_backlights(f)
        delete_optional(f, "/soc/qcom,qupv3_0_geni_se@ac0000/spi@a90000/novatek@0", "panel")
        f.setprop(po(f, "/soc/qcom,qupv3_0_geni_se@ac0000/spi@a90000/novatek@0"), "pinctrl-names",
                  b"default\0sleep\0")
        f.setprop_str(po(f, "/soc/qcom,qupv3_0_geni_se@ac0000/spi@a90000/goodix-berlin@0"), "status", "disabled")
        dis = scope_smmu_clients(f)
        print("  scope_smmu_clients: OK (%d consumidores del apps-smmu deshabilitados)" % len(dis))
        sp = framebuffer(f)
        print("  framebuffer: OK (splash %s)" % sp)
        f.pack()
        print("RESULTADO uke_abl_transform = 1 (ADMITIDO), %d B" % f.totalsize())
        # ----- uke_abl_native -----
        f.resize(CAP)
        need(compat_ok(f, 0, "xiaomi,uke"), "native: raiz sin xiaomi,uke")
        ch = po(f, "/chosen")
        ba = gp(f, ch, "bootargs")
        need(ba and ba.endswith(b"\0") and SELECTOR in ba, "native: bootargs sin %s" % SELECTOR.decode())
        so = gp(f, ch, "stdout-path")
        need(so and so.startswith(b"/chosen/framebuffer@"), "native: stdout-path")
        fbp = so[:-1].decode()
        need(compat_ok(f, po(f, fbp), "simple-framebuffer"), "native: framebuffer")
        bl = "/soc/qcom,qupv3_0_geni_se@ac0000/i2c@a80000/ktz8866@11"
        need(compat_ok(f, po(f, bl), "xiaomi,uke-ktz8866-primary") and phandle(f, po(f, bl)), "native: backlight")
        for p in ("/soc/display_gpio_regulator_vsp", "/soc/display_gpio_regulator_vsn"):
            n = po(f, p)
            need(n >= 0 and compat_ok(f, n, "regulator-fixed") and phandle(f, n), "native: %s" % p)
        sym = po(f, "/__symbols__")
        need(sym >= 0, "native: sin /__symbols__")
        f.setprop_str(sym, "uke_primary_backlight", bl)
        f.setprop_str(sym, "display_panel_vsp", "/soc/display_gpio_regulator_vsp")
        f.setprop_str(sym, "display_panel_vsn", "/soc/display_gpio_regulator_vsn")
        print("  native: precondiciones OK (xiaomi,uke, selector O82-42 en bootargs, fb, ktz primario, vsp/vsn)")
        f.pack()
        out = overlay(bytes(f.as_bytearray()[: f.totalsize()]), [disp], outp + "-final.dtb")
        need(len(out) <= CAP, "native: resultado > 2 MiB")
        f = libfdt.Fdt(bytearray(out))
        f.resize(CAP)
        f.setprop_str(po(f, fbp), "status", "disabled")
        f.delprop(po(f, "/chosen"), "stdout-path")
        f.pack()
        open(outp + "-final.dtb", "wb").write(bytes(f.as_bytearray()[: f.totalsize()]))
        print("RESULTADO uke_abl_native = OK (overlay display O82-42 7 modos aplicado), %d B -> %s-final.dtb"
              % (f.totalsize(), outp))
        return 0
    except Reject as e:
        print("RESULTADO RECHAZO (<0 -> cuelgue en el kernel): %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
