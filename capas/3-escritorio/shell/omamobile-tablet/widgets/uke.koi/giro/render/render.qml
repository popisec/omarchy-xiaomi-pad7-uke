import QtQuick
import "koi.js" as Koi
import "pondu.js" as Pu
import "escenas.js" as Esc
// render.qml — SOLO para iterar en el PC (la prueba que vale es la grabacion de la tablet): pinta el estanque con el shader de verdad
// a resolucion de arte, avanza una escena de escenas.js a paso fijo y guarda un PNG por fotograma. Lo lanza render.sh.
Window {
  id: win
  width: 212; height: 80; visible: true; color: "black"
  property var args: Qt.application.arguments
  property string escena: args[args.length - 2]
  property string salida: args[args.length - 1]
  property var st: null
  property int i: 0
  property real fps: 8
  property int total: 0
  Estanque { id: e; anchors.fill: parent; artW: 212; artH: 80; escala: 1; redondear: false }
  function aplicar() {
    var u = Koi.uniformes(st, 0, 0)
    u = Pu.ajustar(u, st, Koi, { fijo: false, reloj: st.t, faseLuna: 0.5 })
    for (const k in u) { const a = u[k]; e.sh[k] = Qt.vector4d(a[0], a[1], a[2], a[3]) }
    e.sh.time = Math.floor(st.t / 0.25) * 0.25
  }
  function paso() {
    if (i >= total) { Qt.quit(); return }
    var t = i / fps
    Esc.guion(Koi, st, escena, t)
    Koi.step(st, 1 / fps, Esc.T0 + Math.round((t + 1 / fps) * 1000))
    aplicar()
    espera.start()
  }
  Component.onCompleted: {
    var c = Esc.ESC[escena]
    fps = c.fps; total = Math.round(c.dur * c.fps)
    st = Esc.preparar(Koi, escena)
    paso()
  }
  Timer { id: espera; interval: 40; onTriggered: e.grabToImage(function (r) { r.saveToFile(win.salida + "/" + ("0000" + win.i).slice(-4) + ".png"); win.i++; win.paso() }, Qt.size(212, 80)) }
}
