import ast
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot"
class OverlayTests(unittest.TestCase):
    def test_overlay_integration(self):
        source=(ROOT/"usr/lib/abo-rawya/mascot.py").read_text()
        tree=ast.parse(source)
        calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="MascotState"]
        self.assertEqual(len(calls),1)
        self.assertTrue({"vx","vy","reduced_motion"} <= {kw.arg for kw in calls[0].keywords})
        for marker in ("self.state.step", "paintEvent", "WA_TranslucentBackground", "Reduced motion"):
            self.assertIn(marker,source)
        self.assertIn("mascot.py",(ROOT/"usr/share/applications/abo-rawya-mascot.desktop").read_text())
