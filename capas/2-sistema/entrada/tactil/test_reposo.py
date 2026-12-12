"""Prefiltro de reposo (quick_idle_raw / quick_idle) con una base NO plana (27-oct, tactil mudo tras reanudar).
Antes comparaba cada frame con max(base) + thr_peak: con una zona de la base alta (lapiz o palma apoyados, deriva) un dedo en otra
zona quedaba por debajo y el frame se daba por reposo para siempre (hasta reiniciar el demonio).
Uso: cd deploy/tactil && python3 -m unittest test_reposo -v"""
import array, struct, unittest

import thp_algo as A

N = A.ROWS * A.COLS
OFF = 0x40


def frame(vals):
    return bytes(OFF) + struct.pack("<%dH" % N, *vals)


def grid(base=10000, bumps=()):
    g = [base] * N
    for (r, c), v in bumps:
        g[r * A.COLS + c] += v
    return g


class ReposoTests(unittest.TestCase):
    def tracker(self, base):
        tr = A.Tracker()
        tr.feed(array.array("H", grid()))                  # base inicial plana
        tr.base = [float(v) for v in base]
        tr._base_max, tr._base_min = max(tr.base), min(tr.base)
        tr.prev = []
        return tr

    def test_flat_base_idle_and_finger(self):
        tr = self.tracker(grid())
        self.assertTrue(tr.quick_idle_raw(frame(grid())))
        self.assertTrue(tr.quick_idle(array.array("H", grid())))
        f = grid(bumps=[((20, 30), 1100)])
        self.assertFalse(tr.quick_idle_raw(frame(f)))
        self.assertFalse(tr.quick_idle(array.array("H", f)))

    def test_raised_zone_does_not_hide_finger(self):
        raised = grid(bumps=[((r, c), 900) for r in range(0, 6) for c in range(0, 6)])     # zona alta en la esquina (lapiz apoyado)
        tr = self.tracker(raised)
        f = list(raised)
        f[20 * A.COLS + 40] += 1100                          # dedo lejos de la zona: +1100 sobre SU base
        self.assertFalse(tr.quick_idle_raw(frame(f)))
        self.assertFalse(tr.quick_idle(array.array("H", f)))
        self.assertEqual(len(tr.feed(array.array("H", f))), 1)
        tr.prev = []
        self.assertTrue(tr.quick_idle(array.array("H", raised)))     # sin dedo sigue siendo reposo (camino exacto)

    def test_raw_equals_exact_low_threshold(self):
        """28-oct: con UKE_TOUCH_THR=300,210 quick_idle_raw usa la comparacion en carriles (_swar_hit); debe decidir igual que el
        criterio exacto nodo a nodo (m - base >= thr_peak), incluido justo en el umbral y con base no entera."""
        import random
        rnd = random.Random(28)
        for _ in range(300):
            base = [9728 + rnd.random() * 340 for _ in range(N)]     # base real medida: 9728..10068
            tr = self.tracker(base)
            tr.thr_peak, tr.thr_on = 300, 210
            tr._swar_base = None
            f = [min(65535, int(b) + rnd.randint(-20, 40)) for b in base]
            k = rnd.choice((None, "justo", "debajo", "dedo"))
            if k:
                i = rnd.randrange(N)
                c = -int(-(base[i] + 300) // 1)                       # primer entero que llega al umbral
                f[i] = {"justo": c, "debajo": c - 1, "dedo": c + 900}[k]
            exacto = not any(m - b >= 300 for m, b in zip(f, base))
            self.assertEqual(tr.quick_idle_raw(frame(f)), exacto, k)
            tr.prev = []


if __name__ == "__main__":
    unittest.main()
