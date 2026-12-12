#!/usr/bin/python3
"""parches.py — aplica los arreglos de la capa guía/acciones rápidas a los ficheros de la tablet.
Idempotente: si un parche ya está aplicado, no hace nada. Uso: parches.py <dir_quickshell>
"""
import sys, os, re

QS = sys.argv[1] if len(sys.argv) > 1 else "."

def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)

def parche(rel, fn):
    p = os.path.join(QS, rel)
    if not os.path.exists(p):
        print("FALTA", rel); return
    src = read(p)
    out = fn(src)
    if out == src:
        print("sin cambios", rel)
    else:
        write(p, out)
        print("PARCHADO", rel)

# ---------------------------------------------------------------- 1. AboutTab: versión real
def about(src):
    if "installedVersion" in src:
        return src
    marca = '''GuideTab {
    id: aboutTabRoot
'''
    añadido = '''GuideTab {
    id: aboutTabRoot

    // Versión REALMENTE instalada: se lee de dist/version.txt del plugin.
    // Updater.localVersion no sirve como fuente de verdad: el updater guarda en
    // ~/.local/state/omarchy/serpbar/version la última versión vista upstream, y
    // puede quedarse desfasada (pasó en la tablet: 2.2.12 frente a 2.2.13+bc63054).
    property string installedVersion: ""
    readonly property string shownVersion: installedVersion !== "" ? installedVersion
        : (Updater.localVersion !== "..." ? Updater.localVersion : "2.0.0")

    FileView {
        path: (typeof Caching !== "undefined" && Caching.serpantinumDir ? Caching.serpantinumDir : "") + "/version.txt"
        onLoaded: {
            let v = String(text() || "").trim();
            if (v !== "") aboutTabRoot.installedVersion = v;
        }
    }
'''
    src = src.replace(marca, añadido, 1)
    viejo = '''version: (Updater.localVersion !== "..." ? Updater.localVersion : (rootObj.dotsVersion !== "Loading..." && rootObj.dotsVersion !== I18n.t("guide.about.loading") ? rootObj.dotsVersion : "2.0.0")),'''
    if viejo in src:
        src = src.replace(viejo, '''version: aboutTabRoot.shownVersion,''', 1)
    return src

# ---------------------------------------------------------------- 2. GeneralTab: textos sin traducir
def general(src):
    src = src.replace('buttonText: "Copy settings"',
                      'buttonText: I18n.t("guide.general.copysettings.button")', 1)
    return src

for rel, fn in [("guide/AboutTab.qml", about),
                ("guide/general/GeneralTab.qml", general)]:
    parche(rel, fn)
