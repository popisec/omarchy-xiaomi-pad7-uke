#!/usr/bin/env python3
"""Copia por lista blanca del HEAD del cuaderno privado a un árbol de staging.

Regla (la del 22-oct): solo texto UTF-8, <= 1 MB, fuera binarios, volcados de Android,
salidas (out/), capturas, decompilados del fabricante y servidores personales.
Uso: python3 tools/seleccionar.py PRIVADO DEST
"""
import os, re, subprocess, sys, shutil

priv, dest = sys.argv[1], sys.argv[2]
MAX = 1_000_000

FUERA_PREFIJOS = (
    "android/", "archivo/", "out/", "build/stage-escritorio/", "build/backup/",
    "build/backup-par-bueno/", "build/bootimg/", "build/init/", "build/logs/",
    "build/evidencia/", "build/android/", "build/vendor-re/", "build/gates/bin/",
    "build/gates/lib/", "capas/5-servidores/", "docs/ledger/",
    "docs/diseno/",  # maquetas de diseno: llevan nombres, estudios y musica del dueno
)
FUERA_RE = re.compile(
    r"(^|/)(out|out-[^/]*|capturas[^/]*|[^/]*(?:decomp|disasm)[^/]*(?=/)|[^/]*-disasm\.txt|binarios|firmware|"
    r"symtab-xiaomi[^/]*|fsm-blob-decoded[^/]*|fs19xx-presets\.h|fs19xx-pll-table[^/]*|"
    r"backup-previo|__pycache__|node_modules)(/|$)"
)
FUERA_EXT = re.compile(
    r"\.(ko|o|so(\.\d+)*|cmd|bin|elf|mbn|mdt|b\d\d|img|simg|dtb|dtbo|acdb|qdb|fsm|dng|raw|"
    r"tar|tar\.[a-z0-9]+|zip|apk|log|pem|key|gz|xz|zst|bz2|7z|iso|qcow2|deb|rpm|tgz|"
    r"png|jpe?g|gif|webp|mp4|webm|wav|flac|ogg|opus|mp3|pdf|pyc|sqlite|db)$", re.I)
RAIZ_FUERA = {"bin", "charge", "kernel", "out"}  # symlinks de comodidad de la raíz
# Informes que tratan de la propia publicacion o de cuentas del autor: no salen.
FICHEROS_FUERA = {
    "docs/informes/apps-escritorio/PUBLICAR-AUDITORIA-20261022.md",
    "docs/informes/apps-escritorio/BITWARDEN-PASSKEYS-20261025.md",
    "docs/informes/apps-escritorio/NEXTCLOUD-MARCADORES-BORRADOS-20261026.txt",  # lista de ficheros personales
    "docs/informes/apps-escritorio/koi-estado-final/index.html",  # maquetas con datos personales
    "docs/planes/koi-ab/index.html",
    "docs/informes/android/ANDROID-POWER-DPU-20261013.md",  # extractos de desensamblado / ACDB del fabricante
    "docs/informes/arranque-flash/SPLIT-LINK-O82-20261013.md",  # extractos de desensamblado / ACDB del fabricante
    "docs/informes/arranque-flash/SECUENCIA-ENCENDIDO-ANDROID-O82-20261012.md",  # extractos de desensamblado / ACDB del fabricante
    "build/gates/PRE-REGISTRO-F4-L34.md",  # extractos de desensamblado / ACDB del fabricante
    "docs/informes/audio/AUDIO-ACDB-20261018.md",  # extractos de desensamblado / ACDB del fabricante
    "docs/informes/metodo-auditorias/BARRIDO-W2-RE-VOTOGX-20261009.md",  # extractos de desensamblado / ACDB del fabricante
    "docs/informes/pantalla-gpu/INV-GMU-BIN-20261008.md",  # extractos de desensamblado / ACDB del fabricante
    "docs/informes/pantalla-gpu/ANDROID-DSI-PROFUNDO-20261013.md",  # extractos de desensamblado / ACDB del fabricante
    "build/rootfs/etc-base/etc/shadow",   # hashes de contrasenas
    "build/rootfs/etc-base/etc/gshadow",
}

files = subprocess.run(["git", "-C", priv, "ls-files", "-z"], capture_output=True,
                       check=True).stdout.decode().split("\0")
n_ok = n_fuera = 0
fuera_por = {}
links = []
for f in filter(None, files):
    src = os.path.join(priv, f)
    motivo = None
    if f in RAIZ_FUERA:
        motivo = "symlink-raiz"
    elif f in FICHEROS_FUERA:
        motivo = "lista"
    elif f.startswith(FUERA_PREFIJOS):
        motivo = "prefijo"
    elif FUERA_RE.search(f):
        motivo = "carpeta"
    elif FUERA_EXT.search(f):
        motivo = "extension"
    elif os.path.islink(src):
        links.append(f)
        continue
    elif not os.path.isfile(src):
        motivo = "no-existe"
    elif os.path.getsize(src) > MAX:
        motivo = "grande"
    else:
        with open(src, "rb") as fh:
            data = fh.read()
        if b"\0" in data:
            motivo = "binario"
        else:
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                motivo = "no-utf8"
    if motivo:
        n_fuera += 1
        fuera_por[motivo] = fuera_por.get(motivo, 0) + 1
        continue
    d = os.path.join(dest, f)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copy2(src, d)
    n_ok += 1

# symlinks: solo si su destino entra en la copia
n_links = 0
for f in links:
    tgt = os.readlink(os.path.join(priv, f))
    real = os.path.normpath(os.path.join(os.path.dirname(f), tgt))
    if os.path.exists(os.path.join(dest, real)):
        d = os.path.join(dest, f)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        os.symlink(tgt, d)
        n_links += 1
print(f"copiados {n_ok}, symlinks {n_links}/{len(links)}, fuera {n_fuera}: {fuera_por}")
