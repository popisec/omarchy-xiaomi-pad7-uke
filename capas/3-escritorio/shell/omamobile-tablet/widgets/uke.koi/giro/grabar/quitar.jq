# quita el widget de prueba y devuelve nextId a su valor
(.pages[1].items | map(select(.type == "user:uke.koi-giro")) | length) as $n
| .pages[1].items |= map(select(.type != "user:uke.koi-giro"))
| .nextId -= $n
