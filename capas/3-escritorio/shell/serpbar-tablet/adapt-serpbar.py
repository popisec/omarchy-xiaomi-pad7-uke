#!/usr/bin/python3 -I
"""adapt-serpbar.py BUNDLE — adapta a la tablet uke una copia de la barra del portatil (usuario.serpbar + sus ajustes).

BUNDLE es un HOME en miniatura con .config/omarchy/plugins/usuario.serpbar y .config/omarchy/serpbar/settings.json
(lo prepara deploy.sh desde el portatil). Cambios minimos, sin tocar el aspecto:
  1. Registra como modulos de serpbar los widgets propios de la tablet (no existen en el portatil):
     uke.launcher (lanzador tactil), omarkyy.tablet (teclado en pantalla), usuario.bitwarden, uke.network (Wi-Fi con QR)
     y uke.bateria (% exacto, W y perfil). Cada uno con su icono y la misma accion que su widget de Omarchy.
  2. Los pone en un grupo nuevo a la derecha, antes de wifi/bt/vol/bat, con la misma pildora que los demas.
  3. Altura de la barra en la pantalla de la tablet (bar.monitors.DSI-1) para que las pildoras se toquen con el dedo,
     y 5 escritorios en vez de 8 para que todo quepa en 1600 px logicos (el portatil tiene 1920).
  Despues, 1y (parches/*.patch de la auditoria), 1z (serpbar-animaciones.py) y los ajustes de ajustes-tablet.json.
Idempotente (marca «uke-tablet»). Aborta si algun anclaje no aparece (p. ej. tras actualizar serpbar).
Es parte de la unica fuente de verdad de la barra de la tablet: ver README.md."""
import json, os, sys

B = sys.argv[1]
P = os.path.join(B, ".config/omarchy/plugins/usuario.serpbar")
SETTINGS = os.path.join(B, ".config/omarchy/serpbar/settings.json")
TOUCH_BAR_HEIGHT = 48          # px logicos (escala 2; el portatil usa 40)
# Recortes para caber en 1600 px logicos. Con el grupo de la tablet de 5 pildoras hacian falta (altura 42, 5 escritorios,
# musica 80, nombres a 96); con el grupo reducido (22-oct 22:2x) se prueban sin ellos. None = como en el portatil.
WORKSPACES = None
MEDIA_WIDTH = None
NAME_MAX = None                # p. ej. 96: corta el SSID/nombre BT de las pildoras Wi-Fi y BT
# Orden del duenio (22-oct ~22:00): sin pildoras de teclado, Wi-Fi QR ni bateria exacta; el QR va al Wi-Fi de serpbar y la
# bateria exacta y los modos al panel de bateria de serpbar (1f y 1g).
# 22-oct ~22:40: el duenio quita tambien las pildoras del lanzador (la lupa y el gesto ya lo abren) y del reloj mundial.
# 27-oct (pulido-sistema, paso 7, decision del duenio): Bitwarden tambien fuera de la barra. El plugin sigue instalado y
# registrado en Bar.qml (1a/1b), asi que se puede volver a poner desde la guia.
TABLET_IDS = []

def patch(rel, pairs):
    p = os.path.join(P, rel)
    s = open(p, encoding="utf-8").read()
    pairs = [(a, b) for a, b in pairs if b not in s]      # idempotente por cambio
    if not pairs:
        print(f"{rel}: ya adaptado"); return
    for a, b in pairs:
        if s.count(a) != 1:
            sys.exit(f"{rel}: ancla no encontrada ({s.count(a)}x): {a[:70]!r}")
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
    print(f"{rel}: adaptado")

# 1a. Bar.qml del adaptador: registrar los modulos de la tablet.
# AUDITORIA 26-oct (sesion auditoria-serpbar): fuera del gestor de apps estaban cuatro modulos
# CUYA FUNCION NO EXISTE en el gestor de plugins (los plugins instalados son exactamente los 9
# directorios de ~/.config/omarchy/plugins/):
#   backmeupplz.navidrome -> ademas duplicaba el nuestro (uke.navidrome)
#   crmne.hyprmoncfg      -> plugin no instalado
#   radimsem.omafind     -> plugin no instalado (era el boton lupa que no hacia nada)
#   uke.network           -> plugin no instalado (y tapaba el omarchy.network nativo)
# Por eso el ancla es ahora el bloque de los tres ultimos y se sustituye por los modulos
# propios de la tablet. Se elimina tambien la variable 'launcher', que solo usaba radimsem.omafind.
patch("Bar.qml", [(
    """            { id: "backmeupplz.navidrome", name: "Navidrome", icon: String.fromCodePoint(0xF075A), face: face },
            { id: "crmne.hyprmoncfg", name: "Monitores", icon: String.fromCodePoint(0xF0379), face: face },
            { id: "radimsem.omafind", name: "Buscar archivos (omafind)", icon: String.fromCodePoint(0xF0C7C), face: launcher }
        ]""",
    """            // uke-tablet: widgets propios de la tablet (no estan en el portatil)
            { id: "uke.launcher", name: "Lanzador", icon: String.fromCodePoint(0xF003B), face: face },
            { id: "omarkyy.tablet", name: "Teclado en pantalla", icon: String.fromCodePoint(0xF030C), face: face },
            { id: "usuario.bitwarden", name: "Bitwarden", icon: String.fromCodePoint(0xF033E), face: face },
            { id: "uke.bateria", name: "Bateria exacta", icon: String.fromCodePoint(0xF0079), face: face },
            { id: "uke.navidrome", name: "Navidrome", icon: String.fromCodePoint(0xF075A), face: face },
            { id: "uke.elsewhen", name: "Reloj mundial", icon: String.fromCodePoint(0xF01E7), face: face }
        ]""")])

# 1a-bis. La variable 'launcher' (LauncherFace.qml) solo la usaba radimsem.omafind: se va con el.
# No se puede usar patch() porque su filtro de idempotencia descarta un par con destino vacio.
def drop_fragment(rel, fragment):
    p = os.path.join(P, rel)
    s = open(p, encoding="utf-8").read()
    if fragment not in s:
        print(f"{rel}: fragmento a quitar ya no esta")
        return
    open(p, "w", encoding="utf-8").write(s.replace(fragment, "", 1))
    print(f"{rel}: fragmento quitado")

drop_fragment("Bar.qml",
              '        var launcher = Qt.resolvedUrl("dist/quickshell/bar/faces/plugin/LauncherFace.qml").toString()\n')

# 1r. Sin precarga de la guia y del selector de fondos (orden del duenio 25-oct, via ram-optim; RAM-OPTIM §18):
# -140 MB de PSS en quickshell (A/B 5+5); la 1.a apertura tras arrancar la shell tarda ~2,6 s en vez de ~1,3 s.
# executeSwitch() ya los crea al abrirlos (ensureWidgetItem), asi que solo se quita el bloque de Component.onCompleted.
patch("dist/quickshell/Main.qml", [(
    """        Qt.callLater(function() {
            if (masterWindow.currentActive === "hidden") {
                let t = masterWindow.getLayout("guide");
                if (t) masterWindow.ensureWidgetItem("guide", t);
                let w = masterWindow.getLayout("wallpaper");
                if (w) masterWindow.ensureWidgetItem("wallpaper", w);
            }
        });
""",
    """        // uke-tablet: sin precarga de guia/selector (-140 MB); executeSwitch los crea al abrirlos
""")])

# 1s. Acciones rapidas flotantes bajo demanda (orden del duenio 25-oct, via ram-optim; RAM-OPTIM §18): cada modulo se carga al
# abrirlo por primera vez y se queda cargado; Timer siempre (restaura su estado al arrancar y lo publica en la barra).
# A/B 5+5: 348 -> 289 MB de PSS en quickshell (-60 MB).
patch("dist/quickshell/quickactions/Floating.qml", [(
    """                                source: modelData
                                asynchronous: false
""",
    """                                source: modelData
                                asynchronous: false
                                // uke-tablet (ram-optim): bajo demanda; Timer siempre (restaura su estado al arrancar y lo publica en la barra)
                                property bool everActive: false
                                active: everActive || String(modelData).indexOf("Timer") >= 0 || (index === floatingWidget.activeIndex && floatingWidget.expandProgress > 0.01)
                                onActiveChanged: if (active) everActive = true
""")])

# 1t. NAVIDROME 0.3 (25-oct, el duenio: «icono + play/pausa» en la barra; sesion navidrome-plugin, OK de plugins-tablet):
# la pildora de uke.navidrome muestra la nota (abre el panel) y, si hay cancion, el glifo de play/pausa como texto, sin
# titulo (el caso del glifo esta en 1b). Aqui: zona de toque transparente sobre la mitad derecha (alto >= 48 px logicos)
# que hace play/pausa. Sin Behavior ni animacion propia: solo cambia el glifo cuando cambia paused/song.
def patch_1t():
    patch("dist/quickshell/bar/faces/plugin/PluginFace.qml", [
        ("""    onClicked: togglePanel()
""",
         """    onClicked: togglePanel()
    // uke-tablet 1t: play/pausa de Navidrome en la mitad derecha de su pildora (la nota sigue abriendo el panel).
    MouseArea {
        z: 2
        visible: root.widgetId === "uke.navidrome" && !!root.w && !!root.w.song && !root.isVertical
        x: root.width / 2
        width: root.width / 2
        height: Math.max(root.height, root.s(48))
        anchors.verticalCenter: parent.verticalCenter
        onClicked: root.w.nd.togglePause()
    }
"""),
    ])

# 1b. PluginFace.qml: icono/estado/accion de cada uno (el widget de Omarchy sigue cargado e invisible debajo).
patch("dist/quickshell/bar/faces/plugin/PluginFace.qml", [
    ("""        case "backmeupplz.navidrome":""",
     # 1t: nota (abre el panel) + play/pausa, sin titulo (antes compartia el caso de backmeupplz, con el titulo)
     """        case "uke.navidrome":   // uke-tablet 1t: nota (abre el panel) + play/pausa; sin titulo
            return { icon: glyphMusic, active: !!x && x.playing === true,
                     label: (x && x.song) ? String.fromCodePoint(x.playing ? 0xF03E4 : 0xF040A) + "\\u2003" : "", max: 0 }
        case "backmeupplz.navidrome":"""),
    ("""        if (widgetId === "backmeupplz.navidrome" && w && w.nd) w.nd.togglePause()""",
     """        if ((widgetId === "backmeupplz.navidrome" || widgetId === "uke.navidrome") && w && w.nd) w.nd.togglePause()
        else if (widgetId === "usuario.bitwarden") Quickshell.execDetached(["omarchy-bitwarden", "lock"])  // uke-tablet: como su boton"""),
    ("""        case "crmne.hyprmoncfg": {""",
     """        // uke-tablet: widgets propios de la tablet
        case "uke.elsewhen":
            return { icon: String.fromCodePoint(0xF01E7), active: !!x && x.opened === true, label: "", max: 0 }
        case "uke.launcher":
            return { icon: String.fromCodePoint(0xF003B), active: false, label: "", max: 0 }
        case "omarkyy.tablet":
            return { icon: String.fromCodePoint(0xF030C), active: false, label: "", max: 0 }
        case "usuario.bitwarden":
            return { icon: String.fromCodePoint(x && x.unlocked ? 0xF0FC6 : 0xF033E), active: !!x && x.unlocked === true, label: "", max: 0 }
        case "uke.network":
            return { icon: String.fromCodePoint(0xF0433), active: false, label: "", max: 0 }
        case "uke.bateria": {
            var pf = x ? String(x.perfil || "balanced") : "balanced"
            var ic = { "power-saver": 0xF032A, "balanced": 0xF029A, "performance": 0xF04C5 }[pf] || 0xF029A
            // Solo los vatios: el % ya lo da la pildora «bat» de serpbar y la barra no cabe en 1600 px logicos
            var lb = x && x.pct !== "" ? Math.abs(x.wAvg || 0).toFixed(1) + "W" : ""
            return { icon: String.fromCodePoint(ic), active: !!x && x.estado === "Charging", label: lb, max: 60 }
        }
        case "crmne.hyprmoncfg": {"""),
    # Los ajustes del widget (p. ej. las ciudades de Elsewhen) estan en su entrada de shell.json; serpbar le pasaba {}.
    ("""            if ("settings" in item) item.settings = ({})""",
     """            if ("settings" in item) item.settings = root.ukeSettingsFor(root.widgetId)   // uke-tablet"""),
    ("""    function togglePanel() {
        if (w) {""",
     """    // uke-tablet: los widgets de la tablet que no son paneles hacen lo mismo que su boton de Omarchy.
    function ukeSettingsFor(id) {
        var sh = PluginHost.host ? PluginHost.host.shell : null
        var lay = sh && sh.shellConfig && sh.shellConfig.bar ? sh.shellConfig.bar.layout : null
        if (!lay) return ({})
        for (var k in lay) {
            var arr = lay[k]
            if (!Array.isArray(arr)) continue
            for (var i = 0; i < arr.length; i++) if (arr[i] && arr[i].id === id) return arr[i]
        }
        return ({})
    }
    readonly property var tabletActions: ({
        "uke.launcher": ["omarchy-shell", "-q", "uke.launcher", "toggle"],
        "omarkyy.tablet": ["omarchy-shell", "omarkyy.tablet", "keyboard"],
        "usuario.bitwarden": ["omarchy-shell", "shell", "summon", "usuario.bitwarden", "{}"],
        "uke.bateria": ["/usr/local/bin/uke-perfil", "cycle"]
    })
    function togglePanel() {
        if (tabletActions[widgetId]) {
            Quickshell.execDetached(tabletActions[widgetId])
            if (w && typeof w.refresh === "function") w.refresh()
            return
        }
        if (w) {"""),
])

patch_1t()   # 1t va tras 1b: ancla sobre el texto que deja 1b

# 1c. WifiFace: en la tablet el Wi-Fi muestra el SSID (el portatil va por cable y pone «Connected»). Se corta antes
# (96 en vez de 160) para que la barra quepa en 1600 px logicos sin tapar los indicadores del centro.
if NAME_MAX:
    patch("dist/quickshell/bar/faces/wifi/WifiFace.qml", [(
        "            maxWidth: s(root.isCompact ? 156 : 160)\n",
        "            maxWidth: s(root.isCompact ? " + str(NAME_MAX - 4) + " : " + str(NAME_MAX) + ")  // uke-tablet: SSID mas corto para caber en 1600 px\n")])

# 1c-bis. Lo mismo para el Bluetooth: en la tablet el lapiz esta siempre conectado y la pildora muestra su nombre.
if NAME_MAX:
    patch("dist/quickshell/bar/faces/bt/BtFace.qml", [(
        "            maxWidth: s(root.isCompact ? 156 : 160)\n",
        "            maxWidth: s(root.isCompact ? " + str(NAME_MAX - 4) + " : " + str(NAME_MAX) + ")  // uke-tablet: nombre del dispositivo mas corto\n")])

# 1c-ter. El lapiz (Xiaomi Focus Pen) esta siempre conectado por BT: el duenio no quiere verlo en la pildora. Se ignora
# cualquier dispositivo cuyo nombre contenga «Pen» al elegir el conectado; con solo el lapiz la pildora pone «On».
patch("dist/quickshell/bar/faces/bt/BtFace.qml", [(
    """            if (d && d.connected) {
                connectedDev = d;""",
    """            if (d && d.connected && !/\\bpen\\b/i.test(String(d.name || d.deviceName || ""))) {   // uke-tablet: sin el lapiz
                connectedDev = d;""")])

# 1d. BtFace/WifiFace deciden «portatil o sobremesa» con /sys/class/power_supply/BAT*; la bateria de la tablet se llama
# «battery», asi que se tomaba por sobremesa y se escondia la pildora del Bluetooth. Se busca cualquier type=Battery.
for rel in ("dist/quickshell/bar/faces/bt/BtFace.qml", "dist/quickshell/bar/faces/wifi/WifiFace.qml"):
    patch(rel, [("if ls /sys/class/power_supply/BAT* 1> /dev/null 2>&1; then",
                 "if grep -qsx Battery /sys/class/power_supply/*/type; then  # uke-tablet: bateria sin nombre BAT*")])

# 1e. Logout del panel de bateria (SystemPanel): con un toque cerraba la sesion, y el boton cae justo bajo la pildora de
# bateria (22-oct 21:44 lo pulso el toque de cierre de una prueba). Ahora el primer toque lo arma (texto «Confirm» en rojo
# durante 4 s) y solo un segundo toque, al menos 0,4 s despues, cierra la sesion. Reboot/Poweroff ya piden mantener pulsado.
patch("dist/quickshell/syspanel/SystemPanel.qml", [
    ("""                            buttonText: I18n.t("syspanel.user.logout")""",
     """                            // uke-tablet: confirmacion con un segundo toque
                            property bool ukeArmed: false
                            property real ukeArmedAt: 0
                            buttonText: ukeArmed ? "Confirm" : I18n.t("syspanel.user.logout")"""),
    ("""                            accentColor: ThemeBackend.surface2
                            textColor: ThemeBackend.text

                            Timer {
                                id: logoutOpenTimer""",
     """                            accentColor: ukeArmed ? ThemeBackend.red : ThemeBackend.surface2
                            textColor: ukeArmed ? ThemeBackend.base : ThemeBackend.text

                            Timer { id: ukeDisarm; interval: 4000; onTriggered: logoutBtn.ukeArmed = false }

                            Timer {
                                id: logoutOpenTimer"""),
    ("""                            onTriggered: {
                                logoutOpenTimer.start();
                            }""",
     """                            onTriggered: {
                                if (!ukeArmed) { ukeArmed = true; ukeArmedAt = Date.now(); ukeDisarm.restart(); return; }
                                if (Date.now() - ukeArmedAt < 400) return;
                                ukeArmed = false; ukeDisarm.stop();
                                logoutOpenTimer.start();
                            }"""),
])

# 1f. Wi-Fi de serpbar: nodo «Add by QR» (lo que hacia uke.network): cierra el panel y lanza uke-wifi-qr
# (region de pantalla / imagen / camara -> perfil de NetworkManager). Siempre visible en modo Wi-Fi.
patch("dist/quickshell/network/NetworkPopup.qml", [(
    """        newNetworks.sort((a, b) => (a && b && a.id && b.id) ? a.id.localeCompare(b.id) : 0);
""",
    """        newNetworks.sort((a, b) => (a && b && a.id && b.id) ? a.id.localeCompare(b.id) : 0);
        // uke-tablet: anadir una red leyendo su QR (uke-wifi-qr)
        if (popupWindowRoot.activeMode === "wifi") {
            newNetworks.push({ id: "action_qr", ssid: "", mac: "", name: "Add by QR", icon: String.fromCodePoint(0xF0433), action: "", isInfoNode: true, isActionable: true,
                cmdStr: "bash " + Caching.serpantinumDir + "/scripts/qs_manager.sh close; sleep 0.4; /usr/local/bin/uke-wifi-qr", parentIndex: -1 });
        }
""")])

# 1f-bis. Conectado, el panel abre en la vista de informacion: el nodo QR tambien ahi, junto a «Scan».
patch("dist/quickshell/network/NetworkPopup.qml", [(
    """                nodes.push({ id: "action_scan", name: I18n.t("network.actions.scan") || "Scan", icon: "󰍉", action: "", isInfoNode: true, isActionable: true, cmdStr: "TOGGLE_VIEW", parentIndex: -1 });
""",
    """                nodes.push({ id: "action_scan", name: I18n.t("network.actions.scan") || "Scan", icon: "󰍉", action: "", isInfoNode: true, isActionable: true, cmdStr: "TOGGLE_VIEW", parentIndex: -1 });
                if (popupWindowRoot.activeMode === "wifi")   // uke-tablet: anadir red por QR tambien en la vista de informacion
                    nodes.push({ id: "action_qr_info", name: "Add by QR", icon: String.fromCodePoint(0xF0433), action: "", isInfoNode: true, isActionable: true,
                        cmdStr: "bash " + Caching.serpantinumDir + "/scripts/qs_manager.sh close; sleep 0.4; /usr/local/bin/uke-wifi-qr", parentIndex: -1 });
""")])

# 1f-ter. «Unpair» de Bluetooth desemparejaba con un toque (el lapiz incluido): segundo toque en 3 s.
patch("dist/quickshell/network/NetworkCardLayer.qml", [
    ("""            function handleTrigger() {
                let currentCmd""",
     """            property real ukeArmedAt: 0   // uke-tablet: confirmacion de Unpair
            function handleTrigger() {
                let currentCmd"""),
    ("""                    if (currentCmd.indexOf("BT_FORGET_") === 0) {
""",
     """                    if (currentCmd.indexOf("BT_FORGET_") === 0) {
                        if (Date.now() - ukeArmedAt > 3000 || Date.now() - ukeArmedAt < 350) {   // uke-tablet: segundo toque
                            ukeArmedAt = Date.now();
                            Quickshell.execDetached(["notify-send", "-t", "2500", "Bluetooth", "Toca otra vez para desemparejar"]);
                            return;
                        }
                        ukeArmedAt = 0;
"""),
])

# 1g. Panel de bateria de serpbar: % exacto y vatios (lo que hacia uke.bateria) leidos de uke-bateria-lectura, y el selector
# de modos sobre uke-perfil (Ahorro/Equilibrado/Rendimiento). Antes usaba PowerProfilesDaemon, que la tablet no tiene:
# el selector no hacia nada y mostraba solo 2 modos.
SP_PATH = "dist/quickshell/syspanel/SystemPanel.qml"
patch(SP_PATH, [
    ("""    readonly property string powerProfile: {
        switch (PowerProfiles.profile) {""",
     """    // uke-tablet: datos exactos de la bateria y perfil de uke-perfil (pct|W|seg|estado|perfil|ok)
    property string ukePct: ""
    property real ukeW: 0
    property string ukePerfil: ""
    readonly property bool ukeProfiles: ukePerfil !== ""
    function ukeSetProfile(idx) {
        var n = ["ahorro", "equilibrado", "rendimiento"][idx] || "equilibrado";
        Quickshell.execDetached(["/usr/local/bin/uke-perfil", "set", n]);
        ukeRefresh.restart();
    }
    Process {
        id: ukeLectura
        command: ["/usr/local/bin/uke-bateria-lectura", "--short"]
        stdout: SplitParser {
            onRead: function(line) {
                var f = line.split("|");
                if (f.length < 6) return;
                var pct = parseFloat(f[0]);
                if (!isNaN(pct)) root.ukePct = pct.toFixed(1);
                root.ukeW = f[1] === "" ? 0 : parseFloat(f[1]);
                root.ukePerfil = f[4] || "balanced";
            }
        }
    }
    Timer { id: ukeRefresh; interval: 900; onTriggered: ukeLectura.running = true }
    Timer { interval: 100; running: true; onTriggered: ukeLectura.running = true }   // primera lectura al crearse
    Timer { interval: 5000; running: root.visible; repeat: true; triggeredOnStart: true; onTriggered: ukeLectura.running = true }

    readonly property string powerProfile: {
        if (root.ukeProfiles) return root.ukePerfil;
        switch (PowerProfiles.profile) {"""),
    ("""                    text: Math.round(root.animCapacity) + "%\"""",
     """                    text: root.ukePct !== "" ? root.ukePct + "%" : Math.round(root.animCapacity) + "%\""""),
    ("""                    text: timeString
""",
     """                    text: timeString + (root.ukePct !== "" ? "  ·  " + Math.abs(root.ukeW).toFixed(1) + " W" : "")
"""),
    ("""                            onValueChanged: (idx, val) => {
                                if (PowerProfiles.hasPerformanceProfile) {""",
     """                            onValueChanged: (idx, val) => {
                                if (root.ukeProfiles) { root.ukeSetProfile(idx); return; }
                                if (PowerProfiles.hasPerformanceProfile) {"""),
])
# Con uke-perfil siempre hay 3 modos (la comprobacion de PowerProfiles daba 2)
_p = os.path.join(P, SP_PATH); _s = open(_p, encoding="utf-8").read()
if "(root.ukeProfiles || PowerProfiles.hasPerformanceProfile)" not in _s:
    _s = _s.replace("PowerProfiles.hasPerformanceProfile", "(root.ukeProfiles || PowerProfiles.hasPerformanceProfile)")
    _s = _s.replace("if (root.ukeProfiles) { root.ukeSetProfile(idx); return; }\n                                if ((root.ukeProfiles || PowerProfiles.hasPerformanceProfile)) {",
                    "if (root.ukeProfiles) { root.ukeSetProfile(idx); return; }\n                                if (PowerProfiles.hasPerformanceProfile) {")
    open(_p, "w", encoding="utf-8").write(_s)

# 1h. Mejoras de la revision (22-oct ~22:15, subagente de solo lectura):
# - La lupa del modulo izquierdo abria el lanzador de serpantinum, que dentro de Omarchy no se carga (boton muerto):
#   ahora abre el lanzador tactil uke.launcher (mismo aspecto).
patch("dist/quickshell/bar/faces/left/LeftFace.qml", [(
    """            onClicked: if (!root.isPreview) Quickshell.execDetached(["bash", "-c", Caching.serpantinumDir + "/scripts/qs_manager.sh toggle launcher"])""",
    """            onClicked: if (!root.isPreview) Quickshell.execDetached(["omarchy-shell", "-q", "uke.launcher", "toggle"])  // uke-tablet: lanzador tactil""")])
# - Reiniciar/apagar del panel: mantener pulsado mas tiempo con el dedo (2,2 s y 2,75 s en vez de 1,4 y 1,9).
patch("dist/quickshell/syspanel/SystemPanelPowerActions.qml", [
    ("; weight: 2.5 }", "; weight: 4.0 }   // uke-tablet: reboot, 2,2 s pulsado"),
    ("; weight: 3.5 }", "; weight: 5.0 }   // uke-tablet: poweroff, 2,75 s pulsado"),
])
# - Apagar el Wi-Fi o el BT, o activar el modo avion, cortan la red con un toque: ahora piden un segundo toque en 3 s.
_arm = """
                if (Date.now() - ukeArmedAt > 3000 || Date.now() - ukeArmedAt < 350) {   // uke-tablet: segundo toque
                    ukeArmedAt = Date.now();
                    Quickshell.execDetached(["notify-send", "-t", "2500", "%s", "Toca otra vez para confirmar"]);
                    return;
                }
                ukeArmedAt = 0;"""
patch("dist/quickshell/syspanel/SystemPanelQuickActions.qml", [
    ("""            isActive: view.panel.wifiRadioEnabled
            onLeftClicked: {
                Sounds.playSfx("system/quick_click.wav");
                Networking.wifiEnabled = !Networking.wifiEnabled;""",
     """            isActive: view.panel.wifiRadioEnabled
            property real ukeArmedAt: 0
            onLeftClicked: {
                if (Networking.wifiEnabled) {""" + (_arm % "Apagar Wi-Fi") + """
                }
                Sounds.playSfx("system/quick_click.wav");
                Networking.wifiEnabled = !Networking.wifiEnabled;"""),
    ("""            isActive: view.panel.btRadioEnabled
            onLeftClicked: {
                Sounds.playSfx("system/quick_click.wav");""",
     """            isActive: view.panel.btRadioEnabled
            property real ukeArmedAt: 0
            onLeftClicked: {
                if (view.panel.btRadioEnabled) {""" + (_arm % "Apagar Bluetooth") + """
                }
                Sounds.playSfx("system/quick_click.wav");"""),
    ("""            isActive: !view.panel.wifiRadioEnabled && !view.panel.btRadioEnabled
            onLeftClicked: {
                Sounds.playSfx("system/quick_click.wav");""",
     """            isActive: !view.panel.wifiRadioEnabled && !view.panel.btRadioEnabled
            property real ukeArmedAt: 0
            onLeftClicked: {
                if (!isActive) {""" + (_arm % "Modo avion") + """
                }
                Sounds.playSfx("system/quick_click.wav");"""),
])
# - Panel de bateria: primera lectura al crearse y sin «NaN%» (incluido en 1g).
# - sysmon: la temperatura caia en hwmon0 (aoss_0); la CPU de la tablet es cpuss_0.
patch("dist/quickshell/watchers/sys_fetcher.sh", [(
    """            coretemp|k10temp|zenpower|cpu_thermal|bcm2835_thermal)""",
    """            coretemp|k10temp|zenpower|cpu_thermal|bcm2835_thermal|cpuss_0)   # uke-tablet: Qualcomm SM7675""")])

# 1i. Musica compacta (orden del duenio, 22-oct 22:5x): en la barra solo la caratula (o la nota) y play/pausa; tocando la
# caratula se abre el desplegable de musica de serpantinum, que tiene titulo, barra de progreso, anterior/siguiente, etc.
MF = "dist/quickshell/bar/faces/media/MediaFace.qml"
patch(MF, [
    ("""    property real colWidth: barWindow ? barWindow.cs(configuredWidth - (isCompact ? 4 : 0)) : (configuredWidth - (isCompact ? 4 : 0))""",
     """    readonly property bool ukeCompact: !isVertical   // uke-tablet: solo caratula + play/pausa en la barra horizontal
    property real colWidth: ukeCompact ? 0 : (barWindow ? barWindow.cs(configuredWidth - (isCompact ? 4 : 0)) : (configuredWidth - (isCompact ? 4 : 0)))"""),
    ("""            btnW = (barWindow ? barWindow.cs(isCompact ? 28 : 30) : (isCompact ? 28 : 30)) * 3 + btnSpacing * 2 + innerSpacing;""",
     """            btnW = (barWindow ? barWindow.cs(isCompact ? 28 : 30) : (isCompact ? 28 : 30)) * (ukeCompact ? 1 : 3) + btnSpacing * (ukeCompact ? 0 : 2) + innerSpacing;"""),
    ("""                            Column {
                                spacing: -2
                                anchors.verticalCenter: parent.verticalCenter
                                width: root.colWidth
""",
     """                            Column {
                                spacing: -2
                                anchors.verticalCenter: parent.verticalCenter
                                width: root.colWidth
                                visible: !root.ukeCompact   // uke-tablet
"""),
    ("""                            id: prevMediaButton
""", """                            id: prevMediaButton
                            visible: !root.ukeCompact   // uke-tablet: esta en el desplegable
"""),
    ("""                            id: nextMediaButton
""", """                            id: nextMediaButton
                            visible: !root.ukeCompact   // uke-tablet: esta en el desplegable
"""),
])

# 1j. Escritorios (orden del duenio, 22-oct 23:1x): solo los que se usan (con ventanas) y el activo, MAS UNO: el primer
# escritorio vacio, para poder abrir uno nuevo tocandolo. Activado con bar.hideEmptyWorkspaces (abajo).
patch("dist/quickshell/bar/faces/workspaces/WorkspacesFace.qml", [(
    """    function isShown(index) {
        if (!hideEmptyWorkspaces) return true;
        return index === activeIndex || isOccupied(index);
    }""",
    """    function isShown(index) {
        if (!hideEmptyWorkspaces) return true;
        if (index === activeIndex || isOccupied(index)) return true;
        // uke-tablet: mas uno, el primer escritorio vacio
        for (let i = 0; i < workspaceCount; i++) if (i !== activeIndex && !isOccupied(i)) return i === index;
        return false;
    }""")])

# 1k. Guia de ajustes, revision de subagentes (22-oct 23:2x):
# - «Update available» y About -> Update lanzaban `curl .../install.sh | bash` (instalador de serpantinum de internet).
#   En la tablet la barra se gestiona con este adaptador: sin aviso de actualizacion.
patch("dist/quickshell/singletons/system/Updater.qml", [(
    """    function reevaluateUpdate() {
""",
    """    function reevaluateUpdate() {
        root.updateAvailable = false; return;   // uke-tablet: nada de curl | bash; se actualiza con deploy/serpbar-tablet
""")])
# - Ubicacion manual: con lat/lon no numericos jq fallaba y set_setting guardaba "general" vacio (borraba idioma,
#   avatar y ubicacion). Se valida antes.
patch("dist/scripts/location_manual.sh", [
    ("""if [[ -z "$lat" || -z "$lon" ]]; then
    exit 1
fi
""",
     """if [[ -z "$lat" || -z "$lon" ]]; then
    exit 1
fi
# uke-tablet: solo numeros (si no, jq falla y se borraba todo el bloque «general»)
num='^-?[0-9]+([.][0-9]+)?$'
[[ "$lat" =~ $num && "$lon" =~ $num ]] || exit 1
"""),
    ("""updated="$(echo "$gen" | jq --argjson loc "$json" '.location = $loc')"
""",
     """updated="$(echo "$gen" | jq --argjson loc "$json" '.location = $loc')"
[[ -n "$json" && -n "$updated" ]] || exit 1   # uke-tablet: nunca guardar un «general» vacio
"""),
])
# - Ocultar la barra (autohide): solo vuelve con el raton; con el dedo la barra (y la rueda de ajustes) desaparecian.
patch("dist/quickshell/guide/bar/BarGeneralTab.qml", [(
    "            BarAutohideSection { tab: barTabRoot }",
    "            BarAutohideSection { tab: barTabRoot; visible: false }   // uke-tablet: sin raton no se puede volver a sacar")])
# - Miniaturas del selector de fondos: qs_manager usaba ~/Pictures/Wallpapers (no existe) en vez de wallpaperDir.
patch("dist/scripts/qs_manager.sh", [(
    'SRC_DIR="${WALLPAPER_DIR:-${srcdir:-$HOME/Pictures/Wallpapers}}"',
    'SRC_DIR="${WALLPAPER_DIR:-$(get_setting wallpaperDir "$HOME/Wallpapers")}"   # uke-tablet: la carpeta de los ajustes')])

# 1l. CONSUMO (22-oct 00:2x, medido en reposo 24 s): la «ola» de la pildora de bateria anima sin parar a 120 Hz mientras
# carga (la tablet suele estar enchufada): Hyprland 11,4 s + shell 11,3 s de CPU cada 24 s, frente a 2,9 + 3,4 s sin ella.
# Se deja la pildora quieta (mismo color y nivel, sin la animacion de la ola).
BF = "dist/quickshell/bar/faces/bat/BatFace.qml"
_p = os.path.join(P, BF); _s = open(_p, encoding="utf-8").read()
if "uke-tablet: sin ola" not in _s:
    import re as _re
    _n = _s.count("waveAnimation.start();")
    _s = _s.replace("waveAnimation.start();", "{} /* uke-tablet: sin ola */")   # bloque vacio: vale tambien tras un if
    _s, _k = _re.subn(r"(id: waveAnimation\n(?:.*\n)*?\s*)running: [^\n]*", r"\1running: false   // uke-tablet: sin ola (consumo)", _s, count=1)
    if _k != 1:
        sys.exit(f"{BF}: no encuentro el running de waveAnimation")
    open(_p, "w", encoding="utf-8").write(_s)
    print(f"{BF}: ola desactivada ({_n} start)")
else:
    print(f"{BF}: ya adaptado")

# 1m. CONSUMO: sysmon actualiza cada 2 s (con cargador) y anima 600 ms cada uno de sus 3 circulos (shader): ~30 % del
# tiempo redibujando a 120 Hz (shell 3,65 -> 0,87 s cada 24 s sin el). El valor salta directo, sin la transicion.
patch("dist/quickshell/bar/faces/sysmon/SysMonFace.qml", [(
    "        Behavior on animValue { NumberAnimation { duration: 600; easing.type: Easing.OutQuint } }",
    "        // uke-tablet: sin transicion del valor (consumo)\n        // Behavior on animValue { NumberAnimation { duration: 600; easing.type: Easing.OutQuint } }")])

# 1n. CONSUMO AL CAMBIAR DE ESCRITORIO (23-oct, BARRA-PORTATIL-TABLET §13): el modulo de escritorios dibujaba ~40 frames por
# cambio (Hyprland 3,3 s y shell 2,65 s en 20 cambios, frente a 0,3 s con el resto de modulos). El indicador del escritorio activo
# se desliza 300-400 ms (onCurIdxChanged vuelve a poner esas duraciones en cada cambio, por eso no basta con bajarlas) y la
# pastilla que crece/encoge anima su ancho 400 ms. Con la barra de Omarchy el cambio cuesta un frame: aqui, igual (salta directo).
WS_BEH = "uke-tablet: sin transicion (consumo)"
patch("dist/quickshell/bar/faces/workspaces/PillsFace.qml", [
    ("Behavior on actualStart {", f"Behavior on actualStart {{ enabled: false  /* {WS_BEH} */;"),
    ("Behavior on actualEnd {", "Behavior on actualEnd { enabled: false;"),
    ("Behavior on lift {", "Behavior on lift { enabled: false;"),
    ("enabled: !pillsFaceRoot.isVertical", "enabled: false && !pillsFaceRoot.isVertical"),
    ("enabled: pillsFaceRoot.isVertical", "enabled: false && pillsFaceRoot.isVertical"),
    ("Behavior on color { ColorAnimation { duration: 250 } }", "Behavior on color { enabled: false; ColorAnimation { duration: 250 } }")])
# 1o. TACTIL: la guia de ajustes (rueda) solo se cerraba tocando otra vez la rueda o con Esc; un toque fuera pasa a la app
# (auditoria tactil 24-oct, AUDITORIA-TACTIL-20261024.md). Boton de cerrar abajo del menu lateral (arriba a la derecha pisaba el avatar de «General»), la misma accion que Esc.
patch("dist/quickshell/guide/GuidePopup.qml", [(
    "            GuideSidebar {\n                id: sidebar\n                popup: root\n            }\n",
    "            GuideSidebar {\n                id: sidebar\n                popup: root\n            }\n\n"
    "            // uke-tablet: boton de cerrar para el dedo (misma accion que Esc)\n"
    "            Rectangle {\n"
    "                id: ukeCloseButton\n"
    "                z: 20\n"
    "                width: Math.max(48, root.s(40)); height: width; radius: width / 2\n"
    "                anchors.bottom: parent.bottom; anchors.bottomMargin: root.s(12)\n"
    "                anchors.left: I18n.rtl ? undefined : parent.left; anchors.leftMargin: root.s(12)\n"
    "                anchors.right: I18n.rtl ? parent.right : undefined; anchors.rightMargin: root.s(12)\n"
    "                color: ukeCloseArea.pressed ? Qt.alpha(ThemeBackend.surface1, 0.9) : Qt.alpha(ThemeBackend.surface0, 0.7)\n"
    "                Text {\n"
    "                    anchors.centerIn: parent\n"
    "                    text: String.fromCodePoint(0xF0156)\n"
    "                    font.family: ThemeBackend.iconFont\n"
    "                    font.pixelSize: root.s(18)\n"
    "                    color: ThemeBackend.text\n"
    "                }\n"
    "                MouseArea {\n"
    "                    id: ukeCloseArea\n"
    "                    anchors.fill: parent\n"
    "                    onClicked: {\n"
    "                        if (typeof masterWindow !== \"undefined\" && masterWindow.switchWidget) masterWindow.switchWidget(\"hidden\", \"\");\n"
    "                        else root.closePopup();\n"
    "                    }\n"
    "                }\n"
    "            }\n")])

# 1p. CAFEINA (25-oct, el duenio: «el widget de cafeina no va»): el boton del panel de acciones rapidas solo guarda
# idle.manualInhibit; quien actuaba era idle/Idle.qml de serpantinum, que el adaptador no carga. En la tablet el reposo lo llevan
# hypridle (atenuar, apagar pantalla, suspender) y el servicio idle de Omarchy (salvapantallas y bloqueo). hypridle respeta los
# inhibidores de logind y NO el IdleInhibitor de Wayland (medido: un hypridle de prueba se dormia igual con el inhibidor puesto).
# Con la cafeina activa: un systemd-inhibit --what=sleep mientras dure (hasta el 26-oct era --what=idle: ver 1p-bis) + el
# «stay-awake» de Omarchy (su fichero indicador).
patch("Bar.qml", [(
    "    Bar {}\n",
    "    Bar {}\n\n"
    "    // uke-tablet: cafeina (idle.manualInhibit) = inhibidor de logind para hypridle + stay-awake de Omarchy\n"
    "    // Caduca sola: el temporizador del boton vive en el panel de sistema, que solo se carga al abrirlo\n"
    "    property double ukeAhora: Date.now()\n"
    "    Timer { interval: 30000; running: true; repeat: true; onTriggered: root.ukeAhora = Date.now() }\n"
    "    readonly property bool ukeCafeina: {\n"
    "        let i = Config.rawSettings && Config.rawSettings.idle ? Config.rawSettings.idle : null;\n"
    "        if (!i || i.manualInhibit !== true) return false;\n"
    "        return !(i.caffeineEndTime > 0) || root.ukeAhora < i.caffeineEndTime;\n"
    "    }\n"
    "    Process {\n"
    "        running: root.ukeCafeina\n"
    "        command: [\"systemd-inhibit\", \"--what=sleep\", \"--who=serpbar-cafeina\", \"--why=Cafeina de la barra\", \"--mode=block\", \"sleep\", \"infinity\"]\n"
    "    }\n"
    "    onUkeCafeinaChanged: Quickshell.execDetached([\"bash\", \"-c\", root.ukeCafeina\n"
    "        ? \"mkdir -p \\\"$HOME/.local/state/omarchy/indicators\\\" && touch \\\"$HOME/.local/state/omarchy/indicators/stay-awake\\\"\"\n"
    "        : \"rm -f \\\"$HOME/.local/state/omarchy/indicators/stay-awake\\\"\"])\n")])

# 1p-bis. CAFEINA «sleep», NO «idle» (26-oct, SUSPEND-CAFEINA-20261026.md): hypridle v0.1.8 frena TODOS sus listeners
# cuando logind tiene un inhibidor «idle» BLOQUEANTE (Hypridle.cpp:handleDbusBlockInhibits busca «:idle:» en
# BlockInhibited). Con la cafeina en «idle» no se atenuaba ni se apagaba la pantalla. En «sleep» hypridle no la mira y
# la decision de suspender queda en /usr/local/bin/uke-suspender (listener de 15 min de hypridle-*.conf).
# Normaliza tambien un Bar.qml ya adaptado con «idle» (adaptaciones anteriores al 26-oct).
_cafeina_bar = os.path.join(P, "Bar.qml")
_s = open(_cafeina_bar, encoding="utf-8").read()
_viejo = 'command: ["systemd-inhibit", "--what=idle", "--who=serpbar-cafeina"'
_nuevo = 'command: ["systemd-inhibit", "--what=sleep", "--who=serpbar-cafeina"'
if _viejo in _s:
    open(_cafeina_bar, "w", encoding="utf-8").write(_s.replace(_viejo, _nuevo))
    print("Bar.qml: cafeina idle -> sleep")

# 1q. CAFEINA SIN LIMITE (25-oct, el duenio: «tiene que hacer que no se apague NUNCA»): un toque la enciende hasta que se vuelva a
# tocar (fin a 100 anios; la caducidad del panel y de 1p sigue igual) y la cuenta atras dice «∞». El «+» sigue sumando 1 h.
patch("dist/quickshell/syspanel/SystemPanelQuickActions.qml", [
    ("                    enableCaffeine(3600 * 1000);",
     "                    enableCaffeine(100 * 365 * 24 * 3600 * 1000);  // uke-tablet: sin limite hasta volver a tocar"),
    ("                let secs = remainingSeconds;",
     "                let secs = remainingSeconds;\n                if (secs > 365 * 24 * 3600) return \"∞\";  // uke-tablet: cafeina sin limite")])

# 1u. CONSUMO CON MUSICA (26-oct, hallazgo de navidrome-plugin: +2,4 % de un nucleo mientras suena algo por MPRIS). MprisController
# actualiza livePosition cada segundo y el texto de tiempo de la pildora de musica («01:24 / 03:42»), oculto en el modo compacto
# (1i), lo seguia usando: la barra repintaba ~2 veces por segundo (46 commits en 20 s frente a 5 sin musica, WAYLAND_DEBUG).
# En el modo compacto ese texto queda vacio y no depende de la posicion.
patch("dist/quickshell/bar/faces/media/MediaFace.qml", [(
    ': (root.isPreview ? "01:24 / 03:42" : ',
    ': (root.ukeCompact ? "" /* uke-tablet: oculto, sin repintar cada segundo */ : root.isPreview ? "01:24 / 03:42" : ')])

# El SideBar (barra vertical) instancia todos los modulos aunque la barra sea horizontal: una segunda copia invisible del
# modulo de escritorios, que tambien redibujaba en cada cambio. Solo los crea si la barra es vertical.
patch("dist/quickshell/bar/SideBar.qml", [(
    "        model: BarModuleRegistry.moduleIds()",
    "        model: (barWindow && barWindow.isVertical) ? BarModuleRegistry.moduleIds() : []  // uke-tablet: sin copia oculta en horizontal")])

# 1v. GUIA: pestañas Display, Notifications, Idle, Dock, Launcher y Wellbeing. Sus ficheros vienen en serpbar pero tabsModel
# no las listaba y no habia forma de abrirlas. Copiado a mano a la tablet el 26-oct (10:48-11:13, sin commit; NAVIDROME-PLUGIN
# §6d) y llevado aqui el mismo dia: comparado con la copia del portatil adaptada, ese es el unico cambio de GuidePopup.qml.
patch("dist/quickshell/guide/GuidePopup.qml", [
    ("    property var tabsModel: [",
     # uke-tablet 1v (el texto del comentario es el que dejo la sesion que lo copio a mano el 26-oct; asi el diff con la tablet da 0)
     "    // Pestañas de la guía. Las pestañas Display/Notifications/Idle/Dock/Launcher/Wellbeing\n"
     "    // existían como ficheros sueltos sin entrada aquí: no había forma de abrirlas desde la UI.\n"
     "    property var tabsModel: ["),
    ("""        { id: "About", key: "about", name: "About", icon: "󰋽", file: "AboutTab.qml" }
    ]""",
     """        {
            id: "Display",
            key: "display",
            name: "Display",
            icon: "󰍹",
            file: "display/DisplayMainTab.qml",
            subtabs: [
                { id: "DisplayGeneral", key: "display_general", name: "General", icon: "󰒓", file: "display/DisplayMainTab.qml" },
                { id: "DisplayWidgets", key: "display_widgets", name: "Widgets", icon: "󰕰", file: "display/DisplayWidgetsTab.qml" }
            ]
        },
        { id: "Notifications", key: "notifications", name: "Notifications", icon: "󰂚", file: "notifications/NotificationsTab.qml" },
        { id: "Idle", key: "idle", name: "Idle", icon: "󰒲", file: "IdleTab.qml" },
        { id: "Dock", key: "dock", name: "Dock", icon: "󰀻", file: "DockTab.qml" },
        { id: "Launcher", key: "launcher", name: "Launcher", icon: "󰍉", file: "LauncherTab.qml" },
        { id: "Wellbeing", key: "wellbeing", name: "Wellbeing", icon: "󰋑", file: "wellbeing/DigitalWellbeingTab.qml" },
        { id: "About", key: "about", name: "About", icon: "󰋽", file: "AboutTab.qml" }
    ]""")])

# 1w. BIENVENIDA: FirstLaunch.qml vive en singletons/system/, asi que Start.qml esta en ../../serp/ y no en ../serp/ (copiado a
# la tablet el 26-oct con 1v). Con la ruta rota la bienvenida no cargaba nunca; con la buena se lanza si falta first_launch.done,
# y eso regenero settings.json y los widgets de la tablet el 26-oct a las 11:00. Por eso la marca se crea abajo (4).
patch("dist/quickshell/singletons/system/FirstLaunch.qml", [(
    'startLoader.source = Qt.resolvedUrl("../serp/Start.qml");',
    'startLoader.source = Qt.resolvedUrl("../../serp/Start.qml");')])   # uke-tablet 1w: ruta relativa a singletons/system/

# 1x. RECURSOS (copiados a la tablet el 26-oct con 1v): el tema Nightfox viene vacio (0 bytes) en el portatil y las traducciones
# en/es no tienen 16/30 claves que el QML usa (lanzador, dock, guia...). Solo se rellenan: nada existente cambia.
# pushy*.gif (cuadro de notificaciones vacio y Wellbeing) los copia deploy.sh desde el codigo de serpantinum.
# background.wav (musica de la bienvenida) no se lleva: con first_launch.done la bienvenida no se lanza.
NIGHTFOX = {"name": "Nightfox", "colors": {
    "base": "#192330", "mantle": "#131a24", "crust": "#131a24", "text": "#cdcecf", "subtext0": "#71839b", "subtext1": "#aeafb0",
    "surface0": "#212e3f", "surface1": "#29394f", "surface2": "#39506d", "overlay0": "#2b3b51", "overlay1": "#3c5372",
    "overlay2": "#738091", "blue": "#719cd6", "sapphire": "#63cdcf", "peach": "#f4a261", "green": "#81b29a", "red": "#c94f6d",
    "mauve": "#9d79d6", "pink": "#d67ad2", "yellow": "#dbc074", "maroon": "#c94f6d", "teal": "#63cdcf"}}
nf = os.path.join(P, "dist/assets/themes/Nightfox.json")
if os.path.exists(nf) and os.path.getsize(nf) > 0:
    print("dist/assets/themes/Nightfox.json: ya adaptado")
else:
    open(nf, "w", encoding="utf-8").write(json.dumps(NIGHTFOX, indent=2) + "\n"); print("dist/assets/themes/Nightfox.json: adaptado")

def fill(dst, src):   # anade las claves que faltan; devuelve cuantas
    n = 0
    for k, v in src.items():
        if k not in dst: dst[k] = v; n += 1
        elif isinstance(v, dict) and isinstance(dst[k], dict): n += fill(dst[k], v)
    return n
extra = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "idiomas-extra.json"), encoding="utf-8"))
for lang, keys in extra.items():
    lf = os.path.join(P, f"dist/assets/languages/{lang}.json")
    d = json.load(open(lf, encoding="utf-8"))
    n = fill(d, keys)
    if n: open(lf, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")   # con salto final, como en la tablet
    print(f"dist/assets/languages/{lang}.json: " + (f"adaptado (+{n})" if n else "ya adaptado"))

# 1y. PARCHES de la auditoria de serpbar (26-oct, AUDITORIA-SERPBAR-20261026.md §3.6-3.9) y del 27-oct 09:25 (horas de las
# notificaciones traducidas). Se hicieron a mano en la tablet; desde el 27-oct viven en parches/*.patch (diff -u entre la copia
# adaptada por este script y la de la tablet, rutas relativas al plugin). Idempotentes: si el parche ya esta, se salta.
import subprocess
PARCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parches")
for pf in sorted(f for f in os.listdir(PARCHES) if f.endswith(".patch")):
    q = ["patch", "-p1", "-d", P, "-i", os.path.join(PARCHES, pf), "--no-backup-if-mismatch", "-f", "-s"]
    if subprocess.run(q + ["-R", "--dry-run"], capture_output=True).returncode == 0:
        print(f"parches/{pf}: ya aplicado"); continue
    r = subprocess.run(q + ["--dry-run"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"parches/{pf}: no aplica (¿cambio serpbar?)\n{r.stdout}{r.stderr}")
    subprocess.run(q, check=True); print(f"parches/{pf}: aplicado")

# 1z. Animaciones de Ajustes y su boton con IPC directo (pulido-sistema 27-oct). Antes iba aparte (deploy/pulido-sistema/).
subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "serpbar-animaciones.py"),
                os.path.join(P, "dist")], check=True)
# 1z2. Ajustes y notificaciones al dedo (pulido-ajustes-notif 27-oct noche): va despues de 1z y se ancla en su resultado.
subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "serpbar-pulido-tactil.py"),
                os.path.join(P, "dist")], check=True)

# 1ab. CARGANDO (30-oct, el duenio: «la tablet pone que esta cargando, pero en la barra no se ve cargando»). El firmware de la
# bateria (qcom-battmgr) da current_now con el signo al reves (negativo = cargando, BATERIA-20261019.md) y UPower 1.91 se fia
# del signo: con el kernel en «Charging» (USB online, la tension subiendo) UPower decia «discharging». Todas las comprobaciones
# de UPower.displayDevice.state (pildora, panel, widgets, bloqueo, avisos) pasan por SysNotif.ukeState: el status del kernel
# si dice Charging/Full, y si no, lo de UPower. Va al final para no mover las anclas de los pasos anteriores.
import re as _re2
UKE_ST = "uke-tablet: estado de carga del kernel"
_q = os.path.join(P, "dist/quickshell")
_sn = os.path.join(_q, "singletons/system/SysNotif.qml")
if UKE_ST in open(_sn, encoding="utf-8").read():
    print("estado de carga (1ab): ya adaptado")
else:
    _n = 0
    for _d, _, _fs in os.walk(_q):
        for _f in _fs:
            if not _f.endswith(".qml"): continue
            _p = os.path.join(_d, _f); _s = open(_p, encoding="utf-8").read()
            _s2, _k = _re2.subn(r"UPower\.displayDevice\.state(?![A-Za-z0-9_])", "root.ukeState" if _p == _sn else "SysNotif.ukeState", _s)
            if _k: open(_p, "w", encoding="utf-8").write(_s2); _n += _k
    patch("dist/quickshell/singletons/system/SysNotif.qml", [("""Item {
    id: root
""", """Item {
    id: root

    // """ + UKE_ST + """ (1ab): UPower lo da al reves en la tablet (signo de current_now)
    property string ukeSysStatus: ""
    readonly property int ukeState: ukeSysStatus === "Charging" ? UPowerDeviceState.Charging
        : (ukeSysStatus === "Full" ? UPowerDeviceState.FullyCharged : UPower.displayDevice.state)
    FileView {
        id: ukeBatStatus
        path: "/sys/class/power_supply/qcom-battmgr-bat/status"
        onLoaded: root.ukeSysStatus = ukeBatStatus.text().trim()
        onLoadFailed: root.ukeSysStatus = ""
    }
    Timer { interval: 5000; running: true; repeat: true; triggeredOnStart: true; onTriggered: ukeBatStatus.reload() }
""")])
    print(f"estado de carga (1ab): {_n} comprobaciones de UPower.displayDevice.state")

# 1ac. ACTUALIZAR (31-oct, el duenio: «que me salte en la barra, en el centro a la derecha, un icono de que tengo que
# actualizar el sistema; lo pulse, ponga sudo y se actualice todo»). serpbar no dibuja el widget omarchy.system-update de
# Omarchy, asi que va como modulo propio: qml/UpdateFace.qml pregunta a `uke-update available` (paquete uke-omarchy) y abre
# `omarchy update` en un terminal flotante. Se registra como «update» y va en el centro, a la derecha del reloj (paso 2).
import shutil as _sh
_uf_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml/UpdateFace.qml")
_uf_dst = os.path.join(P, "dist/quickshell/bar/faces/update/UpdateFace.qml")
os.makedirs(os.path.dirname(_uf_dst), exist_ok=True)
_sh.copyfile(_uf_src, _uf_dst)
print("dist/quickshell/bar/faces/update/UpdateFace.qml: copiada (1ac)")
patch("dist/quickshell/bar/BarModuleRegistry.qml", [("""        "sysmon": {""", """        "update": {
            // uke-tablet (1ac): hay actualizaciones del sistema (uke-update available)
            name: "Actualizar",
            icon: "\U000F06B0",
            defaultVariant: "default",
            face: "faces/update/UpdateFace.qml"
        },
        "sysmon": {""")])

# 1ad. BARRA DE TAREAS (10-nov-2026, pedido del duenio): iconos de las ventanas abiertas junto a los escritorios, la
# activa resaltada y toque = enfocar ESA ventana (no solo cambiar de escritorio). La lista sale del singleton
# WindowTracker del plugin (eventos de Hyprland), no de un poller nuevo; la ventana activa se pregunta a
# `hyprctl -j activewindow` una vez por evento (WindowTracker.focused sale false: activeToplevel es null). El chip
# manda la orden Lua directa `hl.dsp.focus({ window = "address:0x..." })` (WindowTracker.focusWindow no vale: con
# usingLua=false manda `focuswindow`, roto en 0.56). Mantener pulsado cierra. Se registra como «apps»; 0 px si no hay.
_ad_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml/AppsFace.qml")
_ad_dst = os.path.join(P, "dist/quickshell/bar/faces/apps/AppsFace.qml")
os.makedirs(os.path.dirname(_ad_dst), exist_ok=True)
_sh.copyfile(_ad_src, _ad_dst)
print("dist/quickshell/bar/faces/apps/AppsFace.qml: copiada (1ad)")
patch("dist/quickshell/bar/BarModuleRegistry.qml", [("""        "sysmon": {""", """        "apps": {
            // uke-tablet (1ad): ventanas abiertas (WindowTracker del plugin); 0 px si no hay ninguna
            name: typeof I18n !== "undefined" ? I18n.t("guide.bar.modules.apps.name", "Open windows") : "Open windows",
            icon: "\U000F0379",
            defaultVariant: "default",
            face: "faces/apps/AppsFace.qml"
        },
        "sysmon": {""")])

# 4. Marca de la bienvenida (ver 1w): sin ella cada reinicio de la shell la lanza. El portatil no la tiene porque alli la ruta
# seguia rota; deploy.sh copia su estado, asi que se crea en el bundle.
fl = os.path.join(B, ".local/state/omarchy/serpbar/first_launch.done")
if os.path.exists(fl):
    print(".local/state/omarchy/serpbar/first_launch.done: ya adaptado")
else:
    os.makedirs(os.path.dirname(fl), exist_ok=True); open(fl, "w").close()
    print(".local/state/omarchy/serpbar/first_launch.done: creado")

# 2 y 3. Ajustes de serpbar: grupo de la tablet y altura en DSI-1.
st = json.load(open(SETTINGS, encoding="utf-8"))
right = st["bar"]["modules"]["right"]
mods = ["omarchy:" + i for i in TABLET_IDS]
# Con pocas pildoras de la tablet van dentro del grupo de plugins del portatil (omaplug/omascale), no en uno propio.
plug = next((g for g in right if isinstance(g, list) and "omarchy:omaplug" in g), None)
if plug is not None and len(mods) <= 2:
    plug.extend(m for m in mods if m not in plug)
elif mods not in right:
    sysgroup = next((i for i, g in enumerate(right) if isinstance(g, list) and "wifi" in g), len(right))
    right.insert(sysgroup, mods)
# hyprmoncfg fuera (orden del duenio): la tablet tiene una sola pantalla
# omafind fuera (orden del duenio, 22-oct ~22:40)
st["bar"]["modules"]["right"] = [[m for m in g if m not in ("omarchy:crmne.hyprmoncfg", "omarchy:radimsem.omafind")] if isinstance(g, list) else g
                                  for g in st["bar"]["modules"]["right"]]
left = st["bar"]["modules"]["left"]
st["bar"]["modules"]["left"] = ["omarchy:uke.navidrome" if m == "omarchy:backmeupplz.navidrome" else m for m in left]
# Decision del duenio (26-oct 13:12): Navidrome si, «media» no. El mpv de Navidrome va sin MPRIS (--load-scripts=no, -2,4 % de
# CPU sonando), asi que «media» no lo controlaba y salian dos notas en la barra; la auditoria de serpbar quitaba la de Navidrome.
st["bar"]["modules"]["left"] = [m for m in st["bar"]["modules"]["left"] if m != "media"]
# 1ac: el icono de actualizar, en el centro a la derecha del reloj (solo se ve si hay actualizaciones)
_center = st["bar"]["modules"]["center"]
if "update" not in [m for g in _center for m in (g if isinstance(g, list) else [g])]:
    _center.append("update")
st["bar"].setdefault("monitors", {})["DSI-1"] = {"height": TOUCH_BAR_HEIGHT}
# La tablet usa 5 escritorios (los de su barra anterior); con 8 puntos la barra no cabe en 1600 px logicos.
if WORKSPACES: st["bar"]["workspaceCount"] = WORKSPACES
# Reloj sin segundos (orden del duenio 25-oct, via ram-optim): un tick por minuto en vez de despertar la GPU cada segundo.
if isinstance(st["bar"].get("time"), dict): st["bar"]["time"]["format"] = "HH:mm"
st["bar"]["autohide"] = False             # 1k: sin raton no se puede volver a sacar
st["bar"]["hideEmptyWorkspaces"] = True   # con el «mas uno» de 1j
st["bar"]["mediaShowIcon"] = True       # caratula visible: con la musica compacta es lo que abre el desplegable
# Texto de la musica al minimo de su propio deslizador (80; el portatil usa el valor por defecto, 120).
if MEDIA_WIDTH: st["bar"]["mediaWidth"] = MEDIA_WIDTH

# --- Ajustes propios de la tablet: ajustes-tablet.json (se mezcla por claves encima de lo del portatil) ---
# Idioma, dock apagado y sus apps, sonido de notificaciones, letra, acentos Tokyo Night, widgets de escritorio. El porque
# de cada uno va en su "_por_que". Lo que no esta ahi viene del portatil tal cual.
def overlay(dst, src):
    for k, v in src.items():
        if k.startswith("_"): continue
        if isinstance(v, dict):
            if not isinstance(dst.get(k), dict): dst[k] = {}
            overlay(dst[k], v)
        else: dst[k] = v
overlay(st, json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ajustes-tablet.json"), encoding="utf-8")))
# Monitor ANMITE: no existe en la tablet (la unica pantalla es DSI-1). La auditoria de serpbar lo quito.
st["bar"].get("monitors", {}).pop("ANMITE", None)
# Estado de la tablet que NO se pisa (deploy.sh apply/comprobar pasan su settings.json): la cafeina puesta sigue puesta.
VIVO = os.environ.get("UKE_SETTINGS_TABLETA")
if VIVO and os.path.isfile(VIVO):
    vi = json.load(open(VIVO, encoding="utf-8")).get("idle", {})
    for k in ("manualInhibit", "caffeineStartTime", "caffeineEndTime"):
        if k in vi: st.setdefault("idle", {})[k] = vi[k]
json.dump(st, open(SETTINGS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("settings.json: grupo de la tablet + DSI-1 height", TOUCH_BAR_HEIGHT)
