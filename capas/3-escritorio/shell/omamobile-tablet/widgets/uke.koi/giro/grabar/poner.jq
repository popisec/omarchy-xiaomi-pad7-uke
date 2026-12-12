# anade el widget de prueba uke.koi-giro debajo del koi real (pagina 2, x2 y3, 4x2) con una copia del estado de w7
(.pages[1].items[] | select(.id == "w7") | .config.estado) as $e
| .pages[1].items += [{id: ("w" + (.nextId | tostring)), kind: "widget", type: "user:uke.koi-giro", x: 2, y: 3, w: 4, h: 2, config: {estado: $e}}]
| .nextId += 1
