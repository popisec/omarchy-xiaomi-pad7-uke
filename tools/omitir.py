#!/usr/bin/env python3
"""omitir.py — quita de la copia publica lo que es vida privada del dueno, no del port.

POR QUE. La bitacora y los informes mezclan el trabajo de la tablet con cosas del dueno (sus cuentas,
como guarda credenciales, sus estudios, servicios de terceros). redact.py tapa DATOS sueltos (IPs,
nombres); esto quita TEMAS enteros. Los patrones viven FUERA del repo (publicarlos diria de que trata
lo omitido), en un TSV con una regla por linea:

    seccion <TAB> regex-de-fichero <TAB> regex-del-titulo <TAB> etiqueta
        en los .md que casan, la seccion cuyo titulo (##..####) casa se sustituye por una linea
        «Entrada omitida en la copia publica (<etiqueta>)» hasta el siguiente titulo de nivel igual o mayor.
    linea   <TAB> regex-de-fichero <TAB> regex-de-la-linea <TAB> etiqueta
        las lineas que casan se borran.
    parrafo <TAB> regex-de-fichero <TAB> regex-de-su-primera-linea <TAB> etiqueta
        el parrafo (hasta la siguiente linea en blanco) se sustituye por la linea de omision.
    fichero <TAB> regex-de-ruta    <TAB> -                 <TAB> etiqueta
        el fichero se borra del arbol.

USO:  python3 tools/omitir.py --raiz DIR [--reglas FICHERO] [--dry-run]
Es idempotente: una segunda pasada no cambia nada.
"""
import argparse
import os
import re
import sys

DEF = os.path.expanduser("~/.config/omarchy-uke/omitir-privado.tsv")
TITULO = re.compile(r"^(#{2,4})\s+(.*)$")


def leer_reglas(ruta):
    reglas = []
    for n, l in enumerate(open(ruta, encoding="utf-8"), 1):
        l = l.rstrip("\n")
        if not l.strip() or l.startswith("#"):
            continue
        partes = l.split("\t")
        if len(partes) != 4:
            sys.exit(f"{ruta}:{n}: hacen falta 4 campos separados por tabulador")
        tipo, rf, rx, et = partes
        if tipo not in ("seccion", "linea", "fichero", "parrafo"):
            sys.exit(f"{ruta}:{n}: tipo desconocido {tipo!r}")
        reglas.append((tipo, re.compile(rf), None if rx == "-" else re.compile(rx), et))
    return reglas


def omitir_texto(texto, secciones, lineas, parrafos=()):
    out, saltar, n, en_parrafo, previa_blanca = [], None, 0, False, True
    for l in texto.splitlines(keepends=True):
        if en_parrafo:
            if l.strip():
                continue
            en_parrafo = False
        if previa_blanca and saltar is None and l.strip():
            hit = next((et for rx, et in parrafos if rx.search(l)), None)
            if hit:
                out.append(f"*Párrafo omitido en la copia pública ({hit}).*\n")
                en_parrafo, n = True, n + 1
                previa_blanca = False
                continue
        previa_blanca = not l.strip()
        m = TITULO.match(l)
        if saltar is not None:
            if m and len(m.group(1)) <= saltar:
                saltar = None
            else:
                continue
        if m:
            for rx, et in secciones:
                if rx.search(m.group(2)):
                    # el titulo tambien se tapa: a menudo ya dice de que va lo omitido
                    out.append(f"{m.group(1)} Entrada omitida en la copia pública ({et})\n\n")
                    saltar, n = len(m.group(1)), n + 1
                    break
            if saltar is not None:
                continue
        if any(rx.search(l) for rx, _ in lineas):
            n += 1
            continue
        out.append(l)
    return "".join(out), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", required=True)
    ap.add_argument("--reglas", default=DEF)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.reglas):
        print(f"ERROR: faltan las reglas privadas {a.reglas}", file=sys.stderr)
        return 2
    reglas = leer_reglas(a.reglas)
    raiz = os.path.abspath(a.raiz)
    tocados = {}
    for dp, dn, fn in os.walk(raiz):
        dn[:] = [d for d in dn if d not in (".git", "tools")]
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, raiz)
            if os.path.islink(p):
                continue
            borrar = [et for t, rf, _, et in reglas if t == "fichero" and rf.search(rel)]
            if borrar:
                tocados[rel] = "fichero fuera (" + borrar[0] + ")"
                if not a.dry_run:
                    os.remove(p)
                continue
            if not rel.endswith((".md", ".txt")):
                continue
            sec = [(rx, et) for t, rf, rx, et in reglas if t == "seccion" and rf.search(rel)]
            lin = [(rx, et) for t, rf, rx, et in reglas if t == "linea" and rf.search(rel)]
            par = [(rx, et) for t, rf, rx, et in reglas if t == "parrafo" and rf.search(rel)]
            if not sec and not lin and not par:
                continue
            t = open(p, encoding="utf-8").read()
            nuevo, n = omitir_texto(t, sec, lin, par)
            if nuevo != t:
                tocados[rel] = n
                if not a.dry_run:
                    open(p, "w", encoding="utf-8").write(nuevo)
    print(f"ficheros tocados: {len(tocados)}")
    for rel, n in sorted(tocados.items()):
        print(f"  {n}  {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
