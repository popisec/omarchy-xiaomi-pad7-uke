#!/usr/bin/env python3
"""Parche táctil de Folio (uke, 10-dic-2026): el menú contextual solo con clic derecho de ratón o pulsación larga del dedo.

Folio pone el menú en `TapHandler { acceptedButtons: Qt.RightButton; onTapped: ... }`. En Qt `acceptedButtons` no filtra los
toques de pantalla (un QTouchEvent no lleva botones), así que un toque corto con el dedo abre el menú. Para cada uno de esos
TapHandler: 1) se le limita a ratón/touchpad/lápiz (`acceptedDevices`), 2) se añade al lado un TapHandler solo táctil que hace lo
mismo en `onLongPressed`. Uso: tactil-menu.py <árbol de folio> (reescribe src/*.qml en sitio; idempotente)."""
import pathlib, re, sys

MARK = "// uke-tactil"
DEV = "acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad | PointerDevice.Stylus"


def patch(text, stem):
    lines, out, i, n = text.split("\n"), [], 0, 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip() == "TapHandler {" and i + 2 < len(lines) and lines[i + 1].strip() == "acceptedButtons: Qt.RightButton" \
                and lines[i + 2].strip().startswith("onTapped: (point) =>") and MARK not in lines[i + 1]:
            ind = ln[: len(ln) - len(ln.lstrip())]
            j = i                                        # fin del bloque: la llave que cierra a la misma sangria
            while not (lines[j].startswith(ind + "}") and len(lines[j].strip()) == 1):
                j += 1
            block = lines[i:j + 1]
            inner = ind + "    "
            out += [block[0], block[1] + "  " + MARK, inner + DEV] + block[2:]
            n += 1
            first = block[2].split("onTapped: (point) =>", 1)[1].strip()
            if first == "{":                              # cuerpo de bloque: (point) => { ... }
                act = [inner + "function ukeAccion(point) {"] + block[3:-1]
            else:                                         # expresion de una linea
                act = [inner + "function ukeAccion(point) { " + first + " }"]
            out += [ind + "TapHandler {  " + MARK + ": pulsación larga del dedo = clic derecho",
                    inner + "acceptedDevices: PointerDevice.TouchScreen"] + act + [inner + "onLongPressed: ukeAccion(point)", ind + "}"]
            i = j + 1
            continue
        out.append(ln)
        i += 1
    return "\n".join(out), n


def main(root):
    total = 0
    for f in sorted(pathlib.Path(root, "src").glob("*.qml")):
        t = f.read_text()
        nt, n = patch(t, f.stem)
        if n:
            f.write_text(nt)
            print(f"{f.name}: {n}")
            total += n
    print(f"total {total}")
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
