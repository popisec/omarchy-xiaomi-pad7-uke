"""Pruebas offline del backoff de `bluetoothctl connect` de uke_lapiz_ble.py (parche uke_lapiz_ble-backoff.patch).
Se ejecuta contra la copia PARCHEADA: deploy.sh la deja en un directorio temporal y lo pone primero en PYTHONPATH."""
import os, sys, unittest
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lapiz"))   # lapiz_ble (al final: el modulo parcheado va antes, por PYTHONPATH)
import uke_lapiz_ble as L


class Backoff(unittest.TestCase):
    def test_fallo_rapido_duplica_hasta_el_tope(self):
        d, pausas = L.CONNECT_RETRY_MIN, []
        for _ in range(8):
            p, d = L.next_connect_delay(d, 0.05)
            pausas.append(p)
        self.assertEqual(pausas, [2, 4, 8, 16, 30, 30, 30, 30])

    def test_intento_lento_no_cambia_el_ritmo_de_2s(self):
        d = 16.0
        self.assertEqual(L.next_connect_delay(d, 6.0), (2.0, 2.0))      # lapiz fuera de alcance: BlueZ escaneo los 6 s -> como antes
        self.assertEqual(L.next_connect_delay(2.0, 3.0), (2.0, 2.0))

    def test_tras_lento_vuelve_a_empezar(self):
        d = 30.0
        _, d = L.next_connect_delay(d, 6.0)
        p, _ = L.next_connect_delay(d, 0.1)
        self.assertEqual(p, 2.0)

    def test_mil_intentos_en_35_min_pasan_a_pocas_decenas(self):
        # 30-oct 17:04-17:39: 1022 fallos instantaneos cada 2 s = ~2100 s. Con backoff:
        d, t, n = L.CONNECT_RETRY_MIN, 0.0, 0
        while t < 2100:
            p, d = L.next_connect_delay(d, 0.05)
            t += p + 0.05
            n += 1
        self.assertLess(n, 90)
        self.assertGreater(n, 40)

    def test_tope_configurable_nunca_menor_que_el_minimo(self):
        old = L.CONNECT_RETRY_MAX
        try:
            L.CONNECT_RETRY_MAX = 0.5
            self.assertEqual(L.next_connect_delay(2.0, 0.0), (2.0, 2.0))
        finally:
            L.CONNECT_RETRY_MAX = old


if __name__ == "__main__":
    unittest.main()
