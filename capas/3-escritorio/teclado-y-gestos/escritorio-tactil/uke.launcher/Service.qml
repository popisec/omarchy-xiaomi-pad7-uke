import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import qs.Commons

// Servicio del lanzador tactil. Solo guarda el estado abierto/cerrado y el IPC;
// la ventana y la rejilla (Launcher.qml) existen unicamente mientras esta abierto.
Item {
  id: root
  property var shell: null
  property var manifest: null

  property bool opened: false
  // pulido-sistema (27-oct): la ventana sigue viva mientras anima la salida; Launcher.qml la suelta al terminar
  property bool shown: false
  property var targetScreen: null     // monitor con foco al abrir

  // Monitor enfocado de Hyprland -> QuickshellScreen (null = el compositor decide).
  function focusedScreen() {
    var name = ""
    try { name = Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : "" } catch (e) {}
    var list = Quickshell.screens
    for (var i = 0; i < list.length; i++) if (list[i].name === name) return list[i]
    return list.length > 0 ? list[0] : null
  }

  // Indice de iconos "nombre -> ruta" como AppLibrary de Omarchy (Quickshell.iconPath devuelve vacio en este shell):
  // se escanea una vez, poco despues de arrancar (o al primer open si es antes), y se reutiliza. Prioridad por nombre (26-oct):
  //   1) PNG rasterizado con librsvg en ~/.cache/uke-launcher-iconos de los SVG con <mask>/<filter>, que QtSvg pinta
  //      mal (Fractal y Loupe salian sobre un recuadro negro); se rehace solo si el SVG es mas nuevo;
  //   2) SVG;  3) el PNG MAS GRANDE (antes se quedaba el primero que soltaba find, a veces 16/32 px -> borroso).
  property var iconIndex: ({})
  property var pendingIndex: ({})
  property var pendingRank: ({})
  property bool iconsScanned: false
  // pulido-sistema (27-oct): primero el tema de iconos elegido (Papirus, plano y uniforme); de Papirus solo
  // se escanea 64x64 (trae ~30 000 SVG y el bucle de <mask> haria un grep por cada uno). Si no lo tiene, el orden de antes.
  readonly property string preferTheme: "/icons/Papirus/"
  function iconRank(path) {
    if (path.indexOf(root.preferTheme) >= 0) return 2e9
    if (path.indexOf("/.cache/uke-launcher-iconos/") >= 0) return 1e9
    if (path.slice(-4) === ".svg") return 1e8
    var m = /\/(\d+)x\d+(?:@(\d+)x?)?\//.exec(path)
    return m ? Number(m[1]) * (m[2] ? Number(m[2]) : 1) : 1
  }
  Process {
    id: iconScan
    command: ["bash", "-c", 'C="$HOME/.cache/uke-launcher-iconos"; mkdir -p "$C"; dirs="$HOME/.icons $HOME/.local/share/icons"; IFS=":"; for d in ${XDG_DATA_DIRS:-/usr/local/share:/usr/share}; do dirs="$dirs $d/icons"; done; unset IFS; for base in $dirs; do [[ -d $base ]] && find "$base" -path "*/apps/*" -not -path "*/Papirus*" -name "*.svg" 2>/dev/null; done | while IFS= read -r f; do n=${f##*/}; p="$C/${n%.svg}.png"; [[ -f $p && $p -nt $f ]] && continue; grep -q -E "<mask|<filter" "$f" 2>/dev/null && rsvg-convert -w 256 -h 256 -o "$p" "$f" 2>/dev/null; done; find "$C" -name "*.png" 2>/dev/null; for ext in svg png; do for base in $dirs; do [[ -d $base ]] && find "$base" -not -path "*/Papirus*" \\( -path "*/apps/*" -o -path "*/devices/*" \\) -name "*.$ext" 2>/dev/null; done; find /usr/share/pixmaps -maxdepth 1 -name "*.$ext" 2>/dev/null; done; find /usr/share/icons/Papirus/64x64/apps /usr/share/icons/Papirus/64x64/devices -name "*.svg" 2>/dev/null']
    stdout: SplitParser { onRead: function(line) {
      var v = String(line).trim(); var f = v.slice(v.lastIndexOf("/") + 1); var dot = f.lastIndexOf(".")
      var n = dot > 0 ? f.slice(0, dot) : f
      if (!n) return
      var r = root.iconRank(v), cur = root.pendingRank[n]
      if (cur === undefined || r > cur) { root.pendingIndex[n] = v; root.pendingRank[n] = r }
    } }
    onExited: { root.iconIndex = root.pendingIndex; root.pendingIndex = ({}); root.pendingRank = ({}); root.iconsScanned = true }
  }
  // Escaneo a los 8 s de arrancar el shell (0,12 s medidos), no al primer open: si se escaneaba al abrir, la rejilla
  // se pintaba antes con las rutas viejas y en esa primera apertura salian los SVG mal pintados (visto 26-oct).
  Timer { interval: 8000; running: true; onTriggered: if (!root.iconsScanned && !iconScan.running) iconScan.running = true }
  function open() {
    if (opened) return
    if (!iconsScanned && !iconScan.running) iconScan.running = true
    targetScreen = focusedScreen()
    opened = true
    shown = true
  }
  function close() { opened = false }
  function toggle() { if (opened) close(); else open() }

  // Mismo mecanismo que AppLibrary.launch de Omarchy (scope bajo app-graphical.slice;
  // gtk-launch resuelve el id, con sufijo .desktop). Util.execArgv no pasa por shell.
  function launch(entry) {
    if (!entry || !entry.id) return
    Util.execArgv(["uwsm-app", "--", "gtk-launch", String(entry.id) + ".desktop"])
    close()
  }

  LazyLoader {
    active: root.shown
    Launcher { service: root }
  }

  IpcHandler {
    target: "uke.launcher"
    function toggle(): void { root.toggle() }
    function open(): void { root.open() }
    function close(): void { root.close() }
    function status(): string { return (root.opened ? "open" : "closed") + " iconos=" + Object.keys(root.iconIndex).length }
    // diagnostico: ruta que usa el lanzador para un nombre de icono
    function icon(name: string): string { return root.iconIndex[name] || "" }
  }
}
