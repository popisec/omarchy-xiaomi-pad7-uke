import QtQuick
import ".."
import "../koi.js" as Koi
import "../pondu.js" as Pu
import "../criaturas.js" as Cr
import "../clima.js" as Clima
import "../reacciones.js" as Re
import "../album.js" as Al
// render-f5.qml — SOLO para iterar en el PC (la prueba que vale es la tablet): estanque de 210x74 de arte (el de la casilla 4x2 de la uke)
// escalado x4, con la historia simulada de album.js y el shader completo mientras el album esta abierto (como en Widget.qml). Guion fijo:
// 1 s de estanque, pulsacion larga (abre), 3 fichas (toque a la derecha cada 1,2 s), una ficha rara, toque en el centro (cierra) y 1 s mas.
// Un PNG por fotograma (12 fps). Lo lanza render-f5.sh. Argumentos: hora (0..24), semilla de la historia (0 = la de album.js) y carpeta de salida.
Window {
  id: win
  width: 840; height: 296; visible: true; color: "black"
  property var args: Qt.application.arguments
  property real hora: Number(args[args.length - 3])
  property int semilla: Number(args[args.length - 2])
  property string salida: args[args.length - 1]
  property var st: null
  property var cr: null
  property var re: null
  property var al: null
  property var m: [0, 0]
  property var clima: null
  property int i: 0
  property real fps: 12
  property real t: 0
  readonly property real t0: new Date(2026, 11, 10, Math.floor(hora), Math.round((hora % 1) * 60)).getTime()
  Estanque { id: e; anchors.fill: parent; artW: 210; artH: 74; escala: 4; redondear: false; completo: win.al !== null }
  function aplicar() {
    var u = Koi.uniformes(st, m[0], m[1])
    u = Pu.ajustar(u, st, Koi, { fijo: false, reloj: t, faseLuna: 0.5, clima: clima, temp: 12 })
    u = Cr.uniformes(cr, st, u, { ahora: t0, noche: m[1], lluvia: false, temp: 12, verano: false, estacionForzada: "", calor: false, mediodia: false })
    u = Re.uniformes(re, st, u, { reloj: t, cargando: false, musica: false, farolillos: false, fuegos: false })
    u = Al.uniformes(al, st, u, Koi)
    for (const k in u) { const a = u[k]; e.sh[k] = Qt.vector4d(a[0], a[1], a[2], a[3]) }
    e.sh.time = Math.floor(t / 0.25) * 0.25
  }
  // guion: [segundo, accion]
  property var guion: [[1.0, "abrir"], [2.4, "der"], [3.6, "der"], [4.8, "der"], [6.0, "raro"], [7.4, "cerrar"]]
  property int g: 0
  function paso() {
    if (t > 8.6) { Qt.quit(); return }
    while (g < guion.length && t >= guion[g][0]) {
      var a = guion[g][1]
      if (a === "abrir") al = Al.crear(Koi, st, t0)
      else if (a === "der") Al.tocar(al, 200, 210)
      else if (a === "raro") { for (var j = 0; j < al.filas.length; j++) if (al.filas[j].raro) al.i = j }
      else if (a === "cerrar") Al.tocar(al, 105, 210)
      g++
    }
    if (al) { if (!Al.step(al, 1 / fps)) al = null }
    else { Koi.step(st, 1 / fps, t0 + Math.round(t * 1000)); Cr.step(cr, st, 1 / fps, { ahora: t0, noche: m[1], lluvia: false, temp: 12, verano: false, estacionForzada: "", calor: false, mediodia: false }) }
    t += 1 / fps
    aplicar()
    espera.start()
  }
  Component.onCompleted: {
    st = Al.historiaPrueba(Koi, t0, 210, 74, semilla)
    cr = Cr.crear({ semilla: 7, forzar: {} }); cr.rana.prox = 1e9
    re = Re.crear({ semilla: 5 })
    m = Koi.momento("auto", hora); st.noche = m[1]; st.temp = 12
    clima = Clima.calcular({ ms: t0, hora: hora, temp: 12, cielo: Clima.cielo(null), estacion: "ninguna", kmh: NaN, viento: Clima.viento(NaN, NaN) })
    paso()
  }
  Timer { id: espera; interval: 60; onTriggered: e.grabToImage(function (r) { r.saveToFile(win.salida + "/" + ("0000" + win.i).slice(-4) + ".png"); win.i++; win.paso() }, Qt.size(840, 296)) }
}
