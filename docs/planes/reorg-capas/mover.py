#!/usr/bin/env python3
"""mover.py — fase 2 de la reorganización por capas (plan: ../REORG-CAPAS-20261206.md).

Uso:  python3 -I mover.py [--repo DIR] [--go] PASO
  Sin --go: ENSAYO (dice qué haría; no toca nada).   Con --go: lo hace y commitea (solo el índice).

PASOS, en este orden (un commit cada uno salvo linea-base y verificar):
  linea-base   bash -n / py_compile / comprobaciones de solo-PC, con ssh/scp bloqueados -> linea-base-<fecha>.txt
  esqueleto    copia esqueleto/ (READMEs de capas y herramientas) a su sitio
  0 1 2 3 4 5 h   mueve esa capa (MAPA.tsv): git mv, symlink en deploy/ (o kernel, bin), .gitignore
  licencias    restaura «free of charge» en las licencias MIT (estropeado el 26-oct)
  relativas    reescribe las rutas relativas que salen de un componente movido y ya no apuntan bien
  rutas        reescribe deploy/<x>, bin/uke-*, kernel/<x> en scripts y docs VIVOS (no NOTAS, ledger, informes, build/)
  final        reapunta charge, quita las carpetas vacías -h-analisis y revision, quita esqueleto/
  verificar    repite linea-base y compara; symlinks rotos; restos de rutas viejas

Reglas que hace cumplir: el índice tiene que estar vacío antes de cada paso (no se mezcla nada ajeno);
los commits son del índice, nunca con pathspec (así los cambios sin commit de otras sesiones viajan con su
carpeta pero NO entran en el commit); un fichero con cambios sin commit no se reescribe (se avisa);
un fichero ignorado antes de mover tiene que seguir ignorado después (si no, se aborta antes del commit).
"""
import os, re, subprocess, sys, shutil, datetime, filecmp

AQUI = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
GO = "--go" in args
REPO = None
if "--repo" in args:
    REPO = os.path.abspath(args[args.index("--repo") + 1])
pasos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--repo")]
if len(pasos) != 1:
    print(__doc__); sys.exit(64)
PASO = pasos[0]
if REPO is None:
    REPO = subprocess.run(["git", "-C", AQUI, "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
os.chdir(REPO)
REL_AQUI = "docs/planes/reorg-capas"
FIRMA = "\n\nCo-Authored-By: Claude Opus 5.5 <USUARIO@example.invalid>"


def sh(*c, check=True, **kw):
    r = subprocess.run(list(c), capture_output=True, text=True, **kw)
    if check and r.returncode:
        sys.exit(f"FALLO: {' '.join(c)}\n{r.stdout}{r.stderr}")
    return r


def git(*c, **kw):
    return sh("git", *c, **kw)


def hacer(desc, fn=None):
    print(("  HAGO  " if GO else "  HARÍA ") + desc)
    if GO and fn:
        fn()


MAPA = []  # (paso, vieja, nueva)
for l in open(os.path.join(AQUI, "MAPA.tsv")):
    if l.startswith("#") or not l.strip():
        continue
    p, v, n = l.rstrip("\n").split("\t")
    MAPA.append((p, v, n))


def nueva_de(ruta):
    """Ruta vieja (o algo debajo) -> ruta nueva. None si no la mueve el mapa."""
    for _, v, n in sorted(MAPA, key=lambda t: -len(t[1])):
        if ruta == v or ruta.startswith(v + "/"):
            return n + ruta[len(v):]
    return None


def vieja_de(ruta):
    for _, v, n in sorted(MAPA, key=lambda t: -len(t[2])):
        if ruta == n or ruta.startswith(n + "/"):
            return v + ruta[len(n):]
    return None


def indice_vacio():
    if git("diff", "--cached", "--quiet", check=False).returncode:
        sys.exit("ABORTO: el índice tiene cambios preparados (de otra sesión o de un paso a medias):\n"
                 + git("diff", "--cached", "--stat").stdout)


def sucios():
    """Ficheros con cambios sin commit en el árbol (de otras sesiones): no se reescriben."""
    return set(git("diff", "--name-only").stdout.split("\n")) - {""}


def ignorados_y_sueltos(rutas):
    out = {}
    if not rutas:
        return out
    r = git("status", "--porcelain=v1", "--ignored", "-uall", "-z", "--", *rutas)
    for e in r.stdout.split("\0"):
        if e[:2] in ("??", "!!"):
            out[e[3:]] = e[:2]
    return out


def commit(msg):
    if not GO:
        print(f"  HARÍA commit: {msg.splitlines()[0]}")
        return
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("  (nada que commitear)")
        return
    git("commit", "-q", "-m", msg + FIRMA)
    print("  commit " + git("log", "--oneline", "-1").stdout.strip())


# ---------------------------------------------------------------- linea-base / verificar
def ejecutables():
    fs = git("ls-files", "-z", "--", "deploy", "capas", "herramientas", "bin").stdout.split("\0")
    sh_, py = [], []
    for f in fs:
        if not f or not os.path.isfile(f) or os.path.islink(f):
            continue
        if f.endswith(".py"):
            py.append(f)
        elif f.endswith(".sh"):
            sh_.append(f)
        else:
            try:
                with open(f, "rb") as h:
                    l = h.readline(80)
            except OSError:
                continue
            if l.startswith(b"#!") and b"bash" in l:
                sh_.append(f)
            elif l.startswith(b"#!") and b"python" in l:
                py.append(f)
    return sorted(sh_), sorted(py)


def canon(f):
    """Nombre estable antes/después: la ruta vieja."""
    return vieja_de(f) or f


COMPROBACIONES = [  # (componente viejo, orden relativa al componente)
    ("deploy/autorotacion", "bash deploy.sh check"),
    ("deploy/bateria", "bash deploy.sh check"),
    ("deploy/optimizacion", "bash deploy.sh check"),
    ("deploy/registro", "bash deploy.sh check"),
    ("deploy/tablet-t2-rotacion", "bash deploy.sh check"),
    ("deploy/tablet-t4-gestos", "bash deploy.sh check"),
    ("deploy/tactil", "bash deploy.sh check"),
    ("deploy/touch-mode", "bash deploy.sh check"),
    ("deploy/escritorio-tactil", "bash deploy.sh check"),
    ("deploy/arranque", "bash deploy.sh check"),
    ("deploy/arranque", "bash test-bootguard.sh"),
    ("deploy/carga", "bash deploy.sh pc"),
    ("deploy/carga", "bash tests/offline-test.sh"),
    ("deploy/wifi", "bash deploy.sh"),
    ("deploy/omarchy", "bash deploy.sh check"),
    ("deploy/uke-omarchy", "bash -c 'm=\"\"; for t in test/*; do [ -x \"$t\" ] || continue; \"$t\" >/dev/null 2>&1 || m=\"$m $t\"; done; echo \"fallan:${m:- ninguno}\"; [ -z \"$m\" ]'"),
    ("deploy/omamobile-tablet/widgets/uke.koi", "node test.js"),
]


def bloquear_red():
    d = os.path.join(REPO, ".git", "reorg-sin-red")
    os.makedirs(d, exist_ok=True)
    for b in ("ssh", "scp", "sftp", "rsync", "fastboot", "adb"):
        p = os.path.join(d, b)
        with open(p, "w") as h:
            h.write("#!/bin/sh\necho \"RED-BLOQUEADA($0)\" >&2\nexit 97\n")
        os.chmod(p, 0o755)
    env = dict(os.environ)
    env["PATH"] = d + ":" + env["PATH"]
    env["UKE_HOST"] = "USUARIO@example.invalid"
    return env


def linea_base(salida):
    sh_, py = ejecutables()
    lin = []
    for f in sh_:
        r = sh("bash", "-n", f, check=False)
        lin.append(f"bash-n\t{canon(f)}\t{'OK' if r.returncode == 0 else 'FALLA'}")
    for f in py:
        r = sh("python3", "-I", "-c", "import ast,sys;ast.parse(open(sys.argv[1],'rb').read())", f, check=False)
        lin.append(f"py\t{canon(f)}\t{'OK' if r.returncode == 0 else 'FALLA'}")
    env = bloquear_red()
    for comp, orden in COMPROBACIONES:
        d = comp if os.path.isdir(comp) and not os.path.islink(comp) else (nueva_de(comp) or comp)
        if not os.path.isdir(d):
            lin.append(f"check\t{comp}: {orden}\tNO-EXISTE"); continue
        try:
            r = subprocess.run(["timeout", "180", "bash", "-c", orden], cwd=d, env=env, capture_output=True, text=True)
            rc = r.returncode
            red = "RED-BLOQUEADA" in (r.stdout + r.stderr)
            cola = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
            lin.append(f"check\t{comp}: {orden}\trc={rc}{' (quiso red)' if red else ''}\t{cola[0][:120]}")
        except Exception as e:
            lin.append(f"check\t{comp}: {orden}\tERROR {e}")
    with open(salida, "w") as h:
        h.write("\n".join(lin) + "\n")
    fallos = [l for l in lin if "FALLA" in l]
    print(f"  {len(sh_)} scripts bash, {len(py)} python, {len(COMPROBACIONES)} comprobaciones -> {salida}")
    print(f"  fallos de sintaxis: {len(fallos)}")
    for l in fallos:
        print("   ", l)


# ---------------------------------------------------------------- mover una capa
def mover_capa(p):
    filas = [(v, n) for q, v, n in MAPA if q == p]
    indice_vacio()
    viejas = [v for v, _ in filas if os.path.lexists(v) and not os.path.islink(v)]
    if not viejas:
        print("  nada que mover (¿ya movida?)"); return
    antes = ignorados_y_sueltos(viejas)
    for v, n in filas:
        if not os.path.lexists(v) or os.path.islink(v):
            print(f"  ya movida: {v}"); continue
        if os.path.lexists(n):
            sys.exit(f"ABORTO: el destino ya existe: {n}")
        seguidos = git("ls-files", "--", v).stdout.strip()
        if seguidos:
            hacer(f"git mv {v} {n}", lambda v=v, n=n: (os.makedirs(os.path.dirname(n), exist_ok=True), git("mv", v, n)))
        else:
            hacer(f"mv {v} {n}   (sin seguimiento)", lambda v=v, n=n: (os.makedirs(os.path.dirname(n), exist_ok=True), os.rename(v, n)))
        if v.startswith("deploy/"):
            dest = os.path.relpath(n, "deploy")
            hacer(f"ln -s {dest} {v}", lambda v=v, dest=dest: (os.symlink(dest, v), git("add", v)))
    # symlinks de raíz
    if p == "0":
        hacer("rmdir kernel && ln -s capas/0-kernel kernel",
              lambda: (os.rmdir("kernel"), os.symlink("capas/0-kernel", "kernel"), git("add", "kernel")))
    if p == "h":
        hacer("ln -s herramientas/flash bin", lambda: (os.symlink("herramientas/flash", "bin"), git("add", "bin")))
    # .gitignore
    gi = open(".gitignore").read()
    nuevo = gi
    for v, n in sorted(filas, key=lambda t: -len(t[0])):
        nuevo = re.sub(r"(?m)(^!?/?|[\s(`])" + re.escape(v) + r"(?=/|\s|$)", lambda m: m.group(1) + n, nuevo)
    if nuevo != gi:
        cambios = [l for l in nuevo.splitlines() if l not in gi.splitlines()]
        hacer(f".gitignore: {len(cambios)} líneas reescritas", lambda: (open(".gitignore", "w").write(nuevo), git("add", ".gitignore")))
        for l in cambios:
            print("      " + l)
    if not GO:
        return
    nuevas = [n for v, n in filas if os.path.lexists(n)]
    despues = ignorados_y_sueltos(nuevas)
    malos = []
    for f, est in antes.items():
        nf = nueva_de(f) or f
        if despues.get(nf) != est and not (est == "!!" and nf not in despues and any(nf.startswith(k.rstrip("/") + "/") for k, e in despues.items() if e == "!!")):
            malos.append(f"{est} {f} -> {despues.get(nf, 'seguido/ausente')} {nf}")
    nuevos_sueltos = [f for f, e in despues.items() if e == "??" and antes.get(vieja_de(f) or f) != "??"]
    if malos or nuevos_sueltos:
        print("ABORTO ANTES DEL COMMIT: cambió el estado de ficheros ignorados o sin seguimiento:")
        for m in (malos + nuevos_sueltos)[:40]:
            print("   ", m)
        sys.exit("Revisa .gitignore; el índice queda preparado (git diff --cached) para corregir a mano.")
    nombre = {"0": "0-kernel", "1": "1-arranque", "2": "2-sistema", "3": "3-escritorio", "4": "4-apps",
              "5": "5-servidores", "h": "herramientas"}[p]
    commit(f"capas: mover {nombre} ({len(filas)} carpetas; deploy/<x> queda como symlink)\n\n"
           + "\n".join(f"{v} -> {n}" for v, n in filas)
           + "\n\nSolo renombres + symlinks de compatibilidad + .gitignore. Los cambios sin commit de otras\n"
             "sesiones viajan con su carpeta y siguen sin commit. Plan: docs/planes/REORG-CAPAS-20261206.md.")


# ---------------------------------------------------------------- relativas
TEXTO = re.compile(r"\.(sh|py|md|txt|qml|js|lua|conf|service|json|c|h|cmake|desktop|frag|toml|yaml|yml|rules|patch)$|^[^.]*$")
REL = re.compile(r"((?:\.\./)+)([A-Za-z0-9_@][A-Za-z0-9_.@-]*)((?:/[A-Za-z0-9_@][A-Za-z0-9_.@-]*)*)")


def relativas():
    indice_vacio()
    sucio = sucios()
    raices = [n for _, v, n in MAPA if v.startswith("deploy/") or v == "bin"]
    cambios = 0
    for raiz in raices:
        if not os.path.isdir(raiz):
            continue
        for f in git("ls-files", "-z", "--", raiz).stdout.split("\0"):
            if not f or os.path.islink(f) or not os.path.isfile(f) or f.endswith(".patch") or not TEXTO.search(os.path.basename(f)):
                continue
            if os.path.getsize(f) > 2_000_000:
                continue
            vf = vieja_de(f)
            vcomp = vieja_de(raiz)
            try:
                t = open(f, encoding="utf-8").read()
            except UnicodeDecodeError:
                continue

            def rep(m):
                ups, seg, resto = m.group(1), m.group(2), m.group(3) or ""
                destino_viejo = os.path.normpath(os.path.join(os.path.dirname(vf), ups, seg))
                # la ruta ENTERA tiene que existir en el repo (si no, es de la tablet o de otro repo: no se toca)
                completo = nueva_de(os.path.normpath(destino_viejo + resto)) or os.path.normpath(destino_viejo + resto)
                if not os.path.lexists(completo):
                    return m.group(0)
                if destino_viejo == vcomp or destino_viejo.startswith(vcomp + "/") or destino_viejo.startswith(".."):
                    return m.group(0)            # no sale del componente, o sale del repo
                destino = nueva_de(destino_viejo) or destino_viejo
                if not os.path.lexists(destino) or os.path.islink(destino):
                    return m.group(0)            # no existe en el repo: es una ruta de la tablet, no se toca
                nuevo = os.path.relpath(destino, os.path.dirname(f))
                return (nuevo + resto) if nuevo != os.path.normpath(ups + seg) else m.group(0)
            nt = REL.sub(rep, t)
            if nt != t:
                difs = [(a, b) for a, b in zip(t.splitlines(), nt.splitlines()) if a != b]
                if f in sucio:
                    print(f"  AVISO (sin commit de otra sesión, NO se toca): {f}")
                    for a, b in difs:
                        print(f"      - {a.strip()[:150]}\n      + {b.strip()[:150]}")
                    continue
                cambios += 1
                hacer(f"relativas en {f}", lambda f=f, nt=nt: (open(f, "w", encoding="utf-8").write(nt), git("add", f)))
                for a, b in difs:
                    print(f"      - {a.strip()[:150]}\n      + {b.strip()[:150]}")
    print(f"  {cambios} ficheros")
    commit("capas: rutas relativas que cruzan de componente, recalculadas tras la mudanza\n\n"
           "Solo cambian rutas ../ que salían del componente y apuntaban a algo del repo que se movió.")


# ---------------------------------------------------------------- rutas (texto) en vivos
VIVOS_RAIZ = ["AGENTS.md", "README.md", "ESTADO-VIVO.md", "NOTAS-OMARCHY.md", "REGLAS.md", "OBJETIVOS.md"]
NO_TOCAR = ("docs/planes/REORG-CAPAS-20261206.md", REL_AQUI + "/", "capas/README.md", "deploy/README.md")


def vivos():
    fs = list(VIVOS_RAIZ)
    fs += [f for f in git("ls-files", "--", "docs/planes").stdout.split("\n") if re.search(r"20261206.*\.md$", f)]
    fs += [f for f in git("ls-files", "--", "capas", "herramientas").stdout.split("\n") if f]
    out = []
    for f in fs:
        if not f or f.startswith(NO_TOCAR) or f in NO_TOCAR or os.path.islink(f) or not os.path.isfile(f):
            continue
        if f.endswith(".patch") or not TEXTO.search(os.path.basename(f)) or os.path.getsize(f) > 2_000_000:
            continue
        if f.startswith(("capas/0-kernel/pokes/", "capas/0-kernel/trees/", "capas/0-kernel/config/", "capas/0-kernel/configs-k52/")):
            continue                      # árboles y configs del kernel: material de build, no se reescribe
        if f.startswith(("capas/", "herramientas/")) and f.endswith(".md") and not os.path.basename(f).upper().startswith("README"):
            continue                      # informes, pre-registros y notas de componente: históricos, no se reescriben
        out.append(f)
    return out


def rutas():
    indice_vacio()
    sucio = sucios()
    pares = [(v, n) for _, v, n in MAPA if v != "bin"]
    # bin/ es un nombre demasiado común (uke-omarchy/bin/…): solo las tres herramientas de flash
    for h in ("uke-console-cap.sh", "uke-fastboot-watch.sh", "uke-dtbo-check.py"):
        pares.append(("bin/" + h, "herramientas/flash/" + h))
    pares.sort(key=lambda t: -len(t[0]))
    mapa = dict(pares)
    raiz = r"(?<=\$R/)|(?<=\$\{R\}/)|(?<=\$ROOT/)|(?<=\$REPO/)|(?<=omarchy-uke/)|(?<=toplevel\)/)"
    suelto = r"(?<=^)|(?<=[\s`'\"(\[=:,>|])"
    fin = r"(?=[/\s`'\")\],.:;|]|$)"
    alt_todo = "|".join(re.escape(v) for v, _ in pares)
    # kernel/<x> y bin/<x> sueltos dentro de un componente pueden ser subcarpetas suyas: allí solo con prefijo de raíz
    alt_deploy = "|".join(re.escape(v) for v, _ in pares if v.startswith("deploy/"))
    pat_doc = re.compile(f"(?:{suelto}|{raiz})({alt_todo}){fin}", re.M)
    # dentro de un componente: el README admite rutas sueltas; el resto, SOLO rutas del repo ($R/…, omarchy-uke/…),
    # porque lo demás se instala en la tablet y un comentario cambiado ya es una diferencia en 'comprobar'
    pat_readme = re.compile(f"(?:(?:{suelto}|{raiz})({alt_deploy})|(?:{raiz})({alt_todo})){fin}", re.M)
    pat_comp = re.compile(f"(?:{raiz})({alt_todo}){fin}", re.M)
    fijados = set()                       # ficheros con sha fijado en un MANIFEST.sha256: no se tocan
    for m in git("ls-files", "--", "*MANIFEST.sha256").stdout.split():
        base = os.path.dirname(m)
        for l in open(m, errors="ignore"):
            partes = l.split(None, 1)
            if len(partes) == 2:
                r = partes[1].strip().lstrip("*")
                for cand in (os.path.normpath(os.path.join(base, r)), os.path.normpath(os.path.join(base, "root", r))):
                    fijados.add(cand)
    total = 0
    for f in vivos():
        if f in fijados:
            continue
        try:
            t = open(f, encoding="utf-8").read()
        except UnicodeDecodeError:
            continue
        if f.startswith(("capas/", "herramientas/")):
            pat = pat_readme if os.path.basename(f).upper().startswith("README") else pat_comp
        else:
            pat = pat_doc
        nt = pat.sub(lambda m: mapa[next(g for g in m.groups() if g)], t)
        if nt == t:
            continue
        n = sum(1 for a, b in zip(t.splitlines(), nt.splitlines()) if a != b)
        if f in sucio:
            print(f"  AVISO (sin commit de otra sesión, NO se toca; el symlink lo cubre): {f} ({n} líneas)")
            continue
        total += 1
        hacer(f"{f}: {n} líneas", lambda f=f, nt=nt: (open(f, "w", encoding="utf-8").write(nt), git("add", f)))
    print(f"  {total} ficheros")
    commit("capas: rutas vivas a la estructura nueva (scripts de capas/ y herramientas/, docs de la raíz, planes del 6-dic)\n\n"
           "deploy/<x>, bin/uke-*, kernel/<x> -> capas/…, herramientas/…. No se tocan NOTAS, ledger, informes, base ni build/:\n"
           "los cubren los symlinks y la tabla de equivalencias de capas/README.md.")


# ---------------------------------------------------------------- licencias
def licencias():
    """La reorganización del 26-oct (4647f2a3) cambió «charge» por «deploy/carga-adsp» también dentro del texto MIT
    («free of charge»). Se restaura antes de reescribir rutas, para que 'rutas' no lo convierta en otra ruta."""
    indice_vacio()
    sucio = sucios()
    malos = git("grep", "-lE", r"free of (deploy|capas/0-kernel)/carga-adsp", check=False).stdout.split()
    for f in malos:
        if f in sucio:
            print(f"  AVISO (sin commit de otra sesión, NO se toca): {f}"); continue
        t = open(f, encoding="utf-8").read()
        nt = re.sub(r"free of (deploy|capas/0-kernel)/carga-adsp", "free of charge", t)
        hacer(f"{f}: free of charge", lambda f=f, nt=nt: (open(f, "w", encoding="utf-8").write(nt), git("add", f)))
    print(f"  {len(malos)} ficheros")
    commit("Licencias: restaurar «free of charge» (lo rompió el sed charge -> deploy/carga-adsp de 4647f2a3, 26-oct)\n\n"
           "Afectaba a 10 textos MIT de touch-mode (fork, upstream, backup, protocolos XML y el .patch) y de uke.navidrome.")


# ---------------------------------------------------------------- esqueleto / final
def esqueleto():
    indice_vacio()
    src = os.path.join(REL_AQUI, "esqueleto")
    for d, _, fs in os.walk(src):
        for x in fs:
            a = os.path.join(d, x)
            b = os.path.relpath(a, src)
            if os.path.exists(b) and filecmp.cmp(a, b, shallow=False):
                continue
            hacer(f"cp {a} {b}", lambda a=a, b=b: (os.makedirs(os.path.dirname(b), exist_ok=True), shutil.copy2(a, b), git("add", b)))
    commit("capas: esqueleto (READMEs de capas/, cada subárea y herramientas/, y deploy/README.md de compatibilidad)")


def final():
    indice_vacio()
    if os.path.islink("charge") and os.readlink("charge") != "capas/0-kernel/carga-adsp":
        hacer("charge -> capas/0-kernel/carga-adsp",
              lambda: (os.remove("charge"), os.symlink("capas/0-kernel/carga-adsp", "charge"), git("add", "charge")))
    for d in ("-h-analisis", "revision"):
        if os.path.isdir(d) and not os.listdir(d):
            hacer(f"rmdir -- {d}", lambda d=d: os.rmdir(d))
        elif os.path.isdir(d):
            print(f"  {d} NO está vacía: no se toca")
    if os.path.isdir(os.path.join(REL_AQUI, "esqueleto")):
        hacer(f"git rm -r {REL_AQUI}/esqueleto (ya copiado)", lambda: git("rm", "-r", "-q", REL_AQUI + "/esqueleto"))
    commit("capas: charge reapuntado, carpetas vacías fuera, esqueleto retirado")


def verificar():
    import glob
    base = sorted(glob.glob(os.path.join(AQUI, "linea-base-*.txt")))
    linea_base(os.path.join(AQUI, "despues.txt"))
    if base:
        a = {l.split("\t")[0] + "\t" + l.split("\t")[1]: l.split("\t")[2] for l in open(base[0]) if l.count("\t") >= 2}
        b = {l.split("\t")[0] + "\t" + l.split("\t")[1]: l.split("\t")[2] for l in open(os.path.join(AQUI, "despues.txt")) if l.count("\t") >= 2}
        print(f"  comparado con {os.path.basename(base[0])}:")
        dif = 0
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                dif += 1
                print(f"    {k}: {a.get(k)} -> {b.get(k)}")
        print(f"  {dif} diferencias")
    rotos = sh("find", ".", "-path", "./.git", "-prune", "-o", "-path", "./capas/0-kernel/pokes", "-prune", "-o",
               "-xtype", "l", "-print", check=False).stdout.split()
    rotos = [r for r in rotos if not r.startswith("./build/gates/bin/")]
    print(f"  symlinks rotos (fuera de .git y pokes): {len(rotos)}")
    for r in rotos[:30]:
        print("    " + r)
    resto = git("grep", "-nE", r"(\$R|\$\{R\}|toplevel\))/deploy/|deploy/turno/uke-turno", "--", "capas", "herramientas",
                *VIVOS_RAIZ, check=False).stdout.strip().splitlines()
    print(f"  rutas viejas que quedan en vivos: {len(resto)}")
    for r in resto[:30]:
        print("    " + r[:160])


# ----------------------------------------------------------------
print(f"== {PASO} en {REPO} ({'EN SERIO' if GO else 'ensayo'})")
if PASO == "linea-base":
    linea_base(os.path.join(AQUI, f"linea-base-{datetime.date.today():%Y%m%d}.txt"))
elif PASO == "esqueleto":
    esqueleto()
elif PASO in ("0", "1", "2", "3", "4", "5", "h"):
    mover_capa(PASO)
elif PASO == "relativas":
    relativas()
elif PASO == "licencias":
    licencias()
elif PASO == "rutas":
    rutas()
elif PASO == "final":
    final()
elif PASO == "verificar":
    verificar()
else:
    print(__doc__); sys.exit(64)
