#!/usr/bin/python3 -I
"""ext-kbd.py — ¿hay un teclado fisico externo (Bluetooth/USB)? Imprime una linea:  "1 nombre1|nombre2"  o  "0".

Fuente: /proc/bus/input/devices (lo que ve el kernel; los teclados virtuales de Wayland —wtype, input-method, osk-daemon— no
salen aqui). Es teclado si declara EV_KEY con Q, A, Z, Enter y Espacio (los botones de encendido/volumen, la tapa, la
funda, el jack y el boton del lapiz no los tienen). Se descartan ademas por nombre los dispositivos virtuales de la tablet
que si tienen letras (uinput de uke-gestures, uke-touchd, dictado, ydotool, dotool, wtype...) y lo que haya en
~/.local/state/uke-touch-mode/kbd-ignore (un trozo de nombre por linea, sin distinguir mayusculas). Lo llama Service.qml
(omarkyy.tablet) al arrancar y en cada evento udev de 'input' (sin sondeo). UKE 26-oct-2026.
"""
import os, re, sys

KEYS = {"Q": 16, "A": 30, "Z": 44, "ENTER": 28, "SPACE": 57}
EXCLUDE = re.compile(r"virtual|wtype|ydotool|dotool|uinput|^uke|\bosk|dicta|^hl-|^pmic|^gpio", re.I)

def key_bits(line):
    bits = set()
    words = line.split()
    for i, w in enumerate(reversed(words)):      # la ultima palabra son los codigos 0..63
        v = int(w, 16)
        for b in range(64):
            if v >> b & 1:
                bits.add(i * 64 + b)
    return bits

def extra_ignore():
    try:
        p = os.path.expanduser("~/.local/state/uke-touch-mode/kbd-ignore")
        return [l.strip().lower() for l in open(p) if l.strip() and not l.startswith("#")]
    except OSError:
        return []

def main():
    try:
        text = open("/proc/bus/input/devices").read()
    except OSError:
        print("0"); return
    ign = extra_ignore()
    found = []
    for block in text.split("\n\n"):
        name, key = None, None
        for l in block.splitlines():
            if l.startswith("N: Name="):
                name = l.split("=", 1)[1].strip().strip('"')
            elif l.startswith("B: KEY="):
                key = key_bits(l[len("B: KEY="):])
        if not name or not key or not all(c in key for c in KEYS.values()):
            continue
        if EXCLUDE.search(name) or any(i in name.lower() for i in ign):
            continue
        found.append(name)
    print("1 " + "|".join(found) if found else "0")

main()
