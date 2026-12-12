"""Rechazo de palma por tamano (26-oct) con tramas reales de la tablet: palma apoyada sin lapiz cerca (manchas de 60-120 nodos) y dedos.
Uso: cd deploy/tactil && python3 -m unittest test_palma -v"""
import gzip, os, struct, unittest

import thp_algo as A

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "palma-20261026-tactil.bin.gz")


def frames():
    b = gzip.open(FIX).read()
    i, out = 0, []
    while i + 11 <= len(b):
        t, n, palma = struct.unpack_from("<dHB", b, i)
        i += 11
        out.append((bool(palma), A.parse_frame(b[i:i + n])[1]))
        i += n
    return out


class PalmaTests(unittest.TestCase):
    def test_fixture(self):
        fr = frames()
        self.assertEqual(sum(p for p, _ in fr), 6)
        self.assertEqual(sum(not p for p, _ in fr), 4)

    def test_palma_sin_toques(self):
        for palma, m in frames():
            if not palma:
                continue
            sin = A.Tracker(palm_nodes=0).feed(m)
            con = A.Tracker().feed(m)
            self.assertGreaterEqual(len(sin), 1)          # sin rechazo la palma daba toques (hasta 7 por trama en la prueba)
            self.assertEqual(con, [])

    def test_dedos_intactos(self):
        for palma, m in frames():
            if palma:
                continue
            self.assertEqual(A.Tracker().feed(m), A.Tracker(palm_nodes=0).feed(m))
            self.assertEqual(len(A.Tracker().feed(m)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
