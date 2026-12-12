import QtQuick
import ".."
import "../koi.js" as Koi
import "../pondu.js" as Pu
import "../criaturas.js" as Cr
import "../clima.js" as Clima
import "../reacciones.js" as Re
import "escenas-f4.js" as Esc
// render-f4.qml — SOLO para iterar en el PC (la prueba que vale es la tablet): estanque de 420x148 con el shader real (el de calma salvo
// los fuegos, como en la tablet), una escena de escenas-f4.js a paso fijo y un PNG por fotograma. Lo lanza render-f4.sh.
Window {
  id: win
  width: 420; height: 148; visible: true; color: "black"
  property var args: Qt.application.arguments
  property string escena: args[args.length - 2]
  property string salida: args[args.length - 1]
  property var p: null
  property int i: 0
  property real fps: 8
  property int total: 0
  property bool completo: false
  Estanque { id: e; anchors.fill: parent; artW: 420; artH: 148; escala: 1; redondear: false; completo: win.completo }
  function aplicar() {
    var st = p.st, t = st.t
    var u = Koi.uniformes(st, p.m[0], p.m[1])
    u = Pu.ajustar(u, st, Koi, { fijo: false, reloj: t, faseLuna: 0.5, clima: p.clima, temp: p.e.temp })
    u = Cr.uniformes(p.cr, st, u, Esc.ctx(p))
    u = Re.uniformes(p.re, st, u, Esc.ctxRe(p, t))
    for (const k in u) { const a = u[k]; e.sh[k] = Qt.vector4d(a[0], a[1], a[2], a[3]) }
    e.sh.time = Math.floor(t / 0.25) * 0.25
  }
  function paso() {
    if (i >= total) { Qt.quit(); return }
    var t = i / fps
    if (p.e.gota !== undefined && Math.abs(t - p.e.gota) < 0.5 / fps) Re.gota(p.re, p.st)
    Koi.step(p.st, 1 / fps, Esc.T0 + Math.round((t + 1 / fps) * 1000))
    Cr.step(p.cr, p.st, 1 / fps, Esc.ctx(p))
    Re.step(p.re, p.st, 1 / fps, Esc.ctxRe(p, p.st.t))
    aplicar()
    espera.start()
  }
  Component.onCompleted: {
    p = Esc.preparar(Koi, Cr, Clima, Re, escena)
    fps = p.e.fps; total = Math.round(p.e.dur * p.e.fps); completo = !!p.e.completo
    paso()
  }
  Timer { id: espera; interval: 60; onTriggered: e.grabToImage(function (r) { r.saveToFile(win.salida + "/" + ("0000" + win.i).slice(-4) + ".png"); win.i++; win.paso() }, Qt.size(420, 148)) }
}
