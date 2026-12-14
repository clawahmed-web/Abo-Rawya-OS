import ast
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot"
class OverlayTests(unittest.TestCase):
    def test_overlay_integration(self):
        source=(ROOT/"usr/lib/abo-rawya/mascot.py").read_text()
        ast.parse(source)
        for marker in ("MascotState()", "self.state.step", "paintEvent", "WA_TranslucentBackground", "Reduced motion"):
            self.assertIn(marker,source)
        self.assertIn("mascot.py",(ROOT/"usr/share/applications/abo-rawya-mascot.desktop").read_text())
