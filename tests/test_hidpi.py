"""The desktop has to lay out the same way on a scaled display.

Modern laptops run at 125%, 150% or 200%. Qt multiplies every pixel by the
scale factor, so a window that fits at 100% can still overflow, and text that
fits can clip. These tests re-run the layout checks under a scale factor.
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

try:
    import PyQt6  # noqa: F401
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc


class HighDpiTests(unittest.TestCase):
    def _run_at(self, factor):
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["QT_SCALE_FACTOR"] = str(factor)
        env["PYTHONPATH"] = str(HERE) + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.run(
            [sys.executable, "-m", "unittest", "test_narrow_layout"],
            cwd=str(HERE), env=env, capture_output=True, text=True, timeout=300)

    def test_layout_holds_at_150_percent(self):
        result = self._run_at(1.5)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])

    def test_layout_holds_at_200_percent(self):
        result = self._run_at(2)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])


if __name__ == "__main__":
    unittest.main()
