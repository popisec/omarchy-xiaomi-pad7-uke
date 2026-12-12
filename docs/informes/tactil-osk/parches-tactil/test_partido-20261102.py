"""Dedo partido (2-nov-2026, pellizco de uke-notes sin cargador): un dedo cuya senal cae un frame por debajo del umbral
no debe soltarse y volver con otro ID, y un pico de un solo frame (fantasma) no debe salir como toque.
Uso: cd deploy/tactil && python3 -m unittest test_partido -v"""
import array, unittest

import thp_algo as A

N = A.ROWS * A.COLS


def grid(bumps=(), base=10000):
    g = [base] * N
    for r, c, v in bumps:
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                g[(r + dr) * A.COLS + c + dc] += v if dr == dc == 0 else v // 2
    return array.array("H", g)


def ids(tr, bumps):
    return [t for t, *_ in tr.feed(grid(bumps))]


class PartidoTests(unittest.TestCase):
    def tracker(self):
        tr = A.Tracker(hold=3, confirm=2)
        tr.feed(grid())                                   # base plana
        return tr

    def test_hueco_corto_mismo_id(self):
        tr = self.tracker()
        ids(tr, [(10, 20, 1200)])
        first = ids(tr, [(10, 20, 1200)])
        self.assertEqual(len(first), 1)
        self.assertEqual(ids(tr, []), first)              # 1 frame sin senal: sostenido
        self.assertEqual(ids(tr, []), first)
        self.assertEqual(ids(tr, [(10, 21, 1200)]), first)  # vuelve: el mismo dedo

    def test_levantar_de_verdad(self):
        tr = self.tracker()
        ids(tr, [(10, 20, 1200)]); ids(tr, [(10, 20, 1200)])
        for _ in range(3):
            self.assertEqual(len(ids(tr, [])), 1)
        self.assertEqual(ids(tr, []), [])                 # pasado `hold`, fuera
        self.assertEqual(tr.prev, [])                     # y el reposo rapido vuelve a valer

    def test_fantasma_de_un_frame(self):
        tr = self.tracker()
        self.assertEqual(ids(tr, [(30, 40, 900)]), [])    # un frame: no sale
        self.assertEqual(ids(tr, []), [])                 # y no se sostiene

    def test_pellizco_dos_dedos(self):
        tr = self.tracker()
        ids(tr, [(10, 20, 1200), (10, 40, 1200)])
        a = ids(tr, [(10, 19, 1200), (10, 41, 1200)])
        self.assertEqual(len(a), 2)
        b = ids(tr, [(10, 18, 1200)])                     # el segundo cae un frame
        self.assertEqual(sorted(b), sorted(a))
        c = ids(tr, [(10, 17, 1200), (10, 43, 1200)])
        self.assertEqual(sorted(c), sorted(a))

    def test_como_antes(self):
        tr = A.Tracker(hold=0, confirm=1)
        tr.feed(grid())
        self.assertEqual(len(ids(tr, [(10, 20, 1200)])), 1)
        self.assertEqual(ids(tr, []), [])


if __name__ == "__main__":
    unittest.main()
