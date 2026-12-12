#!/usr/bin/env python3
"""informe.py con series sinteticas: una fuga de 6 MiB/h despierta (con una suspension de 8 h en medio que NO debe contar) y una plana."""
import os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class T(unittest.TestCase):
    def test_pendiente_solo_tiempo_despierto(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "2026-10-25.csv"), "w") as f:
            f.write("ts,uptime_s,boot,pid,comm,pss_kib,pss_anon_kib,pss_file_kib,swap_pss_kib,avail_kib\n")
            t, anon = 1_800_000_000, 100 * 1024
            for i in range(30):
                if i == 15:
                    t += 8 * 3600                                     # suspension: la fuga no avanza
                f.write("%d,0,b1,111,quickshell,%d,%d,0,0,0\n" % (t, anon + 50000, anon))
                f.write("%d,0,b1,222,Hyprland,%d,%d,0,0,0\n" % (t, 150 * 1024, 120 * 1024))
                t += 600; anon += 1024                                # +1 MiB cada 10 min = 6 MiB/h
        out = subprocess.run([sys.executable, os.path.join(HERE, "informe.py"), d], capture_output=True, text=True, check=True).stdout
        lines = out.splitlines()
        self.assertIn("quickshell", lines[1])
        self.assertAlmostEqual(float(lines[1].split()[0]), 6.0, delta=0.6)
        self.assertAlmostEqual(float(lines[2].split()[0]), 0.0, delta=0.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)
