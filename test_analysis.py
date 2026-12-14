import unittest
import numpy as np
from pathlib import Path
from analysis_core import Run, integrate, fit_curve, suggest, read_run
from tempfile import TemporaryDirectory


class TestAnalysis(unittest.TestCase):
    def test_triangle(self):
        t = np.linspace(0, 1, 101)
        z = 1 - abs(2 * t - 1)
        run = Run(Path("demo"), {}, "", t, np.array([254.0]), (z + 2 * t - 3)[:, None])
        peak = integrate(run, 254, 0, 0, 1, "example")
        self.assertAlmostEqual(peak["area"], 30)
        self.assertEqual(peak["rt"], 0.5)
        self.assertEqual(suggest(t, z, 0.5), (0.0, 1.0))
        self.assertRaises(ValueError, run.trace, 280)

    def test_fit(self):
        self.assertIsNone(fit_curve([(2, 10)]))
        self.assertEqual(fit_curve([(1, 3), (2, 5), (3, 7)])[:3], (2.0, 1.0, 1.0))

    def test_formats(self):
        with TemporaryDirectory() as root:
            p = Path(root) / "sample.arw"
            header = b"SampleName\tDet. Units\tChannel\rS1\tAU\t2998 Ch3 280nm@3.6nm\r"
            p.write_bytes(header + b"0\t0\r1\t0.1\r2\t0\r")
            self.assertEqual(read_run(p).trace(280)[0][1], 100.0)
            p.write_bytes(
                header + b"Wavelength\t280\t281\rTime\r0\t0\t0\r1\t0.1\t0.2\r2\t0\t0\r"
            )
            self.assertEqual(read_run(p).trace(280.5, 2)[0][1], 150.0)
            p.write_bytes(p.read_bytes() + b"\xff")
            self.assertRaises(ValueError, read_run, p)


class TestSyntheticDemo(unittest.TestCase):
    def test_calibration(self):
        areas = []
        for path in sorted((Path(__file__).parent / "Demo").glob("Demo_[1-5].arw")):
            peak = integrate(read_run(path), 254, 0, 2.75, 3.25, "Peak 1")
            areas.append(peak["area"])
        self.assertEqual(len(areas), 5)
        self.assertEqual(peak["status"], "Weak / absent")
        self.assertAlmostEqual(areas[0], 135.3, places=1)
        slope, intercept, *_ = fit_curve(list(zip([5, 10, 20], areas[:3])))
        self.assertAlmostEqual((areas[3] - intercept) / slope, 12, places=4)


if __name__ == "__main__":
    unittest.main()
