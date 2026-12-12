#!/usr/bin/env python3
# redact.py — anonimiza un árbol antes de publicarlo.
#
# POR QUE EXISTE. El repo publico es una COPIA del cuaderno privado, y el
# cuaderno privado tiene datos del entorno del autor que no deben salir: su
# nombre de usuario, sus IPs de la tailnet, el dominio real de su tailnet, su
# email, las MAC de sus aparatos y las rutas de su maquina. Copiar con rsync
# los filtra en silencio.
#
# QUE HACE. Aplica, en orden, estas reglas a los ficheros de TEXTO del arbol:
#
#   rutas      /home/<usuario>/...      -> /home/USUARIO/...
#              ~/<proyecto>/...          -> se deja (el nombre del proyecto no
#                                          es un dato: es el titulo del repo)
#   usuario    el nombre de usuario     -> USUARIO (regla privada: el nombre no va en el repo)
#   IPs        100.x que no sea 100.64.0.x -> 100.64.0.x
#   dominios   <algo>.ts.net real      -> <algo>.tailnet-ejemplo.ts.net
#   hostnames  los del entorno         -> PC-PORTATIL / SERVIDOR-01
#   MACs       02:00:5e:00:00:xx (bit local) y las de hardware
#   emails     los personales (los de commits del kernel van en allowlist)
#   series     SERIE0001
#   SSIDs      RED-EJEMPLO-n
#
# USO:
#   python3 tools/redact.py --raiz DIR [--dry-run] [--fichero F]
#
# Lo que no puede hacer: inventar el ritmo de lo que hay que sustituir. Las
# reglas viven en REDACCIONES, al principio del fichero, para que se ajusten.
# Y despues hay que pasar los checks: un redact que cambia algo de mas se ve
# en el diff.

import argparse
import os
import re
import subprocess
import sys

# --- las reglas ------------------------------------------------------------
# (regex, replacement, descripcion). Se aplican en orden; la primera que
# casa gana, asi que las mas especificas van antes.
REDACCIONES = [
    # proyectos hermanos del autor: solo se deja la ruta de ESTE repo
    (re.compile(r"(?<![\w.-])((?:~|/home/(?:USUARIO|usuario)|\$HOME)/)?proyectos/(?:(?:tablet|dsh|hardware|varios|_archivo)/)?(?!omarchy-uke\b|otro-proyecto\b)[A-Za-z0-9_.-]+"),
     r"\1proyectos/otro-proyecto", "ruta de otro proyecto"),
    # huellas de claves SSH (host o cliente), claves publicas y sal de hashes de shadow
    (re.compile(r"SHA256:(?!<huella>)[A-Za-z0-9+/]{8,}[A-Za-z0-9+/…=.]*"), "SHA256:<huella>", "huella SSH"),
    (re.compile(r"\b(ssh-(?:ed25519|rsa)|ecdsa-sha2-nistp256) AAAA[A-Za-z0-9+/=…]+"), r"\1 <clave publica>", "clave publica SSH"),
    (re.compile(r"\$(6|5|y|2[aby])\$(?!<sal>)[A-Za-z0-9./]+\$"), r"$\1$<sal>$", "sal de hash"),
    # rutas del home del PC del autor
    (re.compile(r"~/\.omarchy-home/"), "~/", "ruta del entorno"),
    # numero de serie del aparato (serialno de fastboot/adb): serialno X, SERIAL=X, SERIAL:-X, Serial: X
    (re.compile(r"(?i)(\bserial(?:no| number)?\b[\s:=\"'-]{1,3})(?!SERIE0001)[0-9a-f]{8,16}\b"), r"\1SERIE0001", "numero de serie"),
    # IPv6 de una tailnet (derivada de la clave del nodo)
    (re.compile(r"\bfd7a:115c:a1e0:(?!:1\b)[0-9a-f:]+[0-9a-f]\b", re.I), "fd7a:115c:a1e0::1", "IPv6 de tailnet"),
    # enlaces a artefactos privados de claude.ai (maquetas para el dueno)
    (re.compile(r"https://claude\.ai/artifact/[A-Za-z0-9_-]+"), "(maqueta privada)", "enlace privado"),
    # contrasenas en claro en ordenes (sshpass -p <CONTRASEÑA-PC>
    (re.compile(r"(sshpass\s+-p\s+)(?!…|<)\S+"), r"\1<CONTRASEÑA-PC>", "contrasena sshpass"),
    # SSIDs de las redes WiFi del entorno (casa, vecinos)
    (re.compile(r"\btail[0-9a-f]{6}\b"), "tailnet-ejemplo", "nombre de tailnet"),
    # IPs de las LAN de casa (el enlace USB 192.168.42.x es inocuo y se deja)
    (re.compile(r"\b192\.168\.(?!42\.)[0-9]{1,3}\.([0-9]{1,3})\b"), r"192.0.2.\1", "IP de LAN"),
    # correos personales de proveedores de consumo (el contacto publico es tutamail)
    (re.compile(r"\b[a-z0-9._%+-]+@(?:gmail|hotmail|outlook|yahoo|proton|icloud|gmx)\.[a-z.]{2,6}\b", re.I),
     lambda m: m.group(0) if _correo_publico(m) else "USUARIO@example.invalid", "email personal"),
    # el dominio real de la tailnet (el host se anonima entero)
    (re.compile(r"(?<![\w.-])(?!tailnet-ejemplo\b)(?:[a-z0-9-]+\.)?[a-z0-9-]+\.ts\.net\b"),
     "tailnet-ejemplo.ts.net", "dominio de tailnet"),
    # la IP real del aparato y del servidor
    (re.compile(r"\b100\.(?!64\.0\.)([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\b"),
     r"100.64.0.\3", "IP de tailnet"),
    # rutas del usuario
    # /home/omarchy, /home/alarm y /home/root son de la TABLET (su usuario y
    # la imagen base), no del autor.
    (re.compile(r"/home/(?!omarchy\b|alarm\b|root\b|USUARIO\b|usuario\b)[a-z][a-z0-9_-]*/"),
     "/home/USUARIO/", "ruta /home"),
    # hostnames del entorno
    # MACs: solo las que no son ya la convencion del repo
    # Solo las MACs de un OUI real. Las de prueba (AA:BB:CC:..., 00:00:00:...,
    # 02:11:22:33:44:55, 11:22:33:44:55:66) y la convencion del repo
    # (02:00:5e:00:00:xx) se dejan como estan.
    (re.compile(r"\b(?!(?:00:00:00|11:22:33|22:33:44|33:44:55|44:55:66|aa:bb:cc|02:00:00|02:00:5e|02:11:22|02:aa:bb|02:ab:cd):)"
                r"[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:"
                r"[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}\b", re.IGNORECASE),
     "02:00:5e:00:00:xx", "direccion MAC"),
    # series y SSIDs
    (re.compile(r"\bSERIAL\s*[:=]\s*[A-Za-z0-9]{6,}\b"), "SERIAL=SERIE0001", "numero de serie"),
    (re.compile(r"\bSERIE\d{4}\b"), "SERIE0001", "numero de serie"),
    # Correos personales. Solo los de correo de CONSUMO: los de una UNIDAD DE
    # SYSTEMD (modprobe@fuse.service) no son correos (el dominio no es un TLD
    # de correo), y el contacto del autor (tutamail) es publico: esta en
    # SECURITY.md.
    (re.compile(r"\b[a-z][a-z0-9._%+-]*@"
                r"(?!(?:gmail|hotmail|outlook|yahoo|proton|icloud|163|126|qq|mail\.ru|gmx|"
                r"fastmail|zoho|tutamail|example|invalid|kernel|svc|build))"
                r"(?![A-Za-z0-9.-]+\.(?:service|target|socket|device|mount|swap|timer|path|scope|slice)\b)"
                r"(?![0-9a-f]+[.,:])"  # nodo de device tree / interconnect: qns_llcc@24100000.interconnect
                r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
     lambda m: m.group(0) if _correo_publico(m) else "USUARIO@example.invalid", "email"),
]

# Correos que se dejan: los de la allowlist (autores upstream, publicos) y los
# Message-ID de lore.kernel.org (son identificadores publicos, no buzones).
PERMITIDOS = set()


def _correo_publico(m):
    if m.group(0).lower() in PERMITIDOS:
        return True
    previo = m.string[max(0, m.start() - 40):m.start()]
    return "lore.kernel.org/" in previo or "patchwork" in previo or "Message-ID" in previo

# Codigo y parches de terceros: sus correos son de autores upstream (publicos).
CODIGO_UPSTREAM = (".c", ".h", ".diff", ".patch", ".dts", ".dtsi", ".dtso")

# Ficheros que NO se tocan (binarios, y los que son datos oficiales).
NO_TOCAR_SUFIJOS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".pdf",
                    ".gz", ".xz", ".zst", ".bz2", ".7z", ".zip", ".tar", ".ko",
                    ".bin", ".elf", ".img", ".o")


# Arboles de TERCEROS: no se tocan. El codigo del kernel es GPL y hay que
# dejarlo byte a byte, o el build deja de reproducir y la licencia se rompe.
EXCLUIR_DIRS = (
    "tools/",
    ".github/",
    # rutas de la estructura por capas (6-dic-2026)
    "capas/3-escritorio/teclado-y-gestos/touch-mode/upstream/",
    "capas/3-escritorio/teclado-y-gestos/touch-mode/fork/dict/",
    "capas/2-sistema/multimedia/audio/topology/src/",
    "build/kernel-pokes/", "build/vendor-re/", "build/android/",
    "build/stage-escritorio/", "build/bootimg/", "build/logs/",
    "build/linux-", "build/gates/prepara/novatek/upstream/",
    "build/rootfs/deploy/touch-mode/upstream/",
    "build/rootfs/deploy/touch-mode/backup-previo/",
    "build/rootfs/deploy/audio/topology/src/",
    ".git/", "node_modules/", "__pycache__/",
)


def es_excluido(rel):
    return any(rel.startswith(d) or ("/" + d) in ("/" + rel) for d in EXCLUIR_DIRS)


def solo_versionados(raiz):
    """Los ficheros que git versiona, si el arbol es un repo. Si no, todos."""
    try:
        out = subprocess.run(["git", "-C", raiz, "ls-files", "-z"],
                             capture_output=True, timeout=120)
        if out.returncode != 0 or not out.stdout:
            return None
        return {p for p in out.stdout.decode("utf-8", "replace").split("\0") if p}
    except Exception:
        return None


def es_texto(p):
    try:
        with open(p, "rb") as f:
            cabeza = f.read(4096)
    except OSError:
        return False
    if not cabeza:
        return False
    if b"\0" in cabeza:
        return False
    try:
        cabeza.decode("utf-8")
    except UnicodeDecodeError as e:
        # la cabeza puede cortar un caracter multibyte por la mitad (n, tildes):
        # eso no lo hace binario. Antes esto dejaba ficheros SIN anonimizar.
        if not (len(cabeza) == 4096 and e.start >= len(cabeza) - 3):
            return False
    return True


def allowlist_emails(repo):
    f = os.path.join(repo, "tools", "allowlist-emails.txt")
    out = set()
    if os.path.exists(f):
        for l in open(f, encoding="utf-8"):
            l = l.strip()
            if l and not l.startswith("#"):
                out.add(l.lower())
    return out


def reglas_extra(ruta):
    """Reglas privadas (SSIDs, nombres...) que NO pueden vivir en el repo publico:
    publicarlas aqui publicaria el propio dato. Formato: regex<TAB>sustitucion."""
    out = []
    if ruta and os.path.exists(ruta):
        for l in open(ruta, encoding="utf-8"):
            l = l.rstrip("\n")
            if not l or l.startswith("#") or "\t" not in l:
                continue
            rx, rep = l.split("\t", 1)
            out.append((re.compile(rx), rep, "regla privada"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--extra", default=os.path.expanduser("~/.config/omarchy-uke/redact-privado.tsv"),
                    help="reglas privadas, fuera del repo (por defecto %(default)s)")
    ap.add_argument("--sin-extra", action="store_true", help="seguir aunque falten las reglas privadas")
    args = ap.parse_args()
    if not os.path.exists(args.extra) and not args.sin_extra:
        print(f"ERROR: faltan las reglas privadas {args.extra} (SSIDs, nombres...).\n"
              "Sin ellas se publicarian datos reales. Usa --sin-extra solo si sabes lo que haces.",
              file=sys.stderr)
        return 2
    REDACCIONES[:0] = reglas_extra(args.extra)
    raiz = os.path.abspath(args.raiz)

    PERMITIDOS.update(allowlist_emails(raiz))
    cambios = {}
    versionados = solo_versionados(raiz)

    for dirpath, dirnames, filenames in os.walk(raiz):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", "__pycache__")]
        for f in filenames:
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, raiz)
            if es_excluido(rel):
                continue
            if versionados is not None and rel not in versionados:
                continue
            if p.endswith(NO_TOCAR_SUFIJOS):
                continue
            if not es_texto(p):
                continue
            try:
                t = open(p, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            o = t
            n = 0
            codigo_upstream = rel.endswith(CODIGO_UPSTREAM) or "dmesg" in rel or "migas" in rel or "consola" in rel
            for rx, rep, desc in REDACCIONES:
                if desc.startswith("email") and codigo_upstream:
                    continue  # autores upstream del kernel (GPL) y logs del kernel: se dejan byte a byte
                t, k = rx.subn(rep, t)
                n += k
            # los correos de la allowlist se restauran (el autor de un commit
            # del kernel firma con su direccion real, y esa es publica).
            # En CODIGO (scripts, QML, JSON, configs) el marcador tiene que ser un nombre valido:
            # USUARIO -> usuario (usuario-uke, usuario.serpbar, /home/usuario). En textos se queda USUARIO.
            if not rel.endswith((".md", ".txt")):
                t, k = re.subn(r"\bUSUARIO\b(?!@example\.invalid)", "usuario", t)
                n += k
            if t != o:
                cambios[rel] = n
                if not args.dry_run:
                    open(p, "w", encoding="utf-8").write(t)

    total = sum(cambios.values())
    print(f"ficheros tocados: {len(cambios)} | sustituciones: {total}")
    for rel, n in sorted(cambios.items(), key=lambda kv: -kv[1])[:25]:
        print(f"  {n:4d}  {rel}")
    if args.dry_run:
        print("\n(--dry-run: no se ha escrito nada)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
