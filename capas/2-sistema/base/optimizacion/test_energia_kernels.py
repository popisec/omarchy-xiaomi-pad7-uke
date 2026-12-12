#!/usr/bin/env python3
"""Prueba de energia-kernels.py con CSV sinteticos (sin tablet)."""
import csv, os, subprocess, sys, tempfile, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = "ts,event,dt_s,susp_s,estado,pct,pct_exact,charge_uah,v,i_a,w,temp_c,perfil,brillo_pct,hz,cpu_pct,cpu_l,cpu_m,cpu_p,mhz_l,mhz_m,mhz_p,gpu_mhz,irq_s,top_irq,top_cpu".split(",")


def ep(s):
    return time.mktime(time.strptime(s, "%Y-%m-%d %H:%M"))


class T(unittest.TestCase):
    def run_tool(self, rows, susp=None):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "2026-10-24.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, COLS); w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in COLS})
        if susp:
            with open(os.path.join(d, "suspensiones.csv"), "w", newline="") as f:
                w = csv.DictWriter(f, ["ts_pre", "susp_s", "mW_aprox", "estado_pre"]); w.writeheader()
                for r in susp:
                    w.writerow(r)
        return subprocess.run([sys.executable, os.path.join(HERE, "energia-kernels.py"), d], capture_output=True, text=True, check=True).stdout

    def test_compara_mismo_cubo_y_signo(self):
        a, b = ep("2026-10-23 20:00"), ep("2026-10-24 10:00")
        rows = [dict(ts=a + 60 * i, estado="Discharging", w=2.0, brillo_pct=50, hz=120) for i in range(20)]
        rows += [dict(ts=b + 60 * i, estado="Discharging", w=1.9, brillo_pct=55, hz=120) for i in range(20)]
        rows += [dict(ts=b + 5000, estado="Charging", w=-5, brillo_pct=50, hz=120)]                    # ignorada
        rows += [dict(ts=b + 6000, event="resume", estado="Discharging", w=9, brillo_pct=50, hz=120)]  # ignorada
        out = self.run_tool(rows, susp=[dict(ts_pre=a, susp_s=3600, mW_aprox=40, estado_pre="Discharging"),
                                        dict(ts_pre=b, susp_s=3600, mW_aprox=35, estado_pre="Discharging")])
        self.assertIn("-0.100 W", out)
        self.assertIn("A n=1 mediana 40 mW | B n=1 mediana 35 mW", out)

    def test_sin_datos_comparables(self):
        b = ep("2026-10-24 10:00")
        out = self.run_tool([dict(ts=b + 60 * i, estado="Discharging", w=1.5, brillo_pct=0, hz=60) for i in range(30)])
        self.assertIn("Sin cubos comparables", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
