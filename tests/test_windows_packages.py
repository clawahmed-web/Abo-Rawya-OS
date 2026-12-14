from pathlib import Path
import unittest
class WindowsPackages(unittest.TestCase):
    def test_requested_runtime(self):
        p=Path(__file__).resolve().parents[1]/"config/package-lists/rawya.list.chroot"
        self.assertTrue({"wine","wine64"}<=set(p.read_text().splitlines()))
