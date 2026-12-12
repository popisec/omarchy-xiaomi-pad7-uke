#!/usr/bin/env python3
"""pulido-ajustes-notif (27-oct-2026, noche): Ajustes y notificaciones de serpbar mas fluidos al dedo.

Va DESPUES de serpbar-animaciones.py (paso 1z2 de adapt-serpbar.py) y se ancla en su resultado. Idempotente: cada bloque
lleva la marca MARK y si ya esta se salta; si un ancla no aparece, aborta (nunca despliega a medias).
Medido antes (wf-recorder 60 fps, docs/informes/apps-escritorio/PULIDO-AJUSTES-NOTIF-20261027.md):
  - Ajustes, cerrar: fundido de la guia (150 ms) + introBase InQuart (150 ms, ~70 ms sin cambio visible) + fundido de la
    ventana comun (140 ms) = 317 ms en dos tramos con un parón en medio.
Uso: serpbar-pulido-tactil.py [DIST]
"""
import os, sys

DIST = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.config/omarchy/plugins/usuario.serpbar/dist")
MARK = "uke-pulido-tactil"


def load(rel):
    p = os.path.join(DIST, rel)
    return p, open(p, encoding="utf-8").read()


def need(s, a, f):
    if s.count(a) != 1:
        sys.exit(f"{f}: ancla no unica o ausente (¿cambio serpbar?): {a[:60]!r}")


# 1) Ajustes (GuidePopup): una sola entrada (220 ms) y una sola salida (150 ms, todo a la vez y sin InQuart), con escala
#    desde la esquina del engranaje. La ventana comun de Main.qml sigue con su fundido; al cerrar ya llega invisible.
f = "quickshell/guide/GuidePopup.qml"
p, s = load(f)
if MARK in s:
    print(f"{f}: ya aplicado")
else:
    a0 = "    ParallelAnimation {\n        // uke-pulido-anim"
    b0 = "    Item {\n        anchors.fill: parent\n        opacity: introBase\n        scale: 0.95 + (0.05 * introBase)\n"
    need(s, a0, f); need(s, b0, f)
    a, b = s.index(a0), s.index(b0)
    old = s[a:b]
    cb = old[old.index("        ScriptAction {\n            script: {\n                if (root.exitCallback)"):]
    new = f"""    // {MARK}: entrada 220 ms en un solo gesto y salida 170 ms sin paron (antes 317 ms en dos tramos)
    ParallelAnimation {{
        id: startupSequence
        running: false
        NumberAnimation {{ target: root; property: "introBase"; from: 0.0; to: 1.0; duration: 220; easing.type: Easing.OutCubic }}
        NumberAnimation {{ target: root; property: "introSidebar"; from: 0.0; to: 1.0; duration: 200; easing.type: Easing.OutCubic }}
        SequentialAnimation {{
            PauseAnimation {{ duration: 20 }}
            NumberAnimation {{ target: root; property: "introTabs"; from: 0.0; to: 1.0; duration: 220; easing.type: Easing.Linear }}
        }}
        SequentialAnimation {{
            PauseAnimation {{ duration: 40 }}
            NumberAnimation {{ target: root; property: "introContent"; from: 0.0; to: 1.0; duration: 200; easing.type: Easing.OutCubic }}
        }}
    }}

    SequentialAnimation {{
        id: closeSequence
        ScriptAction {{
            script: {{
                root.closeSearch();
                if (root.chargingSoundHandle !== -1 && typeof Sounds !== "undefined") {{
                    Sounds.stopSfx(root.chargingSoundHandle);
                    root.chargingSoundHandle = -1;
                }}
            }}
        }}
        ParallelAnimation {{
            NumberAnimation {{ target: root; property: "introBase"; to: 0.0; duration: 170; easing.type: Easing.OutQuad }}
            NumberAnimation {{ target: root; property: "introContent"; to: 0.0; duration: 150; easing.type: Easing.OutQuad }}
            NumberAnimation {{ target: root; property: "introSidebar"; to: 0.0; duration: 150; easing.type: Easing.OutQuad }}
            NumberAnimation {{ target: root; property: "introTabs"; to: 0.0; duration: 120; easing.type: Easing.OutQuad }}
        }}
{cb}"""
    item = ("    Item {\n        anchors.fill: parent\n        opacity: introBase\n"
            f"        scale: 0.96 + (0.04 * introBase)  // {MARK}\n"
            "        transformOrigin: I18n.rtl ? Item.TopRight : Item.TopLeft\n")
    s = s[:a] + new + item + s[b + len(b0):]
    open(p, "w", encoding="utf-8").write(s)
    print(f"{f}: entrada y salida de Ajustes en un solo tramo")

# 2) Panel del sistema (bateria + notificaciones): entrada escalonada de 470 ms -> 300 ms (deslizamiento 280 ms y bloques
#    con 15 ms entre si en vez de 25); salida 260 -> 200 ms. Medido antes: 400 ms de movimiento al abrir, 283 al cerrar.
f = "quickshell/syspanel/SystemPanel.qml"
p, s = load(f)
if MARK in s:
    print(f"{f}: ya aplicado")
else:
    rep = [
        ('property: "introContent"; to: 1.0; duration: 320;', 'property: "introContent"; to: 1.0; duration: 280;'),
        ('property: "introTop"; from: 0; to: 1.0; duration: 320;', 'property: "introTop"; from: 0; to: 1.0; duration: 220;'),
        ('PauseAnimation { duration: 30 }\n            NumberAnimation { target: root; property: "introSliders"; from: 0; to: 1.0; duration: 320;',
         'PauseAnimation { duration: 15 }\n            NumberAnimation { target: root; property: "introSliders"; from: 0; to: 1.0; duration: 220;'),
        ('PauseAnimation { duration: 55 }\n            NumberAnimation { target: root; property: "introQuickActions"; from: 0; to: 1.0; duration: 320;',
         'PauseAnimation { duration: 30 }\n            NumberAnimation { target: root; property: "introQuickActions"; from: 0; to: 1.0; duration: 220;'),
        ('PauseAnimation { duration: 80 }\n            NumberAnimation { target: root; property: "introNotifs"; from: 0; to: 1.0; duration: 330;',
         'PauseAnimation { duration: 45 }\n            NumberAnimation { target: root; property: "introNotifs"; from: 0; to: 1.0; duration: 230;'),
        ('PauseAnimation { duration: 105 }\n            NumberAnimation { target: root; property: "introActions"; from: 0; to: 1.0; duration: 330;',
         'PauseAnimation { duration: 60 }\n            NumberAnimation { target: root; property: "introActions"; from: 0; to: 1.0; duration: 230;'),
        ('PauseAnimation { duration: 130 }\n            NumberAnimation { target: root; property: "introCore"; from: 0; to: 1.0; duration: 340;',
         'PauseAnimation { duration: 75 }\n            NumberAnimation { target: root; property: "introCore"; from: 0; to: 1.0; duration: 230;'),
        ('property: "introContent"; to: 0.0; duration: 260; easing.type: Easing.InCubic',
         'property: "introContent"; to: 0.0; duration: 200; easing.type: Easing.InCubic'),
    ]
    for a, b in rep:
        need(s, a, f)
        s = s.replace(a, b)
    for k in ("introTop", "introSliders", "introQuickActions", "introNotifs", "introActions", "introCore"):
        a = f'property: "{k}"; to: 0.0; duration: 220; easing.type: Easing.InCubic'
        need(s, a, f)
        s = s.replace(a, f'property: "{k}"; to: 0.0; duration: 160; easing.type: Easing.InCubic')
    a = "    ParallelAnimation {\n        id: startupSequence\n"
    need(s, a, f)
    s = s.replace(a, f"    // {MARK}: entrada 300 ms (antes 470) y salida 200 ms (antes 260)\n" + a)
    open(p, "w", encoding="utf-8").write(s)
    print(f"{f}: entrada y salida del panel acortadas")

# 3) Panel del monitor de sistema (quickactions/Floating.qml), orden del dueño 27-oct 23:00: fuera Dibujo y Ventiladores;
#    pestaña nueva «Escritorios» (qml/Escritorios.qml) con flechas para ir a otro escritorio y para llevar la app activa al de
#    al lado. Tocar el monitor de sistema de la barra abre esa pestaña; «Sistema» queda como segunda.
import shutil
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "Escritorios.qml")
dst = os.path.join(DIST, "quickshell/quickactions/actions/Escritorios.qml")
if not os.path.exists(dst) or open(dst, encoding="utf-8").read() != open(src, encoding="utf-8").read():
    shutil.copyfile(src, dst)
    print("quickactions/actions/Escritorios.qml: instalado")
else:
    print("quickactions/actions/Escritorios.qml: ya instalado")
f = "quickshell/quickactions/Floating.qml"
p, s = load(f)
if MARK in s:
    print(f"{f}: ya aplicado")
else:
    rep = [
        ('                "actions/DrawAction.qml",\n                "actions/SystemUsage.qml",\n                "actions/Fans.qml",\n',
         f'                "actions/Escritorios.qml",  // {MARK}: sin Dibujo ni Ventiladores (orden del dueño 27-oct)\n'
         '                "actions/SystemUsage.qml",\n'),
        ('                if (mod.indexOf("Draw") !== -1) {',
         '                if (mod.indexOf("Escritorios") !== -1) {\n'
         '                    return { name: "Escritorios", icon: "󰍹" };\n'
         '                } else if (mod.indexOf("Draw") !== -1) {'),
        ('                    if (floatingWidget.tabModules[i].indexOf("SystemUsage") !== -1) {',
         '                    if (floatingWidget.tabModules[i].indexOf("Escritorios") !== -1) {'),
        ('                let sysIndex = 1;', '                let sysIndex = 0;'),
    ]
    for a, b in rep:
        need(s, a, f)
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
    print(f"{f}: pestañas Escritorios, Sistema, Temporizador, Notas")

# 4) Notificaciones (tarjeta y popup, notifications/Notification.qml): descartar con un gesto rápido aunque sea corto. Antes
#    solo contaba la distancia (18 % del ancho); ahora tambien una velocidad > 0,6 px/ms hacia el mismo lado con >= 16 px.
f = "quickshell/notifications/Notification.qml"
p, s = load(f)
if MARK in s:
    print(f"{f}: ya aplicado")
else:
    rep = [
        ('        property bool draggingV: false\n',
         f'        property bool draggingV: false\n        property real flingV: 0  // {MARK}: px/ms en x, media movil\n'
         '        property real lastX: 0\n        property real lastT: 0\n'),
        ('            startRootX = pt.x;\n            startRootY = pt.y;\n',
         '            startRootX = pt.x;\n            startRootY = pt.y;\n            flingV = 0; lastX = pt.x; lastT = Date.now();\n'),
        ('            if (draggingH) {\n                typeRoot.dragX = dx;\n',
         '            let nowT = Date.now();\n'
         '            if (nowT > lastT) { flingV = 0.6 * ((pt.x - lastX) / (nowT - lastT)) + 0.4 * flingV; lastX = pt.x; lastT = nowT; }\n'
         '            if (draggingH) {\n                typeRoot.dragX = dx;\n'),
        ('                if (Math.abs(typeRoot.dragX) > threshold) {',
         '                let fling = Math.abs(flingV) > 0.6 && Math.abs(typeRoot.dragX) >= s(16) && (flingV > 0) === (typeRoot.dragX > 0)\n'
         '                            && Date.now() - lastT < 80;\n'
         '                if (Math.abs(typeRoot.dragX) > threshold || fling) {'),
    ]
    for a, b in rep:
        need(s, a, f)
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
    print(f"{f}: descartar con gesto rápido")
