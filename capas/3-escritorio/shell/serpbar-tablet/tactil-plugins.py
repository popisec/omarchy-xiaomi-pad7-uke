#!/usr/bin/python3 -I
"""tactil-plugins.py PLUGINS_DIR — ajustes tactiles minimos en plugins de terceros de la tablet uke (22-oct-2026).

Salen de la revision de los plugins (subagentes de solo lectura, 22:1x). Idempotente: cada cambio se salta si ya esta.
  - omaplug: interruptor y menu «⋮» de cada fila a 40 px (22 en el original) y sin enfocar el buscador al abrir
    (sacaba el teclado en pantalla y tapaba la lista).
  - uke.navidrome: «Sign out» cerraba la sesion (borra el token) con un toque: ahora pide un segundo toque en 3 s.
    Es el fork de la sesion resto-apps (deploy/resto-apps/uke.navidrome): conviene llevar el cambio a su repo.
  - radimsem.omafind: el overlay pedia el teclado en exclusiva (WlrKeyboardFocus.Exclusive): con eso Hyprland manda
    todos los toques a esa superficie y el teclado en pantalla no se podia usar. OnDemand, como hace KeyboardPanel.
Ojo: estos plugins son repos git; omaplug los vera como «modificados» al buscar actualizaciones."""
import os, sys

D = sys.argv[1]

def patch(rel, pairs):
    p = os.path.join(D, rel)
    if not os.path.isfile(p):
        print(f"{rel}: no esta, se salta"); return
    s = open(p, encoding="utf-8").read()
    pend = [(a, b) for a, b in pairs if b not in s]
    if not pend:
        print(f"{rel}: ya ajustado"); return
    for a, b in pend:
        if s.count(a) != 1:
            sys.exit(f"{rel}: ancla no encontrada ({s.count(a)}x): {a[:70]!r}")
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
    print(f"{rel}: ajustado")

patch("omaplug/panel/plugin/Actions.qml", [(
    "readonly property int trackHeight: Math.max(22, Math.round(Style.spacing.controlHeight * 0.55))",
    "readonly property int trackHeight: Math.max(40, Math.round(Style.spacing.controlHeight * 0.55))  // uke: 40 px para el dedo")])

patch("omaplug/Panel.qml", [(
    "      if (root.opened) root.primeFocus()",
    "      // uke: sin enfocar el buscador al abrir (en la tablet sacaba el teclado en pantalla)\n"
    "      // if (root.opened) root.primeFocus()")])

patch("radimsem.omafind/ui/Overlay.qml", [(
    "WlrLayershell.keyboardFocus: root.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None",
    "WlrLayershell.keyboardFocus: root.opened ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None  // uke: teclado en pantalla")])

# 27-oct: en la version actual de uke.navidrome «Sign out» ya no esta en Panel.qml sino en LibraryView.qml, con su propia
# confirmacion de dos toques (armed/signOutDisarm, deploy/resto-apps/uke.navidrome): el parche sobra y se salta.
_nd = os.path.join(D, "uke.navidrome/Panel.qml")
if os.path.isfile(_nd) and '"Sign out"' not in open(_nd, encoding="utf-8").read():
    print("uke.navidrome/Panel.qml: Sign out ya no esta aqui (confirmacion propia en LibraryView.qml), se salta")
else:
  patch("uke.navidrome/Panel.qml", [(
    """          PanelActionButton {
            iconText: String.fromCodePoint(0xF0343)
            tooltipText: "Sign out"
            foreground: root.foreground
            onClicked: root.nd.logout()
          }""",
    """          PanelActionButton {
            id: ukeSignOut
            // uke: segundo toque para cerrar sesion (el primero cambia el icono a «?» durante 3 s)
            property bool ukeArmed: false
            Timer { id: ukeSignOutDisarm; interval: 3000; onTriggered: ukeSignOut.ukeArmed = false }
            iconText: ukeArmed ? "?" : String.fromCodePoint(0xF0343)
            tooltipText: ukeArmed ? "Tap again to sign out" : "Sign out"
            foreground: root.foreground
            onClicked: {
              if (!ukeArmed) { ukeArmed = true; ukeSignOutDisarm.restart(); return }
              ukeArmed = false; ukeSignOutDisarm.stop()
              root.nd.logout()
            }
          }""")])
