#!/usr/bin/env python3
# sostener-fb.py on|off — EXPERIMENTO A/B en caliente (root, en la tablet), sin reiniciar Hyprland.
# Simula lo que hará aq-keepfb.so: abre un handle GEM en el drm_file de KMS de Hyprland para cada FB
# que tiene creado (DRM_IOCTL_MODE_GETFB2 sobre un dup del fd de Hyprland, con pidfd_getfd). Con ese
# handle, msm mantiene vma_ref > 0 y deja de desmapear/mapear el búfer de escaneo en cada commit.
# `off` cierra exactamente esos handles (GEM_CLOSE) y deja todo como estaba. Estado en /run/uke-sostener-fb.json.
import ctypes, json, os, re, struct, sys, fcntl
ST = "/run/uke-sostener-fb.json"
libc = ctypes.CDLL(None, use_errno=True)
SYS_pidfd_open, SYS_pidfd_getfd = 434, 438
GETFB2 = 0xC06864CE          # DRM_IOWR(0xCE, struct drm_mode_fb_cmd2) (104 bytes)
GEM_CLOSE = 0x40086409       # DRM_IOW(0x09, struct drm_gem_close)

def hypr_kms_fd():
    pid = int(os.popen("pgrep -x Hyprland").read().split()[0])
    pfd = libc.syscall(SYS_pidfd_open, pid, 0)
    if pfd < 0: raise OSError(ctypes.get_errno(), "pidfd_open")
    # el fd de card1 que usa Aquamarine es el que tiene FB: probamos los de card1 en orden
    fds = [int(n) for n in os.listdir(f"/proc/{pid}/fd") if os.readlink(f"/proc/{pid}/fd/{n}") == "/dev/dri/card1"]
    out = []
    for n in sorted(fds):
        fd = libc.syscall(SYS_pidfd_getfd, pfd, n, 0)
        if fd >= 0: out.append((n, fd))
    os.close(pfd)
    return pid, out

def fb_ids():
    txt = open("/sys/kernel/debug/dri/1/framebuffer").read()
    return [int(m.group(1)) for m in re.finditer(r"framebuffer\[(\d+)\]:\n\tallocated by = Hyprland", txt)]

def on():
    if os.path.exists(ST): sys.exit("ya está activo: " + ST)
    pid, fds = hypr_kms_fd(); ids = fb_ids(); held = []
    for n, fd in fds:
        for fb in ids:
            buf = bytearray(104); struct.pack_into("I", buf, 0, fb)
            try: fcntl.ioctl(fd, GETFB2, buf, True)
            except OSError: continue          # ese FB no es de este drm_file
            w, h = struct.unpack_from("II", buf, 4); hs = [x for x in struct.unpack_from("4I", buf, 20) if x]
            held.append({"fdnum": n, "fb": fb, "size": f"{w}x{h}", "handles": hs})
    json.dump({"pid": pid, "held": held}, open(ST, "w"), indent=1)
    for n, fd in fds: os.close(fd)
    print(json.dumps(held))

def off():
    st = json.load(open(ST)); pid, fds = hypr_kms_fd(); byn = dict(fds); r = []
    if st["pid"] != pid: sys.exit("Hyprland ya no es el mismo: nada que cerrar")
    for e in st["held"]:
        for hnd in e["handles"]:
            try: fcntl.ioctl(byn[e["fdnum"]], GEM_CLOSE, struct.pack("II", hnd, 0)); r.append(hnd)
            except OSError as x: r.append(f"{hnd}:{x.errno}")
    for n, fd in fds: os.close(fd)
    os.remove(ST); print("cerrados", r)

{"on": on, "off": off}[sys.argv[1]]()
