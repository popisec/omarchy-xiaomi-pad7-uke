import QtQuick

// uke.koi: el dibujo del estanque. pond.frag corre a resolucion de arte (artW x artH) y se escala sin suavizado a la casilla.
//  redondear: false -> como G3, dentro de la escena del inicio: `layer` del ShaderEffect escalado (las esquinas las pone Home.qml)
//  redondear: true  -> en la subsuperficie del Widget: ShaderEffectSource del arte + esquinas.frag, que escala y deja alfa 0 fuera
//                      del rectangulo redondeado (la subsuperficie no pasa por la mascara de Home.qml).
// Widget.qml escribe las uniformes en `sh` (solo las que cambian).
Item {
  id: e
  property int artW: 1
  property int artH: 1
  property real escala: 5
  property bool redondear: false
  property real radio: 12
  property bool completo: true   // false = shader de calma (pond.base.frag.qsb, sin garza/burbuja/piedra/fantasma/fugaz/rana en el aire, fuegos ni album)
  readonly property alias sh: pond

  Image { id: atlasImg; source: "atlas.png"; smooth: false; mipmap: false; cache: true; visible: false }

  Item {
    width: e.artW
    height: e.artH
    transformOrigin: Item.TopLeft
    scale: e.escala
    ShaderEffect {
      id: pond
      anchors.fill: parent
      smooth: false
      layer.enabled: !e.redondear
      layer.smooth: false
      layer.textureSize: Qt.size(e.artW, e.artH)
      property real time: 0
      property vector2d artSize: Qt.vector2d(e.artW, e.artH)
      property variant atlas: atlasImg
      property vector4d mom: Qt.vector4d(0, 0, 0, 0)
      property vector4d lily: Qt.vector4d(0, 0, 0, 0)
      property vector4d lil3: Qt.vector4d(0, 0, 0, 0)
      property vector4d loto: Qt.vector4d(0, 0, -1, 0)
      property vector4d luna: Qt.vector4d(0, 0, 0, 0)
      property vector4d lib: Qt.vector4d(0, 0, 0, 0)
      property vector4d egg: Qt.vector4d(0, 0, 0, 0)
      property vector4d f0a: Qt.vector4d(0, 0, 0, 0)
      property vector4d f0b: Qt.vector4d(0, 0, 0, 0)
      property vector4d f0c: Qt.vector4d(0, 0, 0, 0)
      property vector4d f0d: Qt.vector4d(0, 0, 0, 0)
      property vector4d f0e: Qt.vector4d(0, 0, 0, 0)
      property vector4d f1a: Qt.vector4d(0, 0, 0, 0)
      property vector4d f1b: Qt.vector4d(0, 0, 0, 0)
      property vector4d f1c: Qt.vector4d(0, 0, 0, 0)
      property vector4d f1d: Qt.vector4d(0, 0, 0, 0)
      property vector4d f1e: Qt.vector4d(0, 0, 0, 0)
      property vector4d f2a: Qt.vector4d(0, 0, 0, 0)
      property vector4d f2b: Qt.vector4d(0, 0, 0, 0)
      property vector4d f2c: Qt.vector4d(0, 0, 0, 0)
      property vector4d f2d: Qt.vector4d(0, 0, 0, 0)
      property vector4d f2e: Qt.vector4d(0, 0, 0, 0)
      property vector4d f3a: Qt.vector4d(0, 0, 0, 0)
      property vector4d f3b: Qt.vector4d(0, 0, 0, 0)
      property vector4d f3c: Qt.vector4d(0, 0, 0, 0)
      property vector4d f3d: Qt.vector4d(0, 0, 0, 0)
      property vector4d f3e: Qt.vector4d(0, 0, 0, 0)
      property vector4d f4a: Qt.vector4d(0, 0, 0, 0)
      property vector4d f4b: Qt.vector4d(0, 0, 0, 0)
      property vector4d f4c: Qt.vector4d(0, 0, 0, 0)
      property vector4d f4d: Qt.vector4d(0, 0, 0, 0)
      property vector4d f4e: Qt.vector4d(0, 0, 0, 0)
      property vector4d f5a: Qt.vector4d(0, 0, 0, 0)
      property vector4d f5b: Qt.vector4d(0, 0, 0, 0)
      property vector4d f5c: Qt.vector4d(0, 0, 0, 0)
      property vector4d f5d: Qt.vector4d(0, 0, 0, 0)
      property vector4d f5e: Qt.vector4d(0, 0, 0, 0)
      property vector4d al0: Qt.vector4d(0, 0, 0, 0)
      property vector4d al1: Qt.vector4d(0, 0, 0, 0)
      property vector4d al2: Qt.vector4d(0, 0, 0, 0)
      property vector4d al3: Qt.vector4d(0, 0, 0, 0)
      property vector4d al4: Qt.vector4d(0, 0, 0, 0)
      property vector4d al5: Qt.vector4d(0, 0, 0, 0)
      property vector4d al6: Qt.vector4d(0, 0, 0, 0)
      property vector4d al7: Qt.vector4d(0, 0, 0, 0)
      property vector4d pi0: Qt.vector4d(0, 0, 0, 0)
      property vector4d pi1: Qt.vector4d(0, 0, 0, 0)
      property vector4d pi2: Qt.vector4d(0, 0, 0, 0)
      property vector4d on0: Qt.vector4d(0, 0, 0, 0)
      property vector4d on1: Qt.vector4d(0, 0, 0, 0)
      property vector4d on2: Qt.vector4d(0, 0, 0, 0)
      property vector4d on3: Qt.vector4d(0, 0, 0, 0)
      property vector4d bu0: Qt.vector4d(0, 0, 0, 0)
      property vector4d bu1: Qt.vector4d(0, 0, 0, 0)
      property vector4d bu2: Qt.vector4d(0, 0, 0, 0)
      property vector4d hun: Qt.vector4d(0, 0, -1, 0)
      property vector4d lo0: Qt.vector4d(0, 0, -1, 0)
      property vector4d lo1: Qt.vector4d(0, 0, -1, 0)
      property vector4d lo2: Qt.vector4d(0, 0, -1, 0)
      property vector4d lo3: Qt.vector4d(0, 0, -1, 0)
      property vector4d bri0: Qt.vector4d(0, 0, 0, 0)
      property vector4d bri1: Qt.vector4d(0, 0, 0, 0)
      property vector4d amb: Qt.vector4d(0, 0, 0, 0)
      property vector4d amb2: Qt.vector4d(0, 0, 0, 1)
      property vector4d hie: Qt.vector4d(0, 0, 0, 0)
      property vector4d est: Qt.vector4d(0, 0, 0, 0)
      property vector4d ven: Qt.vector4d(0, 0, 0, 0)
      property vector4d ver: Qt.vector4d(0, 0, 0, 0)
      property vector4d llu: Qt.vector4d(0, 0, 0, 0)
      property vector4d lib2: Qt.vector4d(0, 0, 0, 0)
      property vector4d cam: Qt.vector4d(0, 0, 0, 0)
      // F4 (reacciones a la tablet, reacciones.js): gota, carga + luciernagas, musica, farolillos; fuegos solo en el shader completo
      property vector4d got: Qt.vector4d(0, 0, -1, 0)
      property vector4d car: Qt.vector4d(0, 0, 0, 0)
      property vector4d lu0: Qt.vector4d(0, 0, 0, 0)
      property vector4d lu1: Qt.vector4d(0, 0, 0, 0)
      property vector4d mus: Qt.vector4d(0, 0, 0, 0)
      property vector4d far: Qt.vector4d(0, 0, 0, 0)
      property vector4d fa0: Qt.vector4d(0, 0, 0, 0)
      property vector4d fa1: Qt.vector4d(0, 0, 0, 0)
      property vector4d fu0: Qt.vector4d(0, 0, 0, -1)
      property vector4d fu1: Qt.vector4d(0, 0, 0, -1)
      property vector4d fu2: Qt.vector4d(0, 0, 0, -1)
      property vector4d ra: Qt.vector4d(0, 0, 0, 0)
      property vector4d nen: Qt.vector4d(0, 0, 0, 0)
      property vector4d cre: Qt.vector4d(0, 0, 0, 0)
      property vector4d gar: Qt.vector4d(0, 0, 0, 0)
      property vector4d bur: Qt.vector4d(0, 0, -1, 0)
      property vector4d bur2: Qt.vector4d(0, 0, 0, 0)
      property vector4d tx0: Qt.vector4d(0, 0, 0, 0)
      property vector4d tx1: Qt.vector4d(0, 0, 0, 0)
      property vector4d tx2: Qt.vector4d(0, 0, 0, 0)
      property vector4d tx3: Qt.vector4d(0, 0, 0, 0)
      property vector4d pie: Qt.vector4d(0, 0, -1, 0)
      property vector4d gha: Qt.vector4d(0, 0, 0, 0)
      property vector4d ghb: Qt.vector4d(0, 0, 0, 0)
      property vector4d ghc: Qt.vector4d(0, 0, 0, 0)
      property vector4d ghd: Qt.vector4d(0, 0, 0, 0)
      property vector4d gpa: Qt.vector4d(0, 0, 0, 0)
      property vector4d gpb: Qt.vector4d(0, 0, 0, -1)
      property vector4d gpc: Qt.vector4d(0, 0, 0, 0)
      property vector4d fug: Qt.vector4d(0, 0, -1, 0)
      // F5 (album, album.js): solo las lee el shader completo; con alb.x = 0 no pinta nada
      property vector4d alb: Qt.vector4d(0, 0, 0, 0)
      property vector4d alc: Qt.vector4d(0, 0, 0, 0)
      property vector4d alx: Qt.vector4d(0, 0, 0, 0)
      property vector4d alp: Qt.vector4d(0, 0, 0, 0)
      property vector4d at0: Qt.vector4d(0, 0, 0, 0)
      property vector4d at1: Qt.vector4d(0, 0, 0, 0)
      property vector4d at2: Qt.vector4d(0, 0, 0, 0)
      property vector4d at3: Qt.vector4d(0, 0, 0, 0)
      property vector4d at4: Qt.vector4d(0, 0, 0, 0)
      property vector4d at5: Qt.vector4d(0, 0, 0, 0)
      property vector4d apa: Qt.vector4d(0, 0, 0, 0)
      property vector4d apb: Qt.vector4d(0, 0, 0, 0)
      property vector4d apc: Qt.vector4d(0, 0, 0, 0)
      property vector4d apd: Qt.vector4d(0, 0, 0, 0)
      property vector4d ape: Qt.vector4d(0, 0, 0, 0)
      fragmentShader: e.completo ? Qt.resolvedUrl("pond.frag.qsb") : Qt.resolvedUrl("pond.base.frag.qsb")
    }
  }

  ShaderEffectSource {
    id: fuenteArte
    width: 0
    height: 0
    sourceItem: e.redondear ? pond : null
    hideSource: true
    // Ojo (KOI-OPTIMIZACION2, medido con QSG_RENDER_TIMING): con layer, Qt 6.12 pinta cada cambio DOS veces (QSGRhiLayer pide un
    // fotograma mas al marcarse sucio durante el sync/grab: 16 fotogramas/s para 8 tics). Con live: false + scheduleUpdate() igual.
    live: true
    smooth: false
    textureSize: Qt.size(e.artW, e.artH)
  }
  ShaderEffect {
    anchors.fill: parent
    visible: e.redondear
    property variant fuente: fuenteArte
    property vector2d tam: Qt.vector2d(width, height)
    property vector2d cubre: Qt.vector2d(Math.max(0.01, e.artW * e.escala / Math.max(1, width)), Math.max(0.01, e.artH * e.escala / Math.max(1, height)))
    property real radio: e.radio
    property real dpr: Screen.devicePixelRatio > 0 ? Screen.devicePixelRatio : 2
    fragmentShader: Qt.resolvedUrl("esquinas.frag.qsb")
  }
}
